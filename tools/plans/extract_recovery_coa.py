"""Draft the Economic (ECN) courses of action of the 2018 economic and disaster recovery plan.

    python tools/plans/extract_recovery_coa.py

The plan prints each course of action as a card in one of two columns: code,
heading, description, then 'Potential benefits', 'Potential upfront costs',
'Potential recurring costs', 'Potential total costs', 'Potential funder(s)' and
'Potential implementer(s)'. A card can appear several times (once for each
objective it serves); the first appearance is cited. Merges what a person added
in plans_src/curation/pr_recovery_plan_2018.json and writes
plans_src/items/pr_recovery_plan_2018.json. Then run verify.py.
"""
import datetime
import json
import re
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

PLAN = "pr_recovery_plan_2018"
SECTOR = "ECN"
LABELS = ("Potential benefits", "Potential upfront costs", "Potential recurring costs",
          "Potential total costs", "Potential funder(s)", "Potential implementer(s)")
FUNDERS = (("cdbg-dr", "cdbg_dr"), ("doc eda", "eda"), ("usda", "usda"), ("pa,", "fema_pa"), ("fema", "fema"),
           ("private insurance", "private_insurance"), ("opportunity zone", "opportunity_zones"),
           ("new markets tax credits", "nmtc"), ("pridco", "pridco"), ("multiple federal", "federal_unspecified"),
           ("dol", "dol"), ("sba", "sba"), ("hud", "hud"), ("private", "private"), ("gpr", "pr_government"),
           ("philanthrop", "philanthropy"), ("foundation", "philanthropy"))


def cards(pdf):
    """{code: (pdf page, heading, body)} for the first appearance of each card of the sector.

    The plan sets the code in Quatro-Bold 10 pt, the heading in Quatro-Black 12 pt and the
    text in 9 pt; the words of one column are read in order and split by font.
    """
    found = {}
    for pno, page in enumerate(pdf.pages):
        text = page.extract_text() or ""
        if f"{SECTOR} " not in text or "Potential" not in text:
            continue
        w = page.width
        for x0, x1 in ((0, w / 2), (w / 2, w)):
            words = page.crop((x0, 0, x1, page.height)).extract_words(extra_attrs=["fontname", "size"])
            cur = None
            for i, wd in enumerate(words):
                nxt = words[i + 1]["text"] if i + 1 < len(words) else ""
                if wd["text"] == SECTOR and "Bold" in wd["fontname"] and round(wd["size"]) == 10 and nxt.isdigit():
                    cur = {"code": f"{SECTOR} {nxt}", "head": [], "body": [], "skip": 1}
                    if cur["code"] not in found:
                        found[cur["code"]] = (pno + 1, cur)
                    continue
                if cur is None:
                    continue
                if cur["skip"]:
                    cur["skip"] -= 1
                    continue
                if round(wd["size"]) == 10 and "Bold" in wd["fontname"]:
                    cur = None  # the code of a card of another sector
                    continue
                if "Black" in wd["fontname"] and round(wd["size"]) >= 11:
                    cur["head"].append(wd["text"])
                elif round(wd["size"]) == 9:
                    cur["body"].append(wd["text"])
    return {c: (pg, " ".join(v["head"]), " ".join(v["body"])) for c, (pg, v) in found.items()}


def fields(body):
    """Split a card into heading+description and its labelled fields."""
    pos = [(body.find(lab + ":"), lab) for lab in LABELS]
    pos = sorted(p for p in pos if p[0] >= 0)
    desc = body[:pos[0][0]].strip()
    out = {}
    for j, (start, lab) in enumerate(pos):
        end = pos[j + 1][0] if j + 1 < len(pos) else len(body)
        out[lab] = re.sub(r"\s+", " ", body[start + len(lab) + 1:end]).strip()
    return desc, out


