"""How far the land cover map of landcover.py (Impact Observatory) agrees with a second, independent map of the same two years: ESA WorldCover 2020 and 2021, 10 m
(GeoAI sources plan step B, HANDOFF decision 91; results in docs/land-cover.md). It is a check, not data for the site: it writes one file under docs/.

    python landcover_check.py           # read both maps at the same points and write docs/analysis/worldcover-2026-12/agreement.json
    python landcover_check.py --check   # compare that file with the counts in the cache (no network)

The maps. ESA WorldCover 10 m 2020 (v100) and 2021 (v200), CC BY 4.0, from the open bucket esa-worldcover on the Registry of Open Data on AWS (no account);
credit "© ESA WorldCover project / Contains modified Copernicus Sentinel data (2020, 2021) processed by ESA WorldCover consortium". The two years use different
versions of ESA's method, so a difference between them is not read as a change of the land: each year is only compared with Impact Observatory's map of that year.

How. The points are landcover.py's: 36 in each 60 m cell, at the centers of Impact Observatory's 10 m pixels. Each takes the pixel of each map under it. ESA's
grid is in degrees, so its pixels do not line up with them: along the edges of things the two maps can differ by up to a pixel with no disagreement about the
land. The cells' most common classes are compared too, where that effect is small. Neither map is the truth: agreement says how sure a class is, not which map
is right.

A third look, at the cells that changed. The building footprints of buildings.py (Overture, one point and one roof area per building, from pictures of many dates)
are counted in each cell: land that became built area should hold buildings today, and land that stopped being built area should not.
"""
import json
import sys
from pathlib import Path

import buildings
import conditions
import heat
import landcover as L
import landcover_change as change
import raster

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs" / "analysis" / "worldcover-2026-12" / "agreement.json"
CACHE = L.CACHE / "worldcover"
URL = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/{v}/{y}/map/ESA_WorldCover_10m_{y}_{v}_{t}_Map.tif"
EDITION = {2020: "v100", 2021: "v200"}
TILES = {"N18W069": (18.0, -69.0), "N18W066": (18.0, -66.0), "N15W069": (15.0, -69.0), "N15W066": (15.0, -66.0)}   # 3 x 3 degrees, named by their south-west corner
KEYS = [k for k, *_ in L.LAND] + ["water"]                        # landcover.py's order
# ESA's classes under the class of the first map that covers the same ground: shrubland and grassland are its rangeland, herbaceous wetland and mangroves its flooded vegetation
ESA = {10: "trees", 20: "range", 30: "range", 40: "crops", 50: "built", 60: "bare", 90: "flooded", 95: "flooded", 80: "water"}
N = len(KEYS)
NONE = N                                                          # clouds, snow, no data, or a class of neither list


def lookup(pairs):
    import numpy as np
    t = np.full(256, NONE, dtype=np.uint8)
    for code, k in pairs:
        t[code] = KEYS.index(k)
    return t


