"""Plans and studies as a source (roadmap area 2): check the register and the items, and publish them.

    python plans.py            # check, then write site/data/plan_items.json
    python plans.py --check    # check only; exit 1 on any problem

The register (plans_src/plans.json) has one record per plan or study. Each plan's
items (plans_src/items/<plan id>.json) are what the plan says it will do: actions,
projects and programs, with their cost, funding, lead, place and status as the plan
states them, and the page where it says so. Items are drafted by the tools in
tools/plans/ (docs/plans.md) and checked against their page by tools/plans/verify.py.

This script refuses an item that
  * names no plan of the register, or a page outside the plan;
  * has no quote, or whose quote was not found on its page in the PDF the register records;
  * names a place that is not in the geography crosswalk, or a kind, status, hazard,
    domain or funding program that is not in the lists below;
  * carries what looks like an e-mail address or a telephone number.
It publishes items that a person has not reviewed yet with "reviewed": false, and
every page that shows them must say so (docs/plans.md, "Review").
"""
import argparse
import crp_publication
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "plans_src"
OUT = ROOT / "site" / "data" / "plan_items.json"

TYPES = {
    "action": {"en": "Action", "es": "Acción"},
    "project": {"en": "Project", "es": "Proyecto"},
    "program": {"en": "Program", "es": "Programa"},
    "unfunded_need": {"en": "Unfunded need", "es": "Necesidad sin fondos"},
    "finding": {"en": "Finding", "es": "Hallazgo"},
    "data_point": {"en": "Figure", "es": "Dato"},
}
STATUSES = {
    "proposed": {"en": "Proposed", "es": "Propuesto"},
    "under_evaluation": {"en": "Under evaluation", "es": "En evaluación"},
    "prioritized": {"en": "Prioritized", "es": "Priorizado"},
    "funded": {"en": "Funding approved", "es": "Fondos aprobados"},
    "in_progress": {"en": "In progress", "es": "En curso"},
    "done": {"en": "Done (as the plan states)", "es": "Completado (según el plan)"},
    "dropped": {"en": "Dropped", "es": "Descartado"},
    "unknown": {"en": "Not stated", "es": "No indicado"},
}
PRIORITIES = {
    "high": {"en": "High", "es": "Alta"},
    "medium_high": {"en": "Medium to high", "es": "Moderada a alta"},
    "medium": {"en": "Medium", "es": "Moderada"},
    "low": {"en": "Low", "es": "Baja"},
    "unknown": {"en": "Not stated", "es": "No indicada"},
}
HAZARDS = {
    "flood": {"en": "Flooding", "es": "Inundación"},
    "landslide": {"en": "Landslides", "es": "Deslizamientos"},
    "drought": {"en": "Drought", "es": "Sequía"},
    "wind": {"en": "Strong winds", "es": "Vientos fuertes"},
    "earthquake": {"en": "Earthquakes", "es": "Terremotos"},
    "tsunami": {"en": "Tsunami", "es": "Tsunami"},
    "storm_surge": {"en": "Storm surge", "es": "Marejada ciclónica"},
    "sea_level_rise": {"en": "Sea level rise", "es": "Aumento en el nivel del mar"},
    "coastal_erosion": {"en": "Coastal erosion", "es": "Erosión costera"},
    "fire": {"en": "Fires", "es": "Incendios"},
    "all": {"en": "All hazards", "es": "Todos los peligros"},
    "other": {"en": "Other", "es": "Otro"},
}
PROGRAMS = {
    "cdbg_dr": "HUD Community Development Block Grant for Disaster Recovery (CDBG-DR)",
    "cdbg_dr_city_revitalization": "CDBG-DR City Revitalization program (the plans write \"City Rev.\")",
    "cdbg_mit": "HUD Community Development Block Grant for Mitigation (CDBG-MIT)",
    "fema_hmgp": "FEMA Hazard Mitigation Grant Program (section 404 of the Stafford Act)",
    "fema_empg": "FEMA Emergency Management Performance Grants",
    "fema_nfip": "National Flood Insurance Program",
    "fema_pa": "FEMA Public Assistance",
    "fema_pdm": "FEMA pre-disaster mitigation funds",
    "fema_bric": "FEMA Building Resilient Infrastructure and Communities (BRIC)",
    "fema_fma": "FEMA Flood Mitigation Assistance",
    "fema": "FEMA, program not named",
    "usace": "U.S. Army Corps of Engineers",
    "epa": "U.S. Environmental Protection Agency",
    "noaa": "NOAA",
    "usfws": "U.S. Fish and Wildlife Service",
    "usda": "U.S. Department of Agriculture",
    "usda_rural_development": "USDA Rural Development",
    "usda_nrcs": "USDA Natural Resources Conservation Service (NRCS)",
    "eda": "U.S. Economic Development Administration",
    "dol": "U.S. Department of Labor",
    "sba": "U.S. Small Business Administration",
    "hud": "U.S. Department of Housing and Urban Development, program not named",
    "earthquake_program": "Earthquake program funds (program not named)",
    "federal_unspecified": "Federal funds, agency not named",
    "rural_unspecified": "\"Rural\" funds, program not named",
    "state": "Government of Puerto Rico funds",
    "pr_government": "Government of Puerto Rico agencies",
    "pridco": "PRIDCO",
    "dnrea": "DRNA (Department of Natural and Environmental Resources)",
    "municipal": "Municipal funds",
    "private_insurance": "Private insurance",
    "private": "Private funds",
    "philanthropy": "Philanthropy",
    "opportunity_zones": "Opportunity Zone funds",
    "nmtc": "New Markets Tax Credits",
}
SECURED = {"approved", "not_stated"}
PRIVATE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|\(?\b787\)?[\s.-]?\d{3}[\s.-]?\d{4}\b|\bsolar n[úu]mero\b"
                     r"|residencia del? (?:la )?(?:familia|sr|sra|srta)\b|\b(?:sr|sra|srta)\.\s+[A-ZÁÉÍÓÚÑ]", re.I)
