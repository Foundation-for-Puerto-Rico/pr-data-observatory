"""Tide gauges of Puerto Rico for the PR Data Observatory, from NOAA's Center for Operational Oceanographic Products and Services (CO-OPS).

    python tide_gauges.py            # read the station list if cache/tide_gauges/ is empty, then build site/data/tide_gauges.geojson
    python tide_gauges.py --refresh  # read it again
    python tide_gauges.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source (US Government work, public domain; no key): the CO-OPS metadata API,
https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=waterlevels (every station that measures water level; 13 in Puerto Rico on
2026-12-19), and each station's details (the day it was established). Each station has its own page on tidesandcurrents.noaa.gov with its live water
level, tide predictions and, for the long-running ones, its sea-level trend; the map links to it.

Writes site/data/tide_gauges.geojson, one point per station: id (NOAA's station id), name, municipio (the municipio whose 2020 Census outline holds the
point, or the nearest one for a gauge at sea) and geoid (its 5-digit Census code), k (T: NOAA predicts tides there; W: water level only, a newer station) and est (the year the
station was established). docs/dx4-point-layers.md has the details.
"""
import json
import sys
from datetime import date
from pathlib import Path

import requests
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

import housing_series as hs
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "tide_gauges"
OUT = hs.OUT
OUT_LAYER = OUT / "tide_gauges.geojson"
log = hs.log

API = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=waterlevels"
DETAILS = "https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/{id}/details.json"
LANDING = "https://tidesandcurrents.noaa.gov/"
FLOOR = 10   # fewer Puerto Rico stations than this means the API changed: stop


def fetch(refresh=False):
    """{'read': date read, 'stations': the Puerto Rico stations with their details}, cached in cache/tide_gauges/coops_pr.json."""
    p = CACHE / "coops_pr.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    log("  CO-OPS station list ...")
    r = requests.get(API, timeout=120)
    r.raise_for_status()
    st = [s for s in r.json()["stations"] if s.get("state") == "PR"]
    for s in st:
        d = requests.get(DETAILS.format(id=s["id"]), timeout=60)
        d.raise_for_status()
        s["details"] = d.json()
    out = {"read": date.today().isoformat(), "url": API, "stations": st}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def assemble(src):
    st = src["stations"]
    if len(st) < FLOOR:
        raise SystemExit(f"tide_gauges: only {len(st)} Puerto Rico water-level stations in the CO-OPS list: the API changed")
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    mun = [(f["properties"]["municipality"], shape(f["geometry"])) for f in mfc["features"]]
    geoid = {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}
    tree = STRtree([g for _, g in mun])
    feats, at_sea = [], 0
    for s in sorted(st, key=lambda x: x["id"]):
        lon, lat = float(s["lng"]), float(s["lat"])
        pt = Point(lon, lat)
        hit = [mun[i][0] for i in tree.query(pt) if mun[i][1].covers(pt)]
        if not hit:   # a pier or a buoy off the generalized coast: the nearest outline
            at_sea += 1
            hit = [mun[int(tree.nearest(pt))][0]]
        muni = hit[0]
        est = ((s.get("details") or {}).get("established") or "")[:4]
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
                      "properties": {"id": str(s["id"]), "name": " ".join(s["name"].split()), "municipio": muni, "geoid": geoid[muni],
                                     "k": "T" if s.get("tidal") else "W", "est": int(est) if est.isdigit() else None}})
    years = sorted(f["properties"]["est"] for f in feats if f["properties"]["est"])
    notes = {"stations": len(feats), "tidal": sum(1 for f in feats if f["properties"]["k"] == "T"), "read": src["read"],
             "oldest": years[0] if years else None, "newest": years[-1] if years else None, "off_the_outlines": at_sea,
             "source": "tide_gauges.py: NOAA CO-OPS metadata API, water-level stations in Puerto Rico"}
    return {"type": "FeatureCollection", "vintage": src["read"], "as_of": src["read"], "notes": notes, "features": feats}


def build(refresh=False, check=False):
    if check and not (CACHE / "coops_pr.json").exists():
        print("tide_gauges: nothing cached in cache/tide_gauges/: run python tide_gauges.py first")
        return 1
    layer = assemble(fetch(refresh and not check))
    n = layer["notes"]
    log(f"tide_gauges: {n['stations']} water-level stations ({n['tidal']} with tide predictions), established {n['oldest']} to {n['newest']}")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python tide_gauges.py")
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
