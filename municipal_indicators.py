"""Municipal government budgets, year-end results and staff, by fiscal year, from the Comptroller's workbook.

Source: Oficina del Contralor de Puerto Rico, Estadísticas Municipales, the workbook "Banco Central Municipios"
(https://www.ocpr.pr.gov/prensa/estadisticas-municipales), one .xls file, no key, no login:
https://docs.ocpr.pr.gov/portal/Estadisticas_Municipales/Banco-Central-Municipios-1.xls
The Comptroller compiles it from what each municipio certifies (budget documents, the finance and human resources
offices) and from the audited financial statements. Its definitions are in
https://docs.ocpr.pr.gov/portal/Estadisticas_Municipales/Definiciones-de-Indicadores-Municipios-Rev.-Ago-23.pdf

Two sheets are read: "Gob Municipal" (dollars) and "Recursos humanos" (employees). A fiscal year runs July to June
and is named by the year it ends: 2022-23 is 2023. A cell marked N/D or N/A, an error cell, an empty cell, and a staff
count of zero are all "not reported" (None). Puerto Rico ("72") is the sum of the 78 municipios, given only for years
in which all 78 reported. The sheet with the mayor's monthly salary is not read.

Two blocks of the sheet are read only to check it, and are not published:
- "Gastos Corrientes" equals the approved budget less the payroll in every cell from 2006-07 on, which is not what the
  Comptroller's definition says (current expenses, payroll included);
- "Nómina" differs from the Comptroller's own sheet for each municipio, which was revised to add fringe benefits.

    values(names, geoids)   {key: {fiscal year: {geoid: value or None}}}
economy_series.py writes the series: python economy_series.py --muni [--refresh]
"""
import re
import unicodedata
from pathlib import Path

import requests

PAGE = "https://www.ocpr.pr.gov/prensa/estadisticas-municipales"
URL = "https://docs.ocpr.pr.gov/portal/Estadisticas_Municipales/Banco-Central-Municipios-1.xls"
DEFINITIONS = "https://docs.ocpr.pr.gov/portal/Estadisticas_Municipales/Definiciones-de-Indicadores-Municipios-Rev.-Ago-23.pdf"
TERMS = "https://www.ocpr.pr.gov/aviso-legal"
CACHE = Path(__file__).parent / "cache" / "economy" / "ocpr_banco_central.xls"

# the blocks of "Gob Municipal" in the order the sheet gives them: (series key or None, words its heading must hold)
BLOCKS = [("muni_budget_patentes", "patentes municipales"), ("muni_budget_property_tax", "contribucion sobre propiedad"), (None, "otros ingresos"),
          ("muni_budget_income", "presupuesto aprobado"), (None, "gastos corrientes"), ("muni_accumulated_result", "acumulado"),
          (None, "nomina"), ("muni_year_result", "exceso (deficiencia)"), (None, "fondos federales"), (None, "ventas y uso")]
STAFF = "muni_employees"
KEYS = [k for k, _ in BLOCKS if k] + [STAFF]


def norm(s):
    return re.sub(r"[^a-z]", "", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower())


def plain(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()).strip()


def fiscal_year(label):
    """'2005 -06', '2011 -12r', '2020-2021' -> 2006, 2012, 2021 (the year the fiscal year ends); None if not a fiscal year."""
    m = re.search(r"(\d{4})\s*-\s*(\d{2,4})", str(label))
    if not m:
        return None
    y = int(m.group(1)) + 1
    return y if int(m.group(2)) % 100 == y % 100 else None


def number(v):
    """A cell's figure, or None when the cell holds no figure (N/D, N/A, an error code, nothing)."""
    if not isinstance(v, float):
        return None
    return int(v) if v == int(v) else round(v, 2)


def book(refresh=False):
    import xlrd
    if refresh or not CACHE.exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=180)
        r.raise_for_status()
        CACHE.write_bytes(r.content)
    return xlrd.open_workbook(str(CACHE))


def place_rows(sh, names, geoids):
    """{geoid: row index} for the 78 municipios, matched by name in the first column."""
    want = {norm(n): g for n, g in zip(names, geoids)}
    rows = {}
    for i in range(sh.nrows):
        g = want.get(norm(sh.cell_value(i, 0)))
        if g and g not in rows:
            rows[g] = i
    if len(rows) != 78:
        raise SystemExit(f"Comptroller workbook, sheet {sh.name}: {len(rows)} of 78 municipios found")
    return rows


