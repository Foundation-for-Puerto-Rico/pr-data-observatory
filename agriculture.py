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

Earlier censuses. Twelve of the figures (farms, land, size of farm, cropland, pasture, sales) also have 2012 and 2007, read from the municipio tables of
the 2012 volume (Tables 22, 23, 30 and 36, each "2012 and 2007"), a PDF read with pdftotext -table (xpdf or Poppler, as economy_series.py needs):
  https://www.nass.usda.gov/sites/default/files/AgCensus/archive/files/2012-Puerto-Rico-prv1-1.pdf
The 2018 census has no municipio figures: after a low response USDA published it by agricultural region only (its text, "Data comparability"), so the
series is 2007, 2012, 2022. The farm definition ($500 of products) is the same in the three. Dollars are those of each census year. The average size of
farm is not in the 2012 municipio tables and is worked out here (land divided by farms). The other thirteen figures (farms by product sold, operators,
direct sales) have 2022 only: the 2012 tables that hold them count different things or are laid out as Table 88 is not.
"""

import json
import re
import subprocess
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
URL12 = "https://www.nass.usda.gov/sites/default/files/AgCensus/archive/files/2012-Puerto-Rico-prv1-1.pdf"
PAGE12 = "https://www.nass.usda.gov/AgCensus/archive/census_parts/2012-puerto-rico/index.html"
OLD_YEARS = (2012, 2007)   # the two columns of each item in the 2012 volume, in this order
TITLE = "Table 88.  Municipio Summary Highlights:  2022"
UNITS = ("number", "cuerdas", "dollars", "farms")
G = "Economy · Agriculture"
log = hs.log

SOURCES = {"usda_agcensus_pr": {"name": "USDA NASS — 2022 Census of Agriculture, Puerto Rico Island and Regional Data (Volume 1, Part 52), Table 88", "url": PAGE,
                                "license": "US federal government work, public domain (17 U.S.C. 105)",
                                "note": "Farms, land in farms, sales, farms by product sold and principal operators for each municipio. USDA withholds a figure, shown as (D), when it could identify one farm."},
           "usda_agcensus_pr_2012": {"name": "USDA NASS — 2012 Census of Agriculture, Puerto Rico Island and Municipio Data (Volume 1, Part 52), Tables 22, 23, 30 and 36", "url": PAGE12,
                                     "license": "US federal government work, public domain (17 U.S.C. 105)",
                                     "note": "The 2012 and 2007 figures of farms, land in farms, size of farm, cropland, pasture and sales for each municipio. The 2018 census was not published by municipio."}}

WITHHELD = " USDA withholds a figure when it could identify a single farm; a municipio with a withheld figure shows no value, which is not zero."
PER_FARM = ("ag_operator_age", "ag_avg_size", "ag_sales_per_farm")   # averages over farms: a municipio with no farms has none (USDA prints a dash), which is not zero
NO_FARMS = " A municipio with no farms has no value, which is not zero."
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


# The twelve figures the 2012 volume also has: (table, column set, index of the 2012 column; the 2007 column is the next). Several are added up
# (100 cuerdas or more is three size classes); "avg" is worked out, land divided by farms.
OLD = {"ag_farms": [("22", 0, 0)], "ag_land": [("22", 0, 2)], "ag_avg_size": "avg", "ag_small_farms": [("23", 0, 4)], "ag_large_farms": [("23", 1, 8), ("23", 2, 0), ("23", 2, 4)], "ag_harvested": [("22", 0, 6)], "ag_pasture": [("22", 0, 10)], "ag_sales": [("36", 0, 2)], "ag_sales_per_farm": [("36", 0, 4)], "ag_sales_crops": [("36", 0, 6)], "ag_sales_livestock": [("36", 2, 6)], "ag_farms_60k": [("30", 0, 4)]}
OLD_HEAD = {("22", 0): "Used only for pasture or grazing", ("23", 0): "10 to 19 cuerdas", ("23", 1): "20 to 49 cuerdas", ("23", 2): "175 to 259 cuerdas", ("30", 0): "Total", ("36", 0): "Pineapples", ("36", 2): "Cattle and calves"}
ROW12 = re.compile(r"^\s{0,3}([A-Z][A-Za-z\u00c0-\u00ff .]*?)\s*\.{3,}\s*(.*)$")


def get12(refresh=False, offline=False):
    """The 2012 volume as text, a page after the other (pdftotext -table keeps each row of a table on one line). The text is kept in the cache beside the PDF."""
    pdf, txt = CACHE / "prv1_2012.pdf", CACHE / "prv1_2012.table.txt"
    if txt.exists() and not refresh:
        return txt.read_bytes().decode("latin-1")
    if offline:
        raise SystemExit(f"{txt} is missing: run python agriculture.py with a connection")
    if not pdf.exists() or refresh:
        r = requests.get(URL12, headers=UA, timeout=600)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF"):
            raise SystemExit("the file USDA returned for the 2012 volume is not a PDF: nothing was written")
        CACHE.mkdir(parents=True, exist_ok=True)
        pdf.write_bytes(r.content)
        log(f"downloaded {pdf.name}: {len(r.content) / 1e6:.1f} MB")
    try:
        out = subprocess.run(["pdftotext", "-table", "-enc", "Latin1", str(pdf), "-"], capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(f"pdftotext is needed to read the 2012 volume (xpdf or Poppler): {e}")
    txt.write_bytes(out)
    return out.decode("latin-1")


def tables12(text):
    """The municipio tables of the 2012 volume as {(table, column set): {"head": text of the header, "rows": {place: [cells]}}}. A table runs over several
    pages, each with all 79 places and another set of columns: a set starts on the page whose first row is Puerto Rico."""
    out, count = {}, {}
    for page in text.split("\f"):
        m = re.search(r"^\s*Table (\d+)\.", page, re.M)
        if not m or m.group(1) not in ("22", "23", "30", "36"):
            continue
        t, lines = m.group(1), [l for l in page.split("\n") if l.strip()]
        rows = [(norm(r.group(1)), r.group(2).split()) for r in map(ROW12.match, lines) if r]
        if not rows:
            continue
        if rows[0][0] == "puertorico":
            count[t] = count.get(t, -1) + 1
            head = []
            for l in lines:
                if ROW12.match(l):
                    break
                head.append(l)
            out[(t, count[t])] = {"head": " ".join(" ".join(head).split()), "rows": {}}
        if t not in count:
            raise SystemExit(f"2012 volume, Table {t}: a page of rows comes before the page that starts with Puerto Rico")
        cur = out[(t, count[t])]["rows"]
        for name, cells in rows:
            if name in cur:
                raise SystemExit(f"2012 volume, Table {t}: {name} is there twice in one set of columns")
            cur[name] = [cell(c) for c in cells]
    return out


def old_years(names):
    """{key: {2012: column, 2007: column}} for the twelve figures, in the order of `names` and Puerto Rico last, with every check that the text was read right."""
    def column(text):
        T = tables12(text)
        want = [norm(n) for n in names] + ["puertorico"]
        for (t, k), word in OLD_HEAD.items():
            if (t, k) not in T or word not in T[(t, k)]["head"]:
                raise SystemExit(f"2012 volume, Table {t}, column set {k + 1}: the header no longer names {word!r}")
            rows = T[(t, k)]["rows"]
            if len(rows) != 79 or any(n not in rows for n in want) or len({len(c) for c in rows.values()}) != 1:
                raise SystemExit(f"2012 volume, Table {t}, column set {k + 1}: not one row of the same length for Puerto Rico and each of the 78 municipios")
        return lambda t, k, j: [T[(t, k)]["rows"][n][j] for n in want]
    return column


def old_series(names, refresh=False, offline=False):
    col = old_years(names)(get12(refresh, offline))
    out = {}
    for key, spec in OLD.items():
        if spec == "avg":
            continue
        out[key] = {}
        for d, year in enumerate(OLD_YEARS):
            parts = [col(t, k, j + d) for t, k, j in spec]
            vals = [None if any(p[i] is None for p in parts) else sum(p[i] for p in parts) for i in range(len(parts[0]))]
            if vals[-1] is None:
                raise SystemExit(f"{key} {year}: Puerto Rico's own figure is withheld")
            shown = [v for v in vals[:-1] if v is not None]
            if key != "ag_sales_per_farm" and (sum(shown) > vals[-1] * 1.002 + 40 or (len(shown) == 78 and abs(sum(shown) - vals[-1]) > vals[-1] * 0.002 + 40)):
                raise SystemExit(f"{key} {year}: the municipios add up to {sum(shown):,} and Puerto Rico is {vals[-1]:,}: the table was not read right")
            out[key][year] = vals
    for year in OLD_YEARS:   # the same total is printed in several tables: they must agree
        f, f36 = out["ag_farms"][year], col("36", 0, OLD_YEARS.index(year))
        if f != f36 or f != col("23", 0, OLD_YEARS.index(year)) or f != col("30", 0, OLD_YEARS.index(year)):
            raise SystemExit(f"{year}: the number of farms differs between Tables 22, 23, 30 and 36 of the 2012 volume")
    out["ag_avg_size"] = {y: [None if l is None else round(l / f, 1) if f else 0 for f, l in zip(out["ag_farms"][y], out["ag_land"][y])] for y in OLD_YEARS}
    return out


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


def without_farms(key, year, col, farms):
    """The column of an average with no value where the municipio has no farms that year; any other column as it is. farms: {year: column of ag_farms}."""
    return [None if f == 0 else x for x, f in zip(col, farms[year])] if key in PER_FARM else col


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
    old = old_series(names, refresh, offline)
    vs, withheld, no_farms = [], {}, {}
    farms_by_year = {**{str(y): c for y, c in old["ag_farms"].items()}, str(YEAR): [rows["FARMS AND LAND IN FARMS||Farms|number"][j] for j in order]}
    for key, label, unit, d, typ, rid, definition, extra in VARS:
        if rid not in rows:
            raise SystemExit(f"Table 88 has no row {rid!r} (python agriculture.py --rows lists them)")
        col = [rows[rid][j] for j in order]
        if col[-1] is None:
            raise SystemExit(f"{key}: Puerto Rico's own figure is withheld")
        years = {**{str(y): c for y, c in sorted(old.get(key, {}).items())}, str(YEAR): col}
        years = {y: without_farms(key, y, c, farms_by_year) for y, c in years.items()}
        empty = sum(f == 0 for y in years for f in farms_by_year[y][:-1]) if key in PER_FARM else 0   # no farms, so no average
        n = sum(x is None for c in years.values() for x in c[:-1]) - empty
        if n:
            withheld[key] = n
        if empty:
            no_farms[key] = empty
        if key in old:
            definition = definition.replace("in dollars of 2022", "in dollars of the census year (not adjusted for inflation)").replace(" in 2022", " in the census year").replace(" during 2022", " during the census year") \
                + (" The 2012 and 2007 figures are worked out here, land in farms divided by farms; the 2022 figure is the one USDA publishes." if OLD[key] == "avg" else "") \
                + " Census years: 2007, 2012 and 2022. The 2018 census was not published by municipio."
        vs.append({"key": key, "group": G, "label": label, "unit": unit, "d": d, "type": typ, "sources": ["usda_agcensus_pr"] + (["usda_agcensus_pr_2012"] if key in old else []),
                   "ref": "USDA NASS, 2022 Census of Agriculture, Puerto Rico, Table 88" + ("; 2012 Census of Agriculture, Puerto Rico, Tables 22, 23, 30 and 36 (2012 and 2007)" if key in old else ""),
                   "definition": definition + (WITHHELD if n else "") + (NO_FARMS if empty else ""), "family": "agriculture", "counted": False, "classes": "jenks", "noPerHU": True,
                   **({"noValue": "Withheld by USDA, or no farms" if n and empty else "Withheld by USDA" if n else "No farms"} if n or empty else {}), **({"noShare": True} if extra.get("noSum") else {}),
                   **({} if key in old else {"static": True, "time": {"type": "snapshot", "asOf": str(YEAR)}}), "years": years})
    farms = rows["FARMS AND LAND IN FARMS||Farms|number"]
    notes = {"table": "Table 88. Municipio Summary Highlights: 2022", "earlier_years": {"years": sorted(OLD_YEARS), "variables": sorted(old), "from": "2012 Census of Agriculture, Puerto Rico, Tables 22, 23, 30 and 36",
                                                                                         "not_2018": "The 2018 census was published by agricultural region only, not by municipio."}, "rows_in_table": len(rows), "variables": len(vs), "municipios": len(ids), "farms": farms[0],
             "farms_in_the_78_municipios": sum(farms[1:]), "withheld_cells": withheld, "no_farms_cells": no_farms,
             "note": "Puerto Rico's value is the figure USDA publishes for Puerto Rico, not a sum of the municipios, so it also holds what a municipio's figure withholds. Land is in cuerdas (1 cuerda is about 0.97 acre). A farm and all its land are counted in one municipio: the one where the largest value of its products was raised, which is usually where most of its land is."}
    return {"as_of": str(YEAR), "years": sorted(OLD_YEARS) + [YEAR], "geo": {"ids": ids + ["72"], "names": names + ["Puerto Rico"]}, "vars": vs, "sources": SOURCES, "notes": notes}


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
