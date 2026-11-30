"""Agriculture for the PR Data Observatory: farms, land in farms, sales, what farms sell and who runs them, for the 78 municipalities and Puerto Rico, from
the one table of the 2022 Census of Agriculture that is published by municipio (Table 88, "Municipio Summary Highlights").

    python agriculture.py             # build site/data/agriculture_series.json (downloads only what is missing from cache/agriculture/)
    python agriculture.py --refresh   # download again
    python agriculture.py --check     # rebuild from the cache and exit 1 when the published file is not what the cache gives (no network, nothing written)
    python agriculture.py --rows      # list every row of the table as the parser reads it (for adding a variable)

Source, no key:
  USDA National Agricultural Statistics Service, 2022 Census of Agriculture, Puerto Rico Island and Regional Data, Volume 1, Geographic Area Series, Part 52
  (AC-22-A-52, issued July 2024): the text edition of the whole volume,
  https://www.nass.usda.gov/sites/default/files/publications/agcensus/2022/Full_Report/Outlying_Areas/Puerto_Rico/CenV1PR.txt
  US federal government work, public domain (17 U.S.C. 105).

What the table is. Eight pages of fixed-width text: the first has Puerto Rico and nine municipios, the others ten municipios each. A row is a label of 60
characters, a colon and one value for each column; the last column of a page wraps to the next line. A two-part item gives its second unit on a line of its
own ("Total cropland ... farms" and under it "cuerdas").

What a cell can hold. A number; "-" (zero); "(D)" (withheld by USDA so that no single farm can be identified: published here as no value, never as zero);
"(Z)" (less than half of the unit shown: published as 0).

Units. Land is in cuerdas, the unit of the census in Puerto Rico (1 cuerda is about 0.97 acre or 0.39 hectare). Money is in US dollars of 2022.

Only what Table 88 gives is published. Acreage and production of each crop are published by agricultural region, not by municipio, and are not read here.
"""

import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

import requests

import housing_series as hs

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache" / "agriculture"
OUT = hs.OUT / "agriculture_series.json"
URL = "https://www.nass.usda.gov/sites/default/files/publications/agcensus/2022/Full_Report/Outlying_Areas/Puerto_Rico/CenV1PR.txt"
PAGE = "https://www.nass.usda.gov/Publications/AgCensus/2022/Full_Report/Outlying_Areas/Puerto_Rico/"
UA = {"User-Agent": "Mozilla/5.0 (pr-data-observatory open-data build; Foundation for Puerto Rico)"}
YEAR = 2022
TITLE = "Table 88.  Municipio Summary Highlights:  2022"
UNITS = ("number", "cuerdas", "dollars", "farms")
G = "Economy · Agriculture"
log = hs.log

SOURCES = {"usda_agcensus_pr": {"name": "USDA NASS — 2022 Census of Agriculture, Puerto Rico Island and Regional Data (Volume 1, Part 52), Table 88", "url": PAGE,
                                "license": "US federal government work, public domain (17 U.S.C. 105)",
                                "note": "Farms, land in farms, sales, farms by product sold and principal operators for each municipio. USDA withholds a figure, shown as (D), when it could identify one farm."}}

