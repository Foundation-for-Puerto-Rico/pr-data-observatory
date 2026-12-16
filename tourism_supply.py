"""Tourism supply for the PR Data Observatory: the inventory of tourism places counted by category, type, municipio and tourism region, with the
Tourism Company's endorsed lodging beside it. HANDOFF decision 131, step 1; docs/tourism-supply.md. The data of the Knowledge Area page
tourism-supply.html. The page carries over the dashboard of FPR's VIEWPR application on open data: no figure comes from Google.

    python tourism_supply.py           # build site/data/tourism_supply.json and site/data/tourism_places.json from the published files (no network)
    python tourism_supply.py --check   # the rules on the published file, then rebuild and exit 1 when the published file is not what the rebuild gives
                                       # (no network, nothing written; the tests run it)

What is read (published files of this repository, no network):
  site/data/places.json        the tourism places of Overture Maps as build.py classifies, de-duplicates and places them, after places_privacy.py
  site/data/municipios.geojson the 78 municipios with their Census code, tourism region, residents and land area (2020 Census)
  site/data/visitor_lodging.json  the Tourism Company's room inventory of endorsed lodging (visitor_economy.py)
What is published (tourism_supply.json): counts only.
  For Puerto Rico, each municipio and each tourism region: the places counted, by the four categories; the places whose listing had a website, a telephone or a social account, and the places with none, one, two or
  all three of those signs (digital presence); the
  places that are counted and never drawn; the endorsed lodging and its rooms. The land area, the types present, the effective number of types and, for a municipio, the busiest
  barrio with its share of the places and the fewest barrios that hold half of them (step 3). For Puerto Rico: the places and the digital presence of each of the types, and the duplicate
  listings folded into another record.
  For each municipio, the places of each type (type_counts, in the order of "types"): what the page's filters count from.
What is published (tourism_places.json): the pins of the page's map. One row for each counted place that the map may draw (never a withheld place):
  its name as listed, its type, its municipio, its point to five decimals, whether its listing had a website, a telephone or a social account
  (yes or no, never the address or the number), and the contributor that gave the listing to Overture, with the license of its records (the list of
  the page and the file a reader saves from it say under which license each row is shared: docs/overture-licences.md).
  Every one of these is already in places.json; this file is the part of it the page needs.
The basis is the observatory's one basis (build.py): Overture's confidence of 0.50 or more, places of worship left out, withheld places counted.
The rule (places_privacy.py, owner rule of 2026-10-18): tourism_supply.json carries no name of a place, no point, no Overture id and no contact detail;
tourism_places.json carries no withheld place, no Overture id and no contact detail.
"""

import argparse
import json
import math
import sys
from collections import Counter
from datetime import date
from pathlib import Path
import header

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
OUT = DATA / "tourism_supply.json"
OUT_PINS = DATA / "tourism_places.json"
PIN_COLUMNS = ["names", "type", "municipio", "lat5", "lng5", "signs", "source"]   # one value for each drawn place
MIN_CONFIDENCE = 0.5
WORSHIP = "Places of Worship"
CATEGORIES = ["ATTRACTIONS", "GASTRONOMY", "ACCOMMODATIONS", "VISITOR_SERVICES"]
SIGNS = ["with_website", "with_phone", "with_social"]   # the three signs of digital presence a listing can carry (decision 131, step 2)
LEVELS = ["presence0", "presence1", "presence2", "presence3"]   # the places with none, one, two or all three of the signs
COLUMNS = ["places", *CATEGORIES, *SIGNS, *LEVELS, "withheld", "endorsed", "rooms"]   # one whole number each, for Puerto Rico, a municipio or a region
SHAPE = ["types_n", "diversity"]   # how varied the offer of an area is (decision 131, step 3): the types present, and the effective number of types
SPREAD = ["top_barrio", "top_barrio_share", "barrios_half"]   # how concentrated a municipio's places are in its barrios
SOURCES = {
    "overture": {"name": "Overture Maps Foundation, Places", "url": "https://overturemaps.org/",
                 "license": "Varies by contributor: CDLA-Permissive-2.0, Apache 2.0 or CC0 1.0",
                 "note": "The listings, classified into four categories and their types by FPR, de-duplicated, and placed in their municipio (build.py).",
                 # what someone who copies the list needs to follow the licences (docs/overture-licences.md)
                 "licence_texts": "licenses/", "notice": "licenses/OVERTURE-PLACES-NOTICE.txt"},
    "prtc_room_inventory": {"name": "Puerto Rico Tourism Company, room inventory of endorsed lodging", "url": "https://tourism.pr.gov/",
                            "license": "No license stated", "note": "The endorsed lodging and its rooms by municipio (visitor_lodging.json)."},
    "prtc_regions": {"name": "Puerto Rico Tourism Company, tourism regions", "url": "https://tourism.pr.gov/regions/", "license": "No license stated",
                     "note": "The seven regions as groups of whole municipios."},
    "census_tiger": {"name": "US Census Bureau, 2020 Census", "url": "https://www.census.gov/", "license": "US Government work (no US copyright)",
                     "note": "The municipios, their residents and land area."},
}


