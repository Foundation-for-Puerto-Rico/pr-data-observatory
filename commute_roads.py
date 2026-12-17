"""Commuters on the roads for the PR Data Observatory: about how many workers travel each road on their way to work. HANDOFF decision 123, step 3
(the Home and work view); docs/commute-roads.md. An estimate (decision 107 b): a road-network model, labeled so, with a check and a range.

    python commute_roads.py            # run the model and build site/data/commute_roads.geojson and commute_roads_municipios.json (no network; about 10 minutes)
    python commute_roads.py --check    # rebuild and exit 1 when the published files are not what it gives (nothing written)
    python commute_roads.py --reuse    # draw the files again from the model kept in cache/commute_roads/model.npz (seconds)

The caches are those of jobs_reach.py (python jobs_reach.py --refresh reads the commuting flows; the business places come from cache/essentials).

What it is made of:
  flows   the Census Bureau's commuting flows 2016-2020 (County-to-County, Table 1): workers by municipio of home and municipio of work, inside Puerto Rico.
          Those who live and work in the same municipio are counted too: they travel inside it.
  home    a flow starts where its municipio's residents live: the 2020 Census blocks (site/data/population_blocks.json), gathered in cells of about 2 km,
          each cell weighted by its residents.
  work    and ends where its work municipio's business places are (the Overture places of the jobs-within-reach model), gathered the same way, each place
          weighted alike. The range ends it instead where the work municipio's residents live.
  path    the fastest path on the road graph the map uses (roads.bin, OpenStreetMap), one-way streets one way, at the observatory's planning speeds
          (roads.py SPEED_KMH). Every worker of a pair of cells takes that one path (all or nothing): no traffic, no other routes, no transit.
What a road carries is the sum of the workers whose path uses it: people on their way to work on a weekday, not cars (some share a car, some take the bus)
and not all traffic (trips to school, shops and home are not in it).

Published:
  site/data/commute_roads.geojson            every road stretch with at least FLOOR_ISLAND workers, as lines the map draws like the counted traffic
                                             (core/facilities.js): v the workers, lo and hi the range, c the class (CLASSES)
  site/data/commute_roads_municipios.json    for each municipio, loaded when one is picked: the roads its residents take to work ("home") and the roads its
                                             workers take from home ("work"), FLOOR_MUNI workers or more, and its TOP largest flows each way ("to", "from"); compact: v the workers of each line, g its points in
                                             1/10,000 of a degree from (-68, 17), each after the first as the step from the one before
A line is a run of road pieces with the same rounded figure (two significant digits on the island's lines, nice() steps on a municipio's).

The check: the rank correlation (Spearman) between the model's workers and the cars the FHWA counted (HPMS AADT, site/data/traffic_roads.geojson) on the
counted stretches. Counted cars include every trip, so the model is not expected to match them, only to rank roads in about the same order.
"""

import argparse
import collections
import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np

import jobs_reach as jr
import header

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
OUT = DATA / "commute_roads.geojson"
OUT_MUNI = DATA / "commute_roads_municipios.json"
CELL = 0.02            # degrees: about 2.1 km east-west, 2.2 km north-south
MIN_DEMAND = 0.2       # workers: a pair of cells with fewer is left out (they are counted in "not placed")
FLOOR_ISLAND = 100     # workers: the island file keeps a stretch carrying at least this many
FLOOR_MUNI = 50        # workers: the municipio file keeps a stretch carrying at least this many of a municipio's own
SIMPLIFY = 0.0001      # degrees: lines are simplified to about 10 m
TOP = 8                # the municipio file lists a municipio's eight largest flows each way
CLASSES = [500, 1000, 2500, 5000, 10000]   # workers: the six classes of the island's lines (class 1 below 500, class 6 from 10,000)
MODEL = ROOT / "cache" / "commute_roads" / "model.npz"   # the model's figures for every road piece, kept so the drawing can be redone without running it
BATCH = 32
Q = 1e4                # points in 1/10,000 of a degree
X0, Y0 = -68.0, 17.0


def log(*a):
    print(*a, flush=True)


NICE = (1, 1.5, 2, 3, 4, 5, 6, 8, 10)


