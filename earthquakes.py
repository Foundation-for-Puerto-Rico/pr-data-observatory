"""Earthquakes around Puerto Rico as a map layer (decision 121): every event of magnitude 2.5 or more since 2000 in USGS's ComCat catalog, which carries the
Puerto Rico Seismic Network's locations (network "pr"). The map reads the last 30 days live from the same catalog when the layer is switched on
(core/facilities.js), so the file holds the history and the browser adds what is new.

Source:
  USGS ComCat earthquake catalog, FDSN event web service (https://earthquake.usgs.gov/fdsnws/event/1/), no key, US Government work (public domain).
  The box of environment_series.py (17.4 to 19.0 N, 68.4 to 64.9 W), wide enough for 25 km around every coast; one request a year.

Output:
  site/data/earthquakes.geojson   one point per event, largest first (drawn underneath): id (USGS event id, for its page), m (magnitude), mt (magnitude
                                  type), d (depth, km), t (time, UTC, to the minute), mu (the municipio that holds the epicenter or, offshore, the nearest within
                                  25 km, as the counts of hazard_series.json place them; null farther out) and w (seq: the southwest sequence of 2019-12-28 to
                                  2020-12-31, only on those events; the map marks the last 30 days "new"). Epicenters to 3 decimals (about 100 m), well inside
                                  the location's uncertainty.

  python earthquakes.py              # build from the cache (reads the years not cached yet)
  python earthquakes.py --refresh    # read the last two years again, then build
  python earthquakes.py --check      # rebuild in memory from the cache and compare with the published file
"""
import json
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path

import requests

import environment_series as es
import housing_series as hs
import place_codes

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "earthquakes"
OUT = ROOT / "site" / "data" / "earthquakes.geojson"
URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
BOX = es.QUAKE_BOX
FIRST, MIN_MAG, KM = 2000, 2.5, es.QUAKE_KM
SEQ = ("2019-12-28", "2021-01-01")   # the southwest sequence: from the first foreshocks to the end of 2020 (USGS's own window for the sequence's summary)
UA = {"User-Agent": "pr-data-observatory (FPR) earthquakes.py"}


def log(*a):
    print(*a, file=sys.stderr)


def fetch_year(y):
    """Every event of the year in the box, as compact rows [id, lon, lat, depth km, magnitude, magnitude type, time ms]."""
    for attempt in range(4):
        try:
            r = requests.get(URL, headers=UA, timeout=(30, 300), params={"format": "geojson", "starttime": f"{y}-01-01", "endtime": f"{y + 1}-01-01",
                                                                         "minmagnitude": MIN_MAG, "eventtype": "earthquake", "orderby": "time-asc", "limit": 20000, **BOX})
            r.raise_for_status()
            break
        except requests.RequestException as e:
            if attempt == 3:
                raise SystemExit(f"earthquakes: ComCat {y} failed: {e}")
            time.sleep(5 * (attempt + 1))
    feats = r.json()["features"]
    if len(feats) >= 20000:
        raise SystemExit(f"earthquakes: ComCat {y} reached its 20,000-event limit: split the year")
    rows = []
    for f in feats:
        p, c = f["properties"], f["geometry"]["coordinates"]
        if p.get("mag") is None:
            continue
        rows.append([f["id"], round(c[0], 4), round(c[1], 4), round(c[2], 1) if c[2] is not None else None, round(p["mag"], 2), p.get("magType") or "", p["time"]])
    log(f"  ComCat {y}: {len(rows)} earthquakes of magnitude {MIN_MAG} or more")
    return rows


def years_rows(refresh=False, offline=False):
    last = date.today().year
    out = {}
    for y in range(FIRST, last + 1):
        path = CACHE / f"comcat_{y}.json"
        if path.exists() and not (refresh and y >= last - 1):
            out[y] = json.loads(path.read_text(encoding="utf-8"))
            continue
        if offline:
            raise SystemExit(f"earthquakes --check: comcat_{y}.json is not in the cache")
        out[y] = fetch_year(y)
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out[y], separators=(",", ":")), encoding="utf-8")
    return out


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def assemble(rows_by_year, munis=None):
    rows = [r for y in sorted(rows_by_year) for r in rows_by_year[y]]
    seen, uniq = set(), []
    for r in rows:   # an event near midnight of 31 December can come in two years' answers
        if r[0] not in seen:
            seen.add(r[0])
            uniq.append(r)
    names, fips = hs.municipalities()
    name_of = dict(zip(fips, names))
    if munis is None:
        munis = es.Munis(list(fips))
    where = munis.points([r[1:3] for r in uniq], KM)
    feats = []
    for r, w in zip(uniq, where):
        t = iso(r[6])
        p = {"id": r[0], "m": round(r[4], 1), "mt": r[5], "d": r[3], "t": t, "mu": name_of.get(w)}
        if SEQ[0] <= t[:10] < SEQ[1]:
            p["w"] = "seq"
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(r[1], 3), round(r[2], 3)]}, "properties": p})
    feats.sort(key=lambda f: (-f["properties"]["m"], f["properties"]["t"]))
    big = feats[0]["properties"] if feats else {}
    newest = max((f["properties"]["t"] for f in feats), default=None)
    notes = {"events": len(feats), "since": FIRST, "min_mag": MIN_MAG, "newest": newest,
             "placed": sum(1 for f in feats if f["properties"]["mu"]), "beyond_25km": sum(1 for f in feats if not f["properties"]["mu"]),
             "sequence_2020": sum(1 for f in feats if f["properties"].get("w") == "seq"),
             "m4": sum(1 for f in feats if f["properties"]["m"] >= 4), "m5": sum(1 for f in feats if f["properties"]["m"] >= 5),
             "strongest": {"m": big.get("m"), "t": big.get("t"), "mu": big.get("mu"), "id": big.get("id")}}
    return {"type": "FeatureCollection", "source": "usgs_comcat", "vintage": (newest or "")[:10], "as_of": (newest or "")[:10], "notes": notes, "features": feats}


def dump(d):
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"))


def build(refresh=False, check=False):
    doc = place_codes.apply(OUT.name, assemble(years_rows(refresh=refresh, offline=check)))   # the Census code beside each municipio name (place_codes.py)
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8"))
        old.pop("built", None)
        same = dump(old) == dump(doc)
        print("earthquakes --check:", "same" if same else "DIFFERENT")
        return 0 if same else 1
    OUT.write_text(dump({**{k: v for k, v in doc.items() if k != "features"}, "built": date.today().isoformat(), "features": doc["features"]}), encoding="utf-8", newline="\n")
    n = doc["notes"]
    log(f"earthquakes: {n['events']:,} events since {FIRST} ({n['placed']:,} placed in a municipio, {n['sequence_2020']:,} in the 2019-2020 sequence); "
        f"strongest M{n['strongest']['m']} {n['strongest']['t']}; newest {n['newest']}; {OUT.stat().st_size / 1024:,.0f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(build(refresh="--refresh" in sys.argv, check="--check" in sys.argv))