def log(*a):
    print(*a, flush=True)


def counted(places):
    """The places the observatory counts: Overture's confidence of 0.50 or more, places of worship left out; the withheld ones stay in."""
    return [p for p in places if (p.get("confidence") or 0) >= MIN_CONFIDENCE and p.get("type") != WORSHIP]


def signs(p):
    """How many of the three signs a listing carries: a website, a telephone, a social account (0 to 3)."""
    return bool(p.get("has_website")) + bool(p.get("has_phone")) + bool(p.get("has_social"))


def presence(rows):
    """The digital presence columns of a set of places: the places with each sign, and the places at each level."""
    lv = Counter(signs(p) for p in rows)
    return {"with_website": sum(1 for p in rows if p.get("has_website")), "with_phone": sum(1 for p in rows if p.get("has_phone")),
            "with_social": sum(1 for p in rows if p.get("has_social")), **{k: lv.get(i, 0) for i, k in enumerate(LEVELS)}}


def variety(rows):
    """The types present among the places, and the effective number of types: exp of the Shannon entropy of the shares of the types (Hill number of
    order 1). It is the number of equally common types that would be as varied: 26 types in equal shares give 26, one type alone gives 1."""
    n = Counter(p["type"] for p in rows)
    total = sum(n.values())
    if not total:
        return {"types_n": 0, "diversity": None}
    h = -sum(v / total * math.log(v / total) for v in n.values())
    return {"types_n": len(n), "diversity": round(math.exp(h), 1)}


def spread(rows):
    """How concentrated the places of a municipio are in its barrios, over the places that have a barrio: the busiest barrio, its share of the places
    (percent, one decimal), and the fewest barrios that together hold half the places."""
    n = Counter(p["barrio"] for p in rows if p.get("barrio"))
    total = sum(n.values())
    if not total:
        return {"top_barrio": None, "top_barrio_share": None, "barrios_half": None}
    order = sorted(n.items(), key=lambda kv: (-kv[1], kv[0]))
    half, run = 0, 0
    for _, v in order:
        half += 1
        run += v
        if 2 * run >= total:
            break
    return {"top_barrio": order[0][0], "top_barrio_share": round(100 * order[0][1] / total, 1), "barrios_half": half}


def tally(rows, lodging=()):
    """The columns of one area from its counted places and its endorsed lodging."""
    by = Counter(p["category"] for p in rows)
    return {"places": len(rows), **{c: by.get(c, 0) for c in CATEGORIES}, **presence(rows),
            "withheld": sum(1 for p in rows if p.get("withheld")), "endorsed": len(lodging), "rooms": sum(int(e.get("rooms") or 0) for e in lodging)}


def release():
    """The Overture release of the places and the day of its download, from meta.json (places_refresh.py writes them); {} for a snapshot from before."""
    try:
        doc = json.loads((DATA / "meta.json").read_text(encoding="utf-8")).get("places") or {}
    except (OSError, ValueError):
        return {}
    return {k: doc[k] for k in ("release", "accessed") if doc.get(k)}


def contributors():
    """The contributors of the places and the license of the records of each, [[name, license], ...] in the order of meta.json (places_refresh.py
    writes it and stops on a license it does not know); [] for a snapshot from before."""
    try:
        doc = json.loads((DATA / "meta.json").read_text(encoding="utf-8")).get("places") or {}
    except (OSError, ValueError):
        return []
    return [[r[0], r[1]] for r in doc.get("by_source") or []]


