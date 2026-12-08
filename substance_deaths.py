"""Drug overdose and alcohol-induced deaths by municipio for the PR Data Observatory: how many residents of each municipio died of each in 2017 to 2021,
and the age-adjusted rate; for the island, the deaths of each year and the drugs named on the overdose certificates. HANDOFF decision 125, step 2;
docs/substance-deaths.md.

    python substance_deaths.py --refresh   # count from the death records already in cache/deaths/ (python deaths_cause.py --refresh reads them), then build
    python substance_deaths.py             # build site/data/substance_deaths_series.json from the counts in the cache (no network)
    python substance_deaths.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (nothing written)

What is read: the files deaths_cause.py keeps in cache/deaths/ (the Registro Demográfico's registered deaths, CC BY, and the Census Bureau's
population by age for each municipio). The death records hold one row for each person; they stay on the machine that builds. This script publishes
counts only, never one below FLOOR (10), and no rate that rests on fewer than RATE_FLOOR (20) deaths, with the complementary suppression of
deaths_cause.py. No row, name or date of a person leaves the cache.

Definitions (CDC's National Center for Health Statistics):
  drug overdose death: underlying cause X40-X44, X60-X64, X85 or Y10-Y14 (poisoning by drugs: accidental, intentional, assault, undetermined intent);
  the drugs come from the multiple-cause codes on the certificate: T40.1 heroin, T40.2 natural and semi-synthetic opioids, T40.3 methadone,
  T40.4 synthetic opioids other than methadone (mostly fentanyl), T40.5 cocaine, T43.6 psychostimulants.
  alcohol-induced death: underlying cause E24.4, F10, G31.2, G62.1, G72.1, I42.6, K29.2, K70, K85.2, K86.0, R78.0, X45, X65 or Y15.
The two sets do not overlap. The file of 2022 ends in November and is preliminary, so 2022 is not used, as in deaths_cause.py.
"""

import argparse
import csv
import json
import re
import sys
from datetime import date
from pathlib import Path

import deaths_cause as DC

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = DC.CACHE
COUNTS = CACHE / "substance_counts.json"
OUT = DATA / "substance_deaths_series.json"
VSRR = DATA / "substance_use.json"
YEARS = DC.YEARS
FLOOR, RATE_FLOOR = DC.FLOOR, DC.RATE_FLOOR
# key: (name, regular expression over the first four characters of the underlying cause, dots removed)
CAUSES = {
    "overdose": ("Drug overdose", r"X4[0-4].?|X6[0-4].?|X85.?|Y1[0-4].?"),
    "alcohol": ("Alcohol-induced", r"E244|F10.?|G312|G621|G721|I426|K292|K70.?|K852|K860|R780|X45.?|X65.?|Y15.?"),
}
CODES = {"overdose": "X40 to X44, X60 to X64, X85 and Y10 to Y14",
         "alcohol": "E24.4, F10, G31.2, G62.1, G72.1, I42.6, K29.2, K70, K85.2, K86.0, R78.0, X45, X65 and Y15"}
# drugs named on an overdose certificate (multiple causes), and the parts of alcohol-induced deaths (underlying cause)
DRUGS = {"synthetic": ("T404",), "cocaine": ("T405",), "heroin": ("T401",), "semisynthetic": ("T402",), "methadone": ("T403",), "psychostimulants": ("T436",),
         "any_opioid": ("T400", "T401", "T402", "T403", "T404", "T406")}
ALC_PARTS = {"liver": r"K70.?", "mental": r"F10.?", "poisoning": r"X45.?|X65.?|Y15.?"}
G = "Health · Overdose and alcohol-induced deaths, 2017-2021"
SOURCES = {k: v for k, v in DC.SOURCES.items()}
REF = "Counted by the observatory from the Registro Demográfico's file of registered deaths (Instituto de Estadísticas de Puerto Rico), with the Census Bureau's population by age (substance_deaths.py)"


def log(*a):
    print(*a, flush=True)


def code4(v):
    return (v or "").replace(".", "").strip().upper()[:4]


def keys_of(code):
    c = code4(code)
    return [k for k, (_, pat) in CAUSES.items() if c and re.fullmatch(pat, c)]


def mentions(row):
    """The four-character codes on the certificate's cause lines (DeathCause_I to DeathCause_X)."""
    return {code4(v) for k, v in row.items() if k and k.startswith("DeathCause_") and k.endswith("(ID)") and v}


