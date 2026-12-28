"""Road closures for the Simulations page (site/simulations.html; docs/simulations.md): what the page needs to close any road in the browser and count who is
left without a road to a hospital, or with a longer drive; and the bridges whose closure would change the most.

    python road_closures.py            # writes site/data/road_closures.json
    python road_closures.py --check    # builds again and compares with the published file (no network once the census block table is cached)

The model, the same here and in site/js/closures.js (a test compares the two on every bridge listed):

- Roads: OpenStreetMap's road graph (roads.bin), with the planning speed of each road class (roads.SPEED_KMH). Roads are read in both directions, as cutoff.py and
  conditions.py do: this is a distance to care, not a driving route. No traffic, no lights, no landslides.
- Residents: each 2020 Census block with residents, at its nearest road joined to the network (cutoff.network_snaps).
- Hospitals: those of the place index (gazetteer.json, OpenStreetMap) whose name says hospital or medical center, as cutoff.py takes them.
- A closure is one point of one road. Nothing crosses it; the rest of that road stays open up to it. On a divided road (one-way roads in OpenStreetMap) the
  roadway beside it in the other direction closes too (twin).
- Each block's drive is the fastest one to any hospital, before and after. A block with no open road to any hospital is cut off. A block is delayed when its drive
  grows by LATE_MIN minutes or more.

The list: every highway bridge of the National Bridge Inventory (bridges.geojson) closed alone, one at a time. A bridge is left out when it is not clear which road it
carries (another road passes within AMBIGUOUS_M of it and does not meet it: an overpass). Bridges that give the same result (the two sides of an expressway, a
bridge and its temporary one, two bridges in a row) are listed once. It says what depends on each bridge, not how likely it is to close.

The flood case: every road stretch that cutoff.py closes in FEMA's 1% annual chance flood area, at once (expressways and the spans of sound bridges stay open).
Of each flooded road only the first and the last closed point count, because no one can pass either: `flood` holds those two. cutoff.py asks only whether a road is
open; here the drives that remain are timed too. On the same inputs the residents cut off are the same as cutoff.py's; the published
cutoff_series.json can differ by a few dozen, because the Census moves some block points between downloads (a test allows 0.1%). That shows that the two programs
agree. It is not a check against a real flood.

EVENTS are bridges that a storm did close, with what the news said then: the check of the model (docs/simulations.md).
"""
import argparse
import collections
import hashlib
import heapq
import json
import math
import re
from datetime import date
from pathlib import Path

import numpy as np

import cutoff
import header
import roads

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
OUT = DATA / "road_closures.json"
LATE_MIN = 5
TWIN_M = 45          # the other roadway of a divided road, from the closed point
AMBIGUOUS_M = 15
BRIDGE_SNAP_M = 60   # as cutoff.py
LISTED = 10          # bridges in each of the two lists
EVENTS = ("014991", "014621", "005051", "006721")   # NBI numbers: Rio Abajo (Utuado), San Lorenzo (Morovis), Salto Arriba (Utuado), Antigua (Arroyo)
ACCENTS = {"Vivi": "Viví", "Inabon": "Inabón", "Manati": "Manatí", "Jacanas": "Jácanas"}   # the inventory is written without them
INF = float("inf")
log = print


