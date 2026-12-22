"""Economic Census of Island Areas, 2017 and 2022: employer businesses, their sales, employees and payroll, by municipio,
for all sectors together and for each of the 18 sectors the census covers.

Source: U.S. Census Bureau, Economic Census of Island Areas, "Geographic Area Statistics: Summary Statistics for Puerto
Rico", tables IA1700BASIC01 (2017) and IA2200BASIC01 (2022), the pipe-delimited files on the Bureau's file server (no key,
no login):
https://www2.census.gov/programs-surveys/economic-census/data/2022/sector00/IA2200BASIC01.zip
https://www2.census.gov/programs-surveys/economic-census/data/2017/sector00/IA1700BASIC01.zip
Works of the U.S. Government. The Census API holds the same tables but needs a key and is not used.

Two outputs:
  - the four all-sector series of economy_series.json (row "Total for all sectors", NAICS 00, of each municipio and of
    Puerto Rico), written by economy_series.py:   python economy_series.py --ecn [--refresh]
  - site/data/econ_census_series.json, three figures for each sector (establishments, employees, sales):
                                                  python econ_census.py [--refresh | --check]

What a cell without a value means (never zero):
  - no row: the Bureau publishes a row for a sector in a municipio only where it has a figure to publish.
  - 2017, flag S in place of sales and payroll: "Estimate does not meet publication standards because of high sampling
    variability, poor response quality, or other concerns about the estimate quality" (the table's notes on
    data.census.gov). In those rows the number of employees is replaced by a letter for a range (a: 0 to 19, b: 20 to 99,
    c: 100 to 249, e: 250 to 499, f: 500 to 999, g: 1,000 to 2,499, h: 2,500 to 4,999, i: 5,000 to 9,999). The range is
    not published here as a number. The count of establishments is always given.
The 2022 table has no such flags. In both years the Bureau adds statistical noise to sales, payroll and employees to
protect single businesses and marks how much (G low, H medium, J high noise infusion); noise() gives the flags.

Dollar figures are in thousands in the files and are published in dollars of the census year (not adjusted for inflation).
Each census uses the industry classification of its year (NAICS 2017, NAICS 2022); the 18 sectors have the same codes and
titles in both.

    values(names, geoids)   {key: {year: {geoid: value or None}}}   the four all-sector series
    sectors(geoids)         the same for three series of each sector, and the municipios with the high noise flag
"""
import io
import json
import sys
import zipfile
from datetime import date
from pathlib import Path

import requests

TABLES = {2017: ("IA1700BASIC01", "NAICS2017", "NAICS2017_TTL"), 2022: ("IA2200BASIC01", "NAICS2022", "NAICS2022_LABEL")}
YEARS = sorted(TABLES)
YEAR = 2022
CACHE = Path(__file__).parent / "cache" / "econcensus"
PAGE = "https://www.census.gov/data/tables/2022/econ/economic-census/puerto-rico.html"
PAGE17 = "https://www.census.gov/data/tables/2017/econ/economic-census/puerto-rico.html"
FIELDS = {"ecn_establishments": ("ESTAB", 1), "ecn_receipts": ("RCPTOT", 1000), "ecn_employees": ("EMP", 1), "ecn_payroll": ("PAYANN", 1000)}
OUT = Path(__file__).parent / "site" / "data" / "econ_census_series.json"
G = "Jobs and employers · Economic Census by sector"
NO_VALUE = "No figure published by the Census Bureau"

