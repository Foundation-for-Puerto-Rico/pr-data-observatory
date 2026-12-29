"""How much tree height Puerto Rico lost with Hurricane María, by barrio and municipio, for the PR Data Observatory: the lidar flown before it against the lidar
flown after it. Method, checks and limits in docs/tree-height.md.

    pip install -r requirements-basedata.txt "laspy[lazrs]" overturemaps
    python tree_height.py             # build site/data/tree_height_series.json and tree_height_barrio.json (reads what is missing from cache/treeheight/)
    python tree_height.py --plots     # measure the sample plots again from the raw laser points: docs/analysis/tree-height-2026-12/plots.json (about 10 minutes)
    python tree_height.py --check     # rebuild from the cache and exit 1 when a published file is not what it gives (no network, nothing written)

The sources (public domain, USGS 3D Elevation Program), read from Microsoft's Planetary Computer, which needs no account:
  - Before: project PR_PuertoRico_2015, flown from 26 January 2016 to 16 March 2017. After: project PR_PuertoRico_VirginIslands_2018_D18, flown from 17 April 2018
    to 19 April 2019. María crossed on 20 September 2017. Both as surface heights in cells of 2 m (3dep-lidar-dsm) and as raw laser points (3dep-lidar-copc).
  - The ground under both: the 1 m bare-earth model of the 2023-2025 flights, through relief.py's cache. One ground for both, so an error in it cancels out of the change.
  - Buildings, to leave them out: Overture Maps.

How it is made:
  - The 2 m surface heights are averaged in 10 m cells. Wooded land: cells with no building whose surface was WOOD m or more above the ground before María.
  - Cells whose surface rose more than SPIKE m are left out: trees do not grow that much in two years; they are birds, haze and noise of the 2019 flights.
  - The 2 m surface is not the top of the trees: it averages what the laser met inside the canopy, and the later flight fired four times as many pulses. So the
    figures are corrected with PLOTS places of 60 x 60 m chosen at random, where the top was measured from the raw points of both flights thinned to the same
    number of pulses. Two lines fitted on the plots with wooded land turn the surface into the top height before, and its change into the change of the top.
  - Why not Planetary Computer's own height above ground (3dep-lidar-hag): against the raw points it overstates the loss, by about twice (docs/tree-height.md).
  - Checks that stop the build: large flat roofs, which should not move, change by less than ROOF_MAX m; Puerto Rico's loss is within PR_LOSS; the southwest dry
    forest (Guánica) lost less than Puerto Rico and Humacao more; the plots follow the surface (correlation CORR or more).
No personal data: means over at least MIN_HA hectares of trees.
"""
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from datetime import date
from pathlib import Path

import header
import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "treeheight"
OUT_SERIES, OUT_BARRIO = hs.OUT / "tree_height_series.json", hs.OUT / "tree_height_barrio.json"
PLOTS_FILE = ROOT / "docs" / "analysis" / "tree-height-2026-12" / "plots.json"

STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/"
AREA = [-67.3, 17.85, -65.2, 18.55]                       # Mona was not flown before María
FLIGHTS = {"before": "_PuertoRico_", "after": "PRVI"}     # what the names of each project's files hold
OVERTURE = "2026-12-16.0"
EPSG = 26919                                               # UTM zone 19N, meters
X0, Y1, NC, NR, CELL = 680_000, 2_055_000, 22_500, 8_000, 10
FULL = 20                                                  # of the 25 cells of 2 m in a 10 m cell
WOOD, SPIKE = 3.0, 4.0                                     # m
MIN_HA, MIN_COVER, MAX_SPIKES = 25, 0.60, 0.10             # for a barrio to have a figure: hectares of trees, land seen by both flights, cells left out as spikes
PLOTS, SEED, SIDE = 640, 2026, 60
YEAR = "2018"                                              # the year the flights after María began
ROOF_MAX, PR_LOSS, CORR = 0.15, (20, 35), 0.85
LESS, MORE = "72055", "72069"                              # Guánica, Humacao


