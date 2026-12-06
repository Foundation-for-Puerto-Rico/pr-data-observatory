"""Substance use in Puerto Rico for the PR Data Observatory: drug overdose deaths by month and drug, and drinking, vaping and smoking among adults and
high school students. HANDOFF decision 125, step 1; docs/substance-use.md. The data of the Knowledge Area page substance-use.html.

    python substance_use.py --refresh   # read CDC's three datasets and the Census population totals into cache/substance_use/, then build
    python substance_use.py             # build site/data/substance_use.json from the cache (no network)
    python substance_use.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (nothing written)

What is read (no key; US Government works):
  data.cdc.gov xkb8-kh2a  VSRR Provisional Drug Overdose Death Counts (NCHS): for Puerto Rico (PR) and the United States (US), deaths in the 12 months that
                          end with each month, all drugs and by drug, reported and predicted (the prediction adds the deaths still pending investigation).
  data.cdc.gov dttw-5yxu  BRFSS Prevalence Data: binge drinking, heavy drinking, any drink in the last 30 days, current e-cigarette use and current
                          smoking, for PR and the median of the 50 states and DC (UW); the latest year by sex and age.
  data.cdc.gov hksd-2xuw  U.S. Chronic Disease Indicators: alcohol, binge drinking, vaping and any tobacco among high school students (from the Youth Risk
                          Behavior Survey), for PR and the US, overall and by sex.
  www2.census.gov         NST-EST2020-ALLDATA and NST-EST2025-ALLDATA: residents of PR and the US on 1 July of each year, for the rates per 100,000.
What is published: counts as CDC gives them. CDC leaves out counts from 1 to 9; any count under 10 is left out here too, and so is any number of survey
respondents under 10. Island level only: none of these sources has a municipio.
"""

