"""Outdoor spots: the waterfalls, river pools (charcos), caves and trails that hikepr.com lists (docs/outdoor-spots.md).

    python outdoor_spots.py            # read the sources if cache/outdoor_spots/ is empty, then build site/data/outdoor_spots.geojson
    python outdoor_spots.py --refresh  # read them again
    python outdoor_spots.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

Three sources, no key:
  - hikepr.com, the list itself: https://hikepr.com/ loads spots.js, whose window.SPOTS holds one record per spot (name, area, difficulty, tags,
    latitude and longitude, and whether the pin marks the water and not the parking). The site states no license and names no operator
    (dictionary_src/licences.json, unstated/sources/hikepr). Its drive times and its positions on its own outline map are not read.
  - OpenStreetMap, to cross-check: waterfalls, cave entrances, bathing places, trailheads, archaeological sites and features named Charco,
    Cascada, Salto, Chorro, Cueva, Poza or Cañón in Puerto Rico, through the Overpass API (ODbL).
  - USGS Geographic Names Information System (GNIS), to cross-check: the Domestic Names file for Puerto Rico (public domain).

Writes site/data/outdoor_spots.geojson, one point per spot. From hikepr: id, name, area, level, tags, water_pin. Worked out here: kind (the first of
waterfall, swimming hole, cave, petroglyphs, coast that the spot's tags name, else other), municipio and geoid (the 2020 Census outline that holds
the point, or the nearest one), prot and prot_access (the protected area of protected.geojson that holds the point), flood_zone (the FEMA zone of
flood.geojson that holds the point, when it is a special flood hazard area), gauge, gauge_name and gauge_km (the nearest USGS river gauge of river_gauges.geojson in a straight line, which
may be on another river), osm, osm_name, osm_kind and osm_m (the nearest OpenStreetMap feature of the query within OSM_M meters), gnis, gnis_name,
gnis_class and gnis_m (the nearest feature of GNIS of a class that one point can stand for, within GNIS_M meters). A cross-check that finds nothing leaves its fields null: it
does not say the spot is wrong, only that the other source has nothing that close.

Nothing here says a spot is open, legal to enter or safe. The file carries the site's own warning about rivers after rain.
"""
import io
import json
import math
import re
import sys
import zipfile
from datetime import date
from pathlib import Path

import requests
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

import housing_series as hs
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "outdoor_spots"
OUT = hs.OUT
OUT_LAYER = OUT / "outdoor_spots.geojson"
log = hs.log

SITE = "https://hikepr.com/"
OVERPASS = "https://overpass-api.de/api/interpreter"
GNIS = "https://prd-tnm.s3.amazonaws.com/StagedProducts/GeographicNames/DomesticNames/DomesticNames_PR_Text.zip"
BOX = "(17.6,-67.5,18.6,-65.1)"
QUERY = ("[out:json][timeout:120];(" + "".join(f"nwr{sel}{BOX};" for sel in (
    '["natural"="waterfall"]', '["waterway"="waterfall"]', '["natural"="cave_entrance"]', '["leisure"="swimming_area"]', '["leisure"="bathing_place"]',
    '["name"~"^(Charco|Cascada|Salto|Chorro|Cueva|Poza|Cañón|Canon) ",i]', '["historic"="archaeological_site"]', '["highway"="trailhead"]')) + ");out center tags;")
FLOOR = 50      # fewer spots than this means the site changed: stop
OSM_M = 300     # a feature of OpenStreetMap farther than this is not taken as the same place
GNIS_M = 500    # GNIS places a feature by one point, often from an older map
TRAIL_M = 300   # a trail of outdoor_trails.geojson farther than this from the pin is not named
KINDS = [("waterfall", {"waterfall"}), ("swimming_hole", {"swimming hole", "swimming", "infinity pool", "hot springs"}), ("cave", {"cave"}),
         ("petroglyphs", {"petroglyphs"}), ("coast", {"coastal", "beach", "tide pool", "ocean"})]
