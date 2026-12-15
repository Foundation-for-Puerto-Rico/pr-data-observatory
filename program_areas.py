"""Census tracts that two federal programs name, as map layers for the PR Data Observatory (HANDOFF decision 136, items P2 and E4).

    python program_areas.py            # build both files from the cache (downloads what the cache lacks)
    python program_areas.py --refresh  # read both sources again
    python program_areas.py --check    # rebuild from the cache and exit 1 when a published file differs (no network, nothing written)

Sources (no key):
  - HUD, Qualified Census Tracts (eGIS feature service): the tracts where a housing tax credit project earns a larger credit. The service's name says 2026;
    its description gives the year it covers (2027 on 2026-12-15), and the build reads the year from there.
  - US Treasury, CDFI Fund, "New Markets Tax Credit 2016-2020 ACS Low-Income Communities and Distress": an .xlsx linked from
    https://www.cdfifund.gov/documents/geographic-reports, every 2020 census tract of the country with whether it is a low-income community for the New
    Markets Tax Credit and the CDFI Fund's two distress marks. The national file is read in memory; only Puerto Rico's rows reach the cache.

Writes
  site/data/qct_tracts.geojson    one polygon per Qualified Census Tract with an outline: g (GEOID), t (tract number), m (municipio), c (always 1)
  site/data/nmtc_tracts.geojson   one polygon per low-income community tract with an outline: g, t, m, c (1 low-income community, 2 also severe distress,
                                  3 also deep distress), pv (poverty rate, %), mr (median family income as % of the area's benchmark), ur (unemployment
                                  rate, %), mt (1 in a metropolitan area), hm (1 when it qualifies as a tract of a high migration rural county)
The outlines are those of site/data/geo/tracts.geojson (Census cartographic boundary file, for drawing only); the municipio of a tract is the one of
tract_layers.geojson. Tracts that are not on a program's list are counted in the file's notes and not drawn. docs/program-areas.md has the details.

Not built here (decision 136, item P1): HUD's low and moderate income share, the test for CDBG area projects. In HUD's ACS 2016-2020 file the share is less
reliable (a margin of error above 30% of the estimate) in 1,945 of the 2,484 block groups with residents and in 472 of the 882 barrios with residents, so
it fails the rule of docs/small-area.md at both levels.
"""
import json
import re
import sys
import time
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urljoin

import requests

import facilities as fa
import housing_series as hs
import xlsx_lite

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "program_areas"
OUT = hs.OUT
OUT_QCT = OUT / "qct_tracts.geojson"
OUT_NMTC = OUT / "nmtc_tracts.geojson"
log = hs.log

HUD = "https://services.arcgis.com/VTyQ9soqVukalItT/arcgis/rest/services/QUALIFIED_CENSUS_TRACTS_2026/FeatureServer/0"
HUD_ITEM = "https://www.arcgis.com/sharing/rest/content/items/f55f80843c9a436ba8e578a54cdd8cea"
CDFI_PAGE = "https://www.cdfifund.gov/documents/geographic-reports"
CDFI_LINK = re.compile(r'href="?(/system/files/(\d{4})-(\d{2})/NMTC_LIC_Eligibility_Dataset[^" >]*\.xlsx)')
# The columns of the CDFI Fund's sheet the build reads, by the start of their heading (the headings are long sentences)
COLS = {"g": "2020 Census Tract Number FIPS code", "metro": "OMB Metro/Non-metro Designation", "lic": "Does Census Tract Qualify For NMTC Low-Income Community",
        "pv": "Census Tract Poverty Rate", "mr": "Census Tract Percent of Benchmarked Median Family Income", "ur": "Census Tract Unemployment Rate",
        "hm": "High Migration Rural County", "severe": "Severe Distress", "deep": "Deep Distress"}
FLOORS = {"qct": 150, "nmtc": 900}   # 2026-12-15: 224 Qualified Census Tracts, 981 tracts in the CDFI Fund's file
YES = {"YES": True, "NO": False}


def get(url, **kw):
    for attempt in range(4):
        try:
            r = requests.get(url, headers=fa.UA, timeout=(30, 300), **kw)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            if attempt == 3:
                raise SystemExit(f"program_areas: {url} failed: {e}")
            time.sleep(3 * (attempt + 1))


