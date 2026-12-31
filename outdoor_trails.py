"""Hiking trails as lines: the USDA Forest Service's trails of El Yunque and the hiking routes and named paths of OpenStreetMap (docs/outdoor-spots.md).

    python outdoor_trails.py            build site/data/outdoor_trails.geojson from the cache (reads the two sources when nothing is cached)
    python outdoor_trails.py --refresh  read the two sources again
    python outdoor_trails.py --check    exit 1 when the published file is not what the cache gives

Two open sources, kept apart by the field `s`:

  1  USDA Forest Service, National Forest System Trails (public domain): the trails the agency manages in El Yunque National Forest. One feature per trail number (a stub with no length is left out),
     with the agency's own name, length in miles, trail class, surface and typical grade.
  2  OpenStreetMap (ODbL): the relations that volunteers tagged as a hiking or walking route, and the ways tagged highway=path that carry a name. A route or path that
     runs along a Forest Service trail is not drawn twice: the Forest Service trail keeps the id of the OpenStreetMap route as a cross-check (`osm`).

Left out of OpenStreetMap: anything tagged access=private or access=no, ways with the TIGER import's tags (roads of the 2000s Census files, often named farm roads), tracks,
sidewalks, steps and paths named as a street. The length of an OpenStreetMap feature is worked out here from its line; the Forest Service's length is the agency's own figure.

A line does not show that a trail is open, maintained, legal to enter or safe. Nobody at the observatory walked one.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

import requests
from shapely.geometry import LineString, MultiLineString, Point, shape
from shapely.strtree import STRtree

import housing_series as hs
import header
from outdoor_spots import PHOTO_NONE, meters, photos

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "outdoor_trails"
OUT = hs.OUT
OUT_LAYER = OUT / "outdoor_trails.geojson"
log = hs.log

USFS = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_TrailNFSPublish_01/MapServer/0/query"
USFS_Q = {"where": "1=1", "geometry": "-67.5,17.6,-65.1,18.6", "geometryType": "esriGeometryEnvelope", "inSR": "4326", "spatialRel": "esriSpatialRelIntersects",
          "outFields": "trail_no,trail_name,trail_type,gis_miles,trail_class,trail_surface,typical_trail_grade,accessibility_status", "outSR": "4326", "f": "geojson"}
OVERPASS = "https://overpass-api.de/api/interpreter"
QUERY = ('[out:json][timeout:150];area["ISO3166-2"="US-PR"]->.pr;(relation["route"~"^(hiking|foot)$"](area.pr);'
         'way["highway"="path"]["name"](area.pr););out geom;')
FLOOR_USFS, FLOOR_OSM = 10, 30     # fewer than this means a source changed: stop
SAME_M, SAME_SHARE = 60, 0.8       # an OpenStreetMap line with this share of its points within SAME_M of a Forest Service trail is the same trail
MIN_M = 100                        # a named path shorter than this is a doorway, not a trail
TOL = 0.00003                      # simplification, about 3 m
CLOSED = {"private", "no"}
STREET = re.compile(r"^(calle|callej[oó]n|carr\.?|carretera|avenida|ave\.?|pr-?\s?\d)\b|\b(drive|street|road|avenue|boulevard)$", re.I)   # a named path that is a street, not a trail


def length_m(lines):
    return sum(meters(a, b) for l in lines for a, b in zip(l, l[1:]))


def fetch(refresh=False):
    """{'read', 'usfs': GeoJSON features, 'osm': Overpass elements, 'osm_base'}, cached in cache/outdoor_trails/."""
    p = CACHE / "sources.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    ua = {"User-Agent": "pr-data-observatory (outdoor_trails.py)"}
    log("  USDA Forest Service trails ...")
    u = requests.get(USFS, params=USFS_Q, headers=ua, timeout=120)
    u.raise_for_status()
    u = u.json()
    if u.get("error") or u.get("exceededTransferLimit"):
        raise SystemExit(f"outdoor_trails: the Forest Service answered {u.get('error') or 'with a cut list'}")
    log("  OpenStreetMap (Overpass) ...")
    o = requests.post(OVERPASS, data={"data": QUERY}, headers=ua, timeout=300)
    o.raise_for_status()
    o = o.json()
    out = {"read": date.today().isoformat(), "usfs": u["features"], "osm": o["elements"], "osm_base": o.get("osm3s", {}).get("timestamp_osm_base", "")[:10]}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def lines_of(geom):
    return [geom["coordinates"]] if geom["type"] == "LineString" else list(geom["coordinates"])


def usfs_of(feats):
    """One row per trail number: the agency's pieces of one trail joined, its miles added."""
    by = {}
    for f in feats:
        p = f["properties"]
        if p.get("trail_type") not in (None, "TERRA") or not f.get("geometry"):
            continue
        r = by.setdefault(str(p["trail_no"]), {"no": str(p["trail_no"]), "name": " ".join(p["trail_name"].split()), "mi": 0.0, "lines": [], "cls": set(), "surface": set(), "grade": set()})
        r["mi"] += float(p.get("gis_miles") or 0)
        r["lines"] += [[(x, y) for x, y, *_ in l] for l in lines_of(f["geometry"]) if len(l) > 1]
        for k, a in (("cls", "trail_class"), ("surface", "trail_surface"), ("grade", "typical_trail_grade")):
            if p.get(a) not in (None, "", "N/A"):
                r[k].add(str(p[a]))
    return [r for r in by.values() if r["lines"] and (r["mi"] >= 0.005 or length_m(r["lines"]) >= 10)]   # a stub of a few meters with no length is not a trail to draw