def log(*a):
    print(*a, flush=True)


# ── Reading ──────────────────────────────────────────────────────────────────
def items(collection):
    import requests
    out, url, body = [], STAC, {"collections": [collection], "bbox": AREA, "limit": 500}
    while url:
        r = requests.post(url, json=body, timeout=90)
        r.raise_for_status()
        d = r.json()
        out += d["features"]
        nxt = next((k for k in d["links"] if k["rel"] == "next"), None)
        url, body = (nxt["href"], nxt.get("body", body)) if nxt else (None, None)
    t = requests.get(TOKEN + collection, timeout=60)
    t.raise_for_status()
    return sorted(out, key=lambda f: f["id"]), "?" + t.json()["token"]


def groups(origin, n, step):
    """For n pixels of `step` m from `origin` (m from the grid's edge): where each 10 m cell begins, and which cell it is."""
    import numpy as np
    k = np.floor((origin + step * (np.arange(n) + .5)) / CELL).astype(int)
    s = np.r_[0, np.flatnonzero(np.diff(k)) + 1]
    return s, k[s]


def surface(flight, offline=False):
    """The mean surface height of each 10 m cell in one flight; NaN where fewer than FULL of its 2 m cells have one."""
    import numpy as np
    f = CACHE / f"surface_{flight}.npy"
    if f.exists():
        return np.load(f, mmap_mode="r")
    if offline:
        raise SystemExit(f"tree_height: {f.name} is not in the cache (run python tree_height.py)")
    import threading
    import rasterio
    from rasterio.vrt import WarpedVRT
    files, token = items("3dep-lidar-dsm")
    files = [x for x in files if FLIGHTS[flight] in x["id"]]
    n, total, lock = np.zeros((NR, NC), np.uint16), np.zeros((NR, NC), np.float32), threading.Lock()

    def one(x):
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="6", GDAL_HTTP_RETRY_DELAY="3"):
            with rasterio.open("/vsicurl/" + x["assets"]["data"]["href"] + token) as d:
                east = d.bounds.left < 400_000                                                    # the files east of 66 W are in zone 20
                r = WarpedVRT(d, crs=f"EPSG:{EPSG}", src_crs="EPSG:26920", resolution=2, nodata=-9999) if east else d
                a, t = r.read(1), r.transform
        ok = (a > -70) & (a < 1420)                                                               # Cerro de Punta is 1,338 m
        a = np.where(ok, a, 0).astype(np.float32)
        (cs, ck), (rs, rk) = groups(t.c - X0, a.shape[1], 2), groups(Y1 - t.f, a.shape[0], 2)
        add = lambda m: np.add.reduceat(np.add.reduceat(m, cs, 1), rs, 0)
        cells, tot = add(ok.astype(np.uint16)), add(a)
        r0, c0, r1, c1 = max(0, -rk[0]), max(0, -ck[0]), min(len(rk), NR - rk[0]), min(len(ck), NC - ck[0])
        if r1 > r0 and c1 > c0:
            at = np.s_[rk[0] + r0:rk[0] + r1, ck[0] + c0:ck[0] + c1]
            with lock:
                n[at] += cells[r0:r1, c0:c1]
                total[at] += tot[r0:r1, c0:c1]
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(one, files))
    out = np.full((NR, NC), np.nan, np.float32)
    ok = n >= FULL
    out[ok] = total[ok] / n[ok]
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(f, out)
    log(f"  surface {flight}: {len(files)} files, {ok.sum() * CELL ** 2 / 1e6:.0f} km2")
    return out