class Net:
    """The road graph read in both directions, with every block's fastest drive to a hospital when nothing is closed."""

    def __init__(self, R, blocks, hospitals):
        """blocks: [(residents, snapped point or None)]; hospitals: [snapped point]. A snapped point is roads.Roads.snap's."""
        self.R = R
        self.len = [c[-1] for c in R.cum]
        self.speed = [roads.SPEED_MS[c] for c in R.cls.tolist()]
        self.cost = [m / v for m, v in zip(self.len, self.speed)]
        self.u, self.v = R.eu.tolist(), R.ev.tolist()
        self.near = [[] for _ in range(R.n_nodes)]
        for i, (a, b) in enumerate(zip(self.u, self.v)):
            self.near[a].append((b, i))
            self.near[b].append((a, i))
        self.blocks, self.hospitals = blocks, hospitals
        self.on = collections.defaultdict(list)
        for k, (_, s) in enumerate(blocks):
            if s:
                self.on[s["edge"]].append(k)
        self.secs, self.by = self.search({})
        self.kids = [[] for _ in range(R.n_nodes)]
        for n, e in enumerate(self.by):
            if e >= 0:
                self.kids[self.u[e] if self.v[e] == n else self.v[e]].append(n)
        self.base = [self.drive(s, self.secs.__getitem__, {}) if s else INF for _, s in blocks]

    def ends(self, s, closed):
        """[(node, seconds)] from a snapped point to each end of its road that it can still reach."""
        e, a = s["edge"], s["along"]
        at = closed.get(e, ())
        out = []
        if all(a < c for c in at):
            out.append((self.u[e], a / self.speed[e]))
        if all(a > c for c in at):
            out.append((self.v[e], (self.len[e] - a) / self.speed[e]))
        return out

    def drive(self, s, secs, closed):
        return min((secs(n) + t for n, t in self.ends(s, closed)), default=INF)

    def search(self, closed):
        """(seconds from every node to the nearest hospital, the road each node leaves by: -1 none, -2 a hospital's own road)."""
        secs, by, heap = [INF] * len(self.near), [-1] * len(self.near), []
        for h in self.hospitals:
            for n, t in self.ends(h, closed):
                if t < secs[n]:
                    secs[n], by[n] = t, -2
                    heapq.heappush(heap, (t, n))
        while heap:
            t, n = heapq.heappop(heap)
            if t > secs[n]:
                continue
            for m, e in self.near[n]:
                if e not in closed and t + self.cost[e] < secs[m]:
                    secs[m], by[m] = t + self.cost[e], e
                    heapq.heappush(heap, (secs[m], m))
        return secs, by

    def close(self, closed):
        """{block: seconds} of the blocks whose drive changes when `closed` ({edge: [meters along it]}) closes. Only the part of the fastest-drive tree that
        hangs from a closed road is searched again, which gives the same as a whole new search (tests/test_road_closures.py)."""
        if any(h["edge"] in closed for h in self.hospitals):
            secs, _ = self.search(closed)
            get, ks = secs.__getitem__, range(len(self.blocks))
        else:
            lost, todo = set(), [n for e in closed for n in (self.u[e], self.v[e]) if self.by[n] == e]
            while todo:
                n = todo.pop()
                if n not in lost:
                    lost.add(n)
                    todo += self.kids[n]
            new, heap = dict.fromkeys(lost, INF), []
            for n in lost:
                for m, e in self.near[n]:
                    if m not in lost and e not in closed:
                        new[n] = min(new[n], self.secs[m] + self.cost[e])
                if new[n] < INF:
                    heap.append((new[n], n))
            heapq.heapify(heap)
            while heap:
                t, n = heapq.heappop(heap)
                if t > new[n]:
                    continue
                for m, e in self.near[n]:
                    if m in new and e not in closed and t + self.cost[e] < new[m]:
                        new[m] = t + self.cost[e]
                        heapq.heappush(heap, (new[m], m))
            get = lambda n: new.get(n, self.secs[n])   # noqa: E731
            ks = {k for n in lost for _, e in self.near[n] for k in self.on.get(e, ())} | {k for e in closed for k in self.on.get(e, ())}
        out = {}
        for k in ks:
            if self.base[k] < INF:
                t = self.drive(self.blocks[k][1], get, closed)
                if t > self.base[k] + 1e-6:
                    out[k] = t
        return out

    def effect(self, closed):
        """{cut, late: residents; most: the longest added drive in minutes; who: {block: residents} of both groups}."""
        cut = late = 0
        most, who = 0.0, {}
        for k, t in self.close(closed).items():
            p, more = self.blocks[k][0], (t - self.base[k]) / 60
            if t == INF:
                cut += p
                who[k] = p
            else:
                most = max(most, more)
                if more >= LATE_MIN:
                    late += p
                    who[k] = p
        return {"cut": cut, "late": late, "most": most, "who": who}


def heading(R, e):
    a, b = R.poly[e][0], R.poly[e][-1]
    return math.atan2(b[1] - a[1], b[0] - a[0])


def around(R, lon, lat):
    cx, cy = int(lon / R.cell), int(lat / R.cell)
    return {i for dx in (-1, 0, 1) for dy in (-1, 0, 1) for i in R.grid.get((cx + dx, cy + dy), ())}


def closure(R, s):
    """{edge: [meters along it]} of a closure at a snapped point: its road and, on a divided road, the nearest roadway of the same class in the other direction."""
    e, out = s["edge"], {s["edge"]: [s["along"]]}
    if R.oneway[e]:
        lon, lat = s["pt"]
        beside = [p for i in around(R, lon, lat) if i != e and R.oneway[i] and R.cls[i] == R.cls[e] and math.cos(heading(R, i) - heading(R, e)) < -0.3
                  for p in [R._project(lon, lat, i)] if p["dist"] <= TWIN_M]
        if beside:
            t = min(beside, key=lambda p: (p["dist"], p["edge"]))
            out[t["edge"]] = [t["along"]]
    return out


