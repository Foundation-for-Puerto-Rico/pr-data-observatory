"""Population by age group, every year from 2010 to 2025, for the 78 municipios: the US Census Bureau's Population Estimates (roadmap DX-4, wanted row
pop-estimates). The American Community Survey already gives ages by municipio (population_series.json), but only as five-year windows from 2017-2021 on;
these are yearly estimates of 1 July, back to 2010, which show how fast each municipio is aging.

    python pep_age.py --refresh   # read the two Census Bureau files into cache/pep_age/, then build
    python pep_age.py             # build site/data/pep_age_series.json from the cache (no network)
    python pep_age.py --check     # rebuild and exit 1 when the published file is not what it gives (nothing written)

Sources (US Government work; no key):
  2010-2019  PRM-EST2020-AGESEX (Vintage 2020, municipios of Puerto Rico by age and sex), YEAR 3 to 12 = 1 July 2010 to 1 July 2019
  2020-2025  CC-EST2025-AGESEX-72 (Vintage 2025), YEAR 2 to 7 = 1 July 2020 to 1 July 2025
The two vintages rest on different censuses (2010 and 2020): the step between 2019 and 2020 mixes real change with the new census base. The file says so.

Writes site/data/pep_age_series.json in the shape of economy_series.json (years, geo with the 78 municipios and Puerto Rico "72", vars): for each age group
the people (pep_age*) and their share of the residents (pep_age*_pct), and the median age (pep_median_age). The municipios' median age is the Census
Bureau's; Puerto Rico's is computed here from the 18 five-year groups of the island's total (linear inside the group that holds the middle person), which
the Census Bureau's municipio files do not give.
"""

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "pep_age"
OUT = DATA / "pep_age_series.json"
F2010 = CACHE / "prm-est2020-agesex.csv"
F2020 = CACHE / "cc-est2025-agesex-72.csv"
URLS = {
    F2010: "https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/municipios/asrh/PRM-EST2020-AGESEX.csv",
    F2020: "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/puerto-rico/asrh/cc-est2025-agesex-72.csv",
}
UA = {"User-Agent": "pr-digital-twin/1.0 (open-data build)"}
YEARS10 = {str(c): 2007 + c for c in range(3, 13)}   # YEAR 3 .. 12 -> 2010 .. 2019 (1 July)
YEARS20 = {str(c): 2018 + c for c in range(2, 8)}    # YEAR 2 .. 7 -> 2020 .. 2025 (1 July)
FIVE = ["04", "59", "1014", "1519", "2024", "2529", "3034", "3539", "4044", "4549", "5054", "5559", "6064", "6569", "7074", "7579", "8084", "85PLUS"]
# (key, label, the Census Bureau's columns that add up to the group)
GROUPS = [("age0to4", "Children under 5", ["UNDER5_TOT"]),
          ("age5to17", "Children 5 to 17", ["AGE513_TOT", "AGE1417_TOT"]),
          ("age18to24", "Young adults 18 to 24", ["AGE1824_TOT"]),
          ("age25to44", "Adults 25 to 44", ["AGE2544_TOT"]),
          ("age45to64", "Adults 45 to 64", ["AGE4564_TOT"]),
          ("age65plus", "People 65 and over", ["AGE65PLUS_TOT"]),
          ("age85plus", "People 85 and over", ["AGE85PLUS_TOT"])]
G = "Population · Age, yearly estimates"
SRC = "census_pep"


def log(*a):
    print(*a, flush=True)


def refresh():
    import requests
    CACHE.mkdir(parents=True, exist_ok=True)
    for p, u in URLS.items():
        r = requests.get(u, headers=UA, timeout=180)
        r.raise_for_status()
        p.write_bytes(r.content)
        log(f"  {p.name}: {len(r.content) / 1024:,.0f} KB")


def rows():
    """{year: {geoid: row}} of 1 July of each year, from the two files."""
    out = {}
    for path, years in ((F2010, YEARS10), (F2020, YEARS20)):
        for r in csv.DictReader(open(path, encoding="latin-1")):
            if r["SUMLEV"] == "050" and r["YEAR"] in years:
                out.setdefault(years[r["YEAR"]], {})["72" + r["MUNICIPIO"].zfill(3)] = r
    for y, by in out.items():
        if len(by) != 78:
            raise SystemExit(f"pep_age: {len(by)} municipios in {y} (78 expected)")
    if sorted(out) != list(range(2010, 2026)):
        raise SystemExit(f"pep_age: years {sorted(out)} (2010 to 2025 expected)")
    return out


def median_age(groups):
    """The median age of 18 five-year counts (the last open, 85+), linear inside the group that holds the middle person."""
    half, run = sum(groups) / 2, 0
    for i, n in enumerate(groups):
        if run + n >= half and n:
            return round(5 * i + 5 * (half - run) / n, 1)
        run += n
    return None