# NAICS sector code -> (key suffix, name as the series labels write it, the Bureau's own title in the tables)
SECTORS = {
    "21": ("21", "Mining and quarrying", "Mining, quarrying, and oil and gas extraction"),
    "22": ("22", "Utilities", "Utilities"),
    "23": ("23", "Construction", "Construction"),
    "31-33": ("31_33", "Manufacturing", "Manufacturing"),
    "42": ("42", "Wholesale trade", "Wholesale trade"),
    "44-45": ("44_45", "Retail trade", "Retail trade"),
    "48-49": ("48_49", "Transportation and warehousing", "Transportation and warehousing"),
    "51": ("51", "Information", "Information"),
    "52": ("52", "Finance and insurance", "Finance and insurance"),
    "53": ("53", "Real estate and rental and leasing", "Real estate and rental and leasing"),
    "54": ("54", "Professional, scientific and technical services", "Professional, scientific, and technical services"),
    "55": ("55", "Management of companies", "Management of companies and enterprises"),
    "56": ("56", "Administrative, support and waste services", "Administrative and support and waste management and remediation services"),
    "61": ("61", "Educational services", "Educational services"),
    "62": ("62", "Health care and social assistance", "Health care and social assistance"),
    "71": ("71", "Arts, entertainment and recreation", "Arts, entertainment, and recreation"),
    "72": ("72", "Accommodation and food services", "Accommodation and food services"),
    "81": ("81", "Other services (except public administration)", "Other services (except public administration)"),
}
# (key stem, column, multiplier, label stem, unit, value type, definition)
MEASURES = [
    ("ecn_estab", "ESTAB", 1, "Establishments", "", "count",
     "Establishments with paid employees in {sector} (NAICS {code}) in the census year, by the municipio where the establishment is. An establishment is one place of business: a company with three stores counts three times."),
    ("ecn_emp", "EMP", 1, "Employees", "", "count",
     "Paid employees of the establishments in {sector} (NAICS {code}) in the pay period that includes March 12 of the census year, by the municipio where the establishment is (where people work, not where they live)."),
    ("ecn_sales", "RCPTOT", 1000, "Sales", "$", "total$",
     "Sales, value of shipments or revenue of the establishments with paid employees in {sector} (NAICS {code}) in the census year, in dollars of that year (not adjusted for inflation), by the municipio where the establishment is. It is money taken in, not profit and not value added."),
    ("ecn_pay", "PAYANN", 1000, "Annual payroll", "$", "total$",
     "Annual payroll of the establishments with paid employees in {sector} (NAICS {code}) in the census year: wages, salaries, bonuses and paid leave before deductions, in dollars of that year (not adjusted for inflation), by the municipio where the establishment is (where people work, not where they live). It is not the income of residents, and it leaves out the self-employed."),
]
COMMON = (" Census years: 2017 and 2022. A municipio with no value has no published figure: the Census Bureau publishes no row for the sector there, or, in 2017, held the figure back because it did not meet its"
          " publication standards. It is not zero. Each census is a separate count, on the industry classification of its year. Businesses with paid employees only; farms, government and businesses with no employees are not in it.")
SOURCES = {
    "ecn": {"name": "U.S. Census Bureau — 2022 Economic Census of Island Areas (table IA2200BASIC01)", "url": PAGE, "extra": [["The table on data.census.gov", "https://data.census.gov/table/ISLANDAREAS2022.IA2200BASIC01"]],
            "license": "Public domain (U.S. Government work)", "note": "Every five years. The Bureau adds statistical noise to protect single businesses"},
    "ecn17": {"name": "U.S. Census Bureau — 2017 Economic Census of Island Areas (table IA1700BASIC01)", "url": PAGE17, "extra": [["The table on data.census.gov", "https://data.census.gov/table/ISLANDAREAS2017.IA1700BASIC01"]],
              "license": "Public domain (U.S. Government work)", "note": "The census before 2022. A figure that did not meet the Bureau's publication standards is not published (flag S)"},
}


def url(year):
    return f"https://www2.census.gov/programs-surveys/economic-census/data/{year}/sector00/{TABLES[year][0]}.zip"


def zip_path(year):
    return CACHE / f"{TABLES[year][0]}.zip"


URL, ZIP = url(YEAR), zip_path(YEAR)   # the 2022 table, under the names it had before 2017 was added
_rows = {}


