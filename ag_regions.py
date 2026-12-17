"""Crops by agricultural region — site/data/ag_regions.json.

The 2022 Census of Agriculture publishes each crop of Puerto Rico for the island and for eight agricultural
regions, never for a municipio: Tables 44 to 78 of the Puerto Rico volume (USDA NASS, Volume 1, Part 52), the
same file agriculture.py reads for the municipio tables. Each table gives 2022 and 2018 (rambutan: 2022 only).

  https://www.nass.usda.gov/sites/default/files/publications/agcensus/2022/Full_Report/Outlying_Areas/Puerto_Rico/CenV1PR.txt

What is kept, for the island and each region: farms that grow the crop, cuerdas in the crop and the quantity
harvested, in the unit the table gives (hundredweight, tons, thousands or hundreds of fruit).

Three rules (docs/agriculture.md, "Crops by agricultural region"):

- A regional figure belongs to the region. It is never divided among the municipios of the region and never
  shown as the figure of one of them. The file lists the municipios of each region so that a page can say which
  region a municipio is in, and nothing else.
- A withheld figure, (D), and a figure not available, (NA), are null, never zero. ``flags`` says which.
  A dash is the census's zero and is kept as 0. (Z), less than half the unit, is kept as 0 and flagged.
- Nothing is filled in: a region's withheld figure is not worked out from the island's total.

    python ag_regions.py            build from the cached volume (downloads it when missing)
    python ag_regions.py --check    compare the published file with the cache; writes nothing
    python ag_regions.py --show     print each crop's island row
"""
import json
import re
import sys
from datetime import date

import agriculture as ag
import housing_series as hs

OUT = hs.OUT / "ag_regions.json"
YEARS = (2022, 2018)   # the order of the two columns of each item
TITLE = re.compile(r"^Table (\d+)\.\s+(.*?):\s+2022( and 2018)?\s*$")
MEMBER = re.compile(r"^(\S.*?)\tR([1-8])\s*$")
SYMBOLS = {"(D)": "D", "(NA)": "NA", "(Z)": "Z"}
UNITS = {"cwt": "hundredweight (100 pounds)", "tons": "tons", "thousands": "thousands of fruit", "hundreds": "hundreds of fruit"}

# table: (key, name as the table gives it, unit of the quantity harvested, position of farms / cuerdas / quantity among the items of a row)
CROPS = {44: ("coffee", "Coffee", "cwt", (0, 1, 5)), 45: ("pineapples", "Pineapples", "tons", (0, 1, 5)), 46: ("plantains", "Plantains", "thousands", (0, 1, 5)),
         47: ("bananas", "Bananas", "thousands", (0, 1, 5)), 48: ("pigeon_peas", "Pigeon Peas", "cwt", (0, 1, 2)), 49: ("dry_beans", "Dry Beans", "cwt", (0, 1, 2)),
         50: ("green_beans", "Green Beans", "cwt", (0, 1, 2)), 51: ("corn_seed", "Corn (For Seed)", "cwt", (0, 1, 2)), 52: ("soybeans_seed", "Soybeans (For Seed)", "cwt", (0, 1, 2)),
         53: ("other_field_crops", "Other Field Crops", "cwt", (0, 1, 2)), 54: ("dasheens", "Dasheens", "cwt", (0, 1, 2)), 55: ("cassava", "Cassava", "cwt", (0, 1, 2)),
         56: ("root_celery", "Root Celery", "cwt", (0, 1, 2)), 57: ("sweet_potatoes", "Sweet Potatoes", "cwt", (0, 1, 2)), 58: ("ginger_root", "Ginger Root", "cwt", (0, 1, 2)),
         59: ("yams", "Yams", "cwt", (0, 1, 2)), 60: ("taniers", "Taniers", "cwt", (0, 1, 2)), 61: ("other_root_crops", "Other Root Crops or Tubers", "cwt", (0, 1, 2)),
         63: ("coconuts", "Coconuts", "hundreds", (0, 1, 6)), 64: ("grapefruit", "Grapefruit", "hundreds", (0, 1, 6)), 65: ("oranges", "Oranges", "hundreds", (0, 1, 6)),
         66: ("chironjas", "Chironjas", "hundreds", (0, 1, 6)), 67: ("avocados", "Avocados", "hundreds", (0, 1, 6)), 68: ("breadfruit", "Breadfruit", "hundreds", (0, 1, 6)),
         69: ("mangoes", "Mangoes", "hundreds", (0, 1, 6)), 70: ("soursops", "Soursops", "cwt", (0, 1, 6)), 71: ("citrons", "Citrons", "hundreds", (0, 1, 6)),
         72: ("papayas", "Papayas", "cwt", (0, 1, 6)), 73: ("passion_fruit", "Passion Fruit", "cwt", (0, 1, 6)), 74: ("quenepas", "Quenepas", "cwt", (0, 1, 6)),
         75: ("lemons_limes", "Lemons and Limes", "hundreds", (0, 1, 6)), 76: ("starfruit", "Starfruit", "hundreds", (0, 1, 6)), 77: ("rambutan", "Rambutan", "hundreds", (0, 1, 6)),
         78: ("other_fruit", "Other Fruit", "cwt", (0, 1, 6))}
