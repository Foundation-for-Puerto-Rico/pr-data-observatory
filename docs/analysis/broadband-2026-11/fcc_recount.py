"""An independent recount of the FCC's Puerto Rico fixed broadband location files, for the facts from the source (decision 122; docs/broadband.md,
"Facts from the FCC's files"). Written apart from broadband.py and sharing none of its code: it reads the same FCC state location files of each June release
and counts, for Puerto Rico and each municipio, the locations, the BEAD tiers and fiber. The facts in dictionary_src/facts.json come from its output; the
build's published files must agree with them.

    python docs/analysis/broadband-2026-11/fcc_recount.py OUT_DIR    # needs FCC_BDC_USERNAME and FCC_BDC_HASH; writes OUT_DIR/recount_<as of>.json

Run in GitHub Actions by a tag broadband-facts-* (.github/workflows/broadband.yml). Prints no secret and keeps no location id: only counts by area.
"""

import csv
import io
import json
import os
import sys
import time
import zipfile
from collections import defaultdict
from pathlib import Path

import requests

BASE = "https://broadbandmap.fcc.gov/api/public/map"
BEAD = ("10", "40", "50", "71", "72")       # copper, cable, fiber to the premises, licensed and licensed-by-rule fixed wireless


def fcc(path, timeout=600):
    h = {"username": os.environ["FCC_BDC_USERNAME"], "hash_value": os.environ["FCC_BDC_HASH"], "user-agent": "pr-data-observatory recount (open data)"}
    for attempt in range(4):
        try:
            r = requests.get(f"{BASE}/{path}", headers=h, timeout=timeout)
            if r.status_code < 500 and r.status_code != 429:
                r.raise_for_status()
                return r
        except requests.RequestException:
            if attempt == 3:
                raise
        time.sleep(15 * (attempt + 1))
    raise SystemExit(f"recount: the FCC kept failing on {path.split('/')[0]}")


def recount(as_of, out_dir):
    listing = fcc(f"downloads/listAvailabilityData/{as_of}", 300).json()["data"]
    files = sorted((f for f in listing if str(f.get("state_fips")) == "72" and f.get("category") == "State"
                    and f.get("subcategory") == "Location Coverage" and f.get("technology_type") == "Fixed Broadband"), key=lambda f: f["file_name"])
    where, tier, fib = {}, defaultdict(int), set()          # tier: 2 at 100/20 or more, 1 at 25/3 or more, over a low-latency BEAD technology
    for f in files:
        z = zipfile.ZipFile(io.BytesIO(fcc(f"downloads/downloadFile/availability/{f['file_id']}").content))
        for member in z.namelist():
            with z.open(member) as fh:
                for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig")):
                    loc = r["location_id"]
                    where[loc] = r["block_geoid"][:5]
                    if r["technology"] == "50":
                        fib.add(loc)
                    if r["technology"] in BEAD and r["low_latency"] in ("1", "True", "true"):
                        down, up = float(r["max_advertised_download_speed"] or 0), float(r["max_advertised_upload_speed"] or 0)
                        t = 2 if down >= 100 and up >= 20 else 1 if down >= 25 and up >= 3 else 0
                        tier[loc] = max(tier[loc], t)
    areas = defaultdict(lambda: [0, 0, 0, 0, 0])            # locations, served, underserved, unserved, fiber
    for loc, muni in where.items():
        t = tier.get(loc, 0)
        for a in (muni, "72"):
            c = areas[a]
            c[0] += 1
            c[{2: 1, 1: 2, 0: 3}[t]] += 1
            c[4] += loc in fib
    out = {"as_of": as_of, "files": [f["file_name"] for f in files], "fields": ["locations", "served", "underserved", "unserved", "fiber"],
           "areas": dict(sorted(areas.items()))}
    (Path(out_dir) / f"recount_{as_of}.json").write_text(json.dumps(out), encoding="utf-8")
    print(f"{as_of}: {len(where):,} locations; files {out['files']}")


if __name__ == "__main__":
    if not (os.environ.get("FCC_BDC_USERNAME") and os.environ.get("FCC_BDC_HASH")):
        raise SystemExit("recount: FCC_BDC_USERNAME and FCC_BDC_HASH are not both set")
    Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
    dates = sorted({d["as_of_date"][:10] for d in fcc("listAsOfDates", 120).json()["data"] if d.get("data_type") == "availability"})
    for a in [d for d in dates if d[5:7] == "06" and d >= "2023"]:
        recount(a, sys.argv[1])
