"""Tree cover loss for the PR Data Observatory, each year from 2001, for the 78 municipios and the 901 barrios, and an image of where and when it happened on the
2D map. Step B of the GeoAI sources plan (docs/geoai-sources-proposal-2026-11.md, HANDOFF decision 91; method and results in docs/tree-cover-loss.md).

    python treeloss.py              # build site/data/treeloss_series.json, treeloss_barrio.json, treeloss_surface.json and .png
    python treeloss.py --check      # rebuild from the cache and exit 1 when a published file is not what it gives (no network, nothing written)
    python treeloss.py --landcover  # compare the loss with the land cover maps of landcover.py (needs its cache): docs/analysis/treeloss-2026-12/landcover.json

The maps. Hansen/UMD/Google/USGS/NASA, Global Forest Change 2000-2025, version 1.13 (March 2026): pixels of about 30 m from Landsat, with the tree canopy cover of
the year 2000 (trees taller than 5 m, 0 to 100%) and the year each pixel lost its tree cover ("a stand-replacement disturbance"). License CC BY 4.0; credit
"Source: Hansen/UMD/Google/USGS/NASA". Tile 20N_070W, a striped GeoTIFF: raster.strip_window downloads only the rows over Puerto Rico (about 14 MB in all).

How it is made:
  - Tree cover: the land pixels whose canopy cover in 2000 was 30% or more, the cut-off Global Forest Watch uses. Loss is counted only on them, so trees that grew
    after 2000 and were lost later are not counted.
  - Areas: a pixel belongs to the 60 m cell of heat.py's grid that holds its center, and so to that cell's barrio; municipios and Puerto Rico pool their barrios.
  - The figure: the pixels lost in a year as a share of the area's tree cover in 2000. A pixel counts once, in one year. A barrio with less than MIN_HA of tree
    cover in 2000 has no figure: a few pixels would move it by whole points.
  - The image: the cells where at least half of the pixels lost tree cover, in the year most of them did.
  - Why shares and not hectares: the publisher says that counting pixels must not be used as a definitive estimate of area, and that the maps are a relative
    indicator of trends. Years before 2011 were made with an older method and are not fully comparable with later ones.
  - Checks that stop the build: tree cover in 2000 between 45% and 70% of the land; 2017 (Hurricane Maria) the largest year, 5% to 20% of the tree cover; every other
    year under 1%; the mountains and the east (Rio Grande, Jayuya) lose at least ten times as much of it in 2017 as the southwest (Lajas, Guanica).
No personal data: the files hold shares by area and an image of the ground.
"""
import json
import sys
from datetime import date
from pathlib import Path

import header
import heat
import housing_series as hs
import landcover
import raster
import surface_image  # noqa: F401  (landcover.class_png draws with it)

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "treeloss"
OUT = hs.OUT
OUT_SERIES, OUT_BARRIO = OUT / "treeloss_series.json", OUT / "treeloss_barrio.json"
OUT_SURFACE, OUT_PNG = OUT / "treeloss_surface.json", OUT / "treeloss_surface.png"
OUT_LANDCOVER = ROOT / "docs" / "analysis" / "treeloss-2026-12" / "landcover.json"

VERSION = "GFC-2025-v1.13"                # the newest release on 2026-12-16; a new one comes each year, with one more year
LAST = 2025
URL = "https://storage.googleapis.com/earthenginepartners-hansen/{v}/Hansen_{v}_{layer}_20N_070W.tif"
PAGE = f"https://storage.googleapis.com/earthenginepartners-hansen/{VERSION}/download.html"
BOX = (-67.97, 17.86, -65.19, 18.54)      # Puerto Rico with Mona, Vieques and Culebra
YEARS = list(range(2001, LAST + 1))
CANOPY = 30                               # % of canopy cover in 2000
MIN_HA = 25                               # of tree cover in 2000, for a barrio to have a figure
KEY = "tcl_year_pct"
# the legend's periods: the older method (2001-2010), the newer one before Hurricane Maria, its year, and after
PERIODS = [(2001, 2010, "#5FAFDA"), (2011, 2016, "#2A7699"), (2017, 2017, "#E03220"), (2018, LAST, "#E08A00")]
COVER_2000, STORM, OTHER_MAX = (45.0, 70.0), (5.0, 20.0), 1.0
HIT, SPARED = ("72119", "72073"), ("72079", "72055")     # Rio Grande, Jayuya; Lajas, Guanica


def log(*a):
    print(*a, flush=True)