LEVELS = {"easy", "moderate", "challenging", "unrated"}   # unrated: the site shows "Not yet scouted", a pin with no trip report
GNIS_NATURAL = {"Falls", "Summit", "Spring", "Lake", "Cliff", "Beach", "Cape", "Island", "Arch", "Pillar", "Rapids"}   # classes one point can stand for; a valley or a stream cannot
PHOTOS = ROOT / "outdoor_src" / "photos.json"   # the photos a person matched to a place, one by one (docs/outdoor-spots.md)
PHOTO_LICENCES = {"CC BY 4.0": "https://creativecommons.org/licenses/by/4.0", "CC BY-SA 4.0": "https://creativecommons.org/licenses/by-sa/4.0",
                  "CC BY 2.0": "https://creativecommons.org/licenses/by/2.0", "CC BY 3.0": "https://creativecommons.org/licenses/by/3.0", "CC BY-SA 3.0": "https://creativecommons.org/licenses/by-sa/3.0",
                  "CC0": "https://creativecommons.org/publicdomain/zero/1.0/", "Public domain": None}   # the licenses of the register of licenses, and no conditions
PHOTO_NONE = {}   # a place with no matched photo has no photo fields at all
WARNING = "Rivers rise fast after rain. Stay out of the water when it turns brown or starts rising, even if the sky above you is clear."   # hikepr.com's words


def meters(a, b):
    """Great-circle distance between two (lon, lat) pairs."""
    (x1, y1), (x2, y2) = a, b
    p1, p2 = math.radians(y1), math.radians(y2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(x2 - x1) / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))


def spots_of(js):
    """The window.SPOTS array of hikepr's spots.js."""
    m = re.search(r"window\.SPOTS\s*=\s*(\[.*?\])\s*;", js, re.S)
    if not m:
        raise SystemExit("outdoor_spots: window.SPOTS is not in spots.js: the site changed")
    return json.loads(m.group(1))


def fetch(refresh=False):
    """{'read', 'spots_url', 'spots', 'osm', 'osm_base', 'gnis'}: the three sources, cached in cache/outdoor_spots/."""
    p = CACHE / "sources.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    ua = {"User-Agent": "pr-data-observatory (outdoor_spots.py)"}
    log("  hikepr.com ...")
    page = requests.get(SITE, headers=ua, timeout=60)
    page.raise_for_status()
    src = re.search(r'src="(/?spots\.js[^"]*)"', page.text)
    if not src:
        raise SystemExit("outdoor_spots: the page no longer loads spots.js: the site changed")
    url = SITE + src.group(1).lstrip("/")
    js = requests.get(url, headers=ua, timeout=60)
    js.raise_for_status()
    log("  OpenStreetMap (Overpass) ...")
    o = requests.post(OVERPASS, data={"data": QUERY}, headers=ua, timeout=240)
    o.raise_for_status()
    log("  GNIS ...")
    g = requests.get(GNIS, headers=ua, timeout=240)
    g.raise_for_status()
    out = {"read": date.today().isoformat(), "spots_url": url, "spots": spots_of(js.text), **osm_of(o.json()), "gnis": gnis_of(g.content)}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def osm_of(doc):
    """The elements of an Overpass answer that have a position: [{'id', 'name', 'kind', 'lon', 'lat'}]."""
    out = []
    for e in doc["elements"]:
        t, c = e.get("tags") or {}, e.get("center") or e
        if "lat" not in c:
            continue
        kind = ("waterfall" if "waterfall" in (t.get("natural"), t.get("waterway")) else "cave_entrance" if t.get("natural") == "cave_entrance"
                else t.get("leisure") if t.get("leisure") in ("swimming_area", "bathing_place") else "archaeological_site" if t.get("historic") == "archaeological_site"
                else "trailhead" if t.get("highway") == "trailhead" else "named")
        out.append({"id": f"{e['type']}/{e['id']}", "name": t.get("name") or None, "kind": kind, "lon": c["lon"], "lat": c["lat"]})
    return {"osm": sorted(out, key=lambda x: x["id"]), "osm_base": ((doc.get("osm3s") or {}).get("timestamp_osm_base") or "")[:10] or None}


def gnis_of(blob):
    """The natural features of the GNIS file for Puerto Rico: [{'id', 'name', 'class', 'lon', 'lat'}]."""
    z = zipfile.ZipFile(io.BytesIO(blob))
    name = next(n for n in z.namelist() if n.lower().endswith(".txt"))
    lines = z.read(name).decode("utf-8-sig").splitlines()
    head = lines[0].split("|")
    out = []
    for ln in lines[1:]:
        r = dict(zip(head, ln.split("|")))
        try:
            lon, lat = float(r["prim_long_dec"]), float(r["prim_lat_dec"])
        except (KeyError, ValueError):
            continue
        if r.get("feature_class") in GNIS_NATURAL and lon and lat:
            out.append({"id": r["feature_id"], "name": r["feature_name"], "class": r["feature_class"], "lon": lon, "lat": lat})
    return sorted(out, key=lambda x: x["id"])


