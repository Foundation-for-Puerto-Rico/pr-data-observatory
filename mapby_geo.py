"""Outlines of the larger areas the 2D map can be shaded by (decision 133, step 3b; docs/map-by.md): the 7 tourism regions of the Puerto Rico Tourism
Company and the 8 senatorial districts of the plan of 2022, each as one outline.

    python mapby_geo.py           # write site/data/geo/mapby.geojson
    python mapby_geo.py --check   # exit 1 when the published file differs from a fresh build (nothing written)

Reads only files of the observatory (no network):
  - site/data/municipios.geojson and site/data/geo/regions.json (regions.py): a tourism region is the union of its municipios;
  - site/data/legislative_districts.geojson (legislative_districts.py): a senatorial district is the union of the 5 representative districts it holds.
The 40 representative districts are drawn from legislative_districts.geojson itself, so they are not repeated here.

Each feature: id (reg-… or sd-1 … sd-8), kind (tourism or senate) and its outline, to 4 decimals (about 10 m), as the representative districts are drawn.
Checks that stop the build: 7 tourism regions that hold the 78 municipios once each; 8 senatorial districts of 5 representative districts each.
"""
import json
import sys
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape
from shapely.ops import unary_union
import header

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site" / "data" / "geo" / "mapby.geojson"
EPS = 1e-6   # closes the hairline gaps between neighbours' outlines before the union, then gives the width back


def rnd(g, nd=4):
    def r(c):
        return [round(c[0], nd), round(c[1], nd)] if isinstance(c[0], (int, float)) else [r(x) for x in c]
    return {"type": g["type"], "coordinates": r(g["coordinates"])}


def union(geoms):
    u = unary_union([g.buffer(EPS) for g in geoms]).buffer(-EPS).simplify(0.0001, preserve_topology=True)
    return shapely.set_precision(u, 1e-4)   # on a grid of 4 decimals, kept valid (rounding each point alone can make a ring cross itself)


def build():
    munis = json.loads((ROOT / "site" / "data" / "municipios.geojson").read_text(encoding="utf-8"))["features"]
    regions = json.loads((ROOT / "site" / "data" / "geo" / "regions.json").read_text(encoding="utf-8"))["regions"]
    house = json.loads((ROOT / "site" / "data" / "legislative_districts.geojson").read_text(encoding="utf-8"))["features"]
    by = {str(f["properties"]["GEOID"])[:5]: shape(f["geometry"]) for f in munis}
    tourism = [r for r in regions if r["kind"] == "tourism"]
    held = [g for r in tourism for g in r["ids"]]
    if len(tourism) != 7 or len(held) != 78 or set(held) != set(by):
        sys.exit("mapby_geo: the tourism regions do not hold the 78 municipios once each")
    feats = []
    for r in tourism:
        feats.append({"type": "Feature", "properties": {"id": r["id"], "kind": "tourism"}, "geometry": rnd(mapping(union([by[g] for g in r["ids"]])))})
    for s in range(1, 9):
        parts = [shape(f["geometry"]) for f in house if f["properties"]["s"] == s]
        if len(parts) != 5:
            sys.exit(f"mapby_geo: senatorial district {s} holds {len(parts)} representative districts, not 5")
        feats.append({"type": "Feature", "properties": {"id": f"sd-{s}", "kind": "senate"}, "geometry": rnd(mapping(union(parts)))})
    doc = {"type": "FeatureCollection", "note": "Built by mapby_geo.py from municipios.geojson, regions.json and legislative_districts.geojson", "features": feats}
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    text = build()
    if "--check" in argv:
        same = OUT.exists() and header.same_text(OUT.read_text(encoding="utf-8"), text)
        print("mapby_geo: up to date" if same else "mapby_geo: site/data/geo/mapby.geojson differs from a fresh build")
        return 0 if same else 1
    OUT.write_bytes(text.encode("utf-8"))
    print(f"mapby_geo: wrote {OUT.relative_to(ROOT)} ({len(text):,} bytes, {text.count('Feature') - 1} features)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
