"""Assisted rental buildings of Puerto Rico for the PR Data Observatory: HUD's assisted multifamily properties and USDA Rural Development's rural rental
projects, as one map layer (decision 136, H6 and H7).

    python assisted_housing.py            # read the two sources if cache/assisted_housing/ is empty, then build the layer
    python assisted_housing.py --refresh  # read the two sources again
    python assisted_housing.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

Sources (no key):
  HUD   "Multifamily Properties - Assisted" (eGIS open data; US public domain label in HUD's catalog, with a disclaimer of warranty): privately owned rental
        properties with an active HUD rent subsidy (project-based Section 8, Section 202 for older adults, Section 811 for people with disabilities).
        The service's description gives its date of coverage.
  USDA  Rural Development, "Multi-Family Section 514 and 515 Management, Active Projects - Comprehensive" (a monthly .xlsx that USDA offers "for public use";
        US Government work): rural rental projects with a USDA loan, with the point USDA publishes for each.

Writes site/data/assisted_housing.geojson, one point per property that may be drawn: name, type, p (the program: "hud" or "usda"), municipio, geoid,
units, assisted (units with a HUD subsidy contract or with USDA rental assistance), farm (true for USDA farm labor housing, Section 514), since (the year a
USDA project began to operate) and id (HUD's property id or USDA's project key). Its notes count every property of each source, drawn or not.

Rules
  HUD says to map only properties its geocoder placed at the building or the ZIP+4 area (LVL2KX R or 4), as with public housing (facilities.py). The others
  sit at the center of a census tract or block group: they are counted in the file's notes and never drawn.
  A USDA project is drawn at USDA's point when that point lies in, or within 1 km of, the municipio of the project's city. USDA does not say how it placed
  each point.
  Sensitive places are counted and never drawn or named: housing for older adults and for people with disabilities (HUD's client group, USDA's rental
  code EL), and any property whose name says it is a care home (the words of places_privacy.py, as the tax credit housing layer).
  Managers, agents, telephones, e-mails, street addresses and the tenants' figures never reach the cache.
docs/assisted-housing.md has the details.
"""
import json
import re
import sys
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote, urljoin

import requests

import facilities as fa
import housing_series as hs
import xlsx_lite
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "assisted_housing"
OUT = hs.OUT
OUT_LAYER = OUT / "assisted_housing.geojson"
log = hs.log

HUD = "https://services.arcgis.com/VTyQ9soqVukalItT/arcgis/rest/services/MULTIFAMILY_PROPERTIES_ASSISTED/FeatureServer/0"
HUD_ITEM = "https://www.arcgis.com/sharing/rest/content/items/f4721da932a94b218bdb5a861fd7429e"
USDA_PAGE = "https://www.sc.egov.usda.gov/data/MFH_section_515.html"
USDA_LINK = re.compile(r'href="(files/MFH_Section_515/ActiveProjects/USDA_RD_MFH_Active_Projects-(\d{4})-(\d{2})-(\d{2})\.xlsx)"')
KEEP = {   # the only columns that reach the cache; a test checks that none of them can hold a telephone, an e-mail, a person's name or a street address
    "hud": ["PROPERTY_ID", "PROPERTY_NAME_TEXT", "TOTAL_UNIT_COUNT", "TOTAL_ASSISTED_UNIT_COUNT", "CLIENT_GROUP_TYPE", "STATE2KX", "CNTY2KX", "LVL2KX"],
    "usda": ["Project_Mfis_Id_Key", "Project_Name", "City", "State_Abbreviation", "Project_Size", "Rental_Code", "Labor_Housing_Type", "Rental_Assistance_Units",
             "Date_Of_Operation", "Latitude", "Longitude"],
}
FLOORS = {"hud": 150, "usda": 60}   # 2026-12-14: 196 HUD properties, 82 USDA projects
WHO = {"Elderly": "E", "Family": "F", "Disabled": "D"}   # HUD's CLIENT_GROUP_TYPE; only "F" is drawn
TYPES = {"hud": "HUD-assisted rental building", "usda": "USDA rural rental project"}


def get(url, **kw):
    for attempt in range(4):
        try:
            r = requests.get(url, headers=fa.UA, timeout=(30, 300), **kw)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if attempt == 3:
                raise SystemExit(f"assisted_housing: {url} failed: {e}")
            time.sleep(3 * (attempt + 1))


