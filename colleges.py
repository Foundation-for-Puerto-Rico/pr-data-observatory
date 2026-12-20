"""Colleges and universities of Puerto Rico for the PR Data Observatory, as a map layer (decision 136, D1).

    python colleges.py            # read the newest IPEDS years if cache/colleges/ is empty, then build the layer
    python colleges.py --refresh  # look for a newer year and read it again
    python colleges.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)
    python colleges.py --scorecard  # put the newest College Scorecard figures (site/data/scorecard_pr.json) in the published file, with no other change

The source: NCES's Integrated Postsecondary Education Data System (IPEDS), its directory of institutions and its fall enrollment, read through the Urban
Institute's Education Data API (ODC-By 1.0; the NCES data are US federal, public domain). They are the endpoints education_series.py counts by municipio.
IPEDS lists each campus that reports on its own as one institution, at the point NCES publishes for it. The directory comes out a year before the fall
enrollment of the same year, so the layer draws the newest directory and sizes each campus by the newest fall enrollment (the file's notes give both years).

Writes site/data/colleges.geojson, one point per active campus: name, type, municipio, geoid, students (undergraduate and graduate students in the fall of
the notes' fall_year; absent when the campus reported none or is new in the directory), c (control: "pub" public, "np" private nonprofit, "fp" private for-profit), lv (4 four years or more,
2 two years, 1 less than two years), deg (true when it grants degrees), system (the university system IPEDS names, when there is one) and id (IPEDS unitid).
From the College Scorecard (site/data/scorecard_pr.json, which scorecard.py writes), when it has the figure for the campus: comp (% who finished within
150% of the normal time), ret (% who came back for a second year), pell (% of undergraduates with a Pell grant), np (average yearly net price, $),
earn (median earnings 10 years after starting, $) and debt (median federal loan debt of those who finished, $).

Not in the file: administrative offices of a system (IPEDS sector 0), campuses IPEDS marks as no longer active, and every contact field (address, telephone,
the chief administrator's name and title, web addresses, tax number), which never reach the cache. docs/colleges.md has the details.
"""
import json
import re
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path

import requests

import facilities as fa
import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "colleges"
OUT_LAYER = hs.OUT / "colleges.geojson"
SCORECARD = hs.OUT / "scorecard_pr.json"
SC_KEYS = ("comp", "ret", "pell", "np", "earn", "debt")
API = "https://educationdata.urban.org/api/v1/college-university/ipeds/"
ENDPOINTS = "https://educationdata.urban.org/api/v1/api-endpoints/"   # the API's list of endpoints, with the years each one has
FALL = "fall-enrollment/{y}/{lvl}/race/sex/?fips=72&race=99&sex=99&ftpt=99&degree_seeking=99&class_level=99"   # each institution's total, as education_series.py asks for it
KEEP = {   # the only columns that reach the cache; a test checks that none of them can hold a telephone, an e-mail, a person's name or a street address
    "directory": ["unitid", "inst_name", "county_fips", "latitude", "longitude", "sector", "inst_control", "institution_level", "degree_granting", "currently_active_ipeds",
                  "inst_system_name"],
    "fall": ["unitid", "level_of_study", "enrollment_fall"],
}
CONTROL = {1: "pub", 2: "np", 3: "fp"}
TYPE = {("pub", 4): "Public, four years or more", ("pub", 2): "Public, two years", ("pub", 1): "Public, less than two years",
        ("np", 4): "Private nonprofit, four years or more", ("np", 2): "Private nonprofit, two years", ("np", 1): "Private nonprofit, less than two years",
        ("fp", 4): "Private for-profit, four years or more", ("fp", 2): "Private for-profit, two years", ("fp", 1): "Private for-profit, less than two years"}
FLOOR = 60   # fewer active campuses than this means Urban changed a code or a column (2024: 125)
log = hs.log


def pages(path):
    """Every Puerto Rico row of one endpoint (all pages); None when the API has no such year. The service times out often: each page is tried eight times."""
    url, rows = API + path, []
    while url:
        for attempt in range(8):
            try:
                r = requests.get(url, headers=fa.UA, timeout=(30, 90))
                if r.status_code == 404:
                    return None
                r.raise_for_status()
                d = r.json()
                break
            except (requests.RequestException, ValueError) as e:
                if attempt == 7:
                    raise SystemExit(f"colleges: {url} failed: {e}")
                time.sleep(5 * (attempt + 1))
        rows += [row for row in d.get("results") or [] if str(row.get("fips")) == "72"]
        url = d.get("next")
    return rows