import argparse
import csv
import io
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "substance_use"
RAW = CACHE / "substance_use_raw.json"
OUT = DATA / "substance_use.json"
VSRR = "https://data.cdc.gov/resource/xkb8-kh2a.json"
BRFSS = "https://data.cdc.gov/resource/dttw-5yxu.json"
CDI = "https://data.cdc.gov/resource/hksd-2xuw.json"
NST = {"2020": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/state/totals/nst-est2020-alldata.csv",
       "2025": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/state/totals/NST-EST2025-ALLDATA.csv"}
UA = {"User-Agent": "pr-data-observatory/1.0 (open-data build)"}
FLOOR = 10   # the observatory's floor for counts of people: a count, or a number of respondents, under 10 is not published

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
# key, CDC's indicator name (VSRR)
DRUGS = [
    ("all", "Number of Drug Overdose Deaths"),
    ("opioids", "Opioids (T40.0-T40.4,T40.6)"),
    ("synthetic", "Synthetic opioids, excl. methadone (T40.4)"),
    ("cocaine", "Cocaine (T40.5)"),
    ("heroin", "Heroin (T40.1)"),
    ("semisynthetic", "Natural & semi-synthetic opioids (T40.2)"),
    ("methadone", "Methadone (T40.3)"),
    ("psychostimulants", "Psychostimulants with abuse potential (T43.6)"),
]
SPECIFIED = "Percent with drugs specified"
# key, topic, a word the question must hold ("" for any), the accepted answers (lower case, exact)
ADULTS = [
    ("binge", "Binge Drinking", "", ("yes",)),
    ("heavy", "Heavy Drinking", "", ("yes", "meet criteria for heavy drinking")),
    ("any_drink", "Alcohol Consumption", "", ("yes",)),
    ("ecig", "E-Cigarette Use", "current e-cigarette user", ("current e-cigarette user",)),
    ("smoking", "Current Smoker Status", "", ("yes",)),
]
BREAKS = {"Sex": "sex", "Age Group": "age"}
# key, CDI question (exact)
YOUTH = [
    ("hs_alcohol", "Alcohol use among high school students"),
    ("hs_binge", "Binge drinking prevalence among high school students"),
    ("hs_vape", "Current electronic vapor product use among high school students"),
    ("hs_tobacco", "Current tobacco use of any tobacco product among high school students"),
]
SOURCES = {
    "cdc_vsrr_overdose": {"name": "CDC, National Center for Health Statistics, VSRR Provisional Drug Overdose Death Counts", "url": "https://data.cdc.gov/d/xkb8-kh2a",
                          "license": "US Government work (no US copyright); cite CDC/NCHS",
                          "note": "Counts by jurisdiction where the death occurred, in the 12 months ending with each month; provisional and updated every month."},
    "cdc_brfss": {"name": "CDC, Behavioral Risk Factor Surveillance System (BRFSS): Prevalence Data, 2011 to present", "url": "https://www.cdc.gov/brfss/",
                  "license": "US Government work (no US copyright); cite CDC",
                  "note": "Puerto Rico's survey is carried out by the Puerto Rico Department of Health with CDC. Dataset dttw-5yxu on data.cdc.gov."},
    "cdc_cdi": {"name": "CDC, U.S. Chronic Disease Indicators", "url": "https://data.cdc.gov/d/hksd-2xuw", "license": "US Government work (no US copyright); cite CDC",
                "note": "The high school figures come from the Youth Risk Behavior Survey (YRBS), dataset hksd-2xuw on data.cdc.gov."},
    "census_pep": {"name": "US Census Bureau, Population Estimates Program: state totals (NST-EST2020-ALLDATA, NST-EST2025-ALLDATA)",
                   "url": "https://www2.census.gov/programs-surveys/popest/datasets/", "license": "US Government work (no US copyright)",
                   "note": "Residents on 1 July of each year, for the rates per 100,000."},
}


def log(*a):
    print(*a, flush=True)


def socrata(url, where, keep):
    import requests
    rows, off = [], 0
    while True:
        r = requests.get(url, params={"$where": where, "$limit": 50000, "$offset": off, "$order": ":id"}, headers=UA, timeout=180)
        r.raise_for_status()
        page = r.json()
        rows += [{k: x.get(k) for k in keep} for x in page]
        if len(page) < 50000:
            return rows
        off += 50000


def population(text):
    """{year: {'PR': n, 'US': n}} from a Census NST-EST ALLDATA file."""
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        loc = {"United States": "US", "Puerto Rico": "PR"}.get(r["NAME"])
        if not loc:
            continue
        for k, v in r.items():
            if k.startswith("POPESTIMATE") and k[11:].isdigit() and len(k) == 15:
                out.setdefault(k[11:], {})[loc] = int(v)
    return out


def refresh():
    import requests
    out = {"read": date.today().isoformat()}
    out["vsrr"] = socrata(VSRR, "state in ('PR','US')", ("state", "year", "month", "period", "indicator", "data_value", "predicted_value", "percent_complete",
                                                       "percent_pending_investigation", "footnote"))
    topics = ",".join("'" + a[1] + "'" for a in ADULTS)
    out["brfss"] = socrata(BRFSS, f"locationabbr in ('PR','UW') and topic in ({topics})", ("year", "locationabbr", "topic", "question", "response", "break_out",
                                                                                          "break_out_category", "data_value", "confidence_limit_low",
                                                                                          "confidence_limit_high", "sample_size"))
    qs = ",".join("'" + q.replace("'", "''") + "'" for q in [y[1] for y in YOUTH])
    out["cdi"] = socrata(CDI, f"locationabbr in ('PR','US') and question in ({qs}) and stratificationcategory1 in ('Overall','Sex')",
                         ("yearstart", "yearend", "locationabbr", "question", "datavaluetype", "datavalue", "lowconfidencelimit", "highconfidencelimit",
                          "stratificationcategory1", "stratification1"))
    pop = {}
    for name, url in NST.items():
        r = requests.get(url, headers=UA, timeout=180)
        r.raise_for_status()
        part = population(r.content.decode("latin-1"))
        for y, v in part.items():
            if name == "2025" or y not in pop:   # the newer vintage wins for 2020
                pop[y] = v
    out["population"] = pop
    log(f"  VSRR {len(out['vsrr']):,} rows, BRFSS {len(out['brfss']):,}, CDI {len(out['cdi']):,}, population {min(pop)}-{max(pop)}")
    if len(out["vsrr"]) < 1000 or not any(x["state"] == "PR" for x in out["vsrr"]) or len(out["brfss"]) < 200 or len(out["cdi"]) < 20:
        raise SystemExit("substance_use: fewer rows than expected from CDC; read the datasets before publishing")
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(out), encoding="utf-8")


