# Data harmonization and standardization plan

Plan, 11 December 2026. Status: **proposed to the project lead (decision 135).** Step 1 is built: the group "Data standards" of the data dictionary (`dictionary.html`, area "How the observatory works"). Step 2 is built: the standards check and the "Data standards" table of the Data management page (`docs/data-management.md`, section 14). Step 3 is built (2026-12-12 and 2026-12-13): every series the map loads states its time type and its kind of year, a snapshot states its date, and the legend, the pop-up, the dataset window and the saved files name the kind of year (`docs/engine.md`, "Time"); the standard is now required; the 31 map files of points state the date of their data in `as_of`, beside the older `vintage`, and the check on dates requires it (the pages still read `vintage`; that field goes only after every page has moved). Step 4 is built (2026-12-13): one list of units in English and Spanish (`dictionary_src/units.json`: 35 units, 81 things a count can count, 4 kinds of dollars); every dictionary variable (882) points to it, so every series the map loads names its unit, a count what it counts and a dollar series which dollars; the entry's page shows what it counts and its kind of dollars, and the two standards are now required. Step 5 is built in two parts. The first (2026-12-13): every record of Census areas states 2020 as the year of its boundaries, and the standard is now required (130 records); every dictionary variable names its levels from one list (`dictionary_src/levels.json`, 12 levels), shown on its page; the 13 conversions between areas are listed with their tests (`dictionary_src/conversions.json`), and the published weights are tested. The second part (2026-12-14) gives the 15 files that name municipios the code beside the name (`place_codes.py`, called by every script that writes them): all 143 files that name municipios now carry the code. Steps 6 to 9 are each their own pull request, on the project lead's word. Step 6 is built in part (6a, 2026-12-14): one list of value statuses (`dictionary_src/value_status.json`: 10 statuses, 9 matched to the SDMX code list for observation status, version 2.3), every reason a series gives for its blanks tied to a status, and the Data management page shows the list and how many series take each. 6b is built (2026-12-14): the 99,999 and 9,999 distances (`place_access.json`, `population_blocks.json`) are blanks whose status the data contract states (`value_status`), and standard 8 is met by every file; 6c is built (2026-12-14): a map shows the reason a series gives for a blank, and a saved file names the status of its blank cells and what it means, in the same words. Step 6 is complete. Step 7 is built (2026-12-14): `dictionary_src/classifications.json` registers the 99 lists of classes the published data use, with their sources and the revision each source states (27) or the stated reason it states none, the standards check tests each against the repository, and each list has a dictionary entry of kind "category" (`classifications.py`); standard 9 is now required (`docs/data-standards.md`, section 13a). Step 8 is built in two parts. The first (2026-12-15): `dictionary_src/comparisons.json` registers the 23 subjects that two or more sources measure, with what differs and the dictionary entries that hold their figures; each subject has a dictionary entry (`comparisons.py`) that those entries link back to, and standard 12 is now required (`docs/data-standards.md`, section 11). The second part (2026-12-15): the map's note on layers of different periods already named the kind of year (step 3); the legend now also says when the layers count different things, from what each series counts (`site/data/series_counts.json`; `docs/engine.md`, "What a layer counts"). Every source of figures also states its `authority`, or a `lineage` that says it joins the figures of others (2026-12-15; `docs/data-standards.md`, section 11). Step 8 is complete. Step 9 is in three parts. The first is built (2026-12-15): `header.py` gives every data file its header and the standard on it is required, so all twelve are. The second is built (2026-12-15): `datapackage.py` writes `site/data/datapackage.json`, a schema for each published data file in the Data Package standard; the CSV tables that the pages build have none (`docs/data-standards.md`, section 12). Still to do: the catalog in schema.org terms, which waits for the review of decision (c).

