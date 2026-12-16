"""Tourism supply over time: one dated count of the tourism places for each Overture release (site/data/tourism_change.json; HANDOFF decision 131,
step 7; docs/tourism-supply.md).

    python tourism_change.py --add FILE [FILE ...]   # count Overture downloads (geojson + its .state file) and add or replace their releases
    python tourism_change.py --check                 # the file's rules and arithmetic, and its newest release against tourism_supply.json

Each release is counted exactly as the page counts the newest one: build.py classifies and de-duplicates the listings, places_privacy.py takes out
what is not tourism, a place belongs to the municipio its point falls in, and only places with Overture's confidence of 0.50 or more count, places of
worship left out (tourism_supply.counted). places_refresh.py adds each new release as it publishes it, so the history grows with every refresh; the
downloads themselves are not kept in the repository, only these counts.

What is published: for each release, its name, the day of its download, the listings in Puerto Rico's box, and the counted places by municipio and
type (one row of counts for each municipio, in the order of tourism_supply.json, one column for each type of `types`). Counts only: no name, point or
contact detail of a place. A change between two releases can come from Overture's sources (a contributor added, dropped or matched differently) as
well as from places opening or closing; the page says so beside the figures.
"""
import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
OUT = DATA / "tourism_change.json"
SUPPLY = DATA / "tourism_supply.json"


def counts_of(places, ids, names, types):
    """The rows of counts (one per municipio, in the order of ids) of the counted places, by the types given; places of a type not in types are an error."""
    import tourism_supply as TS
    core = TS.counted(places)
    col = {tuple(t): j for j, t in enumerate(types)}
    stray = sorted({(p["category"], p["type"]) for p in core} - set(col))
    if stray:
        raise SystemExit(f"tourism_change: types {stray} are not among the published types; add them to `types` first")
    row = {n: i for i, n in enumerate(names)}
    lost = sorted({p.get("municipality") for p in core} - set(row), key=str)
    if lost:
        raise SystemExit(f"tourism_change: places in {lost}, which is not a municipio of tourism_supply.json")
    out = [[0] * len(types) for _ in ids]
    for p in core:
        out[row[p["municipality"]]][col[(p["category"], p["type"])]] += 1
    return out


def places_of(source):
    """The places of an Overture download as the build reads them: classified, de-duplicated, tourism only, each in its municipio."""
    import build as B
    import places_privacy
    import places_refresh as PR
    raw = json.loads(Path(source).read_text(encoding="utf-8"))
    bad = PR.licence_problems(raw)
    if bad:
        raise SystemExit("tourism_change: " + "; ".join(bad))
    places, _ = B.parse_places(raw)
    places, _ = B.dedup(places)
    rv = places_privacy.load_review()
    places_privacy.classify(places, rv)
    places = [p for p in places if not places_privacy.not_tourism(p, rv)]
    locate = B.make_muni_locator(B.step_census_shoreline(False))
    for p in places:
        p["municipality"] = locate(p["lat"], p["lng"])
    return places, len(raw["features"])


def frame():
    """The municipios and types of the published supply file: the history uses the same order."""
    S = json.loads(SUPPLY.read_text(encoding="utf-8"))
    return S, S["municipios"]["ids"], S["municipios"]["names"], [[t["category"], t["type"]] for t in S["types"]]


def load():
    if OUT.exists():
        return json.loads(OUT.read_text(encoding="utf-8"))
    S, ids, names, types = frame()
    return {"basis": S["basis"], "categories": S["categories"], "types": types, "municipios": {"ids": ids, "names": names}, "releases": []}


def entry(release, accessed, listings, counts):
    return {"release": release, "accessed": accessed, "listings": listings, "counts": counts}


def put(doc, e):
    """Add a release, or replace it when it is already there; the releases stay in order."""
    doc["releases"] = sorted([r for r in doc["releases"] if r["release"] != e["release"]] + [e], key=lambda r: r["release"])
    doc["years"] = sorted({int(r["release"][:4]) for r in doc["releases"]})
    doc["built"] = date.today().isoformat()
    return doc


def record(release, accessed, listings, places):
    """places_refresh.py: add the release it publishes, from the places it has just built."""
    doc = load()
    widen(doc, places)
    put(doc, entry(release, accessed, listings, counts_of(places, doc["municipios"]["ids"], doc["municipios"]["names"], doc["types"])))
    write(doc)