def layer(name, offline=False):
    """(pixels over BOX, transform) of one layer, kept in the cache."""
    import numpy as np
    f = CACHE / f"{VERSION}_{name}.npz"
    if f.exists():
        z = np.load(f, allow_pickle=False)
        if z["box"].tolist() == list(BOX):
            return z["a"], tuple(z["transform"].tolist())
    if offline:
        raise SystemExit(f"treeloss: {f.name} is not in the cache (run python treeloss.py)")
    a, t = raster.strip_window(URL.format(v=VERSION, layer=name), BOX)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, a=a, transform=np.array(t), box=np.array(BOX))
    log(f"  {name}: {a.shape[1]} x {a.shape[0]} pixels")
    return a, t


def cell_counts(X, Y, offline=False):
    """Per cell of the grid: its land pixels, those with tree cover in 2000, and of these the ones lost in each year (columns in YEARS order)."""
    import numpy as np
    (loss, t), (canopy, t2), (mask, t3) = (layer(n, offline) for n in ("lossyear", "treecover2000", "datamask"))
    if not t == t2 == t3 or not loss.shape == canopy.shape == mask.shape:
        raise SystemExit("treeloss: the three layers do not share a grid")
    if loss.max() != LAST - 2000:
        raise SystemExit(f"treeloss: the loss layer runs to {2000 + int(loss.max())}, not {LAST}")
    H, W = loss.shape
    lon, lat = t[2] + (np.arange(W) + 0.5) * t[0], t[5] + (np.arange(H) + 0.5) * t[4]
    x0, y1 = X.min(), Y.max()
    gw, gh = int(round((X.max() - x0) / heat.RES)) + 1, int(round((y1 - Y.min()) / heat.RES)) + 1
    at = np.full((gh, gw), -1, dtype=np.int64)
    at[np.rint((y1 - Y) / heat.RES).astype(int), np.rint((X - x0) / heat.RES).astype(int)] = np.arange(len(X))
    n, land, tree, lost = len(X), np.zeros(len(X), np.int64), np.zeros(len(X), np.int64), np.zeros((len(X), len(YEARS)), np.int16)
    for r0 in range(0, H, 200):
        s = slice(r0, r0 + 200)
        lo, la = np.meshgrid(lon, lat[s])
        x, y = map(np.asarray, raster.transform_points(lo.ravel(), la.ravel(), 4326, heat.EPSG))
        c, r = np.rint((x - x0) / heat.RES).astype(int), np.rint((y1 - y) / heat.RES).astype(int)
        ok = (c >= 0) & (c < gw) & (r >= 0) & (r < gh) & (mask[s].ravel() == 1)
        i = np.full(len(x), -1, np.int64)
        i[ok] = at[r[ok], c[ok]]
        ok = i >= 0
        land += np.bincount(i[ok], minlength=n)
        ok &= canopy[s].ravel() >= CANOPY
        tree += np.bincount(i[ok], minlength=n)
        v = loss[s].ravel()
        ok &= v > 0
        np.add.at(lost, (i[ok], v[ok].astype(int) - 1), 1)
    return land, tree, lost


def cell_years(land, lost):
    """Per cell, 1 + the place in YEARS of the year most of its lost pixels were lost (the first of a tie), 0 where less than half of its land pixels were lost."""
    import numpy as np
    return np.where((land > 0) & (lost.sum(axis=1) * 2 >= land), lost.argmax(axis=1) + 1, 0).astype(np.uint8)


def year_color(y):
    """The period's color with its blue moved three steps for each year, so that the page reads the year back from the picture (as landcover_change.pair_color)."""
    a, _, c = next(p for p in PERIODS if p[0] <= y <= p[1])
    b = int(c[5:7], 16)
    b = b + 3 * (y - a) if b < 128 else b - 3 * (y - a)
    return f"{c[:5]}{b:02X}"