**Corrected by the check of step 2 (11 December 2026).** The check reads every row of every file, where the first measurement read the first rows. Two figures of this plan changed, and the text below has the corrected ones. Fifteen files identify municipios by name with no code beside the name; the plan first said 32, a count that included the files that carry both the name and the code. And two distance fields hold a number that is not a distance, not one: besides the code 99,999, the distance from a block to its nearest transit stop is capped at 9,999 meters.

## Short answer

- **Standardizing** gives every file the same form: the same codes for places, the same way to write a date, a unit and a missing value. **Harmonizing** makes figures from different sources mean the same thing, so they can be compared or combined: the same boundaries, the same kind of period, the same kind of dollars, the same definition.
- **The observatory already does much of this.** Every published file has a record in the data contract, joins by Census code are checked at every build, there is one set of boundaries with a crosswalk, and every figure has a dictionary entry.
- **What is missing is that most of these rules live in prose, not in fields a program can check.** Units are free text (372 different unit strings for 882 variables). The date a figure refers to is written three ways. No field says whether a year is a calendar year, a Puerto Rico fiscal year or a federal fiscal year, or whether dollars are adjusted for inflation. The map warns when two datasets cover different periods, but it cannot say what kind of year each one uses or what each one counts.
- **Proposed: twelve rules, each written once, measured on every build, and shown to users.** First in the data dictionary (this change), then as a table on the Data management page with how many files meet each rule, then file by file until the gaps close.

## How this fits data governance

The data governance plan (decision 134, a proposal of the same day) names seven parts of governance; standards are one of them, and its step 5 asks for one page of standards and a catalog that other catalogs can read. This plan is that part in detail. Its group in the data dictionary is where the rules are written down, its step 9 is the same catalog work as the governance plan's step 5 (one change, not two), and the governance page can link here once it exists. The glossary terms this change adds (harmonization, standardization, metadata, crosswalk) are the ones the governance plan also needs.

## Two words

| Word | What it means here | Example |
|---|---|---|
| Standardize | Same form for every file | Every municipio is `72127`, never "San Juan" or "SAN JUAN MUNICIPIO" |
| Harmonize | Same meaning across sources | Tract data from before 2020 is moved to the 2020 tracts before it is compared with newer data |

The observatory harmonizes **after the fact**: more than a hundred publishers collected the data (169 source records), each by its own rules, and the observatory brings their figures together later. The literature calls this retrospective or ex-post harmonization (Fortier et al. 2017). Its main risk is that a conversion hides an assumption: moving a count from one set of areas or classes to another is an estimate, not a copy (Huang 2026).

## What good practice says

Read on 2026-12-11. Each row is a practice from a published standard or guideline and what it asks of the observatory.

