"""Draft the items of a WCRP community resilience plan: one item per resilience action ("Acción 2.1.1: ...").

    python tools/plans/extract_wcrp.py <plan_id> [<plan_id> ...]
    python tools/plans/extract_wcrp.py --list <plan_id>     # print what the tool finds, to write the curation file

For any plan of plans_src/plans.json whose "extract" block names this tool. The block gives the WCRP community
(its name in site/data/wcrp.geojson) and the municipio. The plans come from several planning teams and do not share
a layout, but every one numbers its actions: "Acción 1.2.1:", "Acción de resiliencia 1.2.1:", "Acción de Resiliencia 3:".
The tool reads the PDF in reading order (pdftotext -raw), finds each numbered action and the words of the action up to
the next label (Descripción, Beneficios, Tareas ...), and picks the page of the action's own card (the page that
describes it) over a summary table. From the card it reads, when the plan prints them, the estimated cost ("Costo
estimado"), the time ("Corto plazo (1-2 años)") and the parties responsible. It never invents a figure: what the plan
does not state stays null. The plans list possible funders at length; they are not taken (funding.sources_as_stated
is null), because a list of possible funders is not a request or an award.

What a person adds is in plans_src/curation/<plan_id>.json: a short title in Spanish and English for each action, its
kind, hazards and domains when the words of the action do not give them, actions to leave out (skip), a new code for a
number the plan prints twice for two different actions (recode, keyed "<page>:<code>"), and text to leave out (redact).
Writes plans_src/items/<plan_id>.json. Then run verify.py.
"""
import datetime
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
sys.path.insert(0, str(common.ROOT))
import crp_publication

HEAD = re.compile(r"(?i)^\s*acci[oó]n(?: de resiliencia)?\s*(?:#\s*)?(\d+(?:\.\s?\d+){0,2})\.?\s*(?:[:.\-–]\s*(.*)|$)")
STOP = re.compile(r"(?i)^\s*(descripci|beneficio|tareas|fuentes? de|posibles? (?:colaborador|fuente)|indicador|meta\b|objetivo\b|acci[oó]n\b|tiempo|costo|"
                  r"partes?\s+responsab|responsab|figura|fuente:|plazo|punto medio|prioridad|\[\*\]|\d+\s*$|programa de planificaci|acciones de resiliencia\s*$)")
# what a summary table prints after the last action of a column (a legend, the page's title, the page number)
TAIL = re.compile(r"\s*(?:Las acciones con recuadro.*|Detalles de la acci[oó]n.*|HOJA DE TRABAJO.*|Continuaci[oó]n\s*$|Estructura de la estrategia.*|Acciones (?:de resiliencia )?priorizadas.*|Acciones de resiliencia\s*\d*\s*)$", re.I)
CARD = re.compile(r"(?i)descripci[oó]n|beneficios|tareas|costo estimado|tiempo estimado")
TIME = re.compile(r"(?i)\b(corto|mediano|largo)\s+plazo(\s*\([^)]{1,30}\))?")
COST = re.compile(r"(?i)costo\s+(?:estimado|aproximado)\s*:?\s*([^\n]{0,80})")
LEAD = re.compile(r"(?i)partes?\s*\(?s?\)?\s+responsables?\s*\(?s?\)?\s*:?\s*(.+?)(?:\.\s|\n\s*\n|\s1\)|\n(?=[A-ZÁÉÍÓÚ][a-záéíóú]+[^\n]{0,40}:))", re.S)

HAZARD = [(r"inundaci", "flood"), (r"marejada", "storm_surge"), (r"nivel del mar", "sea_level_rise"), (r"erosi[oó]n costera|erosi[oó]n de la costa", "coastal_erosion"),
          (r"deslizamiento|derrumbe", "landslide"), (r"terremoto|sism", "earthquake"), (r"tsunami", "tsunami"), (r"hurac[aá]n|vientos", "wind"),
          (r"sequ[ií]a", "drought"), (r"incendio", "fire")]
