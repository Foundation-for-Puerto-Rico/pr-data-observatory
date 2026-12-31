"""Sea level by year and scenario, and the land under water at each foot, for the Simulations page (site/simulations.html; docs/simulations.md, section 5).

    python sea_level_rise.py            # writes site/data/sea_level_rise.json and site/data/sea_level_rise.png
    python sea_level_rise.py --check    # builds again and compares with the published files
    python sea_level_rise.py --refresh  # asks NOAA for the projections again

Two sources of NOAA, and nothing modeled here:

- The heights. NOAA CO-OPS publishes the relative sea level projections of the 2022 interagency report for each tide gauge, by scenario and decade (central, low and
  high values, whole centimeters above 2005), and the offsets to change their baseline. We keep the two gauges of Puerto Rico with projections: San Juan and Magueyes Island.
- The water. The polygons that exposure.py counts residents with: each whole foot from 1 to 10 above mean higher high water (MHHW) of the 1983-2001 tidal epoch.

The projections start in 2005 and the maps are tied to an epoch centered in 1992. The report says that comparing the two "will require an adjustment", and NOAA publishes
its size for each gauge: 2 cm from 1992 to 2000 and 1 cm from 2000 to 2005. So a height over the maps' level is the projection plus 3 cm (`offset_cm`). The file keeps
NOAA's own numbers; js/sea_level_page.js and js/twin3d.js add the offset.

The picture is a longitude/latitude grid of 0.0005 degrees (about 55 m). A cell takes what NOAA's polygons say at its center, which keeps the area of each layer. The
color of a pixel is a code, not a color to look at: red = the first foot at which the cell is low-lying and not connected to the sea (0 never), green = the first foot
at which the sea reaches it (0 never), blue = 1 where NOAA's 0 ft map (the average high tide of 1983-2001) is already wet inside a municipio's outline.
"""
import argparse
import json
import math
from datetime import date
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import shape

import exposure
from surface_image import png_indexed
from surge_surface import row_km2

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site" / "data"
PNG, META = OUT / "sea_level_rise.png", OUT / "sea_level_rise.json"
API = "https://api.tidesandcurrents.noaa.gov/dpapi/prod/webapi/product/"
STATIONS = {"san_juan": ("9755371", "San Juan"), "magueyes": ("9759110", "Magueyes Island")}
SCENARIOS = ("Low", "Intermediate-Low", "Intermediate", "Intermediate-High", "High")
FEET = exposure.FEET
STEP, FINE = 0.0005, 5                              # a drawn cell in degrees, and the cells on its side in the finer grid that measures the areas
BOX = (-67.98, 17.86, -65.18, 18.54)                # Puerto Rico with Mona, Vieques and Culebra
FT_CM = 30.48
log = print


# ── The heights ──────────────────────────────────────────────────────────────

def fetch(product, station, refresh=False):
    """One answer of NOAA's API, kept in cache/slr."""
    import requests
    p = exposure.CACHE / "slr" / f"{product}_{station}.json"
    if refresh or not p.exists():
        r = requests.get(f"{API}{product}.json", params={"station": station, "units": "metric"}, headers=exposure.UA, timeout=60)
        r.raise_for_status()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(r.text, encoding="utf-8")
    return json.loads(p.read_text(encoding="utf-8"))


def projections(doc, station):
    """(years, {scenario: [[central, low, high] in cm for each year]}) of one gauge. Stops when NOAA changes the station, the unit, the report or the zero."""
    rows = doc["SlrProjections"]
    if {(r["stationId"], r["units"], r["reportYear"]) for r in rows} != {(station, "cm", 2022)} or {r["scenario"] for r in rows} != set(SCENARIOS):
        raise SystemExit(f"sea_level_rise: NOAA's answer for station {station} is not the one this script knows")
    years = sorted({r["projectionYear"] for r in rows})
    at = {(r["scenario"], r["projectionYear"]): [r["projectionRsl"], r["projectionCiLow"], r["projectionCiHigh"]] for r in rows}
    if years[0] != 2005 or any(at[s, 2005] != [0, 0, 0] for s in SCENARIOS):
        raise SystemExit(f"sea_level_rise: the projections of station {station} no longer start at zero in 2005")
    whole = lambda v: int(v) if v == int(v) else v   # noqa: E731
    return years, {s: [[whole(v) for v in at[s, y]] for y in years] for s in SCENARIOS}


def offsets(doc):
    """{'1992_2000': cm, '2000_2005': cm}: how much the sea rose at the gauge between the baselines, by NOAA's own table."""
    return {r["offsetName"].replace("RSL_OFFSET_", ""): r["offset"] for r in doc["SlrProjectionOffsets"]}