def _letters(s):
    return "".join(ch for ch in s.lower() if ch.isalpha())


def rows(year, refresh=False):
    """{(geoid, NAICS code): row} of a census year for the 78 municipios and "72" (Puerto Rico): the all-sector row ("00") and the 18 sectors."""
    if year in _rows and not refresh:
        return _rows[year]
    _, code, title = TABLES[year]
    path = zip_path(year)
    if refresh or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(url(year), headers={"User-Agent": "Mozilla/5.0"}, timeout=300)
        r.raise_for_status()
        path.write_bytes(r.content)
    z = zipfile.ZipFile(path)
    dat = [i for i in z.infolist() if i.filename.lower().endswith(".dat")][0]
    out = {}
    with z.open(dat) as f:
        tx = io.TextIOWrapper(f, encoding="utf-8", errors="replace", newline="")
        head = tx.readline().rstrip("\r\n").lstrip("#").split("|")
        for line in tx:
            r = dict(zip(head, line.rstrip("\r\n").split("|")))
            c = r[code]
            if (c != "00" and c not in SECTORS) or r["YEAR"] != str(year):
                continue
            g = r["GEO_ID"]
            g = g[-5:] if g.startswith("0500000US72") else "72" if g == "0400000US72" else None
            if g is None:
                continue
            if (g, c) in out:
                raise SystemExit(f"Economic Census {year}: two rows for {g}, NAICS {c}")
            if c in SECTORS and _letters(r[title]) != _letters(SECTORS[c][2]):
                raise SystemExit(f"Economic Census {year}: NAICS {c} is titled {r[title]!r}, not {SECTORS[c][2]!r}")
            out[(g, c)] = r
    n = sum(1 for (g, c) in out if c == "00")
    if n != 79:
        raise SystemExit(f"Economic Census {year}: {n} all-sector rows found, 79 expected (78 municipios and Puerto Rico)")
    _rows[year] = out
    return out


def table(refresh=False, year=YEAR):
    """{geoid: row} for the all-sector rows: the 78 municipios and "72" (Puerto Rico)."""
    return {g: r for (g, c), r in rows(year, refresh).items() if c == "00"}


def cell(r, col, mult):
    """The figure of a row, or None when there is no row or a flag stands in place of the value (2017: S, or a letter for a range of employees)."""
    if r is None or r.get(col + "_F", ""):
        return None
    return int(r[col]) * mult


def values(names, geoids, refresh=False):
    out = {key: {} for key in FIELDS}
    for y in YEARS:
        t = table(refresh, y)
        for key, (col, mult) in FIELDS.items():
            out[key][y] = {g: cell(t[g], col, mult) for g in list(geoids) + ["72"]}
    return out


def noise(geoids, refresh=False):
    """{key: {year: {geoid: "G" | "H" | "J"}}}: how much noise the Bureau added to each all-sector figure it published (the count of establishments carries none)."""
    out = {}
    for key, (col, _) in FIELDS.items():
        if col == "ESTAB":
            continue
        out[key] = {}
        for y in YEARS:
            t = table(refresh, y)
            out[key][str(y)] = {g: t[g].get(col + "_N_F", "") for g in list(geoids) + ["72"] if not t[g].get(col + "_F", "")}
    return out


def sector_key(stem, code):
    return f"{stem}_{SECTORS[code][0]}"


