"""The shaking of the strongest earthquakes around Puerto Rico as a map layer (decision 121): USGS ShakeMap intensity, in bands of the Modified Mercalli
Intensity scale, for every earthquake of magnitude 5 or more in the box of environment_series.py that has a ShakeMap (21 in 2026-12: 18 since 2010, and the
1918, 1920 and 1943 earthquakes, which USGS's ShakeMap Atlas rebuilt from historical reports and a model).

Source:
  USGS ComCat earthquake catalog, FDSN event web service (https://earthquake.usgs.gov/fdsnws/event/1/), and each event's preferred ShakeMap product (a
  ShakeMap 4 product when there is one): the intensity contours (cont_mmi.json; cont_mi.json for an older ShakeMap 3) and the intensity grid
  (coverage_mmi_medium_res.covjson; grid.xml for ShakeMap 3). No key, US Government work (public domain).

Method:
  The contours at the half steps (3.5, 4.5, ... 8.5) and the edge of the grid are turned into polygons (shapely's polygonize). A polygon between two
  contours takes the whole intensity between them (between 5.5 and 6.5: VI); one inside or outside a single contour (the strongest band, or the weakest)
  takes the side the grid's value at its inner point is on. Bands below IV are not kept (felt by few); IX or more is one band. Each band is simplified to
  about 400 m (0.004 degrees), finer than the grid (about 1.8 km).

Output:
  site/data/shakemap.geojson   polygons with e (USGS event id) and c (the intensity, 4 to 9, 9 meaning IX or more), the bands of one event from the weakest
                               to the strongest (drawn on top); "events": one row per event, newest first: id, m (magnitude), t (UTC date), mx (the
                               strongest band), a (1: a ShakeMap Atlas map, rebuilt from historical reports), v (the ShakeMap's version).

  python shakemap.py              # build from the cache (reads what is not cached yet)
  python shakemap.py --refresh    # read the list of events again and any ShakeMap with a newer version, then build
  python shakemap.py --check      # rebuild in memory from the cache and compare with the published file
"""
import json
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import requests
from shapely.geometry import box, mapping, shape
from shapely.ops import polygonize, unary_union

import environment_series as es
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "shakemap"
OUT = ROOT / "site" / "data" / "shakemap.geojson"
URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
BOX = es.QUAKE_BOX
MIN_MAG, LOW, TOP, TOL = 5, 4, 9, 0.004
DEFAULT = "pr2020007007"   # the map's first choice: the magnitude 6.4 of 2020-01-07, the strongest of the instrumental record
UA = {"User-Agent": "pr-data-observatory (FPR) shakemap.py"}
MED = "download/coverage_mmi_medium_res.covjson"


def log(*a):
    print(*a, file=sys.stderr)


def get(url, params=None, binary=False):
    for attempt in range(4):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=(30, 300))
            r.raise_for_status()
            time.sleep(0.3)
            return r.content if binary else r.json()
        except requests.RequestException as e:
            if attempt == 3:
                raise SystemExit(f"shakemap: {url} failed: {e}")
            time.sleep(5 * (attempt + 1))


def cached(path, fetch, refresh=False, offline=False):
    if path.exists() and not refresh:
        return path.read_bytes()
    if offline:
        raise SystemExit(f"shakemap --check: {path.name} is not in the cache")
    b = fetch()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b)
    return b


def event_list(refresh=False, offline=False):
    p = {"format": "geojson", "eventtype": "earthquake", "minmagnitude": MIN_MAG, "starttime": "1900-01-01", "producttype": "shakemap", "orderby": "time", **BOX}
    b = cached(CACHE / "events.json", lambda: get(URL, p, binary=True), refresh, offline)
    return json.loads(b)["features"]


def product(eid, refresh=False, offline=False):
    """The ShakeMap used: the preferred one with an intensity grid of ShakeMap 4, else the preferred one."""
    d = json.loads(cached(CACHE / f"{eid}_detail.json", lambda: get(URL, {"eventid": eid, "format": "geojson"}, binary=True), refresh, offline))
    sms = d["properties"]["products"]["shakemap"]
    return next((s for s in sms if MED in s["contents"]), sms[0])


def grid(eid, sm, offline=False):
    """The intensity grid: latitudes, longitudes (both increasing) and the values, latitude by longitude."""
    c = sm["contents"]
    v = sm["properties"].get("version", "")
    if MED in c:
        cov = json.loads(cached(CACHE / f"{eid}_v{v}_mmi_med.covjson", lambda: get(c[MED]["url"], binary=True), offline=offline))
        ax = cov["domain"]["axes"]
        x = np.linspace(ax["x"]["start"], ax["x"]["stop"], ax["x"]["num"])
        y = np.linspace(ax["y"]["start"], ax["y"]["stop"], ax["y"]["num"])
        g = np.array(cov["ranges"]["MMI"]["values"], dtype=float).reshape(len(y), len(x))
        if y[0] > y[-1]:
            y, g = y[::-1], g[::-1]
        return y, x, g
    t = cached(CACHE / f"{eid}_v{v}_grid.xml", lambda: get(c["download/grid.xml"]["url"], binary=True), offline=offline).decode("utf-8")
    names = re.findall(r'<grid_field index="(\d+)" name="(\w+)"', t)
    col = {n: int(i) - 1 for i, n in names}
    a = np.array(t.split("<grid_data>")[1].split("</grid_data>")[0].split(), dtype=float).reshape(-1, len(names))
    x, y = np.unique(a[:, col["LON"]]), np.unique(a[:, col["LAT"]])
    g = np.full((len(y), len(x)), np.nan)
    g[np.searchsorted(y, a[:, col["LAT"]]), np.searchsorted(x, a[:, col["LON"]])] = a[:, col["MMI"]]
    return y, x, g


