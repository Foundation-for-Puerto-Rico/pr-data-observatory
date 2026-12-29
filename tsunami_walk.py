"""The USGS's walking times out of two tsunami zones, for the Simulations page (site/simulations.html; docs/simulations.md).

    python tsunami_walk.py            # writes site/data/tsunami_walk.json, tsunami_walk_north.png and tsunami_walk_south.png
    python tsunami_walk.py --check    # builds again from cache/tsunami and compares with the published files (no network once the files are cached)

The model is the USGS's, not ours. Two of its data releases (both CC0):

- "Pedestrian evacuation time maps for Puerto Rico tsunami-hazard zones" (Peters and Wood, 2025): for 16 simulated tsunamis, the minutes that a person walking
  slowly (1.2 m/s) along paved streets needs to leave the zone that floods, in bands of one minute. We read a value of n as up to n minutes: only 0.1% of the
  streets have a 0, and 30% have a 1.
- "Estimates of population exposure and evacuation potential ..." (Wood, Peters and Jones, 2025): the residents in each zone, by census place, and those whose walk takes longer
  than the wave does to arrive, when they leave right away, after 5 minutes and after 10.

This script keeps one tsunami for each coast: for the north, the one that floods land where the most people live (FEMA03, magnitude 8.2); for the south, the same
(MuTr15, magnitude 7.5). It draws the streets in cells of 0.00025 degrees (about 27 m), each with the median time of the street in it, and adds the
published residents of the places up to municipios. The color of a pixel is a code, not a color to look at: its red is the minutes plus 1.
"""
import argparse
import csv
import json
import unicodedata
import zipfile
from datetime import date
from pathlib import Path

import numpy as np

from surface_image import png_indexed

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "tsunami"
META = OUT / "tsunami_walk.json"
ITEM = "https://www.sciencebase.gov/catalog/file/get/"
FILES = {   # the two ZIP files of the releases, by their ScienceBase item
    "maps.zip": ITEM + "67855353d34ec3ce63796a4f?f=__disk__bd%2F1c%2F21%2Fbd1c212c0c39973ca7ad60a4d1b4105a33778e5d",
    "tables.zip": ITEM + "67ae177cd34e3f09c0e0effd?f=__disk__88%2Fe3%2Fcf%2F88e3cf30af7d11f8a1908faf8d4bdfebf989ddf1",
}
RESIDENTS = "NTEP_CDP_ResidentCounts_by_Scenario_and_EvacuationDelays.csv"
COASTS = {   # the shapefile, the scenario's name in the residents table, and its earthquake as the release describes it
    "north": {"map": "PuertoRico_NS_FEMA3_TsunamiEvacuationTimeMap_SlowWalk", "scenario": "PR_FEMA03", "mw": 8.2},
    "south": {"map": "PuertoRico_SS_MuTr15_TsunamiEvacuationTimeMap_SlowWalk", "scenario": "PR_MuTr15", "mw": 7.5},
}
LATE = ("Res_Evac_L0_D65", "Res_Evac_L5_D75", "Res_Evac_L10_D90")   # residents without enough time when they leave after 0, 5 and 10 minutes
DELAYS = (0, 5, 10)
STEP = 0.00025                  # degrees on a side of a drawn cell
MINUTES = 60                    # how far `safe` counts
UA = {"User-Agent": "Mozilla/5.0 (compatible; open-data build)"}
log = print


def fetch(refresh=False):
    """The two ZIP files, downloaded once into cache/tsunami."""
    import requests
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        if not (CACHE / name).exists() or refresh:
            log(f"  USGS {name}")
            r = requests.get(url, headers=UA, timeout=300)
            r.raise_for_status()
            (CACHE / name).write_bytes(r.content)
    return CACHE


def plain(s):
    """A municipio's name as the residents table writes it: no accents, no "Municipio"."""
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().replace(" Municipio", "").strip()


