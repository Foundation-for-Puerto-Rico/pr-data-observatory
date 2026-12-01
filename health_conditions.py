"""Health conditions of adults in Puerto Rico for the PR Data Observatory: the share of adults who report each chronic condition and risk factor, every year
since 2011, from CDC's Behavioral Risk Factor Surveillance System (BRFSS). HANDOFF decision 114, step 1; docs/health-conditions.md. The data of the Knowledge
Area page health-conditions.html.

    python health_conditions.py --refresh   # read CDC's two BRFSS prevalence datasets into cache/health_conditions/, then build
    python health_conditions.py             # build site/data/health_conditions.json from the cache (no network)
    python health_conditions.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (nothing written)

What is read (data.cdc.gov, Socrata, no key; US Government works):
  dttw-5yxu  BRFSS Prevalence Data (2011 to present): crude prevalence with its 95% confidence interval and sample size, for Puerto Rico (PR) and for the
             median of the 50 states and DC (UW, "All States and DC (median)"), overall and by sex, age group, household income and education.
  d2rk-yvas  BRFSS Age-Adjusted Prevalence Data (2011 to present): the same shares adjusted to the 2000 US standard population, overall, for PR and UW.
What is published: for each indicator of INDICATORS, Puerto Rico's crude share by year with its interval and the number of respondents who gave the answer,
the median state's share, the two age-adjusted series, and the latest year's shares by sex, age, income and education. A share CDC suppresses (too few
respondents) stays empty, with its number of respondents; no number of respondents under 10 is published. The survey is of adults 18 and over living in households, by telephone; Puerto Rico's is run by the Department of Health with CDC.
Island level only: the survey's public data has no municipio, and the observatory models none (decision 114).
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "health_conditions"
RAW = CACHE / "brfss_pr.json"
OUT = DATA / "health_conditions.json"
CRUDE = "https://data.cdc.gov/resource/dttw-5yxu.json"
ADJ = "https://data.cdc.gov/resource/d2rk-yvas.json"
UA = {"User-Agent": "pr-data-observatory/1.0 (open-data build)"}
FIRST_YEAR = 2011

# key, kind, topic, a word the question must hold ("" for any), the start of the response (lower case)
INDICATORS = [
    ("hypertension", "condition", "High Blood Pressure", "", "yes"),
    ("cholesterol", "condition", "Cholesterol High", "", "yes"),
    ("diabetes", "condition", "Diabetes", "", "yes"),
    ("arthritis", "condition", "Arthritis", "told they have arthritis", "yes"),
    ("depression", "condition", "Depression", "", "yes"),
    ("asthma", "condition", "Asthma", "currently have asthma", "yes"),
    ("copd", "condition", "COPD", "", "yes"),
    ("chd", "condition", "Cardiovascular Disease", "angina or coronary", "yes"),
    ("heart_attack", "condition", "Cardiovascular Disease", "heart attack", "yes"),
    ("stroke", "condition", "Cardiovascular Disease", "stroke", "yes"),
    ("kidney", "condition", "Kidney", "", "yes"),
    ("fair_poor", "status", "Fair or Poor Health", "", "fair or poor health"),
    ("obesity", "risk", "BMI Categories", "", "obese"),
    ("no_exercise", "risk", "Exercise", "", "no"),
    ("smoking", "risk", "Current Smoker Status", "", "yes"),
]
BREAKS = {"Sex": "sex", "Age Group": "age", "Household Income": "income", "Education Attained": "education"}
SOURCES = {
    "cdc_brfss": {"name": "CDC, Behavioral Risk Factor Surveillance System (BRFSS): Prevalence Data and Age-Adjusted Prevalence Data, 2011 to present",
                  "url": "https://www.cdc.gov/brfss/", "license": "US Government work (no US copyright); cite CDC",
                  "note": "Puerto Rico's survey is carried out by the Puerto Rico Department of Health with CDC. Datasets dttw-5yxu and d2rk-yvas on data.cdc.gov."},
}


def log(*a):
    print(*a, flush=True)


def refresh():
    import requests
    topics = sorted({i[2] for i in INDICATORS})
    inlist = ",".join("'" + t.replace("'", "''") + "'" for t in topics)
    out = {}
    for name, url in (("crude", CRUDE), ("adjusted", ADJ)):
        rows, off = [], 0
        while True:
            where = f"locationabbr in ('PR','UW') and topic in ({inlist})" if name == "crude" else f"topic in ({inlist})"   # the age-adjusted file has no median row: every state is read
            r = requests.get(url, params={"$where": where, "$limit": 50000, "$offset": off, "$order": ":id"}, headers=UA, timeout=180)
            r.raise_for_status()
            page = r.json()
            rows += page
            if len(page) < 50000:
                break
            off += 50000
        keep = ("year", "locationabbr", "topic", "question", "response", "break_out", "break_out_category", "data_value", "confidence_limit_low", "confidence_limit_high",
                "sample_size", "data_value_type")
        out[name] = [{k: x.get(k) for k in keep} for x in rows]
        log(f"  {name}: {len(rows):,} rows")
    out["adjusted"] = [x for x in out["adjusted"] if x["locationabbr"] == "PR"] + state_median(out["adjusted"])
    if len(out["crude"]) < 5000 or not any(x["locationabbr"] == "PR" for x in out["adjusted"]):
        raise SystemExit("health_conditions: fewer rows than expected from CDC; read the datasets before publishing")
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps({"read": date.today().isoformat(), **out}), encoding="utf-8")


NOT_STATES = ("PR", "GU", "VI", "AS", "MP", "US", "UW")


def state_median(rows):
    """Rows for 'UW' made here: the median, over the 50 states and DC that have a value, of each age-adjusted share (CDC publishes that median for the crude
    shares only). Each row keeps how many states it rests on."""
    import statistics
    groups = {}
    for x in rows:
        if x["locationabbr"] in NOT_STATES or (x.get("break_out") or "Overall") != "Overall" or x.get("data_value") in (None, ""):
            continue
        groups.setdefault((x["year"], x["topic"], x["question"], x["response"]), []).append(float(x["data_value"]))
    return [{"year": y, "locationabbr": "UW", "topic": t, "question": q, "response": r, "break_out": "Overall", "break_out_category": "Overall",
             "data_value": round(statistics.median(v), 1), "sample_size": len(v), "data_value_type": "Age-adjusted Prevalence (median of states, computed)"}
            for (y, t, q, r), v in sorted(groups.items())]


def num(v, d=1):
    try:
        return round(float(v), d)
    except (TypeError, ValueError):
        return None


FLOOR = 10   # a number of respondents below this is not published, and neither is one beside a share CDC suppressed (the observatory's floor for counts of people)


def count(v):
    try:
        n = int(float(v))
    except (TypeError, ValueError):
        return None
    return n if n >= FLOOR else None


def pick(rows, topic, word, resp):
    def ok(r):   # "yes" and "no" exactly ("Yes, pregnancy-related" is another answer); the others by how they start ("Obese (BMI 30.0 - 99.8)")
        r = (r or "").lower()
        return r == resp if resp in ("yes", "no") else r.startswith(resp)
    return [x for x in rows if x["topic"] == topic and word in (x.get("question") or "").lower() and ok(x.get("response"))]


def order(kind, label):
    """A sort key for the groups of a breakdown: ages and incomes in their own order, the rest as CDC gives them."""
    import re
    m = re.search(r"\d[\d,]*", label)
    n = int(m.group(0).replace(",", "")) if m else 0
    if kind == "income" and label.lower().startswith("less"):
        n = -1
    if kind == "education":
        n = ["less than h.s.", "h.s. or g.e.d.", "some post-h.s.", "college graduate"].index(label.lower()) if label.lower() in ("less than h.s.", "h.s. or g.e.d.", "some post-h.s.", "college graduate") else 9
    if kind == "sex":
        n = 0 if label.lower().startswith("f") else 1
    return n


def assemble(raw):
    crude, adj = raw["crude"], raw["adjusted"]
    years = sorted({int(x["year"]) for x in crude if x["locationabbr"] == "PR" and int(x["year"]) >= FIRST_YEAR})
    inds = []
    for key, kind, topic, word, resp in INDICATORS:
        rows = [x for x in pick(crude, topic, word, resp) if (x.get("data_value_type") or "Crude Prevalence") == "Crude Prevalence"]
        arow = pick(adj, topic, word, resp)

        def series(src, loc, field="data_value"):
            by = {int(x["year"]): x for x in src if x["locationabbr"] == loc and (x.get("break_out") or "Overall") == "Overall"}
            return [num(by[y].get(field)) if y in by else None for y in years], by
        pr, by_pr = series(rows, "PR")
        us, _ = series(rows, "UW")
        pr_adj, _ = series(arow, "PR")
        us_adj, _ = series(arow, "UW")
        lo = [num(by_pr[y].get("confidence_limit_low")) if y in by_pr else None for y in years]
        hi = [num(by_pr[y].get("confidence_limit_high")) if y in by_pr else None for y in years]
        n = [count(by_pr[y].get("sample_size")) if y in by_pr and pr[k] is not None else None for k, y in enumerate(years)]
        have = [y for y, v in zip(years, pr) if v is not None]
        if not have:
            raise SystemExit(f"health_conditions: no Puerto Rico value for {key}")
        last = have[-1]
        groups = {}
        for cat, name in BREAKS.items():
            g = [x for x in rows if x["locationabbr"] == "PR" and int(x["year"]) == last and x.get("break_out_category") == cat]
            g.sort(key=lambda x: order(name, x["break_out"]))
            groups[name] = [[x["break_out"], num(x.get("data_value")), num(x.get("confidence_limit_low")), num(x.get("confidence_limit_high")),
                             count(x.get("sample_size")) if num(x.get("data_value")) is not None else None] for x in g]
        inds.append({"key": key, "kind": kind, "first": have[0], "last": last, "pr": pr, "lo": lo, "hi": hi, "n": n, "us": us, "pr_adj": pr_adj, "us_adj": us_adj,
                     "by_year": last, "by": groups})
    notes = {"read": raw["read"], "indicators": len(inds), "years": [years[0], years[-1]],
             "population": "adults aged 18 and over living in households",
             "comparison": "the median of the 50 states and the District of Columbia: CDC's own for the crude shares (UW); for the age-adjusted shares, computed here from CDC's state values",
             "odd_years": "High blood pressure and high cholesterol are asked in odd years only.",
             "level": "Puerto Rico as a whole; the public data has no municipio"}
    return {"as_of": raw["read"], "years": years, "indicators": inds, "sources": SOURCES, "notes": notes}


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not RAW.exists():
        log("health_conditions: cache/health_conditions/brfss_pr.json is missing (python health_conditions.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(json.loads(RAW.read_text(encoding="utf-8")))
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): {len(doc['indicators'])} indicators, {doc['years'][0]}-{doc['years'][-1]}")
    for i in doc["indicators"]:
        k = doc["years"].index(i["last"])
        log(f"  {i['key']:13s} {i['last']} PR {i['pr'][k]}% ({i['lo'][k]}-{i['hi'][k]}) n={i['n'][k]}  median state {i['us'][k]}%  age-adjusted PR {i['pr_adj'][k]} vs {i['us_adj'][k]}  "
            f"groups {[len(v) for v in i['by'].values()]}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="read CDC's datasets first")
    ap.add_argument("--check", action="store_true", help="rebuild from the cache and compare with the published file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
