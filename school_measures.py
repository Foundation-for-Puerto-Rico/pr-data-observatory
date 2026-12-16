"""Public schools by a measure for the PR Data Observatory, as a map layer (decision 136, D4).

    python school_measures.py            # read the school directory of the two years if cache/school_measures/ lacks them, then build the layer
    python school_measures.py --refresh  # read both years again
    python school_measures.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The schools and their points are those of the Public schools layer (site/data/public_schools.geojson, facility_exposure.py). From the same source, NCES's
Common Core of Data school directory through the Urban Institute's Education Data API (no key; ODC Attribution License), this adds three measures:

  students   the students of the newest school year
  ratio      students divided by teachers, both of the newest school year (teachers are full-time equivalents)
  change     the change in students over five school years, in percent, only for a school with the same NCES id, the same lowest and highest grade and
             students in both years. A school that gained or lost a grade has more or fewer students for that reason alone, so it gets no change.

The plan asked for the change since 2010-11: only 22 of the 820 schools open in both years teach the same grades, so five years are used instead.

Writes site/data/school_measures.geojson. `why` says why a school has no change: g its grades changed, u the directory gave no
grades for it in one of the two years, n it was not in the directory five years before,
s it has no student count in one of the two years. docs/school-measures.md has the details.
"""
import json
import sys
import time
from collections import Counter
from datetime import date

import requests

import facility_exposure as fx
import housing_series as hs

OUT_LAYER = hs.OUT / "school_measures.geojson"
SCHOOLS = hs.OUT / "public_schools.geojson"
CACHE = hs.ROOT / "cache" / "school_measures"
UA = {"User-Agent": "pr-data-observatory"}
KEEP = ("ncessch", "school_status", "school_type", "enrollment", "teachers_fte", "lowest_grade_offered", "highest_grade_offered")
SPAN = 5            # school years between the two counts
KIND = {2: "special", 3: "vocational"}   # the directory's school types other than regular (1)
FLOOR = 0.9         # of the schools must have teachers and students: less means a column changed
log = hs.log


def directory(year, refresh=False, offline=False):
    f = CACHE / f"directory_{year}.json"
    if f.exists() and not refresh:
        return json.loads(f.read_text(encoding="utf-8"))
    if offline:
        raise SystemExit(f"school_measures --check: the school directory of {year} is not in the cache (python school_measures.py makes it; --check never downloads)")
    url, rows = fx.API.format(year=year), []
    while url:
        for attempt in range(4):
            try:
                r = requests.get(url, headers=UA, timeout=(30, 180))
                r.raise_for_status()
                d = r.json()
                break
            except (requests.RequestException, ValueError) as e:
                if attempt == 3:
                    raise SystemExit(f"school_measures: {url} failed: {e}")
                time.sleep(5 * (attempt + 1))
        for row in d.get("results") or []:
            missing = [c for c in KEEP if c not in row]
            if missing:
                raise SystemExit(f"school_measures: the directory of {year} has no column {missing}")
            if str(row.get("fips")) == "72":
                rows.append({c: row[c] for c in KEEP})
        url = d.get("next")
    if not rows:
        raise SystemExit(f"school_measures: the school directory has no Puerto Rico rows for {year}")
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(rows, separators=(",", ":")), encoding="utf-8")
    log(f"  school directory {year}: {len(rows)} rows")
    return rows


def count(v):
    """A count above zero, or None: the directory writes a missing count as null or a negative code, and no open school has zero students."""
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None


