"""New homes authorized by building permits and their value, by municipio and year: the Census Bureau's Building Permits Survey (docs/census-doe-va-2026-12.md).

    python building_permits.py             # build site/data/permits_series.json from the cache (downloads only what is missing)
    python building_permits.py --refresh   # download again
    python building_permits.py --check     # rebuild and exit 1 when the published file is not what the cache gives (nothing written)

Source, no key: www2.census.gov/econ/bps/Island Areas/<year>islandareas.txt, one line for each municipio, 2022 to 2025. The regular county files have no Puerto
Rico rows, and the Bureau says 2022 is its first release for Puerto Rico since 2016.
Each line has the figures twice: with the Bureau's own estimates for offices that did not answer ("estimates with imputation"), and the reported ones only.
For Puerto Rico the two are equal in every municipio and year, so nothing here was estimated; the reader stops if that changes.
A zero is kept as the Bureau publishes it, and read as "no permits reported to the survey": the Bureau does not say, for Puerto Rico, whether an office with a
zero answered that it issued none or did not answer.
"""
import csv
import io

import muni_series as ms

CACHE = ms.ROOT / "cache" / "permits"
OUT = "permits_series.json"
YEARS = [2022, 2023, 2024, 2025]
URL = "https://www2.census.gov/econ/bps/Island%20Areas/{y}islandareas.txt"
G = "Housing · Building permits"
SRC = "census_bps"


def read(text, year):
    """{geoid: (homes, value in dollars)} of one yearly file."""
    out = {}
    for r in csv.reader(io.StringIO(text)):
        if len(r) < 30 or r[0].strip() != str(year) or r[1].strip() != "72":
            continue
        n = [int(x) for x in r[6:30]]
        if n[:12] != n[12:]:
            raise SystemExit(f"building_permits: {r[5].strip()} {year} has estimates by the Bureau: say so in the labels before publishing")
        out["72" + r[2].strip().zfill(3)] = (sum(n[1:12:3]), sum(n[2:12:3]))   # buildings, units, value of 1, 2, 3-4 and 5 or more units
    return out


def documents():
    names, ids = ms.places()
    units, value, zero = {}, {}, {}
    for y in YEARS:
        got = read((CACHE / f"{y}islandareas.txt").read_text(encoding="latin-1"), y)
        if set(got) != set(ids):
            raise SystemExit(f"building_permits: {len(got)} municipios in {y} (78 expected)")
        got[ms.PR] = tuple(sum(v[i] for v in got.values()) for i in (0, 1))
        units[y] = {g: v[0] for g, v in got.items()}
        value[y] = {g: v[1] for g, v in got.items()}
        zero[str(y)] = [g for g in ids if not got[g][0]]
    common = {"group": G, "sources": [SRC], "ref": f"US Census Bureau, Building Permits Survey, Island Areas files, {YEARS[0]}-{YEARS[-1]}"}
    zeros = "A zero means that no permits were reported to the survey: the Census Bureau does not say whether the office issued none or did not answer."
    vs = [{"key": "permit_units", "label": "New homes in building permits reported to the survey", "unit": "housing units", "d": 0, "type": "count", **common,
           "definition": f"New privately owned housing units authorized by the building permits reported to the Census Bureau's survey in the year. A permit is not a finished home, and homes built without a permit are not in it. {zeros}",
           "years": ms.series(ids, units)},
          {"key": "permit_value", "label": "Construction value in building permits reported to the survey", "unit": "$", "d": 0, "type": "total$", **common,
           "definition": f"The construction value written on the permits for new privately owned housing units reported to the survey in the year, in dollars of each year. It can differ from the true cost. {zeros}",
           "years": ms.series(ids, value)}]
    return {"as_of": str(YEARS[-1]), "years": YEARS, "geo": {"ids": [*ids, ms.PR], "names": [*names, "Puerto Rico"]}, "vars": vs,
            "sources": {SRC: {"name": "US Census Bureau, Building Permits Survey", "url": "https://www.census.gov/construction/bps/",
                              "license": "US Government work; cite the Census Bureau as the source", "note": "Annual files for Puerto Rico and the Island Areas, 2022 to 2025."}},
            "notes": {"zero_municipios": zero, "zero": "No permits reported to the survey; the Bureau does not say whether that is no permits or no report",
                      "imputed": "none: the Bureau's figures with estimates and its reported figures are equal for every municipio and year",
                      "island": "Puerto Rico is the sum of the 78 municipios"}}


def build(refresh=False, check=False):
    if not check:
        for y in YEARS:
            ms.download(URL.format(y=y), CACHE / f"{y}islandareas.txt", refresh)
    doc = documents()
    print("building_permits, Puerto Rico:", {y: f"{v[-1]:,} homes" for y, v in doc["vars"][0]["years"].items()})
    return ms.finish(OUT, doc, check)


if __name__ == "__main__":
    ms.main(build)