def count(rows, names, years=YEARS):
    """Counts by municipio (index in names; the last is the island), cause and age group, and the island's counts by year:
    counts[cause][place] is a list of 19 numbers (18 age groups and the deaths of unknown age); by_year[what][year] is a number."""
    at = {DC.fold(n): i for i, n in enumerate(names[:-1])}
    isl = len(names) - 1
    C = {k: [[0] * 19 for _ in names] for k in CAUSES}
    Y = {w: {str(y): 0 for y in years} for w in list(CAUSES) + [f"od_{d}" for d in DRUGS] + [f"alc_{p}" for p in ALC_PARTS] + ["od_no_drug"]}
    T = {"rows": 0, "residents": 0, "municipio_unknown": {k: 0 for k in CAUSES}}
    for x in rows:
        T["rows"] += 1
        try:
            y = int(x.get("DeathDate_Year") or 0)
        except ValueError:
            continue
        if y not in years:
            continue
        pr, muni = DC.residence(x)
        if not pr:
            continue
        T["residents"] += 1
        ks = keys_of(x.get("AcmeUnderlyingCauseCode"))
        if not ks:
            continue
        place = at.get(muni)
        g = DC.age_group(x.get("Age"), x.get("AgeUnit"))
        g = 18 if g is None else g
        for k in ks:
            C[k][isl][g] += 1
            Y[k][str(y)] += 1
            if place is None:
                T["municipio_unknown"][k] += 1
            else:
                C[k][place][g] += 1
        if "overdose" in ks:
            m = mentions(x)
            named = False
            for d, codes in DRUGS.items():
                if m & set(codes):
                    Y[f"od_{d}"][str(y)] += 1
                    if d != "any_opioid":
                        named = True
            if not named and not (m & set(DRUGS["any_opioid"])):
                Y["od_no_drug"][str(y)] += 1
        if "alcohol" in ks:
            c = code4(x.get("AcmeUnderlyingCauseCode"))
            for p, pat in ALC_PARTS.items():
                if re.fullmatch(pat, c):
                    Y[f"alc_{p}"][str(y)] += 1
    return C, Y, T


def floor(v):
    return v if v is not None and v >= FLOOR else None


def check_vsrr(Y):
    """The overdose deaths of residents counted here against CDC's provisional count for deaths that happened in Puerto Rico (12 months ending in December,
    reported), year by year. None when substance_use.json is not there."""
    if not VSRR.exists():
        return None
    o = json.loads(VSRR.read_text(encoding="utf-8"))["overdose"]
    out = {}
    for y in YEARS:
        m = f"{y}-12"
        if m in o["months"]:
            cdc = o["drugs"]["all"]["reported"][o["months"].index(m)]
            here = Y["overdose"][str(y)]
            out[str(y)] = {"records": here, "cdc": cdc, "difference_pct": None if not cdc else round(here / cdc * 100 - 100, 1)}
    return {"years": out, "note": "Records: residents of Puerto Rico by the year of death, underlying cause. CDC: deaths that happened in Puerto Rico, 12 months ending in December, as reported in the provisional counts."}


def refresh():
    ids, names = DC.geo()
    rows = []
    for name in list(DC.FILES)[:2]:
        p = CACHE / name
        if not p.exists():
            raise SystemExit(f"substance_deaths: {p} is missing; run python deaths_cause.py --refresh first")
        rows += list(csv.DictReader(DC.text(p).splitlines()))
    C, Y, T = count(rows, names)
    files = {name: list(csv.DictReader(DC.text(CACHE / name).splitlines())) for name in list(DC.FILES)[2:]}
    P = DC.population(files, ids)
    COUNTS.write_text(json.dumps({"read": date.today().isoformat(), "ids": ids, "counts": C, "by_year": Y, "population": P, "tally": T}), encoding="utf-8")
    log(f"  counted {sum(C['overdose'][-1]):,} overdose and {sum(C['alcohol'][-1]):,} alcohol-induced deaths of residents, {YEARS[0]}-{YEARS[-1]}")


