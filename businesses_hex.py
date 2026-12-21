"""Businesses by hexagon of 1 km² for the PR Data Observatory: the business listings of Overture Maps' Places theme, counted in the observatory's grid of
equal hexagons (hexgrid.py), so that a switch of the "Map layers" list can shade them (HANDOFF decision 136, item E7: counts only). docs/businesses-hex.md.

    python businesses_hex.py            # build site/data/businesses_hex.geojson from cache/overture_pr_places.geojson (the download of build.py and
                                        # places_refresh.py --download; no network)
    python businesses_hex.py --check    # rebuild and exit 1 when the published file is not what the cache gives (nothing written)

What counts as a business: an Overture place whose taxonomy starts with one of GROUPS (food and drink, shopping, services, health care, lodging), with
Overture's confidence of MIN_CONFIDENCE or more (the floor of essentials.py), not marked closed, and not a home, housing or a sensitive place by the rules
of places_privacy.py (docs/places-privacy.md: those listings are never drawn, and here they are not counted either). Schools, churches, parks, government
offices, monuments, transport stops and natural features are not businesses and are left out.

What each hexagon holds (the cells are the grid of hexgrid.py and site/js/core/hexbin.js: every cell is 1 km², so a count per cell is a count per km²):
  id   the cell ("q,r")
  b    businesses, all groups
  f    food and drink (restaurants, cafés, bars, bakeries...)
  s    shopping (stores of every kind, car dealers, malls)
  sv   services (professional, financial, home, beauty and personal, pet, repair...)
  hc   health care (offices, clinics, pharmacies' care services, hospitals)
  lo   lodging (hotels, guest houses; holiday rentals are homes and are left out)

Counts only (decision 136, E7), and a floor: a hexagon is drawn only when it holds MIN_PER_CELL businesses or more. One or two listings in a cell can be a
business run from a home; with three or more, no single listing can be read off the cell. The notes count the businesses of the cells left out. No name,
point, address or contact of any listing is published.
"""
import collections
import json
import sys
from datetime import date
from pathlib import Path

import header
import hexgrid
import places_privacy

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
OUT = DATA / "businesses_hex.geojson"
SRC = ROOT / "cache" / "overture_pr_places.geojson"
MIN_CONFIDENCE = 0.5
MIN_PER_CELL = 3
FLOOR = 50000        # fewer businesses than this means the download changed: stop
LICENCES = {"CDLA-Permissive-2.0", "Apache-2.0", "CC0-1.0"}   # docs/overture-licences.md; the build stops on any other
# the first level of Overture's taxonomy -> the field of the group
GROUPS = {"food_and_drink": "f", "shopping": "s", "services_and_business": "sv", "lifestyle_services": "sv", "health_care": "hc", "lodging": "lo"}
FIELDS = ("b", "f", "s", "sv", "hc", "lo")
LEFT_OUT = {"sensitive", "residential", "residence", "holiday_rental"}   # places_privacy reasons: not a business to count


def release():
    st = SRC.with_name(SRC.name + ".state")
    s = json.loads(st.read_text(encoding="utf-8")) if st.exists() else {}
    return s.get("last_release"), (s.get("last_run") or "")[:10] or None


def businesses(fc, rv):
    """[(lat, lng, field)] of the business listings, and the counts of what was left out."""
    out, why = [], collections.Counter()
    for ft in fc["features"]:
        p = ft["properties"]
        for s in p.get("sources") or []:
            if s.get("license") not in LICENCES:
                raise SystemExit(f"businesses_hex: a source carries the licence {s.get('license')!r}: read its terms first (docs/overture-licences.md)")
        h = (p.get("taxonomy") or {}).get("hierarchy") or []
        g = GROUPS.get(h[0]) if h else None
        if g is None:
            why["not a business"] += 1
            continue
        if (p.get("confidence") or 0) < MIN_CONFIDENCE:
            why["confidence under 0.5"] += 1
            continue
        if p.get("operating_status") in ("permanently_closed", "temporarily_closed"):
            why["closed"] += 1
            continue
        lng, lat = ft["geometry"]["coordinates"][:2]
        row = {"oid": ft.get("id") or p.get("id"), "name": (p.get("names") or {}).get("primary") or "", "overture_category": (p.get("taxonomy") or {}).get("primary"),
               "lat": lat, "lng": lng}
        r = places_privacy.reason(row, rv)
        row["withheld"] = r
        if r in LEFT_OUT or places_privacy.not_tourism(row, rv):
            why["home, housing or sensitive"] += 1
            continue
        out.append((lat, lng, g))
    return out, why


def assemble(fc=None, rv=None, rel=None):
    fc = fc if fc is not None else json.loads(SRC.read_text(encoding="utf-8"))
    rv = rv or places_privacy.load_review()
    rows, why = businesses(fc, rv)
    if len(rows) < (FLOOR if rel is None else 1):
        raise SystemExit(f"businesses_hex: only {len(rows):,} businesses: the download changed")
    s = hexgrid.size()
    q, r = hexgrid.ids_of([x[0] for x in rows], [x[1] for x in rows], s)
    cells = collections.defaultdict(collections.Counter)
    for qq, rr, (_, _, g) in zip(q.tolist(), r.tolist(), rows):
        c = cells[(qq, rr)]
        c["b"] += 1
        c[g] += 1
    feats, under = [], collections.Counter()
    for (qq, rr), c in sorted(cells.items()):
        if c["b"] < MIN_PER_CELL:
            under["cells"] += 1
            under["businesses"] += c["b"]
            continue
        feats.append({"type": "Feature", "properties": {"id": f"{qq},{rr}", **{k: c[k] for k in FIELDS}},
                      "geometry": {"type": "Polygon", "coordinates": [hexgrid.corners(qq, rr, s)]}})
    rel, accessed = rel or release()
    tot = {k: sum(c[k] for c in cells.values()) for k in FIELDS}
    notes = {"km2": hexgrid.KM2, "release": rel, "accessed": accessed, "min_confidence": MIN_CONFIDENCE, "min_per_cell": MIN_PER_CELL,
             "businesses": tot, "in_cells_drawn": {k: sum(f["properties"][k] for f in feats) for k in FIELDS},
             "cells": len(feats), "cells_under_floor": under["cells"], "businesses_under_floor": under["businesses"],
             "listings_in_download": len(fc["features"]), "left_out": dict(sorted(why.items())),
             "source": f"businesses_hex.py: Overture Maps Foundation, Places theme, release {rel} (CDLA-Permissive-2.0, Apache-2.0, CC0-1.0, record by record), "
                       "counted in the observatory's 1 km² hexagons (hexgrid.py)"}
    return {"type": "FeatureCollection", "vintage": (rel or "")[:4], "as_of": (rel or "")[:10], "notes": notes, "features": feats}


def build(check=False):
    doc = assemble()
    n = doc["notes"]
    print(f"businesses_hex: {n['businesses']['b']:,} businesses, {n['cells']:,} hexagons drawn ({n['cells_under_floor']:,} under {MIN_PER_CELL}); release {n['release']}")
    fresh = json.loads(json.dumps(doc, ensure_ascii=False))
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
    same = old is not None and {**header.bare(old), "built": None} == {**fresh, "built": None}
    if check:
        print(f"{OUT.name} matches the cache" if same else f"{OUT.name} is not what the cache gives: run python businesses_hex.py")
        return 0 if same else 1
    built = old["built"] if same and old.get("built") else date.today().isoformat()
    OUT.write_text(json.dumps({"built": built, **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(f"wrote {OUT.name}: {OUT.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--check" in sys.argv))
