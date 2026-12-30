# Agriculture: the 2022 Census of Agriculture by municipio

Added 25 November 2026. The observatory had no agriculture data. This is its first: **25 datasets for the 78 municipalities and Puerto Rico**, in one 23 KB
file, `site/data/agriculture_series.json`, built by `agriculture.py`. They are in the topic **Economy › Agriculture**, in the list of datasets of Tools ›
Analysis (group "Economy · Agriculture"), in the Data page and in the data dictionary.

## The source

USDA National Agricultural Statistics Service, *2022 Census of Agriculture, Puerto Rico Island and Regional Data* (Volume 1, Geographic Area Series, Part 52,
AC-22-A-52), issued July 2024:
<https://www.nass.usda.gov/Publications/AgCensus/2022/Full_Report/Outlying_Areas/Puerto_Rico/>.
It is a US federal government work, in the public domain (17 U.S.C. 105). No key is needed. The census is taken every five years.

The build reads the text edition of the whole volume (3 MB) and takes **Table 88, "Municipio Summary Highlights: 2022"**, the only table of the census
that is published by municipio. Tables 20 to 81 give each crop's land and production by agricultural region, not by municipio. Since 14 December 2026
Tables 44 to 81 are read into a file of their own, by region (see "Crops by agricultural region" below).

## What is published

| Group | Datasets |
|---|---|
| Farms and land | Farms; land in farms; average size of farm; farms of less than 10 cuerdas; farms of 100 cuerdas or more; harvested cropland; cropland used only for pasture |
| Sales | Farm sales; sales per farm; crop sales; livestock, poultry and their products; farms with sales of $60,000 or more |
| What farms sell (number of farms) | Coffee; plantains; bananas; fruits or coconuts; vegetables or melons; root crops or tubers; cattle or calves; milk or other dairy products; poultry or eggs |
| Who runs the farms | Average age of the principal operator; principal operators aged 65 or over; principal operators who are women |
| Marketing | Farms that sold food directly to consumers |

Puerto Rico in 2022: 7,602 farms, 494,481 cuerdas in farms, $703.3 million in sales, average age of principal operators 60.3.

Table 88 has 61 rows. The other 36 (the middle size and sales classes, total cropland, other pastureland, six more products, years on the farm, internet
access, sales to retail markets) can be added with one line each in `VARS`; `python agriculture.py --rows` lists every row as the parser names it.

## Census years: 2007, 2012 and 2022 (added 30 November 2026)

Twelve of the 25 datasets have three census years: **farms, land in farms, average size of farm, farms of less than 10 cuerdas, farms of 100 cuerdas or
more, harvested cropland, cropland used only for pasture, farm sales, sales per farm, crop sales, livestock sales, and farms with sales of $60,000 or
more**. Puerto Rico had 15,745 farms in 2007, 13,159 in 2012 and 7,602 in 2022.

- **Where 2012 and 2007 come from.** The 2012 volume (*Puerto Rico Island and Municipio Data*, AC-12-A-52), whose municipio tables print 2012 and 2007
  side by side: Tables 22 (land use), 23 (size of farm), 30 (value of sales) and 36 (market value of products sold). It is a PDF (24 MB):
  <https://www.nass.usda.gov/sites/default/files/AgCensus/archive/files/2012-Puerto-Rico-prv1-1.pdf>. The build reads it with `pdftotext -table`
  (xpdf or Poppler, which `economy_series.py` already needs) and keeps the text in `cache/agriculture/prv1_2012.table.txt`.