def fetch_hud():
    meta = get(HUD, params={"f": "json"}).json()
    item = get(HUD_ITEM, params={"f": "json"}).json()
    m = re.search(r"Date of Coverage:\s*(\d{1,2})/(\d{4})", re.sub("<[^>]+>", " ", item.get("description") or ""))
    if not m:
        raise SystemExit("assisted_housing: HUD's description no longer gives its date of coverage: read it before going on")
    d = get(HUD + "/query", params={"where": "STD_ST='PR'", "outFields": ",".join(KEEP["hud"]), "returnGeometry": "true", "outSR": 4326, "f": "json"}).json()
    if "error" in d or d.get("exceededTransferLimit"):
        raise SystemExit(f"assisted_housing: HUD's query did not return every Puerto Rico property: {str(d)[:300]}")
    rows = [{**fa.keep(f["attributes"], KEEP["hud"]), "lon": (f.get("geometry") or {}).get("x"), "lat": (f.get("geometry") or {}).get("y")} for f in d["features"]]
    return {"vintage": f"{m.group(2)}-{int(m.group(1)):02d}", "edited": fa.iso((meta.get("editingInfo") or {}).get("dataLastEditDate")), "read": date.today().isoformat(), "rows": rows}


def fetch_usda():
    page = get(USDA_PAGE).text
    m = USDA_LINK.search(page)
    if not m:
        raise SystemExit("assisted_housing: USDA's page no longer links the Active Projects file: read it before going on")
    url = urljoin(USDA_PAGE, quote(m.group(1)))
    data = get(url).content
    if not data.startswith(b"PK"):
        raise SystemExit(f"assisted_housing: {url} is not an .xlsx file")
    tmp = CACHE / "usda_active.xlsx"
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(data)
    try:
        rows = xlsx_lite.sheet_rows(tmp, xlsx_lite.sheet_names(tmp)[0])
    finally:
        tmp.unlink()   # the national file holds managers' names: only the kept columns of Puerto Rico's rows stay
    head = rows[0]
    missing = [c for c in KEEP["usda"] if c not in head]
    if missing:
        raise SystemExit(f"assisted_housing: USDA's file no longer has the columns {missing}")
    at = {c: head.index(c) for c in KEEP["usda"]}
    keep = [{c: r[i] if i < len(r) else "" for c, i in at.items()} for r in rows[1:]]
    return {"vintage": f"{m.group(2)}-{m.group(3)}-{m.group(4)}", "url": url, "read": date.today().isoformat(), "rows": [r for r in keep if r["State_Abbreviation"] == "PR"]}


FETCH = {"hud": fetch_hud, "usda": fetch_usda}


def source(key, refresh=False, offline=False):
    path = CACHE / f"{key}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))
    if offline:
        raise SystemExit(f"assisted_housing --check: {path.name} is not in the cache (python assisted_housing.py makes it; --check never downloads)")
    log(f"  downloading {key}")
    d = FETCH[key]()
    if len(d["rows"]) < FLOORS[key]:
        raise SystemExit(f"assisted_housing: {key} returned {len(d['rows'])} rows (fewer than {FLOORS[key]}): the source changed; read it before going on")
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"  {key}: {len(d['rows'])} rows, vintage {d['vintage']}")
    return d


def whole(v):
    return int(float(v)) if v not in (None, "", ".") else 0


def title(s):
    """A name the sources write in capitals, in title case with its Roman numerals kept ('JARDINES DE JUNCOS II' -> 'Jardines de Juncos II')."""
    s = fa.clean_name(re.sub(r"(?i)\s+c/o\s.*$", "", str(s or "")))   # 'PARQUE DEL RETIRO I C/O STAR QUEB. LLC': the owner's company is not part of the name
    if not s:
        return None
    small = {"de", "del", "la", "las", "los", "el", "y", "of", "the", "and"}
    words = []
    for i, w in enumerate(s.split()):
        if re.fullmatch(r"(?i)[IVX]{1,4}", w):
            words.append(w.upper())
        elif w.isupper() or w.islower():
            words.append(w.lower() if i and w.lower() in small else w[:1].upper() + w[1:].lower())
        else:
            words.append(w)
    return " ".join(words)


def excel_year(v):
    """The year of an Excel day number ('43522' -> 2019); None when empty."""
    try:
        return (date(1899, 12, 30) + timedelta(days=int(float(v)))).year
    except (TypeError, ValueError):
        return None


