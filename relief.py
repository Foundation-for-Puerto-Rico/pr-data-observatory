"""The Lidar relief layer for the PR Data Observatory: the shape of the bare ground of Puerto Rico, shaded, from USGS's 1-meter lidar elevation model. Method in
docs/relief.md.

    pip install -r requirements-basedata.txt     # rasterio reads the elevation; no scheduled job runs this script
    python relief.py             # build site/data/relief.pmtiles (reads the elevation tiles missing from cache/relief/: about 4 GB of requests, minutes)
    python relief.py --check     # check the published file against its rules (no network, nothing written)

The source (public domain): USGS 3D Elevation Program (3DEP), 1-meter digital elevation model, project PR_PuertoRicoUSVI_D24: the bare ground, without trees or
buildings, from lidar flown between 27 December 2023 and 20 March 2025. The same tiles as lowspots.py.

How it is made:
  - Heights: the model's own 4 m averages (its overview), put on the grid of the web map at zoom 15 (4.8 m on the map, about 4.5 m on the ground). Land west of
    66 W comes from UTM zone 19 and land east of it from zone 20, one filling the other's gaps. Each lower zoom averages the heights of the one above.
  - Shading: the light of four directions (northwest half of it, then west, north and southwest), 45 degrees high, so a ridge shows whatever way it runs. The
    slopes are Horn's; the faint ones are strengthened (FAINT), so the plains are not a blank gray. Heights are exaggerated at the island's zooms only (EXAGGERATION), where real slopes would look flat.
  - Tiles: 256-pixel WebP pictures, zooms 8 to 15, in one PMTiles file that the browser reads by parts. Transparent over the sea and where there is no lidar.
What it is not: a picture holds shades, not heights. For the heights themselves use base_data.py (docs/base-data.md).
No personal data: the shape of the ground.
"""

import io
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import housing_series as hs
import lowspots

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "relief"
OUT = hs.OUT / "relief.pmtiles"
log = hs.log

LISTING = "https://prd-tnm.s3.amazonaws.com/"
PREFIX = f"StagedProducts/Elevation/1m/Projects/{lowspots.PROJECT}/TIFF/"
ZOOMS = range(8, 16)
TOP = ZOOMS[-1]
PX = 256
WORLD = 2 * math.pi * 6378137            # the width of the web map, in its meters
LIGHT = ((315, .5), (270, .2), (0, .2), (225, .1))   # direction the light comes from (degrees from north), its share
EXAGGERATION = {8: 3, 9: 2.6, 10: 2.2, 11: 1.8, 12: 1.4}
FAINT, FAINT_TIMES = .3, 2.5              # slopes under 30% are strengthened, up to 2.5 times the faintest: roads, ditches and terraces of the plains show
SHORE = 60                               # meters: the sea beyond this distance from the municipios' outlines is transparent
QUALITY = 40
LOSSY = {"format": "WEBP", "quality": QUALITY, "method": 4}
MB_RANGE, TILES_RANGE = (15, 60), (5_000, 14_000)


# ── The grid ─────────────────────────────────────────────────────────────────
def tile_list():
    """The project's tiles that touch Puerto Rico, [zone, x, y] as in lowspots.py, from the list of the public files (the project also covers the US Virgin Islands)."""
    import re
    import requests
    from pyproj import Transformer
    from shapely.geometry import box, shape
    from shapely.ops import unary_union
    f = CACHE / "tiles.json"
    if f.exists():
        return [tuple(t) for t in json.loads(f.read_text())]
    out, after = set(), ""
    while True:
        r = requests.get(LISTING, params={"list-type": 2, "prefix": PREFIX, "start-after": after}, timeout=60)
        r.raise_for_status()
        keys = re.findall(r"<Key>([^<]+)</Key>", r.text)
        out |= {tuple(int(v) for v in m.groups()) for k in keys if (m := re.search(r"1M_(\d+)_x(\d+)y(\d+)_[^/]*\.tif$", k))}
        if "<IsTruncated>true" not in r.text:
            break
        after = keys[-1]
    fc = json.loads((hs.OUT / "municipios.geojson").read_text(encoding="utf-8"))
    island = unary_union([shape(g["geometry"]).buffer(.001) for g in fc["features"]])

    def touches(t):
        tr = Transformer.from_crs(26900 + t[0], 4326, always_xy=True)
        return island.intersects(box(*tr.transform_bounds(t[1] * lowspots.TILE, (t[2] - 1) * lowspots.TILE, (t[1] + 1) * lowspots.TILE, t[2] * lowspots.TILE)))

    out = sorted(t for t in out if touches(t))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out))
    return out