def residents(rows, scenario):
    """{municipio: [in the zone, late after 0, 5 and 10 minutes]} of the places of a scenario whose walk the USGS measured (the others have no late counts)."""
    out = {}
    for r in rows:
        if r["State or Territority"] != "Puerto Rico" or r["Scenario Name"] != scenario or not r[LATE[0]].strip():
            continue
        t = out.setdefault(plain(r["County or Equivalent"]), [0.0] * 4)
        for i, k in enumerate(("Residents In Zone",) + LATE):
            t[i] += float(r[k] or 0)
    return out


def cell_minutes(col, row, minutes, area):
    """One value a cell: the median of its pieces' minutes, weighted by area (the lower one of a tie). Returns (col, row, minutes)."""
    order = np.lexsort((minutes, col, row))
    c, r, m, a = col[order], row[order], minutes[order], area[order]
    first = np.r_[True, (c[1:] != c[:-1]) | (r[1:] != r[:-1])]
    start = np.nonzero(first)[0]
    group = np.cumsum(first) - 1
    total = np.add.reduceat(a, start)
    before = np.cumsum(a) - np.r_[0, np.cumsum(total)[:-1]][group]          # the area of the cell's pieces up to and with this one
    half = before >= total[group] / 2 - 1e-15
    pick = np.full(len(start), len(a))
    np.minimum.at(pick, group[half], np.nonzero(half)[0])
    return c[start], r[start], m[pick]


def read_map(name):
    """The polygons of a walking-time map and their minutes, in longitude and latitude, and their areas in m2."""
    import io
    import shapefile
    import shapely
    from pyproj import Transformer
    from shapely.geometry import shape
    with zipfile.ZipFile(CACHE / "maps.zip") as z:
        part = {e: io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith(f"{name}.{e}")))) for e in ("shp", "shx", "dbf")}
    sf = shapefile.Reader(**part)
    minutes = [int(r["TIME_min"]) for r in sf.records()]
    g = [shapely.make_valid(shape(s.__geo_interface__)) for s in sf.shapes()]
    parts, idx = shapely.get_parts(np.array(g, dtype=object), return_index=True)
    parts, i2 = shapely.get_parts(parts, return_index=True)                  # make_valid may give a collection with polygons inside
    idx = idx[i2]
    keep = shapely.get_dimensions(parts) == 2
    parts, idx = parts[keep], idx[keep]
    m2 = shapely.area(parts)                                                 # UTM 19N, in meters
    to = Transformer.from_crs(26919, 4269, always_xy=True)
    lonlat = shapely.transform(parts, lambda c: np.column_stack(to.transform(c[:, 0], c[:, 1])))
    return lonlat, np.array(minutes)[idx], m2


def cells(polys, minutes):
    """The grid cells that the polygons touch, with their median minutes: (west column, north row, minutes) counted in STEP from 0, 0."""
    import shapely
    b = shapely.bounds(polys)
    c0, r0 = np.floor(b[:, 0] / STEP).astype(int), np.floor(b[:, 1] / STEP).astype(int)
    c1, r1 = np.floor(b[:, 2] / STEP).astype(int), np.floor(b[:, 3] / STEP).astype(int)
    nc, nr = c1 - c0 + 1, r1 - r0 + 1
    which = np.repeat(np.arange(len(polys)), nc * nr)
    k = np.arange(len(which)) - np.repeat(np.cumsum(nc * nr) - nc * nr, nc * nr)
    col, row = c0[which] + k % nc[which], r0[which] + k // nc[which]
    box = shapely.box(col * STEP, row * STEP, (col + 1) * STEP, (row + 1) * STEP)
    shapely.prepare(polys)
    hit = shapely.intersects(polys[which], box)
    which, col, row, box = which[hit], col[hit], row[hit], box[hit]
    a = shapely.area(shapely.intersection(polys[which], box))
    ok = a > 0
    return cell_minutes(col[ok], row[ok], minutes[which][ok], a[ok])


