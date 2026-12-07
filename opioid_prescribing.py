"""Opioid prescribing in Medicare Part D by municipio for the PR Data Observatory: of the prescriptions filled under Medicare Part D that prescribers in each
municipio wrote, the share that were opioids, the share of those that were long-acting, and the number of opioid claims, every year since 2013.
HANDOFF decision 125, step 3; docs/opioid-prescribing.md.

    python opioid_prescribing.py             # build site/data/opioid_prescribing_series.json (downloads only when the cache is missing)
    python opioid_prescribing.py --refresh   # download again
    python opioid_prescribing.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

Source, no key, US federal data (public domain): the Centers for Medicare & Medicaid Services (CMS) "Medicare Part D Opioid Prescribing Rates - by Geography"
dataset on data.cms.gov (a public use file), the national rows and the state and county rows of Puerto Rico, Breakout "Overall". The file holds counts of claims and of prescribers,
never a person. CMS places a claim in the county of the prescriber's ZIP code in NPPES: it is where the prescriber works, not where the patient lives. CMS
replaces an opioid claim count of 1 to 10 with no value (and a second count when the first could be worked out from it); the observatory keeps those as no value.

Definitions (CMS data dictionary):
  claims: Medicare Part D drug claims, original prescriptions and refills, that were filled.
  opioid prescribing rate: opioid claims divided by all claims, times 100.
  long-acting opioid rate: long-acting opioid claims divided by opioid claims, times 100.
  The opioids counted come from the Part D Overutilization Monitoring System list of each year, which can change from year to year.
"""

import json
import sys
import time
from datetime import date
from pathlib import Path

import requests

import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "cms" / "opioid_prescribing.pr.json"
OUT = hs.OUT / "opioid_prescribing_series.json"
DATASET = "94d00f36-73ce-4520-9b3f-83cd3cded25c"
API = f"https://data.cms.gov/data-api/v1/dataset/{DATASET}/data"
PAGE = "https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-medicaid-opioid-prescribing-rates/medicare-part-d-opioid-prescribing-rates-by-geography"
UA = {"User-Agent": "pr-digital-twin/1.0 (Foundation for Puerto Rico; open-data build)"}
KEEP = ["Year", "Prscrbr_Geo_Lvl", "Prscrbr_Geo_Cd", "Prscrbr_Geo_Desc", "Breakout_Type", "Breakout", "Tot_Prscrbrs", "Tot_Opioid_Prscrbrs",
        "Tot_Opioid_Clms", "Tot_Clms", "Opioid_Prscrbng_Rate", "LA_Tot_Opioid_Clms", "LA_Opioid_Prscrbng_Rate"]
FLOOR = 1_000_000   # fewer Part D claims in a year for Puerto Rico means CMS changed a column (the island has had over 20 million a year)
log = hs.log
G = "Health · Opioid prescribing in Medicare Part D"
REF = "CMS Medicare Part D Opioid Prescribing Rates by Geography, county rows (opioid_prescribing.py)"
SOURCES = {"cms_opioid_prescribing": {"name": "CMS — Medicare Part D Opioid Prescribing Rates by Geography (data.cms.gov)", "url": PAGE,
                                      "license": "US federal government data (public domain)",
                                      "note": "Counts of Medicare Part D claims and prescribers by county (municipio) and year, placed by the prescriber's ZIP code. CMS leaves out opioid claim counts of 1 to 10."}}