- **There is no 2018.** After a low response to the 2018 census, taken after Hurricane María, USDA published it by agricultural region only ("Data
  comparability" in that volume). The gap between 2012 and 2022 is ten years, and the fall in farms across it is not a steady trend.
- **The same farm.** The three censuses count a place with $500 or more of agricultural products as a farm.
- **Dollars are those of each census year**, not adjusted for inflation. The map's "real dollars" switch applies as for any dataset in dollars.
- **Average size of farm** is not in the 2012 municipio tables: for 2012 and 2007 it is land in farms divided by farms, worked out here. The 2022 figure is USDA's.
- **100 cuerdas or more** is three size classes of Table 23 added up (100 to 174, 175 to 259, 260 or more).
- **Per resident.** The observatory's population starts in 2010, so a 2007 figure seen per resident is divided by the 2010 population.
- **The other thirteen datasets have 2022 only** (farms by product sold, principal operators, direct sales). The 2012 volume counts farms that *harvested*
  a crop, not farms that *sold* it, and lays out operators in another form; they were not matched. In the file each says it is one-year (`static`, `time`).
- **Checks that stop the build:** each column set of a table must still name its header, have one row of the same length for Puerto Rico and each of the
  78 municipios, add up to Puerto Rico's figure where nothing is withheld (and never exceed it), and give the same number of farms in the four tables.

On the map the time slider offers 2007, 2012 and 2022 for these twelve, and a dataset is drawn only at a year it has (`docs/workspace.md`).

## Ready-made views

Two, shown after Economy's own: **Farms and farm sales** (shading: farms per km²; circles: sales) and **Coffee and plantain farms** (both shaded, so the map
shows the two-dataset grid: farms that sold coffee and farms that sold plantains, each as a share of the municipio's farms (decision 132, step 3); circles until decision 132, step 2, 2026-12-10). With them Economy and its sub-topics have six views, so the cap for a topic with its sub-topics is six since
30 November 2026 (`tests/test_catalog.py`); one topic or sub-topic still has at most four (`catalog.py`).

## Rules a reader must know

- **Land is in cuerdas**, the unit of the census in Puerto Rico. One cuerda is about 0.97 acre or 0.39 hectare.
- **A withheld figure is not zero.** USDA prints `(D)` where a figure could identify a single farm. The file leaves that cell empty, the dataset says
  "Withheld by USDA" for the place, and the map draws it as a place with no value. Eight of the 25 datasets have withheld cells (2 to 10 municipios each),
  all of them land or sales figures. A dash in the table is a true zero.
- **Puerto Rico's value is USDA's own figure**, not a sum of the municipios, so it includes what a municipio's figure withholds.
- **A farm is counted in one municipio**: the one where the largest value of its products was raised, which is usually where most of its land is.
- **"Farms that sold coffee" counts farms**, not land or pounds. A farm that sells several products is counted under each.
- **A farm**, in this census, is a place from which $500 or more of agricultural products were produced and sold, or normally would have been sold, in 2022.
- **Sales are not income.** They are the value of products sold, before expenses.
- **Averages** (farm size, sales per farm, operator age) are published as USDA gives them and are not added up or offered as shares.

## Build and checks

```
python agriculture.py             # build the file (downloads the volume only when cache/agriculture/ has none)
python agriculture.py --refresh   # download again
python agriculture.py --check     # no network: does the file match the cache? exit 1 when it does not
python agriculture.py --rows      # every row of Table 88 as the parser reads it
```

`build.py` runs it after `nonprofits.py`. The parser stops the build when the table does not have eight pages, when a row has a different number of values
than the page has columns, when a row is missing from a page, when a municipio has no column, or when a variable's row is not found. `tests/test_agriculture.py`
checks the parser on a small table in USDA's layout and checks the published file: 79 columns, counts that add up to Puerto Rico's figure, withheld cells
left empty and named, and the registrations (contract record, source, topic, Spanish labels, dictionary entries).

## Where things are

| What | Where |
|---|---|
| Build, cache and checks | `agriculture.py` (writes `site/data/agriculture_series.json`; cache in `cache/agriculture/`) |
| On the map | `site/js/core/datasets.js` (`A.snapshotFile`, dictionary prefix `agriculture.`) |
| Topic and its two ready-made views | `dictionary_src/domains.json` (`economy.agriculture`) |
| Dictionary | `dictionary_src/entries/agriculture.json` (25 entries), `sources.json` (`usda_agcensus_pr`), `datasets.json` (`agriculture_series`), `groups.json` |
| Spanish | `i18n_src/es/labels_economy.json`; the topic's name and description carry their Spanish in `domains.json` |
| Tests | `tests/test_agriculture.py` |

## Crops by agricultural region (added 14 December 2026)

`site/data/ag_regions.json`, built by `ag_regions.py` from the same volume.

The census publishes each crop for Puerto Rico and for **eight agricultural regions**, never for a municipio. The file keeps them that way: for the island
and each region, the farms that grow each of **34 crops**, the cuerdas in the crop and the quantity harvested, for the census years **2022 and 2018**
(Tables 44 to 78; rambutan has 2022 only).

| Region | Municipios |
|---|---|
| Region 1 - Utuado | 4: Adjuntas, Ciales, Jayuya, Utuado |
| Region 2 - Arecibo | 12 |
| Region 3 - Mayagüez | 7 |
| Region 4 - Ponce | 7 |
| Region 5 - Caguas | 29, from Bayamón and San Juan to Vieques and Culebra |
| Region 6 - Naranjito | 7 |
| Region 7 - Lares | 4: Lares, Las Marías, Maricao, San Sebastián |
| Region 8 - San Germán | 8 |

Puerto Rico in 2022: coffee on 2,983 farms and 18,961 cuerdas, 53,940 hundredweight harvested (21,490 in 2018); plantains on 2,741 farms and 15,874 cuerdas.
Region 1 - Utuado has 7,130 of the coffee cuerdas and Region 7 - Lares 6,553.

**The rules.**

- A regional figure is the region's. It is never divided among the municipios of the region and never shown as the figure of one of them. The file lists
  each region's municipios only so that a page can say which region a municipio is in. No value in the file is for a municipio
  (`tests/test_ag_regions.py` checks that every row has nine values: the island and eight regions).
- `(D)`, a figure USDA withholds, and `(NA)`, not available, are `null`, never zero; `flags` names each one (463 withheld, 24 not available). A dash is
  the census's zero and is kept as 0. `(Z)`, less than half a unit, is kept as 0 and flagged (14 figures).
- Nothing is estimated. A withheld figure is not worked out from the island's total.
- The quantity harvested is in the unit of each table: hundredweight, tons, thousands of fruit or hundreds of fruit. `crops` names the unit of each crop.
- 2018 was the first census after Hurricane María (September 2017).

The build stops when a table is not the one expected, when a region is missing, or when the regions of a row with nothing withheld do not add up to
Puerto Rico's figure (within rounding).

**Where it is.** The page "Crops by agricultural region" of the Knowledge Area (`site/crops-by-region.html`, since 2026-12-21), the Data page and the data
dictionary ("Crops by agricultural region"). The page has a table for each crop, with a row for Puerto Rico and one for each region, and the
list of each region's municipios. A withheld figure reads "withheld" and one that is not available reads "not available"; neither is ever a zero.
`docs/analysis/crops-by-region-2026-12/make_page.py` writes the page and its Spanish from the file, and stops if a figure has no value and no flag.
Since 2026-12-28 it also has charts (`site/js/crops_page.js`, on the shared chart module): the change in cuerdas of each crop from 2018 to 2022 in
Puerto Rico, and, for each crop, the eight regions in both censuses by cuerdas, farms, or harvest or sales. They are bars, not lines, because two
censuses are not a trend. A withheld figure has no bar and the line under the chart names it. The charts read `ag_regions.json` once the page is ready.
Since 2026-12-30 a reader can choose a municipio in section 1 and see its region's ten items with the most cuerdas in 2022, beside 2018 (`regionTop`).
The totals of census tables are left out, and the items withheld in the region are named under the chart, since their size is not known.
The text says the figures are the region's and not the municipio's.
There is no map view of the regions: the map shades municipios, and a regional figure must not be drawn on a municipio as if it were its own.

**The tables that hold several items each (added 2026-12-23).** The file also holds 31 items from four tables, each for the island and the eight
regions, 2022 and 2018. `crops` names the `group` and the `measures` of every item.

| Table | Group | Items | Figures |
|---|---|---|---|
| 62, Fruits and Coconuts | `fruits` | 1: the table's total | farms, cuerdas |
| 79, Selected Vegetables or Melons | `vegetables` | 6: total vegetables, tomatoes, peppers, pumpkins, watermelons, herbs and spices | farms, cuerdas, harvest in pounds |
| 80, Nursery and Greenhouse Crops, Floriculture, and Sod | `nursery` | 13 | farms, cuerdas, sales in dollars (`sales`); no harvest |
| 81, Grasses | `grasses` | 11: all grasses, eight kinds of dry hay, haylage or greenchop, other silage | farms, cuerdas, harvest in tons |

- An item with `"total": true` is the total of its census table. The items listed with it can add up to less or more than the total
  (grasses in 2018: the items add up to 34,391 cuerdas and the total is 33,634). The build never adds items up
  into a total and never works a total out.
- The same rules hold: a regional figure stays the region's, `(D)` and `(NA)` are `null`, nothing is estimated, and the build stops when a table,
  an item or a column is not the one expected, or when the regions of a row with nothing withheld do not add up to the island.
- These tables withhold more: 254 of the file's 463 withheld figures are in them.

**Not read:** irrigated land (any table) and farms by size (Table 62).

```
python ag_regions.py           # build the file from the cached volume
python ag_regions.py --check   # no network: does the file match the cache?
python ag_regions.py --show    # the island row of each crop
```

## Not done

- The dictionary entries are in English only (their names have Spanish through the labels). The Spanish of the labels and of the topic was written with
  Claude and needs a native speaker's review.
  The names of the crops, plants and grasses in Tables 79 to 81 follow USDA's own Spanish questionnaire for Puerto Rico (2022 Census of
  Agriculture), where it names them (checked 2026-12-28).
- Thirteen datasets have 2022 only (see "Census years"). The 2007 volume would add 2002 to the twelve that have a series; it is not read.
- The regional crop tables (land and production of coffee, plantains and the other crops by agricultural region) are not read.
