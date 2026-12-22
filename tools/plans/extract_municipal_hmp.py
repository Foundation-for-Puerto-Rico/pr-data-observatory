"""Draft the items of a municipal hazard mitigation plan's action plan (chapter 6).

    python tools/plans/extract_municipal_hmp.py <plan_id> [<plan_id> ...]

For any plan of plans_src/plans.json whose "extract" block names this tool. The block gives the
PDF pages of the action plan tables, the municipio, the year of the status column ("Estado de su
implementación al ...") and the six tables. hmp_tables.py reads the tables; this script maps the
plan's words for status, priority and hazard to the register's lists and merges what a person
added in plans_src/curation/<plan_id>.json (titles, kind of item, places, text left out).
Writes plans_src/items/<plan_id>.json. Then run verify.py.

The Trujillo Alto plan has its own script (extract_trujillo_hmp.py), written first; hmp_tables.py
reads its tables to the same text, field by field.
"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
import hmp_tables  # noqa: E402

HAZARD = [("inundaci", "flood"), ("marejada", "storm_surge"), ("nivel del mar", "sea_level_rise"), ("erosi", "coastal_erosion"),
          ("deslizamiento", "landslide"), ("terremoto", "earthquake"), ("sismo", "earthquake"), ("licuaci", "earthquake"),
          ("tsunami", "tsunami"), ("vientos", "wind"), ("sequ", "drought"), ("incendio", "fire"), ("todo", "all")]
PRIORITY = {"alta": "high", "moderada a alta": "medium_high", "moderada": "medium", "mediana": "medium", "moderado": "medium",
            "baja": "low"}

# The plan's words for the state of an action, read in this order on the first sentence of the cell and then on the whole cell.
STATUS = [
    ("in_progress", r"parcial|iniciad[oa] pero no"),
    ("proposed", r"no (?:fue |ha sido |se ha |se )?complet|sin complet"),
    ("dropped", r"se eliminar[aá] (?:esta|la) (?:estrategia|acci)"),
    ("done", r"^complet|fue completad|se complet|fue construid|ya se hicieron"),
    ("dropped", r"descartad|se recomienda eliminar|no se trabajar"),
    ("funded", r"aprobado por fema|(?<!a )fondos (?:asignados|aprobados)"),
    ("under_evaluation", r"evaluaci|evaluand|en estudio|se solicit|sometid|en espera|identificaci[oó]n de fondos|se va a solicitar|someter|"
                         r"an[aá]lisis (?:de )?costo"),
    ("prioritized", r"incluid[oa] en el programa|en programaci|programaci[oó]n (?:por|y)"),
    ("in_progress", r"en proceso|en construcci|se est[aá] trabajando|en dise[nñ]o|se mantiene|continu|se realiza anualmente|"
                    r"se hace a trav|se reconstruyeron|se realizaron|trabajos de"),
    ("proposed", r"no se ha realizado|no completad|pendiente|nueva en esta|se a[nñ]ade|nueva acci|estrategia nueva|se documenta nueva|"
                 r"identificar fondos"),
]


HAZARD_WORDS = (r"Todos los (?:peligros|riesgos)|Marejadas? cicl[oó]nicas?|Deslizamientos? de terrenos?|Deslizamientos?|Inundaci[oó]n(?:es)?|"
                r"Terremotos?|Tsunamis?|Vientos fuertes|Sequ[ií]a|Incendios forestales|Erosi[oó]n costera|Suelos|Expansivos|Licuefacci[oó]n|Cambio clim[aá]tico")
KEEP_BEFORE = {"de", "del", "contra", "por", "ante", "a", "al", "sobre", "y", "e", "o", "u", "su", "sus"}


def split_hazards(desc, haz):
    """When the hazard cell reads empty, the hazard words of a row are mixed into its description ("para prohibir el desarrollo
    Inundaciones ilegal"). Take out a capitalized hazard word inside a sentence unless the word before it makes it part of the
    text ("Alerta de Tsunami", "Riesgo a Inundación"), or it is followed by the same word in lower case."""
    if (haz or "").strip():
        return desc, haz
    found = []

    def take(m):
        before = desc[:m.start()].rstrip()
        prev = re.findall(r"[\wáéíóúñ]+$", before.lower())
        nxt = desc[m.end():].lstrip()
        same = nxt.lower().startswith(m.group(0).lower()[:6])
        if not before or before.endswith((".", ":", ";", "(", "-", "–")) or (prev and prev[0] in KEEP_BEFORE and not same):
            return m.group(0)
        found.append(m.group(0))
        return ""
    out = re.sub(r"(?<![\wáéíóúñ])(?:" + HAZARD_WORDS + r")(?![\wáéíóúñ])", take, desc)
    return (re.sub(r"\s{2,}", " ", out).replace(" ,", ",").strip(), " ".join(found)) if found else (desc, haz)


def status(text):
    t = (text or "").lower()
    t = re.sub(r"^al? 20\d\d:\s*", "", t)
    first = re.split(r"(?<=[.;])\s", t, maxsplit=1)[0]
    for part in (first, t):
        for value, pattern in STATUS:
            if re.search(pattern, part):
                return value
    return "unknown"


def hazards(text):
    t = (text or "").lower().replace(" ", "")   # "Deslizamient o": a word cut inside a narrow cell
    found = sorted({tag for needle, tag in HAZARD if needle.replace(" ", "") in t})
    return found or ["other"]


def programs(text):
    t, out = (text or "").lower(), set()
    for needle, tag in ((r"cdbg-?r?-dr", "cdbg_dr"), (r"cdbg-mit", "cdbg_mit"), (r"\bhm?p?gp\b|\bhgmp\b", "fema_hmgp"), (r"\b404\b", "fema_hmgp"),
                        (r"\b406\b|asistencia p[uú]blica", "fema_pa"), (r"\bbric\b", "fema_bric"), (r"\bfma\b", "fema_fma"),
                        (r"\bpdm\b|pre-disaster", "fema_pdm"), (r"city rev", "cdbg_dr_city_revitalization"), (r"\bepa\b", "epa"),
                        (r"\bnrcs\b", "usda_nrcs"), (r"\bnoaa\b|sea grant", "noaa"), (r"pesca y vida silvestre", "usfws"),
                        (r"municipal", "municipal"), (r"operacionales", "municipal"), (r"locales", "municipal"), (r"estatal", "state"),
                        (r"federal", "federal_unspecified"), (r"privad", "private"), (r"\bdrna\b", "dnrea"),
                        (r"cuerpo de ingenieros|\busace\b", "usace")):
        if re.search(needle, t):
            out.add(tag)
    if "fema" in t and not out & {"fema_hmgp", "fema_pa", "fema_bric", "fema_fma", "fema_pdm"}:
        out.add("fema")
    if re.search(r"\bcdbg\b(?!-)", t) and not out & {"cdbg_dr", "cdbg_mit"}:
        out.add("hud")
    return sorted(out)


def timeframe(text):
    years = [int(y) for y in re.findall(r"20\d\d", text or "")]
    return {"as_stated": text, "start": min(years) if years else None, "end": max(years) if years else None}


FIGURE = r"\$\s?[\d,]+(?:\.\d+)?(?:\s*(?:millones|million))?"
LABELLED = (r"Costo[^$\d]{0,60}?(?:20\d\d:?\s*)?"
            r"(\$\s?\d[\d,]*(?:(?<=,)\s\d{3}[\d,]*)?(?:\.\d+)?(?:\s*(?:millones|million))?|\d{1,3}(?:,\d{3})+(?:\.\d+)?)")


def dollars_year(text):
    """The year a cost is stated in, when the cell says it: 'Costo a 2015', 'Costo estimado 2020:', '(..., Plan 2015)'."""
    m = re.search(r"Costo[^$\d]{0,30}?(20\d\d)|Plan (20\d\d)\)", text or "")
    return int(m.group(1) or m.group(2)) if m else None


def amount(figure):
    """The figure as common.money reads it: "$15, 000,000.00" (a space after a comma) and "$7,000.000" (a period for the
    last comma, three digits after it) are one figure each, as the plan's other cells show."""
    f = re.sub(r"\s+", "", figure.lstrip("$ ")).replace("millones", "million")
    f = re.sub(r"^(\d{1,3}(?:,\d{3})+)\.(\d{3})$", r"\1,\2", f)
    return f


def cost_of(funds, how=None):
    """The cost a 'Posibles fuentes de fondos/Valor' cell states: (usd, kind, text as stated).

    By default the first dollar figure after 'Costo' (estimado, aproximado ...). The curation file says
    when the cell is not one total: 'unit_cost' (per structure, per sign, per square meter: no total)
    or 'sum_of_parts' (two or more figures for parts of one action, added here)."""
    funds = re.sub(r"(\.\d) (\d)\b", r"\1\2", funds or "")   # "$5,317,002.3 7": a cent digit on the next line
    funds = re.sub(r"(?:cada )?\$\s?1(?:\.00)? que se invierte en (?:la )?mitigaci[oó]n,? ahorra[^.]*?\$\s?\d+(?:\.\d+)?[^.]*\.?", "", funds)   # not a cost
    m = re.search(LABELLED, funds)
    if not m:
        # no 'Costo' label: a figure in the cell ("Program $487,391.88", "$30-$50 millones")
        m = re.search(FIGURE + r"(?:\s*[-–]\s*" + FIGURE + ")?", funds)
        if not m or (how or {}).get("kind") == "none":
            return None, None, None, None
        text = funds[m.start():].strip()
        r = re.match(r"\$\s?([\d.,]+)\s*[-–]\s*\$\s?([\d.,]+)\s*(?:millones|million)", text)
        if r:   # "$30-$50 millones": both ends in millions
            return [round(float(x.replace(",", "")) * 1_000_000) for x in r.groups()] + ["estimate", text]
        low, high = common.money_range(m.group(0).replace("millones", "million"))
        return low, high, "estimate", text
    text = funds[m.start():].strip()
    kind = (how or {}).get("kind", "estimate")
    if kind == "unit_cost":
        return None, None, kind, text
    if kind == "sum_of_parts":
        figures = re.findall(FIGURE, text)[:(how or {}).get("parts")]
        return sum(common.money(f.replace("millones", "million")) for f in figures), None, kind, text
    return common.money("$" + amount(m.group(1))), None, kind, text


def extract(plan_id):
    reg = common.register()
    plan = reg[plan_id]
    cfg = plan["extract"]
    muni, muni_name = cfg["municipio"], cfg["municipio_name"]
    cur = json.loads((common.ROOT / "plans_src/curation" / f"{plan_id}.json").read_text("utf8"))
    xw = json.loads((common.ROOT / "site/data/geo/crosswalk.json").read_text("utf8"))
    barrios = {r[3]: r[0] for r in xw["units"]["barrio"] if r[1] == muni}
    path, _ = common.pdf_path(plan)
    raw = hmp_tables.rows(path, cfg["pages"][0], cfg["pages"][1])
    today = datetime.date.today().isoformat()
    seen, out = {}, []
    for it in raw:
        it["desc"], it["haz"] = split_hazards(it["desc"], it["haz"])
        printed = it["code"]
        code = cur.get("recode", {}).get(f"{it['page']}:{printed}", printed)
        if code in seen:
            raise SystemExit(f"{plan_id}: {code} twice (pages {seen[code]} and {it['page']}); give one a 'recode'")
        seen[code] = it["page"]
        k = cur["items"].get(code)
        if k is None:
            raise SystemExit(f"{plan_id}: {code} has no curation record")
        if k.get("skip"):
            continue
        # Text to leave out (names of residents, private homes) is named by a pattern, so that no file holds it.
        # A pattern applies to the description and to the status cell; the quote starts after the last one in the description,
        # or, when more text comes before the first one (a house number or coordinates near the end of the cell), ends there.
        text, after, before, state = it["desc"], None, None, it["state"]
        for pattern, repl in cur.get("redact", {}).get(code, []):
            m = re.search(pattern, it["desc"])
            if not m and not re.search(pattern, state):
                raise SystemExit(f"{plan_id} {code}: the text to leave out was not found")
            text, state = re.sub(pattern, repl, text), re.sub(pattern, repl, state)
            ms = list(re.finditer(pattern, it["desc"]))
            if ms:
                end = max(ms[-1].end(), len(it["desc"]) - len(after)) if after is not None else ms[-1].end()
                after = it["desc"][end:]
                before = it["desc"][:ms[0].start()] if before is None else it["desc"][:min(ms[0].start(), len(before))]
        funds_cell = it["funds"]
        cost, cost_high, cost_kind, cost_text = cost_of(funds_cell, k.get("cost"))
        funds_text = re.split(r"\s*(?:Costo|Beneficio)[^:]{0,20}:", funds_cell)[0].strip(" ;,")
        if cost_text and cost_text in funds_text:
            funds_text = funds_text.replace(cost_text, "").strip(" ;,")
        benefit = funds_cell.split("Beneficio:", 1)[1].strip() if "Beneficio:" in funds_cell else None
        if benefit and "Costo" in benefit:
            benefit = re.split(r"\s*Costo[^:]{0,20}:", benefit)[0].strip()
        places = [{"level": "municipio", "geoid": muni, "name": muni_name, "basis": "stated"}]
        named, notes = list(k.get("named", [])), []
        for b in k.get("barrios", []):
            if b in barrios:
                places.append({"level": "barrio", "geoid": barrios[b], "name": b, "basis": "stated"})
            else:
                named.append(b)
                notes.append(f"The plan calls {b} a barrio; it is not one of the Census barrios, so the item is placed in the municipio.")
        prefix = code.split("-")[0]
        table, category = cfg["tables"][prefix]
        if after is not None and before and len(before.split()) > len(after.split()):
            quote = " ".join(before.strip(" ,.;").split()[-30:])
        else:
            after = text if after is None else after
            quote = " ".join(after.strip(" ,.;").split()[:30])
        if k.get("quote_words"):   # a shorter quote, where the text tools interleave a neighbouring column further on
            quote = " ".join(quote.split()[:k["quote_words"]])
        st = status(state)
        out.append({
            "id": f"{plan_id}:{code}",
            "plan": plan_id,
            "code": code,
            "printed_code": printed if printed != code else None,
            "type": k["type"],
            "title": {"es": k["es"], "en": k["en"], "translated": "en"},
            "text": text,
            "lang": "es",
            "category": category,
            "hazards": hazards(it["haz"]),
            "priority": {"value": PRIORITY.get(it["pri"].lower().strip(), "unknown"), "as_stated": it["pri"]},
            "status": {"value": st, "as_stated": state, "as_of": cfg["status_as_of"]},
            "cost": {"usd": cost, "usd_high": cost_high,
                     "dollars_of": (dollars_year(cost_text) or int(cfg.get("dollars_of", cfg["status_as_of"]))) if cost else None, "kind": cost_kind, "as_stated": cost_text},
            "funding": {"sources_as_stated": funds_text, "programs": programs(funds_text + " " + (cost_text or "")),
                        "secured": "approved" if st == "funded" else "not_stated", "benefit_as_stated": benefit},
            "timeframe": timeframe(it["when"]),
            "lead": {"as_stated": it["dept"]},
            "places": places,
            "named_places": named,
            "place_note": " ".join(notes + ([k["place_note"]] if k.get("place_note") else [])) or None,
            "domains": ["hazards"],
            "citation": {
                "source": f"{plan['url']}#page={it['page']}",
                "page": it["page"],
                "page_end": it["page_end"],
                "printed_page": str(it["page"] - plan["page_offset"]),
                "source_locator": f"{table}, {printed}",
                "quote": quote,
                "verification_note": None,
            },
            "extraction": {"method": "ai_assisted", "tool": "tools/plans/extract_municipal_hmp.py", "date": today,
                           "note": "Table read with tools/plans/hmp_tables.py; titles, kinds and places added by Claude (AI) from the plan's own words."},
            "review": {"status": "draft", "by": None, "date": None, "quote_check": None},
        })
    common.write_draft(plan_id, out, f"Items of the action plan ({cfg['tables']['P'][0]} to {cfg['tables'][list(cfg['tables'])[-1]][0]}). "
                                     "Draft: verify.py checks each quote on its page; a person reviews each item before review.status becomes 'reviewed'.")


if __name__ == "__main__":
    for pid in sys.argv[1:]:
        extract(pid)