def fetch_qct():
    meta = get(HUD, params={"f": "json"}).json()
    text = re.sub("<[^>]+>", " ", get(HUD_ITEM, params={"f": "json"}).json().get("description") or "")
    m = re.search(r"Date of Coverage:\s*(\d{4})", text)
    if not m:
        raise SystemExit("program_areas: HUD's description no longer gives the year its Qualified Census Tracts cover: read it before going on")
    d = get(HUD + "/query", params={"where": "STATE='72'", "outFields": "GEOID", "returnGeometry": "false", "f": "json"}).json()
    if "error" in d or d.get("exceededTransferLimit"):
        raise SystemExit(f"program_areas: HUD's query did not return every Puerto Rico tract: {str(d)[:300]}")
    return {"vintage": m.group(1), "edited": fa.iso((meta.get("editingInfo") or {}).get("dataLastEditDate")), "read": date.today().isoformat(),
            "rows": sorted(str(f["attributes"]["GEOID"]) for f in d["features"])}


def fetch_nmtc():
    m = CDFI_LINK.search(get(CDFI_PAGE).text)
    if not m:
        raise SystemExit("program_areas: the CDFI Fund's page no longer links the low-income community file: read it before going on")
    url = urljoin(CDFI_PAGE, m.group(1))
    data = get(url).content
    if not data.startswith(b"PK"):
        raise SystemExit(f"program_areas: {url} is not an .xlsx file")
    tmp = CACHE / "nmtc.xlsx"
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp.write_bytes(data)
    try:
        names = xlsx_lite.sheet_names(tmp)
        rows = xlsx_lite.sheet_rows(tmp, names[0])
    finally:
        tmp.unlink()   # 10 MB for the whole country: only Puerto Rico's rows are kept
    return {"vintage": names[0], "posted": f"{m.group(2)}-{m.group(3)}", "url": url, "read": date.today().isoformat(), "rows": nmtc_rows(rows)}


def nmtc_rows(rows):
    """Puerto Rico's rows of the CDFI Fund's sheet, as {g, metro, lic, pv, mr, ur, hm, severe, deep} with the sheet's own text in each."""
    hi = next((i for i, r in enumerate(rows[:8]) if r and r[0].startswith(COLS["g"])), None)
    if hi is None:
        raise SystemExit("program_areas: the CDFI Fund's sheet no longer starts with the tract code column")
    head, at = rows[hi], {}
    for k, start in COLS.items():
        hit = [i for i, c in enumerate(head) if c.strip().startswith(start)]
        if len(hit) != 1:
            raise SystemExit(f"program_areas: the CDFI Fund's sheet has {len(hit)} columns that start with {start!r}")
        at[k] = hit[0]
    out = []
    for r in rows[hi + 1:]:
        g = (r[at["g"]] if r else "").strip().zfill(11)
        if len(g) == 11 and g.startswith("72"):
            out.append({k: (r[i].strip() if i < len(r) else "") for k, i in at.items()} | {"g": g})
    return out


FETCH = {"qct": fetch_qct, "nmtc": fetch_nmtc}


def source(key, refresh=False, offline=False):
    path = CACHE / f"{key}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text(encoding="utf-8"))
    if offline:
        raise SystemExit(f"program_areas --check: {path.name} is not in the cache (python program_areas.py makes it; --check never downloads)")
    log(f"  downloading {key}")
    d = FETCH[key]()
    if len(d["rows"]) < FLOORS[key]:
        raise SystemExit(f"program_areas: {key} returned {len(d['rows'])} rows (fewer than {FLOORS[key]}): the source changed; read it before going on")
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"  {key}: {len(d['rows'])} rows, vintage {d['vintage']}")
    return d


def ring(r):
    out = []
    for x, y in r:
        q = [round(x, 4), round(y, 4)]
        if not out or q != out[-1]:
            out.append(q)
    if out[0] != out[-1]:
        out.append(out[0])
    return out


def geom(g):
    if g["type"] == "Polygon":
        return {"type": "Polygon", "coordinates": [ring(r) for r in g["coordinates"]]}
    return {"type": "MultiPolygon", "coordinates": [[ring(r) for r in p] for p in g["coordinates"]]}


def tract_number(g):
    """'72001956300' -> '9563'; '72127001402' -> '14.02' (as the Census writes a tract's number)."""
    n, s = int(g[5:9]), g[9:]
    return str(n) if s == "00" else f"{n}.{s}"


def outlines():
    """{GEOID: (geometry, municipio)} of the tracts with an outline."""
    geo = {f["properties"]["GEOID"]: f["geometry"] for f in json.loads((OUT / "geo" / "tracts.geojson").read_text(encoding="utf-8"))["features"]}
    muni = {f["properties"]["g"]: f["properties"]["m"] for f in json.loads((OUT / "tract_layers.geojson").read_text(encoding="utf-8"))["features"]}
    return {g: (geo[g], muni[g]) for g in geo if g in muni}


