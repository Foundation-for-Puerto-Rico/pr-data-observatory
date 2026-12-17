"""Land cover for the PR Data Observatory, for the 901 barrios and the 78 municipios, every year from 2017: how much of the land is trees, rangeland (grass and
shrubs), crops, built area, bare ground and flooded vegetation, and how much of the area is water; and the latest year as an image on the 2D map. Step B of the
GeoAI sources plan (docs/geoai-sources-proposal-2026-11.md, HANDOFF decision 91; method in docs/land-cover.md).

    python landcover.py             # build site/data/landcover_series.json, landcover_barrio.json, landcover_surface.json and .png,
                                    # landcover_surface_change.json and .png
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
  - The change (landcover_change.py): the cells that hold one class through 2017-2019 and another through 2022-2024, by barrio and as a second image.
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
import landcover_change as change
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "landcover"
OUT = hs.OUT
OUT_SERIES = OUT / "landcover_series.json"
OUT_BARRIO = OUT / "landcover_barrio.json"
OUT_SURFACE = OUT / "landcover_surface.json"
OUT_SURFACE_PNG = OUT / "landcover_surface.png"
OUT_CHANGE = OUT / "landcover_surface_change.json"
OUT_CHANGE_PNG = OUT / "landcover_surface_change.png"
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
# the change layer draws small marks, not a full cover: on a dark base map or a satellite picture these two classes need a lighter color to be seen
ON_DARK = {"trees": "#6E8B3D", "built": "#E6E6E6"}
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
    latest, by_year = None, {}
    order = [col[code] for _, code, *_ in LAND + [WATER_ROW]]
    for y in YEARS:
        cnt = year_counts(y, X, Y, lon, urls, offline)
        by_year[y] = change.yearly_class(cnt, order)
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
    chg = change_figures(by_year, lab, nb, mid, len(B.mids), bad)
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
            "built": "Built area: buildings, roads, parking lots and other paved or human-made surfaces, including large homogeneous ones."
                     " The class takes in the yards and trees between homes: ESA WorldCover, a second 10 m map, reads 9% of Puerto Rico's land as built in 2021 where this "
                     "one reads 25% (landcover_check.py).",
            "bare": "Bare ground: rock or soil with very sparse or no vegetation for the whole year, such as beaches, quarries and dry riverbeds.",
            "flooded": "Flooded vegetation: vegetation in water for much of the year, such as mangroves and herbaceous wetlands.",
            "water": "Water: areas where water is present through most of the year, such as lagoons, reservoirs, rivers and the sea inside the outlines."}

    def var(key, label, definition, field, of):
        return {"key": key, "group": G, "label": label, "unit": "%", "d": 1, "type": "rate", "sources": ["io_lulc", "census_tiger"], "ref": REF,
                "definition": f"{definition} The share of the area's {of}. {WHAT}", "family": "landcover", "counted": False, "barrioFile": OUT_BARRIO.name,
                "years": {str(y): [None if r is None else r[field] for r in rows_m[y]] + [rows_pr[y][field]] for y in YEARS}}
    vs = [var(f"lc_{k}_pct", f"{en} (% of the land)", DEFS[k], k, "land (water, clouds and no data left out)") for k, _, en, *_ in LAND]
    vs.append(var("lc_water_pct", "Water (% of the area)", DEFS["water"], "water", "area (clouds and no data left out)"))
    vs += [{"key": k, "group": G, "label": label, "unit": "%", "d": 2, "type": "rate", "sources": ["io_lulc", "census_tiger"], "ref": REF,
            "definition": f"{what} {CHANGE_WHAT}", "family": "landcover", "counted": False, "barrioFile": OUT_BARRIO.name,
            "years": {str(change.LAST[-1]): chg["muni"][k] + [chg["pr"][k]]}} for k, label, what in CHANGE_VARS]
    fields = [k for k, *_ in LAND] + ["water"]
    none = sorted({B.ids[i] for y in YEARS for i in range(nb) if rows_b[y][i] is None})
    barrio = {"level": "barrio", "years": YEARS, "geo": {"ids": B.ids},
              "vars": [{"key": f"lc_{k}_pct", **({"noValueWhy": [{"why": "No land in the land cover map", "ids": none}]} if none else {}),
                        "years": {str(y): [None if r is None else r[k] for r in rows_b[y]] for y in YEARS}} for k in fields]
              + [{"key": k, "years": {str(change.LAST[-1]): chg["barrio"][k]}} for k, *_ in CHANGE_VARS],
              "notes": {"areas": nb, "source": "landcover.py; the municipio values and the method are in landcover_series.json"}}
    notes = {"version": VERSION, "years": YEARS, "files": {f"{z}_{y}": FILE.format(zone=z, year=y) for z in ZONES for y in YEARS},
             "grid": heat.grid_id(len(lab), shape, gtr), "points_per_cell": len(SUB) ** 2, "by_year": notes_y,
             "classes": {k: {"code": code, "en": en, "es": es, "color": c} for k, code, en, es, c in LAND + [WATER_ROW]},
             "checks": {"pr": {str(y): rows_pr[y] for y in YEARS}, "san_juan_built": {str(y): rows_m[y][mi[SAN_JUAN]]["built"] for y in YEARS},
                        "maricao_trees": {str(y): rows_m[y][mi[MARICAO]]["trees"] for y in YEARS}},
             "no_value": {"barrios": none}, "change": chg["notes"]}
    SOURCES = {"io_lulc": {"name": "Impact Observatory, Microsoft and Esri — 10m Annual Land Use Land Cover (9-class), version 2",
                           "url": "https://registry.opendata.aws/io-lulc/", "license": "CC BY 4.0",
                           "note": "Credit: Impact Observatory, Microsoft and Esri. Read from the Registry of Open Data on AWS (no account)."},
               "census_tiger": {"name": "US Census Bureau — 2020 barrio outlines (TIGER/Line)",
                                "url": "https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html",
                                "license": "US Government work (no US copyright)", "note": "Barrio outlines from the observatory's crosswalk."}}
    series = {"as_of": str(YEARS[-1]), "years": YEARS, "geo": {"ids": B.mids + ["72"], "names": B.names + ["Puerto Rico"]}, "vars": vs, "sources": SOURCES,
              "notes": notes}
    surface = surface_png(latest, X, Y, REF)
    return series, barrio, surface, change_png(chg, X, Y, REF)


_P0, _P1 = (f"{p[0]}-{p[-1]}" for p in (change.FIRST, change.LAST))
CHANGE_VARS = [("lcc_changed_pct", f"Land that changed cover class, {_P0} to {_P1} (% of the land)", "Land whose cover class changed."),
               ("lcc_to_built_pct", f"Land that became built area, {_P0} to {_P1} (% of the land)", "Land that was another class and became built area: buildings, roads and "
                "other paved or human-made surfaces, with the yards and trees between homes. It is not a count of new construction: of the land that went from trees to "
                "built area, 47% of the cells hold a building today, about the same as of the land that went from built area to trees (42%)."),
               ("lcc_to_trees_pct", f"Land that became trees, {_P0} to {_P1} (% of the land)", "Land that was another class and became trees."),
               ("lcc_from_trees_pct", f"Land that stopped being trees, {_P0} to {_P1} (% of the land)", "Land that was trees and became another class.")]
CHANGE_WHAT = (f"The share of the area's 60 m cells, cells that are water in both periods left out. A cell counts as changed when its most common class is the same in "
               f"every year of {_P0}, the same in every year of {_P1}, and the two differ; a cell that does not hold one class through a period is never counted. "
               "The maps are a model's reading of satellite images, right for about three pixels in four on average, so an error that lasts for years can still count "
               "as a change. The first period includes Hurricane Maria (September 2017) and the two years after it.")


def change_figures(by_year, lab, nb, mid, nm, bad):
    """The shares of land that changed, by barrio, municipio (pooled) and Puerto Rico, with the checks and the table of old class by new class."""
    import numpy as np
    a, b, ch = change.compare(by_year)
    keys = [k for k, *_ in LAND] + ["water"]
    W, T, C = keys.index("water"), keys.index("trees"), keys.index("built")
    land = ~((a == W) & (b == W))
    masks = {"lcc_changed_pct": ch, "lcc_to_built_pct": ch & (b == C), "lcc_to_trees_pct": ch & (b == T), "lcc_from_trees_pct": ch & (a == T)}
    base = np.bincount(lab[land], minlength=nb).astype(float)
    mbase = np.bincount(mid, weights=base, minlength=nm)
    share = lambda n, d: None if d <= 0 else round(float(n / d * 100), 2)
    out = {"barrio": {}, "muni": {}, "pr": {}}
    for k, m in masks.items():
        n = np.bincount(lab[m], minlength=nb).astype(float)
        out["barrio"][k] = [share(x, d) for x, d in zip(n, base)]
        out["muni"][k] = [share(x, d) for x, d in zip(np.bincount(mid, weights=n, minlength=nm), mbase)]
        out["pr"][k] = share(n.sum(), base.sum())
    table = np.zeros((len(keys), len(keys)), dtype=np.int64)
    np.add.at(table, (a[ch], b[ch]), 1)
    placebo = int(change.compare(by_year, *change.PLACEBO)[2].sum())
    straight = float((by_year[change.FIRST[0]] != by_year[change.LAST[-1]]).mean() * 100)
    unsettled = float(((a < 0) | (b < 0)).mean() * 100)
    out["notes"] = {"first": list(change.FIRST), "last": list(change.LAST), "cell_ha": change.CELL_HA, "cells": int(len(lab)), "land_cells": int(land.sum()),
                    "changed_cells": int(ch.sum()), "changed_ha": round(ch.sum() * change.CELL_HA), "unsettled_pct": round(unsettled, 1),
                    "first_year_vs_last_year_pct": round(straight, 1), "alternating_years_ha": round(placebo * change.CELL_HA),
                    "from_to_ha": {keys[i]: {keys[j]: round(table[i, j] * change.CELL_HA) for j in range(len(keys)) if table[i, j]} for i in range(len(keys)) if table[i].any()}}
    n = out["notes"]
    log(f"  change {_P0} to {_P1}: {n['changed_ha']:,} ha, {out['pr']['lcc_changed_pct']}% of the land; unsettled {n['unsettled_pct']}% of the cells; alternating years "
        f"{n['alternating_years_ha']:,} ha; {change.FIRST[0]} against {change.LAST[-1]} {n['first_year_vs_last_year_pct']}%")
    if not change.CHANGED[0] <= out["pr"]["lcc_changed_pct"] <= change.CHANGED[1]:
        bad.append(f"{out['pr']['lcc_changed_pct']}% of Puerto Rico's land changed class (expected {change.CHANGED[0]} to {change.CHANGED[1]})")
    if placebo > change.PLACEBO_MAX * ch.sum():
        bad.append(f"alternating years find {placebo:,} changed cells against {int(ch.sum()):,} (expected under {change.PLACEBO_MAX:.0%})")
    if unsettled > change.UNSETTLED_MAX:
        bad.append(f"{unsettled:.1f}% of the cells hold no class through a period (expected under {change.UNSETTLED_MAX}%)")
    out["cells"] = (a, b, ch)
    return out


def change_png(chg, X, Y, ref):
    """The changed cells as an image like surface_png's: one color per pair of old and new class (change.pair_color), transparent where nothing changed."""
    import numpy as np
    rows_ = LAND + [WATER_ROW]
    a, b, ch = chg["cells"]
    pair = np.where(ch, a.astype(np.int16) * len(rows_) + b, -1)
    used = sorted(int(p) for p in np.unique(pair[ch]))
    val = np.zeros(len(X), dtype=np.uint8)
    for i, p in enumerate(used):
        val[pair == p] = i + 1
    pairs = [(rows_[p // len(rows_)], rows_[p % len(rows_)], p // len(rows_)) for p in used]
    colors = [change.pair_color(t[4], k) for _, t, k in pairs]
    png, idx, geo = class_png(val, X, Y, colors)
    px = np.bincount(idx.ravel(), minlength=len(pairs) + 1)[1:]
    ha = lambda m: round(int(m.sum()) * change.CELL_HA)
    meta = {"what": f"Cells of 60 m whose land cover class was one in {_P0} and another in {_P1} (Impact Observatory, Microsoft and Esri)", "image": OUT_CHANGE_PNG.name,
            "first": list(change.FIRST), "last": list(change.LAST), "version": VERSION, **geo,
            "classes": [{"key": k, "code": code, "en": en, "es": es, "color": cl, "color_dark": ON_DARK.get(k, cl), "became_ha": ha(ch & (b == i)), "was_ha": ha(ch & (a == i))}
                        for i, (k, code, en, es, cl) in enumerate(rows_)],
            "pairs": [{"index": i + 1, "from": f[0], "to": t[0], "color": c, "pixels": int(px[i])} for i, ((f, t, _), c) in enumerate(zip(pairs, colors))],
            "changed_ha": chg["notes"]["changed_ha"], "changed_pct": chg["pr"]["lcc_changed_pct"], "unsettled_pct": chg["notes"]["unsettled_pct"],
            "left_out_west_of": SURFACE_MIN_LON, "source": ref}
    log(f"  change image: {geo['size'][0]} x {geo['size'][1]} px, {len(pairs)} pairs of classes, {len(png) / 1024:.0f} KB")
    return {"png": png, "meta": meta}


def class_png(val, X, Y, colors):
    """The cells' values (0: none, 1..N: a color of `colors`) as an indexed Web Mercator PNG, one cell per pixel: (png, the pixels' values, its corners and size). Every
    image drawn from the same cells has the same corners and size, whatever cells have a value."""
    import numpy as np
    lon, lat = raster.transform_points(X, Y, heat.EPSG, 4326)
    lon, lat = np.asarray(lon), np.asarray(lat)
    keep = (lon >= SURFACE_MIN_LON)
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
    full[r[keep], c[keep]] = val[keep]
    cols, rws = np.meshgrid(np.arange(W), np.arange(H))
    gx, gy = raster.transform_points(mx0 + (cols.ravel() + 0.5) * px, my1 - (rws.ravel() + 0.5) * px, 3857, heat.EPSG)
    ci = np.floor((np.asarray(gx) - (X.min() - res / 2)) / res).astype(np.int64); ri = np.floor(((Y.max() + res / 2) - np.asarray(gy)) / res).astype(np.int64)
    ok = (ci >= 0) & (ci < full.shape[1]) & (ri >= 0) & (ri < full.shape[0])
    idx = np.zeros(ci.shape, dtype=np.uint8); idx[ok] = full[ri[ok], ci[ok]]
    idx = idx.reshape(H, W)
    png = surface_image.png_indexed(idx, [surface_image._rgb(cl) for cl in colors])
    (cw, ce), (cs, cn) = raster.transform_points([mx0, mx0 + W * px], [my1 - H * px, my1], 3857, 4326)
    return png, idx, {"bounds": [round(cw, 6), round(cs, 6), round(ce, 6), round(cn, 6)], "size": [W, H], "pixel_m": round(px * math.cos(math.radians((s + n) / 2)), 1)}


def surface_png(cnt, X, Y, ref):
    """Each cell's most common class (water included; clouds and no data left out) as an indexed Web Mercator PNG, one cell per pixel, with its corners and
    classes."""
    import numpy as np
    rows_ = LAND + [WATER_ROW]
    pick = np.array([CODES.index(code) for _, code, *_ in rows_])
    sub = cnt[:, pick].astype(np.int16)
    best = sub.argmax(axis=1)                                   # ties: the first class in LAND order, then water
    val = np.where(sub.max(axis=1) > 0, best + 1, 0).astype(np.uint8)
    png, idx, geo = class_png(val, X, Y, [cl for *_, cl in rows_])
    shares = np.bincount(idx.ravel(), minlength=len(rows_) + 1)[1:]
    meta = {"what": f"Land cover in {YEARS[-1]}: the most common class of the 10 m pixels of each 60 m cell (Impact Observatory, Microsoft and Esri)",
            "image": OUT_SURFACE_PNG.name, "year": YEARS[-1], "version": VERSION,
            **geo,
            "classes": [{"index": i + 1, "key": k, "code": code, "en": en, "es": es, "color": cl, "pixels": int(shares[i])} for i, (k, code, en, es, cl) in enumerate(rows_)],
            "cells_drawn": int((idx > 0).sum()), "left_out_west_of": SURFACE_MIN_LON, "source": ref}
    log(f"  surface: {geo['size'][0]} x {geo['size'][1]} px of {meta['pixel_m']} m, {len(png) / 1024:.0f} KB")
    return {"png": png, "meta": meta}


def build(check=False):
    series, barrio, surface, chg = compute(offline=check)
    status = 0
    for path, d in ((OUT_SERIES, series), (OUT_BARRIO, barrio), (OUT_SURFACE, surface["meta"]), (OUT_CHANGE, chg["meta"])):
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
    for path, png in ((OUT_SURFACE_PNG, surface["png"]), (OUT_CHANGE_PNG, chg["png"])):
        if check:
            same = path.exists() and path.read_bytes() == png
            print(f"{path.name} {'matches the cache' if same else 'is not what the cache gives: run python landcover.py'}")
            status = status or (0 if same else 1)
        else:
            path.write_bytes(png)
            log(f"wrote {path.name}: {len(png) / 1024:.0f} KB")
    return status


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--year" in sys.argv:
        raise SystemExit(one_year(int(sys.argv[sys.argv.index("--year") + 1])))
    raise SystemExit(build("--check" in sys.argv))
