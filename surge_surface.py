"""NOAA's storm surge maps for Puerto Rico as one picture for the Simulations page (site/simulations.html; docs/simulations.md).

    python surge_surface.py            # writes site/data/surge_surface.png and site/data/surge_surface.json
    python surge_surface.py --check    # builds again from cache/surge and compares with the published files (no network once the maps are cached)

The source is the one exposure.py counts residents with: the National Hurricane Center's SLOSH "Maximum of MEOWs" maps for Puerto Rico, one for each
hurricane category at high tide (November 2018). Each map gives the depth of water above the ground in bands of 1 ft, by cells of about 10 m.

The model is NOAA's. This script only draws it smaller and puts the five maps in one file, so the page can change category without loading anything:

- Cells are grouped in blocks of 6 by 6 (about 60 m). A block is wet when at least half of its cells are, and its depth is the median band of its wet cells.
- Depth is kept in the four classes of NOAA's own map: up to 3 ft, 3 to 6, 6 to 9, and more than 9 ft.
- The picture is a plain longitude/latitude grid (EPSG 4269, drawn as WGS 84). The color of a pixel is a code, not a color to look at: its class in category 1 and
  2 is in the red byte (class 1 + 8 x class 2), 3 and 4 in the green, 5 in the blue. js/surge.js reads it and gives the colors.

The areas in the JSON (km2 by category and class) are measured on NOAA's own cells, not on the blocks; `drawn_km2` is the area of the blocks, to compare.
"""
import argparse
import json
import math
from datetime import date
from pathlib import Path

import numpy as np

import exposure
import raster
from surface_image import png_indexed

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site" / "data"
PNG, META = OUT / "surge_surface.png", OUT / "surge_surface.json"
CATS = (1, 2, 3, 4, 5)
BLOCK = 6                       # cells on a side of a drawn block
CLASS_TOP = (3, 6, 9)           # the last band (ft) of classes 1 to 3; class 4 is everything deeper
PAD = 0.01
log = print


def classes(bands):
    """The depth class (0 dry, 1 up to 3 ft, 2 up to 6, 3 up to 9, 4 deeper) of NOAA's band codes (0 dry, n = more than n-1 and up to n ft)."""
    b = np.asarray(bands)
    return np.where(b == 0, 0, 1 + sum((b > t).astype(np.uint8) for t in CLASS_TOP)).astype(np.uint8)


def blocks(bands, n=BLOCK):
    """The band code of each n by n block: 0 when fewer than half of its cells are wet, else the median band of the wet ones (the upper one of a tie)."""
    h, w = bands.shape[0] // n, bands.shape[1] // n
    a = bands[:h * n, :w * n].reshape(h, n, w, n).swapaxes(1, 2)
    wet = np.count_nonzero(a.reshape(h, w, -1), axis=2)
    out = np.zeros((h, w), np.uint8)
    r, c = np.nonzero(wet * 2 >= n * n)
    cells = np.sort(a[r, c].reshape(len(r), -1), axis=1)            # the dry cells (0) come first
    k = wet[r, c]
    out[r, c] = cells[np.arange(len(r)), n * n - k + k // 2]
    return out


def row_km2(lat0, dlat, dlon, rows):
    """The area in km2 of one cell of each row, from the top latitude down (sphere of the mean radius)."""
    R = 6371.0088
    lat = np.radians(lat0 - dlat * np.arange(rows + 1))
    return R * R * math.radians(dlon) * (np.sin(lat[:-1]) - np.sin(lat[1:]))


def read(cat):
    cog = raster.COG(str(exposure.surge_dir() / exposure.SURGE_TIF.format(c=cat)))
    x, y = cog.transform[2], cog.transform[5]
    dx, dy = cog.transform[0], -cog.transform[4]
    a, _ = cog.read_bbox((x, y - dy * cog.height, x + dx * cog.width, y))
    a = np.asarray(a)
    a = np.where(a == cog.nodata, 0, a).astype(np.uint8)
    return a, (x, y, dx, dy)


def pack(cls):
    """Five class grids as an indexed picture: (index array, palette). Index 0 is dry in every category."""
    r, g, b = cls[0] + 8 * cls[1], cls[2] + 8 * cls[3], cls[4]
    code = r.astype(np.uint32) << 16 | g.astype(np.uint32) << 8 | b
    used = [int(v) for v in np.unique(code) if v]
    if len(used) > 255:
        raise SystemExit(f"surge_surface: {len(used)} combinations of depth do not fit in one byte")
    lut = {v: i + 1 for i, v in enumerate(used)}
    lut[0] = 0
    u, inv = np.unique(code, return_inverse=True)
    idx = np.array([lut[int(v)] for v in u], np.uint8)[inv].reshape(code.shape)
    return idx, [((v >> 16) & 255, (v >> 8) & 255, v & 255) for v in used]


def municipios():
    """The municipios with residents in a surge area of any category, with the box of their outline: what the page's table moves the map to."""
    fc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    ex = json.loads((OUT / "exposure_municipio.json").read_text(encoding="utf-8"))
    ids = ex["geo"]["ids"]
    pop = {i: max(ex["vars"][f"surge_cat{c}"]["pop"][k] for c in CATS) for k, i in enumerate(ids)}
    out = []
    for f in fc["features"]:
        gid = f["properties"]["GEOID"]
        if not pop.get(gid):
            continue
        g = f["geometry"]
        pts = np.array([p for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]) for p in poly[0]])
        w, s = pts.min(0)
        e, n = pts.max(0)
        out.append({"geoid": gid, "name": f["properties"]["municipality"], "box": [round(float(v), 4) for v in (w, s, e, n)]})
    return sorted(out, key=lambda m: m["geoid"])