MEASURES = ("farms", "cuerdas", "quantity")
IDS = ["PR"] + [f"R{i}" for i in range(1, 9)]
ITEMS = {44: 6, 45: 6, 46: 6, 47: 6, 62: 4, **{t: 3 for t in range(48, 62)}, **{t: 7 for t in range(63, 79)}}   # items in the first block of each table


def cell(s):
    """One cell: (value, flag). A dash is the census's zero; (D) and (NA) have no value; (Z) is under half a unit."""
    if s == "-":
        return 0, None
    if s in SYMBOLS:
        return (0 if s == "(Z)" else None), SYMBOLS[s]
    if not re.fullmatch(r"[\d,]+", s):
        raise SystemExit(f"a cell the build does not know: {s!r}")
    return int(s.replace(",", "")), None


def regions(text, names):
    """The eight regions with their municipios, from the volume's list "Municipios Listed Alphabetically with Associated Region(s)"."""
    lines = text.replace("\r\n", "\n").split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith("Puerto Rico Municipios Listed Alphabetically"))
    by, norm = {}, {ag.norm(n): n for n in names}
    for l in lines[start:start + 120]:
        m = MEMBER.match(l)
        if m:
            n = ag.norm(m.group(1))
            if n not in norm:
                raise SystemExit(f"the region list names a municipio the observatory does not: {m.group(1)!r}")
            by.setdefault("R" + m.group(2), []).append(norm[n])
    if sum(len(v) for v in by.values()) != 78 or len(by) != 8:
        raise SystemExit(f"the region list gives {sum(len(v) for v in by.values())} municipios in {len(by)} regions, not 78 in 8")
    return by


def tables(text):
    """{table number: (regional names, rows)}: the first block of each of Tables 44 to 78, one row for the island and one for each region."""
    lines = text.replace("\r\n", "\n").split("\n")
    out, i = {}, 0
    while i < len(lines):
        m = TITLE.match(lines[i])
        if not m or int(m.group(1)) not in CROPS:
            i += 1
            continue
        n, name, both = int(m.group(1)), m.group(2), bool(m.group(3))
        if name != CROPS[n][1]:
            raise SystemExit(f"Table {n} is {name!r}, not {CROPS[n][1]!r}: the volume changed")
        j, head = i + 1, []
        while not lines[j].startswith("Puerto Rico ..."):
            head.append(lines[j])
            j += 1
        if CROPS[n][2] not in " ".join(head).lower():
            raise SystemExit(f"Table {n} does not give its quantity in {CROPS[n][2]}")
        rows = []
        while lines[j].strip() and not lines[j].startswith("---"):
            g, _, v = lines[j].partition(":")
            if v.strip():
                rows.append((g.rstrip(" ."), v.split()))
            j += 1
        want = ITEMS[n] * (2 if both else 1)
        if len(rows) != 9 or rows[0][0] != "Puerto Rico" or any(not r[0].startswith(f"Region {k} - ") for k, r in enumerate(rows[1:], 1)) or any(len(r[1]) != want for r in rows):
            raise SystemExit(f"Table {n}: the island and eight regions with {want} figures each were expected")
        out[n] = ([r[0] for r in rows], [r[1] for r in rows], both)
        i = j
    if sorted(out) != sorted(CROPS):
        raise SystemExit(f"tables not found: {sorted(set(CROPS) - set(out))}")
    return out


