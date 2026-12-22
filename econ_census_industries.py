"""Economic Census by subsector and municipio, 2017 and 2022 — site/data/econ_census_industries.json.

The level below the sector: the three-digit NAICS subsectors (236 Construction of buildings, 722 Food services and
drinking places) of the same two tables that econ_census.py reads (docs/economic-census.md). For each municipio and
Puerto Rico, each census year, each subsector with a published row: establishments, employees, sales and payroll.

A table, not map series: about 75 subsectors, and most municipios have a row for a third of them or fewer.

Rules, the same as the sector file:

- A subsector with no row in a municipio is not in its list. It is not zero: the Bureau publishes a row only where it
  has a figure to publish.
- A figure the Bureau held back (2017, flag S, and the letter that stands for a range of employees) is null.
- Puerto Rico's row is the Bureau's own figure, never a sum of the municipios.
- Each census is on the industry classification of its year. NAICS 2022 renumbered subsectors of retail trade and
  information, so a code can be in one year and not in the other; ``industries`` says in which years each code is.

    python econ_census_industries.py            build from the cache (downloads when missing)
    python econ_census_industries.py --refresh  download again
    python econ_census_industries.py --check    compare the published file with the cache; writes nothing
"""
import io
import json
import sys
import zipfile
from datetime import date
from pathlib import Path

import econ_census as ec

OUT = Path(__file__).parent / "site" / "data" / "econ_census_industries.json"
COLUMNS = ["code", "establishments", "employees", "sales", "payroll", "high_noise"]
MEASURES = [("establishments", "ESTAB", 1), ("employees", "EMP", 1), ("sales", "RCPTOT", 1000), ("payroll", "PAYANN", 1000)]
NOISED = {"employees": "EMP", "sales": "RCPTOT", "payroll": "PAYANN"}   # the count of establishments carries no noise
SECTOR_OF = {c.split("-")[0]: c for c in ec.SECTORS}                    # the files' SECTOR column gives the first code of a range: 31, 44, 48
FLOOR = 60                                                              # subsectors with a row for Puerto Rico in a year (2017: 81, 2022: 76)


def raw(year, refresh=False):
    """Every row of a census year's file, as dictionaries. Downloads the file when it is not in the cache."""
    path = ec.zip_path(year)
    if refresh or not path.exists():
        ec.rows(year, refresh=True)
    z = zipfile.ZipFile(path)
    dat = [i for i in z.infolist() if i.filename.lower().endswith(".dat")][0]
    with z.open(dat) as f:
        tx = io.TextIOWrapper(f, encoding="utf-8", errors="replace", newline="")
        head = tx.readline().rstrip("\r\n").lstrip("#").split("|")
        return [dict(zip(head, line.rstrip("\r\n").split("|"))) for line in tx]