MAX_QUOTE_WORDS = 60


def load():
    reg = json.loads((SRC / "plans.json").read_text("utf8"))
    items = {}
    for p in reg["plans"]:
        f = SRC / "items" / f"{p['id']}.json"
        items[p["id"]] = json.loads(f.read_text("utf8"))["items"] if f.exists() else []
    return reg, items


def geography():
    xw = json.loads((ROOT / "site/data/geo/crosswalk.json").read_text("utf8"))
    units = {"island": {"72": ("Puerto Rico", None, None)}}
    for r in xw["units"]["municipio"]:
        units.setdefault("municipio", {})[r[0]] = (r[2], r[-2], r[-1])
    for r in xw["units"]["barrio"]:
        units.setdefault("barrio", {})[r[0]] = (r[2], r[-2], r[-1])
    return units


def wcrp_communities():
    """The WCRP communities of the map layer (wcrp.py): name -> municipio GEOID, its point, and the Census barrios its
    outline touches (wcrp_poligonos.geojson; a community without an outline has none)."""
    from shapely.geometry import shape
    pts = json.loads((ROOT / "site/data/wcrp.geojson").read_text("utf8"))["features"]
    out = {f["properties"]["comunidad"]: {"municipio": f["properties"]["geoid"], "point": f["geometry"]["coordinates"], "barrios": []} for f in pts}
    polys = ROOT / "site/data/wcrp_poligonos.geojson"
    if polys.exists():
        barrios = [(b["properties"]["geoid"], shape(b["geometry"])) for b in json.loads((ROOT / "site/data/barrios.geojson").read_text("utf8"))["features"]]
        for f in json.loads(polys.read_text("utf8"))["features"]:
            name, g = f["properties"]["comunidad"], shape(f["geometry"]).buffer(0)
            if name in out:
                # a barrio the outline really covers (more than 1% of the outline), not one it grazes along a shared line
                out[name]["barrios"] = sorted(gid for gid, b in barrios if b.intersects(g) and b.intersection(g).area > 0.01 * g.area)
    return out


