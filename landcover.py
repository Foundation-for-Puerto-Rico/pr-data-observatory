"""Land cover for the PR Data Observatory, for the 901 barrios and the 78 municipios, every year from 2017: how much of the land is trees, rangeland (grass and
shrubs), crops, built area, bare ground and flooded vegetation, and how much of the area is water; and the latest year as an image on the 2D map. Step B of the
GeoAI sources plan (docs/geoai-sources-proposal-2026-11.md, HANDOFF decision 91; method in docs/land-cover.md).

    python landcover.py             # build site/data/landcover_series.json, landcover_barrio.json, landcover_surface.json and landcover_surface.png
    python landcover.py --year 2019 # count one year into the cache only (run several at once to read the maps faster)
    python landcover.py --check     # rebuild from the cache and exit 1 when a published file is not what it gives (no network, nothing written)

The maps. Impact Observatory, Microsoft and Esri, "10m Annual Land Use Land Cover (9-class)", version 2: one map a year from Sentinel-2, 10 m, nine classes, in
UTM supercells; Puerto Rico is in 19Q (west of 66 degrees W) and 20Q (east of it). Read from the Registry of Open Data on AWS (bucket io-10m-annual-lulc, no
account), listed by Impact Observatory's STAC catalog. License CC BY 4.0; credit Impact Observatory, Microsoft and Esri.

How it is made (docs/land-cover.md):
  - Cells: heat.py's 60 m grid in UTM zone 20 (the cells whose center is in a barrio; a cell counts whole in that barrio). Each cell holds 36 points 10 m apart,
    the centers of the 10 m pixels under it: east of 66 degrees W the grid and the 20Q map share their projection and their pixel edges, so the 36 points are
    exactly the 36 pixels of the cell; west of it they are moved into UTM zone 19 and each takes the 19Q pixel under it.
  - Counts: for each year and cell, how many of the 36 points are in each class (kept in cache/landcover/, so --check and a rebuild read no map again).
  - Areas: land classes as a share of the land (the points that are not water, clouds or no data), water as a share of the area (the points that are not
    clouds or no data); municipios and Puerto Rico pool their barrios. The outlines are the Census Bureau's generalized ones, so a coastal barrio's water
    includes a strip of sea.
  - The image: each cell's most common class in the latest year, one cell per pixel, in Web Mercator like the heat image (surface_image.py); Mona, Monito
    and Desecheo are left out of the image (not of the figures), as in the heat and slope images.
  - Checks that stop the build: each year, Puerto Rico's trees between 40% and 80% of the land and built area between 6% and 30%; San Juan and Cataño more
    than 35% built; Maricao and Las Marias more than 70% trees; clouds under 2% of the points; the points counted cover 97% to 112% of the barrios' Census
    land and water area; Puerto Rico's built share changes by less than 3 points from one year to the next.
No personal data: the files hold shares by area and an image of the ground.
"""

import json
import math
import sys
from datetime import date
from pathlib import Path

import heat
import housing_series as hs
import raster
import surface_image
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "landcover"
OUT = hs.OUT
OUT_SERIES = OUT / "landcover_series.json"
OUT_BARRIO = OUT / "landcover_barrio.json"
OUT_SURFACE = OUT / "landcover_surface.json"
OUT_SURFACE_PNG = OUT / "landcover_surface.png"
log = hs.log

