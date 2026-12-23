"""Low spots in the ground for the PR Data Observatory: closed depressions, where rain can pool, found in USGS's 1-meter lidar elevation model of Puerto Rico with
the open-source lidar-rs package; how deep each one is and how much runoff fills it to its rim. Method in docs/low-spots.md.

    pip install -r requirements-lowspots.txt      # lidar-rs and rasterio: only this script uses them, and no scheduled job runs it
    python lowspots.py             # build site/data/low_spots.geojson (reads the elevation tiles and windows missing from cache/lowspots/)
    python lowspots.py --check     # check the published file against its rules (no network, nothing written)

The sources (public domain, USGS):
  - 3D Elevation Program (3DEP), 1-meter digital elevation model, project PR_PuertoRicoUSVI_D24: bare ground (no buildings or trees), from lidar flown between
    27 December 2023 and 20 March 2025. Tiles of 10 x 10 km in UTM zones 19 and 20 (NAD83), read from The National Map's public files on AWS.
  - Lidar-derived closed depression polygons in the karst region of northwest Puerto Rico (Doctor, Smith and Cox, doi 10.5066/P9FEGQZG): 41,677 sinkhole outlines
    from lidar of 2018, each checked by a geologist. They tell which low spots are sinkholes, and they are the independent check of the method.

How it is made (docs/low-spots.md):
  - Grid: the 1 m heights averaged to cells of 2.5 m. The sea and cells with no height are open: water leaves through them.
  - Low spots: lidar-rs fills each depression of the ground to the level where it spills (its rim); the depth is that level minus the ground. Kept: 0.3 m deep or
    more (lidar heights are good to about 0.1 m) and 1,000 m2 or more. Low spots nested in a larger one count as the larger one.
  - Windows: each 10 km tile is worked with 2.5 km of its neighbors around it, and gives the low spots whose own point is in it. Zone 19 gives the land west of
    66 W and zone 20 the land east of it, so none is counted twice.
  - Standing water: lidar tiles draw lakes and wide rivers dead flat. A low spot at least half of which is dead flat is water already, and is left out.
  - Runoff to fill: the volume of the low spot over the land that drains straight to it (lidar-rs's catchment), in mm. It is runoff, the rain that does not soak
    in. Puddles smaller or shallower than what is kept are taken as full. It leaves out water that arrives from another low spot that spills. No figure when
    that land reaches the window's edge, or for sinkholes, which drain underground.
  - Sinkholes: a low spot is one when at least a tenth of it lies in USGS's checked outlines, which cover only the northwest karst.
  - Outlines simplified to about 7.5 m for the map, without the dry patches under 500 m2 inside them, coordinates to 5 decimals. The figures come before that.
  - Checks that stop the build: at least 90% of the USGS outlines of 1,000 m2 or more found (half of each or more); between 5,000 and
    40,000 low spots.
What it cannot see: culverts, storm drains and pumps. A low spot behind a road may empty through a pipe. It is not a flood zone and not a forecast.
No personal data: shapes of the ground.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date
from pathlib import Path

import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "lowspots"
OUT_FILE = hs.OUT / "low_spots.geojson"
log = hs.log

PROJECT = "PR_PuertoRicoUSVI_D24"
TILE_URL = f"/vsicurl/https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/{PROJECT}/TIFF/USGS_1M_{{z}}_x{{x}}y{{y}}_{PROJECT}.tif"
TNM = ("https://tnmaccess.nationalmap.gov/api/v1/products?datasets=Digital%20Elevation%20Model%20(DEM)%201%20meter"
       "&bbox=-67.3,17.85,-65.2,18.55&max=100&offset={offset}&outputFormat=JSON")
SINKS_ITEM = "https://www.sciencebase.gov/catalog/item/63a252ced34e176674f51e1c?format=json"
FLOWN = "2023-12-27/2025-03-20"
CELL = 2.5                      # meters
TILE = 10_000
MARGIN = 2_500                  # meters of the neighbors around each tile
NODATA = -9999.0
MIN_DEPTH = 0.3
MIN_AREA = 1_000
MIN_CELLS = round(MIN_AREA / CELL ** 2)   # lidar-rs fills the smaller ones itself
FLAT_WATER = 0.5
SINK_SHARE = 0.1
SPLIT_LON = -66.0               # the edge between UTM zones 19 and 20
SIMPLIFY = 7.5
MIN_HOLE = 500                  # m2: a smaller dry patch inside a low spot is not drawn
FOUND_MIN, N_RANGE = 0.90, (5_000, 40_000)
WORKERS = 4                     # each window takes about 3 GB of memory


# ── The elevation ────────────────────────────────────────────────────────────
def tile_list():
    """The project's tiles, [zone, x, y] (x and y in units of 10 km: the west and north edges), from The National Map's catalog."""
    import re
    import requests
    f = CACHE / "tiles.json"
    if f.exists():
        return [tuple(t) for t in json.loads(f.read_text())]
    out, offset = set(), 0
    while True:
        r = requests.get(TNM.format(offset=offset), timeout=120)
        r.raise_for_status()
        d = r.json()
        for i in d["items"]:
            m = re.search(rf"1M_(\d+)_x(\d+)y(\d+)_{PROJECT}\.tif", i["downloadURL"])
            if m:
                out.add(tuple(int(v) for v in m.groups()))
        offset += 100
        if offset >= d["total"]:
            break
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(sorted(out)))
    return sorted(out)


def tile(z, x, y):
    """The heights of one tile in cells of CELL m (NaN: none), averaged from the 1 m model; from the cache when read before."""
    import numpy as np
    f = CACHE / "dem" / f"{z}_{x}_{y}.npy"
    if f.exists():
        return np.load(f)
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds
    n = round(TILE / CELL)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2"):
        with rasterio.open(TILE_URL.format(z=z, x=x, y=y)) as d:
            w = from_bounds(x * TILE, y * TILE - TILE, x * TILE + TILE, y * TILE, d.transform)
            a = d.read(1, window=w, out_shape=(n, n), resampling=Resampling.average, masked=True).filled(np.nan).astype("float32")
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp.npy")
    np.save(tmp, a)
    os.replace(tmp, f)
    return a


def window(z, x, y, have):
    """The heights of a tile and MARGIN m of its neighbors (NODATA where there is none)."""
    import numpy as np
    n, m = round(TILE / CELL), round(MARGIN / CELL)
    out = np.full((n + 2 * m, n + 2 * m), NODATA, dtype="float64")
    for dy in (1, 0, -1):               # north, itself, south
        for dx in (-1, 0, 1):
            if (z, x + dx, y + dy) not in have:
                continue
            a = tile(z, x + dx, y + dy)
            r0, c0 = m - dy * n, m + dx * n                                    # where this tile starts in the window
            rs, re_, cs, ce = max(r0, 0), min(r0 + n, n + 2 * m), max(c0, 0), min(c0 + n, n + 2 * m)
            part = a[rs - r0:re_ - r0, cs - c0:ce - c0]
            out[rs:re_, cs:ce] = np.where(np.isfinite(part), part, NODATA)
    return out


# ── The low spots of a window ────────────────────────────────────────────────
def low_spots(Z, west=0.0, north=0.0, epsg=26919, cell=CELL):
    """The low spots of a height array whose top-left corner is (west, north): [(dict, wkb)]. depth m, area m2, volume m3, water (share that is dead flat),
    land m2 (the land that drains straight to it, itself included; None when it reaches the array's edge)."""
    import tempfile
    import lidar_rs
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    def write(path, a):
        with rasterio.open(path, "w", driver="GTiff", height=a.shape[0], width=a.shape[1], count=1, dtype="float32", crs=epsg, nodata=NODATA,
                           transform=from_origin(west, north, cell, cell)) as o:
            o.write(a.astype("float32"), 1)

    def read(path, kind):
        with rasterio.open(path) as f:
            return f.read(1).astype(kind)

    def big(s):
        return [d for d in s["depressions"] if d["area"] >= MIN_AREA and d["max_depth"] >= MIN_DEPTH]
    with tempfile.TemporaryDirectory() as tmp:
        s = lidar_rs.extract_sinks_array(Z, min_size=MIN_CELLS, no_data=NODATA, cell_size=cell)
        if not big(s):
            return []
        # puddles too shallow to keep spill at once: filled, so the land above them counts as draining to the low spot below
        ids = s["region"]
        shallow = (ids > 0) & ~np.isin(ids, [d["region_id"] for d in big(s)])
        dem = str(Path(tmp) / "heights.tif")
        write(dem, np.where(shallow, s["dem_filled"], Z))
        del s
        s = lidar_rs.extract_sinks(dem, MIN_CELLS, tmp)
        keep = big(s)
        if not keep:
            return []
        # on the heights with the small pits filled, or the flow would stop in every one of them
        c = lidar_rs.delineate_catchments(s["refined_dem_path"], s["sink_path"], tmp)
        ids, shed = read(s["region_path"], "int32"), read(c["watershed_path"], "int32")
    flat = np.zeros(Z.shape, dtype=bool)
    flat[:-1, :-1] = (Z[:-1, :-1] == Z[1:, :-1]) & (Z[:-1, :-1] == Z[:-1, 1:])
    nflat = np.bincount(ids[flat & (ids > 0)], minlength=int(ids.max()) + 1)
    # the outermost cells drain off the array and belong to no catchment: a catchment that goes on outside it shows in the ring just inside them
    cut = {int(v) for ring in (1, 2) for side in (shed[ring], shed[-1 - ring], shed[:, ring], shed[:, -1 - ring]) for v in np.unique(side)}
    land = {r["id"]: r["catchment_area"] for r in c["records"]}
    recs = [{"id": d["region_id"], "level": 1, "count": d["count"], "area": d["area"]} for d in keep]
    wkb = lidar_rs.depressions_to_wkb(np.where(np.isin(ids, [q["id"] for q in recs]), ids, 0), recs, geotransform=(west, cell, 0.0, north, 0.0, -cell), cell_size=cell)
    return [({"depth": d["max_depth"], "area": d["area"], "volume": d["volume"], "water": float(nflat[d["region_id"]] / d["count"]),
              "land": None if d["region_id"] in cut else land.get(d["region_id"])}, wkb[d["region_id"]]) for d in keep if d["region_id"] in wkb]


def work(job):
    """One tile's low spots, kept in cache/lowspots/windows/ as [[dict, wkb hex in the tile's UTM zone]]."""
    import shapely
    from pyproj import Transformer
    z, x, y, have = job
    f = CACHE / "windows" / f"{z}_{x}_{y}.json"
    if f.exists():
        return
    Z = window(z, x, y, have)
    west, north = x * TILE - MARGIN, y * TILE + MARGIN
    to_ll = Transformer.from_crs(26900 + z, 4326, always_xy=True)
    out = []
    for d, w in low_spots(Z, west, north, 26900 + z) if (Z != NODATA).any() else []:
        g = shapely.from_wkb(w)
        p = g.representative_point()
        if not (x * TILE <= p.x < x * TILE + TILE and y * TILE - TILE < p.y <= y * TILE):
            continue
        if (to_ll.transform(p.x, p.y)[0] < SPLIT_LON) != (z == 19):
            continue
        out.append([d, g.wkb_hex])
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out))


