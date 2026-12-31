"""Crops by agricultural region — site/data/ag_regions.json.

The 2022 Census of Agriculture publishes each crop of Puerto Rico for the island and for eight agricultural
regions, not for a municipio (Table 88 gives only the farms that sold a few crops): Tables 44 to 81 of the Puerto Rico volume (USDA NASS, Volume 1, Part 52), the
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
UNITS = {"cwt": "hundredweight (100 pounds)", "tons": "tons", "thousands": "thousands of fruit", "hundreds": "hundreds of fruit", "pounds": "pounds"}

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

# Tables that hold several items each (added 2026-12-23). Table 62 is the total of fruits and coconuts; 79 and 81 give
# each item side by side, in blocks; 80 gives each item in rows, with a column for the island and each region.
# table: (group, unit of the quantity or None, title, {heading of the item in the table: (key, measures)})
#   A total is the table's own total. It covers more than the items the table lists, and is never added up here.
FMQ, FM, FMS = ("farms", "cuerdas", "quantity"), ("farms", "cuerdas"), ("farms", "cuerdas", "sales")
GROUPED = {
    62: ("fruits", None, "Fruits and Coconuts", {"Total": ("fruits_coconuts_total", FM)}),
    79: ("vegetables", "pounds", "Selected Vegetables or Melons", {
        "Total vegetables": ("vegetables_total", FMQ), "Tomatoes (including hydroponics)": ("tomatoes", FMQ), "Peppers (including hydroponics)": ("peppers", FMQ),
        "Pumpkins": ("pumpkins", FMQ), "Watermelons": ("watermelons", FMQ), "Herbs, spices, and aromatic plants (including hydroponics)": ("herbs_spices", FMQ)}),
    81: ("grasses", "tons", "Grasses", {
        "All grasses harvested": ("grasses_total", FMQ), "Dry hay from Paragrass": ("hay_paragrass", FMQ), "Dry hay from Guinea grass": ("hay_guinea", FMQ),
        "Dry hay from Merker grass": ("hay_merker", FMQ), "Dry hay from Pangola grass": ("hay_pangola", FMQ), "Dry hay from Star grass": ("hay_star", FMQ),
        "Dry hay from Pajón grass": ("hay_pajon", FMQ), "Dry hay from Maralfalfa grass": ("hay_maralfalfa", FMQ), "Dry hay from other grass": ("hay_other", FMQ),
        "Haylage or greenchop from grasses": ("haylage_greenchop", FMQ), "Other silage (including corn and sorghum)": ("other_silage", FMQ)})}
TOTALS = {"fruits_coconuts_total", "vegetables_total", "grasses_total"}
# parts of those tables that are not read: irrigated land (not read in Tables 44 to 78 either) and farms by size
SKIPPED = {"Irrigated land": 4, "Grasses harvested from irrigated land": 4, "Farms with -": None}
NURSERY = (80, "nursery", "Nursery and Greenhouse Crops, Floriculture, and Sod")
ROW80 = {"Farms": "farms", "Cuerdas": "cuerdas", "Sales (dollars)": "sales"}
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


def grouped(text):
    """{key: (table, heading, measures, {measure: {year: nine cells}})} for the items of Tables 62, 79 and 81."""
    lines = text.replace("\r\n", "\n").split("\n")
    out = {}
    for n, (_, unit, title, items) in GROUPED.items():
        i = next((k for k, l in enumerate(lines) if (m := TITLE.match(l)) and int(m.group(1)) == n), None)
        if i is None or TITLE.match(lines[i]).group(2) != title or not TITLE.match(lines[i]).group(3):
            raise SystemExit(f"Table {n} is not {title!r} for 2022 and 2018: the volume changed")
        j, seen = i + 1, set()
        while j < len(lines) and not lines[j].startswith("Table "):
            if not lines[j].startswith("Puerto Rico ..."):
                j += 1
                continue
            h, head = j - 2, []
            while not lines[h].startswith("---"):
                head.append(lines[h])
                h -= 1
            names = [" ".join(c.split()) for c in head[-1].split(":")[1:]]
            rows = []
            while lines[j].strip() and not lines[j].startswith("---"):
                g, _, v = lines[j].partition(":")
                if v.strip():
                    rows.append((g.rstrip(" ."), v.split()))
                j += 1
            if len(rows) != 9 or rows[0][0] != "Puerto Rico" or any(not r[0].startswith(f"Region {k} - ") for k, r in enumerate(rows[1:], 1)):
                raise SystemExit(f"Table {n}: a block is not the island and eight regions")
            if names == ["Farms with -"]:
                continue
            at = 0
            for name in names:
                if name in SKIPPED:
                    at += SKIPPED[name]
                    continue
                if name not in items:
                    raise SystemExit(f"Table {n} has an item the build does not know: {name!r}")
                key, measures = items[name]
                if "quantity" in measures and unit not in " ".join(head).lower():
                    raise SystemExit(f"Table {n} does not give its quantity in {unit}")
                out[key] = (n, name, measures, {m: {str(y): [r[1][at + 2 * a + b] for r in rows] for b, y in enumerate(YEARS)} for a, m in enumerate(measures)})
                seen.add(name)
                at += 2 * len(measures)
            if any(len(r[1]) != at for r in rows):
                raise SystemExit(f"Table {n}: {at} figures were expected in each row of a block")
        if seen != set(items):
            raise SystemExit(f"Table {n}: items not found: {sorted(set(items) - seen)}")
    return out


def nursery(text):
    """[(key, heading, {measure: {year: nine cells}})] for the items of Table 80, in the table's order. Each item has farms, cuerdas and sales in dollars."""
    lines = text.replace("\r\n", "\n").split("\n")
    n, _, title = NURSERY
    i = next((k for k, l in enumerate(lines) if (m := TITLE.match(l)) and int(m.group(1)) == n), None)
    if i is None or TITLE.match(lines[i]).group(2) != title:
        raise SystemExit(f"Table {n} is not {title!r}: the volume changed")
    top, low = lines[i + 3], lines[i + 4]   # the two lines of the column heads: "Region 1 -" on the upper, "Puerto Rico" on the lower
    order = [low.find("Puerto Rico")] + [top.find(f"Region {k} -") for k in range(1, 9)]
    if min(order) < 0 or order != sorted(order):
        raise SystemExit(f"Table {n}: the columns are not the island and then Regions 1 to 8")
    out, item, measure = [], None, None
    for l in lines[i + 6:]:
        if l.startswith("Table "):
            break
        a = re.match(r"^(\S.*?):\s*:\s*$", l)
        b = re.match(r"^\s+(\S.*?) \.+(2022):(.*)$", l)
        c = re.match(r"^\s+(2018):(.*)$", l)
        if a:
            item, measure = {}, None
            out.append((a.group(1), item))
        elif b or c:
            if b:
                if item is None or b.group(1) not in ROW80:
                    raise SystemExit(f"Table {n} has a row the build does not know: {l.strip()[:60]!r}")
                measure = ROW80[b.group(1)]
            year, cells = (b or c).group(2 if b else 1), (b or c).group(3 if b else 2).split()
            if measure is None or len(cells) != 9 or year in item.setdefault(measure, {}):
                raise SystemExit(f"Table {n}: a row is not nine figures for one year: {l.strip()[:60]!r}")
            item[measure][year] = cells
        elif l.strip() and not l.startswith("---"):
            raise SystemExit(f"Table {n} has a line the build does not know: {l.strip()[:60]!r}")
    if not out or any(set(v) != set(FMS) or any(set(y) != {"2022", "2018"} for y in v.values()) for _, v in out):
        raise SystemExit(f"Table {n}: every item should give farms, cuerdas and sales for 2022 and 2018")
    key = lambda name: "nursery_" + re.sub(r"_+", "_", re.sub(r"[^a-z]+", "_", re.sub(r"\(.*?\)", "", name.lower()))).strip("_")
    keys = [key(name) for name, _ in out]
    if len(set(keys)) != len(keys):
        raise SystemExit(f"Table {n}: two items would share a key")
    return [(k, name, v) for k, (name, v) in zip(keys, out)]