def municipio_boxes(col, row):
    """{geoid: (name, box of its cells)}: the municipio that holds the center of each cell, the nearest one when it is over water."""
    import shapely
    from shapely.geometry import shape
    fc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    tree = shapely.STRtree([shape(f["geometry"]) for f in fc["features"]])
    lon, lat = (col + 0.5) * STEP, (row + 0.5) * STEP
    pt, m = tree.query_nearest(shapely.points(lon, lat), all_matches=False)
    out = {}
    for k in np.unique(m):
        x, y, p = lon[pt[m == k]], lat[pt[m == k]], fc["features"][k]["properties"]
        out[p["GEOID"]] = (p["municipality"], [round(float(v), 4) for v in (x.min(), y.min(), x.max(), y.max())])
    return out


def coast(key, table):
    spec = COASTS[key]
    polys, minutes, m2 = read_map(spec["map"])
    col, row, t = cells(polys, minutes)
    c0, c1, r0, r1 = col.min(), col.max() + 1, row.min(), row.max() + 1
    idx = np.zeros((r1 - r0, c1 - c0), np.uint8)
    idx[r1 - 1 - row, col - c0] = t + 1
    count = residents(table, spec["scenario"])
    munis = []
    for gid, (name, box) in sorted(municipio_boxes(col, row).items()):
        v = count.get(plain(name))
        if v and round(v[0]):
            munis.append({"geoid": gid, "name": name, "box": box, "zone": round(v[0]), "late": [round(x) for x in v[1:]]})
    got = [count[plain(m["name"])] for m in munis]
    png = f"tsunami_walk_{key}.png"
    safe = [round(100 * float(m2[minutes <= k].sum() / m2.sum()), 1) for k in range(MINUTES + 1)]   # the share of the streets from which a person is out of the zone by minute k
    log(f"  {key}: {len(t)} cells, {idx.shape[1]} x {idx.shape[0]} px, {m2.sum() / 1e6:.1f} km2 of street, {len(munis)} municipios, {round(sum(v[0] for v in got))} residents")
    return png_indexed(idx, [(i, 0, 0) for i in range(1, int(idx.max()) + 1)]), {
        "image": png, "scenario": spec["scenario"], "mw": spec["mw"], "bounds": [round(float(v), 5) for v in (c0 * STEP, r0 * STEP, c1 * STEP, r1 * STEP)],
        "size": [int(c1 - c0), int(r1 - r0)], "cells": len(t), "max_min": int(minutes.max()),
        "zone": round(sum(v[0] for v in got)), "late": [round(sum(v[1 + i] for v in got)) for i in range(3)], "safe": safe, "municipios": munis}


def compute():
    import io
    fetch()
    with zipfile.ZipFile(CACHE / "tables.zip") as z:
        name = next(n for n in z.namelist() if n.endswith(RESIDENTS))
        table = list(csv.DictReader(io.StringIO(z.read(name).decode("latin-1"))))
    pics, coasts = {}, {}
    for k in COASTS:
        pics[k], coasts[k] = coast(k, table)
    return pics, {
        "built": str(date.today()), "as_of": "2025-05",
        "what": "Minutes to walk out of the tsunami zone along the streets, for one simulated tsunami on each coast, and the residents without enough time (USGS)",
        "source_ids": ["usgs_tsunami_walk"], "speed_mps": 1.2, "delays": list(DELAYS), "encoding": "red = minutes of walking + 1 (2 = up to one minute); transparent = no street in the zone",
        "coasts": coasts}


def build(check=False):
    pics, meta = compute()
    log("tsunami_walk: " + ", ".join(f"{k} {len(p) / 1024:.0f} KB" for k, p in pics.items()))
    if check:
        old = json.loads(META.read_text(encoding="utf-8"))
        same = all((OUT / meta["coasts"][k]["image"]).read_bytes() == p for k, p in pics.items()) and {**old, "built": 0} == {**json.loads(json.dumps(meta)), "built": 0}
        if not same:
            raise SystemExit("tsunami_walk: the published files differ from a new build")
        log("tsunami_walk: the published files are current")
        return
    for k, p in pics.items():
        (OUT / meta["coasts"][k]["image"]).write_bytes(p)
    META.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    build(ap.parse_args().check)