def assemble(places, geo, lodging, release=None):
    core = counted(places)
    unknown = sorted({p["category"] for p in core} - set(CATEGORIES))
    if unknown:
        raise SystemExit(f"tourism_supply: categories {unknown} are not among the four; read them before publishing")
    feats = sorted(geo["features"], key=lambda f: f["properties"]["municipality"])
    names = [f["properties"]["municipality"] for f in feats]
    stray = sorted({p["municipality"] for p in core} - set(names))
    if stray:
        raise SystemExit(f"tourism_supply: municipios {stray} of places.json are not in municipios.geojson")
    by_m, lod_m = {n: [] for n in names}, {f["properties"]["GEOID"]: [] for f in feats}
    for p in core:
        by_m[p["municipality"]].append(p)
    lost = [e.get("m") for e in lodging["endorsed"] if e.get("g") not in lod_m]
    if lost:
        raise SystemExit(f"tourism_supply: endorsed lodging in {sorted(set(lost))} has no municipio code of municipios.geojson")
    for e in lodging["endorsed"]:
        lod_m[e["g"]].append(e)
    rows = [tally(by_m[f["properties"]["municipality"]], lod_m[f["properties"]["GEOID"]]) for f in feats]
    shape = [{**variety(by_m[f["properties"]["municipality"]]), **spread(by_m[f["properties"]["municipality"]])} for f in feats]
    km2 = [round(f["properties"]["AREALAND"] / 1e6, 1) for f in feats]
    regions = sorted({f["properties"]["region"] for f in feats})
    reg_rows = []
    for g in regions:
        idx = [i for i, f in enumerate(feats) if f["properties"]["region"] == g]
        reg_rows.append({**{k: sum(rows[i][k] for i in idx) for k in COLUMNS}, "municipios": len(idx),
                         "residents": sum(feats[i]["properties"]["POP100"] for i in idx), "km2": round(sum(feats[i]["properties"]["AREALAND"] for i in idx) / 1e6, 1),
                         **variety([p for i in idx for p in by_m[names[i]]])})
    types = Counter((p["category"], p["type"]) for p in core)
    of_type = {}
    for p in core:
        of_type.setdefault((p["category"], p["type"]), []).append(p)
    order = sorted(types.items(), key=lambda kv: (CATEGORIES.index(kv[0][0]), -kv[1], kv[0][1]))
    cube = [Counter((p["category"], p["type"]) for p in by_m[n]) for n in names]
    return {
        "as_of": max((p.get("updated") or "") for p in places), "basis": {"min_confidence": MIN_CONFIDENCE, "left_out": [WORSHIP]},
        "lodging_snapshot": lodging.get("snapshot"),
        "categories": CATEGORIES,
        "pr": {**tally(core, lodging["endorsed"]), "duplicates": sum(int(p.get("duplicates") or 0) for p in core),
               "residents": sum(f["properties"]["POP100"] for f in feats), "km2": round(sum(f["properties"]["AREALAND"] for f in feats) / 1e6, 1), **variety(core)},
        "types": [{"category": c, "type": t, "places": n, **presence(of_type[(c, t)])} for (c, t), n in order],
        "municipios": {"ids": [f["properties"]["GEOID"] for f in feats], "names": names, "region": [f["properties"]["region"] for f in feats],
                       "residents": [f["properties"]["POP100"] for f in feats], "km2": km2, **{k: [r[k] for r in rows] for k in COLUMNS},
                       **{k: [r[k] for r in shape] for k in (*SHAPE, *SPREAD)}, "type_counts": [[c[k] for k, _ in order] for c in cube]},
        "regions": {"names": regions, "municipios": [r["municipios"] for r in reg_rows], "residents": [r["residents"] for r in reg_rows],
                    "km2": [r["km2"] for r in reg_rows], **{k: [r[k] for r in reg_rows] for k in (*COLUMNS, *SHAPE)}},
        "sources": {**SOURCES, "overture": {**SOURCES["overture"], **(release or {})}},
    }


# --- the rules on the published file --------------------------------------------------------------------------------------------------------------------
FORBIDDEN_KEYS = {"name", "oid", "id", "lat", "lng", "lon", "latitude", "longitude", "coordinates", "geometry", "address", "website_url", "url", "phone",
                  "telephone", "email", "social", "socials", "nearest_stop", "n"}
