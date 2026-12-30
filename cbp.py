"""Establishments with employees in each municipio, every year since 2008: the Census Bureau's County Business Patterns (docs/census-doe-va-2026-12.md).

    python cbp.py             # build site/data/cbp_series.json from the cache (downloads only what is missing)
    python cbp.py --refresh   # download again, and look for the year after LAST
    python cbp.py --check     # rebuild and exit 1 when the published file is not what the cache gives (nothing written)

Source, no key: www2.census.gov/programs-surveys/cbp/datasets/<year>/cbp<yy>pr_ia_co.zip, one text file for Puerto Rico and the Island Areas.
The first year is 2008: from then on the Bureau publishes one file of this name with the same columns every year. Two things changed inside it: the column of
establishments with fewer than 5 employees is n1_4 up to 2016 and n<5 from 2017 (the smallest class in both), and since 2017 a cell with fewer than three
establishments is left out, which never happens to a municipio's total. The files of 1998-2007 have another name and layout, and SIC industries up to 2002.

Read here: the row of all industries (NAICS "------") of each municipio and of code 999, which holds the establishments with no fixed place or an unknown
municipio. 999 is not a municipio: it is counted in Puerto Rico's figure only (102 establishments in 2023).
Not published: employees and payroll. The Bureau adds noise to them and withheld some up to 2014, and the QCEW already gives jobs every year.
"""
import csv
import io
import zipfile

import muni_series as ms

CACHE = ms.ROOT / "cache" / "cbp"
OUT = "cbp_series.json"
FIRST, LAST = 2008, 2023
URL = "https://www2.census.gov/programs-surveys/cbp/datasets/{y}/cbp{yy:02d}pr_ia_co.zip"
STATEWIDE = "999"
SMALLEST = ("n<5", "n1_4")   # the column of establishments with fewer than 5 employees, by its name since 2017 and before
G = "Jobs and employers · County Business Patterns"
SRC = "census_cbp"


def years(refresh):
    """The years in the cache; with refresh, also the next one if the Bureau has published it."""
    out = []
    for y in range(FIRST, LAST + 1):
        ms.download(URL.format(y=y, yy=y % 100), CACHE / f"cbp{y % 100:02d}pr_ia_co.zip", refresh)
        out.append(y)
    if refresh:
        import requests
        y = LAST + 1
        if requests.head(URL.format(y=y, yy=y % 100), headers=ms.UA, timeout=60, allow_redirects=True).status_code == 200:
            print(f"  {y} is published: read its layout, raise LAST and run again")
    return out


def read(rows):
    """{county code: (establishments, with fewer than 5 employees)} of Puerto Rico's all-industry rows; rows are the file's lines as dictionaries."""
    out = {}
    for r in rows:
        r = {k.strip().lower(): v for k, v in r.items()}
        if r["fipstate"] != "72" or r["naics"].strip("-"):
            continue
        small = next(r[c] for c in SMALLEST if c in r)
        out[r["fipscty"]] = (int(r["est"]), int(small))
    return out


def documents():
    names, ids = ms.places()
    est, small, share, nowhere = {}, {}, {}, {}
    for y in range(FIRST, LAST + 1):
        z = zipfile.ZipFile(CACHE / f"cbp{y % 100:02d}pr_ia_co.zip")
        got = read(csv.DictReader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="latin-1")))
        if {"72" + c for c in got} != {*ids, "72" + STATEWIDE}:
            raise SystemExit(f"cbp: {y} does not have the 78 municipios and code 999")
        nowhere[str(y)] = got[STATEWIDE][0]
        pairs = {g: got[g[2:]] for g in ids}
        pairs[ms.PR] = tuple(sum(v[i] for v in got.values()) for i in (0, 1))
        est[y] = {g: v[0] for g, v in pairs.items()}
        small[y] = {g: v[1] for g, v in pairs.items()}
        share[y] = {g: round(100 * v[1] / v[0], 1) for g, v in pairs.items()}
    common = {"group": G, "sources": [SRC], "ref": f"US Census Bureau, County Business Patterns, Puerto Rico, {FIRST}-{LAST}, all industries"}
    what = "An establishment is one place of business with paid employees at some time in the year. The self-employed with no employees, farms and most government offices are not counted."
    pr = "Puerto Rico's figure adds the establishments with no fixed place or an unknown municipio (code 999), which are in no municipio."
    other = "It is a different count from the QCEW and the Economic Census: compare each source with itself and never add them."
    vs = [{"key": "cbp_estab", "label": "Establishments with employees (County Business Patterns)", "unit": "establishments", "d": 0, "type": "count", **common,
           "definition": f"{what} {pr} {other}", "years": ms.series(ids, est)},
          {"key": "cbp_estab_lt5", "label": "Establishments with fewer than 5 employees (County Business Patterns)", "unit": "establishments", "d": 0, "type": "count", **common,
           "definition": f"Establishments with fewer than 5 employees in the week of March 12. {what} {pr}", "years": ms.series(ids, small)},
          {"key": "cbp_estab_lt5_pct", "label": "Establishments with fewer than 5 employees (% of establishments)", "unit": "%", "d": 1, "type": "rate", **common,
           "definition": f"Of every 100 establishments with employees, how many had fewer than 5 in the week of March 12. {what}", "years": ms.series(ids, share)}]
    return {"as_of": str(LAST), "years": list(range(FIRST, LAST + 1)), "geo": {"ids": [*ids, ms.PR], "names": [*names, "Puerto Rico"]}, "vars": vs,
            "sources": {SRC: {"name": "US Census Bureau, County Business Patterns", "url": "https://www.census.gov/programs-surveys/cbp.html",
                              "license": "US Government work; cite the Census Bureau as the source", "note": "Puerto Rico and Island Areas county files, 2008 to 2023."}},
            "notes": {"unplaced": nowhere, "unplaced_note": "Establishments of code 999 (no fixed place or an unknown municipio), counted in Puerto Rico's figure and in no municipio",
                      "first_year": "2008 is the first year of the file the Bureau now publishes, with the same columns every year",
                      "size_class": "The smallest size class is the column n1_4 up to 2016 and n<5 from 2017",
                      "not_published": "Employees and payroll carry noise that the Bureau adds, and some were withheld up to 2014"}}


def build(refresh=False, check=False):
    if not check:
        years(refresh)
    doc = documents()
    v = {x["key"]: x["years"][str(LAST)] for x in doc["vars"]}
    print(f"cbp {LAST}: Puerto Rico {v['cbp_estab'][-1]:,} establishments, {v['cbp_estab_lt5'][-1]:,} with fewer than 5 employees ({v['cbp_estab_lt5_pct'][-1]}%)")
    return ms.finish(OUT, doc, check)


if __name__ == "__main__":
    ms.main(build)