def newest_years():
    """(newest directory year, newest fall enrollment year) from the API's own list of endpoints. The API does not answer 404 for a year it lacks: it hangs,
    so the build asks which years exist instead of trying them."""
    for attempt in range(6):
        try:
            r = requests.get(ENDPOINTS, headers=fa.UA, timeout=(30, 240))
            r.raise_for_status()
            rows = r.json()["results"]
            break
        except (requests.RequestException, ValueError, KeyError) as e:
            if attempt == 5:
                raise SystemExit(f"colleges: {ENDPOINTS} failed: {e}")
            time.sleep(10 * (attempt + 1))
    def last(url):
        hit = [e for e in rows if e.get("endpoint_url") == url]
        ys = [int(y) for y in re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", (hit[0].get("years_available") or "") if hit else "")]
        if not ys:
            raise SystemExit(f"colleges: the API's list of endpoints no longer gives the years of {url}: read it before going on")
        return max(ys)
    return last("/api/v1/college-university/ipeds/directory/{year}/"), last("/api/v1/college-university/ipeds/fall-enrollment/{year}/{level_of_study}/race/sex/")


def fetch():
    """{'year', 'fall_year', 'read', 'directory': rows, 'fall': rows}: the newest directory, and the newest fall enrollment (it comes out a year later)."""
    y, fy = newest_years()
    d = pages(f"directory/{y}/?fips=72")
    if not d:
        raise SystemExit(f"colleges: the IPEDS directory of {y} has no Puerto Rico rows")
    fall = []
    for lvl in ("undergraduate", "graduate"):
        fall += pages(FALL.format(y=fy, lvl=lvl)) or []
    if not fall:
        raise SystemExit(f"colleges: the IPEDS fall enrollment of {fy} has no Puerto Rico rows")
    return {"year": y, "fall_year": fy, "read": date.today().isoformat(), "directory": [fa.keep(r, KEEP["directory"]) for r in d], "fall": [fa.keep(r, KEEP["fall"]) for r in fall]}


def source(refresh=False, offline=False):
    p = CACHE / "ipeds.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    if offline:
        raise SystemExit("colleges --check: ipeds.json is not in the cache (python colleges.py makes it; --check never downloads)")
    log("  IPEDS directory and fall enrollment ...")
    d = fetch()
    CACHE.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return d


def assemble(src):
    M = fa.Munis()
    students = Counter()
    for r in src["fall"]:
        v = r.get("enrollment_fall")
        if isinstance(v, (int, float)) and v > 0:
            students[r["unitid"]] += v
    feats, notes = [], Counter()
    for r in sorted(src["directory"], key=lambda r: r["unitid"]):
        if r.get("sector") == 0:
            notes["not_drawn_administrative_office"] += 1
            continue
        if r.get("currently_active_ipeds") != 1:
            notes["not_drawn_not_active"] += 1
            continue
        c, lv = CONTROL.get(r.get("inst_control")), r.get("institution_level")
        if (c, lv) not in TYPE:
            raise SystemExit(f"colleges: a control or level the build does not know: {r.get('inst_control')!r}, {lv!r} ({r.get('inst_name')})")
        lon, lat = r.get("longitude"), r.get("latitude")
        if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
            notes["not_drawn_no_point"] += 1
            continue
        f = str(r.get("county_fips") or "")
        if f not in M.name_of or not M.near(f, lon, lat, fa.NEAR_KM):
            f = M.at(lon, lat)
            notes["municipio_from_the_point"] += 1
        if f is None:
            notes["not_drawn_point_outside_puerto_rico"] += 1
            continue
        n = int(students[r["unitid"]]) or None
        notes["without_students_reported"] += n is None
        notes[{"pub": "public", "np": "private_nonprofit", "fp": "private_for_profit"}[c]] += 1
        system = r.get("inst_system_name")
        feats.append(fa.feature(lon, lat, fa.clean_name(r.get("inst_name")), TYPE[(c, lv)], f, M, students=n, c=c, lv=lv, deg=True if r.get("degree_granting") == 1 else None,
                                system=fa.clean_name(system) if system and not str(system).startswith("-") else None, id=str(r["unitid"])))
    if len(feats) < FLOOR:
        raise SystemExit(f"colleges: only {len(feats)} active campuses: Urban may have changed a code or a column; read its documentation before publishing")
    notes = {**notes, "campuses": len(feats), "students": sum(f["properties"].get("students") or 0 for f in feats), "year": src["year"], "fall_year": src["fall_year"], "read": src.get("read"),
             "source": "colleges.py: NCES IPEDS directory and fall enrollment (Urban Institute Education Data API), Puerto Rico rows"}
    return {"type": "FeatureCollection", "source": "urban_ipeds", "vintage": str(src["year"]), "as_of": str(src["year"]), "notes": notes,
            "features": sorted(feats, key=lambda x: (-(x["properties"].get("students") or 0), x["properties"]["name"] or ""))}   # largest first: small circles are drawn on top


def with_scorecard(layer):
    """Add the College Scorecard figures (SC_KEYS) to each campus it lists (in place) and its release to the notes; a campus it does not list keeps none."""
    layer["notes"].pop("scorecard", None)
    if not SCORECARD.exists():
        return
    doc = json.loads(SCORECARD.read_text(encoding="utf-8"))
    sc = doc["institutions"]
    layer["notes"]["scorecard"] = doc["vintage"]
    for f in layer["features"]:
        p = f["properties"]
        for k in SC_KEYS:
            p.pop(k, None)
        row = sc.get(p.get("id") or "")
        if row:
            p.update({k: row[k] for k in SC_KEYS if k in row})


def scorecard():
    """--scorecard: the published file with the newest College Scorecard figures and nothing else changed."""
    d = json.loads(OUT_LAYER.read_text(encoding="utf-8"))
    with_scorecard(d)
    OUT_LAYER.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    n = sum(1 for f in d["features"] if any(k in f["properties"] for k in SC_KEYS))
    log(f"colleges.geojson: College Scorecard figures for {n} campuses")
    return 0


def build(refresh=False, check=False):
    layer = assemble(source(refresh and not check, offline=check))
    with_scorecard(layer)
    n = layer["notes"]
    log(f"colleges: {n['campuses']} active campuses in the {n['year']} directory with {n['students']:,} students in the fall of {n['fall_year']}")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**old, "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python colleges.py")
            return 1
        print(f"{OUT_LAYER.name} matches the cache")
        return 0
    OUT_LAYER.write_text(json.dumps({**layer, "built": date.today().isoformat()}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(scorecard() if "--scorecard" in sys.argv else build("--refresh" in sys.argv, "--check" in sys.argv))