WITHHELD = " USDA withholds a figure when it could identify a single farm; a municipio with a withheld figure shows no value, which is not zero."
FARM = "A farm, for this census, is a place from which $500 or more of agricultural products were produced and sold, or normally would have been sold, during 2022 (the definition of this census for Puerto Rico)."
# key, label, unit, decimals, type, the row of Table 88 (section | parent | label | unit), definition, extra fields
VARS = [
    ("ag_farms", "Farms", "", 0, "count", "FARMS AND LAND IN FARMS||Farms|number",
     "Farms in the municipio in 2022. " + FARM + " A farm and all its land are counted in one municipio: the one where the largest value of its products was raised, which is usually where most of its land is.", {}),
    ("ag_land", "Land in farms (cuerdas)", "cuerdas", 0, "count", "FARMS AND LAND IN FARMS||Land in farms|cuerdas",
     "All the land of the municipio's farms in 2022, in cuerdas (1 cuerda is about 0.97 acre or 0.39 hectare): cropland, pasture, woodland and the land under buildings and roads. Land a farm rents out is not counted.", {}),
    ("ag_avg_size", "Average size of farm (cuerdas)", "cuerdas", 1, "ratio", "FARMS AND LAND IN FARMS||Average size of farm|cuerdas",
     "Land in farms divided by the number of farms, as USDA publishes it, in cuerdas. A few very large farms raise the average: most farms are smaller than it.", {"noSum": True}),
    ("ag_small_farms", "Farms of less than 10 cuerdas", "", 0, "count", "FARMS AND LAND IN FARMS|Farms by size:|Less than 10 cuerdas|",
     "Farms with less than 10 cuerdas of land in 2022 (under about 9.7 acres).", {}),
    ("ag_large_farms", "Farms of 100 cuerdas or more", "", 0, "count", "FARMS AND LAND IN FARMS|Farms by size:|100 cuerdas or more|",
     "Farms with 100 cuerdas of land or more in 2022 (about 97 acres or more).", {}),
    ("ag_harvested", "Harvested cropland (cuerdas)", "cuerdas", 0, "count", "LAND IN FARMS ACCORDING TO USE||Harvested cropland|cuerdas",
     "Land from which a crop was harvested in 2022, in cuerdas, including land in fruit trees, coffee and plantains. Land used only for pasture is not counted.", {}),
    ("ag_pasture", "Cropland used only for pasture or grazing (cuerdas)", "cuerdas", 0, "count", "LAND IN FARMS ACCORDING TO USE||Cropland used only for pasture or grazing|cuerdas",
     "Cropland that was used only for pasture or grazing in 2022, in cuerdas. Other pastureland and rangeland is a separate line of the census and is not counted here.", {}),
    ("ag_sales", "Farm sales (market value of products sold)", "$", 0, "total$", "MARKET VALUE OF AGRICULTURAL PRODUCTS SOLD||Total sales|dollars",
     "The value of all agricultural products the municipio's farms sold in 2022, before taxes and production expenses, in dollars of 2022. It is sales, not profit or income.", {}),
    ("ag_sales_per_farm", "Farm sales per farm", "$", 0, "level$", "MARKET VALUE OF AGRICULTURAL PRODUCTS SOLD||Average per farm|dollars",
     "Sales divided by the number of farms, as USDA publishes it, in dollars of 2022. A few large farms raise the average: most farms sell less than it.", {"noSum": True}),
    ("ag_sales_crops", "Crop sales", "$", 0, "total$", "MARKET VALUE OF AGRICULTURAL PRODUCTS SOLD||Crops|dollars",
     "The value of the crops the municipio's farms sold in 2022, including nursery and greenhouse crops, in dollars of 2022.", {}),
    ("ag_sales_livestock", "Livestock, poultry and their products: sales", "$", 0, "total$", "MARKET VALUE OF AGRICULTURAL PRODUCTS SOLD||Livestock, poultry, and their products|dollars",
     "The value of the livestock, poultry, milk, eggs and other animal products the municipio's farms sold in 2022, in dollars of 2022.", {}),
    ("ag_farms_60k", "Farms with sales of $60,000 or more", "", 0, "count", "FARMS BY MARKET VALUE OF AGRICULTURAL PRODUCTS SOLD|Farms by value of sales:|$60,000 or more|",
     "Farms that sold $60,000 or more of agricultural products in 2022, the highest sales class of the table.", {}),
    ("ag_coffee_farms", "Farms that sold coffee", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Coffee|",
     "Farms that sold coffee in 2022. It counts farms, not cuerdas or pounds: USDA publishes the amount of coffee by agricultural region only.", {}),
    ("ag_plantain_farms", "Farms that sold plantains", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Plantains|",
     "Farms that sold plantains in 2022. It counts farms, not cuerdas or the amount harvested.", {}),
    ("ag_banana_farms", "Farms that sold bananas", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Bananas|",
     "Farms that sold bananas in 2022. It counts farms, not cuerdas or the amount harvested.", {}),
    ("ag_fruit_farms", "Farms that sold fruits or coconuts", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Fruits and coconuts|",
     "Farms that sold fruits or coconuts in 2022 (oranges, mangoes, avocados, papayas and the like). Plantains, bananas and pineapples are separate lines of the census.", {}),
    ("ag_vegetable_farms", "Farms that sold vegetables or melons", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Vegetables and melons, including hydroponic crops|",
     "Farms that sold vegetables or melons in 2022, including crops grown in water without soil (hydroponic).", {}),
    ("ag_root_farms", "Farms that sold root crops or tubers", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Root crops or tubers|",
     "Farms that sold root crops or tubers in 2022: yams, taniers, cassava, sweet potatoes and the like.", {}),
    ("ag_cattle_farms", "Farms that sold cattle or calves", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Cattle and calves|",
     "Farms that sold cattle or calves in 2022.", {}),
    ("ag_dairy_farms", "Farms that sold milk or other dairy products", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Milk and other dairy products from cows|",
     "Farms that sold milk or other dairy products from cows in 2022.", {}),
    ("ag_poultry_farms", "Farms that sold poultry or eggs", "", 0, "count", "FARMS WITH AGRICULTURAL PRODUCTS SOLD||Poultry and poultry products|",
     "Farms that sold poultry or poultry products, such as eggs, in 2022.", {}),
    ("ag_operator_age", "Average age of the principal farm operator (years)", "", 1, "ratio", "CHARACTERISTICS OF PRINCIPAL OPERATORS|Age group:|Average age|",
     "The average age of principal operators, as USDA publishes it. The principal operator is the person who has the final say in decisions about the farm; each farm has one.", {"noSum": True}),
    ("ag_operator_65", "Principal farm operators aged 65 or over", "", 0, "count", "CHARACTERISTICS OF PRINCIPAL OPERATORS|Age group:|65 years and over|",
     "Farms whose principal operator was 65 or older in 2022. The principal operator is the person who has the final say in decisions about the farm; each farm has one.", {}),
    ("ag_operator_female", "Principal farm operators who are women", "", 0, "count", "CHARACTERISTICS OF PRINCIPAL OPERATORS|Sex:|Female|",
     "Farms whose principal operator was a woman in 2022. Women who run a farm with someone else and are not its principal operator are not counted.", {}),
    ("ag_direct_sales", "Farms that sold food directly to consumers", "", 0, "count", "FARM CHARACTERISTICS|Food sold directly to -|Consumers|",
     "Farms that sold food directly to the people who eat it in 2022: at a farmers' market, a roadside stand, on the farm or by delivery.", {}),
]


