"""Air quality monitors of Puerto Rico for the PR Data Observatory, from the EPA's AirData pre-generated files.

    python air_quality.py            # download the yearly files missing from cache/air_quality/, then build site/data/air_monitors.geojson
    python air_quality.py --refresh  # download them again (EPA revises the latest years as agencies certify their data)
    python air_quality.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source (US Government work, public domain; no key): EPA AirData, https://aqs.epa.gov/aqsweb/airdata/download_files.html, which publishes a
summary of the Air Quality System (AQS) every year:
  annual_conc_by_monitor_YYYY.zip   one row per monitor, pollutant and standard: the yearly mean, percentiles and how complete the year is;
  annual_aqi_by_county_YYYY.zip     one row per county (municipio in Puerto Rico): the days in each Air Quality Index (AQI) category.
Puerto Rico's monitors are run by the Departamento de Recursos Naturales y Ambientales (DRNA). Only some municipios have one (9 in 2025).

Writes site/data/air_monitors.geojson, one point per monitoring site that reported a criteria pollutant in the last FIVE years: id (the AQS site id,
72-county-site; EPA's site names are often a street or 'residential area', so the map names the municipio), municipio and geoid (the municipio whose 2020 Census outline holds the point), pol (the
pollutants it measured in its last year: PM2.5, PM10, SO2, O3, CO, NO2, Pb), last (that year), c (the map's color: pm25 when it measures
PM2.5, so2 when it measures SO2 and not PM2.5, other), pm25 (the yearly mean of PM2.5, in µg/m³, by the
2024 annual standard, from the last year that has one), pm25y (its year), pm25ok (EPA's completeness indicator: 1 when the year has enough
samples to compare with the standard), so2 (the 99th percentile of the daily highest hour of SO2, in ppb, by the 2010 one-hour standard) with
so2y and so2ok, and the municipio's AQI days in the last year: aqiy, days, good, mod (moderate), usg (unhealthy for sensitive groups or worse).
docs/dx4-point-layers.md has the details.
"""
import csv
import io
import json
import re
import sys
import unicodedata
import zipfile
from datetime import date
from pathlib import Path

import requests
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

import housing_series as hs
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "air_quality"
OUT = hs.OUT
OUT_LAYER = OUT / "air_monitors.geojson"
log = hs.log

BASE = "https://aqs.epa.gov/aqsweb/airdata/"
LANDING = BASE + "download_files.html"
YEARS = 5      # the window: a site that reported in none of the last five years is left out
FLOOR = 5      # fewer Puerto Rico sites than this means the files changed: stop
# AQS parameter codes of the criteria pollutants, and the short name the layer gives each
POLLUTANTS = {"88101": "PM2.5", "88502": "PM2.5", "81102": "PM10", "85101": "PM10", "42401": "SO2", "44201": "O3", "42101": "CO",
              "42602": "NO2", "14129": "Pb", "12128": "Pb"}
PM25_STANDARD, SO2_STANDARD = "PM25 Annual 2024", "SO2 1-hour 2010"


def latest_year():
    """The newest year EPA lists: the page names every yearly file."""
    r = requests.get(LANDING, timeout=60)
    r.raise_for_status()
    years = sorted({int(t[-8:-4]) for t in re.findall(r"annual_conc_by_monitor_\d{4}\.zip", r.text)})
    if not years:
        raise SystemExit("air_quality: no annual_conc_by_monitor file listed on " + LANDING)
    return years[-1]


def rows(name, state_col):
    """The Puerto Rico rows of a cached yearly zip."""
    with zipfile.ZipFile(CACHE / name) as z:
        with z.open(z.namelist()[0]) as f:
            return [r for r in csv.DictReader(io.TextIOWrapper(f, encoding="latin-1")) if r.get(state_col) == "Puerto Rico"]


def fetch(refresh=False):
    """Download the yearly files of the window into cache/air_quality/ (only the missing ones, unless refresh), and return the window's years."""
    CACHE.mkdir(parents=True, exist_ok=True)
    have = sorted(int(p.stem[-4:]) for p in CACHE.glob("annual_conc_by_monitor_*.zip"))
    if have and not refresh:
        last = have[-1]
    else:
        last = min(latest_year(), date.today().year - 1)   # the current year's file covers only the months so far: the window ends with the last whole year
    years = list(range(last - YEARS + 1, last + 1))
    for y in years:
        for kind in ("annual_conc_by_monitor", "annual_aqi_by_county"):
            p = CACHE / f"{kind}_{y}.zip"
            if p.exists() and not refresh:
                continue
            log(f"  {p.name} ...")
            r = requests.get(BASE + p.name, timeout=300)
            r.raise_for_status()
            p.write_bytes(r.content)
    (CACHE / "read.json").write_text(json.dumps({"read": date.today().isoformat(), "years": years}), encoding="utf-8")
    return years