def main():
    plan = common.register()[PLAN]
    cur = json.loads((common.ROOT / "plans_src/curation" / f"{PLAN}.json").read_text("utf8"))["items"]
    xw = json.loads((common.ROOT / "site/data/geo/crosswalk.json").read_text("utf8"))
    munis = {r[2]: r[0] for r in xw["units"]["municipio"]}
    barrios = {(r[1], r[3]): r[0] for r in xw["units"]["barrio"]}
    with pdfplumber.open(common.pdf_path(plan)[0]) as pdf:
        found = cards(pdf)
    today = datetime.date.today().isoformat()
    out = []
    for code in sorted(found, key=lambda c: int(c.split()[1])):
        page, head, body = found[code]
        desc, f = fields(body)
        k = cur[code]
        title = re.sub(r"(\w)- (\w)", r"\1-\2", head)
        desc = re.sub(r"(\w)- (\w)", r"\1-\2", desc)
        total = f.get("Potential total costs", "")
        places = []
        for p in k.get("places", []):
            if p["level"] == "municipio":
                places.append({"level": "municipio", "geoid": munis[p["name"]], "name": p["name"], "basis": p["basis"]})
            else:
                mg = munis[p["muni"]]
                places.append({"level": "municipio", "geoid": mg, "name": p["muni"], "basis": p["basis"]})
                places.append({"level": "barrio", "geoid": barrios[(mg, p["name"])], "name": p["name"], "basis": p["basis"]})
        if not places:
            places = [{"level": "island", "geoid": "72", "name": "Puerto Rico", "basis": "stated"}]
        funders = f.get("Potential funder(s)", "")
        usd, usd_high = common.money_range(total) if total and not total.startswith("—") else (None, None)
        out.append({
            "id": f"{PLAN}:{code.replace(' ', '-')}",
            "plan": PLAN,
            "code": code,
            "type": k["type"],
            "title": {"en": title, "es": k["es"], "translated": "es"},
            "text": desc,
            "lang": "en",
            "category": "Economic sector courses of action",
            "hazards": [],
            "priority": {"value": "unknown", "as_stated": None},
            "status": {"value": "proposed", "as_of": "2018-08",
                       "as_stated": "Course of action proposed in the plan; the plan does not track its progress."},
            "cost": {"usd": usd, "usd_high": usd_high, "dollars_of": 2018 if usd else None, "kind": "estimate" if usd else None,
                     "as_stated": total or None,
                     "upfront_as_stated": f.get("Potential upfront costs"),
                     "recurring_as_stated": f.get("Potential recurring costs")},
            "funding": {"sources_as_stated": funders if funders not in ("", "—") else None,
                        "programs": sorted({tag for needle, tag in FUNDERS if needle in funders.lower() + ","}),
                        "secured": "not_stated", "benefit_as_stated": f.get("Potential benefits")},
            "timeframe": {"as_stated": None, "start": None, "end": None},
            "lead": {"as_stated": f.get("Potential implementer(s)") if f.get("Potential implementer(s)") not in ("", "—") else None},
            "places": places,
            "named_places": [],
            "place_note": " ".join(p.get("note", "") for p in k.get("places", []) if p.get("note")) or None,
            "domains": ["economy"],
            "citation": {
                "source": f"{plan['url']}#page={page}",
                "page": page,
                "page_end": page,
                "printed_page": None,
                "source_locator": f"Detailed actions, {code}",
                "quote": " ".join(desc.split()[:30]),
                "verification_note": None,
            },
            "extraction": {"method": "ai_assisted", "tool": "tools/plans/extract_recovery_coa.py", "date": today,
                           "note": "Card text read with pdfplumber, one column at a time; Spanish titles, kinds and places added by Claude (AI) from the plan's own words."},
            "review": {"status": "draft", "by": None, "date": None, "quote_check": None},
        })
    if len(out) != len(cur):
        raise SystemExit(f"{len(out)} courses of action read, {len(cur)} curated")
    common.write_draft(PLAN, out, "Economic sector (ECN) courses of action. Draft: verify.py checks each quote on its page; a person reviews each item before review.status becomes 'reviewed'.")


if __name__ == "__main__":
    main()