STAC = "https://api.impactobservatory.com/stac-aws/collections/io-10m-annual-lulc/items"
FILE = "https://io-10m-annual-lulc.s3.us-west-2.amazonaws.com/{zone}_{year}.tif"
VERSION = "v02"                       # the release: version 2 (July 2023, 2017 onward; a new year each January)
YEARS = list(range(2017, 2025))       # the years of version 2 published on 2026-12-14
ZONES = {"19Q": 32619, "20Q": 32620}
SPLIT_LON = -66.0                     # the boundary of UTM zones 19 and 20
SUB = (-25.0, -15.0, -5.0, 5.0, 15.0, 25.0)   # the 10 m pixel centers inside a 60 m cell, from its center
CHUNK = 250_000                       # cells read at a time
# the map's classes (its values), in the order they are stored; 0 is no data
CODES = [1, 2, 4, 5, 7, 8, 9, 10, 11]
WATER, CLOUDS, SNOW = 1, 10, 9
# colors told apart under normal vision and the three dichromacies (colour_vision.py, CIEDE2000 at least 7.3; tests/test_landcover.py); crops orange, not yellow
LAND = [("trees", 2, "Trees", "Árboles", "#47560F"),
        ("range", 11, "Rangeland (grass and shrubs)", "Pastos y matorrales", "#C2D85E"),
        ("crops", 5, "Crops", "Cultivos", "#E08A00"),
        ("built", 7, "Built area", "Área construida", "#5C5F5F"),
        ("bare", 8, "Bare ground", "Suelo desnudo", "#C9A05A"),
        ("flooded", 4, "Flooded vegetation", "Vegetación inundada", "#3E9C8F")]
WATER_ROW = ("water", 1, "Water", "Agua", "#5FAFDA")
SURFACE_MIN_LON = heat.SURFACE_MIN_LON if hasattr(heat, "SURFACE_MIN_LON") else -67.35
SAN_JUAN, CATANO, MARICAO, LAS_MARIAS = "72127", "72033", "72093", "72083"
PR_TREES, PR_BUILT = (40.0, 80.0), (6.0, 30.0)
CITY_BUILT_MIN, HILL_TREES_MIN = 35.0, 70.0
CLOUDS_MAX = 0.02
COVER = (0.97, 1.12)
STEP_MAX = 3.0                        # points of Puerto Rico's built share from one year to the next


def stac_files():
    """{(zone, year): url} from Impact Observatory's STAC catalog for Puerto Rico's box; the build stops when a year of YEARS is missing."""
    import requests
    r = requests.get(STAC, params={"bbox": "-68.0,17.8,-65.2,18.6", "limit": 100}, headers=raster.UA, timeout=60)
    r.raise_for_status()
    out = {}
    for f in r.json().get("features", []):
        zone, year = f["id"].split("-")
        href = next(a["href"] for a in f["assets"].values() if a["href"].endswith(".tif"))
        out[(zone, int(year))] = href
    missing = [(z, y) for z in ZONES for y in YEARS if (z, y) not in out]
    if missing:
        raise SystemExit(f"landcover: the STAC catalog lists no map for {missing}")
    newer = sorted({y for _, y in out} - set(YEARS))
    if newer:
        log(f"  the catalog has years not built here: {newer} (add them to YEARS after reading the release notes)")
    return out


def sub_points(X, Y):
    """The 36 10 m pixel centers of each cell: (x, y) arrays of shape (n, 36) in the grid's projection."""
    import numpy as np
    dx, dy = np.meshgrid(SUB, SUB[::-1])
    return X[:, None] + dx.ravel()[None, :], Y[:, None] + dy.ravel()[None, :]


def year_counts(year, X, Y, lon, urls, offline=False):
    """Per cell, the number of its 36 points in each class of CODES (uint8, shape (n, 9)) for a year. Kept in cache/landcover/counts_<version>_<year>.npz with the
    grid it was made on."""
    import numpy as np
    gid = heat.grid_id(len(X), *GRID[1:])
    f = CACHE / f"counts_{VERSION}_{year}.npz"
    if f.exists():
        z = np.load(f, allow_pickle=False)
        if json.loads(str(z["grid"])) == gid:
            return z["counts"]
        log(f"  {f.name} was made on another grid: reading the map again")
    if offline:
        raise SystemExit(f"landcover: no counts for {year} in the cache ({f}); run python landcover.py")
    out = np.zeros((len(X), len(CODES)), dtype=np.uint8)
    for zone, epsg in ZONES.items():
        cog = raster.COG(urls[(zone, year)], cache=CACHE / "tiles", epsg=epsg)
        a, _, c, _, e, f0 = cog.level_transform(0)
        sel = np.flatnonzero(lon < SPLIT_LON) if zone == "19Q" else np.flatnonzero(lon >= SPLIT_LON)
        for k0 in range(0, len(sel), CHUNK):
            ix = sel[k0:k0 + CHUNK]
            px, py = sub_points(X[ix], Y[ix])
            if epsg != heat.EPSG:
                qx, qy = raster.transform_points(px.ravel(), py.ravel(), heat.EPSG, epsg)
                px, py = np.asarray(qx).reshape(px.shape), np.asarray(qy).reshape(py.shape)
            cols = np.floor((px - c) / a).astype(np.int64).ravel()
            rows = np.floor((py - f0) / e).astype(np.int64).ravel()
            v, _ = cog.values_at(cols, rows)
            v = v.reshape(len(ix), len(SUB) ** 2)
            for j, code in enumerate(CODES):
                out[ix, j] = (v == code).sum(axis=1)
            log(f"    {year} {zone}: {min(k0 + CHUNK, len(sel)):,} of {len(sel):,} cells")
        log(f"  {year} {zone}: {len(sel):,} cells")
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_name(f.stem + ".part.npz")
    np.savez_compressed(tmp, counts=out, grid=json.dumps(gid))
    tmp.replace(f)
    return out