DOMAIN = [(r"vivienda|titularidad|t[ií]tulos de propiedad|hogares", "housing"), (r"salud|m[eé]dic|emocion", "health"),
          (r"educa|taller|capacitaci|charla|adiestr|orientaci", "education"),
          (r"emprend|negocio|econ[oó]mic|empleo|turismo|pymes|comerci", "economy"),
          (r"energ[ií]a|placas solares|solar|micro ?red|electric", "infrastructure.energy"),
          (r"carretera|camino|calle|transporte|acceso vial|v[ií]as|puente|aceras", "infrastructure.mobility"),
          (r"agua potable|acueducto|pluvial|alcantarillado|drenaje|cisterna|infraestructura", "infrastructure"),
          (r"desperdicio|reciclaje|ambient|reforest|[aá]rboles|natural|r[ií]o|playa|manglar|huerto", "environment"),
          (r"emergencia|desalojo|refugio|mitigaci|riesgo|desastre|inundaci|deslizamiento|derrumbe", "hazards")]


def pages_raw(pdf):
    r = subprocess.run(["pdftotext", "-raw", str(pdf), "-"], capture_output=True, text=True, check=True)
    return r.stdout.split("\f")


def headings(pages):
    """Every numbered action heading: (page, line index, code, the words of the action)."""
    out = []
    for i, page in enumerate(pages):
        lines = page.split("\n")
        for j, line in enumerate(lines):
            m = HEAD.match(line)
            if not m:
                continue
            code, txt = re.sub(r"\s", "", m.group(1)), (m.group(2) or "").strip()   # "ACCIÓN 1.2.1" alone: the words follow
            # a summary table prints "Acción 1.2. 1 Alianzas ...": the last digit lands after the dot
            sub = re.match(r"^(\d+)\s+(?=\D)", txt)
            if code.count(".") == 1 and sub:
                code, txt = f"{code}.{sub.group(1)}", txt[sub.end():]
            k = j + 1
            while k < len(lines) and len(txt) < 600 and lines[k].strip() and not STOP.match(lines[k]) and not (txt and re.search(r"[.:]$", txt)):
                txt += " " + lines[k].strip()
                k += 1
            txt = TAIL.sub("", re.sub(r"\s+", " ", txt)).strip().rstrip(":")
            if txt:
                out.append({"page": i + 1, "line": j, "code": code, "text": txt})
    # a plan numbered by goal, objective and action also prints "Acción 1" in forms at its end: keep the deepest numbering
    depth = max((h["code"].count(".") for h in out), default=0)
    return [h for h in out if h["code"].count(".") == depth]


def same(a, b):
    """Two readings of one action: a summary table and a card can differ by a typo or a word."""
    a, b = common.squash(a)[:90], common.squash(b)[:90]
    if min(len(a), len(b)) >= 20 and (a.startswith(b) or b.startswith(a)):   # a table cell that cuts the words short
        return True
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.85


def money_range(text):
    """The first figure, and a second one only when the words make a range ("$500 a $1,000", "$5,000 – $15,000")."""
    num = r"\$\s?(\d[\d,]*(?:\.\d+)?)"
    m = re.search(num + r"(?:\s*(?:-|–|a|hasta)\s*" + num + ")?", text or "")
    if not m:
        return None, None
    val = lambda g: round(float(g.replace(",", ""))) if g else None
    return val(m.group(1)), val(m.group(2))


N = r"\$\s?(?:\d{1,3}(?:,\d{3})+|\d{1,6})(?:\.\d\d)?"
SIMPLE_COST = re.compile(rf"(?:entre\s+)?{N}(?:\s*(?:a|-|–|y|hasta)\s*{N})?"
                         r"\s*(?:aprox[a-z]*\.?)?\s*\*?\s*(?:[(,]|para\b|$)", re.I)
PER_UNIT = re.compile(rf"(?i){N}(?:\s*(?:a|-|–|y|hasta)\s*{N})?\s*(?:aprox[a-z]*\.?,?\s*)?(?:/\s*(?!posible)[a-z]|(?:por|x|cada)\s+(?!ciento)[a-záéíóúñ]|anual|mensual|recurrente)")