| Practice | Source | What it means here |
|---|---|---|
| Define the target first: the list of harmonized variables with their meaning, units and how much difference between sources is acceptable | Maelstrom Research guidelines, step 2a (Fortier et al. 2017) | The twelve rules below, and a controlled list for units, periods and status |
| For each source, judge whether it can produce the target before converting it | Maelstrom, step 2b | A source that cannot meet a rule is listed with the reason, not forced |
| Check the result, and publish the procedures with the data | Maelstrom, steps 4 and 5 | A standards check on every build; this plan and the dictionary group |
| Treat a conversion between two classifications as a set of links and weights: every source class has a link, and its weights add up to 1 | Crossmaps (Huang 2026) | The barrio-to-tract weights already work this way; every future conversion follows the same form and the same test |
| Keep the source's detail beside the harmonized code, and document for each variable how comparable it is over time | IPUMS USA | Keep what the source reports; add the harmonized field next to it; write comparability into the dictionary entry |
| Each variable is a column, each observation is a row, each kind of unit is a table | Tidy data (Wickham 2014) | The form of the downloads (step 9), not of the files the pages load, which stay compact |
| Provide structural metadata: the schema of each file | W3C Data on the Web Best Practices, BP 3 | A machine-readable description of each file's fields, types and missing values |
| Provide provenance, quality information, a version indicator and version history | W3C BP 5, 6, 7, 8 | In place: sources, data checks, the ledger's dates and versions |
| Use locale-neutral representations for dates, times, currencies and numbers | W3C BP 13 | Dates as ISO 8601; numbers without separators; language kept apart from the value |
| Reuse standardized vocabularies | W3C BP 15; FAIR I2 | Census GEOIDs, NAICS, ISO 8601, SI units, SDMX code lists for frequency and observation status |
| Data and metadata have a unique, persistent identifier and are registered in a searchable resource | FAIR F1, F4 | Stable dataset ids exist; a catalog in a standard vocabulary does not (step 9) |
| Metadata carries a clear licence and detailed provenance | FAIR R1.1, R1.2 | In place: licence class and sources on every record |
| Declare field types, missing values, keys and constraints in a schema | Data Package v2, Table Schema | The form of the schema in step 9; `missingValues`, `primaryKey`, `foreignKeys` |
| GeoJSON uses WGS 84, longitude then latitude; more decimals than needed cost size | RFC 7946, sections 3.1.1, 4 and 11.2 | In place: no file declares another reference system; 3 to 6 decimals |
| Codes for areas are fixed-length and nest: state 2 digits, county 5, county subdivision 10, tract 11, block group 12, block 15 | US Census Bureau, Understanding Geographic Identifiers | In place: the crosswalk's ids |
| Relationship files connect the same geography across two censuses | US Census Bureau, relationship files | The source for moving 2010 areas to 2020 areas (rule 2) |
| Compare only 5-year estimates that do not overlap; do not compare 1-year with 5-year estimates | US Census Bureau, Comparing ACS Data | Stated in the dictionary; to be shown when a person compares two windows (step 8) |
| Adjusted value = value × (index of the target year ÷ index of the data year), with the index named | US Census Bureau, Current versus Constant Dollars | In place for the map's inflation option (BLS CPI-U); the basis becomes a field (step 4) |
| Coherence is a dimension of data quality: common definitions, classifications and methods, alignment with outside standards, and consistency and comparability with other data | Federal Committee on Statistical Methodology, A Framework for Data Quality (2020), Table ES 1 | Harmonization is part of data quality, beside the accuracy that the data audit checks (decision 122) |
| Statistics are consistent and comparable between regions and over time | European Statistics Code of Practice, principle 14 | The purpose of the whole plan |

## Where the observatory stands

Measured on `main` at `05b8858` (2026-12-11) by three scripts that read the published files, the data contract and the map's engine.

### In place

| Rule | How it is kept today |
|---|---|
| Every published file is described | 237 records in the data contract (`dictionary_src/datasets.json`): domains, geography, time type, sources, licence class, cadence, size tier. A file without a record stops the build (`contract.py`). |
| Places join by code | The 86 series files carry Census GEOIDs (5 digits in 61 files, 10 in 21, 11 in 3, 12 in 1). More than 1% of unmatched codes stops the build. |
| One set of boundaries | The crosswalk (`site/data/geo/crosswalk.json`): 78 municipios, 901 barrios, 981 tracts and 2,555 block groups of the 2020 Census, with barrio-to-tract weights (`docs/geography.md`). |
| Each figure says what kind of value it is | All 658 series the map loads have a type (count, rate, dollar total, dollar level, ratio, level), which decides what may be added up. |
| Time has a controlled list | Seven time types in the contract and seven timelines in the dictionary. |
| Every figure is defined | 1,283 dictionary entries; every variable has a unit, a definition, a method and its sources. |
| Formats are few and standard | 183 JSON files, 49 GeoJSON, 3 PNG, 1 binary, 1 PMTiles. No GeoJSON file declares a reference system other than the standard one, and the first coordinate of each has 3 to 6 decimals. 94% of field names (1,448 of 1,545) are lower case with underscores. |
| Build dates are written one way | 143 of the 144 files with a `built` date write it as `YYYY-MM-DD`. |
| Versions and history are recorded | The ledger: first published, last updated, versions and content hash of each file (`docs/data-management.md`). |
| Figures are checked | Nine consistency rules and the facts from each publisher (decision 122). |