def compute():
    small, km2 = [], {}
    for c in CATS:
        a, (x, y, dx, dy) = read(c)
        area = row_km2(y, dy, dx, a.shape[0])
        cl = classes(a)
        by = [float((np.count_nonzero(cl == k, axis=1) * area).sum()) for k in (1, 2, 3, 4)]
        b = classes(blocks(a))
        barea = row_km2(y, dy * BLOCK, dx * BLOCK, b.shape[0])
        km2[str(c)] = {"total": round(sum(by), 1), "by_class": [round(v, 1) for v in by],
                       "drawn_km2": round(float((np.count_nonzero(b, axis=1) * barea).sum()), 1)}
        small.append(b)
        log(f"  category {c}: {km2[str(c)]}")
    any_ = np.maximum.reduce(small) > 0
    r, c_ = np.nonzero(any_)
    r0, r1, c0, c1 = max(r.min() - 2, 0), r.max() + 3, max(c_.min() - 2, 0), c_.max() + 3
    small = [s[r0:r1, c0:c1] for s in small]
    bx, by_ = dx * BLOCK, dy * BLOCK
    west, north = x + c0 * bx, y - r0 * by_
    idx, palette = pack(small)
    h, w = idx.shape
    meta = {
        "built": str(date.today()), "as_of": "2018-11",
        "what": "Depth of water above the ground that storm surge may reach, for hurricanes of category 1 to 5 at high tide (NOAA NHC, SLOSH Maximum of MEOWs)",
        "image": PNG.name, "unit": "ft", "source_ids": ["nhc_slosh"],
        "bounds": [round(west, 6), round(north - h * by_, 6), round(west + w * bx, 6), round(north, 6)], "size": [w, h],
        "pixel_m": round(math.radians(by_) * 6371008.8, 1),
        "classes": [{"over_ft": lo, "to_ft": hi} for lo, hi in zip((0,) + CLASS_TOP, CLASS_TOP + (None,))],
        "encoding": "red = class in category 1 + 8 x category 2; green = 3 + 8 x 4; blue = 5; transparent = dry in every category",
        "km2": km2, "municipios": municipios(),
    }
    return png_indexed(idx, palette), meta, len(palette)


def build(check=False):
    png, meta, n = compute()
    log(f"surge_surface: {meta['size'][0]} x {meta['size'][1]} px of {meta['pixel_m']} m, {n} combinations, {len(png) / 1024:.0f} KB")
    if check:
        old = json.loads(META.read_text(encoding="utf-8"))
        same = PNG.read_bytes() == png and {k: v for k, v in old.items() if k != "built"} == json.loads(json.dumps({k: v for k, v in meta.items() if k != "built"}))
        if not same:
            raise SystemExit("surge_surface: the published files differ from a new build")
        log("surge_surface: the published files are current")
        return
    PNG.write_bytes(png)
    META.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    build(ap.parse_args().check)