def nice(v):
    """A municipio's figures in fewer steps, so more road pieces join into one line: 1, 1.5, 2, 3, 4, 5, 6 or 8 times a power of ten (130 -> 150, 2,600 -> 3,000)."""
    if v < 10:
        return int(round(v))
    p = 10 ** int(math.floor(math.log10(v)))
    return int(round(min(NICE, key=lambda k: abs(k - v / p)) * p))


def round2(v):
    """Two significant digits: 12,345 -> 12,000; 456 -> 460; 87 -> 87."""
    if v < 100:
        return int(round(v))
    p = 10 ** (int(math.floor(math.log10(v))) - 1)
    return int(round(v / p) * p)


# ── inputs ───────────────────────────────────────────────────────────────────

def cells(R, ok, lon, lat, w, munis):
    """Points gathered in cells of CELL degrees inside each municipio: {municipio: [(node, share of the municipio's weight)]}, and the weight left off the network."""
    acc = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
    for x, y, ww, m in zip(lon.tolist(), lat.tolist(), np.asarray(w, float).tolist(), munis.tolist()):
        if m is None or ww <= 0:
            continue
        a = acc[(m, int((x - X0) / CELL), int((y - Y0) / CELL))]
        a[0] += ww
        a[1] += ww * x
        a[2] += ww * y
    keys = sorted(acc)
    cx = np.array([acc[k][1] / acc[k][0] for k in keys])
    cy = np.array([acc[k][2] / acc[k][0] for k in keys])
    node, d = jr.snap(R, ok, cx, cy)
    tot, off = collections.Counter(), 0.0
    for k, dd in zip(keys, d.tolist()):
        if math.isfinite(dd):
            tot[k[0]] += acc[k][0]
        else:
            off += acc[k][0]
    out = collections.defaultdict(list)
    for k, n, dd in zip(keys, node.tolist(), d.tolist()):
        if math.isfinite(dd):
            out[k[0]].append((n, acc[k][0] / tot[k[0]]))
    return out, off


class Edges:
    """The directed pairs of nodes of the drive graph, each mapped to the road piece (roads.bin edge) the fastest connection between them uses."""

    def __init__(self, R):
        import roads
        L = np.array([c[-1] for c in R.cum])
        t = L / np.array(roads.SPEED_MS)[R.cls]
        best = {}
        for i, (u, v, o, tt) in enumerate(zip(R.eu.tolist(), R.ev.tolist(), R.oneway.tolist(), t.tolist())):
            for a, b in ((u, v),) if o else ((u, v), (v, u)):
                if (a, b) not in best or tt < best[(a, b)][1]:
                    best[(a, b)] = (i, tt)
        self.n = R.n_nodes
        k = np.array([a * self.n + b for a, b in best], dtype=np.int64)
        e = np.array([v[0] for v in best.values()], dtype=np.int64)
        o = np.argsort(k)
        self.key, self.edge = k[o], e[o]
        self.length_km = L / 1000

    def of(self, a, b):
        j = np.searchsorted(self.key, a.astype(np.int64) * self.n + b)
        return self.edge[j]


