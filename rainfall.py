"""Rainfall by municipio, every year since 1981: the CHIRPS version 3 estimates of the Climate Hazards Center, UC Santa Barbara (docs/rainfall.md).

    python rainfall.py             # build site/data/rainfall_series.json from the cache (downloads only what is missing, about 4 MB a year)
    python rainfall.py --refresh   # download again, and look for the year after LAST
    python rainfall.py --check     # rebuild and exit 1 when the published file is not what the cache gives (nothing written)
    python rainfall.py --gauges    # compare the cells with NOAA's rain gauges and print the tables of docs/rainfall.md (27 MB more; nothing written)

Source, no key: data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/latam/tifs/, one GeoTIFF a year with the total in mm of each cell of 0.05 degrees (about 5.5 km). It is
the global file cut to Latin America: over Puerto Rico the two are equal (checked for 1981 and 2025). CHIRPS joins satellite estimates with rain gauges. They are
estimates, not measurements.

A municipio's figure is the mean of the cells its land touches, each weighted by the land of the municipio in it. Puerto Rico's figure does the same with all the
land. Mona, Monito and Desecheo (no residents, 70 km from the city of Mayagüez, about 1,100 mm a year) are left out: with them Mayagüez would read 1,870 mm and not 2,190.
Barrios are not published: most are smaller than a cell.
"""
import collections
import csv
import gzip
import json
import statistics
import sys

import numpy as np

import muni_series as ms
import raster

CACHE = ms.ROOT / "cache" / "rainfall"
OUT = "rainfall_series.json"
FIRST, LAST = 1981, 2025
NORMAL = range(1991, 2021)
URL = "https://data.chc.ucsb.edu/products/CHIRPS/v3.0/annual/latam/tifs/chirps-v3.0.{y}.tif"
BOX = (-67.35, 17.8, -65.15, 18.6)   # west, south, east, north: from Rincón to Culebra; Mona and Desecheo are west of it
WEST = -67.3                         # land west of here is Mona, Monito or Desecheo
G = "Environment · Rainfall (estimate)"
SRC = "chirps"

GHCN = "https://www.ncei.noaa.gov/pub/data/ghcn/daily/"
FULL_YEAR, MIN_YEARS = 360, 5        # a gauge's year counts with 360 daily readings; a gauge counts in the summary with 5 such years
SUMMIT, SUMMIT_YEAR = "RQC00666992", 350   # Pico del Este, on top of El Yunque, has no year of 360 readings: the page gives it apart, with years of 350
SHOWN = {"North coast": ("RQW00011641", "RQC00665807", "RQC00666361"), "West": ("RQC00662801", "RQC00665911"), "Southwest": ("RQC00665097", "RQC00663532", "RQC00668955"),
         "South coast": ("RQC00667292", "RQC00662723", "RQC00664193"), "Mountains": ("RQC00660061", "RQC00669432", "RQC00664867", "RQC00660158"),
         "East": ("RQC00665064", "RQC00663657", "RQW00011630"), "El Yunque": ("RQC00666805", "RQC00668144"), "Culebra": ("RQC00666343",)}


# ── the zonal mean ──

def weights(shapes, transform, size):
    """{id: array of the grid's size} with the land of each shape in each cell, in proportion to its true area (degrees times the cosine of the latitude)."""
    import shapely
    a, _, c, _, e, f = transform
    rows, cols = size
    x, y = c + a * np.arange(cols + 1), f + e * np.arange(rows + 1)
    cells = shapely.box(*(v.ravel() for v in (*np.meshgrid(x[:-1], y[1:]), *np.meshgrid(x[1:], y[:-1]))))
    scale = np.cos(np.radians((y[:-1] + y[1:]) / 2))[:, None]
    return {k: shapely.area(shapely.intersection(cells, s)).reshape(size) * scale for k, s in shapes.items()}


