"""Supplemental Security Income (SSI) and Puerto Rico for the PR Data Observatory: the Social Security actuary's estimate of what extending SSI to
Puerto Rico would pay, split among the 78 municipios by the people below poverty whom SSI could cover. HANDOFF decision 128; docs/ssi.md.
The data of the Knowledge Area page ssi.html.

    python ssi_gap.py --refresh   # read ACS tables C18130 and B01003 for the municipios and the island (acs_small.py) into cache/ssi_gap/, then build
    python ssi_gap.py             # build site/data/ssi_gap.json from the cache (no network)
    python ssi_gap.py --check     # rebuild from the cache and exit 1 when the published file is not what it gives (nothing written)

What is read (no key; US Government works):
  www2.census.gov  ACS 5-year table-based summary files (acs_small.py): C18130, age by disability status by poverty status, and B01003, total population.
  ssa.gov          SSA Office of the Chief Actuary, letter of 2024-11-08 (LETTER below). ssa.gov answers 403 to scripts and the letter is a PDF, not a
                   dataset, so its published figures are written here, each with the table it comes from. A new letter means a new LETTER.
  CRS IN11793      the average monthly AABD and SSI payments of FY2020 (AABD_FY2020 below), for context only.

The split (the Observatory's allocation of the actuary's island total, not an SSA figure and not a count of people who would qualify):
  key  = children under 18 with a disability below poverty (C18130_004) + adults 18 to 64 with a disability below poverty (C18130_011)
       + everyone 65 and over below poverty (C18130_018 + C18130_021): SSI covers people aged 65 and over without a disability test.
  key_b = the same without the people 65 and over who report no disability (C18130_021): a second reading, since the choice moves some municipios.
  municipio's amount = the actuary's island amount x its share of the key. AABD is not subtracted: there are no AABD figures by municipio, and the
  actuary's estimate does not subtract it either.
ACS estimates and their 90% margins of error are kept as the Census Bureau gives them; the children estimate of each municipio is marked less reliable
by the Observatory's rule (measures.less_reliable_values) (docs/geography.md, "Small-area estimates").
"""

import argparse
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "ssi_gap"
RAW = CACHE / "acs_raw.json"
OUT = DATA / "ssi_gap.json"
VINTAGE = 2024   # ACS 2020-2024: the newest 5-year window as of 2026-12-09; raise it when the next one is out (acs_small.latest_vintage() can be fooled by
                 # census.gov answering a "Request Rejected" page with HTTP 200, so the window is named here)
YEAR = 2026   # the year of the actuary's table that the page splits by municipio (the current year)

# SSA, Office of the Chief Actuary, letter to the Honorable William E. Villafañe Ramos, Senator at Large, Senate of Puerto Rico, 2024-11-08.
LETTER = {
    "date": "2024-11-08", "start": "2025-01-01",
    "url": "https://www.ssa.gov/oact/solvency/VillafaneRamos_20241108.pdf",
    "years": [2025, 2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034],
    # Table 1: estimated change in Federal SSI payments if SSI eligibility is extended to residents of Puerto Rico from 2025-01-01, millions of dollars
    "ssi": [1473, 2008, 2049, 2086, 2116, 2143, 2169, 2194, 2216, 2238], "ssi_5y": 9731, "ssi_10y": 20692,
    # Table 2: estimated change in OASDI cost if WEP and GPO no longer apply to pensions from Puerto Rico work not covered by OASDI, millions of dollars
    "wepgpo": [184, 192, 200, 208, 216, 223, 230, 236, 242, 248], "wepgpo_5y": 1000, "wepgpo_10y": 2179,
    # page 2: Section 1108 ceiling on federal funds for these programs, the TANF block grant counted against it, and what is left, millions a year
    "ceiling": 107.3, "tanf": 71.6, "left": 35.7, "since": "FY1997",
}
# Congressional Research Service, IN11793 (2021-11-04): AABD and SSI in fiscal year 2020, recipients and average monthly payment, dollars
AABD_FY2020 = {"pr_recipients": 29068, "pr_avg": 78, "ssi_recipients": 8056824, "ssi_avg": 574,
               "ssi_where": "the 50 states, the District of Columbia and the Northern Mariana Islands",
               "url": "https://www.everycrsreport.com/reports/IN11793.html"}
# SSA, "Cost-of-Living Adjustment (COLA) Information for 2026": the federal SSI payment standard for one person, dollars a month
FBR = {"year": 2026, "individual": 994, "url": "https://www.ssa.gov/cola/"}
CELLS = {"kids": "C18130_004", "adults": "C18130_011", "old_dis": "C18130_018", "old_nodis": "C18130_021"}
SOURCES = {
    "ssa_oact_ssi_pr": {"name": "SSA, Office of the Chief Actuary: estimates for extending SSI to residents of Puerto Rico (letter of 2024-11-08)", "url": LETTER["url"],
                        "license": "US Government work (no US copyright); cite SSA, Office of the Chief Actuary"},
    "crs_in11793": {"name": "Congressional Research Service, Insight IN11793: Proposed Extension of Supplemental Security Income (SSI) to American Samoa, Guam, Puerto Rico, and the U.S. Virgin Islands (2021-11-04)", "url": AABD_FY2020["url"],
                    "license": "US Government work (no US copyright); cite CRS"},
    "ssa_cola": {"name": "SSA, Cost-of-Living Adjustment (COLA) Information: the federal SSI payment standard", "url": FBR["url"],
                 "license": "US Government work (no US copyright); cite SSA"},
    "acs5": {"name": "US Census Bureau, American Community Survey 5-year estimates, tables C18130 and B01003", "url": "https://www.census.gov/programs-surveys/acs",
             "license": "US Government work (no US copyright); cite the Census Bureau"},
}