def assemble(raw, ids, names):
    if raw["ids"] != ids:
        raise SystemExit("substance_deaths: the counts in the cache were made for another list of municipios; run --refresh")
    C, Y, P, T = raw["counts"], raw["by_year"], raw["population"], raw["tally"]
    label, span = str(YEARS[-1]), f"{YEARS[0]}-{YEARS[-1]}"
    vars_, island = [], {}
    for key, (name, _) in CAUSES.items():
        n = [sum(C[key][i]) for i in range(len(ids))]
        rate = [DC.adjusted(C[key][i][:18], P[i]) for i in range(len(ids))]
        counts = DC.withhold(n)
        rates = [round(r, 1) if r is not None and c is not None and v >= RATE_FLOOR else None for r, v, c in zip(rate, n, counts)]
        island[key] = {"deaths": n[-1], "rate": rates[-1], "municipios_with_count": sum(v is not None for v in counts[:-1]),
                       "municipios_with_rate": sum(v is not None for v in rates[:-1]), "municipio_unknown": T["municipio_unknown"][key]}
        low = name[0].lower() + name[1:]
        what = "of a drug overdose" if key == "overdose" else "of an alcohol-induced cause"
        common = (f" Residents of the municipio who died in {span}, from the Registro Demográfico's file of registered deaths; the five years are counted together and shown as {label}."
                  f" Deaths are counted by the underlying cause on the death certificate, ICD-10 {CODES[key]} (CDC's definition)."
                  f" The file has one row for each person: the observatory publishes the count only, and none under {FLOOR}.")
        vars_.append({"key": f"deaths_{key}", "group": G, "label": f"Deaths, {low}, {span} (number)", "unit": "deaths", "d": 0, "type": "count",
                      "sources": ["pr_death_records"], "ref": REF, "definition": f"The number of residents who died {what} in the five years {span}." + common,
                      "family": "substance_deaths", "counted": True, "noPerHU": True, "noValue": f"Fewer than {FLOOR} deaths", "years": {label: counts}})
        vars_.append({"key": f"deaths_{key}_rate", "group": G, "label": f"Deaths, {low}, {span} (per 100,000 a year, age-adjusted)", "unit": "per 100,000", "d": 1, "type": "rate",
                      "sources": ["pr_death_records", "census_pep"], "ref": REF,
                      "definition": (f"Deaths {what} a year for each 100,000 residents, over {span}, age-adjusted to the 2000 US standard population so that municipios with older and "
                                     f"younger residents can be compared (direct method, five-year age groups to 85 and over; the Census Bureau's population on 1 July of each year)."
                                     f"{common} A rate is shown only when it rests on {RATE_FLOOR} deaths or more; with few deaths a rate moves a lot by chance. It is not smoothed."),
                      "family": "substance_deaths", "counted": False, "noPerHU": True, "noValue": f"Fewer than {RATE_FLOOR} deaths", "years": {label: rates}})
    by_year = {w: {y: floor(v) for y, v in d.items()} for w, d in Y.items()}
    notes = {"read": raw["read"], "years": list(YEARS), "label": label, "floor": FLOOR, "rate_floor": RATE_FLOOR,
             "standard": "2000 US standard population, five-year age groups to 85 and over (direct method)",
             "population": "US Census Bureau: intercensal estimates for 1 July 2017 to 2019, Vintage 2025 estimates for 1 July 2020 and 2021",
             "island": island, "by_year": by_year, "codes": CODES,
             "drugs": {"synthetic": "T40.4", "cocaine": "T40.5", "heroin": "T40.1", "semisynthetic": "T40.2", "methadone": "T40.3", "psychostimulants": "T43.6",
                       "any_opioid": "T40.0 to T40.4 and T40.6"},
             "alcohol_parts": {"liver": "K70 (alcoholic liver disease)", "mental": "F10 (mental and behavioural disorders due to alcohol)", "poisoning": "X45, X65, Y15 (alcohol poisoning)"},
             "check": check_vsrr(Y), "not_used": "2022: the public file ends in November 2022 and is preliminary"}
    return {"as_of": raw["read"], "years": [YEARS[-1]], "geo": {"ids": list(ids), "names": list(names)}, "vars": vars_, "sources": SOURCES, "notes": notes}


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not COUNTS.exists():
        log("substance_deaths: cache/deaths/substance_counts.json is missing (python substance_deaths.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(json.loads(COUNTS.read_text(encoding="utf-8")), *DC.geo())
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    n = doc["notes"]
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): {len(doc['vars'])} series")
    for k, v in n["island"].items():
        log(f"  {k:9s} {v['deaths']:6,} deaths, rate {v['rate']}; municipios with a count {v['municipios_with_count']}, with a rate {v['municipios_with_rate']}; no municipio {v['municipio_unknown']}")
    for w, d in n["by_year"].items():
        log(f"  {w:20s} {d}")
    log(f"  check {n['check']}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--refresh", action="store_true", help="count from the death records in cache/deaths/ first")
    ap.add_argument("--check", action="store_true", help="rebuild from the cache and compare with the published file")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
