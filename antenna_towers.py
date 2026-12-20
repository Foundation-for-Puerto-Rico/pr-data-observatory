"""Antenna towers of Puerto Rico for the PR Data Observatory, from the FCC's Antenna Structure Registration (ASR).

    python antenna_towers.py            # read the ASR if cache/antenna_towers/ is empty, then build site/data/antenna_towers.geojson
    python antenna_towers.py --refresh  # read the ASR again
    python antenna_towers.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

The source (US Government work, public domain; no key): the FCC's weekly full extract of the ASR, https://data.fcc.gov/download/pub/uls/complete/r_tower.zip
(about 38 MB; its 'counts' file gives the day it was made). Every structure taller than 200 feet above the ground, or near an airport, must be
registered. The build reads only two of its tables: RA.dat (the registration: status, structure type, heights, address of the site) and CO.dat (the
coordinates). It keeps the current records whose site is in Puerto Rico and whose status is Constructed (768 on 2026-12-13). It never reads EN.dat,
which holds the owners' and contacts' names, phones and emails.

Writes site/data/antenna_towers.geojson, one point per registered structure: reg (the ASR registration number), municipio (the municipio whose 2020
Census outline holds the point) and geoid (its 5-digit Census code), type (the class of structure: monopole, lattice, guyed, tower (kind not given), on a
building, or other: poles, masts, towers of an array and the rest), code (the FCC's structure type code), h (overall height above the ground, m), elev (ground elevation, m) and built (the
year it was constructed, when the FCC has it). docs/dx4-point-layers.md has the details.
"""
import io
import json
import re
import sys
import zipfile
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import requests
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

import housing_series as hs
import header

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "antenna_towers"
OUT = hs.OUT
OUT_LAYER = OUT / "antenna_towers.geojson"
log = hs.log

ZIP_URL = "https://data.fcc.gov/download/pub/uls/complete/r_tower.zip"
LANDING = "https://www.fcc.gov/wireless/systems-utilities/antenna-structure-registration"
FLOOR = 500   # fewer constructed structures in Puerto Rico than this means the file changed: stop

# The FCC's structure type codes (ASR), grouped into the classes the map colors. 2TA1, 3TA2 and the like are one tower of an array of two or three.
# 'tower' is the FCC's own code TOWER, a tower whose kind the registration does not give. Poles, masts, arrays of towers and other structures are 'other'.
TYPES = {"MTOWER": "monopole", "LTOWER": "lattice", "GTOWER": "guyed", "TOWER": "tower",
         "BANT": "building", "BTWR": "building", "BMAST": "building", "BPIPE": "building", "BPOLE": "building", "B": "building"}
CLASSES = ["monopole", "lattice", "guyed", "tower", "building", "other"]


def kind(code):
    code = (code or "").strip().upper()
    return TYPES.get(code, "other")


def fetch(refresh=False):
    """{'made': the day the FCC made the extract, 'read': date read, 'ra': the Puerto Rico rows of RA.dat, 'co': their rows of CO.dat}, cached in
    cache/antenna_towers/asr_pr.json (the zip itself is not kept)."""
    p = CACHE / "asr_pr.json"
    if p.exists() and not refresh:
        return json.loads(p.read_text(encoding="utf-8"))
    log("  FCC ASR weekly extract ...")
    r = requests.get(ZIP_URL, timeout=600)
    r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content))
    counts = z.read("counts").decode("latin-1")
    m = re.search(r"(\w{3}) +(\d{1,2}) [\d:]+ \w+ (\d{4})", counts.splitlines()[0])   # 'File Creation Date: Sun Dec 13 06:21:25 EST 2026'
    if not m:
        raise SystemExit(f"antenna_towers: the extract's counts file has no creation date: {counts[:80]!r}")
    made = datetime.strptime(" ".join(m.groups()), "%b %d %Y").date().isoformat()
    rows = lambda n: [ln.rstrip("\r\n").split("|") for ln in io.TextIOWrapper(z.open(n), encoding="latin-1")]
    # RA also holds the name and title of the person who signed the application (fields 17 to 21) and the site's street address (23): blank them
    # before anything is kept, so the cache holds no names
    keep = {3, 8, 12, 13, 15, 25, 26, 29, 30, 32}
    ra = [[v if i in keep else "" for i, v in enumerate(x)] for x in rows("RA.dat") if len(x) > 32 and x[25] == "PR"]
    regs = {x[3] for x in ra}
    co = [x for x in rows("CO.dat") if len(x) > 15 and x[3] in regs]
    out = {"made": made, "read": date.today().isoformat(), "url": ZIP_URL, "ra": ra, "co": co}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def dms(d, m, s, hemi):
    v = float(d) + float(m) / 60 + float(s) / 3600
    return -v if hemi in ("W", "S") else v