def num(v, d=1):
    try:
        return round(float(v), d)
    except (TypeError, ValueError):
        return None


def count(v):
    try:
        n = int(round(float(v)))
    except (TypeError, ValueError):
        return None
    return n if n >= FLOOR else None


def ym(x):
    return f"{int(x['year']):04d}-{MONTHS.index(x['month']) + 1:02d}"


def overdose(rows, pop):
    rows = [x for x in rows if (x.get("period") or "12 month-ending") == "12 month-ending"]
    months = sorted({ym(x) for x in rows if x["state"] == "PR" and x["indicator"] == DRUGS[0][1] and x.get("data_value") not in (None, "")})
    if not months:
        raise SystemExit("substance_use: no overdose counts for Puerto Rico")
    idx = {m: k for k, m in enumerate(months)}

    def series(state, indicator, field):
        a = [None] * len(months)
        for x in rows:
            if x["state"] == state and x["indicator"] == indicator and ym(x) in idx:
                a[idx[ym(x)]] = count(x.get(field)) if field != "percent" else num(x.get("data_value"))
        return a
    drugs = {}
    for key, name in DRUGS:
        rep, pred = series("PR", name, "data_value"), series("PR", name, "predicted_value")
        if any(v is not None for v in rep):
            drugs[key] = {"reported": rep, "predicted": pred}
    pending, incomplete = [None] * len(months), []
    for x in rows:
        if x["state"] == "PR" and x["indicator"] == DRUGS[0][1] and ym(x) in idx:
            pending[idx[ym(x)]] = num(x.get("percent_pending_investigation"), 2)
            if "underreported" in (x.get("footnote") or "").lower():
                incomplete.append(ym(x))
    us_rep, us_pred = series("US", DRUGS[0][1], "data_value"), series("US", DRUGS[0][1], "predicted_value")
    last_pop = max(pop)

    def rate(vals, loc):
        return [round(v / pop.get(m[:4], pop[last_pop])[loc] * 1e5, 1) if v is not None else None for v, m in zip(vals, months)]
    pr_pred = [p if p is not None else r for p, r in zip(drugs["all"]["predicted"], drugs["all"]["reported"])]
    us_best = [p if p is not None else r for p, r in zip(us_pred, us_rep)]
    return {"months": months, "drugs": drugs, "specified": series("PR", SPECIFIED, "percent"), "pending": pending, "incomplete": sorted(incomplete),
            "us": {"reported": us_rep, "predicted": us_pred}, "rate": {"pr": rate(pr_pred, "PR"), "us": rate(us_best, "US")},
            "population_years": [min(pop), last_pop]}


def adults(rows):
    years = sorted({int(x["year"]) for x in rows if x["locationabbr"] == "PR"})
    out = []
    for key, topic, word, answers in ADULTS:
        sel = [x for x in rows if x["topic"] == topic and word in (x.get("question") or "").lower() and (x.get("response") or "").lower() in answers]

        def one(loc, y):   # one row per year: a topic asked under two wordings in a year keeps the first
            got = [x for x in sel if x["locationabbr"] == loc and int(x["year"]) == y and (x.get("break_out") or "Overall") == "Overall"]
            got.sort(key=lambda x: x.get("question") or "")
            return got[0] if got else None
        pr = [one("PR", y) for y in years]
        us = [one("UW", y) for y in years]
        val = [num(r.get("data_value")) if r else None for r in pr]
        have = [y for y, v in zip(years, val) if v is not None]
        if not have:
            raise SystemExit(f"substance_use: no Puerto Rico value for {key}")
        last = have[-1]
        groups = {}
        for cat, name in BREAKS.items():
            g = [x for x in sel if x["locationabbr"] == "PR" and int(x["year"]) == last and x.get("break_out_category") == cat]
            seen, keep = set(), []
            for x in sorted(g, key=lambda x: (x["break_out"], x.get("question") or "")):
                if x["break_out"] not in seen:
                    seen.add(x["break_out"])
                    keep.append(x)
            keep.sort(key=lambda x: (0 if name == "sex" and x["break_out"].lower().startswith("f") else 1, x["break_out"]))
            groups[name] = [[x["break_out"], num(x.get("data_value")), num(x.get("confidence_limit_low")), num(x.get("confidence_limit_high")),
                             count(x.get("sample_size")) if num(x.get("data_value")) is not None else None] for x in keep]
        out.append({"key": key, "first": have[0], "last": last, "pr": val,
                    "lo": [num(r.get("confidence_limit_low")) if r and v is not None else None for r, v in zip(pr, val)],
                    "hi": [num(r.get("confidence_limit_high")) if r and v is not None else None for r, v in zip(pr, val)],
                    "n": [count(r.get("sample_size")) if r and v is not None else None for r, v in zip(pr, val)],
                    "us": [num(r.get("data_value")) if r else None for r in us], "by_year": last, "by": groups})
    return {"years": years, "indicators": out}


