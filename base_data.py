"""The base data library of the PR Data Observatory: the raw maps new analysis starts from (lidar elevation, land cover, satellite, rain, soils, residents),
read from their public sources for any municipio or barrio and put on one grid, so they can be compared cell by cell. Guide in docs/base-data.md.

    pip install -r requirements-basedata.txt
    python base_data.py list                                  # what there is
    python base_data.py get ground rain100 --place Utuado     # read them for a municipio (or "Utuado/Caguana", a barrio) into cache/base/
    python base_data.py get all --place Culebra --cell 20     # every source, in cells of 20 m
    python base_data.py points --place Culebra                # the addresses of the raw lidar point files (2023-2025) over a place
    python base_data.py check                                 # read each source at known places and compare with what is expected (network)
    python base_data.py check --offline                       # check the library's own file (no network; the tests run it)

`get` writes, in cache/base/<place>_<cell>m/ (never published, not in git):
  - one GeoTIFF for each source, all with the same cells, so row r and column c is the same ground in every file. Reference system: NAD83 / Puerto Rico and
    Virgin Is. (EPSG:32161), in meters, the one Puerto Rico's own maps use. Cells outside the place have no value.
  - summary.csv: for each barrio of the place, the mean, the 10th and 90th percentiles (or the share of each class) and how much of the barrio has a value.
  - manifest.json: the source, dates, license and credit of each file, what was read, and when.
The sources are in base_src/sources.json, one record each. Nothing is copied into this repository: a source is read where its publisher keeps it, only for
the place asked for. All are open and need no account. A figure from here is raw material: before publishing it, add its source and a dictionary entry as
docs/adding-data.md says.
"""