def read_year(y, X, Y, lon):
    """(the points' table of Impact Observatory class by ESA class, and the cells' counts by ESA class), kept in the cache."""
    import numpy as np
    gid = heat.grid_id(len(X), *L.GRID[1:])
    f = CACHE / f"worldcover_{EDITION[y]}_{y}.npz"
    if f.exists():
        z = np.load(f, allow_pickle=False)
        if json.loads(str(z["grid"])) == gid:
            return z["table"], z["cells"]
    if "--check" in sys.argv:
        raise SystemExit(f"landcover_check: no counts for {y} in the cache ({f})")
    io_of, esa_of = lookup([(code, k) for k, code, *_ in L.LAND + [L.WATER_ROW]]), lookup(ESA.items())
    esa = {t: raster.COG(URL.format(v=EDITION[y], y=y, t=t), cache=CACHE / "tiles") for t in TILES}
    table, cells = np.zeros((N + 1, N + 1), dtype=np.int64), np.zeros((len(X), N), dtype=np.uint8)
    for zone, epsg in L.ZONES.items():
        io = raster.COG(L.FILE.format(zone=zone, year=y), cache=L.CACHE / "tiles", epsg=epsg)
        a, _, c, _, e, f0 = io.level_transform(0)
        sel = np.flatnonzero(lon < L.SPLIT_LON) if zone == "19Q" else np.flatnonzero(lon >= L.SPLIT_LON)
        for k0 in range(0, len(sel), L.CHUNK):
            ix = sel[k0:k0 + L.CHUNK]
            px, py = (p.ravel() for p in L.sub_points(X[ix], Y[ix]))
            qx, qy = (px, py) if epsg == heat.EPSG else map(np.asarray, raster.transform_points(px, py, heat.EPSG, epsg))
            v1, _ = io.values_at(np.floor((qx - c) / a).astype(np.int64), np.floor((qy - f0) / e).astype(np.int64))
            lo, la = map(np.asarray, raster.transform_points(px, py, heat.EPSG, 4326))
            v2 = np.zeros(len(px), dtype=np.uint8)
            for t, (s, w) in TILES.items():
                m = (la >= s) & (la < s + 3) & (lo >= w) & (lo < w + 3)
                if m.any():
                    ta, _, tc, _, te, tf = esa[t].level_transform(0)
                    v2[m] = esa[t].values_at(np.floor((lo[m] - tc) / ta).astype(np.int64), np.floor((la[m] - tf) / te).astype(np.int64))[0]
            p, q = io_of[v1.astype(np.uint8)], esa_of[v2]
            table += np.bincount(p.astype(np.int64) * (N + 1) + q, minlength=(N + 1) ** 2).reshape(N + 1, N + 1)
            q = q.reshape(len(ix), -1)
            for j in range(N):
                cells[ix, j] = (q == j).sum(axis=1)
        L.log(f"  {y} {zone}: {len(sel):,} cells")
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, table=table, cells=cells, grid=json.dumps(gid))
    return table, cells


def agreement(t):
    """Shares and agreement of a table of first map by second map (rows and columns in KEYS order, without the points either map leaves out)."""
    t = t.astype(float)
    n, r, c, d = t.sum(), t.sum(axis=1), t.sum(axis=0), t.diagonal()
    pct = lambda a, b: None if b <= 0 else round(float(a / b * 100), 1)
    land = [i for i, k in enumerate(KEYS) if k != "water"]
    expected = float((r * c).sum() / n ** 2)
    return {"agree_pct": pct(d.sum(), n), "kappa": round((float(d.sum() / n) - expected) / (1 - expected), 3),
            "classes": {k: {"io_pct_of_land": pct(r[i], r[land].sum()) if i in land else None, "esa_pct_of_land": pct(c[i], c[land].sum()) if i in land else None,
                            "io_also_esa_pct": pct(d[i], r[i]), "esa_also_io_pct": pct(d[i], c[i]), "overlap_pct": pct(d[i], r[i] + c[i] - d[i])} for i, k in enumerate(KEYS)},
            "io_read_by_esa_pct": {k: {KEYS[j]: pct(t[i, j], r[i]) for j in range(N)} for i, k in enumerate(KEYS)}}


def building_counts(X, Y):
    """(buildings, square meters of roof) per cell, and the release of the footprints."""
    import numpy as np
    release, z = buildings.load(offline=True)
    x, y = map(np.asarray, raster.transform_points(z["lon"], z["lat"], 4326, heat.EPSG))
    x0, y1 = X.min() - heat.RES / 2, Y.max() + heat.RES / 2
    w = int(round((X.max() - X.min()) / heat.RES)) + 1
    key = lambda c, r: r.astype(np.int64) * w + c.astype(np.int64)
    cell = key(np.rint((X - X.min()) / heat.RES), np.rint((Y.max() - Y) / heat.RES))
    c, r = np.floor((x - x0) / heat.RES), np.floor((y1 - y) / heat.RES)
    inside = (c >= 0) & (c < w) & (r >= 0)
    order = np.argsort(cell)
    k = key(c[inside], r[inside])
    at = np.minimum(np.searchsorted(cell[order], k), len(cell) - 1)
    hit = cell[order][at] == k
    ix = order[at[hit]]
    return np.bincount(ix, minlength=len(X)), np.bincount(ix, weights=z["area"][inside][hit].astype(float), minlength=len(X)), release


