"""Public schools closed since 2010 for the PR Data Observatory, as a map layer (decision 136, D2).

    python closed_schools.py            # read the school directory of each year from 2010 if cache/facility_exposure/ lacks it, then build the layer
    python closed_schools.py --refresh  # read every year again
    python closed_schools.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source: the school directory of NCES's Common Core of Data, each year from 2010, read through the Urban Institute's Education Data API (ODC-By 1.0;
the NCES data are US federal, public domain). It is the directory the Public schools layer reads (facility_exposure.py), with the same cache.

A closed school here is a school that the directory lists as open in at least one year from 2010 and does not list as open in the newest year (the open
statuses of education_series.py: open, new, added, changed agency, reopened). Each one is drawn at the point of the last year the directory gave it one.

Writes site/data/closed_schools.geojson, one point per closed school: name, municipio, geoid, last (the last year it was open: 2016 is school year
2016-17), students (in that year, when the directory gives them), grades, nces (its NCES id) and now ("y" when a school that is open in the newest year
stands within 100 m: the building is in use as a school, often under a new id).

A school that changed its NCES id appears here as closed although it went on under the new id: the "now" flag marks the cases at the same place.
The directory says where a school was, not what its building is today. docs/closed-schools.md has the details.
"""
import json
import math
import sys
from collections import Counter
from datetime import date

import facilities as fa
import facility_exposure as fx
import housing_series as hs

OUT_LAYER = hs.OUT / "closed_schools.geojson"
FIRST = 2010
SAME_PLACE_M = 100
FLOOR = 400   # fewer closed schools than this means a status code or a year changed (2026-12-14: read the count in docs/closed-schools.md)
log = hs.log


def years(refresh=False, offline=False):
    """(newest year, {year: rows}) from FIRST to the newest year the Public schools layer uses."""
    newest, _, _ = fx.newest_schools(False, offline)
    out = {}
    for y in range(FIRST, newest + 1):
        rows = fx.school_rows(y, refresh, offline)
        if rows is None:
            raise SystemExit(f"closed_schools --check: the school directory of {y} is not in the cache (python closed_schools.py makes it; --check never downloads)")
        if not rows:
            raise SystemExit(f"closed_schools: the school directory has no Puerto Rico rows for {y}")
        if any("school_name" not in r for r in rows[:5]):
            if offline:
                raise SystemExit(f"closed_schools --check: the cached school directory of {y} has no school names (python closed_schools.py --refresh reads it again)")
            rows = fx.school_rows(y, True, False)
        out[y] = rows
    return newest, out


def has_point(r):
    return isinstance(r.get("latitude"), (int, float)) and isinstance(r.get("longitude"), (int, float)) and 17 < r["latitude"] < 19 and -68.5 < r["longitude"] < -65


def meters(a, b):
    return math.hypot((a[0] - b[0]) * fx.KX, (a[1] - b[1]) * fx.KY)


def assemble(newest, by_year):
    M = fa.Munis()
    open_now = {str(r["ncessch"]) for r in by_year[newest] if r["school_status"] in fx.OPEN}
    now_pts = [(r["longitude"], r["latitude"]) for r in by_year[newest] if r["school_status"] in fx.OPEN and has_point(r)]
    last, point = {}, {}   # by NCES id: the row of the last year it was open; the newest point the directory gave it
    for y in sorted(by_year):
        for r in by_year[y]:
            sid = str(r["ncessch"])
            if has_point(r):
                point[sid] = (r["longitude"], r["latitude"])
            if r["school_status"] in fx.OPEN:
                last[sid] = (y, r)
    feats, notes, by_last = [], Counter(), Counter()
    for sid in sorted(set(last) - open_now):
        y, r = last[sid]
        notes["closed"] += 1
        by_last[str(y)] += 1
        if sid not in point:
            notes["not_drawn_no_point"] += 1
            continue
        lon, lat = point[sid]
        f = str(r["county_code"] or "")
        if f not in M.name_of or not M.near(f, lon, lat, fa.NEAR_KM):
            f = M.at(lon, lat)
            notes["municipio_from_the_point"] += 1
        if f is None:
            notes["not_drawn_point_outside_puerto_rico"] += 1
            continue
        now = any(meters((lon, lat), q) <= SAME_PLACE_M for q in now_pts)
        notes["school_open_at_the_place_now"] += now
        st = r["enrollment"] if isinstance(r["enrollment"], (int, float)) and r["enrollment"] > 0 else None
        feats.append(fa.feature(lon, lat, fa.clean_name(r.get("school_name")), "Closed public school", f, M, last=y, students=int(st) if st is not None else None,
                                grades=fx.grades(r.get("lowest_grade_offered"), r.get("highest_grade_offered")) or None, nces=sid, now="y" if now else None))
    if notes["closed"] < FLOOR:
        raise SystemExit(f"closed_schools: only {notes['closed']} closed schools: a status code or a year changed; read the directory before publishing")
    notes = {**notes, "drawn": len(feats), "first_year": FIRST, "newest_year": newest, "open_in_first_year": sum(1 for r in by_year[FIRST] if r["school_status"] in fx.OPEN),
             "open_in_newest_year": len(open_now), "by_last_year_open": dict(sorted(by_last.items())),
             "source": "closed_schools.py: NCES Common Core of Data school directory (Urban Institute Education Data API), each year from 2010"}
    return {"type": "FeatureCollection", "source": "urban_ccd", "vintage": str(newest), "as_of": str(newest), "notes": notes,
            "features": sorted(feats, key=lambda x: (x["properties"]["geoid"], x["properties"]["name"] or "", x["properties"]["nces"]))}


def build(refresh=False, check=False):
    layer = assemble(*years(refresh and not check, offline=check))
    n = layer["notes"]
    log(f"closed schools: {n['closed']} open in a year from {FIRST} and not open in {n['newest_year']}; {n['drawn']} drawn; a school is open now at the place of {n['school_open_at_the_place_now']}")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**old, "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python closed_schools.py")
            return 1
        print(f"{OUT_LAYER.name} matches the cache")
        return 0
    OUT_LAYER.write_text(json.dumps({**layer, "built": date.today().isoformat()}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
