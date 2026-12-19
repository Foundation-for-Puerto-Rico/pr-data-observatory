"""Wind turbines of Puerto Rico for the PR Data Observatory, from the US Wind Turbine Database (USWTDB).

    python wind_turbines.py            # read the USWTDB if cache/wind_turbines/ is empty, then build site/data/wind_turbines.geojson
    python wind_turbines.py --refresh  # read the USWTDB again
    python wind_turbines.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source (public domain; no key): the USWTDB API of the US Geological Survey, Lawrence Berkeley National Laboratory and American Clean Power,
https://energy.usgs.gov/api/uswtdb/v1/turbines?t_state=eq.PR (63 turbines in 5 projects on 2026-12-19, release V9_1_20260928). The API gives no
release name, so the file's date is the day it was read.

Writes site/data/wind_turbines.geojson, one point per turbine: id (the USWTDB case id), project (the project's name; blank when USWTDB does not know it), municipio (the municipio whose
2020 Census outline holds the point) and geoid (its 5-digit Census code), year (the project's year online), kw (the turbine's rated capacity, kW),
hh (hub height, m), rd (rotor diameter, m), th (total height to the blade tip, m), maker and model, ptn (turbines in the project), pmw (the
project's capacity, MW), loc (USWTDB's confidence in the location: 1 low to 3 high), img (the date of the image the location was checked on) and
retro (1 when the turbine was partly or fully repowered, with retro_yr). The notes give the counts by project. docs/dx4-point-layers.md has the details.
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
CACHE = ROOT / "cache" / "wind_turbines"
OUT = hs.OUT
OUT_LAYER = OUT / "wind_turbines.geojson"
log = hs.log

API = "https://energy.usgs.gov/api/uswtdb/v1/turbines?t_state=eq.PR"
LANDING = "https://energy.usgs.gov/uswtdb/"
FLOOR = 40   # fewer Puerto Rico turbines than this means the API changed: stop


def fetch(refresh=False):
    """{'read': date read, 'rows': the Puerto Rico turbines as the API gives them}, cached in cache/wind_turbines/uswtdb_pr.json."""
    p = CACHE / "uswtdb_pr.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    log("  USWTDB API ...")
    r = requests.get(API, timeout=120)
    r.raise_for_status()
    out = {"read": date.today().isoformat(), "url": API, "rows": r.json()}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def mdy(s):
    """'12/3/2017' -> '2017-12-03'; '' or None -> ''."""
    s = (s or "").strip()
    if not s:
        return ""
    m, d, y = s.split("/")
    return f"{y}-{int(m):02d}-{int(d):02d}"


def num(v):
    if v is None or v == "":
        return None
    v = float(v)
    return int(v) if v == int(v) else round(v, 2)


def assemble(src):
    rows = src["rows"]
    if len(rows) < FLOOR:
        raise SystemExit(f"wind_turbines: only {len(rows)} Puerto Rico turbines in the USWTDB answer: the API changed")
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    mun = [(f["properties"]["municipality"], shape(f["geometry"])) for f in mfc["features"]]
    geoid = {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}
    tree = STRtree([g for _, g in mun])
    feats, projects = [], {}
    for x in sorted(rows, key=lambda r: r["case_id"]):
        lon, lat = float(x["xlong"]), float(x["ylat"])
        pt = Point(lon, lat)
        hit = [mun[i][0] for i in tree.query(pt) if mun[i][1].covers(pt)]
        if not hit:   # a turbine just off the generalized coast: the nearest outline
            hit = [mun[int(tree.nearest(pt))][0]]
        muni = hit[0]
        name = " ".join((x.get("p_name") or "").split())
        if name.lower().startswith("unknown"):   # 'unknown San Juan Municipio': USWTDB found the turbine on an image but not its project
            name = ""
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
                      "properties": {"id": x["case_id"], "project": name, "municipio": muni, "geoid": geoid[muni], "year": num(x.get("p_year")),
                                     "kw": num(x.get("t_cap")), "hh": num(x.get("t_hh")), "rd": num(x.get("t_rd")), "th": num(x.get("t_ttlh")),
                                     "maker": x.get("t_manu") or "", "model": x.get("t_model") or "", "ptn": num(x.get("p_tnum")), "pmw": num(x.get("p_cap")),
                                     "loc": num(x.get("t_conf_loc")), "img": mdy(x.get("t_img_date")),
                                     "retro": num(x.get("t_retrofit")) or 0, "retro_yr": num(x.get("t_retro_yr"))}})
        pr = projects.setdefault(name, {"project": name, "municipio": muni, "turbines": 0, "kw": 0, "mw": num(x.get("p_cap"))})
        pr["turbines"] += 1
        pr["kw"] += x.get("t_cap") or 0
    imgs = sorted(f["properties"]["img"] for f in feats if f["properties"]["img"])
    notes = {"turbines": len(feats), "projects": len(projects), "read": src["read"],
             "mw": round(sum(p["mw"] or 0 for p in projects.values()), 1),
             "turbine_kw_known": sum(1 for f in feats if f["properties"]["kw"] is not None),
             "by_project": sorted(projects.values(), key=lambda p: -p["turbines"]),
             "latest_image": imgs[-1] if imgs else "",
             "source": "wind_turbines.py: US Wind Turbine Database (USGS, LBNL, American Clean Power), API, Puerto Rico rows"}
    as_of = src["read"]
    return {"type": "FeatureCollection", "vintage": as_of, "as_of": as_of, "notes": notes, "features": feats}


def build(refresh=False, check=False):
    if check and not (CACHE / "uswtdb_pr.json").exists():
        print("wind_turbines: nothing cached in cache/wind_turbines/: run python wind_turbines.py first")
        return 1
    layer = assemble(fetch(refresh and not check))
    n = layer["notes"]
    log(f"wind_turbines: {n['turbines']} turbines in {n['projects']} projects, {n['mw']} MW: "
        + ", ".join(f"{p['project']} {p['turbines']}" for p in n["by_project"]))
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python wind_turbines.py")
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
