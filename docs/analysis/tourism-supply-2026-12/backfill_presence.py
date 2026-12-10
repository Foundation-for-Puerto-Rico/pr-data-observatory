"""Adds has_phone and has_social to the published places.json without a full build (HANDOFF decision 131, step 2).

  python docs/analysis/tourism-supply-2026-12/backfill_presence.py <the Overture places file the published places were built from (GeoJSON)>

build.py reads the telephone and the social accounts of each listing for de-duplication and drops them before publishing; from this step on,
places_privacy.public_row keeps a yes or no for each, as it does for the website. A full build writes both flags by itself. This script sets them on
the file already published, from the same Overture download: it runs the first stage of build.py again (parse, de-duplicate, withhold), checks that it
gives the places published, and copies the two flags.
  A place that is drawn is matched by its Overture id.
  A place that is withheld has no id in the published file: it is matched to a withheld place of the rebuild with the same municipio, category, type,
  Overture category, confidence step and website flag (and, where that fails, the same without the website flag, then without the municipio). The
  counts by municipio, category and type are therefore exact; which of two withheld places alike in all of that gets the flag is arbitrary.
No telephone, account or address is written: only the two flags. Needs shapely (the build's environment). Run python places_privacy.py after it: the
withheld rows are published in an order made from their own fields, which the two flags change, and place_access.json follows that order.
"""
import contextlib
import io
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import muni_locate  # noqa: E402
import places_privacy as PP  # noqa: E402
from shapely.geometry import shape  # noqa: E402


def main(raw_path):
    with contextlib.redirect_stdout(io.StringIO()):
        import build as B
    raw = json.loads(Path(raw_path).read_text(encoding="utf-8"))
    places, _ = B.parse_places(raw)
    places, _ = B.dedup(places)
    rv = PP.load_review()
    PP.classify(places, rv)
    places = [p for p in places if not PP.not_tourism(p, rv)]
    out = ROOT / "site" / "data" / "places.json"
    pub = json.loads(out.read_text(encoding="utf-8"))
    if len(pub) != len(places):
        raise SystemExit(f"the rebuild gives {len(places):,} places and the published file has {len(pub):,}: not the same Overture download")
    by_id = {p["oid"]: p for p in places if not p["withheld"]}
    geo = json.loads((ROOT / "site" / "data" / "municipios.geojson").read_text(encoding="utf-8"))
    locate = muni_locate.Locator([shape(f["geometry"]) for f in geo["features"]], [f["properties"]["municipality"] for f in geo["features"]])
    pools = [defaultdict(list), defaultdict(list), defaultdict(list)]
    keys = (lambda m, p, w: (m, p["category"], p["type"], p["overture_category"], p["confidence"], w),
            lambda m, p, w: (m, p["category"], p["type"], p["overture_category"], p["confidence"]),
            lambda m, p, w: (p["category"], p["type"], p["overture_category"], p["confidence"]))
    used = set()
    withheld = [p for p in places if p["withheld"]]
    for i, p in enumerate(withheld):
        q = {**p, "confidence": PP.conf_step(p["confidence"])}
        m = locate(p["lat"], p["lng"])
        for pool, key in zip(pools, keys):
            pool[key(m, q, bool(p["website"]))].append(i)
    loose = 0
    for row in pub:
        if "oid" in row:
            src = by_id.get(row["oid"])
            if src is None:
                raise SystemExit("a published place is not in the rebuild: not the same Overture download")
        else:
            src = None
            for n, (pool, key) in enumerate(zip(pools, keys)):
                cand = [i for i in pool.get(key(row["municipality"], row, bool(row.get("has_website"))), []) if i not in used]
                if cand:
                    used.add(cand[0]); src = withheld[cand[0]]; loose += n > 0
                    break
            if src is None:
                raise SystemExit("a withheld place has no match in the rebuild")
        for flag, field in (("has_phone", "phone"), ("has_social", "socials")):
            row.pop(flag, None)
            if src[field]:
                row[flag] = True
    bad = PP.problems(pub, rv)
    if bad:
        raise SystemExit("the file would break the privacy rule: " + "; ".join(bad[:5]))
    out.write_text(json.dumps(pub, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"places.json: has_phone on {sum(1 for r in pub if r.get('has_phone')):,} and has_social on {sum(1 for r in pub if r.get('has_social')):,} of {len(pub):,} places; "
          f"{len(withheld):,} withheld places matched by group ({loose} by a looser key)")


if __name__ == "__main__":
    main(sys.argv[1])
