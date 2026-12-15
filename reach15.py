"""The timetable of the 15-minute reach page (reach-15.html): every bus, train and ferry hop that leaves between 5:00 and 5:15 p.m. on a typical weekday.

  python reach15.py            write site/data/reach15.json from files already in site/data (no network); only when the content changed
  python reach15.py --check    rebuild and exit 1 when the published file differs (the date aside; nothing written)
  python reach15.py --as-of 2026-12-02

Inputs, all in site/data and all rewritten by the nightly transit refresh (refresh_network.py), so this file follows the feeds with no download of its own:
  trips.json       the weekday trips of every operator, with the seconds after midnight at each stop (trip_paths.py, format 2). A "typical weekday" is the
                   Wednesday of each feed, or the first weekday it serves (network.parse_gtfs).
  transport.json   the position of each scheduled stop (ids "gtfs:<operator>:<stop_id>").
  operators.json   each operator's feed end date. Only operators whose timetable has not ended on as_of count (access.feed_current, the rule of the
                   exposure series and of transit-reach.html): ATI (AMA buses, Tren Urbano, ferries) and every municipal system with a current GTFS feed.
  municipios.geojson  the outlines of the metro municipios (METRO), joined into the area where the page lets a visitor start.

Output, site/data/reach15.json (read by site/js/reach15.js and site/js/reach15_page.js):
  as_of        the day the current feeds were picked (YYYY-MM-DD); start "17:00", minutes 15
  operators    [[id, short name, trips in the window], ...] of the operators with a hop in the window
  stops        [[lng, lat], ...] of the stops the window uses
  connections  [[from stop, to stop, departure s, arrival s, trip], ...] sorted by departure; seconds from the window start. A connection is one hop
               of a trip between consecutive stops; only hops that leave inside the window are kept, since a later one cannot help a 15-minute trip.
  footpaths    [[stop, stop, seconds], ...] for stops within FOOT_M of each other in a straight line, times DETOUR, at walking speed; each pair once
  systems      [[municipio, status, trips in the window], ...] for each METRO municipio: its own bus system's timetable is "current", "ended" (its feed's
               end date has passed), "none" (it reports a system to the National Transit Database but publishes no timetable) or null (no system on file)
  area         {"municipios": METRO, "bbox": [w, s, e, n], "outline": [[[[lng, lat], ...]]]}: the metro area (a MultiPolygon's coordinates, simplified)
The hops cover all of Puerto Rico (a trip that starts in the metro area can leave it); the page lets a visitor start only inside the area.
"""
import argparse
import json
import math
import sys
import unicodedata
from datetime import date
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

import access
import place_codes

DATA = Path(__file__).resolve().parent / "site" / "data"
OUT = "reach15.json"
START = 17 * 3600          # 5:00 p.m.
MINUTES = 15
WALK_MS = 4.8 / 3.6        # the walking speed of the page (site/js/reach15.js)
FOOT_M = 250               # transfers between stops within 250 m in a straight line (network.TRANSFER_M) ...
DETOUR = 1.25              # ... times this, for the streets
SIMPLIFY_DEG = 0.0008      # about 85 m: the outline is a guide on the map, not a boundary used in a count

# The San Juan metro area of this page: the municipios where the ATI's buses or Tren Urbano stop (transport.json, 2026-12-02), without the island
# ferry terminals (Ceiba, Vieques, Culebra). It is the area the public timetable serves, which is what the page compares. It is narrower than the
# Census Bureau's San Juan-Bayamón-Caguas metropolitan statistical area (41 municipios), most of which no timetabled route reaches.
METRO = ["San Juan", "Bayamón", "Carolina", "Guaynabo", "Cataño", "Trujillo Alto", "Toa Baja", "Loíza", "Canóvanas", "Caguas"]


def load(name, data_dir):
    return json.loads((data_dir / name).read_text(encoding="utf-8"))


def _key(s):
    return "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c)).lower().replace("municipality of ", "").strip()


def metro_systems(ops, current, per_op):
    """The municipal bus system of each metro municipio and whether it adds trips to the window (read by the page's text)."""
    out = []
    for m in METRO:
        o = next((o for o in ops if o.get("type") == "municipal" and _key(o.get("municipality") or o.get("short")) == _key(m)), None)
        if o is None:
            out.append([m, None, 0])
            continue
        st = "current" if o["id"] in current else "none" if o["feed"].get("status") == "none" else "ended"
        out.append([m, st, per_op.get(o["id"], 0)])
    return out


def metro_area(data_dir):
    fc = load("municipios.geojson", data_dir)
    geoms = {f["properties"].get("municipality"): shape(f["geometry"]) for f in fc["features"]}
    missing = [m for m in METRO if m not in geoms]
    if missing:
        raise SystemExit(f"municipios.geojson has no outline for {missing}")
    u = unary_union([geoms[m] for m in METRO]).simplify(SIMPLIFY_DEG)
    coords = mapping(u)["coordinates"]
    if u.geom_type == "Polygon":
        coords = [coords]
    outline = [[[[round(x, 5), round(y, 5)] for x, y in ring] for ring in poly] for poly in coords]
    return {"municipios": METRO, "bbox": [round(v, 5) for v in u.bounds], "outline": outline}