def ambiguous(R, s, closed):
    """Whether another road passes close by without meeting this one: the inventory's point does not say which of the two the bridge carries."""
    ends = {int(n) for e in closed for n in (R.eu[e], R.ev[e])}
    lon, lat = s["pt"]
    return any(i not in closed and not ends & {int(R.eu[i]), int(R.ev[i])} and R._project(lon, lat, i)["dist"] <= AMBIGUOUS_M for i in around(R, lon, lat))


def flooded(R, flood_fc, bridges_fc):
    """{edge: [first, last]}: meters along each road that cutoff.py's flood case closes, from the start of its first closed stretch to the end of its last."""
    import exposure
    from shapely import STRtree, points
    smp = cutoff.samples(R)
    sfha, _ = exposure.flood_polygons(flood_fc)
    inside = exposure.points_in_polygons(sfha, smp[0], smp[1], STRtree(points(smp[0], smp[1])))
    shut = cutoff.flood_closures(R, smp, inside, cutoff.bridge_sets(R, bridges_fc)[0])
    return {e: [max(0.0, min(at) - cutoff.HALF_STEP), min(R.cum[e][-1], max(at) + cutoff.HALF_STEP)] for e, at in sorted(shut.items())}


def flood_block(N, flood):
    """The flood case as published: the closed roads (steps between their numbers, and the shares, in steps of 1/5000, of its two closed points) and its result."""
    at = lambda e, m: round(5000 * m / N.len[e]) if N.len[e] else 0   # noqa: E731  finer than a block's share, so that the two seldom tie; at most 5000, because the data standards read 9999 as "missing"
    r, edges = N.effect(flood), sorted(flood)
    own = sum(p for k, p in r["who"].items() if not N.ends(N.blocks[k][1], flood))
    return {"edge_step": [b - a for a, b in zip([0] + edges, edges)], "from": [at(e, flood[e][0]) for e in edges], "to": [at(e, flood[e][1]) for e in edges],
            "result": {"cut": r["cut"], "own_street": own, "late": r["late"], "most_min": round(r["most"], 1)}}


def road_name(raw):
    """{road, km, off} from the inventory's free text: "Off PR 156 KM 56.4" is a road beside PR-156 at km 56.4."""
    m = re.search(r"\bPR[ -]?(\d+)R?\b", raw)
    k = re.search(r"\bKM (\d+(?:\.\d+)?)", raw, re.I) or re.search(r"\b(\d+(?:\.\d+)?) KM\b", raw, re.I)
    return {"road": f"PR-{m.group(1)}" if m else None, "km": float(k.group(1)) if m and k else None, "off": bool(m and re.search(r"\boff\b", raw, re.I))}


def water(raw):
    """[kind, name] of the river or creek a bridge crosses, or None when the inventory does not name it."""
    m = re.fullmatch(r"(.+?) (River|Creek)", raw.strip())
    if not m or re.search(r"unnamed|unknown|no name|[^\w .']", m.group(1), re.I):
        return None
    return [m.group(2).lower(), " ".join("de" if w == "De" else ACCENTS.get(w, w) for w in m.group(1).split())]