def subsectors(year, ids, refresh=False):
    """({geoid: [row, ...]}, {code: (title, sector)}) for the three-digit rows of the 78 municipios and "72"."""
    _, code_col, title_col = ec.TABLES[year]
    sector_rows = ec.rows(year, refresh)
    known, by, titles = set(ids) | {"72"}, {}, {}
    for r in raw(year):
        c = r[code_col]
        if len(c) != 3 or not c.isdigit() or r["YEAR"] != str(year):
            continue
        g = r["GEO_ID"]
        g = g[-5:] if g.startswith("0500000US72") else "72" if g == "0400000US72" else None
        if g is None:
            continue
        if g not in known:
            raise SystemExit(f"Economic Census {year}: a row for {g}, which is not a municipio of the Observatory")
        sector = SECTOR_OF.get(r["SECTOR"])
        if sector is None:
            raise SystemExit(f"Economic Census {year}: NAICS {c} is in sector {r['SECTOR']!r}, which the build does not know")
        if titles.setdefault(c, (r[title_col], sector)) != (r[title_col], sector):
            raise SystemExit(f"Economic Census {year}: NAICS {c} has two titles or two sectors")
        if any(x[0] == c for x in by.get(g, [])):
            raise SystemExit(f"Economic Census {year}: two rows for {g}, NAICS {c}")
        vals = [ec.cell(r, col, mult) for _, col, mult in MEASURES]
        high = [name for name, col in NOISED.items() if r.get(col + "_N_F") == "J" and vals[[m[0] for m in MEASURES].index(name)] is not None]
        by.setdefault(g, []).append([c, *vals, high or None])
    for g, rows_ in by.items():
        rows_.sort(key=lambda x: x[0])
        per = {}
        for c, estab, *_ in rows_:
            per[titles[c][1]] = per.get(titles[c][1], 0) + (estab or 0)
        for sector, n in per.items():
            top = ec.cell(sector_rows.get((g, sector)), "ESTAB", 1)
            if top is not None and n > top:
                raise SystemExit(f"Economic Census {year}: the subsectors of NAICS {sector} in {g} have {n} establishments, more than the sector's {top}")
    if len(by.get("72", [])) < FLOOR:
        raise SystemExit(f"Economic Census {year}: only {len(by.get('72', []))} subsectors for Puerto Rico ({FLOOR} expected at least); not written")
    return by, titles


def compute(refresh=False):
    import housing_series as hs
    names, ids = hs.municipalities()
    order = ids + ["72"]
    rows, industries, counts = {g: {} for g in order}, {}, {}
    for y in ec.YEARS:
        by, titles = subsectors(y, ids, refresh)
        for g in order:
            rows[g][str(y)] = by.get(g, [])
        for c, (title, sector) in titles.items():
            e = industries.setdefault(c, {"sector": sector, "title": {}, "years": []})
            if e["sector"] != sector:
                raise SystemExit(f"Economic Census: NAICS {c} is in sector {e['sector']} in one year and {sector} in another")
            e["title"][str(y)] = title
            e["years"].append(y)
        munis = [g for g in ids if by.get(g)]
        counts[str(y)] = {"subsectors": len(titles), "municipios_with_a_row": len(munis), "rows": sum(len(by[g]) for g in munis),
                          "rows_with_a_figure_held_back": sum(1 for g in munis for r in by[g] if None in r[1:5])}
    both = sorted(c for c, e in industries.items() if len(e["years"]) == len(ec.YEARS))
    notes = {"tables": {str(y): ec.TABLES[y][0] for y in ec.YEARS}, "level": "NAICS subsector (three digits)", "counts": counts,
             "in_both_years": len(both), "only_one_year": {c: e["years"][0] for c, e in sorted(industries.items()) if len(e["years"]) == 1},
             "note": "rows[geoid][year] lists the subsectors with a published row, each as the values of 'columns'. A subsector that is not listed has no published row: it is not zero. "
                     "A null is a figure the Bureau held back (2017, flag S). high_noise names the figures of the row that carry the Bureau's high noise flag (J). "
                     "Puerto Rico ('72') is the Bureau's own figure, not a sum of the municipios. Dollars are those of the census year. "
                     "A code in only one year (only_one_year) was renumbered between NAICS 2017 and NAICS 2022: do not read it as an industry that appeared or disappeared."}
    return {"as_of": str(ec.YEAR), "years": ec.YEARS, "geo": {"ids": order, "names": names + ["Puerto Rico"]}, "columns": COLUMNS,
            "industries": dict(sorted(industries.items())), "rows": rows, "sources": ec.SOURCES, "notes": notes}


def build(refresh=False, check=False):
    d = compute(refresh)
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}
        print(f"{OUT.name} {'matches the cache' if same else 'is not what the cache gives: run python econ_census_industries.py'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    c = d["notes"]["counts"]
    print(f"wrote {OUT.name}: {len(d['industries'])} subsectors; " + "; ".join(f"{y}: {v['rows']:,} municipio rows, {v['rows_with_a_figure_held_back']} with a figure held back" for y, v in c.items())
          + f"; {OUT.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