def hud_layer(src, M):
    feats, notes, units, assisted = [], Counter(), 0, 0
    for r in src["rows"]:
        if r["STATE2KX"] != "72":
            raise SystemExit(f"assisted_housing: HUD returned a property outside Puerto Rico ({r['STATE2KX']})")
        f = "72" + str(r["CNTY2KX"] or "").zfill(3)
        if f not in M.name_of:
            raise SystemExit(f"assisted_housing: a HUD property has the county code {r['CNTY2KX']!r}")
        who = WHO.get(r["CLIENT_GROUP_TYPE"])
        if who is None:
            raise SystemExit(f"assisted_housing: a client group the build does not know: {r['CLIENT_GROUP_TYPE']!r}")
        u, a = whole(r["TOTAL_UNIT_COUNT"]), whole(r["TOTAL_ASSISTED_UNIT_COUNT"])
        units += u
        assisted += a
        notes[{"E": "for_older_adults", "F": "for_families", "D": "for_people_with_disabilities"}[who]] += 1
        if who != "F" or fa.lihtc_care_name(r["PROPERTY_NAME_TEXT"]):
            notes["not_drawn_sensitive"] += 1
            continue
        if r["LVL2KX"] not in fa.HUD_PRECISE or r["lon"] is None:
            notes["not_drawn_approximate_location"] += 1
            continue
        if not M.near(f, r["lon"], r["lat"], fa.NEAR_KM):
            notes["not_drawn_point_outside_its_municipio"] += 1
            continue
        feats.append(fa.feature(r["lon"], r["lat"], title(r["PROPERTY_NAME_TEXT"]), TYPES["hud"], f, M, p="hud", units=u, assisted=a, id=str(r["PROPERTY_ID"])))
    return feats, {**notes, "properties": len(src["rows"]), "units": units, "assisted_units": assisted, "drawn": len(feats), "coverage": src["vintage"], "edited": src.get("edited"),
                   "read": src.get("read")}


def usda_layer(src, M):
    feats, notes, units, assisted = [], Counter(), 0, 0
    for r in src["rows"]:
        u, a = whole(r["Project_Size"]), whole(r["Rental_Assistance_Units"])
        units += u
        assisted += a
        who = "E" if r["Rental_Code"] == "EL" else "F"
        farm = r["Labor_Housing_Type"] not in ("", "0")
        notes["for_older_adults" if who == "E" else "for_families"] += 1
        notes["farm_labor_housing"] += farm
        if who != "F" or fa.lihtc_care_name(r["Project_Name"]):
            notes["not_drawn_sensitive"] += 1
            continue
        if not r["Latitude"] or not r["Longitude"]:
            notes["not_drawn_no_point"] += 1
            continue
        lon, lat = float(r["Longitude"]), float(r["Latitude"])
        f = M.named(r["City"])
        if f is None:
            notes["not_drawn_city_not_a_municipio"] += 1
            continue
        if not M.near(f, lon, lat, fa.NEAR_KM):
            notes["not_drawn_point_outside_its_municipio"] += 1
            continue
        feats.append(fa.feature(lon, lat, title(r["Project_Name"]), TYPES["usda"], f, M, p="usda", units=u, assisted=a, farm=True if farm else None,
                                since=excel_year(r["Date_Of_Operation"]), id=str(r["Project_Mfis_Id_Key"])))
    return feats, {**notes, "properties": len(src["rows"]), "units": units, "assisted_units": assisted, "drawn": len(feats), "report_date": src["vintage"], "read": src.get("read")}


def compute(refresh=False, offline=False):
    M = fa.Munis()
    hud, usda = source("hud", refresh, offline), source("usda", refresh, offline)
    hf, hn = hud_layer(hud, M)
    uf, un = usda_layer(usda, M)
    feats = sorted(hf + uf, key=lambda x: (x["properties"]["geoid"], x["properties"]["name"] or "", x["geometry"]["coordinates"]))
    vintage = max(usda["vintage"], hud["vintage"] + "-01")[:7]   # the newer of the two sources, as year-month
    return {"type": "FeatureCollection", "vintage": vintage, "as_of": vintage,
            "notes": {"hud": hn, "usda": un, "drawn": len(feats),
                      "source": "assisted_housing.py: HUD, Multifamily Properties - Assisted (eGIS), and USDA Rural Development, Multi-Family Section 514 and 515 Active Projects; Puerto Rico rows"},
            "features": feats}


def build(refresh=False, check=False):
    d = compute(refresh and not check, offline=check)
    n = d["notes"]
    log(f"assisted housing: HUD {n['hud']['drawn']} drawn of {n['hud']['properties']} (coverage {n['hud']['coverage']}); "
        f"USDA {n['usda']['drawn']} drawn of {n['usda']['properties']} (report of {n['usda']['report_date']})")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python assisted_housing.py")
            return 1
        print(f"{OUT_LAYER.name} matches the cache")
        return 0
    OUT_LAYER.write_text(json.dumps({**d, "built": date.today().isoformat()}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT_LAYER.name}: {OUT_LAYER.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