def one_year(year):
    """Count one year into the cache and stop (python landcover.py --year 2019): several years can be read at once, each in its own process."""
    import numpy as np
    import conditions
    global GRID
    lab, X, Y, shape, gtr, _ = heat.grid(conditions.Barrios())
    GRID = (lab, shape, gtr)
    lon = np.asarray(raster.transform_points(X, Y, heat.EPSG, 4326)[0])
    year_counts(year, X, Y, lon, stac_files())
    return 0


GRID = None   # (lab, shape, gtr), set by compute


def compute(offline=False):
    import numpy as np
    import conditions
    global GRID
    B = conditions.Barrios()
    nb = len(B.ids)
    lab, X, Y, shape, gtr, labgrid = heat.grid(B)
    GRID = (lab, shape, gtr)
    lon, _ = raster.transform_points(X, Y, heat.EPSG, 4326)
    lon = np.asarray(lon)
    urls = {(z, y): FILE.format(zone=z, year=y) for z in ZONES for y in YEARS} if offline else stac_files()
    log(f"  {len(lab):,} cells of {heat.RES:.0f} m in {nb} barrios; {(lon < SPLIT_LON).sum():,} in zone 19, {(lon >= SPLIT_LON).sum():,} in zone 20")
    col = {code: j for j, code in enumerate(CODES)}
    mid = np.array([B.mids.index(B.ids[i][:5]) for i in range(nb)])
    area_km2 = sum(B.unit[b]["km2"] for b in B.ids)          # the crosswalk's km2: Census land area of the barrios
    rows_b, rows_m, rows_pr, notes_y = {}, {}, {}, {}
    latest = None
    for y in YEARS:
        cnt = year_counts(y, X, Y, lon, urls, offline)
        acc = np.zeros((nb, len(CODES)), dtype=np.float64)
        np.add.at(acc, lab, cnt.astype(np.float64))
        macc = np.zeros((len(B.mids), len(CODES)))
        np.add.at(macc, mid, acc)
        isl = acc.sum(axis=0)

        def row(v):
            seen = v.sum() - v[col[CLOUDS]]
            land = seen - v[col[WATER]] - v[col[SNOW]]
            if seen <= 0 or land <= 0:
                return None
            r = {k: round(float(v[col[code]] / land * 100), 1) for k, code, *_ in LAND}
            r["water"] = round(float(v[col[WATER]] / seen * 100), 1)
            return r
        rows_b[y] = [row(acc[i]) for i in range(nb)]
        rows_m[y] = [row(macc[j]) for j in range(len(B.mids))]
        rows_pr[y] = row(isl)
        pts = float(isl.sum())
        notes_y[str(y)] = {"points": int(pts), "clouds_share": round(float(isl[col[CLOUDS]]) / max(pts, 1), 5),
                           "no_data_points": int(len(lab) * len(SUB) ** 2 - pts), "cover_of_area": round(pts * 1e-4 / area_km2, 4)}
        if y == YEARS[-1]:
            latest = cnt
    name = lambda m: B.names[B.mids.index(m)]
    mi = {m: j for j, m in enumerate(B.mids)}
    bad = []
    for y in YEARS:
        p, n = rows_pr[y], notes_y[str(y)]
        if not PR_TREES[0] <= p["trees"] <= PR_TREES[1]:
            bad.append(f"{y}: Puerto Rico's trees {p['trees']}% of the land (expected {PR_TREES[0]} to {PR_TREES[1]})")
        if not PR_BUILT[0] <= p["built"] <= PR_BUILT[1]:
            bad.append(f"{y}: Puerto Rico's built area {p['built']}% of the land (expected {PR_BUILT[0]} to {PR_BUILT[1]})")
        for m in (SAN_JUAN, CATANO):
            if not rows_m[y][mi[m]]["built"] > CITY_BUILT_MIN:
                bad.append(f"{y}: {name(m)} {rows_m[y][mi[m]]['built']}% built (expected more than {CITY_BUILT_MIN})")
        for m in (MARICAO, LAS_MARIAS):
            if not rows_m[y][mi[m]]["trees"] > HILL_TREES_MIN:
                bad.append(f"{y}: {name(m)} {rows_m[y][mi[m]]['trees']}% trees (expected more than {HILL_TREES_MIN})")
        if n["clouds_share"] > CLOUDS_MAX:
            bad.append(f"{y}: clouds on {n['clouds_share']:.1%} of the points (expected under {CLOUDS_MAX:.0%})")
        if not COVER[0] <= n["cover_of_area"] <= COVER[1]:
            bad.append(f"{y}: the points cover {n['cover_of_area']:.1%} of the barrios' area (expected {COVER[0]:.0%} to {COVER[1]:.0%})")
    for y0, y1 in zip(YEARS, YEARS[1:]):
        d = abs(rows_pr[y1]["built"] - rows_pr[y0]["built"])
        if d >= STEP_MAX:
            bad.append(f"Puerto Rico's built share moves {d:.1f} points from {y0} to {y1} (expected under {STEP_MAX})")
    for y in YEARS:
        p = rows_pr[y]
        log(f"  {y}: " + ", ".join(f"{k} {p[k]}%" for k, *_ in LAND) + f"; water {p['water']}% of the area; cover {notes_y[str(y)]['cover_of_area']:.2%}, "
            f"clouds {notes_y[str(y)]['clouds_share']:.3%}; San Juan built {rows_m[y][mi[SAN_JUAN]]['built']}%, Maricao trees {rows_m[y][mi[MARICAO]]['trees']}%")
    if bad:
        raise SystemExit("landcover: the figures fail their checks:\n  " + "\n  ".join(bad))

    G = "Environment · Land cover (Impact Observatory)"
    REF = (f"Impact Observatory, Microsoft and Esri, 10m Annual Land Use Land Cover (9-class), version 2, {YEARS[0]}-{YEARS[-1]}, from Sentinel-2; each 60 m "
           "cell's 36 pixels counted by class, by barrio; municipios and Puerto Rico pool their barrios")
    WHAT = ("Each year's map is a model's reading of a year of Sentinel-2 images, 10 m by 10 m, in nine classes. It is a land cover map, not a survey: Impact "
            "Observatory states an average accuracy above 75%, and a pixel can change class from one year to the next without a change on the ground, so "
            "small changes between years are within the model's noise. A barrio's share counts the pixels of the 60 m cells whose center is in it.")
    DEFS = {"trees": "Trees: any significant clustering of tall, dense vegetation, typically with a closed or dense canopy, including forests, orchards and "
                     "plantations.",
            "range": "Rangeland: open areas covered in grasses or shrubs with little or no taller vegetation, including pastures and scrub.",
            "crops": "Crops: cereals, grasses and other crops planted by people, not at tree height.",
            "built": "Built area: buildings, roads, parking lots and other paved or human-made surfaces, including large homogeneous ones.",
            "bare": "Bare ground: rock or soil with very sparse or no vegetation for the whole year, such as beaches, quarries and dry riverbeds.",
            "flooded": "Flooded vegetation: vegetation in water for much of the year, such as mangroves and herbaceous wetlands.",
            "water": "Water: areas where water is present through most of the year, such as lagoons, reservoirs, rivers and the sea inside the outlines."}

    def var(key, label, definition, field, of):
        return {"key": key, "group": G, "label": label, "unit": "%", "d": 1, "type": "rate", "sources": ["io_lulc", "census_tiger"], "ref": REF,
                "definition": f"{definition} The share of the area's {of}. {WHAT}", "family": "landcover", "counted": False, "barrioFile": OUT_BARRIO.name,
                "years": {str(y): [None if r is None else r[field] for r in rows_m[y]] + [rows_pr[y][field]] for y in YEARS}}
    vs = [var(f"lc_{k}_pct", f"{en} (% of the land)", DEFS[k], k, "land (water, clouds and no data left out)") for k, _, en, *_ in LAND]
    vs.append(var("lc_water_pct", "Water (% of the area)", DEFS["water"], "water", "area (clouds and no data left out)"))
    fields = [k for k, *_ in LAND] + ["water"]
    none = sorted({B.ids[i] for y in YEARS for i in range(nb) if rows_b[y][i] is None})
    barrio = {"level": "barrio", "years": YEARS, "geo": {"ids": B.ids},
              "vars": [{"key": f"lc_{k}_pct", **({"noValueWhy": [{"why": "No land in the land cover map", "ids": none}]} if none else {}),
                        "years": {str(y): [None if r is None else r[k] for r in rows_b[y]] for y in YEARS}} for k in fields],
              "notes": {"areas": nb, "source": "landcover.py; the municipio values and the method are in landcover_series.json"}}
    notes = {"version": VERSION, "years": YEARS, "files": {f"{z}_{y}": FILE.format(zone=z, year=y) for z in ZONES for y in YEARS},
             "grid": heat.grid_id(len(lab), shape, gtr), "points_per_cell": len(SUB) ** 2, "by_year": notes_y,
             "classes": {k: {"code": code, "en": en, "es": es, "color": c} for k, code, en, es, c in LAND + [WATER_ROW]},
             "checks": {"pr": {str(y): rows_pr[y] for y in YEARS}, "san_juan_built": {str(y): rows_m[y][mi[SAN_JUAN]]["built"] for y in YEARS},
                        "maricao_trees": {str(y): rows_m[y][mi[MARICAO]]["trees"] for y in YEARS}},
             "no_value": {"barrios": none}}
    SOURCES = {"io_lulc": {"name": "Impact Observatory, Microsoft and Esri — 10m Annual Land Use Land Cover (9-class), version 2",
                           "url": "https://registry.opendata.aws/io-lulc/", "license": "CC BY 4.0",
                           "note": "Credit: Impact Observatory, Microsoft and Esri. Read from the Registry of Open Data on AWS (no account)."},
               "census_tiger": {"name": "US Census Bureau — 2020 barrio outlines (TIGER/Line)",
                                "url": "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html",
                                "license": "US Government work (no US copyright)", "note": "Barrio outlines from the observatory's crosswalk."}}
    series = {"as_of": str(YEARS[-1]), "years": YEARS, "geo": {"ids": B.mids + ["72"], "names": B.names + ["Puerto Rico"]}, "vars": vs, "sources": SOURCES,
              "notes": notes}
    surface = surface_png(latest, X, Y, REF)
    return series, barrio, surface