def photos(prefix, ids):
    """{id: the photo fields} of the register for the keys that start with prefix. Stops on a photo of no known place, of a license the register of licenses
    does not hold, or kept anywhere but Wikimedia Commons: a photo is never attached by closeness alone, and never without its credit."""
    reg = json.loads(PHOTOS.read_text(encoding="utf-8"))["photos"] if PHOTOS.exists() else {}
    out = {}
    for key, r in reg.items():
        if not key.startswith(prefix):
            continue
        i = key[len(prefix):]
        if i not in ids:
            raise SystemExit(f"outdoor photos: {key} is not a place of the file")
        if r["licence"] not in PHOTO_LICENCES:
            raise SystemExit(f"outdoor photos: {key} has a license the register does not hold, {r['licence']!r}")
        if not r["page"].startswith("https://commons.wikimedia.org/wiki/File:") or not r["thumb"].startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")) or "?" in r["thumb"]:
            raise SystemExit(f"outdoor photos: {key} is not a file of Wikimedia Commons")
        if not (r.get("by") and r.get("title") and r.get("names") and r.get("seen")):
            raise SystemExit(f"outdoor photos: {key} lacks its credit, its title, the name its own text gives, or the day a person looked at it")
        out[i] = {"photo": r["thumb"], "photo_page": r["page"], "photo_title": r["title"], "photo_by": r["by"], "photo_lic": r["licence"], "photo_lic_url": PHOTO_LICENCES[r["licence"]], "photo_w": r["w"], "photo_h": r["h"]}
    return out


def kind_of(tags):
    return next((k for k, words in KINDS if words & set(tags)), "other")


def nearest(pt, rows, limit=None):
    """(row, meters) of the nearest of rows to pt, or (None, None) when none is within limit."""
    best = min(((meters(pt, (r["lon"], r["lat"])), i) for i, r in enumerate(rows)), default=None)
    if best is None or (limit is not None and best[0] > limit):
        return None, None
    return rows[best[1]], best[0]