def compute(offline=False):
    import numpy as np
    import conditions
    B = conditions.Barrios()
    nb = len(B.ids)
    lab, X, Y, shape, gtr, _ = heat.grid(B)
    land, tree, lost = cell_counts(X, Y, offline)
    mid = np.array([B.mids.index(b[:5]) for b in B.ids])
    by = lambda v: np.bincount(lab, weights=v, minlength=nb)
    b_tree, b_lost = by(tree), np.stack([by(lost[:, j]) for j in range(len(YEARS))], axis=1)
    m_tree = np.bincount(mid, weights=b_tree, minlength=len(B.mids))
    m_lost = np.zeros((len(B.mids), len(YEARS)))
    np.add.at(m_lost, mid, b_lost)
    px_ha = (0.00025 * 111_320) ** 2 * np.cos(np.radians(18.2)) / 1e4        # only for MIN_HA and the notes
    ok_b = b_tree * px_ha >= MIN_HA
    share = lambda a, t: round(float(a / t * 100), 2)
    pr = {y: share(lost[:, j].sum(), tree.sum()) for j, y in enumerate(YEARS)}
    muni = {y: [share(m_lost[i, j], m_tree[i]) if m_tree[i] else None for i in range(len(B.mids))] for j, y in enumerate(YEARS)}
    cover = round(float(tree.sum() / land.sum() * 100), 1)
    bad, at = [], {m: i for i, m in enumerate(B.mids)}
    if not COVER_2000[0] <= cover <= COVER_2000[1]:
        bad.append(f"tree cover in 2000 is {cover}% of the land (expected {COVER_2000[0]} to {COVER_2000[1]})")
    if not STORM[0] <= pr[2017] <= STORM[1]:
        bad.append(f"2017 took {pr[2017]}% of the tree cover (expected {STORM[0]} to {STORM[1]})")
    for y in YEARS:
        if y != 2017 and not 0 < pr[y] < OTHER_MAX:
            bad.append(f"{y} took {pr[y]}% of the tree cover (expected under {OTHER_MAX})")
    hit, spared = min(muni[2017][at[m]] for m in HIT), max(muni[2017][at[m]] for m in SPARED)
    if hit < 10 * spared:
        bad.append(f"2017: the hard-hit municipios lost {hit}% and the spared ones {spared}%")
    log(f"  tree cover in 2000: {cover}% of the land; lost in 2017 {pr[2017]}%, in all {sum(pr.values()):.1f}%; barrios without a figure {int((~ok_b).sum())}")
    log("  " + ", ".join(f"{y} {v}" for y, v in pr.items()))
    if bad:
        raise SystemExit("treeloss: the figures fail their checks:\n  " + "\n  ".join(bad))
    REF = (f"Hansen/UMD/Google/USGS/NASA, Global Forest Change 2000-{LAST}, version 1.13, tile 20N_070W: pixels with canopy cover of {CANOPY}% or more in 2000, by the year "
           "they lost it, counted by barrio; municipios and Puerto Rico pool their barrios")
    SOURCES = {"hansen_gfc": {"name": f"University of Maryland — Hansen Global Forest Change 2000-{LAST}, version 1.13", "url": PAGE, "license": "CC BY 4.0",
                              "note": "Credit: Source: Hansen/UMD/Google/USGS/NASA."},
               "census_tiger": {"name": "US Census Bureau — 2020 barrio outlines (TIGER/Line)",
                                "url": "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html",
                                "license": "US Government work (no US copyright)", "note": "Barrio outlines from the observatory's crosswalk."}}
    none = [b for b, k in zip(B.ids, ok_b) if not k]
    series = {"as_of": str(LAST), "years": YEARS, "geo": {"ids": B.mids + ["72"], "names": B.names + ["Puerto Rico"]},
              "vars": [{"key": KEY, "group": "Environment · Tree cover loss (Hansen)", "label": "Tree cover lost in the year (% of the tree cover of 2000)", "unit": "%", "d": 2,
                        "type": "rate", "sources": ["hansen_gfc", "census_tiger"], "ref": REF, "family": "treeloss", "counted": False, "barrioFile": OUT_BARRIO.name,
                        "definition": f"The pixels of about 30 m that lost their tree cover in the year, as a share of the area's pixels with tree cover in 2000 (trees taller than "
                                      f"5 m over {CANOPY}% or more of the pixel). Hurricane damage, fire and clearing all count, even where the trees grow back, so it is not "
                                      "deforestation. A pixel counts once, and trees that grew after 2000 are not counted. The maps show trends, not exact areas; years before "
                                      "2011 were made with an older method.",
                        "years": {str(y): muni[y] + [pr[y]] for y in YEARS}}],
              "sources": SOURCES,
              "notes": {"version": VERSION, "canopy_pct": CANOPY, "grid": heat.grid_id(len(lab), shape, gtr), "tree_cover_2000_pct": cover,
                        "lost_since_2001_pct": round(float(lost.sum() / tree.sum() * 100), 1), "barrio_min_ha": MIN_HA, "no_value": {"barrios": none}}}
    barrio = {"level": "barrio", "years": YEARS, "geo": {"ids": B.ids},
              "vars": [{"key": KEY, "noValueWhy": [{"why": "Too little tree cover in 2000", "ids": none}],
                        "years": {str(y): [share(b_lost[i, j], b_tree[i]) if ok_b[i] else None for i in range(nb)] for j, y in enumerate(YEARS)}}],
              "notes": {"areas": nb, "source": "treeloss.py; the municipio values and the method are in treeloss_series.json"}}
    val = cell_years(land, lost)
    png, idx, geo = landcover.class_png(val, X, Y, [year_color(y) for y in YEARS])
    drawn = np.bincount(idx.ravel(), minlength=len(YEARS) + 1)[1:]
    meta = {"what": "Tree cover loss: the 60 m cells where at least half of the land lost its tree cover, in the year most of it did (Hansen Global Forest Change)",
            "image": OUT_PNG.name, "version": VERSION, **geo, "years": [{"index": j + 1, "year": y, "color": year_color(y), "pixels": int(drawn[j])} for j, y in enumerate(YEARS)],
            "tree_cover_2000_pct": cover,
            "periods": [{"from": a, "to": b, "color": c, "lost_pct": round(float(lost[:, a - 2001:b - 2000].sum() / tree.sum() * 100), 1)} for a, b, c in PERIODS],
            "cells_drawn": int((idx > 0).sum()), "left_out_west_of": landcover.SURFACE_MIN_LON, "source": REF}
    log(f"  image: {geo['size'][0]} x {geo['size'][1]} px, {len(png) / 1024:.0f} KB; " + ", ".join(f"{p['from']}-{p['to']} {p['lost_pct']}%" for p in meta["periods"]))
    return series, barrio, meta, png