import csv
import json
import math
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIBRARY = ROOT / "base_src" / "sources.json"
CACHE = ROOT / "cache" / "base"
DATA = ROOT / "site" / "data"
CRS = "EPSG:32161"
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/"
MAX_CELLS = 60_000_000          # a larger grid asks for a larger --cell
GDAL = {"GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "GDAL_HTTP_MAX_RETRY": "4", "GDAL_HTTP_RETRY_DELAY": "2", "GDAL_HTTP_TIMEOUT": "60"}
LAZ_LINKS = "https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/PR_PuertoRicoUSVI_D24/PR_PuertoRicoUSVI_{n}_D24/0_file_download_links.txt"
LAZ_PARTS, LAZ_SIDE = range(1, 7), 1000


def library():
    return json.loads(LIBRARY.read_text(encoding="utf-8"))["sources"]


# ── The place and its grid ───────────────────────────────────────────────────
def plain(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isalnum())


def barrios(place):
    """[(geoid, barrio, municipio, outline)] of "Municipio" or "Municipio/Barrio"."""
    from shapely.geometry import shape
    muni, _, barrio = place.partition("/")
    fs = json.loads((DATA / "barrios.geojson").read_text(encoding="utf-8"))["features"]
    out = [(f["properties"]["geoid"], f["properties"]["barrio"], f["properties"]["municipality"], shape(f["geometry"])) for f in fs
           if plain(f["properties"]["municipality"]) == plain(muni) and (not barrio or plain(f["properties"]["barrio"]) == plain(barrio))]
    if not out:
        raise SystemExit(f"base_data: no place named {place!r}. Write a municipio, or municipio/barrio, for example Utuado/Caguana.")
    return out


class Grid:
    """The cells of a place: whole multiples of `cell` meters in CRS, so the grids of two neighbors line up."""

    def __init__(self, areas, cell):
        from pyproj import Transformer
        from rasterio.transform import from_origin
        from shapely import transform
        from shapely.ops import unary_union
        tr = Transformer.from_crs(4326, CRS, always_xy=True).transform
        self.areas = [(g, b, m, transform(s, tr, interleaved=False)) for g, b, m, s in areas]
        self.cell = cell
        w, s, e, n = unary_union([a[3] for a in self.areas]).bounds
        self.west, self.north = math.floor(w / cell) * cell, math.ceil(n / cell) * cell
        self.nc, self.nr = math.ceil((e - self.west) / cell), math.ceil((self.north - s) / cell)
        if self.nc * self.nr > MAX_CELLS:
            raise SystemExit(f"base_data: {self.nc * self.nr / 1e6:.0f} million cells is too many at once: ask for a larger --cell, or for one barrio")
        self.transform = from_origin(self.west, self.north, cell, cell)
        self.box = (self.west, self.north - self.nr * cell, self.west + self.nc * cell, self.north)
        back = Transformer.from_crs(CRS, 4326, always_xy=True)
        self.lonlat = back.transform_bounds(*self.box)

    def zones(self):
        """The number of the barrio of each cell, from 1; 0 outside the place. A cell belongs to the barrio its center is in."""
        import numpy as np
        from rasterio.features import rasterize
        return rasterize([(a[3], i + 1) for i, a in enumerate(self.areas)], (self.nr, self.nc), transform=self.transform, dtype=np.int32)


# ── Reading ──────────────────────────────────────────────────────────────────
def warp(url, grid, how, band=1, nodata=None, low=None):
    """One band of a file on the grid, NaN where it has no value. None when the file does not touch the grid. `low`: values under it are not data."""
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import transform_bounds
    with rasterio.Env(**GDAL), rasterio.open(url) as d:
        w, s, e, n = transform_bounds(CRS, d.crs, *grid.box)
        if w >= d.bounds.right or e <= d.bounds.left or s >= d.bounds.top or n <= d.bounds.bottom:
            return None
        nd = d.nodata if nodata is None else nodata
        native = abs(d.res[0]) * (111_320 if d.crs.is_geographic else 1)
        # The file's own reduced copies, when they still have two cells or more for each cell of the grid; never for classes, whose copies may skip cells
        fit = [i for i, f in enumerate(d.overviews(band)) if f * native * 2 <= grid.cell] if how != "class" else []
        # The file's own cells against the grid's: averaging (or the commonest class) when the grid is coarser, the nearest value or a smooth step when finer.
        res = {"class": Resampling.mode if native < grid.cell else Resampling.nearest,
               "mean": Resampling.average if native < grid.cell else Resampling.nearest,
               "smooth": Resampling.average if native < grid.cell else Resampling.bilinear}[how]
        with (rasterio.open(url, overview_level=fit[-1]) if fit else nullcontext(d)) as r:
            with WarpedVRT(r, crs=CRS, transform=grid.transform, width=grid.nc, height=grid.nr, resampling=res, src_nodata=nd, nodata=nd) as v:
                a = v.read(band, masked=True)
        out = a.astype("float32").filled(np.nan)
    if low is not None:
        out[out < low] = np.nan
    return out


def vsi(url):
    if ".zip!" in url:
        z, inner = url.split("!")
        return f"/vsizip//vsicurl/{z}/{inner}"
    return "/vsicurl/" + url


def fill(urls, grid, src, band=1):
    """Several files as one: the first that has a value in a cell gives it."""
    import numpy as np
    out = np.full((grid.nr, grid.nc), np.nan, "float32")
    with ThreadPoolExecutor(6) as pool:
        for a in pool.map(lambda u: warp(u, grid, src["resample"], band, src.get("nodata"), src.get("low")), urls):
            if a is not None:
                hole = np.isnan(out)
                out[hole] = a[hole]
    return out


def stac(collection, grid, when=None, query=None, limit=300):
    """The records of a Planetary Computer collection over the grid, newest first, and the anonymous token their files need."""
    import requests
    body = {"collections": [collection], "bbox": list(grid.lonlat), "limit": 100}
    if when:
        body["datetime"] = when
    if query:
        body["query"] = query
    out, url = [], STAC
    while url and len(out) < limit:
        r = requests.post(url, json=body, timeout=60)
        r.raise_for_status()
        d = r.json()
        out += d["features"]
        nxt = next((k for k in d.get("links", []) if k["rel"] == "next"), None)
        url, body = (nxt["href"], nxt.get("body", body)) if nxt else (None, None)
    r = requests.get(TOKEN + collection, timeout=60)
    r.raise_for_status()
    return sorted(out, key=lambda f: f["properties"].get("datetime") or f["properties"].get("start_datetime") or "", reverse=True), "?" + r.json()["token"]


def middle(layers):
    """The median of the values each cell has."""
    import warnings
    import numpy as np
    if not layers:
        return None
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)      # a cell with no value in any image stays empty
        return np.nanmedian(np.stack(layers), axis=0).astype("float32")