def mean(values, weight):
    """The weighted mean of the cells with a value (the source writes -9999 over the sea); None when no cell has one."""
    ok = (values >= 0) & (weight > 0)
    return float((values[ok] * weight[ok]).sum() / weight[ok].sum()) if ok.any() else None


def land():
    """{geoid: the municipio's land}, without the islands west of the main one."""
    import shapely
    from shapely.geometry import shape
    fc = json.loads((ms.DATA / "municipios.geojson").read_text(encoding="utf-8"))
    keep = shapely.box(WEST, 17, -65, 19)
    return {f["properties"]["GEOID"]: shapely.intersection(shapely.make_valid(shape(f["geometry"])), keep) for f in fc["features"]}


# ── the file ──

def path(y):
    return CACHE / f"latam-{y}.tif"


def years(refresh):
    for y in range(FIRST, LAST + 1):
        ms.download(URL.format(y=y), path(y), refresh)
    if refresh:
        import requests
        if requests.head(URL.format(y=LAST + 1), headers=ms.UA, timeout=60, allow_redirects=True).status_code == 200:
            print(f"  {LAST + 1} is published: raise LAST and run again")


def grids():
    out = {y: raster.strip_window(path(y), BOX) for y in range(FIRST, LAST + 1)}
    if len({(a.shape, t) for a, t in out.values()}) != 1:
        raise SystemExit("rainfall: the years do not share one grid")
    return {y: a.astype(float) for y, (a, _) in out.items()}, out[LAST][1]


def documents():
    names, ids = ms.places()
    grid, t = grids()
    w = weights(land(), t, grid[LAST].shape)
    if set(w) != set(ids):
        raise SystemExit(f"rainfall: {len(w)} municipios (78 expected)")
    w[ms.PR] = sum(w.values())
    mm = {y: {g: mean(a, w[g]) for g in w} for y, a in grid.items()}
    if any(v is None for by in mm.values() for v in by.values()):
        raise SystemExit("rainfall: a municipio has no cell with a value")
    avg = {g: statistics.fmean(mm[y][g] for y in NORMAL) for g in w}
    cell = abs(t[0] * t[4]) * np.cos(np.radians(18.2))
    size = {g: round(float(v.sum() / cell), 1) for g, v in w.items()}
    few = {n: size[g] for g, n in zip(ids, names) if size[g] < 2}
    common = {"group": G, "sources": [SRC], "ref": f"Climate Hazards Center, UC Santa Barbara, CHIRPS version 3, yearly totals {FIRST}-{LAST}"}
    est = "An estimate from satellites and rain gauges on cells of about 5.5 km, not a measurement: a municipio's figure is the average over its land, and one spot in it can get much more or much less."
    old = "Do not use it to say whether rain has gone up or down since 1981: the estimates read about 9% more than the rain gauges in 1981-1985 and about the same in 2021-2025."
    listed = lambda rows: ", ".join(rows[:-1]) + " and " + rows[-1]
    tiny = f"The figures of {listed([f'{n} ({c} of a cell)' if c < 1 else n for n, c in few.items()])} rest on fewer than two cells of about 5.5 km: read them as the rain of the area around them."
    common |= {"est_by": "Climate Hazards Center", "few": {g: size[g] for g in ids if size[g] < 2}, "caution": tiny}
    yearly = {**common, "trend_note": old, "against": {"mm": "rain_mm", "pct": "rain_pct", "avg": "rain_avg_mm", "period": f"{NORMAL[0]}-{NORMAL[-1]}"}}   # against: the chat compares each year with the average, never one year with another
    vs = [{"key": "rain_mm", "label": "Rainfall in the year (estimate, mm)", "unit": "mm", "d": 0, "type": "ratio", **yearly,
           "definition": f"The rain that fell in the year, on average over the municipio's land, in millimeters (25.4 mm are one inch). {est}",
           "years": ms.series(ids, {y: {g: round(v) for g, v in by.items()} for y, by in mm.items()})},
          {"key": "rain_pct", "label": "Rainfall in the year (estimate, % of the 1991-2020 average)", "unit": "%", "d": 0, "type": "rate", **yearly,
           "definition": f"The rain of the year as a percent of the same place's average for 1991-2020. 100 is an average year, less than 100 a drier one and more than 100 a wetter one. {est}",
           "years": ms.series(ids, {y: {g: round(100 * v / avg[g]) for g, v in by.items()} for y, by in mm.items()})},
          {"key": "rain_avg_mm", "label": "Average yearly rainfall, 1991-2020 (estimate, mm)", "unit": "mm", "d": 0, "type": "ratio", **common,
           "definition": f"The average of the 30 yearly totals from 1991 to 2020, in millimeters. {est}",
           "years": ms.series(ids, {NORMAL[-1]: {g: round(v) for g, v in avg.items()}})}]
    return {"as_of": str(LAST), "years": list(range(FIRST, LAST + 1)), "geo": {"ids": [*ids, ms.PR], "names": [*names, "Puerto Rico"]}, "vars": vs,
            "sources": {SRC: {"name": "Climate Hazards Center, UC Santa Barbara, CHIRPS version 3", "url": "https://www.chc.ucsb.edu/data/chirps3",
                              "license": "Public domain (also CC BY 4.0); credit the Climate Hazards Center", "note": "DOI 10.15780/G2JQ0P. The observatory averages the cells over each municipio."}},
            "notes": {"few_cells": few, "few_cells_note": "Municipios with less land than two cells, with their size in cells: the figure rests on very few cells",
                      "islands": "Mona, Monito and Desecheo are not in Mayagüez's figure or in Puerto Rico's", "barrios": "Not published: most barrios are smaller than a cell",
                      "check": "docs/rainfall.md compares the cells with NOAA's rain gauges"}}


