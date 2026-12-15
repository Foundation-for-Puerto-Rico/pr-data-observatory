"""Homes FEMA inspected after disasters, by ZIP code, as a map layer for the PR Data Observatory (HANDOFF decision 136, item H9).

    python fema_homes.py              # build site/data/fema_homes_zip.geojson from the cache (downloads what the cache lacks)
    python fema_homes.py --refresh    # read both sources again
    python fema_homes.py --check      # rebuild from the cache and exit 1 when the published file would change (no network, nothing written)

Sources (no key):
  - OpenFEMA, Housing Assistance Program Data - Owners and - Renters (v2): for each disaster, ZIP code, city and county, the valid registrations for
    Individual Assistance, the homes inspected, the homes by the damage the inspector found, and the aid approved.
  - OpenFEMA, Disaster Declarations Summaries: the date and title of each disaster.
  - Census Bureau, TIGERweb: the 2020 Census ZIP Code Tabulation Areas of Puerto Rico, with their 2020 housing units (for drawing only).

Writes site/data/fema_homes_zip.geojson, one polygon per ZIP Code Tabulation Area: z (the ZIP code), city (the city FEMA's rows name most for it), hu (2020
Census housing units) and, for each disaster of DISASTERS, under its key k: k_reg (valid registrations), k_dmg (homes where the inspector found damage,
owners and renters), k_own and k_rent (the same, apart), k_usd (aid approved, dollars) and k (k_dmg per 100 housing units).

Privacy: a row of the source can be one household. A count from 1 to 9 is never written: the count, its split, its rate and its dollars are left out and
k_s is 1 ("fewer than 10"). A split of owners and renters is written only when both parts are 0 or at least 10.
docs/fema-homes.md has the details.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import requests

import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "fema_homes"
OUT = hs.OUT
OUT_LAYER = OUT / "fema_homes_zip.geojson"
log = hs.log
UA = {"User-Agent": "pr-data-observatory"}
API = "https://www.fema.gov/api/open/v2/"
ZCTA = "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1/query"
# key in the file -> FEMA disaster number: the four disasters since 2011 with the most homes with damage
DISASTERS = {"ma": 4339, "fi": 4671, "eq": 4473, "ir": 4017}
OWNER_DAMAGE = ("femaInspectedDamageBetween1And10000", "femaInspectedDamageBetween10001And20000", "femaInspectedDamageBetween20001And30000", "femaInspectedDamageGreaterThan30000")
RENTER_DAMAGE = ("totalWithModerateDamage", "totalWithMajorDamage", "totalWithSubstantialDamage")
KEEP = ("disasterNumber", "zipCode", "city", "validRegistrations", "totalInspected", "approvedForFemaAssistance", "totalApprovedIhpAmount")
MIN_COUNT = 10      # a count from 1 to MIN_COUNT - 1 is never written
MIN_UNITS = 500     # no rate for a ZIP code area with fewer housing units: FEMA records the mailing ZIP code, so a small area can show more homes than it holds
FLOORS = {"owners": 12000, "renters": 8000, "zcta": 120}   # 2026-12-15: 15,095 owner rows, 10,177 renter rows, 132 ZIP code areas


def pages(entity, flt, select=None):
    rows, skip = [], 0
    while True:
        params = {"$filter": flt, "$top": 1000, "$skip": skip}
        if select:
            params["$select"] = select
        r = requests.get(API + entity, params=params, headers=UA, timeout=300)
        r.raise_for_status()
        part = r.json().get(entity, [])
        rows += part
        if len(part) < 1000:
            return rows
        skip += 1000


def fetch_fema():
    out = {"read": date.today().isoformat()}
    for key, entity, bands in (("owners", "HousingAssistanceOwners", OWNER_DAMAGE), ("renters", "HousingAssistanceRenters", RENTER_DAMAGE)):
        rows = pages(entity, "state eq 'PR'", ",".join(KEEP + bands))
        if len(rows) < FLOORS[key]:
            raise SystemExit(f"fema_homes: only {len(rows)} rows of {entity} for Puerto Rico")
        out[key] = [{**{k: r.get(k) for k in KEEP}, "damaged": sum(int(r.get(b) or 0) for b in bands)} for r in rows]
    decl = {}
    for x in pages("DisasterDeclarationsSummaries", "state eq 'PR'", "disasterNumber,declarationDate,declarationTitle,incidentType"):
        decl.setdefault(str(x["disasterNumber"]), {"date": x["declarationDate"][:10], "title": x["declarationTitle"], "type": x["incidentType"]})
    out["disasters"] = decl
    return out


def fetch_zcta():
    r = requests.get(ZCTA, params={"where": "ZCTA5 LIKE '006%' OR ZCTA5 LIKE '007%' OR ZCTA5 LIKE '009%'", "outFields": "ZCTA5,HU100,POP100", "returnGeometry": "true", "outSR": 4326,
                                   "geometryPrecision": 4, "maxAllowableOffset": 0.0005, "f": "geojson"}, headers=UA, timeout=300)
    r.raise_for_status()
    d = r.json()
    if d.get("exceededTransferLimit") or len(d.get("features", [])) < FLOORS["zcta"]:
        raise SystemExit(f"fema_homes: TIGERweb returned {len(d.get('features', []))} ZIP code areas, or not all of them")
    return {"read": date.today().isoformat(), "features": [{"z": f["properties"]["ZCTA5"], "hu": f["properties"]["HU100"], "geometry": f["geometry"]} for f in d["features"]]}


FETCH = {"fema": fetch_fema, "zcta": fetch_zcta}


def source(key, refresh=False, offline=False):
    p = CACHE / f"{key}.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    if offline:
        raise SystemExit(f"fema_homes: no cache for {key}: run python fema_homes.py")
    d = FETCH[key]()
    CACHE.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    return d


def title(s):
    return re.sub(r"\s+", " ", (s or "").strip()).title()


def safe(n):
    """A count that may be written: 0, or MIN_COUNT and above."""
    return n == 0 or n >= MIN_COUNT


def layer(fema, zcta):
    areas = {f["z"]: f for f in zcta["features"]}
    sums = {k: defaultdict(lambda: Counter()) for k in DISASTERS}   # key -> ZIP -> reg, own, rent, usd
    city = defaultdict(Counter)
    notes = {k: Counter() for k in DISASTERS}
    num = {v: k for k, v in DISASTERS.items()}
    for kind in ("owners", "renters"):
        for r in fema[kind]:
            k = num.get(r["disasterNumber"])
            if not k:
                continue
            reg, dmg, usd = int(r["validRegistrations"] or 0), int(r["damaged"] or 0), float(r["totalApprovedIhpAmount"] or 0)
            notes[k]["registrations"] += reg
            notes[k]["damaged"] += dmg
            z = (r["zipCode"] or "").strip()
            if z not in areas:
                notes[k]["registrations_no_zip_area"] += reg
                notes[k]["damaged_no_zip_area"] += dmg
                continue
            s = sums[k][z]
            s["reg"] += reg
            s["own" if kind == "owners" else "rent"] += dmg
            s["usd"] += usd
            city[z][title(r["city"])] += reg
    feats = []
    for z in sorted(areas):
        a = areas[z]
        p = {"z": z, "city": (city[z].most_common(1) or [("", 0)])[0][0] or None, "hu": int(a["hu"] or 0)}
        for k in DISASTERS:
            s = sums[k].get(z)
            if not s:
                continue
            dmg = s["own"] + s["rent"]
            if not (safe(s["reg"]) and safe(dmg)):
                p[k + "_s"] = 1
                notes[k]["zip_codes_fewer_than_10"] += 1
                continue
            p[k + "_reg"], p[k + "_dmg"], p[k + "_usd"] = s["reg"], dmg, round(s["usd"])
            if safe(s["own"]) and safe(s["rent"]):
                p[k + "_own"], p[k + "_rent"] = s["own"], s["rent"]
            if p["hu"] >= MIN_UNITS:
                p[k] = round(100 * dmg / p["hu"], 1)
            else:
                notes[k]["zip_codes_no_rate"] += 1
            notes[k]["zip_codes"] += 1
            notes[k]["damaged_drawn"] += dmg
        feats.append({"type": "Feature", "geometry": a["geometry"], "properties": {key: v for key, v in p.items() if v is not None}})
    d = fema["disasters"]
    info = {k: {"number": n, **d.get(str(n), {}), **dict(notes[k])} for k, n in DISASTERS.items()}
    for k, n in DISASTERS.items():
        if str(n) not in d:
            raise SystemExit(f"fema_homes: no declaration for disaster {n}")
    out_notes = {"zip_code_areas": len(feats), "housing_units": sum(f["properties"]["hu"] for f in feats), "min_count": MIN_COUNT, "min_units_for_a_rate": MIN_UNITS, "disasters": info,
                 "read": fema.get("read"), "zcta_read": zcta.get("read"),
                 "source": "fema_homes.py: OpenFEMA, Housing Assistance Program Data - Owners and - Renters (v2), Puerto Rico; outlines and 2020 housing units of the "
                           "2020 Census ZIP Code Tabulation Areas (Census Bureau, TIGERweb)"}
    last = max(v["date"] for v in info.values())[:4]
    return {"type": "FeatureCollection", "source": "openfema_housing_assistance", "vintage": last, "as_of": fema.get("read"), "notes": out_notes, "features": feats}


def build(refresh=False, check=False):
    doc = layer(source("fema", refresh, check), source("zcta", refresh, check))
    for k, v in doc["notes"]["disasters"].items():
        log(f"fema_homes: {k} {v['title']} ({v['date']}): {v.get('damaged', 0):,} homes with damage, {v.get('damaged_drawn', 0):,} drawn in {v.get('zip_codes', 0)} ZIP codes; "
            f"{v.get('zip_codes_fewer_than_10', 0)} ZIP codes under {MIN_COUNT}; {v.get('damaged_no_zip_area', 0):,} with no ZIP code area")
    old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else {}
    same = {**old, "built": None} == {**json.loads(json.dumps(doc, ensure_ascii=False)), "built": None}
    if check:
        print(f"{OUT_LAYER.name} matches the cache" if same else f"{OUT_LAYER.name} is not what the cache gives: run python fema_homes.py")
        return 0 if same else 1
    doc["built"] = old["built"] if same and old.get("built") else date.today().isoformat()
    OUT_LAYER.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    sys.exit(build(refresh="--refresh" in sys.argv, check="--check" in sys.argv))
