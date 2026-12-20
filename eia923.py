"""Electricity generation by fuel and by plant in Puerto Rico, monthly, from EIA's Form EIA-923, for the PR Data Observatory (roadmap DX-4, wanted row eia-923).

    python eia923.py            # download the years missing from cache/eia923/, then build site/data/eia923_pr.json
    python eia923.py --refresh  # download the newest year again (EIA adds a month about every month) and the year before it (revised to final once a year)
    python eia923.py --check    # rebuild from the cache and exit 1 when the published file is not what it gives (no network, nothing written)

Source (US Government data, public domain; no key): EIA-923, https://www.eia.gov/electricity/data/eia923/, one zip a year (f923_YYYY.zip, 16 to 23 MB;
the older years under archive/xls/). Its workbook of schedules 2 to 5 has a sheet "Page 1 Puerto Rico" since 2017: one row per plant, prime mover
and fuel, with the net generation of each month in MWh. Only that sheet is read; the cache keeps its rows (plant id and name, fuel, the 12 months),
never the operator's name (decision 104 (b)), and the 20 MB workbook is deleted.

EIA says Puerto Rico's data "may be incomplete or may contain errors and does not represent the full census of Puerto Rico power plants": plants of
1 MW or more report, rooftop solar does not.

Writes site/data/eia923_pr.json:
  months        ["2017-01", ...] up to the last month EIA has published (the newest file's name says which: M_8_2026 is August)
  fuels         the groups, in drawing order: gas, residual (residual fuel oil, "bunker"), diesel (distillate fuel oil), coal, solar, wind, hydro,
                landfill (landfill gas and other biomass), storage (batteries: their net generation is negative, the losses), other
  gen_gwh       {fuel: [net generation of each month, GWh]}
  years         the whole years; annual_gwh {fuel: [GWh of each whole year]}; renewable_pct [solar + wind + hydro + landfill, % of the total, each whole year]
  plants        {EIA plant id: {name, fuel (the plant's largest fuel of the last whole year), gwh {year: net GWh}}}; EIA's adjustment row (plant
                99999, "State-Fuel Level Increment", its estimate for the plants that report once a year) is in the totals and not among the plants
power_plants.py reads it for the "generated in the last year" line of the Power plants pop-up.
"""
import json
import re
import sys
import zipfile
from collections import defaultdict
from datetime import date
from pathlib import Path

import requests

import header
import housing_series as hs
import xlsx_lite

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "eia923"
OUT = hs.OUT / "eia923_pr.json"
log = hs.log
PAGE = "https://www.eia.gov/electricity/data/eia923/"
FIRST = 2017   # the first year with a Puerto Rico sheet
SHEET = "Page 1 Puerto Rico"
FUELS = ["gas", "residual", "diesel", "coal", "solar", "wind", "hydro", "landfill", "storage", "other"]
RENEWABLE = {"solar", "wind", "hydro", "landfill"}
# EIA's reported fuel codes, in the groups above; a code not listed goes to "other"
FUEL = {"NG": "gas", "RFO": "residual", "DFO": "diesel", "JF": "diesel", "KER": "diesel", "BIT": "coal", "SUB": "coal", "LIG": "coal", "SC": "coal",
        "SUN": "solar", "WND": "wind", "WAT": "hydro", "LFG": "landfill", "OBG": "landfill", "WDS": "landfill", "OBS": "landfill", "MWH": "storage"}
ADJUSTMENT = "99999"   # EIA's "State-Fuel Level Increment": its estimate for plants that do not report monthly; counted in the totals, not a plant
FLOOR_GWH = 10000   # a whole year under 10 TWh (16.4 in 2025) means the sheet was cut short


def links():
    """{year: url} of every yearly zip the EIA-923 page lists."""
    r = requests.get(PAGE, timeout=60)
    r.raise_for_status()
    return {int(m.group(2)): PAGE + m.group(1) for m in re.finditer(r'href="((?:archive/)?xls/f923_(\d{4})\.zip)"', r.text)}