def with_total(byg, geoids):
    out = dict(byg)
    out["72"] = number(float(sum(byg[g] for g in geoids))) if all(byg.get(g) is not None for g in geoids) else None
    return out


def finance(wb, names, geoids):
    sh = wb.sheet_by_name("Gob Municipal")
    rows = place_rows(sh, names, geoids)
    head = [i for i in range(min(sh.nrows, 12)) if norm(sh.cell_value(i, 0)) == "municipio"]
    if not head:
        raise SystemExit("Comptroller workbook, Gob Municipal: no row of fiscal years found")
    years = [fiscal_year(sh.cell_value(head[0], j)) for j in range(sh.ncols)]
    runs, cur = [], []                      # a block is a run of columns whose fiscal years go up by one
    for j in range(1, sh.ncols):
        if years[j] is None:
            continue
        if cur and years[j] != years[cur[-1]] + 1:
            runs.append(cur)
            cur = []
        cur.append(j)
    if cur:
        runs.append(cur)
    if len(runs) != len(BLOCKS):
        raise SystemExit(f"Comptroller workbook, Gob Municipal: {len(runs)} blocks of years found, {len(BLOCKS)} expected")
    titles = [(j, plain(sh.cell_value(i, j))) for i in range(head[0]) for j in range(sh.ncols) if str(sh.cell_value(i, j)).strip()]
    cells, out = {}, {}
    for (key, words), cols in zip(BLOCKS, runs):
        # the heading sits over the block, at most one column off (two headings are typed a column to the side)
        if not any(words in t and cols[0] - 1 <= j <= cols[-1] for j, t in titles):
            raise SystemExit(f"Comptroller workbook, Gob Municipal: the block starting at column {cols[0]} is not headed '{words}'")
        cells[words] = {years[j]: {g: number(sh.cell_value(r, j)) for g, r in rows.items()} for j in cols}
        if key:
            out[key] = {y: with_total(byg, geoids) for y, byg in cells[words].items()}
    # the sheet's own arithmetic: the three budgeted incomes add up to the approved budget
    n = off = 0
    for y, tot in cells["presupuesto aprobado"].items():
        for g in geoids:
            parts = [cells[w].get(y, {}).get(g) for w in ("patentes municipales", "contribucion sobre propiedad", "otros ingresos")]
            if tot[g] is None or None in parts:
                continue
            n += 1
            off += abs(sum(parts) - tot[g]) > max(2, abs(tot[g]) * 0.001)
    if n < 1000 or off > n * 0.02:
        raise SystemExit(f"Comptroller workbook, Gob Municipal: budgeted incomes do not add up to the approved budget in {off} of {n} cells")
    return out


def staff(wb, names, geoids):
    sh = wb.sheet_by_name("Recursos humanos")
    rows = place_rows(sh, names, geoids)
    first = min(rows.values())
    cols = {}
    for i in range(first):
        for j in range(1, sh.ncols):
            t = plain(sh.cell_value(i, j))
            if t.startswith("empleo total") and fiscal_year(t):
                cols[fiscal_year(t)] = j
    if len(cols) < 11:
        raise SystemExit(f"Comptroller workbook, Recursos humanos: {len(cols)} 'Empleo Total' columns found, at least 11 expected")
    out = {}
    for y, j in sorted(cols.items()):
        byg = {}
        for g, r in rows.items():
            v = number(sh.cell_value(r, j))
            byg[g] = int(round(v)) if v else None          # a zero is a municipio that did not report
        out[y] = with_total(byg, geoids)
    return {STAFF: out}


def values(names, geoids, refresh=False):
    wb = book(refresh)
    out = finance(wb, names, geoids)
    out.update(staff(wb, names, geoids))
    return out


if __name__ == "__main__":
    import housing_series as hs
    nm, ids = hs.municipalities()
    N = dict(zip(ids, nm))
    for k, byy in values(nm, ids).items():
        ys = sorted(byy)
        full = [y for y in ys if byy[y]["72"] is not None]
        last = byy[full[-1]]
        top = sorted(((last[g], N[g]) for g in ids), reverse=True)
        print(k, ys[0], ys[-1], "years with all 78:", len(full), "of", len(ys), "| last full", full[-1], "PR", f"{last['72']:,}",
              "top", [(n, f"{x:,}") for x, n in top[:3]], "least", [(n, f"{x:,}") for x, n in top[-2:]],
              "| missing cells", sum(1 for y in ys for g in ids if byy[y][g] is None), "| negative", sum(1 for y in ys for g in ids if (byy[y][g] or 0) < 0))