def build(data_dir=DATA, as_of=None):
    as_of = as_of or date.today()
    trips_doc = load("trips.json", data_dir)
    ops = load("operators.json", data_dir)
    current = access.current_operators(ops["operators"], as_of)
    names = {o["id"]: o.get("short") or o["name"] for o in ops["operators"]}
    pos = {f["id"]: (f["lng"], f["lat"]) for f in load("transport.json", data_dir) if f.get("source") in ("ati_gtfs", "muni_gtfs")}
    t0, t1 = START, START + MINUTES * 60

    conns, used, per_op = [], {}, {}
    trips = [t for t in trips_doc["trips"] if t["o"] in current]
    trips.sort(key=lambda t: (t["o"], t["r"], t["t"][0], t["k"]))
    for k, t in enumerate(trips):
        stops = trips_doc["path_stops"][t["k"]]   # the stop at each position of t["s"], in travel order
        if len(stops) != len(t["t"]):
            continue
        hit = False
        for (a, dep), (b, arr) in zip(zip(stops, t["t"]), zip(stops[1:], t["t"][1:])):
            if a == b or a not in pos or b not in pos or not (t0 <= dep <= t1) or arr < dep:
                continue
            conns.append([used.setdefault(a, len(used)), used.setdefault(b, len(used)), dep - t0, arr - t0, k])
            hit = True
        if hit:
            per_op[t["o"]] = per_op.get(t["o"], 0) + 1
    conns.sort(key=lambda c: (c[2], c[3], c[4]))
    trip_ids = {}   # number the trips that have a hop 0, 1, 2... in order of first departure, so the file is small and stable
    for c in conns:
        c[4] = trip_ids.setdefault(c[4], len(trip_ids))
    conns.sort(key=lambda c: (c[2], c[3], c[4]))

    stops = [None] * len(used)
    for sid, i in used.items():
        stops[i] = [round(pos[sid][0], 5), round(pos[sid][1], 5)]
    foot = []
    order = sorted(range(len(stops)), key=lambda i: stops[i][1])   # by latitude: compare only stops within FOOT_M north-south
    dlat = FOOT_M / 110574
    for n, i in enumerate(order):
        x1, y1 = stops[i]
        kx = math.cos(math.radians(y1)) * 111320
        for j in order[n + 1:]:
            x2, y2 = stops[j]
            if y2 - y1 > dlat:
                break
            d = math.hypot((x2 - x1) * kx, (y2 - y1) * 110574)
            if d <= FOOT_M:
                foot.append([min(i, j), max(i, j), round(d * DETOUR / WALK_MS)])
    foot.sort()

    return place_codes.apply(OUT, {"as_of": as_of.isoformat(), "start": f"{START // 3600:02d}:{START // 60 % 60:02d}", "minutes": MINUTES,
            "day": "typical weekday (the Wednesday of each feed, or its first weekday)",
            "operators": [[o, names.get(o, o), n] for o, n in sorted(per_op.items(), key=lambda kv: (kv[0] != "ati", -kv[1], kv[0]))],
            "trips": len(trip_ids), "stops": stops, "connections": conns, "footpaths": foot,
            "systems": metro_systems(ops["operators"], current, per_op), "area": metro_area(data_dir)})   # with the code of each municipio (place_codes.py)


def same(a, b):
    """The same timetable and area, whatever the day it was picked on."""
    strip = lambda d: {k: v for k, v in d.items() if k not in ("as_of", "built", "source_ids")}   # built and source_ids: the header (header.py)
    return strip(a) == strip(json.loads(json.dumps(b)))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="exit 1 when the published file differs from a rebuild (the date aside)")
    ap.add_argument("--as-of", type=date.fromisoformat)
    a = ap.parse_args(argv)
    path = DATA / OUT
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
    doc = build(DATA, a.as_of or (date.fromisoformat(old["as_of"]) if a.check and old else None))
    if not doc["connections"]:
        raise SystemExit("no hop leaves in the window: not writing an empty timetable")
    if a.check:
        if old is None or not same(old, doc):
            sys.exit(f"{OUT} is out of date: run python reach15.py")
        print(f"{OUT} is current")
        return
    if old is not None and same(old, doc):
        print(f"  {OUT} unchanged")
        return
    path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"  wrote {OUT}: {doc['as_of']} {doc['start']} +{doc['minutes']} min, {doc['trips']} trips of {len(doc['operators'])} operators, "
          f"{len(doc['connections'])} hops, {len(doc['stops'])} stops, {len(doc['footpaths'])} footpaths")


if __name__ == "__main__":
    main()