def pct(v, times=1.0):
    try:
        return round(float(v) * times, 1)
    except (TypeError, ValueError):
        return None   # "N/A": too few sample cases for an estimate (the file's notes)


def qct_layer(src, outl):
    ids = sorted(set(src["rows"]))
    missing = [g for g in ids if g not in outl]
    if missing:
        raise SystemExit(f"program_areas: no outline for the Qualified Census Tracts {missing[:3]}")
    feats = [{"type": "Feature", "geometry": geom(outl[g][0]), "properties": {"g": g, "t": tract_number(g), "m": outl[g][1], "c": 1}} for g in ids]
    notes = {"tracts": len(feats), "of_tracts_with_outline": len(outl), "municipios": len({f["properties"]["m"] for f in feats}), "year": int(src["vintage"]),
             "edited": src.get("edited"), "read": src.get("read"),
             "source": "program_areas.py: HUD, Qualified Census Tracts (eGIS), Puerto Rico; outlines of the 2020 census tracts (Census cartographic boundary file)"}
    return {"type": "FeatureCollection", "source": "hud_qct", "vintage": src["vintage"], "as_of": src["vintage"], "notes": notes, "features": feats}


def nmtc_layer(src, outl):
    feats, notes = [], Counter()
    for r in sorted(src["rows"], key=lambda r: r["g"]):
        for k in ("lic", "severe", "deep", "hm"):
            if r[k].upper() not in YES:
                raise SystemExit(f"program_areas: the CDFI Fund's file has {r[k]!r} where YES or NO is expected (tract {r['g']})")
        lic, severe, deep, hm = (YES[r[k].upper()] for k in ("lic", "severe", "deep", "hm"))
        notes["tracts_in_file"] += 1
        if not lic:
            if severe or deep:
                raise SystemExit(f"program_areas: tract {r['g']} is marked as distressed and not as a low-income community")
            notes["not_low_income_community"] += 1
            continue
        if deep and not severe:
            raise SystemExit(f"program_areas: tract {r['g']} is in deep distress and not in severe distress")
        c = 3 if deep else 2 if severe else 1
        notes["low_income_community"] += 1
        notes[{1: "no_distress_mark", 2: "severe_distress_only", 3: "deep_distress"}[c]] += 1
        if r["g"] not in outl:
            notes["not_drawn_no_outline"] += 1   # a tract that is all water, or one the Census cartographic file leaves out
            continue
        mr = pct(r["mr"], 100.0)
        feats.append({"type": "Feature", "geometry": geom(outl[r["g"]][0]),
                      "properties": {k: v for k, v in {"g": r["g"], "t": tract_number(r["g"]), "m": outl[r["g"]][1], "c": c, "pv": pct(r["pv"]), "mr": mr, "ur": pct(r["ur"]),
                                                        "mt": 1 if r["metro"].lower() == "metro" else None, "hm": 1 if hm else None}.items() if v is not None}})
    notes = {**notes, "drawn": len(feats), "acs": src["vintage"], "posted": src.get("posted"), "read": src.get("read"),
             "source": "program_areas.py: US Treasury, CDFI Fund, New Markets Tax Credit low-income communities and distress (ACS " + src["vintage"]
                       + "), Puerto Rico; outlines of the 2020 census tracts (Census cartographic boundary file)"}
    return {"type": "FeatureCollection", "source": "cdfi_nmtc_lic", "vintage": src["vintage"][-4:], "as_of": src["vintage"][-4:], "notes": notes, "features": feats}


def compute(refresh=False, offline=False):
    outl = outlines()
    return {OUT_QCT: qct_layer(source("qct", refresh, offline), outl), OUT_NMTC: nmtc_layer(source("nmtc", refresh, offline), outl)}


def build(refresh=False, check=False):
    docs = compute(refresh and not check, offline=check)
    q, n = docs[OUT_QCT]["notes"], docs[OUT_NMTC]["notes"]
    log(f"program areas: {q['tracts']} Qualified Census Tracts for {q['year']}; {n['low_income_community']} low-income community tracts of {n['tracts_in_file']} "
        f"({n.get('severe_distress_only', 0)} severe distress only, {n.get('deep_distress', 0)} deep distress), {n['drawn']} drawn")
    status = 0
    for path, d in docs.items():
        if check:
            old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
            if old is None or {**old, "built": None} != {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}:
                print(f"{path.name} is not what the cache gives: run python program_areas.py")
                status = 1
            else:
                print(f"{path.name} matches the cache")
            continue
        path.write_text(json.dumps({**d, "built": date.today().isoformat()}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
        log(f"wrote {path.name}: {path.stat().st_size / 1024:.1f} KB")
    return status


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