### Gaps

| # | Gap | Measured |
|---|---|---|
| 1 | **Units are free text.** | 372 different unit strings for 882 variables in the dictionary; 33 on the 658 series. "per 100,000" is written three ways. 294 of the 332 count series carry no word for what is counted; the word is in the label only. |
| 2 | **The date a figure refers to is written several ways.** | Snapshot series: 138 to the day, 73 to the month, 54 to the year, 22 with none. In the files, `as_of` (58 files) and `vintage` (32 files) hold a day, a month, a year or a phrase. |
| 3 | **The kind of year is not a field.** | 40 series mention a fiscal year in their text. Only the public spending files say which kind in a field (`fiscal_year_basis`, 6 files). 278 series state no time type and are yearly by default. |
| 4 | **The kind of dollars is not a field.** | 75 dollar series, 61 with more than one year. They are dollars of each year, and the map can adjust them, but no field says so; 13 definitions say it in words. |
| 5 | **Some rows still name the municipio.** | In 15 files municipios are identified by name, with no code beside the name (where a file declares the name as its key, the contract matches the names to the codes). The dictionary writes "geography" 79 different ways, and the contract writes the join key 19 ways. |
| 6 | **The boundary year is not recorded.** | Every file uses the 2020 areas by convention; no record says so, and nothing would catch a file built on 2010 tracts. |
| 7 | **Files describe themselves unevenly.** | Sources at the top of the file: `sources` in 66 files and `source` in 43; the rest carry none there (the contract has the sources of all 237). 21 older files carry neither a build date nor a source. |
| 8 | **Missing, withheld and estimated values are marked in several ways.** | Separate fields for margins, withheld cells, estimates and partial island totals; one distance uses the code 99,999 for "beyond the search limit", and another is capped at 9,999 meters. |
| 9 | **Lists of classes are not registered.** | Age groups, industry sectors, flood zones, land-use classes and road classes each follow their source; no list says which revision is in use (NAICS was revised in 2002, 2007, 2012, 2017 and 2022). |
| 10 | **The map can say that two datasets differ in period, but not how.** | The legend already warns when the layers on the map cover different periods. No field holds the kind of year or what is counted, so it cannot say that one layer is a fiscal year and the other a calendar year, or that one counts jobs where people work and the other where they live. |
| 11 | **No catalog in a standard vocabulary.** | The catalog and the registry are the observatory's own JSON. No page carries schema.org or DCAT metadata, and there is no schema file a program could use to read a download. |

## The target: twelve rules

Each rule has one sentence that a person can check and, from step 2, one test.