def youth(rows):
    years = sorted({int(x["yearend"]) for x in rows if x["locationabbr"] == "PR" and x["question"] in [q for _, q in YOUTH]})
    out = []
    for key, q in YOUTH:
        sel = [x for x in rows if x["question"] == q and (x.get("datavaluetype") or "") == "Crude Prevalence"]

        def get(loc, y, cat="Overall", strat=None):
            for x in sel:
                if x["locationabbr"] == loc and int(x["yearend"]) == y and x["stratificationcategory1"] == cat and (strat is None or x["stratification1"] == strat):
                    return x
            return None
        pr = [get("PR", y) for y in years]
        val = [num(r.get("datavalue")) if r else None for r in pr]
        have = [y for y, v in zip(years, val) if v is not None]
        if not have:
            raise SystemExit(f"substance_use: no Puerto Rico value for {key}")
        last = have[-1]
        sex = [[s, num(r.get("datavalue")), num(r.get("lowconfidencelimit")), num(r.get("highconfidencelimit"))] for s in ("Female", "Male") for r in [get("PR", last, "Sex", s)] if r]
        out.append({"key": key, "last": last, "pr": val, "lo": [num(r.get("lowconfidencelimit")) if r else None for r in pr],
                    "hi": [num(r.get("highconfidencelimit")) if r else None for r in pr],
                    "us": [num(r.get("datavalue")) if (r := get("US", y)) else None for y in years], "by_year": last, "sex": sex})
    return {"years": years, "indicators": out}


def assemble(raw):
    od = overdose(raw["vsrr"], raw["population"])
    ad = adults(raw["brfss"])
    yo = youth(raw["cdi"])
    notes = {"read": raw["read"], "level": "Puerto Rico as a whole; none of these sources has a municipio",
             "overdose": "deaths in the 12 months ending with each month, by the jurisdiction where the death occurred; provisional; 'predicted' adds the deaths "
                         "CDC expects once the pending investigations close; a death with several drugs counts under each",
             "adults": "adults aged 18 and over living in households; the comparison is CDC's median of the 50 states and DC",
             "youth": "high school students (Youth Risk Behavior Survey); the comparison is the United States",
             "floor": FLOOR}
    return {"as_of": raw["read"], "overdose": od, "adults": ad, "youth": yo, "sources": SOURCES, "notes": notes}


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not RAW.exists():
        log("substance_use: cache/substance_use/substance_use_raw.json is missing (python substance_use.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(json.loads(RAW.read_text(encoding="utf-8")))
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    od = doc["overdose"]
    k = len(od["months"]) - 1
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): overdose {od['months'][0]} to {od['months'][-1]}, drugs {list(od['drugs'])}")
    log(f"  12 months to {od['months'][k]}: reported {od['drugs']['all']['reported'][k]}, predicted {od['drugs']['all']['predicted'][k]}, "
        f"rate PR {od['rate']['pr'][k]} vs US {od['rate']['us'][k]} per 100,000")
    for i in doc["adults"]["indicators"]:
        j = doc["adults"]["years"].index(i["last"])
        log(f"  adults {i['key']:12s} {i['first']}-{i['last']} PR {i['pr'][j]}% ({i['lo'][j]}-{i['hi'][j]}) n={i['n'][j]} median state {i['us'][j]}%")
    for i in doc["youth"]["indicators"]:
        j = doc["youth"]["years"].index(i["last"])
        log(f"  youth  {i['key']:12s} {i['last']} PR {i['pr'][j]}% vs US {i['us'][j]}%  sex {i['sex']}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
