"""2022 Economic Census of Island Areas: employer businesses, their sales, employees and payroll, by municipio.

Source: U.S. Census Bureau, 2022 Economic Census of Island Areas, table IA2200BASIC01 ("Island Areas: Geographic Area
Statistics: Summary Statistics for Puerto Rico"), the pipe-delimited file on the Bureau's file server (no key, no login):
https://www2.census.gov/programs-surveys/economic-census/data/2022/sector00/IA2200BASIC01.zip
A work of the U.S. Government. The Census API holds the same table but needs a key and is not used.

The series take the row "Total for all sectors" (NAICS 00) of each municipio and of Puerto Rico. Dollar figures are in
thousands in the file and are published in dollars. The Bureau does not suppress these rows: it adds statistical noise to
protect single businesses and marks how much with a flag (G under 2%, H 2% to under 5%, J 5% or more), which noise() gives.

    values(names, geoids)   {key: {2022: {geoid: value}}}
economy_series.py writes the series: python economy_series.py --ecn [--refresh]
"""
import io
import zipfile
from pathlib import Path

import requests

URL = "https://www2.census.gov/programs-surveys/economic-census/data/2022/sector00/IA2200BASIC01.zip"
PAGE = "https://www.census.gov/programs-surveys/economic-census/year/2022/economic-census-2022/data/island-areas.html"
ZIP = Path(__file__).parent / "cache" / "econcensus" / "IA2200BASIC01.zip"
YEAR = 2022
FIELDS = {"ecn_establishments": ("ESTAB", 1), "ecn_receipts": ("RCPTOT", 1000), "ecn_employees": ("EMP", 1), "ecn_payroll": ("PAYANN", 1000)}


def table(refresh=False):
    """{geoid: row} for the all-sector rows: the 78 municipios and "72" (Puerto Rico)."""
    if refresh or not ZIP.exists():
        ZIP.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=300)
        r.raise_for_status()
        ZIP.write_bytes(r.content)
    z = zipfile.ZipFile(ZIP)
    dat = [i for i in z.infolist() if i.filename.lower().endswith(".dat")][0]
    out = {}
    with z.open(dat) as f:
        tx = io.TextIOWrapper(f, encoding="utf-8", errors="replace", newline="")
        head = tx.readline().rstrip("\r\n").lstrip("#").split("|")
        for line in tx:
            r = dict(zip(head, line.rstrip("\r\n").split("|")))
            if r["NAICS2022"] != "00" or r["YEAR"] != str(YEAR):
                continue
            g = r["GEO_ID"]
            if g.startswith("0500000US72"):
                out[g[-5:]] = r
            elif g == "0400000US72":
                out["72"] = r
    if len(out) != 79:
        raise SystemExit(f"Economic Census: {len(out)} all-sector rows found, 79 expected (78 municipios and Puerto Rico)")
    return out


def values(names, geoids, refresh=False):
    t = table(refresh)
    out = {}
    for key, (col, mult) in FIELDS.items():
        byg = {}
        for g in list(geoids) + ["72"]:
            r = t[g]
            if r.get(col + "_F", ""):          # a flag in place of the value (withheld): none in the 2022 all-sector rows
                byg[g] = None
            else:
                byg[g] = int(r[col]) * mult
        out[key] = {YEAR: byg}
    return out


def noise(geoids, refresh=False):
    """{key: {geoid: "G" | "H" | "J"}}: how much noise the Bureau added (the count of establishments carries none)."""
    t = table(refresh)
    return {key: {g: t[g].get(col + "_N_F", "") for g in list(geoids) + ["72"]} for key, (col, _) in FIELDS.items() if col != "ESTAB"}


if __name__ == "__main__":
    import collections
    import housing_series as hs
    nm, ids = hs.municipalities()
    N = dict(zip(ids, nm))
    v = values(nm, ids)
    for k in v:
        y = v[k][YEAR]
        top = sorted(((y[g], N[g]) for g in ids), reverse=True)
        print(k, "PR", f"{y['72']:,}", "sum of municipios", f"{sum(y[g] for g in ids):,}", "top", [(n, f"{x:,}") for x, n in top[:4]], "least", [(n, f"{x:,}") for x, n in top[-2:]])
    for k, by in noise(ids).items():
        print(k, "noise flags", dict(collections.Counter(by.values())), "PR", by["72"])