def assign(R, g, E, O, D, flows, munis):
    """Workers on each road piece: the island's total, and for each municipio those who live in it (home) and those who work in it (work)."""
    from scipy.sparse.csgraph import dijkstra
    mi = {m: i for i, m in enumerate(munis)}
    by_home = collections.defaultdict(list)
    for (h, w), n in flows.items():
        if n > 0 and h in O and w in D:
            by_home[h].append((w, n))
    vol = np.zeros(R.n_edges)
    home = np.zeros((len(munis), R.n_edges), dtype=np.float32)
    work = np.zeros((len(munis), R.n_edges), dtype=np.float32)
    srcs = [(h, n, s) for h in sorted(O) for (n, s) in O[h] if h in by_home]
    placed, cur_h, before = 0.0, None, None
    for b0 in range(0, len(srcs), BATCH):
        b = srcs[b0:b0 + BATCH]
        _, P = dijkstra(g, directed=True, indices=[x[1] for x in b], return_predecessors=True)
        for r, (h, on, share) in enumerate(b):
            if h != cur_h:   # the sources are in order of municipio: what a municipio's residents add to the island is what they carry
                if cur_h is not None:
                    home[mi[cur_h]] = vol - before
                cur_h, before = h, vol.copy()
            pred = P[r]
            dn, dw, dm = [], [], []
            for (w, n) in by_home[h]:
                for (node, ds) in D[w]:
                    dem = n * share * ds
                    if dem >= MIN_DEMAND and node != on and pred[node] >= 0:
                        dn.append(node); dw.append(dem); dm.append(mi[w])
            if not dn:
                continue
            cur, wt, wm = np.array(dn), np.array(dw), np.array(dm)
            placed += wt.sum()
            while len(cur):
                p = pred[cur]
                e = E.of(p, cur)
                np.add.at(vol, e, wt)
                np.add.at(work, (wm, e), wt)
                go = p != on
                cur, wt, wm = p[go], wt[go], wm[go]
        if (b0 // BATCH) % 10 == 0:
            log(f"    {b0 + len(b):,} of {len(srcs):,} home cells")
    if cur_h is not None:
        home[mi[cur_h]] = vol - before
    return vol, home, work, placed


def sparse(a, floor=1.0):
    """The road pieces of each row carrying at least `floor` workers, as (row, edge, workers) arrays: what the cache keeps."""
    r, e = np.nonzero(a >= floor)
    return r.astype(np.int16), e.astype(np.int32), a[r, e].astype(np.float32)


def dense(r, e, v, shape):
    a = np.zeros(shape, dtype=np.float32)
    a[r, e] = v
    return a


def check(R, vol):
    """Rank correlation between the model's workers and the FHWA's counted cars, on the counted stretches the road graph holds."""
    T = json.loads((DATA / "traffic_roads.geojson").read_text(encoding="utf-8"))
    x, y = [], []
    for f in T["features"]:
        a = f["properties"].get("a")
        cs = f["geometry"]["coordinates"]
        cs = cs if f["geometry"]["type"] == "LineString" else cs[0]
        p = cs[len(cs) // 2]
        s = R.snap(p[0], p[1], 40)
        if s and a:
            x.append(vol[s["edge"]])
            y.append(a)
    rk = lambda v: np.argsort(np.argsort(np.asarray(v)))   # noqa: E731
    return round(float(np.corrcoef(rk(x), rk(y))[0, 1]), 2), len(x)


# ── drawing: road pieces with the same rounded figure joined into lines ─────

def chains(R, vals, floor, rnd=None):
    """[(rounded figure, edge ids in order, start node)] for the road pieces carrying at least `floor`; one line per run of pieces with the same figure."""
    keep = np.flatnonzero(vals >= floor)
    rv = {int(e): (rnd or round2)(float(vals[e])) for e in keep}
    groups = collections.defaultdict(list)
    for e, v in rv.items():
        groups[v].append(e)
    out = []
    for v in sorted(groups, reverse=True):
        es = groups[v]
        at = collections.defaultdict(list)
        for e in es:
            at[int(R.eu[e])].append(e)
            at[int(R.ev[e])].append(e)
        used = set()
        ends = sorted(n for n, l in at.items() if len(l) != 2)
        for start in ends + sorted(n for n, l in at.items() if len(l) == 2):
            for e0 in at[start]:
                if e0 in used:
                    continue
                run, node, e = [], start, e0
                while e is not None and e not in used:
                    used.add(e)
                    run.append((e, node))
                    node = int(R.ev[e]) if int(R.eu[e]) == node else int(R.eu[e])
                    nxt = [x for x in at[node] if x not in used] if len(at[node]) == 2 else []
                    e = nxt[0] if nxt else None
                out.append((v, run))
    return out


def coords(R, run):
    """The points of a run of road pieces, in order, simplified a little (SIMPLIFY)."""
    from shapely.geometry import LineString
    pts = []
    for e, node in run:
        p = R.poly[e]
        if int(R.eu[e]) != node:
            p = p[::-1]
        pts.extend(p if not pts else p[1:])
    return list(LineString(pts).simplify(SIMPLIFY).coords) if len(pts) > 2 else pts


def line(R, run):
    """A run's points in 1/10,000 of a degree from (X0, Y0), each after the first as the step from the one before."""
    q = [(int(round((x - X0) * Q)), int(round((y - Y0) * Q))) for x, y in coords(R, run)]
    q = [q[0]] + [b for a, b in zip(q, q[1:]) if b != a]
    if len(q) < 2:
        q = q * 2
    flat = [q[0][0], q[0][1]]
    for (ax, ay), (bx, by) in zip(q, q[1:]):
        flat += [bx - ax, by - ay]
    return flat


def layer(R, vals, floor):
    """A municipio's lines, compact: v the workers of each line (nice()), g its points (line())."""
    c = chains(R, vals, floor, nice)
    return {"v": [v for v, _ in c], "g": [line(R, run) for _, run in c]}


# ── build ────────────────────────────────────────────────────────────────────

def top(flows, munis, m, side, n=TOP):
    """The municipios a municipio's residents work in (side 0) or its workers live in (side 1), other than itself: [[id, workers], ...], most first."""
    pairs = [((w, h)[side], v) for (h, w), v in flows.items() if (h, w)[side] == m and h != w and h in munis and w in munis and v > 0]
    return [[k, int(round(v))] for k, v in sorted(pairs, key=lambda x: (-x[1], x[0]))[:n]]


def island_features(R, vol, alt):
    """The island's lines as GeoJSON features for the map's line layers (core/facilities.js): v the workers (two significant digits), lo and hi the
    range (the central figure and the range model's, whichever is lower and higher), c the class of v (CLASSES)."""
    feats = []
    for v, run in chains(R, vol, FLOOR_ISLAND):
        a = round2(float(np.mean([alt[e] for e, _ in run])))
        pts = coords(R, run)
        feats.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[round(x, 5), round(y, 5)] for x, y in pts]},
                      "properties": {"v": v, "lo": min(v, a), "hi": max(v, a), "c": 1 + sum(v >= t for t in CLASSES)}})
    return feats


