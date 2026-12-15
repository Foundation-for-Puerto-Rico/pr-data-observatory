"""The header of every published data file (decision 135, step 9; docs/data-standards.md, section 9): when it was built and its sources.

A file states at its top `built` (the day) and its sources. Most builders write both, the sources as `sources` (names, links and licenses) or
`source` (a sentence). For a file whose builder leaves one out, this script adds it from what the repository already holds:
  source_ids   the ids of its sources, as its record in the data contract lists them (dictionary_src/datasets.json); each is a record of
               dictionary_src/sources.json and of the published data dictionary. Not called `sources`: the map joins that key of several files by name.
  built        the day its content last changed (dictionary_src/data_ledger.json), or today when the content is new.
The text of the file after its first brace stays as it is, byte for byte. A file that is a list, or whose top-level keys are places, cannot take a
header without becoming something else for the programs that read it; those are stated exceptions (dictionary_src/standards_exceptions.json).

registry.py runs this before it counts the files, so every rebuild gives a rewritten file its header back. `built` and `source_ids` are left out of
the content hash (ledger.STAMPS) and of the question "did the data change" (freshness.STAMPS): a header never makes a file look updated.

  python header.py            add or correct the headers
  python header.py --check    exit 1 when a file lacks its header, or its source_ids are not those of the data contract
"""
import json
import re
import sys
from pathlib import Path

import ledger

ROOT = Path(__file__).resolve().parent
KEYED_BY_PLACE = {"municipalities.json"}   # each top-level key is a municipio: a header would read as one more
IDS = re.compile(r'^(\s*\{(?:\s*"built"\s*:\s*"[^"]*"\s*,)?)\s*"source_ids"\s*:\s*\[[^\]]*\]\s*,')


def takes_header(rec, doc):
    return isinstance(doc, dict) and bool(doc) and rec["file"] not in KEYED_BY_PLACE and not rec["domains"][0].startswith(("system.docs", "system.tools"))


def states_sources(doc):
    """`source` as a list is a column of the file's table (the source of each place), not a statement."""
    return "sources" in doc or ("source" in doc and not isinstance(doc["source"], list))


def wanted(rec, doc, day):
    """{key: value} to add or correct at the top of the file; empty when its header is complete."""
    out = {}
    if "built" not in doc:
        out["built"] = day
    if rec.get("sources") and (doc["source_ids"] != rec["sources"] if "source_ids" in doc else not states_sources(doc)):
        out["source_ids"] = rec["sources"]
    return out


def put(text, add):
    """The text of the file with `add` after its first brace, and the rest as it was."""
    if "source_ids" in add:
        text = IDS.sub(r"\1", text, count=1)   # an older list that this script wrote
    i = text.index("{") + 1
    return text[:i] + "".join(f"{json.dumps(k)}:{json.dumps(v, ensure_ascii=False, separators=(',', ':'))}," for k, v in add.items()) + text[i:]


def bare(doc, like=None):
    """The published document without what this script wrote, to compare it with a fresh build (which has no header yet): without `source_ids`, and
    without `built` when the fresh build, `like`, states none."""
    drop = {"source_ids"} | ({"built"} if isinstance(like, dict) and "built" not in like else set())
    return {k: v for k, v in doc.items() if k not in drop} if isinstance(doc, dict) else doc


def same_text(old, new):
    """Is the published text the fresh build's text, its header set aside?"""
    old = IDS.sub(r"\1", old, count=1)
    return old == new or re.sub(r'^\{"built":"[^"]*",', "{", old, count=1) == new


def pending(data_dir=None, records=None, led=None, today=None):
    """[(path, record, what to add, text)] of the files whose header is not complete."""
    data_dir = Path(data_dir or ledger.DATA)
    records = json.loads(ledger.DATASETS.read_text(encoding="utf-8"))["datasets"] if records is None else records
    files = (ledger.load() if led is None else led).get("files", {})
    out = []
    for rec in records:
        p = data_dir / rec["file"]
        if p.suffix not in (".json", ".geojson") or not p.exists():
            continue
        raw = p.read_bytes()
        text = raw.decode("utf-8")
        doc = json.loads(text)
        if not takes_header(rec, doc):
            continue
        add = wanted(rec, doc, None)
        if "built" in add:
            old = files.get(rec["file"]) or {}
            same = old.get("hash") == ledger.content_hash(rec["file"], raw)
            add["built"] = old["last_updated"] if same else today or ledger.today()
        if add:
            out.append((p, rec, add, text))
    return out


def apply(log=print, **kw):
    """Write the missing headers; returns the names of the files it changed."""
    done = []
    for p, rec, add, text in pending(**kw):
        new = put(text, add)
        doc = json.loads(new)
        if any(doc.get(k) != v for k, v in add.items()):
            raise SystemExit(f"header: {rec['file']} did not take {', '.join(add)}")
        p.write_bytes(new.encode("utf-8"))
        done.append(rec["file"])
    if done:
        log(f"header: {len(done)} file(s) given their header: {', '.join(done[:8])}{'…' if len(done) > 8 else ''}")
    return done


def main(argv):
    if "--check" in argv:
        P = pending()
        for _, rec, add, _ in P:
            print(f"header: {rec['file']} lacks or misstates {', '.join(add)}")
        print(f"header: {len(P)} file(s) to correct. Run python registry.py." if P else "header: every file states when it was built and its sources")
        return 1 if P else 0
    if not apply():
        print("header: nothing to add")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