# ── The published file ───────────────────────────────────────────────────────
def usgs_sinks():
    """USGS's checked sinkhole outlines as (zone 19 polygons, their area in m2), downloaded once."""
    import io
    import zipfile
    import geopandas
    import requests
    d = CACHE / "usgs_sinks"
    if not d.exists():
        item = requests.get(SINKS_ITEM, timeout=120)
        item.raise_for_status()
        url = next(f["url"] for f in item.json()["files"] if f["name"] == "PR_Karst_Sink_Polys.zip")
        r = requests.get(url, timeout=600)
        r.raise_for_status()
        zipfile.ZipFile(io.BytesIO(r.content)).extractall(d)
    g = geopandas.read_file(next(d.rglob("*.shp"))).to_crs(26919).geometry
    return g.make_valid().values


def build():
    import numpy as np
    import shapely
    from pyproj import Transformer
    have = tile_list()
    west_edge, east_edge = 82, 17          # tiles past 66 W that only give the margin
    use = [t for t in have if (t[0] == 19 and t[1] <= west_edge) or (t[0] == 20 and t[1] >= east_edge)]
    log(f"  {len(use)} tiles of 10 km…")
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda t: tile(*t) is None, use))
    log("  low spots by window…")
    with ProcessPoolExecutor(WORKERS) as ex:
        list(ex.map(work, [(*t, frozenset(use)) for t in use]))
    rows, geoms = [], []                   # everything in UTM zone 19 for the overlaps
    z20 = Transformer.from_crs(26920, 26919, always_xy=True)
    for z, x, y in use:
        for d, w in json.loads((CACHE / "windows" / f"{z}_{x}_{y}.json").read_text()):
            g = shapely.from_wkb(w)
            if z == 20:
                g = shapely.transform(g, lambda c: np.column_stack(z20.transform(c[:, 0], c[:, 1])))
            rows.append(d); geoms.append(shapely.make_valid(g))
    geoms = np.array(geoms)
    log(f"  {len(rows)} low spots, {sum(d['water'] >= FLAT_WATER for d in rows)} of them water already")
    sinks = usgs_sinks()
    tree = shapely.STRtree(geoms)
    big = shapely.area(sinks) >= MIN_AREA
    s_i, g_i = tree.query(sinks, predicate="intersects")
    part = shapely.area(shapely.intersection(sinks[s_i], geoms[g_i]))
    found = np.bincount(s_i, weights=part, minlength=len(sinks)) >= 0.5 * shapely.area(sinks)
    share_found = float(found[big].mean())
    log(f"  USGS sinkholes of {MIN_AREA:,} m2 or more found here: {share_found:.1%} of {int(big.sum()):,}")
    # the USGS outlines are nested (a sinkhole inside a sinkhole): merged, so no ground counts twice
    merged = shapely.get_parts(shapely.union_all(sinks))
    m_i, h_i = tree.query(merged, predicate="intersects")
    in_sink = np.bincount(h_i, weights=shapely.area(shapely.intersection(merged[m_i], geoms[h_i])), minlength=len(geoms)) / shapely.area(geoms)
    ll = Transformer.from_crs(26919, 4326, always_xy=True)
    feats = []
    for d, g, sh in zip(rows, geoms, in_sink):
        if d["water"] >= FLAT_WATER:
            continue
        parts = [p for p in shapely.get_parts(g) if p.geom_type == "Polygon"]
        s = shapely.multipolygons([shapely.Polygon(p.exterior, [r for r in p.interiors if shapely.Polygon(r).area >= MIN_HOLE]) for p in parts])
        s = shapely.simplify(s, SIMPLIFY)
        s = shapely.transform(s, lambda c: np.column_stack(ll.transform(c[:, 0], c[:, 1])))
        if s.is_empty:
            continue
        polys = [p for p in shapely.get_parts(s) if p.geom_type == "Polygon"]
        s = polys[0] if len(polys) == 1 else shapely.multipolygons(polys)
        sink = bool(sh >= SINK_SHARE)
        p = {"d": round(d["depth"], 1), "a": round(d["area"]), "v": round(d["volume"])}
        if sink:
            p["k"] = 1
        elif d["land"]:
            p["mm"] = round(d["volume"] / d["land"] * 1000)
        feats.append({"type": "Feature", "properties": p, "geometry": json.loads(shapely.to_geojson(s))})
    r5 = lambda c: [round(c[0], 5), round(c[1], 5)] if isinstance(c[0], (int, float)) else [r5(v) for v in c]
    for f in feats:
        f["geometry"]["coordinates"] = r5(f["geometry"]["coordinates"])
    feats.sort(key=lambda f: (-f["properties"]["a"], f["properties"]["d"], json.dumps(f["geometry"])[:80]))   # large first, so a small one is drawn over it
    return {"type": "FeatureCollection", "built": date.today().isoformat(), "flown": FLOWN,
            "min_depth_m": MIN_DEPTH, "min_area_m2": MIN_AREA, "cell_m": CELL,
            "usgs_check": {"outlines": int(big.sum()), "found_pct": round(share_found * 100, 1)}, "features": feats}