# ── the comparison with NOAA's gauges ──

def gauge_years(rows, need=FULL_YEAR):
    """{year: mm} of the years with `need` daily readings that passed NOAA's checks; rows are the lines of a station's file (tenths of a mm). A day with the
    measurement flag P ("missing presumed zero") was not read: it counts as missing."""
    n, total = collections.Counter(), collections.Counter()
    for r in rows:
        y = int(r[1][:4])
        if r[2] == "PRCP" and r[4] != "P" and not r[5] and FIRST <= y <= LAST:
            n[y] += 1
            total[y] += int(r[3])
    return {y: total[y] / 10 for y in sorted(n) if n[y] >= need}


def cell_of(lat, lon, t):
    """(row, column) of the cell over a gauge. The file's corner is a 32-bit number, a hair off 0.05 degrees; a gauge on the line between two cells takes the one to the
    south or east, as the grid of 0.05 says, and not the one the rounding would give."""
    return int((lat - t[5]) / t[4] + 1e-3), int((lon - t[2]) / t[0] + 1e-3)


def gauges(need=FULL_YEAR):
    """[(id, name, height in m, [(year, gauge, cell)])] of every gauge of Puerto Rico in NOAA's daily file with a full year since FIRST (need: the readings of a full year)."""
    ms.download(GHCN + "ghcnd-stations.txt", CACHE / "ghcn" / "stations.txt")
    ms.download(GHCN + "ghcnd-inventory.txt", CACHE / "ghcn" / "inventory.txt")
    where = {s[:11]: (float(s[12:20]), float(s[21:30]), float(s[31:37]), s[41:71].strip()) for s in (CACHE / "ghcn" / "stations.txt").read_text(encoding="utf-8").splitlines() if s.startswith("RQ")}
    grid, t = grids()
    out = []
    for s in (CACHE / "ghcn" / "inventory.txt").read_text(encoding="utf-8").splitlines():
        if not s.startswith("RQ") or s[31:35] != "PRCP" or int(s[41:45]) < FIRST + 9 or int(s[41:45]) - int(s[36:40]) < 8:
            continue
        lat, lon, high, name = where[s[:11]]
        r, c = cell_of(lat, lon, t)
        if lon < WEST or not (0 <= r < grid[LAST].shape[0] and 0 <= c < grid[LAST].shape[1]) or grid[LAST][r, c] < 0:
            continue
        f = ms.download(f"{GHCN}by_station/{s[:11]}.csv.gz", CACHE / "ghcn" / f"{s[:11]}.csv.gz")
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            y = gauge_years(csv.reader(fh), need)
        if y:
            out.append((s[:11], name, high, [(k, v, float(grid[k][r, c])) for k, v in y.items()]))
    return out


