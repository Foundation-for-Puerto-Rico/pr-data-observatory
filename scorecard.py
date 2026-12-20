"""College outcomes and costs for Puerto Rico's colleges from the US Department of Education's College Scorecard, for the PR Data Observatory
(roadmap DX-4, wanted row college-scorecard).

    python scorecard.py            # read the newest institution file if cache/scorecard/ is empty, then build site/data/scorecard_pr.json
    python scorecard.py --refresh  # look for a newer release on the data page and read it again
    python scorecard.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

Source (US Department of Education; a US Government work, public domain; no key): College Scorecard, https://collegescorecard.ed.gov/data/, its
"Most Recent Institution-Level Data" zip (about 24 MB, a 100 MB CSV with some 3,400 columns, one row per institution). Only the Puerto Rico rows
(STABBR PR) and the columns in KEEP reach the cache; the CSV is never written to disk. No column of KEEP names a person or gives an address.

Writes site/data/scorecard_pr.json:
  release       the date in the file's name (Most-Recent-Cohorts-Institution_MMDDYYYY.zip)
  institutions  {IPEDS unitid: {name, ug (undergraduates), comp (% of first-time full-time students who finished within 150% of the normal time),
                ret (% of first-time full-time students who came back for a second year), pell (% of undergraduates with a Pell grant),
                np (average yearly net price for students with federal aid, $), cost (average yearly cost of attendance, $), earn (median earnings
                10 years after starting, $), debt (median federal loan debt of those who finished, $)}}. A figure the Department suppresses or does
                not publish is left out; institutions it lists as not operating are left out.
colleges.py reads it for the outcome lines of the Colleges and universities pop-up (python colleges.py --scorecard puts it in without refetching IPEDS).

Earnings and debt are counted for the whole institution under one federal aid number (6-digit OPEID), so a university's branch campuses share its figure.
"""
import csv
import io
import json
import re
import sys
import zipfile
from datetime import date
from pathlib import Path

import requests

import header
import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "scorecard"
RAW = CACHE / "pr.json"
OUT = hs.OUT / "scorecard_pr.json"
log = hs.log
PAGE = "https://collegescorecard.ed.gov/data/"
FILE = re.compile(r'href="(https://[^"]+/Most-Recent-Cohorts-Institution_(\d{2})(\d{2})(\d{4})\.zip)"')
KEEP = ["UNITID", "INSTNM", "STABBR", "CURROPER", "PREDDEG", "UGDS", "C150_4", "C150_L4", "RET_FT4", "RET_FTL4", "PCTPELL", "NPT4_PUB", "NPT4_PRIV",
        "COSTT4_A", "COSTT4_P", "MD_EARN_WNE_P10", "GRAD_DEBT_MDN"]
FLOOR = 100   # fewer Puerto Rico rows than this means the file or its columns changed (143 in the release of 2026-11-02)


def latest():
    """(url, release date) of the newest institution file the data page links to."""
    r = requests.get(PAGE, timeout=60)
    r.raise_for_status()
    found = [(m.group(1), f"{m.group(4)}-{m.group(2)}-{m.group(3)}") for m in FILE.finditer(r.text)]
    if not found:
        raise SystemExit("scorecard: the data page links to no Most-Recent-Cohorts-Institution zip: read the page before publishing")
    return max(found, key=lambda x: x[1])


def fetch(refresh=False):
    have = json.loads(RAW.read_text(encoding="utf-8")) if RAW.exists() else None
    if have and not refresh:
        return have
    url, release = latest()
    if have and have["release"] == release:
        log(f"scorecard: the release of {release} is already cached")
        return have
    log(f"scorecard: reading {url.rsplit('/', 1)[-1]} ...")
    r = requests.get(url, timeout=900)
    r.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(r.content)) as z:
        name = next(n for n in z.namelist() if n.endswith(".csv") and not n.startswith("__MACOSX"))
        rows = csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig"))
        missing = [k for k in KEEP if k not in rows.fieldnames]
        if missing:
            raise SystemExit(f"scorecard: the file has no column {', '.join(missing)}: read the data dictionary before publishing")
        pr = [{k: x[k] for k in KEEP} for x in rows if x["STABBR"] == "PR"]
    d = {"release": release, "file": url.rsplit("/", 1)[-1], "read": date.today().isoformat(), "rows": pr}
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return d


def val(v):
    """A number, or None when the Department suppresses it (PS, PrivacySuppressed) or has none (NA, NULL, empty)."""
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def pct(v):
    v = val(v)
    return None if v is None else round(100 * v, 1)


def money(v):
    v = val(v)
    return None if v is None else int(round(v))


def first(*vs):
    return next((v for v in vs if v is not None), None)


def assemble(src):
    if len(src["rows"]) < FLOOR:
        raise SystemExit(f"scorecard: only {len(src['rows'])} Puerto Rico rows: the file or its columns changed")
    inst, closed = {}, 0
    for x in sorted(src["rows"], key=lambda x: int(x["UNITID"])):
        if x["CURROPER"] != "1":
            closed += 1
            continue
        r = {"name": " ".join(x["INSTNM"].split()), "ug": money(x["UGDS"]),
             "comp": first(pct(x["C150_4"]), pct(x["C150_L4"])), "ret": first(pct(x["RET_FT4"]), pct(x["RET_FTL4"])), "pell": pct(x["PCTPELL"]),
             "np": first(money(x["NPT4_PUB"]), money(x["NPT4_PRIV"])), "cost": first(money(x["COSTT4_A"]), money(x["COSTT4_P"])),
             "earn": money(x["MD_EARN_WNE_P10"]), "debt": money(x["GRAD_DEBT_MDN"])}
        inst[x["UNITID"]] = {k: v for k, v in r.items() if v is not None}
    count = lambda k: sum(1 for r in inst.values() if k in r)
    notes = {"institutions": len(inst), "not_operating": closed, "release": src["release"], "file": src["file"], "read": src["read"],
             **{f"with_{k}": count(k) for k in ("comp", "ret", "pell", "np", "cost", "earn", "debt")},
             "source": "scorecard.py: College Scorecard, Most Recent Institution-Level Data, Puerto Rico rows"}
    return {"source": "college_scorecard", "vintage": src["release"], "as_of": src["release"], "notes": notes, "institutions": inst}


def build(refresh=False, check=False):
    if check and not RAW.exists():
        print("scorecard: nothing cached in cache/scorecard/: run python scorecard.py first")
        return 1
    doc = assemble(fetch(refresh and not check))
    n = doc["notes"]
    log(f"scorecard: {n['institutions']} operating institutions in the release of {n['release']}; {n['with_comp']} with a completion rate, {n['with_earn']} with earnings")
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(doc, ensure_ascii=False)), "built": None}:
            print(f"{OUT.name} is not what the cache gives: run python scorecard.py")
            return 1
        print(f"{OUT.name} matches the cache")
        return 0
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name}: {OUT.stat().st_size / 1024:.1f} KB")
    import colleges
    return colleges.scorecard()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
