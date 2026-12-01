"""Cancer by type in Puerto Rico for the PR Data Observatory: new cases and deaths a year for each 100,000 residents, by type of cancer and by sex, beside
the United States. HANDOFF decision 114, step 4; docs/cancer-by-type.md. The data of section 6 of the Knowledge Area page health-conditions.html.

    python cancer_types.py --refresh   # read the National Cancer Institute's State Cancer Profiles tables into cache/cancer/, then build
    python cancer_types.py             # build site/data/cancer_types.json from the cache (no network)
    python cancer_types.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (nothing written)

What is read (statecancerprofiles.cancer.gov, no key; US Government work): for each type of cancer and each sex, the incidence table and the death table
of Puerto Rico (the site's CSV output, which holds one row for Puerto Rico and one for the United States). About 125 small requests, half a second apart.
Incidence comes from Puerto Rico's Central Cancer Registry through CDC's National Program of Cancer Registries; deaths from the National Vital Statistics
System. Both are five-year averages, age-adjusted to the 2000 US standard population.
What is published: for each type and sex, the rate with its 95% confidence interval, the average number of cases or deaths a year and the site's recent
trend, for Puerto Rico and the United States (whose figures do not include Puerto Rico). Puerto Rico as a whole only: the site has no municipio figures.
A figure the site suppresses (fewer than 16 cases or deaths in the period) stays empty. Nothing is estimated here: every figure is the source's.
The site's terms: the data are for statistical reporting and analysis only, with no attempt to identify a person (docs/cancer-by-type.md).
"""

import argparse
import csv
import json
import re
import sys
import time
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "cancer"
RAW = CACHE / "scp_tables.json"
OUT = DATA / "cancer_types.json"
BASE = "https://statecancerprofiles.cancer.gov"
UA = {"User-Agent": "pr-data-observatory/1.0 (open-data build)"}
# The site's codes for the types of cancer it tabulates (childhood cancers and breast cancer in situ are left out). "only" is the sex a type is tabulated for.
SITES = [("001", "all", "All cancers", None), ("066", "prostate", "Prostate", "1"), ("055", "breast", "Breast (women)", "2"), ("020", "colorectal", "Colon and rectum", None),
         ("047", "lung", "Lung and bronchus", None), ("058", "uterus", "Uterus", "2"), ("080", "thyroid", "Thyroid", None), ("086", "nhl", "Non-Hodgkin lymphoma", None),
         ("071", "bladder", "Bladder", None), ("072", "kidney", "Kidney and renal pelvis", None), ("003", "oral", "Mouth and throat", None), ("035", "liver", "Liver and bile duct", None),
         ("040", "pancreas", "Pancreas", None), ("018", "stomach", "Stomach", None), ("090", "leukemia", "Leukemia", None), ("057", "cervix", "Cervix", "2"),
         ("061", "ovary", "Ovary", "2"), ("076", "brain", "Brain and nervous system", None), ("053", "melanoma", "Melanoma of the skin", None), ("017", "esophagus", "Esophagus", None)]
SEXES = {"0": "all", "1": "men", "2": "women"}
SOURCES = {
    "nci_scp": {"name": "National Cancer Institute and CDC, State Cancer Profiles: incidence and death rate tables",
                "url": "https://statecancerprofiles.cancer.gov/", "license": "US Government work; for statistical reporting and analysis only",
                "note": "Incidence: Puerto Rico Central Cancer Registry through CDC's National Program of Cancer Registries. Deaths: National Vital Statistics System. The United States figures do not include Puerto Rico."},
}


def log(*a):
    print(*a, flush=True)


def url(kind, code, sex):
    if kind == "incidence":
        return f"{BASE}/incidencerates/index.php?stateFIPS=72&areatype=county&cancer={code}&race=00&sex={sex}&age=001&stage=999&year=0&type=incd&sortVariableName=rate&sortOrder=default&output=1"
    return f"{BASE}/deathrates/index.php?stateFIPS=72&areatype=county&cancer={code}&race=00&sex={sex}&age=001&year=0&type=death&sortVariableName=rate&sortOrder=default&output=1"