1. **Places.** Every row that belongs to a Census area carries its GEOID as text, at one named level. A name is for reading, never for joining. Things that are not Census areas keep their publisher's code (a USGS site, an FAA airport code, a district number).
2. **Boundaries.** Every area is a 2020 Census area. Data on older areas is moved through a published relationship file or the crosswalk, as a table of links and weights that add up to 1 for each source area, and the result is labeled an estimate.
3. **Period.** Every figure states its period and the kind of period: a calendar year, a Puerto Rico fiscal year (July to June, named by the year it ends), a federal fiscal year (October to September, named by the year it ends), a school year, a five-year window (named by its last year), a date, or an event.
4. **Dates.** Dates are written `YYYY-MM-DD`, `YYYY-MM` or `YYYY` (ISO 8601), as precise as the source gives, in one field with one name.
5. **Units.** Every figure points to a unit from one list. A count says what it counts. Measures use SI units; a local unit (the cuerda) is kept and defined.
6. **Dollars.** Dollar figures are stored as the source reports them, and a field says which dollars they are. Adjusting for inflation is done in one place, with the index named.
7. **Value type.** Every figure is a count, a rate, a level, a ratio or an index. Counts add up. A rate, a median or an average for a larger area is worked out again from its parts, never averaged. A rate keeps its numerator and denominator where the source gives them.
8. **Missing values.** A missing value is `null`, never zero and never a code inside the numbers. A value the source withholds, an estimate, a modeled value and a less reliable value are marked with one list of statuses.
9. **Classes.** Every list of classes names its source and its revision. A change of revision is moved through a table, as in rule 2.
10. **Formats.** JSON and GeoJSON (RFC 7946: WGS 84, longitude then latitude, no more than 6 decimals), UTF-8, field names in lower case with underscores, codes as text.
11. **Description.** Every file has a contract record, sources with their licence, a dictionary entry for every field, both languages, and the same header in the file: when it was built, the date it refers to, and its sources.
12. **Comparability.** Where two sources measure the same subject in different ways, the dictionary says what differs, and the map says so when a person combines them (today it says so for the period only).

Rules 1, 7, 10 and 11 are mostly met today. Rules 3, 4, 5, 6, 8 and 9 need new fields. Rules 2 and 12 need a registry and a message.

## Steps

Each step is its own pull request, merged only on the project lead's word. No step changes a published figure; a step that finds a wrong figure fixes it as a correction (decision 122).

1. **This plan and the rules where users can read them.** The group "Data standards" in the data dictionary: eight entries in English and Spanish, with the terms harmonization, standardization, crosswalk and metadata defined. **This is the first step that shows on the site.**
2. **The standards check (built).** A script measures every rule on every published file and series and writes a small file; the Data management page shows a "Data standards" table: the rule, how many files meet it, and each exception with its reason in words. A new file that breaks a rule fails its pull request. This is the pattern of the data checks (decision 122, step 1).
3. **Periods and dates.** Each series declares its time type and its kind of year; `as_of` is the one field for the date a figure refers to; legends, pop-ups and downloads name the kind of year.
4. **Units and dollars.** One list of units in both languages; every series and dictionary variable points to it; counts say what they count; dollar series say which dollars.
5. **Places and boundaries.** The 15 files that identify municipios by name gain the code beside the name (the name stays, so no page changes). The contract records the boundary year. "Geography" in the dictionary becomes a list of levels. Conversions between areas are registered as tables and tested (weights add up to 1, every source area has a link).
6. **Missing, withheld and estimated.** One list of statuses, matched to the SDMX observation status code list where a code exists; the 99,999 distance becomes `null` with a status, and the distance capped at 9,999 meters is marked as capped; the map and the downloads show the status the same way everywhere.
7. **Lists of classes.** An inventory of every classification in use, with source and revision, as dictionary entries of kind "category".
8. **Comparability.** For each subject that two or more sources measure (jobs, residents, housing units, income, federal money), a dictionary entry that says what differs, and the `authority` and `lineage` fields of `dictionary_src/sources.json`, which say which source to rely on (10 of 169 source records have them today). The legend's note on different periods, which exists today, also names the kind of year and what is counted.
9. **A standard catalog and downloads.** The header of rule 11 in every file; a schema for each download (Data Package, Table Schema); the catalog in schema.org terms. This step makes the pages easier for search engines to read, so it waits for the project lead's word on decision (c).

`docs/adding-data.md` gains each rule as its step lands, so new data meets the rules from the start.

## Rules that apply

- No outreach and no data requests: every standard and every relationship file is already on the internet.
- No personal data. The standards check reads published files only.
- Existing features and addresses keep working. New fields are added beside the old ones; an old field is removed only after every page has moved.
- Wording follows the site's rules: plain language, the standard terms kept and defined, English and Spanish.
- Text about federal grant programs keeps its Finance and Compliance review.

## Decisions for the project lead

