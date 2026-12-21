"""Draft the items of the 2021 Puerto Rico State Natural Hazard Mitigation Plan, Table 6-3.

    python tools/plans/extract_state_hmp.py

Table 6-3 (PDF pages 378 to 388) is printed sideways. pdfplumber finds its cells;
this script reads each cell's characters line by line in the rotated direction.
In the table each printed row is a field (goal, objective, action, agencies,
funding, period) and each column an action. Merges the titles and kinds a person
added in plans_src/curation/pr_state_hmp_2021.json and writes
plans_src/items/pr_state_hmp_2021.json. Then run verify.py.
"""
import datetime
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

PLAN = "pr_state_hmp_2021"
FIRST, LAST = 378, 388
NOTE_PAGE = 388  # "(*) These actions were partially or not completed in the 2016 PRSNHMP."
FIELDS = (("DEVELOP", "period"), ("FUNDING", "funding"), ("RESPONSIBLE", "agencies"),
          ("ACTION", "action"), ("OBJECTIVE", "objective"), ("GOAL", "goal"))
PROGRAMS = (("cdbg-mit", "cdbg_mit"), ("cdbg_mit", "cdbg_mit"), ("cdbg-dr", "cdbg_dr"), ("hmgp", "fema_hmgp"),
            ("empg", "fema_empg"), ("nfip", "fema_nfip"), ("usace", "usace"), ("epa", "epa"), ("noa ", "noaa"),
            ("fish & wildlife", "usfws"), ("state funds", "state"), ("municipalit", "municipal"),
            ("rural development", "usda_rural_development"), ("ppdr", "fema_pdm"), ("earthquake", "earthquake_program"))


def lines(page, bbox):
    """The text of a cell printed sideways, one string per printed line, top line first."""
    x0, top, x1, bottom = bbox
    by_line = defaultdict(list)
    for ch in page.chars:
        # the table is printed sideways; the note under it (upright) is not part of any cell
        if not ch.get("upright") and x0 <= ch["x0"] <= x1 and top <= ch["top"] <= bottom:
            by_line[round(ch["x0"] / 3)].append(ch)
    out = []
    for key in sorted(by_line):
        s, prev = "", None
        for ch in sorted(by_line[key], key=lambda c: -c["top"]):
            if prev is not None and prev["top"] - ch["bottom"] > 1.2:
                s += " "
            s += ch["text"]
            prev = ch
        out.append(s.strip())
    return out


def join(ls):
    """Lines of a cell into running text: words split with a hyphen at a line end are joined."""
    t = ""
    for ln in ls:
        ln = ln.strip()
        if not ln:
            continue
        if t.endswith("-") and not t.endswith(" -"):
            t = t[:-1] + ln
        else:
            t = (t + " " + ln).strip()
    return re.sub(r"\s+", " ", t)


# The note under the table on PDF page 388 is printed sideways too and runs into the cells of
# the last column; these are its fragments (the full note is cited in status.as_stated).
NOTE_BITS = (r"\s*in the 2016 PRSNHMP\. The Steering Co.*$", r"\s*mmittee determined t.*$")


def clean(text):
    for rx in NOTE_BITS:
        text = re.sub(rx, "", text)
    return text.strip()