def compute(refresh=False, offline=False):
    text = ag.get(refresh, offline)
    names, ids = hs.municipalities()
    code = dict(zip(names, ids))
    members = regions(text, names)
    T = tables(text)
    region_names = T[44][0][1:]
    values, flags, crops, unchecked = {}, {}, [], 0
    for n, (key, name, unit, pos) in CROPS.items():
        _, rows, both = T[n]
        years = YEARS if both else (2022,)
        crops.append({"key": key, "name": name, "table": n, "quantity_unit": unit, "quantity_unit_long": UNITS[unit], "years": sorted(years)})
        values[key] = {}
        for measure, p in zip(MEASURES, pos):
            values[key][measure] = {}
            for k, y in enumerate(years):
                col = [cell(r[p * len(years) + k]) for r in rows]
                vals = [v for v, _ in col]
                values[key][measure][str(y)] = vals
                marks = {IDS[i]: f for i, (_, f) in enumerate(col) if f}
                if marks:
                    flags.setdefault(key, {}).setdefault(measure, {})[str(y)] = marks
                # the regions add up to the island when none is withheld (each is rounded, so up to half a unit a region)
                if vals[0] is not None and all(v is not None for v in vals[1:]):
                    if abs(sum(vals[1:]) - vals[0]) > 4:
                        raise SystemExit(f"Table {n}, {measure} {y}: the regions add up to {sum(vals[1:]):,}, the island has {vals[0]:,}")
                else:
                    unchecked += 1
    regs = [{"id": f"R{i}", "name": region_names[i - 1],
             "municipios": [code[m] for m in members[f"R{i}"]], "municipio_names": members[f"R{i}"]} for i in range(1, 9)]
    withheld = sum(1 for c in flags.values() for m in c.values() for y in m.values() for f in y.values() if f == "D")
    return {"source": "USDA NASS, 2022 Census of Agriculture, Puerto Rico Island and Regional Data (Volume 1, Part 52), Tables 44 to 78",
            "source_id": "usda_agcensus_pr", "url": ag.PAGE, "license": "US federal government work, public domain (17 U.S.C. 105)",
            "geography": "Puerto Rico and its eight agricultural regions. The census does not publish crops by municipio.",
            "years": sorted(YEARS), "ids": IDS, "measures": list(MEASURES),
            "measure_names": {"farms": "Farms that grow the crop", "cuerdas": "Cuerdas in the crop", "quantity": "Quantity harvested"},
            "area_unit": "cuerdas (one cuerda is 0.9712 acre)",
            "symbols": {"D": "Withheld by USDA to avoid disclosing data for individual farms. No value, not zero.", "NA": "Not available. No value, not zero.",
                        "Z": "Less than half of the unit shown. Kept as 0."},
            "regions": regs, "crops": crops, "values": values, "flags": flags,
            "notes": {"rule": "A regional figure is the region's. It is not divided among the municipios of the region and is not the figure of any of them.",
                      "withheld_cells": withheld, "totals_not_checked": unchecked,
                      "census_years": "The census of 2022 and the census of 2018. Each counts the calendar year. 2018 followed Hurricane María (September 2017)."}}


def build(refresh=False, check=False):
    d = compute(refresh, offline=check)
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}
        print(f"{OUT.name} {'matches the cache' if same else 'is not what the cache gives: run python ag_regions.py'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    hs.log(f"wrote {OUT.name}: {len(d['crops'])} crops, {len(d['regions'])} regions, {OUT.stat().st_size / 1024:.1f} KB; withheld cells {d['notes']['withheld_cells']}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--show" in sys.argv:
        d = compute(offline=True)
        for c in d["crops"]:
            v = d["values"][c["key"]]
            print(f"Table {c['table']}  {c['name']:28} farms {v['farms']['2022'][0]}  cuerdas {v['cuerdas']['2022'][0]}  {c['quantity_unit']} {v['quantity']['2022'][0]}")
        raise SystemExit(0)
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