def against_landcover():
    """What the land cover maps show where tree cover was lost, and how much of the land that changed class had lost tree cover (docs/tree-cover-loss.md)."""
    import numpy as np
    import conditions
    import landcover_change as change
    B = conditions.Barrios()
    lab, X, Y, shape, gtr, _ = heat.grid(B)
    landcover.GRID = (lab, shape, gtr)
    lon = np.asarray(raster.transform_points(X, Y, heat.EPSG, 4326)[0])
    keys = [k for k, *_ in landcover.LAND] + ["water"]
    order = [landcover.CODES.index(code) for _, code, *_ in landcover.LAND + [landcover.WATER_ROW]]
    io = {y: change.yearly_class(landcover.year_counts(y, X, Y, lon, {}, True), order) for y in landcover.YEARS}
    was, now, ch = change.compare(io)
    land, tree, lost = cell_counts(X, Y, True)
    val = cell_years(land, lost)
    pct = lambda m: round(float(m.mean() * 100), 1)
    out = {"maps": {"loss": VERSION, "land_cover": f"Impact Observatory {landcover.VERSION}"}, "lost_2017_land_cover_pct": {}, "land_lost_pct": {}}
    storm = val == 17
    for y in landcover.YEARS:
        out["lost_2017_land_cover_pct"][str(y)] = {k: pct(io[y][storm] == j) for j, k in enumerate(keys)}
    T, G, C = (keys.index(k) for k in ("trees", "range", "built"))
    span = {"2001-2016": slice(0, 16), "2017": slice(16, 17), "2018-2025": slice(17, None)}
    for k, m in {"trees in both periods": (was == T) & (now == T), "rangeland in both periods": (was == G) & (now == G), "built area in both periods": (was == C) & (now == C),
                 "rangeland to trees": ch & (was == G) & (now == T), "built area to trees": ch & (was == C) & (now == T), "trees to rangeland": ch & (was == T) & (now == G),
                 "trees to built area": ch & (was == T) & (now == C)}.items():
        out["land_lost_pct"][k] = {"ha": round(int(m.sum()) * change.CELL_HA), **{p: round(float(lost[m][:, s].sum() / land[m].sum() * 100), 1) for p, s in span.items()}}
    OUT_LANDCOVER.parent.mkdir(parents=True, exist_ok=True)
    OUT_LANDCOVER.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    log(json.dumps(out, indent=1))
    return 0


def build(check=False):
    series, barrio, meta, png = compute(offline=check)
    status = 0
    for path, d in ((OUT_SERIES, series), (OUT_BARRIO, barrio), (OUT_SURFACE, meta)):
        if check:
            old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
            same = old is not None and {**header.bare(old), "built": None} == {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}
            print(f"{path.name} {'matches the cache' if same else 'is not what the cache gives: run python treeloss.py'}")
            status = status or (0 if same else 1)
            continue
        path.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        log(f"wrote {path.name}: {path.stat().st_size / 1024:.1f} KB")
    if check:
        same = OUT_PNG.exists() and OUT_PNG.read_bytes() == png
        print(f"{OUT_PNG.name} {'matches the cache' if same else 'is not what the cache gives: run python treeloss.py'}")
        return status or (0 if same else 1)
    OUT_PNG.write_bytes(png)
    log(f"wrote {OUT_PNG.name}: {len(png) / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(against_landcover() if "--landcover" in sys.argv else build("--check" in sys.argv))