def ground(offline=False):
    """The mean height of the bare ground in each 10 m cell (2023-2025 lidar)."""
    import numpy as np
    f = CACHE / "ground.npy"
    if f.exists():
        return np.load(f, mmap_mode="r")
    if offline:
        raise SystemExit("tree_height: ground.npy is not in the cache (run python tree_height.py)")
    import relief
    from rasterio.transform import from_origin
    from rasterio.warp import Resampling, reproject, transform_bounds
    tiles = relief.tile_list()
    x0, y0, _, _ = relief.grid(tiles)
    res = relief.WORLD / 2 ** relief.TOP / relief.PX
    west, north = x0 * relief.PX * res - relief.WORLD / 2, relief.WORLD / 2 - y0 * relief.PX * res

    def one(t):
        r, c, h = relief.read(t, x0, y0)
        src = from_origin(west + c * res, north - r * res, res, res)
        b = transform_bounds(3857, EPSG, src.c, src.f - h.shape[0] * res, src.c + h.shape[1] * res, src.f)
        c0, c1 = max(0, int((b[0] - X0) // CELL)), min(NC, int((b[2] - X0) // CELL) + 1)
        r0, r1 = max(0, int((Y1 - b[3]) // CELL)), min(NR, int((Y1 - b[1]) // CELL) + 1)
        if c1 <= c0 or r1 <= r0:
            return None
        part = np.full((r1 - r0, c1 - c0), np.nan, np.float32)
        reproject(h, part, src_transform=src, src_crs=3857, dst_transform=from_origin(X0 + c0 * CELL, Y1 - r0 * CELL, CELL, CELL), dst_crs=EPSG,
                  src_nodata=np.nan, dst_nodata=np.nan, resampling=Resampling.average)
        return np.s_[r0:r1, c0:c1], part
    out = np.full((NR, NC), np.nan, np.float32)
    with ThreadPoolExecutor(4) as pool:
        for got in pool.map(one, tiles):
            if got:
                hole = np.isnan(out[got[0]]) & np.isfinite(got[1])
                out[got[0]][hole] = got[1][hole]
    CACHE.mkdir(parents=True, exist_ok=True)
    np.save(f, out)
    return out


def utm(shapes):
    import numpy as np
    import shapely
    from pyproj import Transformer
    tr = Transformer.from_crs(4326, EPSG, always_xy=True)
    return shapely.transform(shapes, lambda a: np.column_stack(tr.transform(a[:, 0], a[:, 1])))


def draw(shapes, dtype, touched=False):
    from rasterio.features import rasterize
    from rasterio.transform import from_origin
    return rasterize(shapes, (NR, NC), transform=from_origin(X0, Y1, CELL, CELL), all_touched=touched, dtype=dtype)


def buildings(offline=False):
    """The 10 m cells a building touches, and those inside a large roof (more than 600 m2, at least 7 m from its edge)."""
    import numpy as np
    import shapely
    f = CACHE / f"buildings_{OVERTURE}.npz"
    if f.exists():
        d = np.load(f)
        return d["touched"] > 0, d["roof"] > 0
    if offline:
        raise SystemExit(f"tree_height: {f.name} is not in the cache (run python tree_height.py)")
    from overturemaps import core
    g = np.concatenate([utm(shapely.from_wkb(b.column(b.schema.names.index("geometry")).to_numpy(zero_copy_only=False)))
                        for b in core.record_batch_reader("building", bbox=tuple(AREA), release=OVERTURE)])
    inner = shapely.buffer(g[shapely.area(g) > 600], -7)
    touched, roof = draw(((x, 1) for x in g), "uint8", True), draw(((x, 1) for x in inner if not x.is_empty), "uint8")
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, touched=touched, roof=roof)
    return touched > 0, roof > 0


def zones(ids):
    """The barrio of each 10 m cell: 1 + its place in ids, 0 outside."""
    import numpy as np
    from shapely.geometry import shape
    fs = {f["properties"]["geoid"]: f["geometry"] for f in json.loads((hs.OUT / "barrios.geojson").read_text(encoding="utf-8"))["features"]}
    g = utm(np.array([shape(fs[i]) for i in ids], dtype=object))
    return draw(((x, i + 1) for i, x in enumerate(g)), "int32")


# ── The sample plots ─────────────────────────────────────────────────────────
def tops(xyz, x, y, n=30, cell=2):
    """The highest point in each 2 m cell of a plot whose corner is x, y (NaN: no point)."""
    import numpy as np
    i = ((xyz[:, 0] - x) // cell).astype(int).clip(0, n - 1) + n * ((xyz[:, 1] - y) // cell).astype(int).clip(0, n - 1)
    out = np.full(n * n, -np.inf)
    np.maximum.at(out, i, xyz[:, 2])
    out[~np.isfinite(out)] = np.nan
    return out


def flown(files, token, flight, x, y):
    """The raw points of one flight over the plot whose corner is x, y: x, y, z, return number, class. None: a file did not answer or the flight has no points there."""
    import laspy
    import numpy as np
    from laspy.copc import Bounds, CopcReader
    from pyproj import Transformer
    lon, lat = Transformer.from_crs(EPSG, 4326, always_xy=True).transform(x + SIDE / 2, y + SIDE / 2)
    parts = []
    for f in files:
        b = f["bbox"]
        if FLIGHTS[flight] not in f["id"] or not (b[0] <= lon <= b[-2 if len(b) == 4 else 3] and b[1] <= lat <= b[-1 if len(b) == 4 else 4]):
            continue
        for attempt in range(4):
            try:
                with CopcReader.open(f["href"] + token) as r:
                    crs = r.header.parse_crs()
                    c = Transformer.from_crs(EPSG, crs, always_xy=True).transform(x + SIDE / 2, y + SIDE / 2)[:2]
                    half = SIDE * .55
                    p = r.query(Bounds(mins=np.array([c[0] - half, c[1] - half]), maxs=np.array([c[0] + half, c[1] + half])))
                break
            except (OSError, laspy.errors.LaspyException):
                time.sleep(3 * (attempt + 1))
        else:
            return None
        if not len(p):
            continue
        px, py = np.array(p.x), np.array(p.y)
        if "20N" in str(crs):
            px, py = Transformer.from_crs(26920, EPSG, always_xy=True).transform(px, py)
        keep = (px >= x) & (px < x + SIDE) & (py >= y) & (py < y + SIDE)
        parts.append(np.c_[px, py, np.array(p.z), np.array(p.return_number), np.array(p.classification)][keep])
    return np.vstack(parts) if parts else None


def firsts(p):
    """The first return of each pulse, without noise and water."""
    import numpy as np
    return p[(p[:, 3] == 1) & ~np.isin(p[:, 4], (7, 9, 18)), :3]


def plot(job):
    """One plot from the raw points of both flights: the mean of the highest first return in cells of 2 m, with as many pulses in one flight as in the other."""
    import numpy as np
    row, col, seed, files, token = job
    x, y, first = X0 + col * CELL, Y1 - row * CELL - SIDE, {}
    for flight in FLIGHTS:
        p = flown(files, token, flight, x, y)
        if p is None or len(firsts(p)) < 1000:
            return None
        first[flight] = firsts(p)
    n, rng = min(map(len, first.values())), np.random.default_rng(seed)
    a, b = (tops(first[k][rng.choice(len(first[k]), n, replace=False)], x, y) for k in ("after", "before"))
    return {"row": int(row), "col": int(col), "pulses_m2": {k: round(len(v) / SIDE ** 2, 1) for k, v in first.items()},
            "top_before": round(float(np.nanmean(b)), 2), "change": round(float(np.nanmean(a - b)), 2)}


def finder():
    """What gives the files of raw points over a plot, and the token to read them."""
    from pyproj import Transformer
    files, token = items("3dep-lidar-copc")
    files = [{"id": f["id"], "bbox": f["bbox"], "href": f["assets"]["data"]["href"]} for f in files]
    back = Transformer.from_crs(EPSG, 4326, always_xy=True)

    def near(r, c):
        lon, lat = back.transform(X0 + c * CELL + SIDE / 2, Y1 - r * CELL - SIDE / 2)
        return [f for f in files if f["bbox"][0] <= lon <= f["bbox"][-2 if len(f["bbox"]) == 4 else 3] and f["bbox"][1] <= lat <= f["bbox"][-1 if len(f["bbox"]) == 4 else 4]]
    return near, token


def sample():
    import numpy as np
    import conditions
    zone, was, now = zones(conditions.Barrios().ids), surface("before"), surface("after")
    rng, jobs = np.random.default_rng(SEED), []
    h = SIDE // CELL // 2
    while len(jobs) < PLOTS:
        r, c = int(rng.integers(0, NR - 10)), int(rng.integers(0, NC - 10))
        if zone[r + h, c + h] and np.isfinite(was[r + h, c + h]) and np.isfinite(now[r + h, c + h]):
            jobs.append((r, c, len(jobs)))
    near, token = finder()
    with ProcessPoolExecutor(12) as pool:
        got = [p for p in pool.map(plot, [(r, c, s, near(r, c), token) for r, c, s in jobs]) if p]
    PLOTS_FILE.parent.mkdir(parents=True, exist_ok=True)
    head = {"what": "Places of 60 x 60 m chosen at random, measured from the raw laser points of both flights (tree_height.py --plots)", "asked": PLOTS, "seed": SEED,
            "grid": {"epsg": EPSG, "west": X0, "north": Y1, "cell_m": CELL}, "read": date.today().isoformat(), "sources": ["usgs_3dep_lidar"]}
    PLOTS_FILE.write_text(json.dumps({**head, "plots": got}, separators=(",", ":")).replace('},{"row"', '},\n{"row"') + "\n", encoding="utf-8", newline="\n")
    log(f"wrote {PLOTS_FILE.name}: {len(got)} of {PLOTS} plots")
    return 0


# ── The figures ──────────────────────────────────────────────────────────────
def line(x, y):
    """The least-squares coefficients of y on the columns of x and a constant (last)."""
    import numpy as np
    return np.linalg.lstsq(np.c_[x, np.ones(len(y))], y, rcond=None)[0]


def fit(plots, change, height, good, base):
    """From the plots that are at least half wooded land: the lines (height, constant) for the top before and (change, height, constant) for the change of the top."""
    import numpy as np
    n, rows = SIDE // CELL, []
    for p in plots:
        at = np.s_[p["row"]:p["row"] + n, p["col"]:p["col"] + n]
        m = good[at]
        if m.sum() * 2 >= n * n and abs(p["change"]) < 40:
            rows.append((change[at][m].mean(), height[at][m].mean(), p["change"], p["top_before"] - np.nanmean(base[at])))
    d, h, dt, top = np.array(rows, dtype=float).T
    return line(h[:, None], top), line(np.c_[d, h], dt), {"plots": len(rows), "corr": round(float(np.corrcoef(d, dt)[0, 1]), 3),
                                                          "error_m": round(float((dt - np.c_[d, h, np.ones(len(d))] @ line(np.c_[d, h], dt)).std()), 2),
                                                          "top_before_m": round(float(top.mean()), 1), "change_m": round(float(dt.mean()), 2),
                                                          "margin_m": round(float(1.96 * dt.std() / math.sqrt(len(dt))), 2)}


def compute(offline=False):
    import numpy as np
    import conditions
    B = conditions.Barrios()
    nb = len(B.ids)
    was, now, base = surface("before", offline), surface("after", offline), ground(offline)
    built, roof = buildings(offline)
    zone = zones(B.ids)
    height, change = was - base, now - was
    seen = np.isfinite(height) & np.isfinite(change) & (zone > 0)
    wood = seen & ~built & (height >= WOOD) & (height < 60)
    good = wood & (change <= SPIKE) & (change > -height - SPIKE)                     # the surface cannot fall far below the ground either
    if not PLOTS_FILE.exists():
        raise SystemExit("tree_height: no sample plots (run python tree_height.py --plots)")
    top_line, change_line, how = fit(json.loads(PLOTS_FILE.read_text(encoding="utf-8"))["plots"], change, height, good, base)
    by = lambda m, v=None: np.bincount(zone[m], None if v is None else v[m].astype(float), nb + 1)[1:]
    land, n_seen, n_wood, n_good = by(zone > 0), by(seen), by(wood), by(good)
    s_height, s_change = by(good, height), by(good, change)
    ha = n_good * CELL ** 2 / 1e4
    why = np.where(n_seen < MIN_COVER * land, 2, np.where(n_wood - n_good > MAX_SPIKES * n_wood, 3, np.where(ha < MIN_HA, 1, 0)))
    clean = (why < 2).astype(float)                                                   # municipios pool every barrio the flights saw well, small woods too

    def row(n, h, d):
        if not n * CELL ** 2 / 1e4 >= MIN_HA:
            return None
        before = top_line[0] * h / n + top_line[1]
        lost = -(change_line[0] * d / n + change_line[1] * h / n + change_line[2])
        return {"pct": round(float(lost / before * 100), 0) + 0.0, "m": round(float(lost), 1), "before": round(float(before), 1)}
    brow = [row(n_good[i], s_height[i], s_change[i]) if not why[i] else None for i in range(nb)]
    mid = np.array([B.mids.index(b[:5]) for b in B.ids])
    pool = lambda v: np.bincount(mid, weights=v * clean, minlength=len(B.mids))
    mrow = [row(*v) for v in zip(pool(n_good), pool(s_height), pool(s_change))]
    isl = row(*(float((v * clean).sum()) for v in (n_good, s_height, s_change)))
    m = {f: r for f, r in zip(B.mids, mrow)}
    roofs = seen & roof & (height > 2.5)
    moved = round(float(np.median(change[roofs])), 2)
    log(f"  Puerto Rico: {isl['pct']:.0f}% of the height lost ({isl['before']} m before, {isl['m']} m lost); roofs moved {moved} m; plots {how}")
    log(f"  barrios without a figure: {int((why == 1).sum())} few trees, {int((why == 2).sum())} not flown, {int((why == 3).sum())} noise")
    bad = []
    if abs(moved) > ROOF_MAX:
        bad.append(f"large roofs moved {moved} m (expected under {ROOF_MAX})")
    if not PR_LOSS[0] <= isl["pct"] <= PR_LOSS[1]:
        bad.append(f"Puerto Rico lost {isl['pct']}% (expected {PR_LOSS[0]} to {PR_LOSS[1]})")
    if not m[LESS]["pct"] < isl["pct"] < m[MORE]["pct"]:
        bad.append(f"Guánica {m[LESS]['pct']}%, Puerto Rico {isl['pct']}%, Humacao {m[MORE]['pct']}% (expected in that order)")
    if how["corr"] < CORR:
        bad.append(f"the plots follow the surface with a correlation of {how['corr']} (expected {CORR} or more)")
    if bad:
        raise SystemExit("tree_height: the figures fail their checks:\n  " + "\n  ".join(bad))
    GROUP = "Environment · Trees before and after María (USGS lidar)"
    REF = ("USGS 3D Elevation Program lidar: PR_PuertoRico_2015 (flown January 2016 to March 2017) and PR_PuertoRico_VirginIslands_2018_D18 (April 2018 to April 2019), "
           "read from Microsoft's Planetary Computer; ground of the 2023-2025 lidar; buildings of Overture Maps; corrected with random plots measured from the raw points")
    WHAT = (f"Wooded land is the land without buildings where the lidar's surface was {WOOD:.0f} m or more above the ground before the hurricane. Both flights are compared "
            "cell by cell of 10 m, only where both have data. It is an estimate: the sample plots measured from the raw laser points correct it, and differences of a "
            "few points between two places are not meaningful. The later flights came 7 to 19 months after the hurricane, so some regrowth is already in them.")
    keys = {"th_lost_pct": "pct", "th_lost_m": "m"}
    src = ["usgs_3dep_lidar", "usgs_3dep_1m", "overture_buildings", "census_tiger"]

    def var(key, label, unit, d, typ, text):
        return {"key": key, "group": GROUP, "label": label, "unit": unit, "d": d, "type": typ, "sources": src, "ref": REF, "definition": text + " " + WHAT, "family": "treeheight",
                "counted": False, "barrioFile": OUT_BARRIO.name, "years": {YEAR: [None if r is None else r[keys[key]] for r in mrow] + [isl[keys[key]]]}}
    vs = [var("th_lost_pct", "Tree height lost with Hurricane María (%)", "%", 0, "rate",
              "How much lower the top of the trees was after Hurricane María (2018-2019) than before it (2016-2017), as a share of their height before, on average over the area's wooded land."),
          var("th_lost_m", "Tree height lost with Hurricane María (m)", "m", 1, "level",
              "How many meters lower the top of the trees was after Hurricane María (2018-2019) than before it (2016-2017), on average over the area's wooded land.")]
    reasons = [("Fewer than 25 hectares of trees", 1), ("Not flown both before and after the hurricane", 2), ("Too much noise in the lidar flown in 2019", 3)]
    none = [{"why": t, "ids": [B.ids[i] for i in range(nb) if why[i] == k]} for t, k in reasons if (why == k).any()]
    barrio = {"level": "barrio", "geo": {"ids": B.ids},
              "vars": [{"key": k, "noValueWhy": none, "years": {YEAR: [None if r is None else r[f] for r in brow]}} for k, f in keys.items()],
              "notes": {"areas": nb, "source": "tree_height.py; the municipio values and the method are in tree_height_series.json"}}
    SOURCES = {"usgs_3dep_lidar": {"name": "USGS — 3D Elevation Program (3DEP), lidar of Puerto Rico before and after Hurricane María", "url": "https://www.usgs.gov/3d-elevation-program",
                                   "license": "US Government work, public domain (cite USGS)", "note": "Surface heights and laser points, as Microsoft's Planetary Computer serves them."},
               "usgs_3dep_1m": {"name": "USGS — 3D Elevation Program (3DEP), 1-meter digital elevation model (2023-2025 flights)", "url": "https://www.usgs.gov/3d-elevation-program",
                                "license": "US Government work, public domain (cite USGS)", "note": "The bare ground under both flights."},
               "overture_buildings": {"name": "Overture Maps Foundation — Buildings theme", "url": "https://docs.overturemaps.org/guides/buildings/", "license": "ODbL 1.0",
                                      "note": f"Release {OVERTURE}, used only to leave buildings out."},
               "census_tiger": {"name": "US Census Bureau — 2020 barrio outlines (TIGER/Line)", "url": "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html",
                                "license": "US Government work (no US copyright)", "note": "Barrio outlines from the observatory's crosswalk."}}
    notes = {"top_before_m": isl["before"], "wooded_km2": round(float((n_good * clean).sum()) * CELL ** 2 / 1e6), "plots": how, "roofs_moved_m": moved,
             "barrio_min_ha": MIN_HA, "lines": {"top": [round(float(v), 3) for v in top_line], "change": [round(float(v), 3) for v in change_line]}}
    series = {"as_of": "2019", "years": [int(YEAR)], "geo": {"ids": B.mids + ["72"], "names": B.names + ["Puerto Rico"]}, "vars": vs, "sources": SOURCES, "notes": notes}
    return series, barrio


def build(check=False):
    series, barrio = compute(offline=check)
    status = 0
    for path, d in ((OUT_SERIES, series), (OUT_BARRIO, barrio)):
        if check:
            old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
            same = old is not None and {**header.bare(old), "built": None} == {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}
            print(f"{path.name} {'matches the cache' if same else 'is not what the cache gives: run python tree_height.py'}")
            status = status or (0 if same else 1)
            continue
        path.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        log(f"wrote {path.name}: {path.stat().st_size / 1024:.1f} KB")
    return status


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(sample() if "--plots" in sys.argv else build("--check" in sys.argv))