def num(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return None


def rows(refresh=False, offline=False):
    """The kept columns of the national rows and of the state and county rows of Puerto Rico, Breakout_Type Totals."""
    if CACHE.exists() and not refresh:
        return json.loads(CACHE.read_text(encoding="utf-8"))
    if offline:
        raise SystemExit(f"opioid_prescribing --check: {CACHE.name} is not in the cache (python opioid_prescribing.py makes it; --check never downloads)")
    out = []
    for lvl in ("National", "State", "County"):
        off = 0
        while True:
            params = {"filter[Prscrbr_Geo_Lvl]": lvl, "filter[Breakout_Type]": "Totals", "size": 5000, "offset": off}
            if lvl != "National":
                params.update({"filter[g][condition][path]": "Prscrbr_Geo_Desc", "filter[g][condition][operator]": "STARTS_WITH", "filter[g][condition][value]": "Puerto Rico"})
            for attempt in range(4):
                try:
                    r = requests.get(API, params=params, headers=UA, timeout=(30, 180))
                    r.raise_for_status()
                    page = r.json()
                    break
                except (requests.RequestException, ValueError) as e:
                    if attempt == 3:
                        raise SystemExit(f"opioid_prescribing: {API} failed: {e}")
                    time.sleep(5 * (attempt + 1))
            missing = [c for c in KEEP if page and c not in page[0]]
            if missing:
                raise SystemExit(f"opioid_prescribing: the rows have no column {missing}: CMS changed the dataset; read its data dictionary before going on")
            out += [{c: x.get(c) for c in KEEP} for x in page if lvl == "National" or str(x.get("Prscrbr_Geo_Desc", "")).startswith("Puerto Rico")]
            if len(page) < 5000:
                break
            off += 5000
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    log(f"  Part D opioid prescribing: {len(out)} rows")
    return out


def var(key, label, unit, d, typ, definition, values, no_value, counted=False):
    return {"key": key, "group": G, "label": label, "unit": unit, "d": d, "type": typ, "sources": ["cms_opioid_prescribing"], "ref": REF,
            "definition": definition, "family": "opioid_prescribing", "counted": counted, "noPerHU": True, "noValue": no_value,
            "years": {str(y): a for y, a in values.items()}}


def compute(refresh=False, offline=False, order_file=hs.OUT / "economy_series.json"):
    names, fips = hs.municipalities()
    ids = list(fips)
    if order_file and order_file.exists():
        g = json.loads(order_file.read_text(encoding="utf-8"))["geo"]
        if g["ids"][:len(ids)] != ids or g["names"][:len(ids)] != names:
            raise SystemExit("opioid_prescribing: the municipalities are not in the order of economy_series.json")
    log("Medicare Part D opioid prescribing (CMS)")
    allrows = [r for r in rows(refresh, offline) if r.get("Breakout") == "Overall"]
    national = {str(r["Year"]): {"rate": num(r["Opioid_Prscrbng_Rate"]), "long_acting_pct": num(r["LA_Opioid_Prscrbng_Rate"])}
                for r in allrows if r["Prscrbr_Geo_Lvl"] == "National"}
    rs = [r for r in allrows if r["Prscrbr_Geo_Lvl"] != "National"]
    by = {}
    for r in rs:
        key = "72" if r["Prscrbr_Geo_Lvl"] == "State" else str(r["Prscrbr_Geo_Cd"])
        by[(str(r["Year"]), key)] = r
    years = sorted({y for y, _ in by})
    other = sorted({k for _, k in by} - set(ids) - {"72"})
    rate, la, claims, island = {}, {}, {}, {}
    for y in years:
        isl = by.get((y, "72"))
        if not isl or (num(isl["Tot_Clms"]) or 0) < FLOOR:
            raise SystemExit(f"opioid_prescribing: {y}: no state row or fewer than {FLOOR:,} claims for Puerto Rico: read the dataset before publishing")
        a, b, c = [], [], []
        for f in ids + ["72"]:
            r = by.get((y, f))
            a.append(num(r["Opioid_Prscrbng_Rate"]) if r else None)
            b.append(num(r["LA_Opioid_Prscrbng_Rate"]) if r else None)
            n = num(r["Tot_Opioid_Clms"]) if r else None
            c.append(None if n is None or a[-1] is None else round(n))
        rate[y], la[y], claims[y] = a, b, c
        island[y] = {"rate": a[-1], "long_acting_pct": b[-1], "opioid_claims": c[-1], "claims": round(num(isl["Tot_Clms"])),
                     "prescribers": round(num(isl["Tot_Prscrbrs"]) or 0), "opioid_prescribers": round(num(isl["Tot_Opioid_Prscrbrs"]) or 0),
                     "municipios_with_rate": sum(v is not None for v in a[:-1]), "municipios_with_long_acting": sum(v is not None for v in b[:-1])}
    WHERE = ("Claims are placed in the municipio of the prescriber's office (the ZIP code in the national provider registry, NPPES), not where the patient lives. "
             "Medicare Part D covers people with Medicare who have drug coverage; it says nothing about people outside Medicare. ")
    LIST = "The opioids counted follow the Part D Overutilization Monitoring System list of each year, which can change from year to year. "
    vs = [
        var("opioid_rx_rate", "Opioid prescriptions, % of Medicare Part D prescriptions", "%", 2, "rate",
            "Of the Medicare Part D prescriptions written by prescribers in the municipio and filled (originals and refills), the share that were opioids: "
            "opioid claims divided by all claims, times 100 (CMS's opioid prescribing rate). " + WHERE + LIST +
            "CMS leaves out a municipio with 1 to 10 opioid claims in the year; it shows as no value. A high rate does not say the care was wrong: "
            "cancer, palliative and end-of-life care can call for opioids.", rate, "CMS left out the count (1 to 10 opioid claims)"),
        var("opioid_rx_long_acting_pct", "Long-acting opioids, % of opioid prescriptions in Medicare Part D", "%", 1, "rate",
            "Of the opioid prescriptions written by prescribers in the municipio and filled under Medicare Part D, the share that were long-acting opioids "
            "(CMS's long-acting opioid prescribing rate: long-acting opioid claims divided by opioid claims, times 100). " + WHERE + LIST +
            "CMS leaves out a long-acting count of 1 to 10, and many municipios have none published in a year.", la, "CMS left out the count (1 to 10 long-acting claims)"),
        var("opioid_rx_claims", "Opioid prescriptions filled in Medicare Part D (number)", "claims", 0, "count",
            "The number of opioid prescriptions (claims: originals and refills) written by prescribers in the municipio and filled under Medicare Part D in the year. "
            "A claim is a prescription, not a person: one person can fill many. " + WHERE + LIST + "CMS leaves out a count of 1 to 10; it shows as no value.",
            claims, "CMS left out the count (1 to 10)", counted=True),
    ]
    missing = [y for y in years if y not in national]
    if missing:
        raise SystemExit(f"opioid_prescribing: no national row for {missing}: read the dataset before publishing")
    notes = {"dataset": DATASET, "rows": len(rs), "island": island, "national": {y: national[y] for y in years},
             "national_is": "CMS's national rows: the 50 states, the District of Columbia and the territories, Puerto Rico among them",
             "county_codes_not_a_municipio": other,
             "where": "the municipio of the prescriber's ZIP code in NPPES, by CMS's ZIP code reference table",
             "suppression": "CMS replaces an opioid claim count of 1 to 10 with no value, and a second count when the first could be worked out from it"}
    return {"years": [int(y) for y in years], "geo": {"ids": ids + ["72"], "names": names + ["Puerto Rico"]}, "vars": vs, "sources": SOURCES, "notes": notes}


def build(refresh=False, check=False):
    out = compute(refresh, offline=check)
    text = json.dumps({"built": date.today().isoformat(), **out}, ensure_ascii=False, separators=(",", ":"))
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        if old is None or {**old, "built": None} != {**json.loads(text), "built": None}:
            print("opioid_prescribing_series.json is not what the cache gives: run python opioid_prescribing.py")
            return 1
        print("opioid_prescribing_series.json matches the cache")
        return 0
    OUT.write_text(text, encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name}: {len(out['vars'])} variables, years {out['years'][0]}-{out['years'][-1]}, {OUT.stat().st_size / 1024:.1f} KB")
    for y, v in out["notes"]["island"].items():
        log(f"  {y}: rate {v['rate']}%, long-acting {v['long_acting_pct']}%, opioid claims {v['opioid_claims']:,}; municipios with a rate {v['municipios_with_rate']}, long-acting {v['municipios_with_long_acting']}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