def log(*a):
    print(*a, flush=True)


def refresh(vintage=VINTAGE):
    import acs_small
    out = {"read": date.today().isoformat(), "vintage": vintage, "tables": {}}
    for t in ("C18130", "B01003"):
        r = acs_small.read_table(t, vintage=vintage, levels=["municipio", "island"])
        out["tables"][t] = r["levels"]
        log(f"  {t} {vintage}: {r['match']}")
    CACHE.mkdir(parents=True, exist_ok=True)
    RAW.write_text(json.dumps(out), encoding="utf-8")


def names():
    cw = json.loads((DATA / "geo" / "crosswalk.json").read_text(encoding="utf-8"))
    return {r[0]: r[2] for r in cw["units"]["municipio"]}


def cell(row, c):
    """[estimate, margin] of one cell; the build stops when the Census Bureau gives no estimate (a split cannot skip a municipio)."""
    v = row.get(c)
    if not v or v[0] is None:
        raise SystemExit(f"ssi_gap: no published estimate for {c}")
    return v


def less_reliable(est, moe):
    """1 when the Observatory marks an estimate less reliable (measures.less_reliable_values): its 90% margin of error is more than 30% of the estimate,
    or the estimate is 0 with any margin; else 0. None when the margin is not published."""
    return None if moe is None else int(est == 0 or moe > 0.3 * est)


def people(row):
    k, a, od, on = (cell(row, CELLS[x]) for x in ("kids", "adults", "old_dis", "old_nodis"))
    return {"kids": k, "adults": a, "old_dis": od, "old_nodis": on, "key": k[0] + a[0] + od[0] + on[0], "key_b": k[0] + a[0] + od[0]}


def assemble(raw, year=YEAR):
    C, P = raw["tables"]["C18130"], raw["tables"]["B01003"]
    nm = names()
    ids = sorted(C["municipio"])
    if len(ids) != 78 or set(ids) != set(nm):
        raise SystemExit(f"ssi_gap: {len(ids)} municipios in C18130, not the 78 of the crosswalk")
    usd = LETTER["ssi"][LETTER["years"].index(year)] * 1e6
    usd10 = LETTER["ssi_10y"] * 1e6
    M = {g: people(C["municipio"][g]) for g in ids}
    K, KB = sum(m["key"] for m in M.values()), sum(m["key_b"] for m in M.values())
    isl = people(C["island"]["72"])
    if isl["key"] != K:
        raise SystemExit(f"ssi_gap: the municipios add up to {K}, the island row says {isl['key']}")
    cols = ["id", "name", "pop", "kids", "kids_moe", "kids_lr", "adults", "adults_moe", "old", "key", "key_b", "share", "usd", "usd_b", "usd10", "per_res"]
    rows = []
    for g in ids:
        m, pop = M[g], P["municipio"][g]["B01003_001"][0]
        s, sb = m["key"] / K, m["key_b"] / KB
        rows.append([g, nm[g], pop, m["kids"][0], m["kids"][1], less_reliable(*m["kids"]), m["adults"][0], m["adults"][1], m["old_dis"][0] + m["old_nodis"][0],
                     m["key"], m["key_b"], round(100 * s, 3), round(usd * s, -3), round(usd * sb, -3), round(usd10 * s, -3), round(usd * s / pop)])
    pop = P["island"]["72"]["B01003_001"][0]
    island = {"pop": pop, "kids": isl["kids"], "kids_lr": less_reliable(*isl["kids"]), "adults": isl["adults"], "old_dis": isl["old_dis"], "old_nodis": isl["old_nodis"],
              "key": K, "key_b": KB, "usd": usd, "usd10": usd10, "per_res": round(usd / pop), "per_key_month": round(usd / K / 12)}
    v = raw["vintage"]
    notes = {"read": raw["read"], "acs": f"ACS {v - 4}-{v}, 5-year estimates; 90% margins of error",
             "split": "the actuary's island amount split by each municipio's share of the key; the Observatory's allocation, not an SSA figure and not a count of "
                      "people who would qualify",
             "key": "people below poverty: children under 18 and adults 18 to 64 with a disability, and everyone 65 and over (C18130_004 + _011 + _018 + _021)",
             "key_b": "the same without the people 65 and over who report no disability (C18130_021)",
             "aabd": "AABD is not subtracted: no AABD figures by municipio exist, and the actuary's estimate does not subtract it either",
             "kids_lr": "1 when the children estimate is less reliable: its 90% margin of error is more than 30% of the estimate, or it is 0 (measures.less_reliable_values)"}
    return {"as_of": raw["read"], "vintage": v, "year": year, "letter": LETTER, "aabd_fy2020": AABD_FY2020, "fbr": FBR, "island": island, "columns": cols, "rows": rows,
            "sources": SOURCES, "notes": notes}


def build(do_refresh=False, check=False):
    if do_refresh:
        refresh()
    if not RAW.exists():
        log("ssi_gap: cache/ssi_gap/acs_raw.json is missing (python ssi_gap.py --refresh); nothing built")
        return 1 if check else 0
    doc = assemble(json.loads(RAW.read_text(encoding="utf-8")))
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(doc)), "built": None}
        log(f"  {OUT.name}: {'matches' if same else 'DIFFERS'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **doc}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    i = doc["island"]
    log(f"wrote {OUT.name} ({OUT.stat().st_size / 1024:.1f} KB): ACS {doc['vintage']}, key {i['key']:,} (children {i['kids'][0]:,}), "
        f"{doc['year']} ${i['usd'] / 1e6:,.0f} M, ${i['per_res']} per resident, ${i['per_key_month']} a month per person of the key")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    return build(a.refresh, a.check)


if __name__ == "__main__":
    raise SystemExit(main())
