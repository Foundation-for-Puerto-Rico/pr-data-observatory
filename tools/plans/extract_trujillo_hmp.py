"""Draft the items of the Trujillo Alto hazard mitigation plan (2021), Tables 70 to 75.

    python tools/plans/extract_trujillo_hmp.py

Reads the action plan tables of chapter 6 (PDF pages 246 to 267) with pdfplumber,
joins the rows that continue on the next page, maps the plan's words for status,
priority and hazard to the register's lists, and merges what a person added in
plans_src/curation/trujillo_alto_hmp_2021.json (titles, kind of item, places).
Writes plans_src/items/trujillo_alto_hmp_2021.json. Then run verify.py.
"""
import datetime
import json
import re
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

PLAN = "trujillo_alto_hmp_2021"
FIRST, LAST = 246, 267
MUNI = "72139"
CODE = re.compile(r"^(P|PP|PRN|PE|SE|EPC)-\d+$")
TABLES = {"P": ("Tabla 70", "Prevención"), "PP": ("Tabla 71", "Protección de la propiedad"),
          "PRN": ("Tabla 72", "Protección de los recursos naturales"), "PE": ("Tabla 73", "Proyectos estructurales"),
          "SE": ("Tabla 74", "Servicios de emergencia"), "EPC": ("Tabla 75", "Educación y concientización pública")}
HAZARD = {"inundación": "flood", "inundaciones": "flood", "deslizamiento": "landslide", "sequía": "drought",
          "vientos fuertes": "wind", "todos": "all"}
PRIORITY = {"alta": "high", "moderada": "medium", "mediana": "medium", "baja": "low"}


def status(text):
    """The plan's 'Estado de su implementación al 2021' in the register's words."""
    t = text.lower()
    if t.startswith("completado"):
        return "done"
    if "no se trabajará" in t:
        return "dropped"
    if "aprobado por fema" in t:
        return "funded"
    if "en diseño" in t:
        return "in_progress"
    if "evalua" in t or "evalúa" in t or "someter" in t:
        return "under_evaluation"
    if "no completada" in t or "estrategia nueva" in t:
        return "proposed"
    return "unknown"


def programs(text):
    """The funding programs a 'Posibles fuentes de fondos' cell names, in the register's words."""
    t, out = text.lower(), set()
    for needle, tag in (("cdbg-dr", "cdbg_dr"), ("hmgp", "fema_hmgp"), ("404", "fema_hmgp"), ("city rev", "cdbg_dr_city_revitalization"),
                        ("epa", "epa"), ("operacionales", "municipal"), ("locales", "municipal"), ("federales", "federal_unspecified"),
                        ("rural", "rural_unspecified"), ("drna", "dnrea")):
        if needle in t:
            out.add(tag)
    if "fema" in t and not out & {"fema_hmgp"}:
        out.add("fema")
    return sorted(out)


def timeframe(text):
    years = [int(y) for y in re.findall(r"20\d\d", text)]
    return {"as_stated": text, "start": min(years) if years else None, "end": max(years) if years else None}


def rows():
    out = []
    with pdfplumber.open(common.pdf_path(common.register()[PLAN])[0]) as pdf:
        for pno in range(FIRST - 1, LAST):
            for table in pdf.pages[pno].extract_tables():
                for r in table:
                    cells = [re.sub(r"\s+", " ", (c or "").replace("\n", " ")).strip() for c in r]
                    # a hyphen at the end of a line inside a cell: "CDBG- DR", "PR- 852", "costo- efectiva"
                    cells = [re.sub(r"(\S)- (\S)", r"\1-\2", c) for c in cells]
                    if len(cells) >= 8:
                        out.append((pno + 1, cells))
    return out