def osm_of(elements):
    """The hiking routes (relations) and the named paths that no route holds: [{'id', 'kind', 'name', 'tags', 'lines'}]."""
    out, in_route = [], set()
    for e in elements:
        if e["type"] != "relation":
            continue
        t = e.get("tags", {})
        ways = [m for m in e.get("members", []) if m["type"] == "way" and m.get("geometry")]
        in_route.update(m["ref"] for m in ways)
        if not t.get("name") or t.get("access") in CLOSED or not ways:
            continue
        out.append({"id": f"relation/{e['id']}", "kind": "route", "name": " ".join(t["name"].split()), "tags": t, "lines": [[(g["lon"], g["lat"]) for g in m["geometry"]] for m in ways]})
    named = {}
    for e in elements:
        t = e.get("tags", {})
        if e["type"] != "way" or e["id"] in in_route or t.get("access") in CLOSED or any(k.startswith("tiger:") for k in t) or not e.get("geometry") or STREET.search(t.get("name", "").strip()):
            continue
        line = [(g["lon"], g["lat"]) for g in e["geometry"]]
        key = (" ".join(t["name"].split()), round(line[0][0], 1), round(line[0][1], 1))   # one name in one place: a path mapped in several pieces
        r = named.setdefault(key, {"id": f"way/{e['id']}", "kind": "path", "name": key[0], "tags": t, "lines": []})
        r["lines"].append(line)
    return out + [r for r in named.values() if length_m(r["lines"]) >= MIN_M]