def num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def parse(text):
    """One of the site's CSV tables: {"period": "2019-2023", "pr": row, "us": row}, each row {rate, lo, hi, count, trend, trend_pct} (None where the site
    gives no figure), or None when the text is not a table (the site answers a query it cannot serve with its form)."""
    if "Rate Report" not in text[:200]:
        return None
    m = re.search(r"(\d{4})-(\d{4})", text[:400])
    lines = text.splitlines()
    h = next((i for i, ln in enumerate(lines) if ln.startswith(("County,", "State,"))), None)
    if m is None or h is None:
        return None
    head = next(csv.reader([lines[h]]))
    col = {"rate": next(i for i, c in enumerate(head) if c.startswith("Age-Adjusted")), "count": head.index("Average Annual Count"), "trend": head.index("Recent Trend")}
    out = {"period": m.group(0), "pr": None, "us": None}
    for ln in lines[h + 1:]:
        if not ln.strip():
            break
        r = next(csv.reader([ln]))
        name = r[0].strip()
        key = "pr" if name.startswith("Puerto Rico") else "us" if name.startswith(("US ", "US(", "United States")) else None
        if key is None or len(r) <= col["trend"] + 1:
            continue
        i = col["rate"]
        row = {"rate": num(r[i]), "lo": num(r[i + 1]), "hi": num(r[i + 2]), "count": num(r[col["count"]]), "trend": r[col["trend"]].strip() or None, "trend_pct": num(r[col["trend"] + 1])}
        if row["trend"] in ("*", "**", "N/A", "data not available"):
            row["trend"] = None
        if row["count"] is not None:
            row["count"] = int(row["count"])
        out[key] = row
    return out


def refresh():
    import requests
    out = {"read": date.today().isoformat(), "tables": {}}
    for code, key, name, only in SITES:
        for sex in SEXES:
            if only and sex != only:
                continue
            for kind in ("incidence", "deaths"):
                r = requests.get(url(kind, code, sex), headers=UA, timeout=120)
                r.raise_for_status()
                t = parse(r.text)
                if t is None:
                    raise SystemExit(f"cancer_types: the site did not return a table for {name}, {SEXES[sex]}, {kind}; nothing written")
                out["tables"][f"{key}|{SEXES[sex]}|{kind}"] = t
                time.sleep(0.5)
        log(f"  {name}")
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(out), encoding="utf-8")


def assemble(raw):
    T = raw["tables"]
    periods = {k: sorted({t["period"] for n, t in T.items() if n.endswith("|" + k)}) for k in ("incidence", "deaths")}
    for k, p in periods.items():
        if len(p) != 1:
            raise SystemExit(f"cancer_types: the {k} tables are not all of one period ({p}); read them before publishing")
    types = []
    for code, key, name, only in SITES:
        by = {}
        for sex in SEXES.values():
            if only and sex != SEXES[only]:
                continue
            cell = {}
            for kind in ("incidence", "deaths"):
                t = T.get(f"{key}|{sex}|{kind}")
                if t is None:
                    raise SystemExit(f"cancer_types: no {kind} table for {name}, {sex}")
                cell[kind] = {"pr": t["pr"], "us": t["us"]}
            by[sex] = cell
        types.append({"key": key, "name": name, "only": SEXES[only] if only else None, "by": by})
    pr_all = T["all|all|incidence"]["pr"]
    if not pr_all or pr_all["rate"] is None:
        raise SystemExit("cancer_types: no incidence rate for all cancers in Puerto Rico")
    notes = {"read": raw["read"], "periods": {k: p[0] for k, p in periods.items()}, "types": len(types),
             "standard": "age-adjusted to the 2000 US standard population",
             "us": "The United States figures do not include Puerto Rico.",
             "suppressed": "A figure the source suppresses (fewer than 16 cases or deaths in the period) is empty.",
             "level": "Puerto Rico as a whole; the source has no municipio figures"}
    return {"as_of": raw["read"], "types": types, "sources": SOURCES, "notes": notes}


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not RAW.exists():
        log("cancer_types: cache/cancer/scp_tables.json is missing (python cancer_types.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(json.loads(RAW.read_text(encoding="utf-8")))
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): {len(doc['types'])} types; incidence {doc['notes']['periods']['incidence']}, deaths {doc['notes']['periods']['deaths']}")
    for t in doc["types"]:
        s = t["only"] or "all"
        i, d = t["by"][s]["incidence"], t["by"][s]["deaths"]
        f = lambda x: "—" if not x or x["rate"] is None else f"{x['rate']} ({x['count']}/yr, {x['trend']})"   # noqa: E731
        log(f"  {t['name']:26s} cases PR {f(i['pr'])} US {f(i['us'])} | deaths PR {f(d['pr'])} US {f(d['us'])}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="read the site's tables first")
    ap.add_argument("--check", action="store_true", help="rebuild from the cache and compare with the published file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
