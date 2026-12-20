"""Bus and trolley stops of the municipal transit services that publish no timetable feed, from the National Transit Map, for the PR Data
Observatory (roadmap DX-4, wanted row ntm-stops).

    python ntm_stops.py            # read the National Transit Map if cache/ntm_stops/ is empty, then build site/data/ntm_stops.geojson
    python ntm_stops.py --refresh  # read it again
    python ntm_stops.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source (public domain; no key): the Bureau of Transportation Statistics' National Transit Map stops layer (NTAD), an ArcGIS feature service
that gathers the stops of the timetable files transit agencies give the Federal Transit Administration, https://services.arcgis.com/xOi1kZaI0eWDREZv/
arcgis/rest/services/NTAD_National_Transit_Map_Stops/FeatureServer/0. The build asks for the stops in Puerto Rico's box and keeps only those of
the municipal operators that site/data/operators.json (network.py) lists with no feed of their own ("none"): the observatory already draws and
counts the stops of every operator that publishes a feed, so a stop is never drawn twice. The layer has no timetables: it says where a stop is,
not when a bus comes, and it is not counted in the transit access measures (access.py).

Writes site/data/ntm_stops.geojson, one point per stop: id (the stop's id in its feed), name (the stop's name, blank when the feed gives none),
op (the operator, by the short name operators.json gives it: the municipio that runs it), municipio (the municipio whose 2020 Census outline holds
the point) and geoid (its 5-digit Census code), wc (wheelchair boarding as the feed says it: 1 possible, 2 not possible; absent when unknown).
The notes give the stops by operator and the National Transit Map's download date.
"""
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import requests
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

import header
import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "ntm_stops"
RAW = CACHE / "ntm_pr.json"
OUT = hs.OUT
OUT_LAYER = OUT / "ntm_stops.geojson"
OPERATORS = OUT / "operators.json"
log = hs.log

API = "https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_National_Transit_Map_Stops/FeatureServer/0/query"
BOX = "-67.95,17.85,-65.2,18.55"   # Puerto Rico with Vieques, Culebra and Mona
FIELDS = "ntd_id,feed_id,stop_id,stop_name,stop_lat,stop_lon,location_type,wheelchair_boarding,download_date"   # nothing else reaches the cache
PAGE = 2000
FLOOR = 3000   # fewer Puerto Rico stops in the whole layer than this means the service changed (5,590 on 2026-10-05)


def fetch(refresh=False):
    if RAW.exists() and not refresh:
        return json.loads(RAW.read_text(encoding="utf-8"))
    rows, offset = [], 0
    while True:
        r = requests.post(API, data={"where": "1=1", "geometry": BOX, "geometryType": "esriGeometryEnvelope", "inSR": 4326,
                                     "spatialRel": "esriSpatialRelIntersects", "outFields": FIELDS, "returnGeometry": "false", "orderByFields": "OBJECTID",
                                     "resultOffset": offset, "resultRecordCount": PAGE, "f": "json"}, timeout=120)
        r.raise_for_status()
        d = r.json()
        if "error" in d:
            raise SystemExit(f"ntm_stops: the service answered an error: {d['error']}")
        page = [f["attributes"] for f in d.get("features", [])]
        rows += page
        if len(page) < PAGE and not d.get("exceededTransferLimit"):
            break
        offset += len(page)
    out = {"read": date.today().isoformat(), "rows": rows}
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return out


def without_feed():
    """{NTD id: operator name} of the municipal operators with no feed in the observatory."""
    ops = json.loads(OPERATORS.read_text(encoding="utf-8"))["operators"]
    return {str(o["ntd_id"]): o.get("short") or o["name"] for o in ops if o.get("ntd_id") and o.get("type") == "municipal" and (o.get("feed") or {}).get("status") == "none"}


def assemble(src, keep):
    rows = src["rows"]
    if len(rows) < FLOOR:
        raise SystemExit(f"ntm_stops: only {len(rows)} stops in Puerto Rico's box: the service changed")
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    mun = [(f["properties"]["municipality"], shape(f["geometry"])) for f in mfc["features"]]
    geoid = {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}
    tree = STRtree([g for _, g in mun])
    feats, by_op, skipped = [], Counter(), Counter()
    seen = set()
    for x in sorted(rows, key=lambda r: (str(r["ntd_id"]), str(r["stop_id"]))):
        ntd = str(x.get("ntd_id") or "")
        if ntd not in keep:
            skipped["operator_with_a_feed_or_not_municipal"] += 1
            continue
        if str(x.get("location_type") or "0") not in ("0", "", "Null"):   # GTFS: blank means 0, a stop; some feeds write the text Null
            skipped["not_a_boarding_point"] += 1   # stations, entrances and nodes: the stop itself is its own row
            continue
        lon, lat = x.get("stop_lon"), x.get("stop_lat")
        if not isinstance(lon, (int, float)) or not isinstance(lat, (int, float)):
            skipped["no_point"] += 1
            continue
        key = (ntd, str(x["stop_id"]))
        if key in seen:
            skipped["repeated"] += 1
            continue
        seen.add(key)
        pt = Point(lon, lat)
        hit = [mun[i][0] for i in tree.query(pt) if mun[i][1].covers(pt)]
        if not hit:   # a stop just off the generalized coast: the nearest outline
            hit = [mun[int(tree.nearest(pt))][0]]
        muni = hit[0]
        wc = str(x.get("wheelchair_boarding") or "")
        p = {"id": str(x["stop_id"]), "name": " ".join(str(x.get("stop_name") or "").split()), "op": keep[ntd], "municipio": muni, "geoid": geoid[muni]}
        if wc in ("1", "2"):
            p["wc"] = int(wc)
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]}, "properties": p})
        by_op[keep[ntd]] += 1
    if not feats:
        raise SystemExit("ntm_stops: no stop of an operator without a feed: check operators.json and the service")
    dl = sorted({str(x.get("download_date") or "") for x in rows if str(x.get("ntd_id") or "") in keep} - {""})
    as_of = dl[-1] if dl else src["read"]
    notes = {"stops": len(feats), "operators": len(by_op), "municipios": len({f["properties"]["municipio"] for f in feats}),
             "by_operator": [{"op": k, "stops": v} for k, v in sorted(by_op.items(), key=lambda kv: (-kv[1], kv[0]))],
             "with_wheelchair_info": sum(1 for f in feats if "wc" in f["properties"]), "ntm_download_date": as_of, "read": src["read"], **dict(skipped),
             "source": "ntm_stops.py: BTS National Transit Map stops (NTAD), the municipal operators with no feed in operators.json"}
    return {"type": "FeatureCollection", "vintage": as_of, "as_of": as_of, "notes": notes, "features": feats}


def build(refresh=False, check=False):
    if check and not RAW.exists():
        print("ntm_stops: nothing cached in cache/ntm_stops/: run python ntm_stops.py first")
        return 1
    layer = assemble(fetch(refresh and not check), without_feed())
    n = layer["notes"]
    log(f"ntm_stops: {n['stops']} stops of {n['operators']} operators in {n['municipios']} municipios: " + ", ".join(f"{o['op']} {o['stops']}" for o in n["by_operator"]))
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python ntm_stops.py")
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