def read_year(y, url):
    """The Puerto Rico rows of one year's workbook, and the last month it covers."""
    CACHE.mkdir(parents=True, exist_ok=True)
    tmp = CACHE / f"f923_{y}.zip"
    log(f"  EIA-923 {y} ...")
    r = requests.get(url, timeout=600)
    r.raise_for_status()
    tmp.write_bytes(r.content)
    try:
        with zipfile.ZipFile(tmp) as z:
            name = next(n for n in z.namelist() if "Schedules_2_3_4_5" in n)
            book = CACHE / "f923.xlsx"
            book.write_bytes(z.read(name))
        try:
            rows = xlsx_lite.sheet_rows(book, SHEET)
        finally:
            book.unlink()
    finally:
        tmp.unlink()
    m = re.search(r"_M_(\d{1,2})_\d{4}", name)
    last = int(m.group(1)) if m else 12
    hi = next(i for i, x in enumerate(rows) if x and str(x[0]).strip() == "Plant Id")
    h = [str(c).replace("\n", " ").strip() for c in rows[hi]]
    ix = {c: h.index(c) for c in ("Plant Id", "Plant Name", "Reported Fuel Type Code")}
    gen = [h.index(f"Netgen {mon}") for mon in ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")]
    out = []
    for x in rows[hi + 1:]:
        if len(x) <= gen[-1] or not str(x[ix["Plant Id"]]).strip().isdigit():
            continue
        out.append({"id": str(x[ix["Plant Id"]]).strip(), "name": " ".join(str(x[ix["Plant Name"]]).split()), "fuel": str(x[ix["Reported Fuel Type Code"]]).strip(),
                    "mwh": [num(x[i]) for i in gen[:last]]})
    return {"year": y, "months": last, "file": name, "rows": out}


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def fetch(refresh=False):
    """The cached years, downloading the missing ones (and, with refresh, the newest two again)."""
    have = {int(p.stem[3:]): p for p in CACHE.glob("pr_*.json")}
    listed = None
    newest = max(have) if have else None
    want = set()
    if refresh or not have:
        listed = links()
        newest = max(listed)
        want = {y for y in listed if y >= FIRST and (y not in have or (refresh and y >= newest - 1))}
    for y in sorted(want):
        d = read_year(y, listed[y])
        (CACHE / f"pr_{y}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return [json.loads((CACHE / f"pr_{y}.json").read_text(encoding="utf-8")) for y in range(FIRST, newest + 1) if (CACHE / f"pr_{y}.json").exists()]


def assemble(years):
    months, gen = [], {f: [] for f in FUELS}
    plants = defaultdict(lambda: {"name": "", "gwh": {}, "by": defaultdict(lambda: defaultdict(float))})
    whole = []
    for d in years:
        y = d["year"]
        if d["months"] == 12:
            whole.append(y)
        tot = [{f: 0.0 for f in FUELS} for _ in range(d["months"])]
        for r in d["rows"]:
            f = FUEL.get(r["fuel"], "other")
            for i, v in enumerate(r["mwh"]):
                tot[i][f] += v
            p = plants[r["id"]]
            p["name"] = r["name"]
            p["by"][y][f] += sum(r["mwh"])
        for i, t in enumerate(tot):
            months.append(f"{y}-{i + 1:02d}")
            for f in FUELS:
                gen[f].append(round(t[f] / 1000, 2))
    annual = {f: [round(sum(v for m, v in zip(months, gen[f]) if m.startswith(str(y))), 1) for y in whole] for f in FUELS}
    totals = [sum(annual[f][i] for f in FUELS) for i in range(len(whole))]
    for y, t in zip(whole, totals):
        if t < FLOOR_GWH:
            raise SystemExit(f"eia923: {y} adds up to {t:,.0f} GWh, under {FLOOR_GWH:,}: the sheet was cut short")
    ren = [round(100 * sum(annual[f][i] for f in RENEWABLE) / totals[i], 1) for i in range(len(whole))]
    last = whole[-1]
    out_plants = {}
    for pid, p in sorted(plants.items(), key=lambda kv: int(kv[0])):
        if pid == ADJUSTMENT:
            continue
        gwh = {str(y): round(sum(p["by"][y].values()) / 1000, 2) for y in sorted(p["by"]) if y in whole}
        by_last = p["by"].get(last) or p["by"][max(p["by"])]
        main = max(sorted(by_last), key=lambda f: abs(by_last[f])) if by_last else "other"
        out_plants[pid] = {"name": p["name"], "fuel": main, "gwh": gwh}
    notes = {"months": len(months), "first": months[0], "last": months[-1], "whole_years": [whole[0], whole[-1]], "plants": len(out_plants),
             "last_year_gwh": round(totals[-1], 1), "last_year_renewable_pct": ren[-1],
             "source": "eia923.py: EIA-923 'Page 1 Puerto Rico', net generation by plant and fuel"}
    return {"source": "eia_923", "vintage": months[-1], "as_of": months[-1], "notes": notes, "fuels": FUELS, "months": months, "gen_gwh": gen,
            "years": whole, "annual_gwh": annual, "renewable_pct": ren, "plants": out_plants}


def build(refresh=False, check=False):
    if check and not list(CACHE.glob("pr_*.json")):
        print("eia923: nothing cached in cache/eia923/: run python eia923.py first")
        return 1
    years = fetch(False) if check else fetch(refresh)
    doc = assemble(years)
    n = doc["notes"]
    log(f"eia923: {n['first']} to {n['last']}, {n['plants']} plants; {n['whole_years'][1]}: {n['last_year_gwh']:,} GWh, {n['last_year_renewable_pct']}% renewable")
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        if old is None or {**header.bare(old), "built": None} != {**json.loads(json.dumps(doc, ensure_ascii=False)), "built": None}:
            print(f"{OUT.name} is not what the cache gives: run python eia923.py")
            return 1
        print(f"{OUT.name} matches the cache")
        return 0
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    log(f"wrote {OUT.name}: {OUT.stat().st_size / 1024:.1f} KB")
    import power_plants
    return power_plants.generation()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