def cost_of(text, how=None):
    """The cost an action's card states. A whole-dollar figure only when the words are one figure or one range of
    two ("$500 a $1,000": the lower end, and usd_high the upper). A cost per home, per year or per event is a
    unit_cost (no total); a statement with several figures for parts, or written in words ("$1.5 M", "$10 mil"),
    is kept as stated with no figure: a person reads it on the page."""
    m = COST.search(text)
    if not m or not re.search(r"\$\s?\d", m.group(1)):
        return {"usd": None, "usd_high": None, "dollars_of": None, "kind": None, "as_stated": None}
    stated = re.sub(r"\s+", " ", m.group(1)).strip().rstrip(".;/ ")
    stated = re.sub(r"^\[\d\]:\s*|^[•·]\s*", "", re.split(r"\s(?=Indicadores|Posibles? fuente)", stated)[0]).strip()
    figure = stated[stated.find("$") - (6 if stated.lower().find("entre") == stated.find("$") - 6 else 0):]
    kind = (how or {}).get("kind")
    if not kind:
        if PER_UNIT.search(stated):
            kind = "unit_cost"
        elif SIMPLE_COST.match(figure) and stated.count("$") <= 2 and not re.search(r"(?i)\$\s?[\d.,]+\s*(?:m|mil|mill[oó]n|millones)\b", stated):
            kind = "estimate"
    low, high = money_range(stated) if kind == "estimate" else (None, None)
    return {"usd": low, "usd_high": high, "dollars_of": None, "kind": kind, "as_stated": stated}


def tags(text, table, default):
    t = (text or "").lower()
    found = sorted({tag for pattern, tag in table if re.search(pattern, t)})
    return found or default