def assemble(src):
    spots = src["spots"]
    if len(spots) < FLOOR:
        raise SystemExit(f"outdoor_spots: only {len(spots)} spots in spots.js: the site changed")
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    mun = [(f["properties"]["municipality"], shape(f["geometry"])) for f in mfc["features"]]
    geoid = {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}
    tree = STRtree([g for _, g in mun])
    prot = [(f["properties"], shape(f["geometry"])) for f in json.loads((OUT / "protected.geojson").read_text(encoding="utf-8"))["features"]]
    ptree = STRtree([g for _, g in prot])
    flood = [(f["properties"], shape(f["geometry"])) for f in json.loads((OUT / "flood.geojson").read_text(encoding="utf-8"))["features"]]
    ftree = STRtree([g for _, g in flood])
    gauges = [{"usgs": f["properties"]["usgs"], "station": f["properties"]["station"], "lon": f["geometry"]["coordinates"][0], "lat": f["geometry"]["coordinates"][1]}
              for f in json.loads((OUT / "river_gauges.geojson").read_text(encoding="utf-8"))["features"]]
    tfile = OUT / "outdoor_trails.geojson"   # outdoor_trails.py: the Forest Service's trails and OpenStreetMap's hiking routes and named paths
    trails = [(f["properties"], shape(f["geometry"])) for f in json.loads(tfile.read_text(encoding="utf-8"))["features"]] if tfile.exists() else []
    ttree = STRtree([g for _, g in trails]) if trails else None
    pics = photos("spot:", {str(s["id"]) for s in spots})
    feats, off, seen = [], 0, set()
    for s in sorted(spots, key=lambda x: x["id"]):
        if s["id"] in seen:
            raise SystemExit(f"outdoor_spots: id {s['id']} is there twice")
        seen.add(s["id"])
        if s["lv"] not in LEVELS:
            raise SystemExit(f"outdoor_spots: a level the build does not know, {s['lv']!r} ({s['n']})")
        lon, lat = float(s["lo"]), float(s["la"])
        if not (-67.6 < lon < -65.1 and 17.6 < lat < 18.6):
            raise SystemExit(f"outdoor_spots: {s['n']} is not in Puerto Rico ({lat}, {lon})")
        pt, xy = Point(lon, lat), (lon, lat)
        hit = [mun[i][0] for i in tree.query(pt) if mun[i][1].covers(pt)]
        if not hit:   # a rock or a pool off the generalized coast: the nearest outline
            off += 1
            hit = [mun[int(tree.nearest(pt))][0]]
        areas = sorted((prot[i] for i in ptree.query(pt) if prot[i][1].covers(pt)), key=lambda x: x[1].area)   # the smallest area that holds it
        zones = [flood[i][0] for i in ftree.query(pt) if flood[i][0].get("SFHA_TF") == "T" and flood[i][1].covers(pt)]   # the special flood hazard area only
        g, gm = nearest(xy, gauges)
        o, om = nearest(xy, src["osm"], OSM_M)
        n, nm = nearest(xy, src["gnis"], GNIS_M)
        tags = [" ".join(t.split()) for t in s["t"]]
        tr = trails[int(ttree.nearest(pt))] if trails else None
        tm = meters(xy, tr[1].interpolate(tr[1].project(pt)).coords[0]) if tr else None
        tr = tr[0] if tr and tm <= TRAIL_M else None
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
                      "properties": {"id": str(s["id"]), "lon": round(lon, 5), "lat": round(lat, 5), "name": " ".join(s["n"].split()), "area": " ".join(s["a"].split()), "municipio": hit[0], "geoid": geoid[hit[0]],
                                     "kind": kind_of(tags), "level": s["lv"], "tags": tags, "water_pin": bool(s.get("al")),
                                     "prot": areas[0][0]["Unit_Nm"] if areas else None, "prot_access": areas[0][0].get("Pub_Access") if areas else None,
                                     "flood_zone": zones[0]["FLD_ZONE"] if zones else None,
                                     "gauge": g["usgs"] if g else None, "gauge_name": g["station"] if g else None, "gauge_km": round(gm / 1000, 1) if g else None,
                                     "osm": o["id"] if o else None, "osm_name": o["name"] if o else None, "osm_kind": o["kind"] if o else None, "osm_m": round(om) if o else None,
                                     "gnis": n["id"] if n else None, "gnis_name": n["name"] if n else None, "gnis_class": n["class"] if n else None, "gnis_m": round(nm) if n else None,
                                     "trail": tr["name"] if tr else None, "trail_src": tr["s"] if tr else None, "trail_km": tr["km"] if tr else None, "trail_m": round(tm) if tr else None,
                                     **pics.get(str(s["id"]), PHOTO_NONE)}})
    P = [f["properties"] for f in feats]
    count = lambda key: {k: sum(1 for p in P if p[key] == k) for k in sorted({p[key] for p in P})}
    notes = {"spots": len(P), "municipios": len({p["geoid"] for p in P}), "read": src["read"], "spots_url": src["spots_url"], "kinds": count("kind"), "levels": count("level"),
             "water_pin": sum(1 for p in P if p["water_pin"]), "in_protected": sum(1 for p in P if p["prot"]), "in_flood_zone": sum(1 for p in P if p["flood_zone"]),
             "osm_matched": sum(1 for p in P if p["osm"]), "osm_within_m": OSM_M, "osm_features": len(src["osm"]), "osm_base": src["osm_base"],
             "gnis_matched": sum(1 for p in P if p["gnis"]), "gnis_within_m": GNIS_M, "trail_matched": sum(1 for p in P if p["trail"]), "trail_within_m": TRAIL_M, "photos": sum(1 for p in P if p.get("photo")), "off_the_outlines": off, "warning": WARNING,
             "source": "outdoor_spots.py: the list of hikepr.com, cross-checked with OpenStreetMap and USGS GNIS and placed on the observatory's own layers"}
    return {"type": "FeatureCollection", "vintage": src["read"], "as_of": src["read"], "notes": notes, "features": feats}


def build(refresh=False, check=False):
    if check and not (CACHE / "sources.json").exists():
        print("outdoor_spots: nothing cached in cache/outdoor_spots/: run python outdoor_spots.py first")
        return 1
    layer = assemble(fetch(refresh and not check))
    n = layer["notes"]
    log(f"outdoor_spots: {n['spots']} spots in {n['municipios']} municipios; {n['in_protected']} in a protected area, {n['in_flood_zone']} in a special flood hazard area; "
        f"{n['osm_matched']} with an OpenStreetMap feature within {OSM_M} m, {n['gnis_matched']} with a GNIS feature within {GNIS_M} m")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python outdoor_spots.py")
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