PREFIX = re.compile(r"^(?:comunidad|sector|barrio|bo\.|barriada|bda\.|urb\.|urbanizaci[oó]n|parcelas)\s+", re.I)


def plain(name):
    import unicodedata
    t = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower().strip()
    return PREFIX.sub("", t).strip()


def community_links(it, wcrp):
    """The WCRP communities an item is about. A community plan's own items name their community (basis "plan").
    An item of another plan is linked when it names a place with the community's name in the community's municipio
    (basis "name": the same name, which a person should confirm is the same place), or when it is placed in a Census
    barrio the community's outline covers (basis "barrio": the same area, not necessarily the community itself)."""
    links = [dict(c) for c in it.get("communities", [])]
    have = {c["wcrp"] for c in links}
    munis = {pl["geoid"] for pl in it["places"] if pl["level"] == "municipio"}
    barrios = {pl["geoid"] for pl in it["places"] if pl["level"] == "barrio"}
    named = {plain(n) for n in it.get("named_places", [])}
    for name, c in wcrp.items():
        if name in have or c["municipio"] not in munis:
            continue
        if plain(name) in named:
            links.append({"wcrp": name, "basis": "name"})
        elif barrios & set(c["barrios"]):
            links.append({"wcrp": name, "basis": "barrio"})
    return links


def domains():
    d = json.loads((ROOT / "dictionary_src/domains.json").read_text("utf8"))
    return {x["id"] for x in (d["domains"] if isinstance(d, dict) else d)}