def num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def assemble(years, read):
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    mun = [(f["properties"]["municipality"], shape(f["geometry"])) for f in mfc["features"]]
    geoid = {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}
    by_code = {g[2:]: m for m, g in geoid.items()}   # the county part of the GEOID is the AQS county code
    tree = STRtree([g for _, g in mun])
    sites, aqi = {}, {}
    for y in years:
        for r in rows(f"annual_conc_by_monitor_{y}.zip", "State Name"):
            code = r["Parameter Code"]
            if code not in POLLUTANTS or r.get("Event Type") not in ("No Events", "Events Excluded"):
                continue   # 'Events Included' repeats the row with exceptional events (fires, dust) kept in: the excluded one is the regulatory figure
            sid = f"72-{r['County Code']}-{r['Site Num']}"
            s = sites.setdefault(sid, {"lat": num(r["Latitude"]), "lon": num(r["Longitude"]), "county": r["County Code"], "pol": {}, "pm25": None, "so2": None})
            s["pol"].setdefault(y, set()).add(POLLUTANTS[code])
            if code == "88101" and r["Pollutant Standard"] == PM25_STANDARD and num(r["Arithmetic Mean"]) is not None:
                cand = (y, r["Completeness Indicator"] == "Y", num(r["Arithmetic Mean"]))
                if s["pm25"] is None or cand[:2] > s["pm25"][:2]:   # the latest year; within a year, a complete monitor before an incomplete one
                    s["pm25"] = cand
            if code == "42401" and r["Pollutant Standard"] == SO2_STANDARD and num(r["99th Percentile"]) is not None:
                cand = (y, r["Completeness Indicator"] == "Y", num(r["99th Percentile"]))
                if s["so2"] is None or cand[:2] > s["so2"][:2]:
                    s["so2"] = cand
        for r in rows(f"annual_aqi_by_county_{y}.zip", "State"):
            aqi[(r["County"], y)] = r
    aqi_by_muni = {}
    for (county, y), r in aqi.items():   # EPA's county names lose accents (and Mayagüez reads 'Mayagnez'): match on the outline instead
        aqi_by_muni.setdefault(county, {})[y] = r
    feats = []
    for sid, s in sorted(sites.items()):
        pt = Point(s["lon"], s["lat"])
        hit = [mun[i][0] for i in tree.query(pt) if mun[i][1].covers(pt)]
        muni = hit[0] if hit else by_code.get(s["county"])
        if muni is None:
            muni = mun[int(tree.nearest(pt))][0]
        last = max(s["pol"])
        p = {"id": sid, "municipio": muni, "geoid": geoid[muni],
             "pol": sorted(s["pol"][last]), "last": last}
        p["c"] = "pm25" if "PM2.5" in p["pol"] else "so2" if "SO2" in p["pol"] else "other"   # the map's color: what the site measures
        if s["pm25"]:
            p.update(pm25=round(s["pm25"][2], 1), pm25y=s["pm25"][0], pm25ok=int(s["pm25"][1]))
        if s["so2"]:
            p.update(so2=round(s["so2"][2], 1), so2y=s["so2"][0], so2ok=int(s["so2"][1]))
        county = next((c for c in aqi_by_muni if fold(c) == fold(muni)), None)
        if county:
            y = max(aqi_by_muni[county])
            a = aqi_by_muni[county][y]
            usg = sum(int(a[k]) for k in ("Unhealthy for Sensitive Groups Days", "Unhealthy Days", "Very Unhealthy Days", "Hazardous Days"))
            p.update(aqiy=y, days=int(a["Days with AQI"]), good=int(a["Good Days"]), mod=int(a["Moderate Days"]), usg=usg)
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(s["lon"], 5), round(s["lat"], 5)]}, "properties": p})
    if len(feats) < FLOOR:
        raise SystemExit(f"air_quality: only {len(feats)} Puerto Rico monitoring sites in the AirData files: the files changed")
    notes = {"sites": len(feats), "municipios": len({f["properties"]["municipio"] for f in feats}), "years": [years[0], years[-1]], "read": read,
             "with_pm25": sum(1 for f in feats if "pm25" in f["properties"]), "with_so2": sum(1 for f in feats if "so2" in f["properties"]),
             "source": "air_quality.py: EPA AirData annual_conc_by_monitor and annual_aqi_by_county, Puerto Rico rows"}
    return {"type": "FeatureCollection", "vintage": read, "as_of": read, "notes": notes, "features": feats}


def fold(s):
    """A municipio name without accents or case, with EPA's 'Mayagnez' read as Mayagüez."""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace("mayagnez", "mayaguez")
    return " ".join(s.split())


def build(refresh=False, check=False):
    meta = CACHE / "read.json"
    if check and not meta.exists():
        print("air_quality: nothing cached in cache/air_quality/: run python air_quality.py first")
        return 1
    if check:
        m = json.loads(meta.read_text(encoding="utf-8"))
        years, read = m["years"], m["read"]
    else:
        years = fetch(refresh)
        read = json.loads(meta.read_text(encoding="utf-8"))["read"]
    layer = assemble(years, read)
    n = layer["notes"]
    log(f"air_quality: {n['sites']} monitoring sites in {n['municipios']} municipios, {years[0]}-{years[-1]}; {n['with_pm25']} with PM2.5, {n['with_so2']} with SO2")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python air_quality.py")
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