def main():
    cur = json.loads((common.ROOT / "plans_src/curation" / f"{PLAN}.json").read_text("utf8"))
    xw = json.loads((common.ROOT / "site/data/geo/crosswalk.json").read_text("utf8"))
    barrios = {r[3]: r[0] for r in xw["units"]["barrio"] if r[1] == MUNI}
    items, last = [], None
    for page, c in rows():
        # Columns: code, (empty), description, hazards, priority, department, funds/value, timeframe, status
        code = c[0]
        if CODE.match(code):
            o = 2 if c[1] == "" else 1   # some pages have an empty column after the code
            desc, haz, pri, dept, funds, when, state = c[o:o + 7]
            last = {"code": code, "page": page, "page_end": page, "desc": desc, "haz": haz, "pri": pri,
                    "dept": dept, "funds": funds, "when": when, "state": state}
            items.append(last)
        elif last and code == "" and len(c) >= 9 and any(c[2:8]) and not c[2].startswith("Descripción"):
            # a row that continues the last item on the next page
            last["page_end"] = page
            for key, val in (("desc", c[2]), ("dept", c[5]), ("funds", c[6])):
                if val:
                    last[key] = (last[key] + " " + val).strip()
    out = []
    today = datetime.date.today().isoformat()
    plan = common.register()[PLAN]
    for it in items:
        code = it["code"]
        k = cur["items"].get(code)
        if k is None:
            raise SystemExit(f"{code}: no curation record")
        text = it["desc"]
        # Text to leave out is named by a pattern, so that the public file never holds it.
        after = None
        for pattern, new in cur["redact"].get(code, []):
            m = re.search(pattern, it["desc"])
            if not m:
                raise SystemExit(f"{code}: the text to leave out was not found")
            text = re.sub(pattern, new, text)
            after = it["desc"][m.end():]
        cost = common.money(it["funds"]) if "Costo estimado" in it["funds"] else None
        funds_text = re.split(r"\s*(?:Costo estimado|Beneficio):", it["funds"])[0].strip()
        benefit = it["funds"].split("Beneficio:", 1)[1].strip() if "Beneficio:" in it["funds"] else None
        places = [{"level": "municipio", "geoid": MUNI, "name": "Trujillo Alto", "basis": "stated"}]
        named, notes = list(k.get("named", [])), []
        for b in k.get("barrios", []):
            if b in barrios:
                places.append({"level": "barrio", "geoid": barrios[b], "name": b, "basis": "stated"})
            else:
                named.append(b)
                notes.append(f"The plan calls {b} a barrio; it is not one of the Census barrios, so the item is placed in the municipio.")
        table, category = TABLES[code.split("-")[0]]
        # The quote: the description as printed, up to 30 words, without any text left out.
        # (after any text left out, so that the quote never holds it)
        after = text if after is None else after
        quote = " ".join(after.strip(" ,").split()[:30])
        out.append({
            "id": f"{PLAN}:{code}",
            "plan": PLAN,
            "code": code,
            "type": k["type"],
            "title": {"es": k["es"], "en": k["en"], "translated": "en"},
            "text": text,
            "lang": "es",
            "category": category,
            "hazards": sorted({HAZARD.get(h.strip().lower(), "other") for h in it["haz"].split(",")}),
            "priority": {"value": PRIORITY.get(it["pri"].lower(), "unknown"), "as_stated": it["pri"]},
            "status": {"value": status(it["state"]), "as_stated": it["state"], "as_of": "2021"},
            "cost": {"usd": cost, "dollars_of": 2021 if cost else None, "kind": "estimate" if cost else None,
                     "as_stated": it["funds"].split("Costo estimado:", 1)[1].strip() if cost else None},
            "funding": {"sources_as_stated": funds_text, "programs": programs(funds_text), "secured": "approved" if status(it["state"]) == "funded" else "not_stated",
                        "benefit_as_stated": benefit},
            "timeframe": timeframe(it["when"]),
            "lead": {"as_stated": it["dept"]},
            "places": places,
            "named_places": named,
            "place_note": " ".join(notes) or None,
            "domains": ["hazards"],
            "citation": {
                "source": f"{plan['url']}#page={it['page']}",
                "page": it["page"],
                "page_end": it["page_end"],
                "printed_page": str(it["page"] - plan["page_offset"]),
                "source_locator": f"{table}, {code}",
                "quote": quote,
                "verification_note": None,
            },
            "extraction": {"method": "ai_assisted", "tool": "tools/plans/extract_trujillo_hmp.py", "date": today,
                           "note": "Table cells read with pdfplumber; titles, kinds and places added by Claude (AI) from the plan's own words."},
            "review": {"status": "draft", "by": None, "date": None, "quote_check": None},
        })
    common.write_draft(PLAN, out, "Items of the action plan (Tables 70 to 75). Draft: verify.py checks each quote on its page; a person reviews each item before review.status becomes 'reviewed'.")


if __name__ == "__main__":
    main()
