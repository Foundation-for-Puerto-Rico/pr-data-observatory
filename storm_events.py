"""Storm events by municipio and year (decision 121): NOAA's Storm Events Database, the record the National Weather Service keeps of floods, flash
floods, heavy rain, debris flows, thunderstorm wind, hurricanes and other weather that did harm or was notable, from 1996. environment_series.py puts the series
into hazard_series.json.

Source:
  NOAA NCEI Storm Events Database, bulk files (https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/), one gzip of every state a year, no key,
  US Government work (public domain). The Puerto Rico rows of each year are kept in cache/stormevents/pr_<year>.json (only the columns used here).

Method:
  A row is one event in one place. A row of type C names a municipio (its FIPS code): it counts for that municipio, and for Puerto Rico. A row of type
  Z names one of the National Weather Service's forecast zones (12 in 2025, such as "San Juan and Vicinity"), which span several municipios: it counts
  for Puerto Rico only, so the municipios do not add up to Puerto Rico's value. A row is a record, not a separate storm: one storm can make rows in many
  municipios. Only whole years are kept.

Debris flows (landslides) are not a series of their own: none are recorded from 2013 to 2018, Hurricane María's year included, which is how the
National Weather Service recorded them, not how many there were (the Landslides layer maps those of María).

Not used: the property damage. It is the National Weather Service's estimate at the time and too uneven to compare: Hurricane María's (2017) is
split in equal parts among municipios (about $750 million each, $2.5 billion in Toa Baja), Georges's (1998) is recorded for the island only, and Fiona's
(2022) adds up to $4.3 million. Deaths and injuries (far below the counts of later studies, and most municipio values would be under the floor of 10) and the narratives
(free text that can name people and places). Rows before 1996 (four in 1993) are left out: the database covers every event type only from 1996.

  storm_events.columns(ids, refresh, offline)   {key: {year: [one value per municipio..., Puerto Rico]}} and the notes
"""
import csv
import gzip
import io
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "stormevents"
BASE = "https://www.ncei.noaa.gov/pub/data/swdi/stormevents/csvfiles/"
FIRST = 1996
UA = {"User-Agent": "pr-data-observatory (FPR) storm_events.py"}
KEEP = ("EVENT_ID", "EPISODE_ID", "EVENT_TYPE", "CZ_TYPE", "CZ_FIPS", "BEGIN_YEARMONTH", "DAMAGE_PROPERTY")   # the damage is cached, not published (see above)
FLOODS = {"Flood", "Flash Flood"}   # river and flash floods; coastal floods are zone rows


def log(*a):
    print(*a, file=sys.stderr)


def get(url, binary=False):
    for attempt in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=(30, 600))
            r.raise_for_status()
            return r.content if binary else r.text
        except requests.RequestException as e:
            if attempt == 3:
                raise SystemExit(f"storm_events: {url} failed: {e}")
            time.sleep(10 * (attempt + 1))


def files():
    """{year: the newest details file of the year} from the folder's index."""
    out = {}
    for name, y, c in re.findall(r'(StormEvents_details-ftp_v1\.0_d(\d{4})_c(\d{8})\.csv\.gz)', get(BASE)):
        if int(y) >= FIRST and (int(y) not in out or c > out[int(y)][1]):
            out[int(y)] = (name, c)
    return out


def year_rows(y, name):
    raw = get(BASE + name, binary=True)
    rd = csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=io.BytesIO(raw)), encoding="latin-1"))
    rows = [{k: r[k] for k in KEEP} for r in rd if r["STATE"] == "PUERTO RICO"]
    log(f"  Storm Events {y}: {len(rows)} Puerto Rico rows ({name})")
    return rows


def all_rows(refresh=False, offline=False):
    """{year: rows} from the cache. A year not cached is read; with refresh, the last three years are read again when NOAA compiled their file again
    (each cache file keeps its file name). Older years are not read again: NOAA recompiles every year's file, mostly unchanged."""
    have = {}
    for p in sorted(CACHE.glob("pr_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        have[int(p.stem[3:])] = d
    if offline:
        if not have:
            raise SystemExit("storm_events --check: cache/stormevents is empty")
        return {y: d["rows"] for y, d in have.items()}
    idx = files() if refresh or not have else None
    if idx:
        CACHE.mkdir(parents=True, exist_ok=True)
        for y, (name, _) in sorted(idx.items()):
            if y in have and (have[y].get("file") == name or y < max(idx) - 2):
                continue
            d = {"file": name, "rows": year_rows(y, name)}
            (CACHE / f"pr_{y}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            have[y] = d
    return {y: d["rows"] for y, d in have.items()}


def columns(ids, refresh=False, offline=False):
    """The series by year: all events and floods; municipios from type C rows, Puerto Rico from every row.
    Only whole years: the year of the newest month is left out unless that month is December."""
    rows = all_rows(refresh, offline)
    keys = ("storm_events", "storm_floods")
    out = {k: {} for k in keys}
    notes = {}
    newest = max((r["BEGIN_YEARMONTH"] for rs in rows.values() for r in rs), default="")
    last = int(newest[:4]) if newest[4:] == "12" else int(newest[:4]) - 1
    for y in sorted(y for y in rows if y <= last):
        acc = {k: {} for k in keys}
        isl = dict.fromkeys(keys, 0.0)
        unplaced = 0
        for r in rows[y]:
            v = {"storm_events": 1, "storm_floods": r["EVENT_TYPE"] in FLOODS}
            for k in keys:
                isl[k] += v[k]
            if r["CZ_TYPE"] == "C":
                f = "72" + r["CZ_FIPS"].zfill(3)
                if f not in ids:
                    unplaced += 1
                    continue
                for k in keys:
                    acc[k][f] = acc[k].get(f, 0) + v[k]
        for k in keys:
            out[k][str(y)] = [round(acc[k].get(f, 0)) for f in ids] + [round(isl[k])]
        notes[str(y)] = {"rows": len(rows[y]), "zone_rows": sum(r["CZ_TYPE"] == "Z" for r in rows[y]), "unknown_fips": unplaced}
    return out, {"newest_month": newest, "last_year": last, "years": notes}


if __name__ == "__main__":
    import housing_series as hs
    _, fips = hs.municipalities()
    cols, n = columns(list(fips), refresh="--refresh" in sys.argv)
    for y in sorted(cols["storm_events"])[-5:]:
        print(y, cols["storm_events"][y][-1], cols["storm_floods"][y][-1], n["years"][y])
    print("newest month", n["newest_month"])
