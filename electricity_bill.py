"""What Puerto Rico pays for electricity, for the Knowledge Area page "¿Qué pagamos por la luz?" (site/electricity-bill.html). docs/electricity-bill.md.

    python electricity_bill.py              # build site/data/electricity_bill.json (downloads only what cache/electricity_bill/ lacks)
    python electricity_bill.py --refresh    # download the EIA files again, then build
    python electricity_bill.py --check      # rebuild from the cache and exit 1 when the published file is not what the cache gives (no network, nothing written)

Sources, none needs a key:
  energy_src/electricity_factors.csv (kept by hand): every factor of the bill's adjustment clauses and riders, in dollars per kWh, for each period since May
      2019, as LUMA's "Tabla de Factores" lists them from the Energy Bureau's quarterly orders (case NEPR-MI-2020-0001): FCA (fuel), PPCA (purchased power),
      FOS (fuel subsidy, a credit for qualified residential customers only), CILTA (municipalities), SUBA-HH and SUBA-NHH (subsidies), EE (energy
      efficiency), and from September 2025 to June 2026 the pension and provisional-rate charges. LUMA's site bars scripts (decision 104 (d)), so a new
      quarter is added by hand from the Bureau's order (docs/electricity-bill.md).
  energy_src/electricity_base_rates.csv (kept by hand): the customer charge and the energy charge of the residential (GRS) and small commercial (GSS)
      rates, from the 2019 tariff book and LUMA's FY2027 tariff book (case NEPR-AP-2023-0003).
  EIA, Electric Power Annual, tables 12.1 to 12.4 (US government data, public domain): Puerto Rico's customers, sales, revenue and average price by sector,
      every year since 2015. Table 2.4: the United States' average price by sector.
  EIA, Europe Brent spot price, monthly (RBRTE; public domain): the price of oil, for the fuel charge.

The bill of a customer is computed as the tariff book says: customer charge + energy charge (by block) + the sum of the factors x kWh. It leaves out FOS,
which only qualified subsidized customers receive, as the Bureau's own reference bills do. REFERENCE holds the Bureau's reference bills that the computation
must match (to the cent, allowing for rounding); --check and the tests fail if one does not.
Output site/data/electricity_bill.json: months 'YYYY-MM', factors in dollars per kWh, prices in cents per kWh, revenue in thousands of dollars.
"""
import csv
import datetime
import json
import sys
from pathlib import Path

import housing_series as hs
import infrastructure_series as ins
import xlsx_lite

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "energy_src"
CACHE = ROOT / "cache" / "electricity_bill"
OUT = hs.OUT / "electricity_bill.json"
log = hs.log
EPA = "https://www.eia.gov/electricity/annual/xls/epa_{t}.xlsx"
BRENT = "https://www.eia.gov/dnav/pet/hist_xls/RBRTEm.xls"
FIRST_BRENT = "2015-01"
FACTORS = ["fca", "ppca", "fos", "cilta", "suba_hh", "suba_nhh", "ee", "pension", "provisional"]
BILLED = [k for k in FACTORS if k != "fos"]   # FOS is a credit for qualified subsidized residential customers only
SECTORS = ["Residential", "Commercial", "Industrial"]
# The Energy Bureau's reference bills, as its quarterly orders print them (case NEPR-MI-2020-0001): [period start, rate, kWh, dollars, order]
REFERENCE = [
    # GSS Oct-Dec 2023 ($310.37 in the order of 2023-09-29) is left out: the computation gives $318.83, and the gap is 1,200 kWh x CILTA (0.007049), so the
    # order's 2023 table seems to leave CILTA out of the small business bill.
    ["2023-08", "GRS", 800, 160.95, "2023-09-29, Exhibit 4"], ["2023-10", "GRS", 800, 187.50, "2023-09-29, Exhibit 4"],
    ["2025-10", "GRS", 800, 220.05, "2025-12-19, Anejo 3"], ["2025-10", "GSS", 1200, 367.66, "2025-12-19, Anejo 3"],
    ["2026-01", "GRS", 800, 209.85, "2025-12-19, Tabla 2"], ["2026-01", "GSS", 1200, 352.37, "2025-12-19, Anejo 3"],
    ["2026-04", "GRS", 800, 217.84, "2026-06-30, Tabla 2"], ["2026-04", "GSS", 1200, 364.35, "2026-06-30, Anejo 4"],
    ["2026-07", "GRS", 800, 228.59, "2026-06-30, Tabla 2"], ["2026-07", "GSS", 1200, 371.82, "2026-06-30, Anejo 4"],
    ["2026-10", "GRS", 800, 270.86, "2026-09-30, Tabla 2"], ["2026-10", "GSS", 1200, 435.24, "2026-09-30, Anejo 4"],
]