def widen(doc, places):
    """A type the newest release brings that the history does not have becomes a new column, 0 in every earlier release."""
    import tourism_supply as TS
    have = {tuple(t) for t in doc["types"]}
    new = sorted({(p["category"], p["type"]) for p in TS.counted(places)} - have)
    for t in new:
        doc["types"].append(list(t))
        for r in doc["releases"]:
            for row in r["counts"]:
                row.append(0)


def write(doc):
    text = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    OUT.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"tourism_change.json: {len(doc['releases'])} releases, {len(text) / 1024:.1f} KB")


FORBIDDEN = {"name", "oid", "id", "lat", "lng", "lon", "geometry", "address", "phone", "website", "email", "social"}


def problems(doc, supply=None):
    """What breaks the rules or the arithmetic: a list of sentences (empty when the file is sound)."""
    bad = []
    n_m, n_t = len(doc["municipios"]["ids"]), len(doc["types"])
    if set(doc) - {"basis", "categories", "types", "municipios", "releases", "years", "built", "source_ids"}:
        bad.append(f"fields {sorted(set(doc) - {'basis', 'categories', 'types', 'municipios', 'releases', 'years', 'built', 'source_ids'})} beyond the counts")
    if len({tuple(t) for t in doc["types"]}) != n_t or any(t[0] not in doc["categories"] for t in doc["types"]):
        bad.append("types repeat or fall outside the four categories")
    rels = [r["release"] for r in doc["releases"]]
    if doc.get("years") != sorted({int(r[:4]) for r in rels}):
        bad.append("years are not the years of the releases")
    if rels != sorted(set(rels)):
        bad.append("releases repeat or are out of order")
    for r in doc["releases"]:
        if set(r) != {"release", "accessed", "listings", "counts"} or FORBIDDEN & set(r):
            bad.append(f"{r.get('release')}: fields {sorted(r)}")
        if len(r["counts"]) != n_m or any(len(row) != n_t or any((not isinstance(v, int)) or v < 0 for v in row) for row in r["counts"]):
            bad.append(f"{r['release']}: the counts are not one row of {n_t} whole numbers for each of the {n_m} municipios")
        elif sum(map(sum, r["counts"])) > r["listings"]:
            bad.append(f"{r['release']}: more places counted than listings in the box")
    if supply and doc["releases"]:
        last, rel = doc["releases"][-1], (supply.get("sources", {}).get("overture") or {}).get("release")
        if rel and last["release"] == rel:
            M, col = supply["municipios"], {tuple(t): j for j, t in enumerate(doc["types"])}
            if M["ids"] != doc["municipios"]["ids"]:
                bad.append("the municipios differ from tourism_supply.json")
            else:
                for i in range(n_m):
                    want = [0] * n_t
                    for k, t in enumerate(supply["types"]):
                        want[col[(t["category"], t["type"])]] = M["type_counts"][i][k]
                    if last["counts"][i] != want:
                        bad.append(f"{M['names'][i]}: the newest release ({rel}) does not match tourism_supply.json")
        elif rel and rel not in rels:
            bad.append(f"the release of tourism_supply.json ({rel}) is not in the history: run places_refresh.py or tourism_change.py --add")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--add", nargs="+", metavar="FILE")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    supply = json.loads(SUPPLY.read_text(encoding="utf-8"))
    if a.add:
        import places_refresh as PR
        doc = load()
        for f in a.add:
            rel, day = PR.release_of(Path(f))
            if not rel:
                raise SystemExit(f"tourism_change: {f} has no .state file naming its release")
            places, listings = places_of(f)
            widen(doc, places)
            put(doc, entry(rel, day, listings, counts_of(places, doc["municipios"]["ids"], doc["municipios"]["names"], doc["types"])))
            print(f"  {rel}: {listings:,} listings, {sum(map(sum, doc['releases'][[r['release'] for r in doc['releases']].index(rel)]['counts'])):,} counted")
        write(doc)
    doc = load()
    bad = problems(doc, supply)
    for b in bad:
        print("tourism_change: " + b)
    if a.check or a.add:
        print(f"tourism_change: {len(doc['releases'])} releases, {'sound' if not bad else f'{len(bad)} problems'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