def feet_below(cm):
    """The whole foot at or under a height in cm: the lower one of the two maps it lies between."""
    return math.floor(cm / FT_CM + 1e-9)


# ── The water ────────────────────────────────────────────────────────────────

def inside(polys, step, box=BOX):
    """Which cell centers of a grid lie inside a layer of polygons that do not overlap (even-odd rule), as a boolean array from the north west corner."""
    w0, s0, e0, n0 = box
    w, h = round((e0 - w0) / step), round((n0 - s0) / step)
    odd = np.zeros((h, w + 1), np.uint8)
    c, ring = shapely.get_coordinates(shapely.get_rings(shapely.get_parts(np.asarray(polys, dtype=object))), return_index=True)
    k = ring[:-1] == ring[1:]
    a, b = c[:-1][k], c[1:][k]
    ya, yb = (n0 - a[:, 1]) / step - .5, (n0 - b[:, 1]) / step - .5
    r0, r1 = (np.clip(np.ceil(f(ya, yb)).astype(int), 0, h) for f in (np.minimum, np.maximum))   # the rows whose center line an edge crosses
    n = r1 - r0
    m = n > 0
    a, b, ya, yb, r0, n = a[m], b[m], ya[m], yb[m], r0[m], n[m]
    e = np.repeat(np.arange(len(n)), n)
    row = r0[e] + np.arange(len(e)) - np.repeat(np.cumsum(n) - n, n)
    x = a[e, 0] + (row - ya[e]) / (yb[e] - ya[e]) * (b[e, 0] - a[e, 0])
    np.add.at(odd, (row, np.clip(np.ceil((x - w0) / step - .5), 0, w).astype(int)), 1)
    return (np.cumsum(odd[:, :w], axis=1, dtype=np.uint8) & 1).astype(bool)


def km2(mask, step, box=BOX):
    return float((np.count_nonzero(mask, axis=1) * row_km2(box[3], step, step, mask.shape[0])).sum())


def pack(low, sea, today):
    """The three codes of each cell as an indexed picture: (index array, palette). Index 0 is dry in every map."""
    code = low.astype(np.uint32) << 16 | sea.astype(np.uint32) << 8 | today
    u, inv = np.unique(code, return_inverse=True)
    if u[0] != 0 or len(u) > 256:
        raise SystemExit("sea_level_rise: the codes do not fit in one byte")
    return inv.reshape(code.shape).astype(np.uint8), [(int(v) >> 16 & 255, int(v) >> 8 & 255, int(v) & 255) for v in u[1:]]


def residents_0ft():
    """{level: {geoid: residents}} of the blocks whose point is already wet in NOAA's 0 ft map (the average high tide of 1983-2001). The count of each higher foot includes
    them. The exposure files start at 1 ft; this is the same count (exposure.py: its blocks, its point rule, its barrio of each block) for the map below it."""
    table = exposure.network.load_block_table(exposure.CACHE / "network", False)
    b, (ids, _) = exposure.Blocks(table), exposure.crosswalk_ids()
    wet = {"0": exposure.points_in_polygons(exposure.slr_layer(exposure.slr_gdb(), "slr", 0), b.lon, b.lat)}
    out = {}
    for level in ("municipio", "barrio"):
        rolled, _ = exposure.roll_up(b, exposure.unit_index(b, level, ids[level], exposure.geo.block_barrios(table, False, exposure.CACHE / "geo")), len(ids[level]), wet)
        out[level] = {g: int(n) for g, n in zip(ids[level], rolled["0"][0]) if n}
    if sum(out["municipio"].values()) != sum(out["barrio"].values()):
        raise SystemExit("sea_level_rise: the residents at 0 ft of the barrios do not add up to those of the municipios")
    return out


def places(level, file, id_key, wet):
    """The areas of a level with residents in any of the maps: id, name (and municipio for a barrio), the residents at 0 ft (`wet`) and the box of the outline the table
    moves the map to."""
    ex = exposure.load_json(OUT / exposure.FILE[level])
    units = {r[0]: r for r in exposure.load_json(OUT / "geo" / "crosswalk.json")["units"][level]}
    has = {g for i, g in enumerate(ex["geo"]["ids"]) if any(ex["vars"][f"{k}_{n}ft"]["pop"][i] for k in ("slr", "low") for n in FEET)}
    out = []
    for f in exposure.load_json(OUT / file)["features"]:
        g = str(f["properties"][id_key])
        if g in has:
            out.append({"geoid": g, "name": units[g][2], "pop_0ft": wet.get(g, 0), "box": [round(v, 3) for v in shape(f["geometry"]).bounds]})
    if {p["geoid"] for p in out} != has or not set(wet) <= has:
        raise SystemExit(f"sea_level_rise: {file} lacks an outline of the {level} level")
    return sorted(out, key=lambda p: p["geoid"])