def build(check=False):
    if not (ROOT / "cache" / "network" / "census_blocks_ids.json").exists():
        log("road_closures: the census block table is not in the cache (network.py writes it); nothing built")
        return 1 if check else 0
    import conditions
    R, blocks, block_barrio, muni_ids, muni_names, barrio_ids, _, flood_fc, bridges, _ = cutoff.inputs()
    g = json.loads((DATA / "gazetteer.json").read_text(encoding="utf-8"))
    kind = g["kinds"].index("hospital")
    hosp = [(x[0], x[2], x[1]) for x in g["items"] if x[3] == kind and conditions.named_hospital(x[0])]
    hs = [(n, s) for (n, _, _), s in zip(hosp, cutoff.network_snaps(R, [(lon, lat) for _, lon, lat in hosp])) if s]
    snaps = cutoff.network_snaps(R, [(lon, lat) for _, _, lon, lat in blocks])
    N = Net(R, [(b[1], s) for b, s in zip(blocks, snaps)], [s for _, s in hs])

    cw = json.loads((DATA / "geo" / "crosswalk.json").read_text(encoding="utf-8"))["units"]["barrio"]
    names = {r[0]: r for r in cw}
    pct = lambda s: round(1000 * s["along"] / N.len[s["edge"]]) if N.len[s["edge"]] else 0   # noqa: E731
    keep = sorted((k for k, t in enumerate(N.base) if t < INF), key=lambda k: (snaps[k]["edge"], snaps[k]["along"], blocks[k][0]))
    used = sorted({block_barrio[k] for k in keep})
    at = {b: i for i, b in enumerate(used)}
    edges = [snaps[k]["edge"] for k in keep]

    rows, seen, notes = [], {}, collections.Counter()
    for f in sorted((f for f in bridges["features"] if f["properties"]["type"] == "Bridge"), key=lambda f: f["properties"]["sn"]):
        p = f["properties"]
        notes["bridges"] += 1
        s = R.snap(*f["geometry"]["coordinates"][:2], BRIDGE_SNAP_M)
        if not s:
            notes["no_road"] += 1
            continue
        closed = closure(R, s)
        if p["sn"] not in EVENTS and ambiguous(R, s, closed):
            notes["ambiguous"] += 1
            continue
        r = N.effect(closed)
        notes["tested"] += 1
        notes["cut_someone"] += r["cut"] > 0
        notes["delay_someone"] += r["late"] > 0
        by = collections.Counter()
        for k, n in r["who"].items():
            by[block_barrio[k]] += n
        sig = (r["cut"], r["late"], round(r["most"], 1), tuple(sorted(by.items())))
        if p["sn"] not in EVENTS and (sig in seen or not (r["cut"] or r["late"])):
            notes["same_result"] += sig in seen
            continue
        seen[sig] = p["sn"]
        rows.append({"id": p["sn"], **road_name(p["name"]), "over": water(p["x"]), "municipio": p["municipio"], "geoid": p["geoid"], "at": [round(s["pt"][0], 5), round(s["pt"][1], 5)],
                     "cut": r["cut"], "late": r["late"], "most_min": round(r["most"], 1), "barrio": at[max(sorted(by), key=by.get)] if by else None})
    listed = {k: [r["id"] for r in sorted((r for r in rows if r[k]), key=lambda r: (-r[k], r["id"]))[:LISTED]] for k in ("cut", "late")}
    shown = set(EVENTS) | set(listed["cut"]) | set(listed["late"])
    pop = [blocks[k][1] for k in keep]
    base = [N.base[k] / 60 for k in keep]
    raw = (DATA / "roads.bin").read_bytes()
    out = {
        "as_of": date.today().isoformat()[:7],
        "what": "Where residents (2020 Census blocks) and hospitals join the road graph (roads.bin), to close any road in the browser; and the bridges whose closure, alone, changes the most; and the roads in FEMA's 1% annual chance flood area, closed at once (estimate)",
        "source_ids": ["osm", "fhwa_nbi", "fema_nfhl", "census_tiger"],
        "roads": {"edges": R.n_edges, "sha256": hashlib.sha256(raw).hexdigest()[:16]},
        "late_min": LATE_MIN,
        "residents": sum(pop), "residents_left_out": sum(b[1] for b in blocks) - sum(pop),
        "base_min": {"mean": round(float(np.average(base, weights=pop)), 1), "over_30": sum(p for p, t in zip(pop, base) if t > 30)},
        "hospitals": [[n, s["edge"], pct(s)] for n, s in hs],
        "barrios": [[names[b][2], b[:5]] for b in used],
        "municipios": dict(zip(muni_ids, muni_names)),
        "people": {"edge_step": [b - a for a, b in zip([0] + edges, edges)], "along": [pct(snaps[k]) for k in keep], "residents": pop, "barrio": [at[block_barrio[k]] for k in keep]},
        "bridges": sorted((r for r in rows if r["id"] in shown), key=lambda r: r["id"]),
        "listed": listed, "events": list(EVENTS), "flood": flood_block(N, flooded(R, flood_fc, bridges)), "notes": dict(notes),
    }
    if check:
        old = header.bare(json.loads(OUT.read_text(encoding="utf-8")))
        strip = lambda d: {k: v for k, v in d.items() if k not in ("built", "as_of", "source_ids")}   # noqa: E731
        same = strip(old) == strip(json.loads(json.dumps(out)))
        log(f"road_closures: the published file {'is current' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.0f} KB): {len(keep):,} blocks, {len(hs)} hospitals, {dict(notes)}")
    log(f"  drive to a hospital: {out['base_min']}")
    log(f"  flood: {len(out['flood']['from']):,} roads closed, {out['flood']['result']}")
    for k in ("cut", "late"):
        for i in listed[k]:
            r = next(r for r in rows if r["id"] == i)
            log(f"  {k:4s} {r['cut']:6,d} {r['late']:6,d} +{r['most_min']:4.1f} min  {r['id']} {r['road']} {r['km']} off={r['off']} {r['over']} {r['municipio']}, {out['barrios'][r['barrio']][0]}")
    for i in EVENTS:
        r = next(r for r in rows if r["id"] == i)
        log(f"  event {i}: {r['cut']} cut off, {r['late']} delayed, up to +{r['most_min']} min, {r['municipio']}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="build again and compare with the published file")
    return build(ap.parse_args(argv).check)


if __name__ == "__main__":
    raise SystemExit(main())