AREA_FIELDS = {"municipios": {"ids", "names", "region", "residents", "km2", *COLUMNS, *SHAPE, *SPREAD, "type_counts"},
               "regions": {"names", "municipios", "residents", "km2", *COLUMNS, *SHAPE}}


def problems(doc):
    """What breaks the rule or the arithmetic in a tourism supply file: a list of sentences (empty when the file is sound)."""
    bad = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if path != "tourism_supply.sources" and not path.startswith("tourism_supply.sources.") and str(k).lower() in FORBIDDEN_KEYS:
                    bad.append(f"{path}.{k}: a name, point, id or contact field of a place")
                walk(v, f"{path}.{k}")
        elif isinstance(x, list):
            if len(x) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in x) and any(17 < v < 19 for v in x) and any(-68 < v < -65 for v in x):
                bad.append(f"{path}: a pair of numbers in Puerto Rico's latitude and longitude")
            for i, v in enumerate(x):
                walk(v, f"{path}[{i}]")

    walk(doc, "tourism_supply")
    for sec, allowed in AREA_FIELDS.items():
        extra = set(doc.get(sec, {})) - allowed
        if extra:
            bad.append(f"{sec}: fields {sorted(extra)} beyond the counts by area")
    for t in doc.get("types", []):
        if set(t) - {"category", "type", "places", *SIGNS, *LEVELS}:
            bad.append(f"types: fields {sorted(set(t) - {'category', 'type', 'places', *SIGNS, *LEVELS})} beyond the counts of a type")
    P, M, R = doc.get("pr", {}), doc.get("municipios", {}), doc.get("regions", {})
    for k in COLUMNS:
        if any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in M.get(k, [None])):
            bad.append(f"municipios.{k}: a count that is not a whole number")
        if sum(M.get(k, [])) != P.get(k) or sum(R.get(k, [])) != P.get(k):
            bad.append(f"{k}: the municipios ({sum(M.get(k, []))}) or the regions ({sum(R.get(k, []))}) do not add up to Puerto Rico ({P.get(k)})")
    for i, n in enumerate(M.get("names", [])):   # the measures of step 3 stay inside what they can be
        t, d, share, half = (M.get(k, [None] * 78)[i] for k in ("types_n", "diversity", "top_barrio_share", "barrios_half"))
        if M["places"][i] and not (isinstance(d, (int, float)) and 1 <= d <= t <= len(doc.get("types", []))):
            bad.append(f"{n}: the effective number of types ({d}) is not between 1 and the types present ({t})")
        if share is not None and not (0 < share <= 100 and isinstance(half, int) and half >= 1 and (share < 50) == (half > 1)):
            bad.append(f"{n}: the busiest barrio's share ({share}) and the barrios that hold half the places ({half}) disagree")
    if abs(sum(M.get("km2", [])) - (P.get("km2") or 0)) > 1 or abs(sum(R.get("km2", [])) - (P.get("km2") or 0)) > 1:
        bad.append("km2: the municipios or the regions do not add up to Puerto Rico's land area")
    if len(M.get("ids", [])) != 78 or len(set(M.get("ids", []))) != 78:
        bad.append(f"municipios: {len(M.get('ids', []))} rows, not the 78 municipios")
    if P and sum(P.get(c, 0) for c in doc.get("categories", [])) != P.get("places"):
        bad.append("pr: the four categories do not add up to the places")
    if P and sum(t["places"] for t in doc.get("types", [])) != P.get("places"):
        bad.append("types: the types do not add up to the places")
    for k in (*SIGNS, *LEVELS):
        if P and sum(t.get(k, 0) for t in doc.get("types", [])) != P.get(k):
            bad.append(f"types: {k} does not add up to Puerto Rico")
    cube, T = M.get("type_counts", []), doc.get("types", [])
    if len(cube) != len(M.get("names", [])) or any(len(r) != len(T) or any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in r) for r in cube):
        bad.append("type_counts: not one whole number for each type in each municipio")
    else:
        for i, n in enumerate(M.get("names", [])):
            if sum(cube[i]) != M["places"][i] or any(sum(v for v, t in zip(cube[i], T) if t["category"] == c) != M[c][i] for c in doc.get("categories", [])):
                bad.append(f"{n}: the types do not add up to its places or to its categories")
        for j, t in enumerate(T):
            if sum(r[j] for r in cube) != t["places"]:
                bad.append(f"{t['type']}: the municipios do not add up to the places of the type")
    for i, n in enumerate(M.get("names", [])):
        if any(M[k][i] > M["places"][i] for k in (*SIGNS, "withheld")):
            bad.append(f"{n}: more places with a sign of digital presence or withheld than places")
        if sum(M[k][i] for k in LEVELS) != M["places"][i] or sum(j * M[k][i] for j, k in enumerate(LEVELS)) != sum(M[k][i] for k in SIGNS):
            bad.append(f"{n}: the presence levels do not agree with the places or with the three signs")
    return bad