def compare():
    """Print the comparison as the tables of docs/rainfall.md."""
    every = {g[0]: g for g in gauges()}
    line = lambda p: (statistics.fmean(v[1] for v in p), statistics.fmean(v[2] for v in p), statistics.fmean(abs(v[2] / v[1] - 1) for v in p))
    print("| Area | NOAA gauge (height) | Full years | Gauge, mm a year | Cell, mm a year | Difference | Typical difference in one year |\n|---|---|---|---|---|---|---|")
    for area, some in SHOWN.items():
        for k in some:
            _, name, high, p = every[k]
            a, b, one = line(p)
            print(f"| {area} | {name.title()} ({high:.0f} m) | {len(p)}, {p[0][0]}-{p[-1][0]} | {a:,.0f} | {b:,.0f} | {100 * (b / a - 1):+.0f}% | {100 * one:.0f}% |")
    for title, since in (("all years", FIRST), ("2016 to 2025", 2016)):
        part = [[v for v in g[3] if v[0] >= since] for g in every.values()]
        part = [line(p) for p in part if len(p) >= MIN_YEARS]
        d = [b / a - 1 for a, b, _ in part]
        print(f"{title}: {len(d)} gauges with {MIN_YEARS} full years or more; median difference {100 * statistics.median(d):+.0f}%; within 10%: {sum(abs(x) <= .1 for x in d)}; within 20%: {sum(abs(x) <= .2 for x in d)}; "
              f"from {100 * min(d):+.0f}% to {100 * max(d):+.0f}%; typical difference in one year {100 * statistics.median(o for *_, o in part):.0f}%; correlation between places {statistics.correlation([a for a, *_ in part], [b for _, b, _ in part]):.2f}")
    top = next(g for g in gauges(SUMMIT_YEAR) if g[0] == SUMMIT)
    print(f"{top[1].title()} ({top[2]:.0f} m), years with {SUMMIT_YEAR} readings: {[v[0] for v in top[3]]}: gauge {line(top[3])[0]:,.0f}, cell {line(top[3])[1]:,.0f}, {100 * (line(top[3])[1] / line(top[3])[0] - 1):+.0f}%")
    print("| Years | Gauges with 3 full years or more | Median difference |\n|---|---|---|")
    for since in range(FIRST, LAST, 5):
        part = [[v for v in g[3] if since <= v[0] < since + 5] for g in every.values()]
        d = [b / a - 1 for a, b, _ in map(line, (p for p in part if len(p) >= 3))]
        print(f"| {since}-{since + 4} | {len(d)} | {100 * statistics.median(d):+.0f}% |")
    return 0


def build(refresh=False, check=False):
    if not check:
        years(refresh)
    doc = documents()
    v = {x["key"]: x["years"] for x in doc["vars"]}
    print(f"rainfall {LAST}: Puerto Rico {v['rain_mm'][str(LAST)][-1]:,} mm, {v['rain_pct'][str(LAST)][-1]}% of the average ({v['rain_avg_mm']['2020'][-1]:,} mm); few cells: {doc['notes']['few_cells']}")
    return ms.finish(OUT, doc, check)


if __name__ == "__main__":
    if "--gauges" in sys.argv:
        raise SystemExit(compare())
    ms.main(build)