def assemble(src):
    usfs, osm = usfs_of(src["usfs"]), osm_of(src["osm"])
    if len(usfs) < FLOOR_USFS or len(osm) < FLOOR_OSM:
        raise SystemExit(f"outdoor_trails: {len(usfs)} Forest Service trails and {len(osm)} OpenStreetMap features: a source changed")
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    mun = [(f["properties"]["municipality"], f["properties"]["GEOID"], shape(f["geometry"])) for f in mfc["features"]]
    tree = STRtree([g for *_, g in mun])

    def place(lines):
        g = MultiLineString(lines)
        pt = g.interpolate(0.5, normalized=True) if len(lines) == 1 else max((LineString(l) for l in lines), key=lambda l: l.length).interpolate(0.5, normalized=True)
        hit = [mun[i] for i in tree.query(pt) if mun[i][2].covers(pt)] or [mun[int(tree.nearest(pt))]]
        return hit[0][0], hit[0][1]

    def geom(lines):
        ls = [list(LineString(l).simplify(TOL).coords) for l in lines if len(l) > 1]
        ls = [[[round(x, 5), round(y, 5)] for x, y in l] for l in ls]
        return {"type": "LineString", "coordinates": ls[0]} if len(ls) == 1 else {"type": "MultiLineString", "coordinates": ls}

    forest = [MultiLineString(r["lines"]) for r in usfs]
    ftree = STRtree(forest)
    deg = SAME_M / 111320
    same, feats = {}, []
    pics = photos("trail:", {f"usfs/{r['no']}" for r in usfs})
    for r in osm:   # an OpenStreetMap line that runs along a Forest Service trail is that trail: kept as its cross-check, not drawn twice
        pts = [p for l in r["lines"] for p in l]
        near = {}
        for x, y in pts:
            pt = Point(x, y)
            i = int(ftree.nearest(pt))
            if forest[i].distance(pt) <= deg:
                near[i] = near.get(i, 0) + 1
        if near and sum(near.values()) / len(pts) >= SAME_SHARE:
            r["same"] = max(near, key=near.get)
            if r["kind"] == "route" or r["same"] not in same:
                same[r["same"]] = r
    for i, r in enumerate(sorted(usfs, key=lambda r: r["name"])):
        j = usfs.index(r)
        m, g = place(r["lines"])
        o = same.get(j)
        mi = round(r["mi"], 2) or round(length_m(r["lines"]) / 1609.344, 2)
        feats.append({"type": "Feature", "geometry": geom(r["lines"]), "properties": {
            "s": 1, "id": f"usfs/{r['no']}", "name": r["name"], "no": r["no"], "mi": mi, "km": round(mi * 1.609344, 2), "municipio": m, "geoid": g,
            "cls": "/".join(sorted(r["cls"])) or None, "surface": "; ".join(sorted(r["surface"])).capitalize() or None, "grade": "; ".join(sorted(r["grade"])) or None,
            "osm": o["id"] if o else None, "osm_name": o["name"] if o else None, **pics.get(f"usfs/{r['no']}", PHOTO_NONE)}})
    for r in sorted((r for r in osm if "same" not in r), key=lambda r: (r["name"], r["id"])):
        m, g = place(r["lines"])
        t = r["tags"]
        feats.append({"type": "Feature", "geometry": geom(r["lines"]), "properties": {
            "s": 2, "id": r["id"], "name": r["name"], "kind": r["kind"], "km": round(length_m(r["lines"]) / 1000, 2), "municipio": m, "geoid": g,
            "surface": t.get("surface"), "sac_scale": t.get("sac_scale"), "visibility": t.get("trail_visibility"), "operator": t.get("operator"), "access": t.get("access")}})
    P = [f["properties"] for f in feats]
    F, O = [p for p in P if p["s"] == 1], [p for p in P if p["s"] == 2]
    notes = {"read": src["read"], "osm_base": src["osm_base"], "trails": len(P), "municipios": len({p["geoid"] for p in P}),
             "usfs": len(F), "usfs_stubs_left_out": len({str(f["properties"]["trail_no"]) for f in src["usfs"]}) - len(usfs), "usfs_mi": round(sum(p["mi"] for p in F), 1), "usfs_km": round(sum(p["km"] for p in F), 1), "usfs_in_osm": sum(1 for p in F if p["osm"]),
             "osm": len(O), "osm_routes": sum(1 for p in O if p["kind"] == "route"), "osm_paths": sum(1 for p in O if p["kind"] == "path"), "osm_km": round(sum(p["km"] for p in O), 1),
             "photos": sum(1 for p in F if p.get("photo")), "osm_same_as_usfs": sum(1 for r in osm if "same" in r), "same_within_m": SAME_M,
             "source": "outdoor_trails.py: USDA Forest Service National Forest System Trails and OpenStreetMap hiking routes and named paths"}
    return {"type": "FeatureCollection", "vintage": src["read"], "as_of": src["read"], "notes": notes, "features": feats}


def build(refresh=False, check=False):
    if check and not (CACHE / "sources.json").exists():
        print("outdoor_trails: nothing cached in cache/outdoor_trails/: run python outdoor_trails.py first")
        return 1
    layer = assemble(fetch(refresh and not check))
    n = layer["notes"]
    log(f"outdoor_trails: {n['usfs']} Forest Service trails ({n['usfs_mi']} mi, {n['usfs_in_osm']} also in OpenStreetMap) and {n['osm']} OpenStreetMap features "
        f"({n['osm_routes']} routes, {n['osm_paths']} named paths, {n['osm_km']} km) in {n['municipios']} municipios")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python outdoor_trails.py")
            return 1
        print(f"{OUT_LAYER.name} matches the cache")
        return 0
    OUT_LAYER.write_text(json.dumps({"built": date.today().isoformat(), **layer}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