def check(reg, items):
    errs = []
    try:
        crp_publication.check_register(reg)
    except (ValueError, KeyError, OSError) as exc:
        return [f"PRDOH publication check failed: {exc}"]
    units, doms = geography(), domains()
    wcrp = {f["properties"]["comunidad"] for f in json.loads((ROOT / "site/data/wcrp.geojson").read_text("utf8"))["features"]}
    kinds = reg["kinds"]
    seen = set()
    for p in reg["plans"]:
        pid = p["id"]
        for key in ("title", "short", "publisher", "kind", "language", "date", "url", "pages", "covers", "terms", "credit"):
            if not p.get(key):
                errs.append(f"{pid}: register record has no {key}")
        if p.get("kind") not in kinds:
            errs.append(f"{pid}: unknown kind {p.get('kind')}")
        if not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", str(p.get("date", ""))):
            errs.append(f"{pid}: date must be YYYY, YYYY-MM or YYYY-MM-DD")
        t = p.get("terms", {})
        if not (t.get("licence_class") and t.get("stated") and t.get("read_on") and t.get("republish")):
            errs.append(f"{pid}: terms need licence_class, stated, read_on and republish (governance rule 4.1)")
        if not items[pid]:
            errs.append(f"{pid}: no items")
        for it in items[pid]:
            iid = it.get("id", "?")
            if iid in seen:
                errs.append(f"{iid}: duplicate id")
            seen.add(iid)
            if it.get("plan") != pid or not iid.startswith(pid + ":"):
                errs.append(f"{iid}: id and plan must name {pid}")
            if it.get("type") not in TYPES:
                errs.append(f"{iid}: unknown type {it.get('type')}")
            if not (it.get("title", {}).get("es") and it.get("title", {}).get("en")):
                errs.append(f"{iid}: title needs es and en")
            if it.get("status", {}).get("value") not in STATUSES or not it.get("status", {}).get("as_of"):
                errs.append(f"{iid}: status needs a known value and as_of")
            if it.get("priority", {}).get("value") not in PRIORITIES:
                errs.append(f"{iid}: unknown priority")
            for h in it.get("hazards", []):
                if h not in HAZARDS:
                    errs.append(f"{iid}: unknown hazard {h}")
            for d in it.get("domains", []):
                if d not in doms:
                    errs.append(f"{iid}: unknown domain {d}")
            if not it.get("domains"):
                errs.append(f"{iid}: no domain")
            fund = it.get("funding", {})
            for g in fund.get("programs", []):
                if g not in PROGRAMS:
                    errs.append(f"{iid}: unknown funding program {g}")
            if fund.get("secured") not in SECURED:
                errs.append(f"{iid}: funding.secured must be one of {sorted(SECURED)}")
            cost = it.get("cost", {})
            if cost.get("kind") not in (None, "estimate", "sum_of_parts", "unit_cost"):
                errs.append(f"{iid}: cost.kind must be estimate, sum_of_parts (parts of one action, added) or unit_cost (no total)")
            if cost.get("usd") is not None:
                if not isinstance(cost["usd"], int) or cost["usd"] < 0 or not cost.get("dollars_of") or not cost.get("as_stated"):
                    errs.append(f"{iid}: a cost needs whole dollars, dollars_of and as_stated")
            if not it.get("places"):
                errs.append(f"{iid}: no place (use the island, 72, when the plan names none)")
            for c in it.get("communities", []):
                if c.get("wcrp") not in wcrp or c.get("basis") != "plan":
                    errs.append(f"{iid}: community {c.get('wcrp')} is not a WCRP community of wcrp.geojson (basis must be plan)")
            for pl in it.get("places", []):
                if pl.get("geoid") not in units.get(pl.get("level"), {}):
                    errs.append(f"{iid}: {pl.get('level')} {pl.get('geoid')} is not in the crosswalk")
                if pl.get("basis") not in ("stated", "inferred"):
                    errs.append(f"{iid}: place basis must be stated or inferred")
                if pl.get("basis") == "inferred" and not it.get("place_note"):
                    errs.append(f"{iid}: an inferred place needs a place_note that says why")
            c = it.get("citation", {})
            if not str(c.get("source", "")).startswith(p["url"] + "#page="):
                errs.append(f"{iid}: citation.source must be the plan's address with #page=")
            elif c.get("source") != f"{p['url']}#page={c.get('page')}":
                errs.append(f"{iid}: citation.source and citation.page disagree")
            if not (isinstance(c.get("page"), int) and 1 <= c["page"] <= c.get("page_end", 0) <= p["pages"]):
                errs.append(f"{iid}: page {c.get('page')}-{c.get('page_end')} is outside the plan's {p['pages']} pages")
            q = c.get("quote") or ""
            if not q or len(q.split()) > MAX_QUOTE_WORDS:
                errs.append(f"{iid}: a quote of 1 to {MAX_QUOTE_WORDS} words is required")
            if not c.get("source_locator"):
                errs.append(f"{iid}: citation.source_locator (table and item) is required")
            rv = it.get("review", {})
            qc = rv.get("quote_check") or {}
            if not qc.get("ok"):
                errs.append(f"{iid}: the quote has not been found on its page (run tools/plans/verify.py)")
            elif p.get("sha256") and qc.get("sha256") != p["sha256"]:
                errs.append(f"{iid}: the quote was checked against another version of the PDF")
            if rv.get("status") not in ("draft", "reviewed"):
                errs.append(f"{iid}: review.status must be draft or reviewed")
            if rv.get("status") == "reviewed" and not (rv.get("by") and rv.get("date")):
                errs.append(f"{iid}: a reviewed item needs review.by (a role, not a name) and review.date")
            if it.get("extraction", {}).get("method") not in ("manual", "ai_assisted"):
                errs.append(f"{iid}: extraction.method must be manual or ai_assisted")
            blob = json.dumps(it, ensure_ascii=False)
            if PRIVATE.search(blob):
                errs.append(f"{iid}: looks like personal or contact data ({PRIVATE.search(blob).group(0)})")
    return errs


