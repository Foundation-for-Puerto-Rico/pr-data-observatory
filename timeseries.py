"""Time dimensions for the PR Data Observatory 3D view.

  hurricanes.json   every Atlantic tropical cyclone since 1851 whose track passed within 250 km of the land
                    of Puerto Rico (any island), from NOAA NHC HURDAT2 (public domain), with 6-hourly track points
  population_2010   per-municipality 2010 Census population (TIGERweb) for 2010 -> 2020 change
"""

import json
import re
from math import atan2, cos, radians, sin, sqrt
from pathlib import Path

import requests

HURDAT2_INDEX = "https://www.nhc.noaa.gov/data/hurdat/"
HURDAT2_FALLBACK = "https://www.nhc.noaa.gov/data/hurdat/hurdat2-1851-2025-092326.txt"
CENSUS2010_URL = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_Census2010/MapServer/100"
PR_CENTER = (18.22, -66.45)   # only a quick first filter (see load_hurricanes); distances are measured to the land
NEAR_KM = 250
PR_CRS = "EPSG:32161"   # NAD83 / Puerto Rico & Virgin Is. (Lambert conformal, meters): scale error well under 1% within 250 km of the islands
UA = "pr-digital-twin/1.0 (Foundation for Puerto Rico)"

SOURCES = {
    "hurdat2": {
        "name": "NOAA National Hurricane Center — HURDAT2 Atlantic best-track database (1851–{last_year})",
        "url": "https://www.nhc.noaa.gov/data/#hurdat",
        "license": "US Government work — public domain",
        "credit": "Hurricane tracks: NOAA NHC HURDAT2",
    },
    "census2010": {
        "name": "US Census Bureau — TIGERweb, 2010 Census counties",
        "url": CENSUS2010_URL,
        "license": "US Government work (no US copyright)",
        "credit": "2010 population: US Census Bureau",
    },
}

def haversine_km(a, b):
    lat1, lon1, lat2, lon2 = map(radians, (a[0], a[1], b[0], b[1]))
    d = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * atan2(sqrt(d), sqrt(1 - d))


def latest_hurdat2_url():
    """NHC publishes a new file name every year (hurdat2-1851-YYYY-MMDDYY.txt); find the newest."""
    try:
        r = requests.get(HURDAT2_INDEX, headers={"User-Agent": UA}, timeout=60)
        r.raise_for_status()
        names = re.findall(r'href="(hurdat2-1851-(\d{4})-(\d{6})\.txt)"', r.text)
        if names:
            # newest by last year, then by the MMDDYY stamp read as YYMMDD
            best = max(names, key=lambda n: (int(n[1]), n[2][4:] + n[2][:4]))
            return HURDAT2_INDEX + best[0]
    except requests.RequestException as e:
        print(f"  could not list {HURDAT2_INDEX} ({e}); using the last known file")
    return HURDAT2_FALLBACK


def saffir_simpson(kt):
    return 5 if kt >= 137 else 4 if kt >= 113 else 3 if kt >= 96 else 2 if kt >= 83 else 1 if kt >= 64 else 0


WEST_OF_MAIN_ISLAND = -67.3   # Rincón, the main island's west tip, is at 67.27 W; Desecheo (67.48 W), Mona and Monito (67.9 W) lie beyond


def _land_m(land_fc):
    """The inhabited land of Puerto Rico as one shape in meters (the main island, Vieques, Culebra and the cays near them; not the
    uninhabited Mona, Monito and Desecheo, which would put a storm 'near Puerto Rico' 150 km from anyone), and the lon/lat -> meters transform."""
    from pyproj import Transformer
    from shapely.geometry import shape
    from shapely.ops import transform, unary_union
    to_m = Transformer.from_crs("EPSG:4326", PR_CRS, always_xy=True).transform
    parts = []
    for ft in land_fc["features"]:
        if not ft.get("geometry"):
            continue
        g = shape(ft["geometry"])
        parts += [q for q in getattr(g, "geoms", [g]) if q.centroid.x > WEST_OF_MAIN_ISLAND]
    return transform(to_m, unary_union(parts)), to_m