def extract(plan_id, listing=False):
    reg = common.register()
    plan = reg[plan_id]
    crp_publication.require_plan(plan, crp_publication.approved(crp_publication.live()))
    cfg = plan["extract"]
    path, digest = common.pdf_path(plan)
    if digest != plan["sha256"]:
        raise ValueError(f"{plan_id}: changed PDF requires review before extraction")
    pages = pages_raw(path)
    found = headings(pages)
    cur_file = common.ROOT / "plans_src/curation" / f"{plan_id}.json"
    cur = json.loads(cur_file.read_text("utf8")) if cur_file.exists() else {"items": {}}
    year = int(str(plan["date"])[:4])
    today = datetime.date.today().isoformat()

    # group the headings of one action (a summary table, the card, a card that runs over two pages)
    groups = {}
    for h in found:
        code = cur.get("recode", {}).get(f"{h['page']}:{h['code']}", h["code"])
        g = groups.setdefault(code, [])
        for hs in g:
            if same(hs[0]["text"], h["text"]):
                hs.append(h)
                break
        else:
            g.append([h])
    # One number printed for two different actions. When the second reading is an action listed under another number
    # (a card numbered 2.2.1 for the table's 2.1.1), it joins that action and keeps its printed number; otherwise it
    # becomes <code>-b (the plans that list their non-prioritized actions at the end reuse numbers of the cards).
    for code in list(groups):
        first, *rest = sorted(groups[code], key=lambda hs: hs[0]["page"])
        groups[code] = [first]
        for n, hs in enumerate(rest):
            home = next((c for c, gs in groups.items() if c != code and same(gs[0][0]["text"], hs[0]["text"])), None)
            if home:
                groups[home][0].extend(hs)
            else:
                groups[f"{code}-{'bcdefg'[n]}"] = [hs]
    if listing:
        for code, by_text in groups.items():
            hs = sorted(by_text[0], key=lambda h: (h["page"], h["line"]))
            print(f"{code}\tp{','.join(str(h['page']) for h in hs)}\t{('[' + ','.join(h['code'] for h in hs) + '] ') if code.split('-')[0] not in {h['code'] for h in hs} or any(h['code'] != code for h in hs) else ''}{hs[-1]['text'][:300]}")
        return
    items = []
    on_page = {}
    for h in found:
        on_page.setdefault(h["page"], []).append(h)
    for code, by_text in groups.items():
        if len(by_text) > 1:
            raise SystemExit(f"{plan_id}: {code} names {len(by_text)} different actions on pages "
                             f"{[hs[0]['page'] for hs in by_text]}; give one a 'recode'")
        hs = sorted(by_text[0], key=lambda h: (h["page"], h["line"]))
        k = cur["items"].get(code)
        if k is None:
            raise SystemExit(f"{plan_id}: {code} has no curation record")
        if k.get("skip"):
            continue
        mine = {id(o) for o in hs}
        alone = [h for h in hs if all(id(o) in mine for o in on_page[h["page"]])]   # a page that shows this action only
        cards = [h for h in alone if CARD.search(pages[h["page"] - 1])]
        h = (cards or hs)[0]
        end = h["page"]
        while any(o["page"] == end + 1 for o in hs):
            end += 1
        # The card: its page(s) whole, since some layouts print the cost and time before the action's words; a page
        # that follows with no action heading on it is the card's continuation. A page shared with other actions gives none.
        card = ""
        if cards:
            card = "\n".join(pages[n - 1] for n in range(h["page"], end + 1))
            if end < len(pages) and not on_page.get(end + 1) and not re.search(r"(?i)^\s*(meta|objetivo)\b", pages[end], re.M):
                card += "\n" + pages[end]
        # the action's words, as printed on its card (or the longest reading of them in the plan's lists)
        text = h["text"] if cards else max((x["text"] for x in hs), key=len)
        for pattern, repl in cur.get("redact", {}).get(code, []):
            text = re.sub(pattern, repl, text)
        quote = " ".join(re.sub(r"\s*\(cont[^)]*\)\s*$", "", h["text"]).split()[:45])
        t = TIME.search(card[card.lower().find("tiempo estimado"):] if "tiempo estimado" in card.lower() else card) or TIME.search(card)
        lead = LEAD.search(card)
        cost = cost_of(card, k.get("cost"))
        if cost["as_stated"]:
            cost["dollars_of"] = year
        meta = re.search(rf"(?i)meta\s*#?\s*{code.split('.')[0]}\s*[:|.]\s*([^\n]{{15,}}(?:\n(?!\s*(?:objetivo|acci[oó]n))[^\n:]+)?)", "\n".join(pages[max(0, h['page'] - 3):h['page']]))
        category = re.split(r"(?i)\s*objetivos?\b", re.sub(r"\s+", " ", meta.group(1)))[0].strip()[:200] if meta and code.count(".") else None
        items.append({
            "id": f"{plan_id}:{code}", "plan": plan_id, "code": code,
            "printed_code": h["code"] if h["code"] != code else None,
            "type": k.get("type", "action"),
            "title": {"es": k["es"], "en": k["en"], "translated": "en"},
            "text": text, "lang": "es",
            "category": k.get("category") or category or None,
            "hazards": k.get("hazards") or tags(text, HAZARD, []),
            "priority": {"value": "unknown", "as_stated": None},
            # an action with its own card is one the community's work committee prioritized (the plans say so beside their
            # summary tables: "Las acciones con recuadro coloreado fueron priorizadas"); the others are proposed
            "status": {"value": "prioritized" if cards else "proposed", "as_stated": None, "as_of": str(plan["date"])},
            "cost": cost,
            "funding": {"sources_as_stated": None, "programs": [], "secured": "not_stated", "benefit_as_stated": None},
            "timeframe": {"as_stated": re.sub(r"\s+", " ", t.group(0)) if t else None, "start": None, "end": None},
            "lead": {"as_stated": re.sub(r"\s+", " ", lead.group(1)).strip()[:200] if lead and not re.match(r"\s*(?:[Tt]areas|[a-záéíóúñ])", lead.group(1)) else None},
            "places": [{"level": "municipio", "geoid": cfg["municipio"], "name": cfg["municipio_name"], "basis": "stated"}],
            "communities": [{"wcrp": cfg["community"], "basis": "plan"}],
            "named_places": k.get("named_places", []),
            "place_note": None,
            "domains": k.get("domains") or tags(text, DOMAIN, ["communities"]),
            "citation": {
                "source": f"{plan['url']}#page={h['page']}", "page": h["page"], "page_end": end,
                "printed_page": None, "source_locator": f"Acción {h['code']}" + (" (card)" if cards else " (list of actions)"),
                "quote": quote, "verification_note": None,
            },
            "extraction": {"method": "ai_assisted", "tool": "tools/plans/extract_wcrp.py", "date": today,
                           "note": "Actions found by their number in the plan's text; cost, time and parties responsible read from the action's card; "
                                   "titles, kinds and domains added by Claude (AI) from the plan's own words."},
            "review": {"status": "draft", "by": None, "date": None, "quote_check": None},
        })
    missing = sorted(set(cur["items"]) - set(groups))
    if missing:
        raise SystemExit(f"{plan_id}: curation names actions the plan text does not show: {missing}")
    common.write_draft(plan_id, items, f"Resilience actions of the {cfg['community']} community resilience plan (WCRP), drafted by "
                                       "tools/plans/extract_wcrp.py and plans_src/curation; not yet reviewed by a person.")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--list":
        for pid in args[1:]:
            extract(pid, listing=True)
    else:
        for pid in args:
            extract(pid)