def problems(doc):
    """What is wrong with a published document (an empty list when nothing is)."""
    out = []
    fs = doc["features"]
    if not N_RANGE[0] <= len(fs) <= N_RANGE[1]:
        out.append(f"{len(fs)} low spots, expected {N_RANGE}")
    if doc["usgs_check"]["found_pct"] < FOUND_MIN * 100:
        out.append(f"only {doc['usgs_check']['found_pct']}% of the USGS sinkholes found")
    for f in fs:
        p = f["properties"]
        if p["d"] < MIN_DEPTH or p["a"] < MIN_AREA or ("k" in p and "mm" in p) or p["v"] > p["d"] * p["a"] * 1.2 + 1e3:
            out.append(f"a low spot breaks the rules: {p}")
            break
    return out


def main(argv):
    if "--check" in argv:
        bad = problems(json.loads(OUT_FILE.read_text(encoding="utf-8")))
        print("\n".join(bad) or "low spots: the published file keeps its rules")
        return 1 if bad else 0
    log("Low spots (USGS 3DEP 1 m lidar, lidar-rs)…")
    doc = build()
    bad = problems(doc)
    if bad:
        raise SystemExit("low spots: " + "; ".join(bad))
    OUT_FILE.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf-8")
    log(f"  low_spots.geojson: {len(doc['features']):,} low spots, {OUT_FILE.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