def main():
    plan = common.register()[PLAN]
    cur = json.loads((common.ROOT / "plans_src/curation" / f"{PLAN}.json").read_text("utf8"))["items"]
    acts, goals, objectives = [], {}, {}
    with pdfplumber.open(common.pdf_path(plan)[0]) as pdf:
        for pno in range(FIRST - 1, LAST):
            page = pdf.pages[pno]
            for table in page.find_tables():
                fields = {}
                for row in table.rows:
                    cells = [lines(page, c) if c else [] for c in row.cells]
                    head = " ".join(cells[0]).upper()
                    key = next((k for word, k in FIELDS if word in head), None)
                    if key:
                        fields[key] = cells[1:]
                for i, cell in enumerate(fields.get("action", [])):
                    get = lambda k: fields.get(k, [])[i] if i < len(fields.get(k, [])) else []
                    for key, store in (("goal", goals), ("objective", objectives)):
                        t = join(get(key))
                        m = re.match(r"(?:Goal|Objective)\s*(\d+(?:\.\d+)?)", t)
                        if m:
                            store[m.group(1).rstrip(".")] = t
                    acts.append({"page": pno + 1, "action": cell, "agencies": get("agencies"),
                                 "funding": get("funding"), "period": get("period")})
    today = datetime.date.today().isoformat()
    out = []
    for a in acts:
        text = clean(join(a["action"]))
        m = re.match(r"Action (\d+\.\d+\.\d+)\.?\s*(\(\*\))?\s*(.*)", text)
        code, carried, body = m.group(1), bool(m.group(2)), m.group(3).strip()
        k = cur[code]
        if any("•" in ln for ln in a["agencies"]):
            agencies = [re.sub(r"\s+", " ", x).strip(" •") for x in re.split(r"•", clean(join(a["agencies"]))) if x.strip(" •")]
        else:  # one agency a line, no bullets; a line in parentheses belongs to the line before
            agencies = []
            for ln in (x.strip() for x in a["agencies"] if x.strip()):
                if ln.startswith("(") and agencies:
                    agencies[-1] += " " + ln
                else:
                    agencies.append(ln)
        funding = [f.strip() for f in a["funding"] if f.strip()]
        funding_text = join(a["funding"])
        period = join(a["period"]) or None
        if period and period.startswith("Continuou"):
            period = "Continuous"  # one cell is cut at the page edge ("Continuou")
        quote = " ".join(body.split()[:30])
        out.append({
            "id": f"{PLAN}:{code}",
            "plan": PLAN,
            "code": code,
            "type": k["type"],
            "title": {"en": k["en"], "es": k["es"], "translated": "es"},
            "text": body,
            "lang": "en",
            "category": objectives.get(".".join(code.split(".")[:2])),
            "goal": goals.get(code.split(".")[0]),
            "hazards": ["all"],
            "priority": {"value": "unknown", "as_stated": None},
            "status": {"value": "proposed", "as_of": "2021-08",
                       "as_stated": ("Marked (*): partially or not completed in the 2016 plan and carried into this update."
                                     if carried else "New or continuing action of the 2021 update.")},
            "cost": {"usd": None, "dollars_of": None, "kind": None, "as_stated": None},
            "funding": {"sources_as_stated": funding_text or None,
                        "programs": sorted({tag for needle, tag in PROGRAMS if needle in funding_text.lower()}),
                        "secured": "not_stated", "benefit_as_stated": None},
            "timeframe": {"as_stated": period, "start": None, "end": None},
            "lead": {"as_stated": "; ".join(agencies) or None},
            "places": [{"level": "island", "geoid": "72", "name": "Puerto Rico", "basis": "stated"}],
            "named_places": [],
            "place_note": None,
            "domains": ["hazards"],
            "citation": {
                "source": f"{plan['url']}#page={a['page']}",
                "page": a["page"],
                "page_end": a["page"],
                "printed_page": str(a["page"] - plan["page_offset"]),
                "source_locator": f"Table 6-3, Action {code}",
                "quote": quote,
                "verification_note": None,
            },
            "extraction": {"method": "ai_assisted", "tool": "tools/plans/extract_state_hmp.py", "date": today,
                           "note": "Sideways table cells read with pdfplumber; titles and kinds added by Claude (AI) from the plan's own words. Table 6-3 gives no cost and no priority level for each action."},
            "review": {"status": "draft", "by": None, "date": None, "quote_check": None},
        })
    if len(out) != len(cur):
        raise SystemExit(f"{len(out)} actions read, {len(cur)} curated")
    common.write_draft(PLAN, out, "Actions of Table 6-3. Draft: verify.py checks each quote on its page; a person reviews each item before review.status becomes 'reviewed'.")


if __name__ == "__main__":
    main()