def closest_approach(track, land, to_m):
    """(km, i): the shortest distance from the track LINE (straight between best-track positions, not only the positions)
    to land, and the index of the recorded position nearer in time to that moment. 0 km when the track crosses land; then
    the moment is the first landfall. None when no segment comes near."""
    from shapely.geometry import LineString, Point
    best = None
    for j in range(len(track) - 1):
        a, b = track[j], track[j + 1]
        if min(haversine_km((a[1], a[0]), PR_CENTER), haversine_km((b[1], b[0]), PR_CENTER)) > NEAR_KM + 600:
            continue   # 6 hours of motion is far less than 600 km
        pa, pb = to_m(a[0], a[1]), to_m(b[0], b[1])
        seg = LineString([pa, pb]) if pa != pb else Point(pa)
        d = seg.distance(land) / 1000
        if best is not None and d >= best[0] - 1e-9:
            continue   # keep the first moment of the minimum (the first landfall when it crosses)
        if seg.geom_type == "Point" or seg.length == 0:
            t = 0.0
        elif d == 0:
            hit = seg.intersection(land)
            t = min(seg.project(Point(c)) for g in getattr(hit, "geoms", [hit]) for c in g.coords) / seg.length
        else:
            from shapely.ops import nearest_points
            t = seg.project(nearest_points(seg, land)[0]) / seg.length
        best = (d, j if t <= 0.5 else j + 1)
    if len(track) == 1:
        pa = to_m(track[0][0], track[0][1])
        return Point(pa).distance(land) / 1000, 0
    return best


def load_hurricanes(cache: Path, refresh: bool, land_fc):
    """HURDAT2 storms whose track passes within NEAR_KM of the land of Puerto Rico (land_fc: the municipio outlines, all islands)."""
    print("Hurricane tracks (NOAA HURDAT2)")
    path = cache / "hurdat2.txt"
    if not path.exists() or refresh:
        url = latest_hurdat2_url()
        print(f"  downloading {url}")
        r = requests.get(url, headers={"User-Agent": UA}, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    storms, cur = [], None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split(",")]
        if line[:2] == "AL" and len(parts) >= 3 and parts[2].isdigit():
            cur = {"id": parts[0], "name": parts[1].title(), "year": int(parts[0][4:8]), "track": []}
            storms.append(cur)
            continue
        if cur is None or len(parts) < 7:
            continue
        try:
            lat = float(parts[4][:-1]) * (-1 if parts[4].endswith("S") else 1)
            lon = float(parts[5][:-1]) * (-1 if parts[5].endswith("W") else 1)
            wind = int(parts[6]) if parts[6] not in ("", "-999") else None
        except ValueError:
            continue
        cur["track"].append([round(lon, 2), round(lat, 2), parts[0] + parts[1].zfill(4), wind, parts[3]])
    land, to_m = _land_m(land_fc)
    near = []
    for s in storms:
        if not s["track"]:
            continue
        if min(haversine_km((p[1], p[0]), PR_CENTER) for p in s["track"]) > NEAR_KM + 300:
            continue   # every coast kept is within 110 km of the middle, and 6 hours of motion is under 200 km: no segment of a track this far is near
        closest = closest_approach(s["track"], land, to_m)
        if closest is None or closest[0] > NEAR_KM:
            continue
        dmin, i = closest
        winds = [p[3] for p in s["track"] if p[3]]
        wmax = max(winds) if winds else None
        # the wind and Saffir-Simpson category at the storm's closest approach to land: the recorded position nearer in time
        # to that moment (best-track winds are given every 6 hours, in steps of 5 kt; no interpolation)
        wnear = s["track"][i][3]
        cat = None if wnear is None else saffir_simpson(wnear)
        near.append({**s, "max_wind": wmax, "wind_near_pr": wnear, "cat_near_pr": cat, "min_dist_km": round(dmin)})
    near.sort(key=lambda s: s["track"][0][2])
    print(f"  {len(storms):,} Atlantic storms, {len(near):,} within {NEAR_KM} km of PR's land; "
          f"{sum(1 for s in near if (s['cat_near_pr'] or 0) >= 3)} major hurricanes at their closest approach")
    last = max((s["year"] for s in storms), default=None)
    SOURCES["hurdat2"]["name"] = SOURCES["hurdat2"]["name"].format(last_year=last)
    return near


def load_population_2010(cache: Path, refresh: bool):
    print("Census 2010 population")
    path = cache / "tiger_pr_counties_2010.json"
    if not path.exists() or refresh:
        r = requests.get(f"{CENSUS2010_URL}/query", params={"where": "STATE='72'", "outFields": "NAME,GEOID,POP100,HU100", "returnGeometry": "false", "f": "json"}, headers={"User-Agent": UA}, timeout=120)
        r.raise_for_status()
        path.write_text(r.text, encoding="utf-8")
    data = json.loads(path.read_text(encoding="utf-8"))
    out = {f["attributes"]["GEOID"]: {"population_2010": int(f["attributes"].get("POP100") or 0), "housing_units_2010": int(f["attributes"].get("HU100") or 0)} for f in data.get("features", [])}
    print(f"  {len(out)} municipalities")
    return out