def surface_png(cnt, X, Y, ref):
    """Each cell's most common class (water included; clouds and no data left out) as an indexed Web Mercator PNG, one cell per pixel, with its corners and
    classes."""
    import numpy as np
    rows_ = LAND + [WATER_ROW]
    pick = np.array([CODES.index(code) for _, code, *_ in rows_])
    sub = cnt[:, pick].astype(np.int16)
    best = sub.argmax(axis=1)                                   # ties: the first class in LAND order, then water
    val = np.where(sub.max(axis=1) > 0, best + 1, 0).astype(np.float32)
    val[val == 0] = np.nan
    lon, lat = raster.transform_points(X, Y, heat.EPSG, 4326)
    lon, lat = np.asarray(lon), np.asarray(lat)
    keep = np.isfinite(val) & (lon >= SURFACE_MIN_LON)
    pad = 0.01
    w, e = float(lon[keep].min()) - pad, float(lon[keep].max()) + pad
    s, n = float(lat[keep].min()) - pad, float(lat[keep].max()) + pad
    (mx0, mx1), (my0, my1) = raster.transform_points([w, e], [s, n], 4326, 3857)
    res = heat.RES
    px = res / math.cos(math.radians((s + n) / 2))
    W, H = int(math.ceil((mx1 - mx0) / px)), int(math.ceil((my1 - my0) / px))
    if W > surface_image.MAX_PX:
        px = (mx1 - mx0) / surface_image.MAX_PX; W, H = surface_image.MAX_PX, int(math.ceil((my1 - my0) / px))
    c = np.rint((X - X.min()) / res).astype(np.int64); r = np.rint((Y.max() - Y) / res).astype(np.int64)
    full = np.zeros((int(r.max()) + 1, int(c.max()) + 1), dtype=np.uint8)
    full[r[keep], c[keep]] = val[keep].astype(np.uint8)
    cols, rws = np.meshgrid(np.arange(W), np.arange(H))
    gx, gy = raster.transform_points(mx0 + (cols.ravel() + 0.5) * px, my1 - (rws.ravel() + 0.5) * px, 3857, heat.EPSG)
    ci = np.floor((np.asarray(gx) - (X.min() - res / 2)) / res).astype(np.int64); ri = np.floor(((Y.max() + res / 2) - np.asarray(gy)) / res).astype(np.int64)
    ok = (ci >= 0) & (ci < full.shape[1]) & (ri >= 0) & (ri < full.shape[0])
    idx = np.zeros(ci.shape, dtype=np.uint8); idx[ok] = full[ri[ok], ci[ok]]
    idx = idx.reshape(H, W)
    palette = [surface_image._rgb(cl) for *_, cl in rows_]
    png = surface_image.png_indexed(idx, palette)
    (cw, ce), (cs, cn) = raster.transform_points([mx0, mx0 + W * px], [my1 - H * px, my1], 3857, 4326)
    shares = np.bincount(idx.ravel(), minlength=len(rows_) + 1)[1:]
    meta = {"what": f"Land cover in {YEARS[-1]}: the most common class of the 10 m pixels of each 60 m cell (Impact Observatory, Microsoft and Esri)",
            "image": OUT_SURFACE_PNG.name, "year": YEARS[-1], "version": VERSION,
            "bounds": [round(cw, 6), round(cs, 6), round(ce, 6), round(cn, 6)], "size": [W, H],
            "pixel_m": round(px * math.cos(math.radians((s + n) / 2)), 1),
            "classes": [{"index": i + 1, "key": k, "code": code, "en": en, "es": es, "color": cl, "pixels": int(shares[i])} for i, (k, code, en, es, cl) in enumerate(rows_)],
            "cells_drawn": int((idx > 0).sum()), "left_out_west_of": SURFACE_MIN_LON, "source": ref}
    log(f"  surface: {W} x {H} px of {meta['pixel_m']} m, {len(png) / 1024:.0f} KB")
    return {"png": png, "meta": meta}


def build(check=False):
    series, barrio, surface = compute(offline=check)
    status = 0
    for path, d in ((OUT_SERIES, series), (OUT_BARRIO, barrio), (OUT_SURFACE, surface["meta"])):
        if check:
            old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
            if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}:
                print(f"{path.name} is not what the cache gives: run python landcover.py")
                status = 1
            else:
                print(f"{path.name} matches the cache")
            continue
        path.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        log(f"wrote {path.name}: {path.stat().st_size / 1024:.1f} KB")
    if check:
        same = OUT_SURFACE_PNG.exists() and OUT_SURFACE_PNG.read_bytes() == surface["png"]
        print(f"{OUT_SURFACE_PNG.name} {'matches the cache' if same else 'is not what the cache gives: run python landcover.py'}")
        status = status or (0 if same else 1)
    else:
        OUT_SURFACE_PNG.write_bytes(surface["png"])
        log(f"wrote {OUT_SURFACE_PNG.name}: {len(surface['png']) / 1024:.0f} KB")
    return status


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--year" in sys.argv:
        raise SystemExit(one_year(int(sys.argv[sys.argv.index("--year") + 1])))
    raise SystemExit(build("--check" in sys.argv))
