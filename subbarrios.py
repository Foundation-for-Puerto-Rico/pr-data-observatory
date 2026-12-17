"""Subbarrios of Puerto Rico for the PR Data Observatory: the Census Bureau's subdivisions of a barrio (subminor civil divisions), mostly in San Juan, with their
2020 Census residents and housing units.

    python subbarrios.py            # read TIGERweb if cache/subbarrios/ is empty, then build site/data/subbarrios.geojson
    python subbarrios.py --refresh  # read TIGERweb again
    python subbarrios.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source (US Government work, public domain; no key): the Census Bureau's TIGERweb map service Places_CouSub_ConCity_SubMCD, layer 23 (Subbarrios of the
2020 Census), with POP100 (residents) and HU100 (housing units) of the 2020 Census. 145 subbarrios on 2026-12-10, in 30 barrios of 23 municipios:
72 in eight barrios of San Juan (40 in Santurce), the others in the town-center barrio of their municipio, except two barrios (Canas Urbano in Ponce,
Aguirre in Salinas).

Writes site/data/subbarrios.geojson, one polygon per subbarrio, simplified to about 10 m: g (GEOID), n (name), b (barrio), m (municipio), p (2020 residents),
h (2020 housing units), a (land, km²), d (residents per km² of land), c (class of d for the map: 1 under 1,000 ... 5 at 10,000 or more).
docs/subbarrios.md has the details.
"""
import json
import sys
from datetime import date
from pathlib import Path

import requests
from shapely.geometry import mapping, shape
import shapely

import housing_series as hs
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "subbarrios"
OUT = hs.OUT
OUT_LAYER = OUT / "subbarrios.geojson"
log = hs.log

SERVICE = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Places_CouSub_ConCity_SubMCD/MapServer/23"
FIELDS = "GEOID,BASENAME,COUNTY,COUSUB,POP100,HU100,AREALAND,AREAWATER"
FLOOR = 130   # fewer subbarrios than this means the service changed: stop
SIMPLIFY_DEG = 0.0001   # about 10 m
BREAKS = [1000, 2500, 5000, 10000]   # residents per km² of land: the map's classes


def fetch(refresh=False):
    p = CACHE / "layer23.geojson"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    log("  TIGERweb subbarrios (2020 Census) ...")
    r = requests.get(SERVICE + "/query", params={"where": "STATE='72'", "outFields": FIELDS, "f": "geojson", "outSR": 4326, "geometryPrecision": 6,
                                                 "returnGeometry": "true"}, timeout=300)
    r.raise_for_status()
    fc = r.json()
    if "features" not in fc:
        raise SystemExit(f"subbarrios: TIGERweb answered without features: {str(fc)[:200]}")
    fc["read"] = date.today().isoformat()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(fc, separators=(",", ":")), encoding="utf-8")
    return fc


def assemble(fc):
    feats = fc["features"]
    if len(feats) < FLOOR:
        raise SystemExit(f"subbarrios: only {len(feats)} subbarrios in TIGERweb's answer: the service changed")
    bfc = json.loads((OUT / "barrios.geojson").read_text(encoding="utf-8"))
    barrio = {f["properties"]["geoid"]: f["properties"]["barrio"] for f in bfc["features"]}
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    muni = {f["properties"]["GEOID"]: f["properties"]["municipality"] for f in mfc["features"]}
    out, missing = [], []
    for f in sorted(feats, key=lambda f: f["properties"]["GEOID"]):
        p = f["properties"]
        bg = "72" + p["COUNTY"] + p["COUSUB"]
        if bg not in barrio or "72" + p["COUNTY"] not in muni:
            missing.append(p["GEOID"])
            continue
        g = shape(f["geometry"]).buffer(0).simplify(SIMPLIFY_DEG, preserve_topology=True)
        g = shapely.set_precision(g, 0.00001)
        land = (p.get("AREALAND") or 0) / 1e6
        pop, hu = p.get("POP100") or 0, p.get("HU100") or 0
        dens = round(pop / land) if land > 0 else None
        cls = 1 + sum(1 for b in BREAKS if dens is not None and dens >= b)
        out.append({"type": "Feature", "geometry": json.loads(json.dumps(mapping(g))),
                    "properties": {"g": p["GEOID"], "n": p["BASENAME"], "b": barrio[bg], "m": muni["72" + p["COUNTY"]], "p": pop, "h": hu,
                                   "a": round(land, 3), "d": dens, "c": cls}})
    if missing:
        raise SystemExit(f"subbarrios: {len(missing)} subbarrios in a barrio or municipio not in barrios.geojson: {missing[:5]}")
    notes = {"subbarrios": len(out), "municipios": len({f["properties"]["m"] for f in out}), "barrios": len({f["properties"]["b"] + f["properties"]["m"] for f in out}),
             "san_juan": sum(1 for f in out if f["properties"]["m"] == "San Juan"), "residents_2020": sum(f["properties"]["p"] for f in out),
             "housing_units_2020": sum(f["properties"]["h"] for f in out), "density_breaks": BREAKS, "simplified_deg": SIMPLIFY_DEG, "read": fc.get("read"),
             "source": "subbarrios.py: US Census Bureau, TIGERweb Places_CouSub_ConCity_SubMCD layer 23 (Subbarrios, 2020 Census), with POP100 and HU100"}
    return {"type": "FeatureCollection", "vintage": "2020", "as_of": "2020", "notes": notes, "features": out}


def build(refresh=False, check=False):
    if check and not (CACHE / "layer23.geojson").exists():
        print("subbarrios: nothing cached in cache/subbarrios/: run python subbarrios.py first")
        return 1
    layer = assemble(fetch(refresh and not check))
    n = layer["notes"]
    log(f"subbarrios: {n['subbarrios']} in {n['barrios']} barrios of {n['municipios']} municipios ({n['san_juan']} in San Juan); "
        f"{n['residents_2020']:,} residents and {n['housing_units_2020']:,} housing units in 2020")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python subbarrios.py")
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