def publish(reg, items):
    crp_publication.check_register(reg)
    units = geography()
    wcrp = wcrp_communities()
    # Profiles need their barrio matches even when no published action mentions them.
    by_community = {name: {"comunidad": name, "municipio": c["municipio"], "barrios": c["barrios"],
                           "plans": [], "items": {"plan": 0, "name": 0, "barrio": 0}}
                    for name, c in wcrp.items()}
    plans, rows, by_muni = [], [], {}
    for p in reg["plans"]:
        its = items[p["id"]]
        costs = [i["cost"]["usd"] for i in its if i["cost"].get("usd") is not None]
        by_year = {}
        for i in its:
            if i["cost"].get("usd") is not None:
                by_year.setdefault(i["cost"]["dollars_of"], []).append(i["cost"]["usd"])
        plans.append({
            "id": p["id"], "title": p["title"], "short": p["short"], "publisher": p["publisher"],
            "kind": p["kind"], "kind_name": reg["kinds"][p["kind"]], "language": p["language"],
            "date": p["date"], "url": p["url"], "covers": p["covers"], "sections_used": p["sections_used"],
            "licence_class": p["terms"]["licence_class"], "terms": p["terms"]["stated"], "credit": p["credit"],
            "items": len(its),
            "items_with_cost": len(costs),
            # Costs are added only within one plan and one year of dollars: a plan that states costs in dollars
            # of several years (Naguabo: 2015, 2020 and 2021) has one sum per year and no total.
            "cost_by_year": [{"dollars_of": y, "items": len(v), "usd_sum": sum(v)} for y, v in sorted(by_year.items())],
            "cost_usd_sum": sum(costs) if costs and len(by_year) == 1 else None,
            "dollars_of": next(iter(by_year)) if len(by_year) == 1 else None,
            "reviewed": sum(1 for i in its if i["review"]["status"] == "reviewed"),
        })
        for it in its:
            links = community_links(it, wcrp)
            row = {
                "id": it["id"], "plan": p["id"], "code": it["code"], "printed_code": it.get("printed_code"), "type": it["type"],
                "title_es": it["title"]["es"], "title_en": it["title"]["en"], "translated": it["title"].get("translated"),
                "text": it["text"], "lang": it["lang"], "category": it.get("category"),
                "hazards": it.get("hazards", []), "domains": it["domains"],
                "priority": it["priority"]["value"], "priority_as_stated": it["priority"].get("as_stated"),
                "status": it["status"]["value"], "status_as_stated": it["status"].get("as_stated"), "status_as_of": it["status"]["as_of"],
                "cost_usd": it["cost"].get("usd"), "cost_usd_high": it["cost"].get("usd_high"),
                "cost_dollars_of": it["cost"].get("dollars_of"), "cost_kind": it["cost"].get("kind"),
                "cost_as_stated": it["cost"].get("as_stated"),
                "funding_as_stated": it["funding"].get("sources_as_stated"), "funding_programs": it["funding"].get("programs", []),
                "funding_secured": it["funding"]["secured"], "benefit_as_stated": it["funding"].get("benefit_as_stated"),
                "timeframe": it["timeframe"].get("as_stated"), "start_year": it["timeframe"].get("start"), "end_year": it["timeframe"].get("end"),
                "lead": it["lead"].get("as_stated"),
                "islandwide": any(pl["level"] == "island" for pl in it["places"]),
                "muni_geoids": [pl["geoid"] for pl in it["places"] if pl["level"] == "municipio"],
                "barrio_geoids": [pl["geoid"] for pl in it["places"] if pl["level"] == "barrio"],
                "place_inferred": any(pl["basis"] == "inferred" for pl in it["places"]),
                "named_places": it.get("named_places", []), "place_note": it.get("place_note"),
                "wcrp": [c["wcrp"] for c in links],
                "wcrp_basis": [c["basis"] for c in links],
                "source": it["citation"]["source"], "page": it["citation"]["page"], "printed_page": it["citation"].get("printed_page"),
                "source_locator": it["citation"]["source_locator"], "quote": it["citation"]["quote"],
                "extraction": it["extraction"]["method"], "reviewed": it["review"]["status"] == "reviewed",
                "quote_check": it["review"]["quote_check"]["method"],
            }
            # a point to draw the item at: its community's point for a community plan, else the centroid of its smallest
            # place (never an exact location)
            smallest = [pl for pl in it["places"] if pl["level"] == "barrio"] or [pl for pl in it["places"] if pl["level"] == "municipio"]
            own = [c["wcrp"] for c in it.get("communities", []) if c["wcrp"] in wcrp]
            if own:
                row["lon"], row["lat"] = [round(v, 5) for v in wcrp[own[0]]["point"]]
            elif smallest:
                _, lat, lon = units[smallest[0]["level"]][smallest[0]["geoid"]]
                row["lon"], row["lat"] = round(lon, 5), round(lat, 5)
            rows.append(row)
            for name, basis in zip(row["wcrp"], row["wcrp_basis"]):
                c = by_community[name]
                c["items"][basis] += 1
                if basis == "plan" and p["id"] not in c["plans"]:
                    c["plans"].append(p["id"])
            for pl in it["places"]:
                if pl["level"] == "municipio":
                    m = by_muni.setdefault(pl["geoid"], {"geoid": pl["geoid"], "municipio": units["municipio"][pl["geoid"]][0], "items": 0, "by_plan": {}})
                    m["items"] += 1
                    m["by_plan"][p["id"]] = m["by_plan"].get(p["id"], 0) + 1
    doc = {
        "built": datetime.date.today().isoformat(),
        "source_ids": [p["id"] for p in reg["plans"]],
        "about": ("What published plans say they will do, item by item, with the page where each says it. "
                  "An item is the plan's intention as of the plan's date, not a record of what happened. "
                  "Costs are the plan's own estimates in dollars of the plan's year; never add costs of different plans. "
                  "Items with reviewed=false were drafted with AI assistance and checked by a program against their page; "
                  "a person has not read them against the page yet."),
        "vocab": {"types": TYPES, "statuses": STATUSES, "priorities": PRIORITIES, "hazards": HAZARDS, "programs": PROGRAMS},
        "plans": plans,
        "municipio_ids": sorted(by_muni),
        "by_municipio": sorted(by_muni.values(), key=lambda m: m["geoid"]),
        # the WCRP communities (map layer "Comunidades WCRP") and the items about each: of its own plan, of other plans that
        # name it, and of other plans placed in a barrio its outline covers (see community_links)
        "by_wcrp_community": sorted(by_community.values(), key=lambda c: c["comunidad"]),
        "items": rows,
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", "utf8")
    print(f"{OUT.relative_to(ROOT)}: {len(rows)} items from {len(plans)} plans "
          f"({sum(1 for r in rows if r['reviewed'])} reviewed), {OUT.stat().st_size / 1024:.0f} KB")


def build():
    """Check, then publish; stop the build on any problem (build.py calls this)."""
    reg, items = load()
    errs = check(reg, items)
    if errs:
        raise SystemExit("plans.py: " + "; ".join(errs))
    publish(reg, items)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="check only")
    a = ap.parse_args()
    reg, items = load()
    errs = check(reg, items)
    if errs:
        print("\n".join(errs))
        print(f"plans.py: {len(errs)} problem(s)")
        sys.exit(1)
    print(f"plans.py: {sum(len(v) for v in items.values())} items in {len(items)} plans pass")
    if not a.check:
        publish(reg, items)


if __name__ == "__main__":
    main()