def water():
    gdb, fine = exposure.slr_gdb(), STEP / FINE
    land = np.concatenate([shapely.get_parts(shape(f["geometry"])) for f in exposure.load_json(OUT / "municipios.geojson")["features"]])
    ground = inside([shapely.union_all(land)], STEP)
    sea0 = exposure.slr_layer(gdb, "slr", 0)
    z, zf = inside(sea0, STEP), inside(sea0, fine)
    low, sea, area = np.zeros(z.shape, np.uint8), np.zeros(z.shape, np.uint8), {}
    for n in FEET:
        S, B = exposure.slr_layer(gdb, "slr", n), exposure.slr_layer(gdb, "low", n)
        s, b = inside(S, STEP) & ~z, inside(B, STEP)
        sea[s & (sea == 0)] = n
        low[b & (low == 0)] = n
        drawn = {"land": (sea > 0), "low": (low > 0) & (sea == 0)}
        noaa = {"land": inside(S, fine) & ~zf, "low": inside(B, fine)}
        area[str(n)] = {"noaa": round(km2(noaa["land"], fine), 1), "drawn": round(km2(drawn["land"], STEP), 1),
                        "low_noaa": round(km2(noaa["low"], fine), 1), "low_drawn": round(km2(drawn["low"], STEP), 1)}
        log(f"  {n} ft: {area[str(n)]}")
    today = (z & ground).astype(np.uint8)
    low[z], sea[z] = 0, 0
    idx, palette = pack(low, sea, today)
    r, c = np.nonzero(idx)
    r0, r1, c0, c1 = r.min(), r.max() + 1, c.min(), c.max() + 1
    w, n = BOX[0] + c0 * STEP, BOX[3] - r0 * STEP
    idx = idx[r0:r1, c0:c1]
    return png_indexed(idx, palette), area, [round(float(v), 4) for v in (w, n - idx.shape[0] * STEP, w + idx.shape[1] * STEP, n)], [idx.shape[1], idx.shape[0]]


def compute(refresh=False):
    stations, years = {}, None
    for key, (sid, name) in STATIONS.items():
        years, cm = projections(fetch("slr_projections", sid, refresh), sid)
        stations[key] = {"id": sid, "name": name, "offset_cm": offsets(fetch("slr_projectionOffsets", sid, refresh)), "cm": cm}
    png, area, bounds, size = water()
    wet = residents_0ft()
    return png, {
        "built": str(date.today()), "as_of": "2022",
        "what": "Relative sea level by scenario and decade at two tide gauges (NOAA, 2022 report), and the land under water at 1 to 10 ft (NOAA Sea Level Rise Viewer)",
        "unit": "cm", "source_ids": ["noaa_slr_projections", "noaa_slr", "census_tiger"],
        "baseline": {"projections": 2005, "maps": 1992, "maps_level": "mean higher high water, 1983-2001 tidal epoch"},
        "years": years, "values": ["central", "low", "high"], "stations": stations,
        "image": PNG.name, "bounds": bounds, "size": size, "pixel_deg": STEP,
        "encoding": "red = first foot low-lying and not connected to the sea; green = first foot under the sea; blue = 1 where the 0 ft map (the average high tide of 1983-2001) is wet; transparent = dry in every map",
        "km2": area, "residents_today": sum(wet["municipio"].values()),
        "municipios": places("municipio", "municipios.geojson", "GEOID", wet["municipio"]), "barrios": places("barrio", "barrios.geojson", "geoid", wet["barrio"]),
    }


def build(check=False, refresh=False):
    png, meta = compute(refresh)
    log(f"sea_level_rise: {meta['size'][0]} x {meta['size'][1]} px, {len(png) / 1024:.0f} KB; {len(meta['municipios'])} municipios, {len(meta['barrios'])} barrios")
    if check:
        old, new = json.loads(META.read_text(encoding="utf-8")), json.loads(json.dumps(meta))
        if PNG.read_bytes() != png or {**old, "built": 0} != {**new, "built": 0}:
            raise SystemExit("sea_level_rise: the published files differ from a new build")
        log("sea_level_rise: the published files are current")
        return
    PNG.write_bytes(png)
    META.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    build(a.check, a.refresh)