def months(a, b):
    """Every 'YYYY-MM' from a to b, both included."""
    y, m = int(a[:4]), int(a[5:])
    out = []
    while f"{y}-{m:02d}" <= b:
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def factor_rows():
    """The rows of electricity_factors.csv, checked: dates, numbers, and every month from the first to the last covered at least once."""
    rows = list(csv.DictReader((SRC / "electricity_factors.csv").open(encoding="utf-8", newline="")))
    for r in rows:
        if not (len(r["desde"]) == 7 and len(r["hasta"]) == 7 and r["desde"] <= r["hasta"] and len(r["orden"]) == 10):
            raise SystemExit(f"electricity_bill: bad dates in the row {r['periodo']!r}")
        for k in FACTORS:
            v = r[k].strip()
            r[k] = float(v) if v else 0.0
            if not 0 <= r[k] < 0.5:
                raise SystemExit(f"electricity_bill: {k} of {r['periodo']!r} is {r[k]}, outside 0 to 0.5 dollars per kWh")
    return rows


def monthly(rows):
    """Each month's factors: where two periods cover a month (a correction), the one of the later order applies."""
    span = months(min(r["desde"] for r in rows), max(r["hasta"] for r in rows))
    out = []
    for m in span:
        cover = [r for r in rows if r["desde"] <= m <= r["hasta"]]
        if not cover:
            raise SystemExit(f"electricity_bill: no factors for {m}")
        out.append(max(cover, key=lambda r: r["orden"]))
    return span, out


def base_rows():
    rows = list(csv.DictReader((SRC / "electricity_base_rates.csv").open(encoding="utf-8", newline="")))
    for r in rows:
        for k in ("cargo_cliente", "energia_bloque1", "energia_bloque2"):
            r[k] = float(r[k])
        r["bloque1_kwh"] = int(r["bloque1_kwh"])
    return rows


def base_of(base, rate, m):
    hit = [b for b in base if b["tarifa"] == rate and b["desde"] <= m and (not b["hasta"] or m <= b["hasta"])]
    if len(hit) != 1:
        raise SystemExit(f"electricity_bill: {len(hit)} base rates of {rate} for {m}")
    return hit[0]


def bill(b, f, kwh):
    """Dollars for kwh in a month with base rate b and factor row f (FOS left out)."""
    n1 = min(kwh, b["bloque1_kwh"]) if b["bloque1_kwh"] else kwh
    energy = n1 * b["energia_bloque1"] + (kwh - n1) * b["energia_bloque2"]
    return b["cargo_cliente"] + energy + kwh * sum(f[k] for k in BILLED)


def cached(name, url, refresh, check, magic):
    p = CACHE / name
    if p.exists() and not (refresh and not check):
        return p
    if check:
        raise SystemExit(f"electricity_bill --check: cache/electricity_bill/{name} is missing")
    resp = ins.get(url)
    if resp is None or resp.content[:len(magic)] != magic:
        raise SystemExit(f"electricity_bill: {url} did not give the expected file")
    CACHE.mkdir(parents=True, exist_ok=True)
    p.write_bytes(resp.content)
    log(f"  downloaded {name} ({len(resp.content) // 1024} KB)")
    return p


def num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def epa_annual(p, block=None):
    """{year: [residential, commercial, industrial]} from an Electric Power Annual table; block: the label of the block to read (table 2.4)."""
    rows = xlsx_lite.sheet_rows(p, xlsx_lite.sheet_names(p)[0])
    hi = next(i for i, r in enumerate(rows) if r and r[0] in ("Period", "Year"))
    cols = [rows[hi].index(s) for s in SECTORS]
    out, on = {}, block is None
    for r in rows[hi + 1:]:
        lab = str(r[0]).strip()
        if block is not None and not lab.isdigit():
            if on and out:
                break
            on = lab == block
            continue
        if on and lab.isdigit() and len(lab) == 4:
            out[lab] = [num(r[c]) for c in cols]
        elif out and not lab.isdigit():
            break
    if not out:
        raise SystemExit(f"electricity_bill: no years in {p.name}")
    return out