def pins(places, doc, contrib=None):
    """The file of the page's pin map: the counted places that are drawn, as columns. A row is sorted by municipio, type, name and point, so the same
    places always give the same file. signs adds 1 for a website, 2 for a telephone and 4 for a social account. source is the position of the place's
    contributor in "contributors" ([name, license]: meta.json's list, then any contributor it does not name, with no license)."""
    contrib = [list(c) for c in (contributors() if contrib is None else contrib)]
    drawn = [p for p in counted(places) if not p.get("withheld")]
    contrib += [[n, ""] for n in sorted({p.get("source") or "" for p in drawn} - {c[0] for c in contrib})]
    ci = {c[0]: i for i, c in enumerate(contrib)}
    ti = {(t["category"], t["type"]): i for i, t in enumerate(doc["types"])}
    mi = {n: i for i, n in enumerate(doc["municipios"]["names"])}
    rows = sorted((mi[p["municipality"]], ti[(p["category"], p["type"])], p.get("name") or "", round(p["lat"] * 1e5), round(p["lng"] * 1e5),
                   bool(p.get("has_website")) + 2 * bool(p.get("has_phone")) + 4 * bool(p.get("has_social")), ci[p.get("source") or ""]) for p in drawn)
    return {"as_of": doc["as_of"], "basis": doc["basis"], "types": [t["type"] for t in doc["types"]], "categories": [t["category"] for t in doc["types"]],
            "municipios": doc["municipios"]["ids"], "contributors": contrib, "places": len(rows),
            "names": [r[2] for r in rows], "type": [r[1] for r in rows], "municipio": [r[0] for r in rows], "lat5": [r[3] for r in rows], "lng5": [r[4] for r in rows],
            "signs": [r[5] for r in rows], "source": [r[6] for r in rows], "sources": {k: doc["sources"][k] for k in ("overture", "census_tiger")}}


PIN_FIELDS = {"as_of", "basis", "types", "categories", "municipios", "contributors", "places", *PIN_COLUMNS, "sources", "built"}


def pin_problems(pin, doc):
    """What breaks the rule or the arithmetic in the file of the pins, read beside the counts (tourism_supply.json): a list of sentences."""
    bad = []
    if set(pin) - PIN_FIELDS:
        bad.append(f"tourism_places: fields {sorted(set(pin) - PIN_FIELDS)} beyond the pins")
    n = pin.get("places")
    if any(len(pin.get(k, [])) != n for k in PIN_COLUMNS):
        bad.append("tourism_places: the columns do not all have one value for each place")
        return bad
    T, M = doc.get("types", []), doc.get("municipios", {})
    if pin.get("types") != [t["type"] for t in T] or pin.get("categories") != [t["category"] for t in T] or pin.get("municipios") != M.get("ids"):
        bad.append("tourism_places: the types or the municipios are not those of tourism_supply.json, in its order")
        return bad
    if any(not isinstance(v, str) for v in pin["names"]) or any(not isinstance(v, int) or isinstance(v, bool) for k in PIN_COLUMNS[1:] for v in pin[k]):
        bad.append("tourism_places: a name that is not text or a value that is not a whole number")
        return bad
    if any(not 0 <= v < 8 for v in pin["signs"]) or any(not 0 <= v < len(T) for v in pin["type"]) or any(not 0 <= v < len(M.get("ids", [])) for v in pin["municipio"]):
        bad.append("tourism_places: a type, a municipio or a sign outside its range")
        return bad
    C = pin.get("contributors")
    if not isinstance(C, list) or any(not (isinstance(c, list) and len(c) == 2 and all(isinstance(v, str) and v for v in c)) for c in C) or len({c[0] for c in C}) != len(C):
        bad.append("tourism_places: a contributor with no name or no license, or named twice")
        return bad
    if any(not 0 <= v < len(C) for v in pin["source"]):
        bad.append("tourism_places: a place whose contributor is not in the list")
        return bad
    if any(not (17.6e5 < y < 18.7e5 and -68.2e5 < x < -65.1e5) for y, x in zip(pin["lat5"], pin["lng5"])):
        bad.append("tourism_places: a point outside Puerto Rico")
    drawn = Counter(zip(pin["municipio"], pin["type"]))
    cube = M.get("type_counts", [])
    over = [(M["names"][i], T[j]["type"]) for (i, j), v in drawn.items() if v > cube[i][j]]
    if over:
        bad.append(f"tourism_places: more pins than counted places in {over[:3]}")
    for i, name in enumerate(M.get("names", [])):   # what is counted and not drawn is exactly the withheld places of the municipio
        if M["places"][i] - sum(v for (m, _), v in drawn.items() if m == i) != M["withheld"][i]:
            bad.append(f"{name}: the places with no pin are not its withheld places")
    return bad


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":"))