def compute(refresh=False, offline=False):
    text = ag.get(refresh, offline)
    names, ids = hs.municipalities()
    code = dict(zip(names, ids))
    members = regions(text, names)
    T = tables(text)
    region_names = T[44][0][1:]
    values, flags, crops, unchecked = {}, {}, [], 0
    todo = []   # (table, key, crop record, {measure: {year: nine cells as printed}})
    for n, (key, name, unit, pos) in CROPS.items():
        _, rows, both = T[n]
        years = YEARS if both else (2022,)
        todo.append((n, key, {"key": key, "name": name, "table": n, "group": "crops", "measures": list(MEASURES), "quantity_unit": unit, "quantity_unit_long": UNITS[unit], "years": sorted(years)},
                     {m: {str(y): [r[p * len(years) + k] for r in rows] for k, y in enumerate(years)} for m, p in zip(MEASURES, pos)}))
    for key, (n, name, measures, by) in grouped(text).items():
        group, unit = GROUPED[n][0], GROUPED[n][1] if "quantity" in measures else None
        todo.append((n, key, {"key": key, "name": GROUPED[n][2] + ", total" if n == 62 else name, "table": n, "group": group, "measures": list(measures), **({"total": True} if key in TOTALS else {}),
                              "quantity_unit": unit, "quantity_unit_long": UNITS[unit] if unit else None, "years": sorted(YEARS)}, by))
    for key, name, by in nursery(text):
        todo.append((NURSERY[0], key, {"key": key, "name": name, "table": NURSERY[0], "group": NURSERY[1], "measures": list(FMS), "quantity_unit": None, "quantity_unit_long": None,
                                       "sales_unit": "dollars", "years": sorted(YEARS)}, by))
    todo.sort(key=lambda x: x[0])   # stable: the order of the census tables, and of the items inside each
    for n, key, record, by in todo:
        crops.append(record)
        values[key] = {}
        for measure in record["measures"]:
            values[key][measure] = {}
            for y in sorted(by[measure], reverse=True):
                y = int(y)
                col = [cell(c) for c in by[measure][str(y)]]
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
    return {"source": "USDA NASS, 2022 Census of Agriculture, Puerto Rico Island and Regional Data (Volume 1, Part 52), Tables 44 to 81",
            "source_id": "usda_agcensus_pr", "url": ag.PAGE, "license": "US federal government work, public domain (17 U.S.C. 105)",
            "geography": "Puerto Rico and its eight agricultural regions. The census does not publish the cuerdas or the harvest of each crop by municipio.",
            "years": sorted(YEARS), "ids": IDS, "measures": list(MEASURES) + ["sales"],
            "measure_names": {"farms": "Farms that grow the crop", "cuerdas": "Cuerdas in the crop", "quantity": "Quantity harvested", "sales": "Sales, in dollars"},
            "groups": {"crops": "One crop in each census table (Tables 44 to 78)", "fruits": "Fruits and coconuts together (Table 62)", "vegetables": "Selected vegetables or melons (Table 79)",
                       "nursery": "Nursery and greenhouse crops, floriculture and sod (Table 80)", "grasses": "Grasses (Table 81)"},
            "area_unit": "cuerdas (one cuerda is 0.9712 acre)",
            "symbols": {"D": "Withheld by USDA to avoid disclosing data for individual farms. No value, not zero.", "NA": "Not available. No value, not zero.",
                        "Z": "Less than half of the unit shown. Kept as 0."},
            "regions": regs, "crops": crops, "values": values, "flags": flags,
            "notes": {"rule": "A regional figure is the region's. It is not divided among the municipios of the region and is not the figure of any of them.",
                      "withheld_cells": withheld, "totals_not_checked": unchecked,
                      "totals": "An item marked total is the total of its census table. It is not added up from the items listed with it, which can add up to less or more than the total.",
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
            third = c["measures"][2] if len(c["measures"]) > 2 else None
            print(f"Table {c['table']}  {c['name'][:44]:44} farms {v['farms']['2022'][0]}  cuerdas {v['cuerdas']['2022'][0]}" + (f"  {c['quantity_unit'] or 'dollars'} {v[third]['2022'][0]}" if third else ""))
        raise SystemExit(0)
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