def measures(now, old):
    """The measures of one school from its directory rows (old: None when the directory of five years before lacks it)."""
    st, te = count(now["enrollment"]), count(now["teachers_fte"])
    out = {"students": int(st) if st else None, "teachers": round(te, 1) if te else None, "ratio": round(st / te, 1) if st and te else None, "kind": KIND.get(now["school_type"])}
    was = count(old["enrollment"]) if old else None
    if old is None or old["school_status"] not in fx.OPEN:
        out["why"] = "n"
    elif not st or not was:
        out["why"] = "s"
    else:
        out["before"] = int(was)
        out["grades_before"] = fx.grades(old["lowest_grade_offered"], old["highest_grade_offered"])
        span = lambda r: (r["lowest_grade_offered"], r["highest_grade_offered"])   # noqa: E731
        if fx.grades(*span(old)) is None or fx.grades(*span(now)) is None:   # 13 special education schools had no grades in 2019-20 (code 15)
            out["why"] = "u"
            del out["grades_before"]
        elif span(old) == span(now):
            out["change"] = round((st / was - 1) * 100, 1)
            del out["grades_before"]
        else:
            out["why"] = "g"
    return out


def assemble(schools, now_rows, old_rows):
    year = int(schools["school_year"])
    now, old = ({str(r["ncessch"]): r for r in rows} for rows in (now_rows, old_rows))
    feats, why, totals = [], Counter(), Counter()
    for f in schools["features"]:
        p = f["properties"]
        if p["nces"] not in now:
            raise SystemExit(f"school_measures: {p['nces']} is in the Public schools layer and not in the directory of {year}: rebuild facility_exposure.py first")
        m = measures(now[p["nces"]], old.get(p["nces"]))
        if m["students"] != (p.get("students") or None):
            raise SystemExit(f"school_measures: {p['nces']} has {m['students']} students here and {p.get('students')} in the Public schools layer: rebuild both from one reading")
        props = {k: p.get(k) for k in ("name", "type", "municipio", "geoid", "grades", "nces")}
        feats.append({"type": "Feature", "geometry": f["geometry"], "properties": {k: v for k, v in {**props, **m}.items() if v is not None}})
        why[m.get("why", "ok")] += 1
        if "change" in m:
            totals["before"] += m["before"]
            totals["now"] += m["students"]
        if m["ratio"] is not None:
            totals["ratio_students"] += m["students"]
            totals["ratio_teachers"] += m["teachers"]
    n, have = len(feats), sum(1 for f in feats if "ratio" in f["properties"])
    if have < FLOOR * n:
        raise SystemExit(f"school_measures: only {have} of {n} schools have students and teachers: read the directory before publishing")
    notes = {"schools": n, "with_students": sum(1 for f in feats if "students" in f["properties"]), "with_ratio": have, "with_change": why["ok"], "grades_changed": why["g"], "grades_not_given": why["u"],
             "not_open_before": why["n"], "no_students_one_year": why["s"], "year": year, "year_before": year - SPAN, "students_before_same_grades": totals["before"],
             "students_now_same_grades": totals["now"], "ratio_all": round(totals["ratio_students"] / totals["ratio_teachers"], 1),
             "source": "school_measures.py: NCES Common Core of Data school directory (Urban Institute Education Data API)"}
    return {"type": "FeatureCollection", "source_ids": ["urban_ccd"], "vintage": f"{year}-{(year + 1) % 100:02d}", "as_of": str(year), "notes": notes, "features": feats}


def build(refresh=False, check=False):
    schools = json.loads(SCHOOLS.read_text(encoding="utf-8"))
    year = int(schools["school_year"])
    layer = assemble(schools, directory(year, refresh and not check, check), directory(year - SPAN, refresh and not check, check))
    n = layer["notes"]
    log(f"school measures: {n['schools']} schools; {n['with_ratio']} with students per teacher ({n['ratio_all']} over all); {n['with_change']} with a change since {n['year_before']}, "
        f"{n['grades_changed']} with other grades, {n['grades_not_given']} with no grades given, {n['not_open_before']} not open then, {n['no_students_one_year']} with no students in a year")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**old, "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python school_measures.py")
            return 1
        print(f"{OUT_LAYER.name} matches the cache")
        return 0
    OUT_LAYER.write_text(json.dumps({"built": date.today().isoformat(), **layer}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