- **(a)** Approve the twelve rules and the order of the steps.
- **(b)** Where users read the rules. Built: a group in the data dictionary. Recommended next: the table of step 2 on the Data management page, linked from the group.
- **(c)** Whether the catalog is published in schema.org terms (step 9). It would let dataset search engines list the observatory's datasets. The dictionary stays out of search engines until Compliance reviews the pages on grant-funded data (decision 13), so this step waits for that review. Recommended: build steps 2 to 8 first.
- **(d)** What a broken rule does. Recommended: a new file must meet every rule or state the reason; an existing file is listed as an exception until its step fixes it.

## Sources

- Fortier I, Raina P, Van den Heuvel ER, et al. Maelstrom Research guidelines for rigorous retrospective data harmonization. *International Journal of Epidemiology* 2017;46(1):103–105. https://doi.org/10.1093/ije/dyw075
- Huang CA. Crossmaps: standardizing ex-post data harmonization workflows. arXiv:2406.14163, version 2, 16 September 2026. https://arxiv.org/abs/2406.14163
- IPUMS USA, What is IPUMS USA? https://usa.ipums.org/usa/intro.shtml
- Wickham H. Tidy Data. *Journal of Statistical Software* 2014;59(10):1–23. https://doi.org/10.18637/jss.v059.i10
- W3C, Data on the Web Best Practices, Recommendation of 31 January 2017. https://www.w3.org/TR/dwbp/
- Wilkinson MD, et al. The FAIR Guiding Principles for scientific data management and stewardship. *Scientific Data* 2016;3:160018. https://doi.org/10.1038/sdata.2016.18 ; the principles as listed at https://www.gofair.foundation/fair-principles/
- Data Package standard, version 2, Table Schema. https://datapackage.org/standard/table-schema/
- SDMX, cross-domain code lists (observation status 2.3, frequency 2.1, confidentiality status 1.4). https://sdmx.org/sdmx_cdcl/
- IETF, RFC 7946, The GeoJSON Format. https://datatracker.ietf.org/doc/html/rfc7946
- Google Search Central, Dataset structured data. https://developers.google.com/search/docs/appearance/structured-data/dataset
- US Census Bureau, Understanding Geographic Identifiers (GEOIDs). https://www.census.gov/programs-surveys/geography/guidance/geo-identifiers.html
- US Census Bureau, Relationship files. https://www.census.gov/geographies/reference-files/time-series/geo/relationship-files.html
- US Census Bureau, Comparing ACS Data. https://www.census.gov/programs-surveys/acs/guidance/comparing-acs-data.html
- US Census Bureau, Current versus Constant (or Real) Dollars. https://www.census.gov/topics/income-poverty/income/guidance/current-vs-constant-dollars.html
- US Bureau of Labor Statistics, QCEW industry classification (NAICS revisions). https://www.bls.gov/cew/classifications/industry/home.htm
- Federal Committee on Statistical Methodology. A Framework for Data Quality. FCSM-20-04, September 2020. https://nces.ed.gov/fcsm/pdf/FCSM.20.04_A_Framework_for_Data_Quality.pdf
- Eurostat, European Statistics Code of Practice, principle 14. https://ec.europa.eu/eurostat/web/quality/european-quality-standards/european-statistics-code-of-practice

**Catalog formats.** DCAT 3, DCAT-US 3.0 and schema.org Dataset were read for the data governance plan (decision 134); step 9 follows what that plan found.

**Not read.** These refused a script or had moved on 2026-12-11, so nothing in this plan rests on them: the Cross-Cultural Survey Guidelines chapter on data harmonization (University of Michigan), the UK Government Statistical Service's harmonisation pages, and the 2024 revision of the federal standard for race and ethnicity data. The SDMX page lists its code lists but not their codes; step 6 reads the code list file before it uses a code.

**Measurements.** The three scripts were kept outside the repository. Step 2 turns them into the standards check.