def mercator(lon, lat):
    r = WORLD / 2 / math.pi
    return r * math.radians(lon), r * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))


def grid(tiles):
    """The rows and columns of zoom-TOP tiles that hold the elevation tiles, in even numbers: x0, y0, columns, rows."""
    from pyproj import Transformer
    xs, ys = [], []
    for z, x, y in tiles:
        tr = Transformer.from_crs(26900 + z, 4326, always_xy=True)
        for e in (x, x + 1):
            for n in (y - 1, y):
                mx, my = mercator(*tr.transform(e * lowspots.TILE, n * lowspots.TILE))
                xs.append((mx / WORLD + .5) * 2 ** TOP)
                ys.append((.5 - my / WORLD) * 2 ** TOP)
    x0, y0 = int(min(xs)) // 2 * 2, int(min(ys)) // 2 * 2
    return x0, y0, (int(max(xs)) // 2 + 1) * 2 - x0, (int(max(ys)) // 2 + 1) * 2 - y0


def read(t, x0, y0):
    """One elevation tile on the web map's grid: its first row and column in pixels, and its heights (NaN: none)."""
    import numpy as np
    f = CACHE / f"{t[0]}_{t[1]}_{t[2]}.npz"
    if f.exists():
        d = np.load(f)
        return int(d["r"]), int(d["c"]), d["h"]
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_origin
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import transform_bounds
    res = WORLD / 2 ** TOP / PX
    west, north = x0 * PX * res - WORLD / 2, WORLD / 2 - y0 * PX * res
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5", GDAL_HTTP_RETRY_DELAY="2"):
        with rasterio.open(lowspots.TILE_URL.format(z=t[0], x=t[1], y=t[2]), overview_level=1) as d:      # 4 m
            w, s, e, n = transform_bounds(d.crs, 3857, *d.bounds)
            c, r = int((w - west) / res), int((north - n) / res)
            nc, nr = int((e - west) / res) + 1 - c, int((north - s) / res) + 1 - r
            with WarpedVRT(d, crs="EPSG:3857", transform=from_origin(west + c * res, north - r * res, res, res), width=nc, height=nr, resampling=Resampling.bilinear) as v:
                h = v.read(1, masked=True).filled(np.nan).astype("float32")
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp.npz")
    np.savez(tmp, r=r, c=c, h=h)
    tmp.replace(f)
    return r, c, h


def heights(tiles, x0, y0, nx, ny):
    """Every elevation tile on one grid (rows x columns of zoom TOP)."""
    import numpy as np
    split = (mercator(lowspots.SPLIT_LON, 18)[0] / WORLD + .5) * 2 ** TOP * PX - x0 * PX
    out = np.full((ny * PX, nx * PX), np.nan, "float32")
    with ThreadPoolExecutor(8) as pool:
        for t, (r, c, h) in zip(tiles, pool.map(lambda t: read(t, x0, y0), tiles)):
            r2, c2 = max(r, 0), max(c, 0)
            h = h[r2 - r:, c2 - c:][:out.shape[0] - r2, :out.shape[1] - c2]
            part = out[r2:r2 + h.shape[0], c2:c2 + h.shape[1]]
            cols = np.arange(c2, c2 + h.shape[1])
            own = (cols < split) if t[0] == 19 else (cols >= split)      # its own side of the line wins; elsewhere it fills gaps
            take = np.isfinite(h) & (own[None, :] | np.isnan(part))
            part[take] = h[take]
    return out


def land(x0, y0, nx, ny):
    """True on the land and SHORE m around it."""
    import numpy as np
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    from shapely.geometry import shape
    from shapely import transform
    from shapely.ops import unary_union
    res = WORLD / 2 ** TOP / PX
    fc = json.loads((hs.OUT / "municipios.geojson").read_text(encoding="utf-8"))
    shapes = [transform(shape(f["geometry"]), lambda x, y: ([mercator(a, 0)[0] for a in x], [mercator(0, b)[1] for b in y]), interleaved=False) for f in fc["features"]]
    area = unary_union([s.buffer(SHORE / math.cos(math.radians(18.2))) for s in shapes])
    tr = from_origin(x0 * PX * res - WORLD / 2, WORLD / 2 - y0 * PX * res, res, res)
    return rasterize([area], (ny * PX, nx * PX), transform=tr, dtype=np.uint8).astype(bool)


# ── The shading ──────────────────────────────────────────────────────────────
def shade(h, cell, times=1.0):
    """The shade (1 to 255) of a height grid whose cells are `cell` m, without its outer ring; NaN heights give 0. Flat ground is 190."""
    import numpy as np
    a, b, c, d, f, g, i, j = h[:-2, :-2], h[:-2, 1:-1], h[:-2, 2:], h[1:-1, :-2], h[1:-1, 2:], h[2:, :-2], h[2:, 1:-1], h[2:, 2:]
    east = ((c + 2 * f + j) - (a + 2 * d + g)) / (8 * cell) * times       # Horn (1981)
    south = ((g + 2 * i + j) - (a + 2 * b + c)) / (8 * cell) * times
    steep = np.sqrt(east * east + south * south)
    faint = np.clip((FAINT / np.maximum(steep, 1e-6)) ** .5, 1, FAINT_TIMES)
    east, south = east * faint, south * faint
    n = np.sqrt((steep * faint) ** 2 + 1)
    s45 = math.sqrt(.5)
    lit = sum(w * np.clip((-east * math.sin(math.radians(az)) * s45 + south * math.cos(math.radians(az)) * s45 + s45) / n, 0, 1) for az, w in LIGHT)
    out = np.clip(lit / s45 * 190, 1, 255)
    return np.where(np.isfinite(out), out, 0).astype("uint8")


def halve(h):
    """The mean of each 2 x 2 cells that have a height, a band of rows at a time to spare memory."""
    import numpy as np
    out = np.empty((h.shape[0] // 2, h.shape[1] // 2), "float32")
    for r in range(0, h.shape[0], 2 * PX):
        b = h[r:r + 2 * PX]
        q = np.stack([b[::2, ::2], b[1::2, ::2], b[::2, 1::2], b[1::2, 1::2]])
        n = np.isfinite(q).sum(0)
        out[r // 2:(r + 2 * PX) // 2] = np.where(n > 0, np.nansum(q, 0) / np.maximum(n, 1), np.nan)
    return out


def lower(h, mask, x0, y0):
    """The heights and the mask one zoom down, padded so that its own rows and columns of tiles are even."""
    import numpy as np
    h, mask, x0, y0 = halve(h), mask[::2, ::2], x0 // 2, y0 // 2
    pad = [(y0 % 2, (y0 + h.shape[0] // PX) % 2), (x0 % 2, (x0 + h.shape[1] // PX) % 2)]
    pad = [(a * PX, b * PX) for a, b in pad]
    h, mask = np.pad(h, pad, constant_values=np.nan), np.pad(mask, pad)
    return h, mask, x0 - pad[1][0] // PX, y0 - pad[0][0] // PX


def picture(grey, mask):
    """One tile as WebP bytes; None when nothing in it is drawn."""
    from PIL import Image
    import numpy as np
    alpha = mask & (grey > 0)
    if not alpha.any():
        return None
    im = Image.fromarray(np.where(alpha, grey, 190).astype("uint8"))
    if not alpha.all():
        im = Image.merge("RGBA", (im, im, im, Image.fromarray((alpha * 255).astype("uint8"))))
    b = io.BytesIO()
    im.save(b, **LOSSY)
    return b.getvalue()


def draw(h, mask, x0, y0):
    """{tile id: WebP bytes} of every zoom."""
    import numpy as np
    from pmtiles.tile import zxy_to_tileid
    out = {}
    for z in reversed(ZOOMS):
        rows = h.shape[0] // PX
        res = WORLD / 2 ** z / PX

        def row(r):
            top = max(r * PX - 1, 0)
            band = h[top:(r + 1) * PX + 1]
            band = np.pad(band, ((1 if r == 0 else 0, 1 if r == rows - 1 else 0), (1, 1)), mode="edge")
            lat = math.atan(math.sinh(math.pi * (1 - 2 * (y0 + r + .5) / 2 ** z)))
            grey = shade(band, res * math.cos(lat), EXAGGERATION.get(z, 1))
            m = mask[r * PX:(r + 1) * PX]
            got = []
            for c in range(h.shape[1] // PX):
                b = picture(grey[:, c * PX:(c + 1) * PX], m[:, c * PX:(c + 1) * PX])
                if b:
                    got.append((zxy_to_tileid(z, x0 + c, y0 + r), b))
            return got

        with ThreadPoolExecutor(4) as pool:
            for got in pool.map(row, range(rows)):
                out.update(got)
        log(f"  zoom {z}: {len(out):,} tiles so far, {sum(map(len, out.values())) / 1e6:.1f} MB")
        if z > ZOOMS[0]:
            h, mask, x0, y0 = lower(h, mask, x0, y0)
    return out


def write(tiles, dest, bounds):
    from pmtiles.tile import Compression, TileType, zxy_to_tileid
    from pmtiles.writer import Writer
    w, s, e, n = bounds
    first = zxy_to_tileid(TOP, 0, 0)
    e7 = lambda v: round(v * 1e7)
    head = {"tile_type": TileType.WEBP, "tile_compression": Compression.NONE, "min_lon_e7": e7(w), "min_lat_e7": e7(s), "max_lon_e7": e7(e), "max_lat_e7": e7(n),
            "center_zoom": 9, "center_lon_e7": e7((w + e) / 2), "center_lat_e7": e7((s + n) / 2)}
    meta = {"name": "Shaded relief of the bare ground (USGS 3DEP 1 m lidar)", "attribution": "USGS 3DEP", "project": lowspots.PROJECT, "flown": lowspots.FLOWN,
            "tiles": len(tiles), "tiles_top": sum(t >= first for t in tiles)}   # for ledger.py
    with open(dest, "wb") as f:
        wr = Writer(f)
        for tid in sorted(tiles):
            wr.write_tile(tid, tiles[tid])
        wr.finalize(head, meta)


def problems(path):
    """What is wrong with a file, as a list."""
    from pmtiles.reader import MmapSource, Reader, all_tiles
    from PIL import Image
    bad = []
    mb = path.stat().st_size / 1e6
    if not MB_RANGE[0] <= mb <= MB_RANGE[1]:
        bad.append(f"{mb:.1f} MB (expected {MB_RANGE[0]} to {MB_RANGE[1]})")
    with open(path, "rb") as f:
        src = MmapSource(f)
        zooms, n, first = set(), 0, None
        for (z, _, _), data in all_tiles(src):
            zooms.add(z)
            n += 1
            first = first or data
        if zooms != set(ZOOMS):
            bad.append(f"zooms {sorted(zooms)}")
        if not TILES_RANGE[0] <= n <= TILES_RANGE[1]:
            bad.append(f"{n:,} tiles (expected {TILES_RANGE[0]:,} to {TILES_RANGE[1]:,})")
        if Image.open(io.BytesIO(first)).size != (PX, PX):
            bad.append("a tile is not 256 pixels wide")
        for name, lon, lat in (("Cerro de Punta", -66.5920, 18.1725), ("Old San Juan", -66.1185, 18.4660), ("Vieques", -65.44, 18.12), ("Culebra", -65.30, 18.32)):
            mx, my = mercator(lon, lat)
            if not Reader(src).get(TOP, int((mx / WORLD + .5) * 2 ** TOP), int((.5 - my / WORLD) * 2 ** TOP)):
                bad.append(f"no tile at {name}")
    return bad


def main(argv):
    if "--check" in argv:
        bad = problems(OUT)
        print("relief.pmtiles: " + ("; ".join(bad) if bad else "keeps its rules"))
        return 1 if bad else 0
    tiles = tile_list()
    x0, y0, nx, ny = grid(tiles)
    log(f"relief: {len(tiles)} elevation tiles on {nx} x {ny} map tiles of zoom {TOP}")
    h = heights(tiles, x0, y0, nx, ny)
    got = draw(h, land(x0, y0, nx, ny), x0, y0)
    tmp = OUT.with_suffix(".tmp")
    fc = json.loads((hs.OUT / "municipios.geojson").read_text(encoding="utf-8"))
    from shapely.geometry import shape
    boxes = [shape(f["geometry"]).bounds for f in fc["features"]]
    write(got, tmp, (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)))
    bad = problems(tmp)
    if bad:
        raise SystemExit("relief: the file fails its checks (kept as relief.tmp):\n  " + "\n  ".join(bad))
    tmp.replace(OUT)
    log(f"wrote {OUT.name}: {len(got):,} tiles, {OUT.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
