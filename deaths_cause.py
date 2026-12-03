"""Deaths by cause by municipio for the PR Data Observatory: how many residents of each municipio died of each of seven chronic causes, and of any cause,
in 2017 to 2021, and the age-adjusted rate. HANDOFF decision 114, step 3; docs/deaths-by-cause.md.

    python deaths_cause.py --refresh   # read the death records and the population files into cache/deaths/, count, then build
    python deaths_cause.py             # build site/data/deaths_cause_series.json from the counts in the cache (no network)
    python deaths_cause.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (nothing written)

What is read:
  Registro Demográfico, "Defunciones registradas" (Instituto de Estadísticas de Puerto Rico, datos.estadisticas.pr; CC BY): one row for each death
  registered since 2017, with the municipio of residence, the age and the underlying cause of death (ICD-10). Two CSV files, about 90 MB.
  US Census Bureau, population by age for each municipio: the intercensal estimates of 2010-2020 (1 July 2017, 2018 and 2019) and the Vintage 2025
  estimates (1 July 2020 and 2021).
The death records hold one row for each person. They stay in cache/deaths/ on the machine that builds: this script publishes counts only, never one
below FLOOR (10), and no rate that rests on fewer than RATE_FLOOR (20) deaths. No row, name or date of a person leaves the cache.
When a single municipio is below the floor for a cause, a second one is withheld with it, so that the island's total does not give the small count away.
What is published, for the 78 municipios and Puerto Rico, for the five years 2017 to 2021 together (labeled 2021): for each cause, the number of deaths
and the deaths a year for each 100,000 residents, age-adjusted to the 2000 US standard population (direct method, five-year age groups to 85 and over).
The file of 2022 ends in November and is preliminary, so 2022 is not used.
A check (notes.check): the heart disease rate of adults aged 35 and over computed here, against CDC's own for the same deaths (heart_stroke_series.json).
"""

import argparse
import csv
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "deaths"
COUNTS = CACHE / "counts.json"
OUT = DATA / "deaths_cause_series.json"
GEO = DATA / "population_series.json"
HEART = DATA / "heart_stroke_series.json"
UA = {"User-Agent": "pr-data-observatory/1.0 (open-data build)"}
BASE = "https://datos.estadisticas.pr/dataset/bc0de091-b513-4b48-bfaa-c238522e180a/resource/"
FILES = {
    "regdem-def-2017-2019.csv": BASE + "953fa091-2fc3-4020-8c3e-77b79c2bc0eb/download/regdem-def-2017-2019.csv",
    "regdem-def-2020-hasta-noviembre-2022_pre.csv": BASE + "4a101c95-5702-489d-b839-34ef2a12c9d4/download/regdem-def-2020-hasta-noviembre-2022_pre.csv",
    "cc-est2020int-agesex-72.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2010-2020/intercensal/county/asrh/cc-est2020int-agesex-72.csv",
    "cc-est2025-agesex-72.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/puerto-rico/asrh/cc-est2025-agesex-72.csv",
}
YEARS = (2017, 2018, 2019, 2020, 2021)
# population on 1 July of each year: (file, the file's YEAR code)
POP_YEARS = {2017: ("cc-est2020int-agesex-72.csv", "9"), 2018: ("cc-est2020int-agesex-72.csv", "10"), 2019: ("cc-est2020int-agesex-72.csv", "11"),
             2020: ("cc-est2025-agesex-72.csv", "2"), 2021: ("cc-est2025-agesex-72.csv", "3")}
