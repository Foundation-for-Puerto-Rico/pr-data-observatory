"""Monthly visits to San Juan National Historic Site from the National Park Service, for the PR Data Observatory (roadmap DX-4, wanted row
nps-visitation).

    python nps_visits.py            # read the series if cache/nps_visits/ is empty, then build site/data/nps_visits.json
    python nps_visits.py --refresh  # read the series again (NPS adds a month about a month after it ends and revises the year in the spring)
    python nps_visits.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

Source (US Government work, public domain; no key): the NPS Visitor Use Statistics service, https://irmaservices.nps.gov/v3/rest/stats/visitation,
asked for unit SAJU (San Juan National Historic Site: El Morro, San Cristóbal, the city walls and El Cañuelo), every month from January 1979.
It is the only National Park Service unit in Puerto Rico. Each row is a count, no person is named.

Writes site/data/nps_visits.json:
  months   ["1979-01", ...] to the newest month NPS has published
  visits   recreation visits of each month
  years    the whole years; annual [visits of each whole year]
"""
import json
import sys
from datetime import date
from pathlib import Path

import requests

import header
import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "nps_visits"
RAW = CACHE / "saju.json"
OUT = hs.OUT / "nps_visits.json"
log = hs.log
API = "https://irmaservices.nps.gov/v3/rest/stats/visitation"
UNIT = "SAJU"
FIRST = 1979
FLOOR = 500000   # a whole year under this, other than 2020 (357,100, the pandemic), means the service cut the series short


def fetch(refresh=False):
    if RAW.exists() and not refresh:
        return json.loads(RAW.read_text(encoding="utf-8"))
    r = requests.get(API, params={"unitCodes": UNIT, "startMonth": 1, "startYear": FIRST, "endMonth": 12, "endYear": date.today().year},
                     headers={"Accept": "application/json"}, timeout=120)
    r.raise_for_status()
    rows = [{"y": int(x["Year"]), "m": int(x["Month"]), "v": int(x["RecreationVisitors"])} for x in r.json() if x.get("UnitCode") == UNIT]
    d = {"read": date.today().isoformat(), "rows": sorted(rows, key=lambda x: (x["y"], x["m"]))}
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    return d


def assemble(src):
    rows = src["rows"]
    months = [f"{x['y']}-{x['m']:02d}" for x in rows]
    if len(set(months)) != len(months) or months[0] != f"{FIRST}-01":
        raise SystemExit("nps_visits: the series repeats a month or does not start in January 1979: read the service before publishing")
    have = set(months)
    whole = sorted({x["y"] for x in rows if all(f"{x['y']}-{m:02d}" in have for m in range(1, 13))})
    if len(whole) != whole[-1] - whole[0] + 1:
        raise SystemExit("nps_visits: a month is missing inside the series")
    annual = [sum(x["v"] for x in rows if x["y"] == y) for y in whole]
    for y, v in zip(whole, annual):
        if v < FLOOR and y != 2020:
            raise SystemExit(f"nps_visits: {y} has {v:,} visits, under {FLOOR:,}")
    last = whole[-1]
    notes = {"unit": UNIT, "unit_name": "San Juan National Historic Site", "first": months[0], "last": months[-1], "whole_years": [whole[0], last],
             "last_year_visits": annual[-1], "peak_year": whole[annual.index(max(annual))], "peak_visits": max(annual), "read": src["read"],
             "source": "nps_visits.py: NPS Visitor Use Statistics, recreation visits, unit SAJU"}
    return {"source": "nps_stats", "vintage": months[-1], "as_of": months[-1], "notes": notes, "months": months, "visits": [x["v"] for x in rows],
            "years": whole, "annual": annual}


def build(refresh=False, check=False):
    if check and not RAW.exists():
        print("nps_visits: nothing cached in cache/nps_visits/: run python nps_visits.py first")
        return 1
    doc = assemble(fetch(refresh and not check))
    n = doc["notes"]
    log(f"nps_visits: {n['first']} to {n['last']}; {n['whole_years'][1]}: {n['last_year_visits']:,} visits (peak {n['peak_year']}: {n['peak_visits']:,})")
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(doc, ensure_ascii=False)), "built": None}:
            print(f"{OUT.name} is not what the cache gives: run python nps_visits.py")
            return 1
        print(f"{OUT.name} matches the cache")
        return 0
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name}: {OUT.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