def since(days):
    today = date.today()
    return f"{today - timedelta(days=days)}/{today}"


def usgs_1m(src, grid):
    """The 10 km tiles of the newest lidar elevation model over the grid."""
    from pyproj import Transformer
    urls = []
    for zone in (19, 20):
        w, s, e, n = Transformer.from_crs(CRS, 26900 + zone, always_xy=True).transform_bounds(*grid.box)
        if (zone == 19 and grid.lonlat[0] > -66) or (zone == 20 and grid.lonlat[2] < -66):
            continue
        urls += [src["url"].format(z=zone, x=x, y=y) for x in range(int(w // 1e4), int(e // 1e4) + 1) for y in range(int(s // 1e4) + 1, int(n // 1e4) + 2)]
    import requests
    with ThreadPoolExecutor(8) as pool:       # a tile that is all sea does not exist
        have = list(pool.map(lambda u: requests.head(u, timeout=60).status_code, urls))
    odd = [f"{c} {u}" for c, u in zip(have, urls) if c not in (200, 403, 404)]
    if odd:
        raise RuntimeError("USGS did not answer: " + "; ".join(odd))
    urls = [u for c, u in zip(have, urls) if c == 200]
    return fill(["/vsicurl/" + u for u in urls], grid, src), f"{len(urls)} tiles"


def files(src, grid):
    """Files with a fixed address."""
    return fill([vsi(u) for u in src["urls"]], grid, src), f"{len(src['urls'])} file(s)"


def months(src, grid):
    """The sum of the newest twelve monthly files."""
    import requests
    y, m, urls = date.today().year, date.today().month, []
    while len(urls) < 12:
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        if date.today().year - y > 2:
            raise RuntimeError("no twelve months in a row")
        u = src["url"].format(y=y, m=m)
        code = requests.head(u, timeout=60).status_code
        if code == 200:
            urls.append(u)
        elif code != 404 or urls:
            raise RuntimeError(f"{code} {u}")
    with ThreadPoolExecutor(6) as pool:
        got = list(pool.map(lambda u: warp("/vsicurl/" + u, grid, src["resample"], 1, src.get("nodata"), src.get("low")), urls))
    ends = [re.search(r"(\d{4})\.(\d\d)", u).groups() for u in (urls[-1], urls[0])]
    return sum(got), f"{'-'.join(ends[0])} to {'-'.join(ends[1])}"


def newest(src, grid):
    """A Planetary Computer collection, its newest file first (or the year or project asked for)."""
    fs, tok = stac(src["collection"], grid, src.get("when"))
    if src.get("only"):
        fs = [f for f in fs if re.search(src["only"], f["id"])]
    urls = ["/vsicurl/" + f["assets"][src["asset"]]["href"] + tok for f in fs]
    if not urls:
        raise RuntimeError("nothing over this place")
    if src.get("bands"):
        import numpy as np
        return np.stack([fill(urls, grid, src, b) for b in src["bands"]]), f"{len(urls)} files"
    return fill(urls, grid, src), f"{len(urls)} files"


def greenness(src, grid):
    """The median NDVI of the clearest Sentinel-2 images of the last year, cloud and shadow left out."""
    import numpy as np
    fs, tok = stac(src["collection"], grid, since(365), {"eo:cloud_cover": {"lt": 30}})
    tiles = {}                                               # the clearest of each tile (T19QHA...), one for each pass
    for f in sorted(fs, key=lambda f: f["properties"]["eo:cloud_cover"]):
        tiles.setdefault(f["id"].split("_")[4], {}).setdefault(f["properties"]["datetime"], f)
    fs = [f for t in tiles.values() for f in list(t.values())[:src["images"]]]

    def one(f):
        get = lambda a, how: warp("/vsicurl/" + f["assets"][a]["href"] + tok, grid, how, nodata=0)
        red, nir, scene = get("B04", "mean"), get("B08", "mean"), get("SCL", "class")
        if red is None or nir is None or scene is None:
            return None
        red, nir = red - 1000, nir - 1000                    # the offset of processing baseline 04.00 and later (all images of the last year)
        ok = np.isin(scene, (4, 5, 6, 7)) & (red + nir > 0)  # vegetation, bare ground, water, unclassified
        return np.where(ok, np.clip((nir - red) / np.where(ok, nir + red, 1), -1, 1), np.nan)

    with ThreadPoolExecutor(4) as pool:
        got = [a for a in pool.map(one, fs) if a is not None]
    return middle(got), f"{len(got)} images of the last 12 months"


def heat(src, grid):
    """The median surface temperature (°C) of clear Landsat 8 and 9 passes, June to September of the last two summers."""
    import numpy as np
    y = date.today().year if date.today().month > 9 else date.today().year - 1
    fs, tok = [], None
    for s in (y, y - 1):
        got, tok = stac(src["collection"], grid, f"{s}-06-01/{s}-09-30", {"platform": {"in": ["landsat-8", "landsat-9"]}, "eo:cloud_cover": {"lt": 60}})
        fs += [f for f in got if "lwir11" in f["assets"]]

    def one(f):
        t = warp("/vsicurl/" + f["assets"]["lwir11"]["href"] + tok, grid, "mean", nodata=0)
        qa = warp("/vsicurl/" + f["assets"]["qa_pixel"]["href"] + tok, grid, "class", nodata=1)
        if t is None or qa is None:
            return None
        bits = np.nan_to_num(qa, nan=2).astype("uint16")
        return np.where(bits & 0b11110, np.nan, t * 0.00341802 + 149 - 273.15)      # dilated cloud, cirrus, cloud, shadow

    with ThreadPoolExecutor(6) as pool:
        got = [a for a in pool.map(one, fs) if a is not None]
    return middle(got), f"{len(got)} passes, June to September {y - 1} and {y}"


def radar(src, grid):
    """The median strength of the radar echo (VV, decibels) of the last 90 days."""
    import numpy as np
    fs, tok = stac(src["collection"], grid, since(90))
    fs = fs[:src["images"]]
    with ThreadPoolExecutor(6) as pool:
        got = [a for a in pool.map(lambda f: warp("/vsicurl/" + f["assets"]["vv"]["href"] + tok, grid, "mean"), fs) if a is not None]
    m = middle([np.where(a > 0, a, np.nan) for a in got])
    return None if m is None else 10 * np.log10(m), f"{len(got)} images of the last 90 days"


READERS = {f.__name__: f for f in (usgs_1m, files, months, newest, greenness, heat, radar)}


def read(src, grid):
    """A source on the grid, in its unit, and what was read."""
    a, what = READERS[src["reader"]](src, grid)
    if a is None:
        raise RuntimeError("nothing over this place")
    return a * src.get("scale", 1) + src.get("offset", 0), what


# ── What `get` writes ────────────────────────────────────────────────────────
def save(path, a, grid, src):
    import numpy as np
    import rasterio
    a = a if a.ndim == 3 else a[None]
    whole = src["resample"] == "class" or src.get("bands")
    kind, nd = ("uint8", src.get("empty", 255)) if whole else ("float32", float("nan"))
    a = np.where(np.isfinite(a), a, nd).astype(kind)
    with rasterio.open(path, "w", driver="GTiff", width=grid.nc, height=grid.nr, count=len(a), dtype=kind, crs=CRS, transform=grid.transform, nodata=nd,
                       compress="deflate", predictor=1 if whole else 3, tiled=True) as d:
        d.write(a)
        d.update_tags(source=src["name"], unit=src["unit"], credit=src["credit"], licence=src["licence"], dates=src["dates"])


def summary(src, a, zones, grid):
    """One row for each barrio and figure."""
    import numpy as np
    rows = []
    for i, (geoid, barrio, muni, _) in enumerate(grid.areas):
        inside = zones == i + 1
        n = int(inside.sum())
        v = a[inside]
        v = v[np.isfinite(v)]
        row = lambda what, value: rows.append({"geoid": geoid, "municipio": muni, "barrio": barrio, "source": src["id"], "figure": what, "value": value,
                                               "unit": "%" if what.startswith("share: ") else src["unit"], "covered_pct": round(100 * len(v) / n, 1) if n else None})
        if not len(v):
            row("mean" if src["resample"] != "class" else "share: any class", None)
        elif src["resample"] == "class":
            for k, name in src["classes"].items():
                row("share: " + name, round(100 * float((v == int(k)).mean()), 2))
        else:
            for what, x in (("mean", v.mean()), ("p10", np.percentile(v, 10)), ("p90", np.percentile(v, 90))):
                row(what, round(float(x), 3))
    return rows


def get(ids, place, cell):
    import numpy as np
    lib = {s["id"]: s for s in library()}
    ids = list(lib) if ids == ["all"] else ids
    bad = [i for i in ids if i not in lib]
    if bad or not ids:
        raise SystemExit(f"base_data: {'no source named ' + ', '.join(bad) if bad else 'name a source'}. There is: {', '.join(lib)}")
    grid = Grid(barrios(place), cell)
    zones = grid.zones()
    dest = CACHE / f"{plain(place)}_{cell:g}m"
    dest.mkdir(parents=True, exist_ok=True)
    mf = dest / "manifest.json"
    man = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else {"files": {}}
    man |= {"place": place, "cell_m": cell, "crs": CRS, "rows": grid.nr, "columns": grid.nc, "west": grid.west, "north": grid.north}
    sf = dest / "summary.csv"
    rows = [r for r in csv.DictReader(sf.open(encoding="utf-8")) if r["source"] not in ids] if sf.exists() else []
    print(f"{place}: {grid.nr} x {grid.nc} cells of {cell:g} m, {len(grid.areas)} barrio(s)", flush=True)
    failed = []

    def tried(i):
        try:
            return read(lib[i], grid)
        except Exception as e:      # one source that does not answer does not stop the others; the exit code says so
            return None, str(e).split("?")[0][:200]

    with ThreadPoolExecutor(3) as pool:
        results = list(zip(ids, pool.map(tried, ids)))
    for i, (a, what) in results:
        src = lib[i]
        if a is None:
            failed.append(i)
            print(f"  {i}: NOT READ, {what}", flush=True)
            continue
        a = np.where(zones > 0, a, np.nan)
        save(dest / f"{i}.tif", a, grid, src)
        if not src.get("bands"):
            rows += summary(src, a, zones, grid)
        got = float(np.isfinite(a).any(0).sum() if a.ndim == 3 else np.isfinite(a).sum()) / max(int((zones > 0).sum()), 1) * 100
        man["files"][f"{i}.tif"] = {k: src[k] for k in ("name", "unit", "dates", "native", "licence", "credit", "url_page")} | {
            "read": what, "read_on": date.today().isoformat(), "covered_pct": round(got, 1)} | ({"classes": src["classes"]} if "classes" in src else {})
        note = "" if src["native_m"] <= cell else f" (its own cells are {src['native']}: smaller ones add no detail)"
        print(f"  {i}: {what}; {got:.0f}% of the place has a value{note}", flush=True)
    mf.write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    with sf.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["geoid", "municipio", "barrio", "source", "figure", "value", "unit", "covered_pct"])
        w.writeheader()
        w.writerows(rows)
    print(f"in {dest.relative_to(ROOT)}")
    return 1 if failed else 0


def points(place):
    """The addresses of the lidar point files over a place: squares of 1 km named by their west and south edges in CRS."""
    import requests
    from shapely.geometry import box
    from shapely.ops import unary_union
    area = unary_union([a[3] for a in Grid(barrios(place), 100).areas])
    n = 0
    for part in LAZ_PARTS:
        r = requests.get(LAZ_LINKS.format(n=part), timeout=60)
        r.raise_for_status()
        for u in r.text.split():
            m = re.search(r"_(\d+)_(\d+)\.laz$", u)
            if m and area.intersects(box(int(m[1]), int(m[2]), int(m[1]) + LAZ_SIDE, int(m[2]) + LAZ_SIDE)):
                print(u)
                n += 1
    print(f"{n} files", file=sys.stderr)
    return 0 if n else 1


# ── Checks ───────────────────────────────────────────────────────────────────
NEEDS = ("id", "name", "what", "unit", "native", "native_m", "dates", "licence", "credit", "url_page", "reader", "resample", "uses", "cautions", "expect", "checked_on")


def problems(lib):
    """What is wrong with the library's file, as a list."""
    bad, seen = [], set()
    for s in lib:
        i = s.get("id", "?")
        bad += [f"{i}: no {k}" for k in NEEDS if not s.get(k) and s.get(k) != 0]
        if i in seen:
            bad.append(f"{i}: twice")
        seen.add(i)
        if s.get("reader") not in READERS:
            bad.append(f"{i}: no reader named {s.get('reader')}")
        if s.get("resample") not in ("class", "mean", "smooth"):
            bad.append(f"{i}: resample is {s.get('resample')}")
        if s.get("resample") == "class" and not s.get("classes"):
            bad.append(f"{i}: a map of classes with no names")
        for t in ("what", "uses", "cautions"):
            if set(s.get(t) or {}) != {"en", "es"}:
                bad.append(f"{i}: {t} needs English and Spanish")
        for u in [s.get("url") or "", s["url_page"], *s.get("urls", [])]:
            if u and not u.startswith("https://"):
                bad.append(f"{i}: {u} is not https")
    return bad


def check(offline):
    """Each source read around known places (squares of 600 m), its median there against the range the record expects."""
    import numpy as np
    from shapely.geometry import box
    lib = library()
    bad = problems(lib)
    if not offline:
        def one(job):
            s, e = job
            lon, lat = e["at"]
            try:
                a, what = read(s, Grid([("", e["place"], "", box(lon - .003, lat - .003, lon + .003, lat + .003))], 20))
                a = a[0] if a.ndim == 3 else a
                m = float(np.nanmedian(a)) if np.isfinite(a).any() else math.nan
                return e["low"] <= m <= e["high"], f"{s['id']} at {e['place']}: {m:.2f} {s['unit']} (expected {e['low']:g} to {e['high']:g}; {what})"
            except Exception as x:
                return False, f"{s['id']} at {e['place']}: {str(x).split('?')[0][:200]}"
        with ThreadPoolExecutor(8) as pool:
            for ok, line in pool.map(one, [(s, e) for s in lib for e in s["expect"]]):
                print(("ok   " if ok else "FAIL ") + line, flush=True)
                if not ok:
                    bad.append(line)
    print(f"base data: {len(lib)} sources, " + (f"{len(bad)} problem(s):\n  " + "\n  ".join(bad) if bad else "no problem"))
    return 1 if bad else 0


def main(argv):
    import argparse
    p = argparse.ArgumentParser(prog="base_data.py", description="Raw maps of Puerto Rico for new analysis (docs/base-data.md)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    g = sub.add_parser("get")
    g.add_argument("ids", nargs="+")
    g.add_argument("--place", required=True)
    g.add_argument("--cell", type=float, default=10)
    q = sub.add_parser("points")
    q.add_argument("--place", required=True)
    c = sub.add_parser("check")
    c.add_argument("--offline", action="store_true")
    a = p.parse_args(argv)
    if a.cmd == "list":
        for s in library():
            print(f"{s['id']:<14}{s['native']:<16}{s['dates']:<34}{s['name']}")
        return 0
    if a.cmd == "get":
        if a.cell < 1:
            raise SystemExit("base_data: --cell is in meters, 1 or more")
        return get(a.ids, a.place, a.cell)
    return points(a.place) if a.cmd == "points" else check(a.offline)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main(sys.argv[1:]))
