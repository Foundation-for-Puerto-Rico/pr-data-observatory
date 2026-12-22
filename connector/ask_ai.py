"""The model step of "Ask the observatory": a question in, ids of map layers and datasets out (docs/ask-ai.md).

The model (Claude, served by Microsoft Foundry) reads the question and the list of what the map can show, and returns ids from that list. It never sees or writes a
figure: the page computes them. Every id is checked against the list here, and no text the model writes goes back to the page.

Off unless ASK_AI_ENABLED is "1" and every other setting is present. Whatever fails (a limit reached, a time-out, a refusal, an unreadable answer) gives an error
status, and the page answers with its own rules. A question is never logged or stored.
"""

import datetime as dt
import json
import logging
import os
import pathlib
import time

HERE = pathlib.Path(__file__).parent
MAX_CHARS = 400          # the length of the chat's box (site/js/chat.js)
MAX_LAYERS, MAX_DATASETS = 3, 2
PER_MINUTE = 10          # questions from one visitor in a minute, on one instance
DAILY_CAP = 120          # questions a day for the whole site, unless ASK_AI_DAILY_CAP says otherwise
TIMEOUT = 8              # seconds
REQUIRED = ("ANTHROPIC_FOUNDRY_RESOURCE", "ANTHROPIC_FOUNDRY_API_KEY", "ASK_AI_COUNTER_URL")

NULLABLE = {"anyOf": [{"type": "string"}, {"type": "null"}]}
IDS = {"type": "array", "items": {"type": "string"}}
FIELDS = {"layers": IDS, "datasets": IDS, "place": NULLABLE, "order": NULLABLE, "missing": NULLABLE}
SCHEMA = {"type": "object", "properties": FIELDS, "required": list(FIELDS), "additionalProperties": False}

_recent = {}   # visitor address -> times of the last minute; in memory only
_catalog = None
_client = None


def enabled():
    return os.environ.get("ASK_AI_ENABLED") == "1" and all(os.environ.get(k) for k in REQUIRED)


def catalog():
    """(system prompt, layer ids, dataset ids), read once. bundle_data.sh writes the list from the site's own registry."""
    global _catalog
    if _catalog is None:
        text = (HERE / "data" / "ask_catalog.txt").read_text(encoding="utf-8")
        layers, datasets = text.split("\n\nDATASETS\n")
        ids = lambda block: {line.split(" | ")[0] for line in block.splitlines() if " | " in line}
        _catalog = ((HERE / "ask_ai_prompt.md").read_text(encoding="utf-8") + "\n" + text, ids(layers), ids(datasets))
    return _catalog


def too_fast(visitor, now=None):
    now = time.monotonic() if now is None else now
    for k in [k for k, v in _recent.items() if now - v[-1] > 60]:
        del _recent[k]
    seen = [t for t in _recent.get(visitor, []) if now - t <= 60]
    if len(seen) >= PER_MINUTE:
        return True
    _recent[visitor] = seen + [now]
    return False


def take_one(cap, table=None):
    """Counts one question against today's cap. The table holds a date and a number. False when the cap is reached or the count cannot be kept."""
    from azure.core import MatchConditions
    from azure.core.exceptions import HttpResponseError, ResourceExistsError, ResourceNotFoundError
    from azure.data.tables import TableClient, UpdateMode

    table = table or TableClient.from_table_url(os.environ["ASK_AI_COUNTER_URL"], retry_total=1, connection_timeout=2, read_timeout=2)
    day = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=4)).date().isoformat()   # Puerto Rico's day
    for _ in range(5):   # another instance may count at the same moment: read again
        try:
            row = table.get_entity("ask", day)
        except ResourceNotFoundError:
            if cap < 1:
                return False
            try:
                table.create_entity({"PartitionKey": "ask", "RowKey": day, "count": 1})
                return True
            except ResourceExistsError:
                continue
        if row["count"] >= cap:
            return False
        row["count"] += 1
        try:
            table.update_entity(row, mode=UpdateMode.REPLACE, etag=row.metadata["etag"], match_condition=MatchConditions.IfNotModified)
            return True
        except HttpResponseError as e:
            if e.status_code != 412:
                raise
    return False


def ask_model(question):
    global _client
    import anthropic   # here, not at the top: the connector at /api/mcp shares this process and does not need it

    if _client is None:
        _client = anthropic.AnthropicFoundry(resource=os.environ["ANTHROPIC_FOUNDRY_RESOURCE"], api_key=os.environ["ANTHROPIC_FOUNDRY_API_KEY"],
                                             timeout=TIMEOUT, max_retries=0)
    m = _client.messages.create(
        model=os.environ.get("ASK_AI_DEPLOYMENT") or "claude-haiku-5-5", max_tokens=2000,
        system=[{"type": "text", "text": catalog()[0], "cache_control": {"type": "ephemeral"}}],   # the list, reused for 5 minutes: it then costs a tenth and is outside the quota
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": question}])
    if m.stop_reason != "end_turn":
        raise ValueError("stopped: %s" % m.stop_reason)
    return json.loads("".join(b.text for b in m.content if b.type == "text"))


def clean(r):
    """What the page may use: known ids, a place it will look up itself, an order, and whether something is missing."""
    _, known_layers, known_datasets = catalog()
    pick = lambda name, known, most: [x for x in dict.fromkeys(r.get(name) or []) if x in known][:most]
    layers, datasets = pick("layers", known_layers, MAX_LAYERS + 1), pick("datasets", known_datasets, MAX_DATASETS)
    if len(layers) + len(datasets) > 1:   # the model often adds the municipal boundaries, which the map already draws under every dataset
        layers = [x for x in layers if x != "lyMuni"]
    place = r.get("place")
    return {"layers": layers[:MAX_LAYERS], "datasets": datasets, "place": place[:60] if isinstance(place, str) else None,
            "order": r.get("order") if r.get("order") in ("highest", "lowest") else None, "missing": bool(r.get("missing"))}


def handle(raw, visitor=""):
    """(status, body) for a POST body {"q": "..."}."""
    if not enabled():
        return 503, {"error": "off"}
    try:
        q = json.loads(raw)["q"].strip()
    except (ValueError, KeyError, TypeError, AttributeError):
        return 400, {"error": "question"}
    if not q or len(q) > MAX_CHARS:
        return 400, {"error": "question"}
    if too_fast(visitor):
        return 429, {"error": "pace"}
    try:
        if not take_one(int(os.environ.get("ASK_AI_DAILY_CAP") or DAILY_CAP)):
            return 429, {"error": "cap"}
        return 200, clean(ask_model(q))
    except Exception as e:   # the kind of error only: its message can carry the question
        logging.warning("ask: %s", type(e).__name__)
        return 502, {"error": "model"}