def num(s, d=1):
    s = (s or "").strip()
    return round(float(s), d) if s else None


def assemble(src):
    # RA: 3 registration number, 8 status (C constructed, G granted), 12 date constructed, 13 date dismantled, 15 C current / A archived,
    # 26 county FIPS, 29 ground elevation (m), 30 overall height above the ground (m), 32 structure type
    ra = [x for x in src["ra"] if x[15] == "C" and x[8] == "C" and not x[13].strip()]
    if len(ra) < FLOOR:
        raise SystemExit(f"antenna_towers: only {len(ra)} constructed structures in Puerto Rico in the ASR extract: the file changed")
    # CO: 5 coordinate type (T the structure; A the coordinates of an earlier application), 6-9 latitude d m s N/S, 11-14 longitude d m s E/W
    where = {}
    for c in src["co"]:
        if c[5] == "T" or c[3] not in where:
            where[c[3]] = (dms(c[11], c[12], c[13], c[14]), dms(c[6], c[7], c[8], c[9]))
    mfc = json.loads((OUT / "municipios.geojson").read_text(encoding="utf-8"))
    mun = [(f["properties"]["municipality"], shape(f["geometry"])) for f in mfc["features"]]
    geoid = {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}
    tree = STRtree([g for _, g in mun])
    feats, no_place, county_differs, offshore = [], 0, 0, 0
    for x in sorted(ra, key=lambda r: int(r[3])):
        if x[3] not in where:
            no_place += 1
            continue
        lon, lat = where[x[3]]
        pt = Point(lon, lat)
        hit = [mun[i][0] for i in tree.query(pt) if mun[i][1].covers(pt)]
        if not hit:
            offshore += 1
            hit = [mun[int(tree.nearest(pt))][0]]
        muni = hit[0]
        if x[26].strip() and x[26].strip() != geoid[muni]:
            county_differs += 1
        built = x[12].strip()
        feats.append({"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
                      "properties": {"reg": x[3], "municipio": muni, "geoid": geoid[muni], "type": kind(x[32]), "code": x[32].strip(),
                                     "h": num(x[30]), "elev": num(x[29]), "built": int(built[-4:]) if built else None}})
    by = Counter(f["properties"]["type"] for f in feats)
    hs_ = sorted(f["properties"]["h"] for f in feats if f["properties"]["h"] is not None)
    notes = {"structures": len(feats), "asr_made": src["made"], "read": src["read"], "by_type": {k: by.get(k, 0) for k in CLASSES},
             "median_height_m": hs_[len(hs_) // 2] if hs_ else None, "tallest_m": hs_[-1] if hs_ else None,
             "no_coordinates": no_place, "off_the_outlines": offshore, "municipio_differs_from_asr_county": county_differs,
             "by_municipio": dict(Counter(f["properties"]["municipio"] for f in feats).most_common()),
             "source": "antenna_towers.py: FCC Antenna Structure Registration, weekly full extract (RA and CO tables), constructed structures in Puerto Rico"}
    return {"type": "FeatureCollection", "vintage": src["made"], "as_of": src["made"], "notes": notes, "features": feats}


def build(refresh=False, check=False):
    if check and not (CACHE / "asr_pr.json").exists():
        print("antenna_towers: nothing cached in cache/antenna_towers/: run python antenna_towers.py first")
        return 1
    layer = assemble(fetch(refresh and not check))
    n = layer["notes"]
    log(f"antenna_towers: {n['structures']} constructed structures (ASR of {n['asr_made']}): "
        + ", ".join(f"{k} {v}" for k, v in n["by_type"].items()) + f"; median {n['median_height_m']} m, tallest {n['tallest_m']} m; "
        f"{n['no_coordinates']} without coordinates, {n['off_the_outlines']} off the outlines")
    if check:
        old = json.loads(OUT_LAYER.read_text(encoding="utf-8")) if OUT_LAYER.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(layer, ensure_ascii=False)), "built": None}:
            print(f"{OUT_LAYER.name} is not what the cache gives: run python antenna_towers.py")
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