def build(check_only=False, reuse=False):
    import roads
    if not jr.FLOWS.exists() or not jr.PLACES_NPZ.exists() and not jr.PLACES.exists():
        log("commute_roads: the caches of jobs_reach.py are missing (python jobs_reach.py --refresh); nothing built")
        return 1 if check_only else 0
    R = roads.Roads()
    flows = jr.read_flows()
    if reuse and MODEL.exists():
        z = np.load(MODEL, allow_pickle=False)
        meta = json.loads(str(z["meta"]))
        munis = meta["munis"]
        shape = (len(munis), R.n_edges)
        vol, volr = z["vol"], z["volr"]
        home, work = dense(z["hr"], z["he"], z["hv"], shape), dense(z["wr"], z["we"], z["wv"], shape)
        log(f"  the model from {MODEL.relative_to(ROOT)} ({meta['built']})")
    else:
        ok, _ = jr.main_nodes(R)
        g = jr.graph(R)
        E = Edges(R)
        B = json.loads((DATA / "population_blocks.json").read_text(encoding="utf-8"))
        blon = np.array([r[0] for r in B]); blat = np.array([r[1] for r in B]); bpop = np.array([r[2] for r in B], float)
        bm = jr.muni_of(blon, blat)
        plon, plat, release = jr.business_points()
        pm = jr.muni_of(plon, plat)
        O, off_home = cells(R, ok, blon, blat, bpop, bm)
        D, _ = cells(R, ok, plon, plat, np.ones(len(plon)), pm)
        munis = sorted(set(O) | set(D))
        log(f"  {len(B):,} blocks, {len(plon):,} business places ({release}); {sum(map(len, O.values())):,} home cells, {sum(map(len, D.values())):,} work cells")
        vol, home, work, placed = assign(R, g, E, O, D, flows, munis)
        log(f"  central: {placed:,.0f} workers placed, {(vol * E.length_km).sum() / placed:.1f} km per trip on average")
        volr, _, _, placed_r = assign(R, g, E, O, O, flows, munis)   # the range: work ends where the work municipio's residents live
        log(f"  range: {placed_r:,.0f} workers placed, {(volr * E.length_km).sum() / placed_r:.1f} km per trip on average")
        meta = {"built": date.today().isoformat(), "munis": munis, "release": release, "placed": round(placed), "placed_range": round(placed_r),
                "km": round(float((vol * E.length_km).sum() / placed), 1), "km_range": round(float((volr * E.length_km).sum() / placed_r), 1),
                "home_cells": sum(map(len, O.values())), "work_cells": sum(map(len, D.values())), "residents_off_network": round(off_home)}
        MODEL.parent.mkdir(parents=True, exist_ok=True)
        hr, he, hv = sparse(home)
        wr, we, wv = sparse(work)
        np.savez_compressed(MODEL, meta=np.array(json.dumps(meta)), vol=vol, volr=volr, hr=hr, he=he, hv=hv, wr=wr, we=we, wv=wv)
    rho, n_check = check(R, vol)
    rho_r, _ = check(R, volr)
    log(f"  check: Spearman {rho} (range {rho_r}) on {n_check:,} counted stretches")
    inside = sum(n for (h, w), n in flows.items() if h in munis and w in munis)
    between = sum(n for (h, w), n in flows.items() if h != w and h in munis and w in munis)
    names = jr.names(munis)
    feats = island_features(R, vol, volr)
    notes = {"source": "US Census Bureau, County-to-County Commuting Flows, ACS 2016-2020, Table 1; OpenStreetMap roads (roads.bin); 2020 Census blocks; Overture places",
             "what": "workers on their way to work on a weekday, both directions added, on the fastest road path (all or nothing); an estimate of people, not cars",
             "workers_inside_pr": inside, "workers_between_municipios": between, "workers_placed": meta["placed"], "km_per_trip": meta["km"],
             "range_km_per_trip": meta["km_range"], "overture_release": meta["release"], "cell_degrees": CELL, "home_cells": meta["home_cells"],
             "work_cells": meta["work_cells"], "stretches": len(feats), "floor": FLOOR_ISLAND, "classes": CLASSES, "speeds_kmh": roads.SPEED_KMH,
             "range_rule": "the same model with each municipio's work ends spread over where its residents live instead of its business places",
             "check": {"against": "FHWA HPMS counted cars (AADT), traffic_roads.geojson", "stretches": n_check, "spearman": rho, "spearman_range": rho_r}}
    files = {OUT: {"type": "FeatureCollection", "vintage": "2016-2020", "as_of": "2020", "years": [2020], "notes": notes, "features": feats},
             OUT_MUNI: {"about": ("For each municipio, loaded when it is picked on the map: the roads its residents take to work (home) and the roads its workers "
                                  "take from home (work), with at least " + str(FLOOR_MUNI) + " of them; v the workers of each line, g its points in 1/10,000 of a degree "
                                  "from (-68, 17), each after the first as the step from the one before; to and from: the " + str(TOP) + " municipios with the most of its residents "
                                  "working there (to) or of its workers living there (from), [id, workers] (commute_roads.py)."),
                        "vintage": "2016-2020", "as_of": "2020", "years": [2020], "floor": FLOOR_MUNI, "ids": munis, "names": names,
                        "lives_here": [int(sum(n for (h, w), n in flows.items() if h == m and w in munis)) for m in munis],
                        "works_here": [int(sum(n for (h, w), n in flows.items() if w == m and h in munis)) for m in munis],
                        "work_elsewhere": [int(sum(n for (h, w), n in flows.items() if h == m and w != m and w in munis)) for m in munis],
                        "come_from_elsewhere": [int(sum(n for (h, w), n in flows.items() if w == m and h != m and h in munis)) for m in munis],
                        "to": {m: top(flows, munis, m, 0) for m in munis}, "from": {m: top(flows, munis, m, 1) for m in munis},
                        "home": {m: layer(R, home[i], FLOOR_MUNI) for i, m in enumerate(munis)},
                        "work": {m: layer(R, work[i], FLOOR_MUNI) for i, m in enumerate(munis)}}}
    if check_only:
        bad = [p.name for p, d in files.items() if not p.exists()
               or {**header.bare(json.loads(p.read_text(encoding="utf-8"))), "built": None} != {**json.loads(json.dumps(d)), "built": None}]
        log(f"  {len(files) - len(bad)} of {len(files)} files match" + (f"; differ: {', '.join(bad)}" if bad else ""))
        return 1 if bad else 0
    for p, d in files.items():
        p.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:,.0f} KB, {len(feats):,} lines) and {OUT_MUNI.name} ({OUT_MUNI.stat().st_size / 1024:,.0f} KB)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="rebuild and compare with the published files")
    ap.add_argument("--reuse", action="store_true", help="draw from the model kept in cache/commute_roads/ instead of running it again")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.check, a.reuse)


if __name__ == "__main__":
    raise SystemExit(main())