POP_CHECK = {2017: 3410837, 2018: 3290690, 2019: 3302691, 2020: 3281591, 2021: 3262731}   # the island's totals in the files of 2026-12-01: a file whose year codes moved stops the build
AGES = ["04", "59", "1014", "1519", "2024", "2529", "3034", "3539", "4044", "4549", "5054", "5559", "6064", "6569", "7074", "7579", "8084", "85PLUS"]
# The 2000 US standard population by five-year age group, per million (NCHS, Klein and Schoenborn 2001, table 1: the standard million)
# The rounded five-year figures add up to 1,000,001 (15 to 19 and 20 to 24 are each rounded up); the rate divides by their sum, so it does not matter.
STANDARD = [69135, 72533, 73032, 72169, 66478, 64529, 71044, 80762, 81851, 72118, 62716, 48454, 38793, 34264, 31773, 27000, 17842, 15508]
FLOOR, RATE_FLOOR = 10, 20
# key: (name, ICD-10 pattern of the underlying cause): the titles and codes of NCHS's list of rankable causes of death
CAUSES = {
    "all": ("All causes", r".*"),
    "heart": ("Heart disease", r"I0[0-9]|I11|I13|I2[0-9]|I[34][0-9]|I5[01]"),
    "cancer": ("Cancer", r"C[0-8][0-9]|C9[0-7]"),
    "diabetes": ("Diabetes", r"E1[0-4]"),
    "alzheimer": ("Alzheimer's disease", r"G30"),
    "stroke": ("Stroke", r"I6[0-9]"),
    "lung": ("Chronic lower respiratory diseases", r"J4[0-7]"),
    "kidney": ("Kidney disease", r"N0[0-7]|N1[7-9]|N2[5-7]"),
}
G = "Health · Deaths by cause, 2017-2021"
SOURCES = {
    "pr_death_records": {"name": "Registro Demográfico de Puerto Rico, Defunciones registradas (published by the Instituto de Estadísticas de Puerto Rico)",
                         "url": "https://datos.estadisticas.pr/dataset/defunciones-registradas", "license": "CC BY",
                         "note": "One row for each registered death; read on the building machine and counted. The observatory publishes counts of 10 or more and rates from 20 or more deaths."},
    "census_pep": {"name": "US Census Bureau, population estimates by age for the municipios: intercensal 2010-2020 and Vintage 2025",
                   "url": "https://www2.census.gov/programs-surveys/popest/datasets/", "license": "US Government work (no US copyright)",
                   "note": "cc-est2020int-agesex-72 (1 July 2017 to 2019) and cc-est2025-agesex-72 (1 July 2020 and 2021)."},
}
REF = "Counted by the observatory from the Registro Demográfico's file of registered deaths (Instituto de Estadísticas de Puerto Rico), with the Census Bureau's population by age (deaths_cause.py)"


def log(*a):
    print(*a, flush=True)