def sectors(geoids, refresh=False):
    """({key: {year: {geoid: value or None}}}, {key: {year: [geoids whose figure has the high noise flag]}}) for the 18 sectors and the three measures."""
    vals, high = {}, {}
    for y in YEARS:
        t = rows(y, refresh)
        for code in SECTORS:
            if ("72", code) not in t:
                raise SystemExit(f"Economic Census {y}: no row for Puerto Rico in NAICS {code}")
            for stem, col, mult, *_ in MEASURES:
                key = sector_key(stem, code)
                byg = {g: cell(t.get((g, code)), col, mult) for g in list(geoids) + ["72"]}
                vals.setdefault(key, {})[y] = byg
                j = [g for g in geoids if byg[g] is not None and t[(g, code)].get(col + "_N_F", "") == "J"]
                if j:
                    high.setdefault(key, {})[str(y)] = j
                if col == "ESTAB" and sum(byg[g] for g in geoids if byg[g] is not None) > byg["72"]:
                    raise SystemExit(f"Economic Census {y}, NAICS {code}: the municipios have more establishments than Puerto Rico's {byg['72']}")
    return vals, high


def compute(refresh=False):
    import housing_series as hs
    names, ids = hs.municipalities()
    vals, high = sectors(ids, refresh)
    order = ids + ["72"]
    vs, coverage = [], {}
    for code, (_, name, title) in SECTORS.items():
        for stem, col, mult, lab, unit, typ, definition in MEASURES:
            key = sector_key(stem, code)
            years = {str(y): [vals[key][y][g] for g in order] for y in YEARS}
            coverage[key] = {y: sum(x is not None for x in a[:-1]) for y, a in years.items()}
            vs.append({"key": key, "group": G, "label": f"{lab}: {name} (Economic Census)", "unit": unit, "d": 0, "type": typ, "sources": ["ecn", "ecn17"],
                       "ref": f"Economic Census of Island Areas, tables IA2200BASIC01 (2022) and IA1700BASIC01 (2017), NAICS {code}",
                       "definition": definition.format(sector=title[0].lower() + title[1:], code=code) + COMMON, "family": "ecn", "counted": False, "classes": "jenks",
                       "noValue": NO_VALUE, "withheld": True, "years": years})
    notes = {"tables": {str(y): TABLES[y][0] for y in YEARS}, "sectors": len(SECTORS), "variables": len(vs), "municipios": len(ids),
             "municipios_with_a_value": coverage, "high_noise": high,
             "note": "Puerto Rico's value is the Bureau's own figure for Puerto Rico, not a sum of the municipios: it also counts the businesses of the municipios that have no published row. A cell with no value is not zero: "
                     "there is no row for the sector in the municipio, or (2017) the figure did not meet the Bureau's publication standards (flag S). high_noise lists, for each series and year, the municipios whose figure "
                     "carries the Bureau's high noise flag (J); every other published dollar and employee figure carries low or medium noise (G, H). Dollars are those of the census year."}
    return {"as_of": str(YEAR), "years": YEARS, "geo": {"ids": order, "names": names + ["Puerto Rico"]}, "vars": vs, "sources": SOURCES, "notes": notes}


def build(refresh=False, check=False):
    d = compute(refresh)
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}
        print(f"{OUT.name} {'matches the cache' if same else 'is not what the cache gives: run python econ_census.py'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT.name}: {len(d['vars'])} variables, {OUT.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--show" in sys.argv:
        import collections
        import housing_series as hs
        nm, ids = hs.municipalities()
        N = dict(zip(ids, nm))
        v = values(nm, ids)
        for k in v:
            for y in YEARS:
                by = v[k][y]
                have = [(by[g], N[g]) for g in ids if by[g] is not None]
                print(k, y, "PR", by["72"], "municipios with a value", len(have), "sum", sum(x for x, _ in have), "top", sorted(have, reverse=True)[:3], "none:", [N[g] for g in ids if by[g] is None])
        for k, byy in noise(ids).items():
            print(k, {y: dict(collections.Counter(by.values())) for y, by in byy.items()})
        sv, hi = sectors(ids)
        for k, byy in sv.items():
            print(k, {y: (by["72"], sum(by[g] is not None for g in ids)) for y, by in byy.items()}, "high noise", {y: len(a) for y, a in hi.get(k, {}).items()})
        raise SystemExit(0)
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
