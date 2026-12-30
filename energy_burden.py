"""The share of household income spent on home energy, by municipio: the US Department of Energy's LEAD data (docs/census-doe-2026-12.md).

    python energy_burden.py             # build site/data/energy_burden_series.json from the cache (downloads the 68 MB file when it is missing)
    python energy_burden.py --refresh   # download again
    python energy_burden.py --check     # rebuild and exit 1 when the published file is not what the cache gives (nothing written)

Source, no key: Low-Income Energy Affordability Data (LEAD) Tool, 2022 update, data.openei.org/submissions/6219 (CC BY 4.0), "PR AMI Counties 2022.csv".
DOE's documentation: "Energy burden is defined as the average annual housing energy costs divided by the average annual household income" (methodology, page 1).
Its data dictionary gives, for income and for each energy, the sum of the amount times the homes ("HINCP*UNITS") and the homes with a value for it ("HINCP UNITS",
"Sum of UNITS without null value for HINCP"). Each average is therefore its sum over its own homes, and the burden is the three energy averages over the income
average: 4.4% for Puerto Rico. Dividing the sums without their own homes gives 4.3%, because more homes lack an electricity cost than lack an income.
DOE's county files by poverty level, state median income and living standard give the same totals.
The period is "2018-2022 survey, in 2022 dollars": DOE's methodology says that Census factors put the five survey years in the money of the last one.
Modeled estimates with no margins of error: the survey, spread over the homes of each area and scaled to what the utilities reported for 2022.
"""
import collections
import csv
import io
import zipfile

import muni_series as ms

CACHE = ms.ROOT / "cache" / "energy_burden"
ZIP = CACHE / "PR-2022-LEAD-data.zip"
URL = "https://data.openei.org/files/6219/PR-2022-LEAD-data.zip"
MEMBER = "PR AMI Counties 2022.csv"
OUT = "energy_burden_series.json"
YEAR = 2022
PERIOD = "2018-2022 survey, in 2022 dollars"
ENERGY = ("ELEP", "GASP", "FULP")   # electricity, gas, other fuels
MIN_INCOME = 1000                   # under this average income (dollars a year) a share of income says nothing: no value
G = "Infrastructure · Energy burden (estimate)"
SRC = "doe_lead"


def totals(rows):
    """{geoid or '72': the sums of the columns the burden needs}."""
    cols = [k + s for k in ("HINCP", *ENERGY) for s in ("*UNITS", " UNITS")]
    out = collections.defaultdict(collections.Counter)
    for r in rows:
        for g in (r["FIP"], ms.PR):
            for c in cols:
                out[g][c] += float(r[c] or 0)
    return out


def figures(t):
    """(burden in %, energy dollars a home, average income) from the sums of one place, by DOE's definition; no burden under MIN_INCOME."""
    avg = {k: t[k + "*UNITS"] / t[k + " UNITS"] if t[k + " UNITS"] else None for k in ("HINCP", *ENERGY)}
    if any(v is None for v in avg.values()):
        return None, None, avg["HINCP"]
    cost = sum(avg[k] for k in ENERGY)
    return (round(100 * cost / avg["HINCP"], 2) if avg["HINCP"] >= MIN_INCOME else None), round(cost), round(avg["HINCP"])


def documents():
    names, ids = ms.places()
    with zipfile.ZipFile(ZIP) as z, z.open(MEMBER) as fh:
        t = totals(csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8-sig")))
    if set(t) != {*ids, ms.PR}:
        raise SystemExit(f"energy_burden: {len(t) - 1} municipios (78 expected)")
    f = {g: figures(v) for g, v in t.items()}
    common = {"group": G, "sources": [SRC], "ref": "US Department of Energy, LEAD Tool, 2022 update (2018-2022 survey, in 2022 dollars, scaled to 2022 utility data)"}
    est = "An estimate from a model, with no margin of error, not a sum of bills."
    vs = [{"key": "energy_burden_pct", "label": "Share of household income spent on home energy (estimate)", "unit": "%", "d": 1, "type": "rate", **common,
           "definition": f"The average yearly cost of a home's electricity, gas and other fuels divided by the average yearly household income, as the US Department of Energy defines energy burden. Fuel for cars is not in it. {PERIOD}. {est}",
           "years": {str(YEAR): [f[g][0] for g in [*ids, ms.PR]]}},
          {"key": "energy_cost_home", "label": "Home energy cost per household in a year (estimate)", "unit": "$", "d": 0, "type": "level$", **common,
           "definition": f"The average cost of electricity, gas and other fuels for a household in a year ({PERIOD}). {est}",
           "years": {str(YEAR): [f[g][1] for g in [*ids, ms.PR]]}}]
    p = t[ms.PR]
    return {"as_of": str(YEAR), "years": [YEAR], "geo": {"ids": [*ids, ms.PR], "names": [*names, "Puerto Rico"]}, "vars": vs,
            "sources": {SRC: {"name": "US Department of Energy, Low-Income Energy Affordability Data (LEAD) Tool, 2022 update", "url": "https://data.openei.org/submissions/6219",
                              "license": "CC BY 4.0", "note": "DOI 10.25984/2504170. The observatory adds up DOE's rows for each municipio and divides the averages."}},
            "notes": {"formula": "(electricity / its homes + gas / its homes + other fuels / its homes) / (income / its homes), from DOE's columns 'ELEP*UNITS', 'ELEP UNITS' and the like",
                      "island": {"income": f[ms.PR][2], **{k: round(p[k + "*UNITS"] / p[k + " UNITS"]) for k in ENERGY}},
                      "min_income": f"No burden where the average income is under ${MIN_INCOME:,} a year (no municipio is)",
                      "tracts": "DOE also gives census tracts; they are not published here"}}


def build(refresh=False, check=False):
    if not check:
        ms.download(URL, ZIP, refresh)
    doc = documents()
    b = doc["vars"][0]["years"][str(YEAR)]
    print(f"energy_burden {YEAR}: Puerto Rico {b[-1]}%; municipios {min(b[:-1])}% to {max(b[:-1])}%; {doc['notes']['island']}")
    return ms.finish(OUT, doc, check)


if __name__ == "__main__":
    ms.main(build)