def fold(s):
    """A name without accents, case or punctuation, to match the municipios of the two files with the observatory's."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z]", "", s.lower())


def text(path):
    b = Path(path).read_bytes()
    try:
        return b.decode("utf-8-sig")
    except UnicodeDecodeError:
        return b.decode("cp1252")


def age_group(age, unit):
    """The index in AGES of a death's age, or None when the age is unknown. Ages in minutes, hours, days, weeks or months are under 1 year."""
    u = fold(unit)
    if not u or u.startswith("desc") or u.startswith("unk"):
        return None
    if not ("ano" in u or "year" in u or u.endswith("aos")):   # '1-135 AÑOS' may arrive with its Ñ lost
        return 0
    try:
        a = int(float(age))
    except (TypeError, ValueError):
        return None
    return None if a < 0 or a > 135 else min(a // 5, 17)


def cause_keys(code):
    c = (code or "").strip().upper()[:3]
    return [k for k, (_, pat) in CAUSES.items() if k == "all" or re.fullmatch(pat, c)]


def residence(row):
    """(is a resident of Puerto Rico, folded municipio name or '') for a row of either file."""
    if "ResidencePlace_muni" in row:
        return fold(row.get("ResidencePlace_st")) == "puertorico", fold(row.get("ResidencePlace_muni"))
    place = row.get("ResidencePlace") or ""
    st, _, muni = place.partition(",")
    return fold(st) == "puertorico", fold(muni)


def count_deaths(rows, names, years=YEARS):
    """Counts by municipio (index in names; the last is the island), cause and age group, from rows of the death files. Returns (counts, tally):
    counts[cause][place] is a list of 19 numbers, the 18 age groups and the deaths of unknown age."""
    at = {fold(n): i for i, n in enumerate(names[:-1])}
    isl = len(names) - 1
    C = {k: [[0] * 19 for _ in names] for k in CAUSES}
    T = {"rows": 0, "in_years": 0, "not_resident": 0, "municipio_unknown": 0, "age_unknown": 0, "no_cause": 0, "ill_defined": 0, "by_year": {str(y): 0 for y in years}}
    for x in rows:
        T["rows"] += 1
        try:
            y = int(x.get("DeathDate_Year") or 0)
        except ValueError:
            y = 0
        if y not in years:
            continue
        T["in_years"] += 1
        pr, muni = residence(x)
        if not pr:
            T["not_resident"] += 1
            continue
        T["by_year"][str(y)] += 1
        place = at.get(muni)
        if place is None:
            T["municipio_unknown"] += 1
        g = age_group(x.get("Age"), x.get("AgeUnit"))
        if g is None:
            T["age_unknown"] += 1
            g = 18
        code = (x.get("AcmeUnderlyingCauseCode") or "").strip()
        if not code:
            T["no_cause"] += 1
        elif code.upper().startswith("R"):
            T["ill_defined"] += 1
        for k in cause_keys(code) if code else ["all"]:
            C[k][isl][g] += 1
            if place is not None:
                C[k][place][g] += 1
    return C, T


def population(files, ids, years=YEARS):
    """Person-years by place and age group over the years: pop[place] is a list of 18 numbers. `files` maps a file name to its rows (dicts)."""
    at = {g: i for i, g in enumerate(ids[:-1])}
    P = [[0] * 18 for _ in ids]
    for y in years:
        name, code = POP_YEARS[y]
        tot = 0
        for x in files[name]:
            if x["YEAR"] != code:
                continue
            i = at.get("72" + str(x["MUNICIPIO"]).zfill(3))
            if i is None:
                raise SystemExit(f"deaths_cause: {name} has a municipio the observatory does not know: {x.get('MUNICIPIO')}")
            for a, col in enumerate(AGES):
                v = int(x[f"AGE{col}_TOT"])
                P[i][a] += v
                P[-1][a] += v
                tot += v
        if POP_CHECK.get(y) is not None and tot != POP_CHECK[y]:
            raise SystemExit(f"deaths_cause: the population of {y} in {name} is {tot:,}, not {POP_CHECK[y]:,}: the file changed, read it before publishing")
    return P


def adjusted(deaths, pop, first=0):
    """The age-adjusted rate per 100,000 a year (direct method): the age-specific rates weighted by the standard population, from age group `first` up.
    `deaths` and `pop` are over the same years, so their ratio is already a yearly rate. None when a group with deaths has no population."""
    w = sum(STANDARD[first:])
    r = 0.0
    for a in range(first, 18):
        if pop[a] <= 0:
            if deaths[a]:
                return None
            continue
        r += deaths[a] / pop[a] * STANDARD[a]
    return r / w * 100000


def withhold(n):
    """The counts that may be published: none under FLOOR. When one municipio alone is under it, the island's total minus the others would give its
    count away, so the smallest count that could be published is withheld with it (complementary suppression). The last number is the island's."""
    out = [v if v >= FLOOR else None for v in n]
    small = [i for i, v in enumerate(out[:-1]) if v is None]
    if len(small) == 1:
        i = min((i for i, v in enumerate(out[:-1]) if v is not None), key=lambda i: (out[i], i))
        out[i] = None
    return out


def refresh():
    import requests
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        try:
            with requests.get(url, headers=UA, timeout=600, stream=True) as r:
                r.raise_for_status()
                with open(CACHE / name, "wb") as f:
                    for chunk in r.iter_content(1 << 20):
                        f.write(chunk)
        except requests.exceptions.SSLError:
            # datos.estadisticas.pr serves its certificate without the intermediate one, which Python's own list of authorities cannot complete.
            # curl checks the same certificate against the operating system's list, which can: the check is kept, never switched off.
            import subprocess
            subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location", "--user-agent", UA["User-Agent"], "--output", str(CACHE / name), url], check=True)
        log(f"  {name}: {(CACHE / name).stat().st_size / 1e6:,.1f} MB")
    ids, names = geo()
    rows = []
    for name in list(FILES)[:2]:
        rows += list(csv.DictReader(text(CACHE / name).splitlines()))
    C, T = count_deaths(rows, names)
    files = {name: list(csv.DictReader(text(CACHE / name).splitlines())) for name in list(FILES)[2:]}
    P = population(files, ids)
    COUNTS.write_text(json.dumps({"read": date.today().isoformat(), "ids": ids, "counts": C, "population": P, "tally": T}), encoding="utf-8")
    log(f"  counted {T['in_years']:,} deaths of {YEARS[0]}-{YEARS[-1]} ({T['not_resident']:,} of people who lived elsewhere left out; {T['municipio_unknown']:,} with no municipio; {T['age_unknown']:,} with no age)")


def geo():
    g = json.loads(GEO.read_text(encoding="utf-8"))["geo"]
    return g["ids"], g["names"]


def check_cdc(C, P, ids):
    """The heart disease rate of ages 35 and over from these counts against CDC's (the mean of its windows 2017-2019 and 2019-2021, which cover the same
    five years): the island's two rates and the correlation over the municipios. None when the CDC file is not there."""
    if not HEART.exists():
        return None
    h = json.loads(HEART.read_text(encoding="utf-8"))
    v = next(x for x in h["vars"] if x["key"] == "hd_deaths")
    if not all(y in v["years"] for y in ("2019", "2021")) or h["geo"]["ids"] != ids:
        return None
    cdc = [None if a is None or b is None else (a + b) / 2 for a, b in zip(v["years"]["2019"], v["years"]["2021"])]
    mine = [adjusted(C["heart"][i][:18], P[i], first=7) for i in range(len(ids))]
    pairs = [(m, c) for m, c in zip(mine[:-1], cdc[:-1]) if m is not None and c is not None]
    n = len(pairs)
    mx, my = sum(p[0] for p in pairs) / n, sum(p[1] for p in pairs) / n
    sxy = sum((a - mx) * (b - my) for a, b in pairs)
    sxx, syy = sum((a - mx) ** 2 for a, _ in pairs), sum((b - my) ** 2 for _, b in pairs)
    return {"island_here": round(mine[-1], 1), "island_cdc": round(cdc[-1], 1), "island_difference_pct": round(mine[-1] / cdc[-1] * 100 - 100, 1),
            "municipios": n, "correlation": round(sxy / (sxx * syy) ** 0.5, 2),
            "note": "Heart disease, ages 35 and over, per 100,000, age-adjusted. Here: 2017-2021 pooled, not smoothed. CDC: the mean of its windows 2017-2019 and 2019-2021, smoothed across neighbours for the municipios."}


def assemble(raw, ids, names):
    if raw["ids"] != ids:
        raise SystemExit("deaths_cause: the counts in the cache were made for another list of municipios; run --refresh")
    C, P, T = raw["counts"], raw["population"], raw["tally"]
    label = str(YEARS[-1])
    span = f"{YEARS[0]}-{YEARS[-1]}"
    vars_, island = [], {}
    for key, (name, _) in CAUSES.items():
        n = [sum(C[key][i]) for i in range(len(ids))]
        rate = [adjusted(C[key][i][:18], P[i]) for i in range(len(ids))]
        counts = withhold(n)
        rates = [round(r, 1) if r is not None and c is not None and v >= RATE_FLOOR else None for r, v, c in zip(rate, n, counts)]
        island[key] = {"deaths": n[-1], "rate": rates[-1], "share_pct": round(n[-1] / sum(C["all"][-1]) * 100, 1),
                       "municipios_with_count": sum(v is not None for v in counts[:-1]), "municipios_with_rate": sum(v is not None for v in rates[:-1])}
        what = "of any cause" if key == "all" else f"of {name[0].lower() + name[1:] if key != 'alzheimer' else name}"
        code = "" if key == "all" else f" Deaths are counted by the underlying cause on the death certificate, ICD-10 {CODES[key]}."
        common = (f" Residents of the municipio who died in {span}, from the Registro Demográfico's file of registered deaths; the five years are counted together and shown as {label}."
                  f"{code} The file has one row for each person: the observatory publishes the count only, and none under {FLOOR}.")
        vars_.append({"key": f"deaths_{key}", "group": G, "label": f"Deaths, {name[0].lower() + name[1:] if key not in ('alzheimer',) else name}, {span} (number)", "unit": "deaths", "d": 0, "type": "count",
                      "sources": ["pr_death_records"], "ref": REF,
                      "definition": f"The number of residents who died {what} in the five years {span}." + common,
                      "family": "deaths_cause", "counted": True, "noPerHU": True, "noValue": f"Fewer than {FLOOR} deaths", "years": {label: counts}})
        vars_.append({"key": f"deaths_{key}_rate", "group": G, "label": f"Deaths, {name[0].lower() + name[1:] if key not in ('alzheimer',) else name}, {span} (per 100,000 a year, age-adjusted)", "unit": "per 100,000", "d": 1, "type": "rate",
                      "sources": ["pr_death_records", "census_pep"], "ref": REF,
                      "definition": (f"Deaths {what} a year for each 100,000 residents, over {span}, age-adjusted to the 2000 US standard population so that municipios with older and "
                                     f"younger residents can be compared (direct method, five-year age groups to 85 and over; the Census Bureau's population on 1 July of each year)."
                                     f"{common} A rate is shown only when it rests on {RATE_FLOOR} deaths or more; with few deaths a rate moves a lot by chance. It is not smoothed."),
                      "family": "deaths_cause", "counted": False, "noPerHU": True, "noValue": f"Fewer than {RATE_FLOOR} deaths", "years": {label: rates}})
    notes = {"read": raw["read"], "years": list(YEARS), "label": label, "floor": FLOOR, "rate_floor": RATE_FLOOR,
             "standard": "2000 US standard population, five-year age groups to 85 and over (direct method)",
             "population": "US Census Bureau: intercensal estimates for 1 July 2017 to 2019, Vintage 2025 estimates for 1 July 2020 and 2021",
             "deaths_counted": T["in_years"] - T["not_resident"], "lived_elsewhere_left_out": T["not_resident"], "municipio_unknown": T["municipio_unknown"],
             "age_unknown": T["age_unknown"], "cause_missing": T["no_cause"], "cause_ill_defined": T["ill_defined"],
             "cause_ill_defined_pct": round(T["ill_defined"] / max(1, T["in_years"] - T["not_resident"]) * 100, 1), "by_year": T["by_year"],
             "island": island, "codes": CODES, "check": check_cdc(C, P, ids),
             "not_used": "2022: the public file ends in November 2022 and is preliminary"}
    return {"as_of": raw["read"], "years": [YEARS[-1]], "geo": {"ids": list(ids), "names": list(names)}, "vars": vars_, "sources": SOURCES, "notes": notes}


CODES = {"heart": "I00 to I09, I11, I13 and I20 to I51", "cancer": "C00 to C97", "diabetes": "E10 to E14", "alzheimer": "G30", "stroke": "I60 to I69",
         "lung": "J40 to J47", "kidney": "N00 to N07, N17 to N19 and N25 to N27"}


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not COUNTS.exists():
        log("deaths_cause: cache/deaths/counts.json is missing (python deaths_cause.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(json.loads(COUNTS.read_text(encoding="utf-8")), *geo())
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    n = doc["notes"]
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): {len(doc['vars'])} series; {n['deaths_counted']:,} deaths, {n['municipio_unknown']} with no municipio, "
        f"{n['age_unknown']} with no age, {n['cause_ill_defined_pct']}% ill-defined")
    for k, v in n["island"].items():
        log(f"  {k:10s} {v['deaths']:7,} deaths ({v['share_pct']}%)  rate {v['rate']}  municipios with a count {v['municipios_with_count']}, with a rate {v['municipios_with_rate']}")
    log(f"  check {n['check']}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="read the death records and the population files first")
    ap.add_argument("--check", action="store_true", help="rebuild from the cache and compare with the published file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