def contours(eid, sm, offline=False):
    """The contours at the half steps, by level: {5.5: geometry, ...}."""
    c = sm["contents"]
    v = sm["properties"].get("version", "")
    key = "download/cont_mmi.json" if "download/cont_mmi.json" in c else "download/cont_mi.json"
    fs = json.loads(cached(CACHE / f"{eid}_v{v}_{key.split('/')[1]}", lambda: get(c[key]["url"], binary=True), offline=offline))["features"]
    lv = {}
    for f in fs:
        L = float(f["properties"]["value"])
        if abs(L % 1 - .5) < 1e-6 and f["geometry"]:
            lv.setdefault(L, []).append(shape(f["geometry"]))
    return {L: unary_union(v) for L, v in lv.items()}


def grid_value(y, x, g):
    """Bilinear interpolation on the regular grid g[y, x] (numpy only: the build and the tests have no scipy). Points outside take the nearest edge."""
    y, x, g = np.asarray(y, float), np.asarray(x, float), np.asarray(g, float)
    if y[0] > y[-1]:
        y, g = y[::-1], g[::-1]
    if x[0] > x[-1]:
        x, g = x[::-1], g[:, ::-1]

    def at(pts):
        out = []
        for py, px in pts:
            i = int(np.clip(np.searchsorted(y, py) - 1, 0, len(y) - 2))
            j = int(np.clip(np.searchsorted(x, px) - 1, 0, len(x) - 2))
            ty = min(max((py - y[i]) / (y[i + 1] - y[i]), 0.0), 1.0)
            tx = min(max((px - x[j]) / (x[j + 1] - x[j]), 0.0), 1.0)
            out.append((1 - ty) * ((1 - tx) * g[i, j] + tx * g[i, j + 1]) + ty * ((1 - tx) * g[i + 1, j] + tx * g[i + 1, j + 1]))
        return np.array(out)
    return at


def bands(y, x, g, lv):
    """{intensity: polygon} from the contours and the grid (the module's docstring)."""
    fi = grid_value(y, x, g)
    edge = box(float(x.min()), float(y.min()), float(x.max()), float(y.max()))
    out = {}
    for poly in polygonize(unary_union([edge.boundary] + list(lv.values()))):
        pt = poly.representative_point()
        touch = sorted(L for L, ln in lv.items() if poly.boundary.intersection(ln.buffer(1e-7)).length > 1e-6)
        if len(touch) >= 2:
            c = int(touch[0] + .5)
        elif touch:
            v = float(fi([[pt.y, pt.x]])[0])
            c = int(touch[0] + .5) if v > touch[0] else int(touch[0] - .5)
        else:
            c = int(np.floor(float(fi([[pt.y, pt.x]])[0]) + .5))
        if c >= LOW:
            out.setdefault(min(c, TOP), []).append(poly)
    return {c: unary_union(ps).simplify(TOL, preserve_topology=True) for c, ps in out.items()}


def rounded(gj, nd=4):
    if isinstance(gj, (list, tuple)):
        if gj and isinstance(gj[0], (int, float)):
            return [round(v, nd) for v in gj]
        return [rounded(v, nd) for v in gj]
    if isinstance(gj, dict):
        return {k: rounded(v, nd) if k == "coordinates" else v for k, v in gj.items()}
    return gj


def build(refresh=False, offline=False):
    evs = event_list(refresh, offline)
    feats, rows = [], []
    for e in sorted(evs, key=lambda f: -f["properties"]["time"]):
        eid, p = e["id"], e["properties"]
        sm = product(eid, refresh, offline)
        y, x, g = grid(eid, sm, offline)
        bs = bands(y, x, g, contours(eid, sm, offline))
        if not bs:
            log(f"  {eid}: no band of IV or more, left out")
            continue
        for c in sorted(bs):
            feats.append({"type": "Feature", "geometry": rounded(mapping(bs[c])), "properties": {"e": eid, "c": c}})
        t = datetime(1970, 1, 1, tzinfo=timezone.utc) + timedelta(milliseconds=p["time"])   # before 1970 too (fromtimestamp fails on Windows)
        rows.append({"id": eid, "m": round(p["mag"], 1), "t": t.strftime("%Y-%m-%d"), "mx": max(bs), "a": 1 if sm["source"] == "atlas" else 0, "v": sm["properties"].get("version", "")})
        log(f"  {eid} M{p['mag']} {t:%Y-%m-%d}: bands {sorted(bs)}")
    if DEFAULT not in {r["id"] for r in rows}:
        raise SystemExit(f"shakemap: {DEFAULT} (the map's first choice) is missing")
    return {"type": "FeatureCollection", "source": "usgs_shakemap", "vintage": rows[0]["t"], "as_of": rows[0]["t"],
            "notes": {"events": len(rows), "min_mag": MIN_MAG, "default": DEFAULT, "atlas": sum(r["a"] for r in rows), "bands": [LOW, TOP]},
            "events": rows, "features": feats}


def dump(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n"


def main(argv):
    if "--check" in argv:
        doc = build(offline=True)
        same = OUT.exists() and header.same_text(OUT.read_text(encoding="utf-8"), dump(doc))
        print("shakemap.geojson " + ("same" if same else "DIFFERS"))
        return 0 if same else 1
    doc = build(refresh="--refresh" in argv)
    OUT.write_text(dump(doc), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name}: {doc['notes']['events']} earthquakes, {len(doc['features'])} bands, {OUT.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