def read_inputs():
    return (json.loads((DATA / "places.json").read_text(encoding="utf-8")), json.loads((DATA / "municipios.geojson").read_text(encoding="utf-8")),
            json.loads((DATA / "visitor_lodging.json").read_text(encoding="utf-8")))


def build(check=False):
    places, geo, lodging = read_inputs()
    doc = assemble(places, geo, lodging, release())
    if check:
        if not OUT.exists():
            log("tourism_supply: site/data/tourism_supply.json is missing")
            return 1
        pub = json.loads(OUT.read_text(encoding="utf-8"))
        bad = problems(pub)
        for b in bad:
            log("  RULE: " + b)
        same = {**pub, "built": None} == {**json.loads(dump(doc)), "built": None}
        log(f"  tourism_supply.json: {'matches' if same else 'DIFFERS from a rebuild'}")
        if not OUT_PINS.exists():
            log("tourism_supply: site/data/tourism_places.json is missing")
            return 1
        pub_pins = json.loads(OUT_PINS.read_text(encoding="utf-8"))
        bad_pins = pin_problems(pub_pins, pub)
        for b in bad_pins:
            log("  RULE: " + b)
        new_pins = json.loads(dump(pins(places, doc)))
        same_pins = header.bare(pub_pins, like=new_pins) == new_pins
        log(f"  tourism_places.json: {'matches' if same_pins else 'DIFFERS from a rebuild'}")
        return 1 if bad or bad_pins or not same or not same_pins else 0
    bad = problems(doc)
    if bad:
        raise SystemExit("tourism_supply: the file would break a rule: " + "; ".join(bad))
    built = date.today().isoformat()
    if OUT.exists():   # the same figures keep the date they were first built on, so that a build with no change writes no change
        old = json.loads(OUT.read_text(encoding="utf-8"))
        if {**old, "built": None} == {**json.loads(dump(doc)), "built": None}:
            built = old.get("built", built)
    OUT.write_text(dump({"built": built, **doc}), encoding="utf-8", newline="\n")
    pin = pins(places, doc)
    bad = pin_problems(pin, doc)
    if bad:
        raise SystemExit("tourism_supply: the file of the pins would break a rule: " + "; ".join(bad))
    OUT_PINS.write_text(dump(pin), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_PINS.name} ({OUT_PINS.stat().st_size / 1024:.0f} KB): {pin['places']:,} places drawn as pins")
    p = doc["pr"]
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): {p['places']:,} places ({', '.join(f'{c.lower()} {p[c]:,}' for c in CATEGORIES)}), "
        f"{len(doc['types'])} types, {p['withheld']:,} counted and not drawn, {p['duplicates']:,} duplicates folded, {p['endorsed']} endorsed lodging with {p['rooms']:,} rooms")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="check the rules and compare a rebuild with the published file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.check)


if __name__ == "__main__":
    raise SystemExit(main())