def brent(p):
    import xlrd
    sh = xlrd.open_workbook(str(p)).sheet_by_name("Data 1")
    out = {}
    for i in range(3, sh.nrows):
        d, v = sh.row_values(i)[:2]
        if isinstance(d, float) and isinstance(v, float):
            t = datetime.date(1899, 12, 30) + datetime.timedelta(days=int(d))
            out[f"{t.year}-{t.month:02d}"] = v
    return out


def build(refresh=False, check=False):
    rows = factor_rows()
    span, per = monthly(rows)
    base = base_rows()
    # the reference bills must come out of the tables
    for m, rate, kwh, want, order in REFERENCE:
        got = bill(base_of(base, rate, m), per[span.index(m)], kwh)
        if abs(got - want) > 0.02:
            raise SystemExit(f"electricity_bill: the {rate} bill of {kwh} kWh for {m} is {got:.2f}, the Energy Bureau's order of {order} says {want:.2f}")
    t = {k: epa_annual(cached(f"epa_{k}.xlsx", EPA.format(t=k), refresh, check, b"PK")) for k in ("12_01", "12_02", "12_03", "12_04")}
    us = epa_annual(cached("epa_02_04.xlsx", EPA.format(t="02_04"), refresh, check, b"PK"), block="Total Electric Industry")
    years = sorted(t["12_01"])
    if sorted(t["12_03"]) != years or sorted(t["12_02"]) != years:
        raise SystemExit("electricity_bill: the EIA tables do not cover the same years")
    oil = brent(cached("RBRTEm.xls", BRENT, refresh, check, b"\xd0\xcf"))
    oil_m = [m for m in sorted(oil) if m >= FIRST_BRENT]
    sectors = {}
    for j, s in enumerate(SECTORS):
        sectors[s.lower()] = {"customers": [t["12_01"][y][j] for y in years], "mwh": [round(t["12_02"][y][j]) for y in years],
                              "revenue_k": [round(t["12_03"][y][j], 1) for y in years], "cents": [t["12_04"][y][j] for y in years]}
    out = {
        "source": "nepr_eia", "built": max(r["orden"] for r in rows),
        "factors": {"keys": FACTORS, "billed": BILLED,
                    "periods": [{"label": r["periodo"], "from": r["desde"], "to": r["hasta"], "order": r["orden"], "note": r["nota"],
                                 "f": [round(r[k], 6) for k in FACTORS]} for r in rows],
                    "months": span, "period_of": [rows.index(r) for r in per]},
        "base": [{"rate": b["tarifa"], "from": b["desde"], "to": b["hasta"] or None, "customer": b["cargo_cliente"], "block1_kwh": b["bloque1_kwh"],
                  "energy1": b["energia_bloque1"], "energy2": b["energia_bloque2"], "source": b["fuente"]} for b in base],
        "reference": [{"from": m, "rate": rate, "kwh": kwh, "dollars": want, "order": order} for m, rate, kwh, want, order in REFERENCE],
        "eia": {"years": [int(y) for y in years], "sectors": sectors, "us_cents": {s.lower(): [us.get(y, [None] * 3)[j] for y in years] for j, s in enumerate(SECTORS)}},
        "brent": {"months": oil_m, "usd": [round(oil[m], 2) for m in oil_m]},
    }
    text = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    if check:
        same = OUT.exists() and OUT.read_text(encoding="utf-8") == text
        log(f"electricity_bill.json {'is' if same else 'is NOT'} what the cache gives")
        return 0 if same else 1
    OUT.write_text(text, encoding="utf-8", newline="\n")
    r0 = per[-1]
    log(f"wrote {OUT.name}: factors {span[0]} to {span[-1]} ({len(rows)} periods), EIA {years[0]} to {years[-1]}, Brent to {oil_m[-1]}, "
        f"800 kWh now ${bill(base_of(base, 'GRS', span[-1]), r0, 800):.2f}, {len(text) // 1024} KB")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