def get(refresh=False, offline=False):
    """The text of the volume: the copy in the cache, downloaded when it is missing or when asked."""
    path = CACHE / "CenV1PR.txt"
    if path.exists() and not refresh:
        return path.read_bytes().decode("latin-1")
    if offline:
        raise SystemExit(f"{path} is missing: run python agriculture.py with a connection")
    r = requests.get(URL, headers=UA, timeout=180)
    r.raise_for_status()
    if TITLE.encode("latin-1") not in r.content:
        raise SystemExit("the file USDA returned has no Table 88: nothing was written")
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(r.content)
    log(f"downloaded {path.name}: {len(r.content) / 1e6:.1f} MB")
    return r.content.decode("latin-1")


def cell(s):
    """One cell of the table: a number, None for a figure USDA withholds, 0 for a dash or (Z)."""
    if s == "(D)":
        return None
    if s in ("-", "(Z)"):
        return 0
    return float(s.replace(",", "")) if "." in s else int(s.replace(",", ""))


def table(text):
    """Table 88 as (the columns in order, {row id: [a value for each column]}). A row id is "SECTION|parent|label|unit"."""
    lines = text.split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith(TITLE)]
    if len(starts) != 8:
        raise SystemExit(f"Table 88 has {len(starts)} pages, not the 8 this parser knows")
    cols, rows = [], {}
    for s in starts:
        i = s + 1
        while "Item" not in lines[i][:60]:
            i += 1
        head = lines[i][61:] + " " + (lines[i + 1] if ":" not in lines[i + 1] and not lines[i + 1].startswith("-") else "")
        names = [c.strip() for c in head.split(":") if c.strip()]
        base = len(cols)
        cols += names
        i += 2
        section = parent = prefix = last = ""
        indent_parent = -1
        while True:
            i += 1
            l = lines[i]
            if l.startswith("--continued") or l.startswith(TITLE) or (not l.strip() and lines[i - 1].startswith("----") and section):
                break
            if len(l) < 61 or l[60] != ":":
                continue
            lab, rest = l[:60], l[61:]
            vals = rest.split()
            if vals and ":" not in lines[i + 1][60:61]:
                vals += lines[i + 1].split()   # the last column wraps
            text_ = lab.rstrip()
            if not text_:
                continue
            if not vals:
                t = text_.strip()
                if t.isupper():
                    section = (section + " " + t) if prefix == "S" else t
                    prefix, parent, indent_parent = "S", "", -1
                elif t.endswith(":") or t.endswith("-"):
                    parent, indent_parent, prefix = t, len(text_) - len(text_.lstrip()), ""
                else:
                    prefix = t   # a label that runs over two lines
                continue
            m = re.match(r"^(\s*)(.*?)\s*\.{2,}\s*(\w+)?$", text_)
            unit_only = text_.strip() in UNITS
            if unit_only:
                label, unit = last, text_.strip()
            else:
                ind = len(m.group(1)) if m else len(text_) - len(text_.lstrip())
                label = (m.group(2) if m else text_.strip()).strip()
                unit = (m.group(3) or "") if m else ""
                if unit and unit not in UNITS:
                    label, unit = f"{label} {unit}", ""
                if prefix and prefix != "S":
                    label = f"{prefix} {label}"
                if indent_parent >= 0 and ind <= indent_parent:
                    parent, indent_parent = "", -1
                last = label
            prefix = ""
            if len(vals) != len(names):
                raise SystemExit(f"Table 88, line {i + 1}: {len(vals)} values for {len(names)} columns ({text_.strip()[:40]})")
            rid = f"{section}|{parent}|{label}|{unit}"
            row = rows.setdefault(rid, [None] * 0)
            if len(row) != base:
                raise SystemExit(f"Table 88: the row {rid!r} is missing on a page, or is there twice")
            row += [cell(v) for v in vals]
    return cols, rows


def norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if c.isalnum())


def compute(refresh=False, offline=False):
    names, ids = hs.municipalities()
    cols, rows = table(get(refresh, offline))
    if len(cols) != 79 or cols[0] != "Puerto Rico":
        raise SystemExit(f"Table 88 has {len(cols)} columns, not Puerto Rico and 78 municipios")
    at = {norm(c): j for j, c in enumerate(cols)}
    order = []
    for n in names:
        if norm(n) not in at:
            raise SystemExit(f"Table 88 has no column for {n}")
        order.append(at[norm(n)])
    order.append(0)   # Puerto Rico's own published figure, last
    vs, withheld = [], {}
    for key, label, unit, d, typ, rid, definition, extra in VARS:
        if rid not in rows:
            raise SystemExit(f"Table 88 has no row {rid!r} (python agriculture.py --rows lists them)")
        col = [rows[rid][j] for j in order]
        if col[-1] is None:
            raise SystemExit(f"{key}: Puerto Rico's own figure is withheld")
        n = sum(x is None for x in col[:-1])
        if n:
            withheld[key] = n
        vs.append({"key": key, "group": G, "label": label, "unit": unit, "d": d, "type": typ, "sources": ["usda_agcensus_pr"], "ref": "USDA NASS, 2022 Census of Agriculture, Puerto Rico, Table 88",
                   "definition": definition + (WITHHELD if n else ""), "family": "agriculture", "counted": False, "classes": "jenks", "noPerHU": True,
                   **({"noValue": "Withheld by USDA"} if n else {}), **({"noShare": True} if extra.get("noSum") else {}), "years": {str(YEAR): col}})
    farms = rows["FARMS AND LAND IN FARMS||Farms|number"]
    notes = {"table": "Table 88. Municipio Summary Highlights: 2022", "rows_in_table": len(rows), "variables": len(vs), "municipios": len(ids), "farms": farms[0],
             "farms_in_the_78_municipios": sum(farms[1:]), "withheld_cells": withheld,
             "note": "Puerto Rico's value is the figure USDA publishes for Puerto Rico, not a sum of the municipios, so it also holds what a municipio's figure withholds. Land is in cuerdas (1 cuerda is about 0.97 acre). A farm and all its land are counted in one municipio: the one where the largest value of its products was raised, which is usually where most of its land is."}
    return {"as_of": str(YEAR), "years": [YEAR], "geo": {"ids": ids + ["72"], "names": names + ["Puerto Rico"]}, "vars": vs, "sources": SOURCES, "notes": notes}


def build(refresh=False, check=False):
    d = compute(refresh, offline=check)
    if check:
        old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else None
        same = old is not None and {**old, "built": None} == {**json.loads(json.dumps(d, ensure_ascii=False)), "built": None}
        print(f"{OUT.name} {'matches the cache' if same else 'is not what the cache gives: run python agriculture.py'}")
        return 0 if same else 1
    OUT.write_text(json.dumps({"built": date.today().isoformat(), **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"wrote {OUT.name}: {len(d['vars'])} variables, {OUT.stat().st_size / 1024:.1f} KB; {d['notes']['farms']:,} farms; withheld cells {d['notes']['withheld_cells']}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--rows" in sys.argv:
        c, r = table(get())
        print(len(c), "columns:", ", ".join(c[:6]), "...")
        for k, v in r.items():
            print(f"{k}   {v[0]}   withheld in {sum(x is None for x in v)}")
        raise SystemExit(0)
    raise SystemExit(build("--refresh" in sys.argv, "--check" in sys.argv))