def build(check=False):
    data = rows()
    years = sorted(data)
    ids = sorted(data[years[0]])
    names = [data[years[-1]][g]["NAME"].replace(" Municipio", "") for g in ids]
    vars_ = []
    total = {y: {g: int(data[y][g]["POPESTIMATE"]) for g in ids} for y in years}
    tot_pr = {y: sum(total[y].values()) for y in years}
    for key, label, cols in GROUPS:
        cnt = {y: [sum(int(data[y][g][c]) for c in cols) for g in ids] for y in years}
        for y in years:
            cnt[y].append(sum(cnt[y]))
        common = {"group": G, "sources": [SRC], "ref": "US Census Bureau, Population Estimates by age and sex for the municipios (Vintage 2020 for 2010-2019, Vintage 2025 for 2020-2025), 1 July of each year"}
        vars_.append({"key": f"pep_{key}", "label": f"{label} (estimate)", "unit": "people", "d": 0, "type": "count", **common,
                      "definition": f"{label}: the Census Bureau's estimate of the residents of that age on 1 July of the year.",
                      "years": {str(y): cnt[y] for y in years}})
        vars_.append({"key": f"pep_{key}_pct", "label": f"{label} (estimate, % of residents)", "unit": "%", "d": 1, "type": "rate", **common,
                      "definition": f"{label} per 100 residents, from the Census Bureau's estimates of 1 July of the year.",
                      "years": {str(y): [round(100 * c / t, 1) if t else None for c, t in zip(cnt[y], [*[total[y][g] for g in ids], tot_pr[y]])] for y in years}})
    med = {}
    for y in years:
        island = [sum(int(data[y][g][f"AGE{k}_TOT"]) for g in ids) for k in FIVE]
        med[str(y)] = [float(data[y][g]["MEDIAN_AGE_TOT"]) for g in ids] + [median_age(island)]
    vars_.append({"key": "pep_median_age", "label": "Median age (estimate)", "unit": "years", "d": 1, "type": "level", "group": G, "sources": [SRC],
                  "ref": "US Census Bureau, Population Estimates (Vintage 2020 and Vintage 2025), 1 July of each year; Puerto Rico's figure computed by the observatory from the island's five-year groups",
                  "definition": "The age that splits the residents in two halves, half younger and half older, on 1 July of the year. The municipios' figures are the Census Bureau's; Puerto Rico's is computed here from the 18 five-year age groups of the island (linear inside the group that holds the middle person).",
                  "years": med})
    pr10, pr25 = tot_pr[2010], tot_pr[2025]
    old = lambda y: next(v for v in vars_ if v["key"] == "pep_age65plus_pct")["years"][str(y)][-1]
    doc = {"as_of": "2025-07-01", "years": years, "geo": {"ids": [*ids, "72"], "names": [*names, "Puerto Rico"]}, "vars": vars_,
           "sources": {SRC: {"name": "US Census Bureau, Population Estimates by age and sex, municipios of Puerto Rico", "url": "https://www.census.gov/programs-surveys/popest.html",
                             "license": "US Government work (no US copyright)", "note": "PRM-EST2020-AGESEX (Vintage 2020: 1 July 2010 to 2019) and CC-EST2025-AGESEX-72 (Vintage 2025: 1 July 2020 to 2025)."}},
           "notes": {"time": "1 July of each year, 2010 to 2025", "vintages": "2010-2019 from Vintage 2020 (2010 census base); 2020-2025 from Vintage 2025 (2020 census base): the step from 2019 to 2020 mixes real change with the new census base",
                     "island": {"residents_2010": pr10, "residents_2025": pr25, "age65plus_pct_2010": old(2010), "age65plus_pct_2025": old(2025),
                                "median_age_2010": med["2010"][-1], "median_age_2025": med["2025"][-1]},
                     "median_age_island": "computed by the observatory from the island's 18 five-year groups (the municipio files give no island row)"}}
    log(f"pep_age: {len(years)} years, {len(ids)} municipios; Puerto Rico {pr10:,} residents in 2010, {pr25:,} in 2025; 65 and over {old(2010)}% -> {old(2025)}%; "
        f"median age {med['2010'][-1]} -> {med['2025'][-1]}")
    text = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    if check:
        cur = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = cur is not None and {k: v for k, v in cur.items() if k not in ("built", "source_ids")} == json.loads(text)
        print(f"{OUT.name} matches the cache" if same else f"{OUT.name} is not what the cache gives: run python pep_age.py")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name}: {OUT.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.refresh:
        refresh()
    raise SystemExit(build(check=a.check))
