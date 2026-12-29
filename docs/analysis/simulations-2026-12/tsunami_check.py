"""Our own count of the residents in two USGS tsunami zones, to compare with the USGS's (docs/simulations.md, section 4).

  python docs/analysis/simulations-2026-12/tsunami_check.py   print the residents by municipio, ours and the USGS's, for the two tsunamis of tsunami_walk.py. Needs the files that
                                                                tsunami_walk.py keeps in cache/tsunami; downloads the 2020 census blocks and streets once (50 MB).

A block's residents count in the proportion of its streets that the zone covers: the area of the USGS's streets in the block over 10 m (the width the USGS
gives a street) times the length of the block's streets in the Census Bureau's file. Prepared with Claude (AI) for FPR, 2026-12-28.
"""
import collections
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import requests
import shapefile
import shapely
from pyproj import Transformer
from shapely.geometry import LineString, shape

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
import tsunami_walk as W   # noqa: E402

TIGER = "https://www2.census.gov/geo/tiger/TIGER2020/"
to_utm = Transformer.from_crs(4269, 26919, always_xy=True)


def utm(g):
    return shapely.transform(np.array(g, dtype=object), lambda c: np.column_stack(to_utm.transform(c[:, 0], c[:, 1])))


def layer(path):
    p = W.CACHE / Path(path).name
    if not p.exists():
        r = requests.get(TIGER + path, headers=W.UA, timeout=300)
        r.raise_for_status()
        p.write_bytes(r.content)
    with zipfile.ZipFile(p) as z:
        return shapefile.Reader(**{e: io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith("." + e)))) for e in ("shp", "shx", "dbf")})


def main():
    W.fetch()
    meta = json.loads(W.META.read_text(encoding="utf-8"))["coasts"]
    names = {f["properties"]["GEOID"]: f["properties"]["municipality"] for f in json.loads((W.OUT / "municipios.geojson").read_text(encoding="utf-8"))["features"]}
    blocks = [(s.record["GEOID20"][:5], s.record["POP20"], s.shape) for s in layer("TABBLOCK20/tl_2020_72_tabblock20.zip").iterShapeRecords() if s.record["POP20"]]
    for key, spec in W.COASTS.items():
        munis = {m["geoid"]: m["zone"] for m in meta[key]["municipios"]}
        mine = [b for b in blocks if b[0] in munis]
        geo = utm([shapely.make_valid(shape(b[2].__geo_interface__)) for b in mine])
        roads = utm([LineString(s.shape.points) for g in munis for s in layer(f"ROADS/tl_2020_{g}_roads.zip").iterShapeRecords() if s.record["MTFCC"] in ("S1100", "S1200", "S1400", "S1640")])
        zone = utm(W.read_map(spec["map"])[0])
        z, b = shapely.STRtree(geo).query(zone, predicate="intersects")
        covered = np.bincount(b, shapely.area(shapely.intersection(zone[z], geo[b])), len(mine))
        tree, count = shapely.STRtree(roads), collections.Counter()
        for k in np.nonzero(covered > 20)[0]:
            near = geo[k].buffer(8)
            length = shapely.length(shapely.intersection(roads[tree.query(near)], near)).sum()
            count[mine[k][0]] += mine[k][1] * min(1, covered[k] / max(10 * length, 1))
        print(f"{key}: ours {sum(count.values()):,.0f}, USGS {sum(munis.values()):,}")
        for g, n in sorted(munis.items(), key=lambda t: -t[1]):
            print(f"  {names[g]}: {count[g]:,.0f}, {n:,}")


if __name__ == "__main__":
    main()