def compute():
    import numpy as np
    B = conditions.Barrios()
    lab, X, Y, shape, gtr, _ = heat.grid(B)
    L.GRID = (lab, shape, gtr)
    lon = np.asarray(raster.transform_points(X, Y, heat.EPSG, 4326)[0])
    order = [L.CODES.index(code) for _, code, *_ in L.LAND + [L.WATER_ROW]]
    io = {y: change.yearly_class(L.year_counts(y, X, Y, lon, {}, True), order) for y in L.YEARS}
    was, now, ch = change.compare(io)
    out = {"maps": {"io": f"Impact Observatory, Microsoft and Esri, 10m Annual Land Use Land Cover (9-class), {L.VERSION}", "esa": {str(y): f"ESA WorldCover 10 m {y} {v}" for y, v in EDITION.items()}},
           "classes_matched": {str(c): k for c, k in ESA.items()}, "credit": "© ESA WorldCover project / Contains modified Copernicus Sentinel data (2020, 2021) processed by ESA WorldCover consortium. CC BY 4.0.",
           "points_per_cell": 36, "cells": int(len(X)), "years": {}}
    esa = {}
    for y in EDITION:
        table, cells = read_year(y, X, Y, lon)
        esa[y] = change.yearly_class(cells, list(range(N)))
        ok = (io[y] >= 0) & (esa[y] >= 0)
        ct = np.zeros((N, N), dtype=np.int64)
        np.add.at(ct, (io[y][ok], esa[y][ok]), 1)
        out["years"][str(y)] = {"points": int(table.sum()), "points_compared_pct": round(float(table[:N, :N].sum() / table.sum() * 100), 2),
                                "by_point": agreement(table[:N, :N]), "by_cell": agreement(ct)}
    both = (esa[2020] >= 0) & (esa[2020] == esa[2021])                          # ESA's two maps say the same: its reading does not hang on the version
    steady = (was >= 0) & (was == now)
    rows = {}
    nb, roof, release = building_counts(X, Y)
    late = io[2021] == KEYS.index("built")

    def roofs(m):
        n = max(int(m.sum()), 1)
        return {"with_a_building_pct": round(float((nb[m] > 0).sum() / n * 100), 1), "buildings_per_ha": round(float(nb[m].sum() / (n * change.CELL_HA)), 2),
                "under_roofs_pct": round(float(roof[m].sum() / (n * change.CELL_HA * 1e4) * 100), 1)}

    def seen(m):
        k = m & both
        return {**roofs(m), "ha": round(int(m.sum()) * change.CELL_HA), "esa_same_both_years_pct": round(float(k.sum() / max(m.sum(), 1) * 100), 1),
                "esa_class_pct": {KEYS[j]: round(float((esa[2021][k] == j).sum() / max(k.sum(), 1) * 100), 1) for j in range(N) if (esa[2021][k] == j).any()}}
    for i, a in enumerate(KEYS):
        m = steady & (was == i)
        rows[f"{a} in both periods"] = seen(m)
        for j, b in enumerate(KEYS):
            m = ch & (was == i) & (now == j)
            if m.sum() * change.CELL_HA >= 400:
                rows[f"{a} to {b}"] = seen(m)
    out["changed_cells"] = rows
    T, G, C = (KEYS.index(k) for k in ("trees", "range", "built"))
    out["became_built_and_already_built_in_2021"] = {f"{k} to built": seen(ch & (was == i) & (now == C) & late) for k, i in (("trees", T), ("range", G))}
    built = (io[2021] == C) & (esa[2021] >= 0)
    out["built_in_2021"] = {"both maps": {"ha": round(int((built & (esa[2021] == C)).sum()) * change.CELL_HA), **roofs(built & (esa[2021] == C))},
                            "only Impact Observatory": {"ha": round(int((built & (esa[2021] != C)).sum()) * change.CELL_HA), **roofs(built & (esa[2021] != C))}}
    out["buildings"] = {"release": release, "counted": int(nb.sum())}
    return out


def main():
    d = json.dumps(compute(), ensure_ascii=False, indent=1) + "\n"
    if "--check" in sys.argv:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == d
        print(f"{OUT.name} {'matches the cache' if same else 'is not what the cache gives: run python landcover_check.py'}")
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(d, encoding="utf-8", newline="\n")
    print(d)
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
