# Data standards

The rules that make figures from different sources comparable, in one place. This guide states each rule, names the program that checks
it and the outside standard it follows. It adds no rule: every rule here is kept today by the code or the guide named beside it.

It is the standards part of the data policy (`docs/governance.md`, decision 134, step 5). The plan that adds the fields the standards still
need is `docs/data-standards-plan-2026-12.md` (decision 135).

Where a reader of the site sees the standards:

- **Data governance page**, section "Data standards": how many standards are required and met, and the links below.
- **Data management page**, section "Data standards": each of the twelve measured standards with its result and the files that differ
  (`docs/data-management.md`, section 14).
- **Data dictionary**, group "Data standards": each standard explained for a reader of the figures (`dictionary_src/entries/data_standards.json`).
- **The catalog**: `site/data/dcat.jsonld`, the published files in the format other catalogs read (section 12).
- **The schemas of the files**: `site/data/datapackage.json`, the columns of each file in the Data Package standard (section 12).

How strongly each rule is kept, in the words this guide uses:

| Word | Meaning |
|---|---|
| **required** | A program stops the change that breaks the rule. |
| **counted** | A program measures how many files or series keep the rule and stops nothing yet. |
| **written** | The rule is in a guide and a person keeps it. No program checks it. |

## 1. Identifiers

| What | Rule | Kept by |
|---|---|---|
| A place | Its Census GEOID, as text: `72` for Puerto Rico, 5 digits for a municipio, 10 for a barrio, 11 for a census tract, 12 for a block group. A code holds the code of the area it sits in. Data are joined by code, never by name. | **required**: standard 1 (`tests/data_standards.js`); the build stops when more than 1% of a file's area codes have no match (`contract.py`, `UNMATCHED_FAIL`) |
| A municipio named by a source | The name becomes a code with `muni_names.municipio_id()`. A published file that names municipios keeps the name and carries the code beside it: `place_codes.py` adds it, and every script that writes such a file calls it before writing. | **required**: standard 1 (`tests/test_place_codes.py`; `python place_codes.py --check`) |
| A published file | One record in the data contract, `dictionary_src/datasets.json`. Its `id` is lower-case letters, digits and underscores, and is unique. | **required** (`contract.py`, `validate_datasets`) |
| A domain | Lower-case letters, digits and hyphens, with dots between levels (`economy.visitor-economy`). | **required** (`contract.py`, `ID_RE`) |
| A source | One record in `dictionary_src/sources.json`. An older id points to its record through `_aliases`. | **required** (`contract.py`, `validate_sources`) |
| A variable | One entry in the data dictionary, with its own id (`hazards.flood_zones_layer`). Every field of every published file is claimed by an entry. | **required** (`dictionary.py`) |

Outside standard: the GEOID of the US Census Bureau.

## 2. Geography

- **One set of boundaries.** All areas are those of the 2020 Census: 78 municipios, 901 barrios, 981 census tracts and 2,555 block groups,
  listed in the geography crosswalk (`site/data/geo/crosswalk.json`, built by `geo.py`).
- **Levels.** A contract record names one level: `island`, `region`, `municipio`, `barrio`, `tract`, `block-group`, `block`, `point`,
  `line`, `polygon`, `raster`, `network` or `none`. For `region`, `municipio`, `barrio`, `tract` and `block-group` it also says where the
  codes are in the file. **required** (`contract.py`, `LEVELS`, `KEYED_LEVELS`).
- **Adding up.** Counts add up from smaller areas to larger ones. Barrios and census tracts do not fit one inside the other: a count moves
  between them with weights based on 2020 housing units, and the result is labeled an estimate (dictionary entry `methods.std_places`).
- **The year of the boundaries** in each record: `geography.boundary_year`, which is 2020 for every record of Census areas and of shapes
  joined to them (`joins_to`). **required**: standard 2; `contract.py` stops a record without it, or with another year (data on other
  boundaries are converted to the 2020 areas first).
- **The levels of each variable**: the data dictionary names them from one list, `dictionary_src/levels.json` (12 levels in English and
  Spanish), and each geography text of a variable is mapped to them there. `dictionary.py` stops when a text is not in the list.
- **Conversions between areas** are listed in `dictionary_src/conversions.json` (13 today): from which areas to which, by what method,
  where the links are published and which tests hold them. `tests/test_conversions.py` checks the list, and checks that the published
  weights (tract and barrio in the crosswalk, municipios in the legislative districts, municipios in the regions) add up to 1 for each area
  and that every area has a link.
- **Coordinates.** WGS 84, longitude before latitude, six decimals at most, and no other reference system in a GeoJSON file.
  **required**: standard 10.

Outside standards: the 2020 Census boundaries (TIGER/Line); GeoJSON, IETF RFC 7946.

## 3. Time

- **Kind of period.** Every file and every series states one time type: `point`, `period`, `window`, `vintage`, `snapshot`, `event` or
  `static`. **required** (`contract.py`, `TIME_TYPES`; standard 3, `site/js/core/time.js`).
- **Kind of year.** A series whose periods are named by a year says which year: calendar, Puerto Rico fiscal (July to June), federal
  fiscal (October to September) or school. A fiscal year is named by the year it ends. A school year is written with both years
  (2024-25). **required**: standard 3.
- **Survey windows.** An American Community Survey 5-year window is labeled by its last year: 2024 means 2020 to 2024.
- **Snapshots.** A snapshot states the date its source was read (`as_of` at the top of its file). **required**: standard 3.
- **Dates.** Year, month, day: `2026-12-13`, `2026-12` or `2026`. **required**: standard 4, on the dates at the top of a file.

Outside standard: ISO 8601 for dates.

## 4. Units and kinds of figure

- **Value type.** Every series is a `count`, a `rate`, a `total$`, a `level$`, a `ratio` or a `level`. The type decides which rescalings
  the map offers and how a group of municipios gets its figure. **required**: standard 7.
- **A group of municipios.** A count or a dollar total is the sum of its municipios. A share whose numerator and base are both published
  is the sum of the numerators over the sum of the bases. Any other rate, ratio, median or level is never averaged as if it were a count:
  the Region tab shows the range of the municipios, and the regional profile shows their average weighted by residents, marked as an
  estimate (dictionary entry `methods.std_units`).
- **Unit.** Every dictionary entry states its unit, and every variable's unit points to the one list of units, `dictionary_src/units.json`
  (35 units in English and Spanish; SI units for measures; the cuerda kept and defined). A count also names what it counts (people, jobs,
  housing units) from the same list. **required**, standard 5, for every series the map loads (`docs/adding-data.md`, standard 7).

## 5. Margins of error

For estimates from a sample survey, which here means the American Community Survey.

| Rule | Kept by |
|---|---|
| An estimate keeps the margin of error its publisher gives, at 90% confidence, in a field of its own. | written (`docs/engine.md`, `docs/small-area.md`) |
| An estimate is marked **less reliable** when its margin is above 30% of its value, when the estimate is zero and has a margin, or when it is a share of exactly 100% with no margin. For a change between two years, either year can set the mark. | **required** (`site/js/core/reliability.js`, `MOE_SHARE` and `isWhole`; `tests/core.test.js` compares the marks with a count made apart from the page) |
| An estimate with no margin for another reason is not marked, and the legend says how many there are. | **required** (`site/js/core/reliability.js`, `bare`; `tests/core.test.js`) |
| The mark shows wherever the figure does: hatching on a shaded map, a dashed outline on a symbol, a row in the legend with its count, italics and a note in pop-ups and tables, and text for screen readers. | **required** (`tests/core.test.js`, `tests/browser/expected.json`) |
| The margin of a sum is the square root of the sum of the squared margins. The margin of a share uses the Census Bureau's formula for a proportion. Margins are never added or averaged. | **required** (`small_area.py`, `housing_series.py`, `commuting.py`; `tests/test_small_area.py`) |
| A series worked out from two others carries no margin, and its card says so. | written (`docs/adding-data.md`) |
| When dollars are adjusted for inflation, the margin is multiplied by the same factor as the value. | **required** (`site/js/core/engine.js`; `tests/core.test.js`) |

Outside standard: the Census Bureau's guidance for users of American Community Survey data (margins at 90% confidence, and the formulas
for sums and proportions).

## 6. Missing values

- A missing value is `null`, never zero and never a code among the numbers. **required**: standard 8 (no Census survey code, and no
  number made of nines that repeats).
- A blank can mean three things: the source has no figure, the source withholds it, or it does not apply. A zero means that none were
  counted.
- A figure the Observatory estimates is labeled an estimate.
- **One list of statuses** (`dictionary_src/value_status.json`; decision 135, step 6). Every blank, and every value of a special kind, takes
  one status, matched to the SDMX code list for observation status (`CL_OBS_STATUS`, version 2.3, SDMX Global Registry) where a code exists:

  | Status | SDMX | Means |
  |---|---|---|
  | `withheld` | Q (confidentiality A) | the source has the figure but does not publish it, usually a small count |
  | `not_applicable` | M | the figure cannot exist for this place, or the source measures it at another level |
  | `not_covered` | L | the source did not cover the place |
  | `too_few_observations` | L | the source looked but saw too little, for example too few cloud-free satellite views |
  | `missing` | O | no figure and no reason given |
  | `estimated` | E | worked out from other figures or a model |
  | `provisional` | P | the source expects to revise it |
  | `low_reliability` | U | uncertain: a 90% margin of error over 30% of the estimate |
  | `partial` | R | leaves out part of what it names, for example an island total lacking some municipios |
  | `capped` | none | a limit: the true figure is that much or more |

- A series that has blanks says why in its `noValue`, and `blank_reasons` in the list ties that reason to a status. **required**: the
  standards check fails on a reason with no status. A blank with no reason takes `missing`. The series marks `tag: "estimate"`, `tag: "near
  real time"`, `moe` and `prPartial` take `estimated`, `provisional`, `low_reliability` and `partial` (`series_marks`). The Data management
  page shows the list and how many series take each status.
- A file says what a blank in one of its fields means in its contract record: `value_status`, a field mapped to `{"blank": status, ...}`
  (`dictionary_src/datasets.json`; `contract.py` fails on a status that is not in the list). Step 6b (2026-12-14) used it for the two files that
  held a number as a code: in `place_access.json` a blank `ts_m` or `tw_m` is more than 1,000 m (it was 99,999), and in `population_blocks.json` a
  blank straight-line distance is 9,999 m or more and a blank walk is more than 1,000 m (both were 9,999). The pages read such a blank as beyond the
  limit (`Infinity` in the browser), so every count and class stays as it was.
- The pages and the saved files say it in the same words (step 6c, 2026-12-14). A map, a pop-up or a side-by-side map shows the reason the
  series gives for a blank (such as "Fewer than 10 deaths"), or "No data" when it gives none (`Core.text.blank`). A saved file leaves the cell
  empty, and its block has one "Blank cells" row for each field or reason it holds: the field or reason, the name of its status and what the
  status means, in the visitor's language, from `dictionary_src/value_status.json` through `site/data/credits.json` (`site/js/download.js`). A JSON file
  carries the same in `credits.blank`.

## 7. Small numbers

Small counts of people can identify a person, and a rate built on few events is unstable. There is no single threshold: each dataset
follows the rule of its publisher, and where the Observatory sets the floor itself the floor is 10.

| Data | Rule | Kept by |
|---|---|---|
| Any figure a publisher withholds | It stays withheld. Examples: jobs by industry (Bureau of Labor Statistics), farm figures marked (D) (USDA), Medicare cells marked `*` (CMS). | written (`docs/governance.md`, rule 4.2); each builder's own tests |
| A rate or share on the map built on fewer than 10 counted | Marked less reliable, not hidden. | **required** (`reliability.js`, `SMALL_COUNT`; `tests/core.test.js`) |
| Deaths by cause, deaths from substance use | No count under 10. No rate from fewer than 20 deaths. When one count is withheld, a second one is withheld too, so that the total cannot reveal it. | **required** (`deaths_cause.py`, `FLOOR`, `RATE_FLOOR`; `tests/test_deaths_cause.py`, `tests/test_substance_deaths.py`) |
| Health conditions and substance use from the CDC survey | A share that CDC withholds stays empty. No number of respondents under 10. | **required** (`health_conditions.py`, `FLOOR`; `tests/test_health_conditions.py`) |
| Home loans | A municipio and year with fewer than 10 loans has no amount, and with fewer than 10 decided applications no denial share. Municipio counts only. | **required** (`credit.py`, `MIN_LOANS`; `tests/test_credit.py`) |
| Cancer by type | The source shows nothing from fewer than 16 cases or deaths, and that cell stays empty. | **required** (`cancer_types.py`; `tests/test_cancer_types.py`) |
| Private homes, holiday rentals named by an address, sensitive services | Counted by area. Never drawn and never named. | **required** (`places_privacy.py`; `tests/test_places_privacy.py`; `docs/places-privacy.md`) |

What is not in place: no program checks a new file against one rule. The builder of each dataset applies its rule, and that dataset's
tests keep it.

## 8. Money

- **Dollars as reported.** A dollar series holds nominal dollars: the dollars of each data year. Figures from an American Community Survey
  5-year window are in the dollars of the window's last year, as the Census Bureau publishes them.
- **One place adjusts for inflation.** The map's "Inflation-adjusted" option restates dollars in those of the latest year: value × (CPI of
  the latest year ÷ CPI of the data year), with the CPI-U of the Bureau of Labor Statistics, US city average. It is not an index of prices
  in Puerto Rico.
- **Which dollars a series holds**, as the field `dollars` of its dictionary entry: dollars of each year as reported, dollars of the last year
  of a survey window, the CRIM's 1957 assessed values, or a year the source does not state. **required**, standard 6.
- **Public spending** (`docs/spending.md`; **required** by `spending.py` and `tests/test_spending.py`):
  - A record states its fiscal-year basis (`pr_jul_jun`, `federal_oct_sep`, `calendar` or `declaration_year`) and the stage of the money
    (`proposed`, `approved`, `obligated`, `disbursed` or `actual`).
  - A total never mixes two bases or two stages.
  - Money that more than one source reports is added once, from the source named as authoritative for it (section 11).
  - A figure per resident names the population it divides by.
  - A recipient is never a person: people appear only as a total.

Outside standard: the Consumer Price Index for All Urban Consumers (CPI-U) of the Bureau of Labor Statistics.

## 9. Names of files and fields

- **Where files are.** Published data are in `site/data`, at the top level or in `geo/`. No other subfolder is published.
  **required** (`contract.py`, `SUBDIRS`).
- **Formats.** JSON, and GeoJSON for shapes. Five files have another format, each with its own dictionary entry: the road network
  (`roads.bin`), one file of map tiles (PMTiles) and three PNG images.
- **Field names.** Lower case with underscores: `pop_2020`, not `Pop2020`. A key made of digits is a year or a code. **required**:
  standard 10. A field that keeps its publisher's name is listed with its reason in `dictionary_src/standards_exceptions.json`.
- **Size.** A record names a tier, and the file stays under it: `small` up to 1 MB, `medium` up to 8 MB, `large` up to 50 MB.
  **required** (`contract.py`, `TIERS`).
- **File names.** Lower case with underscores. A name carries no rule: no program reads meaning from it, and what a file holds is in its
  contract record. written.
- **Files a page saves.** A table or a list saved from a page carries, inside the file, the credit and license of its sources
  (`site/js/download.js`; `docs/governance.md`, rule 4.1). Its name begins with `pr_` or names its page; the files of the registers begin
  with `pr_observatory_`. written.
- **What a file says about itself.** At its top, when it was built (`built`) and its sources: `sources` (names, links and licenses),
  `source` (a sentence) or `source_ids` (the ids of `dictionary_src/sources.json` that its contract record lists). `header.py` adds the
  one a builder leaves out; `registry.py` runs it on every rebuild. A snapshot also states the date its source was read (section 3).
  Five files cannot take a header, four lists and one table keyed by municipio; each is a stated exception. **required**: standard 11.

Outside standards: JSON, IETF RFC 8259; GeoJSON, IETF RFC 7946.

## 10. Languages

- Every label, note and message a page shows exists in English and in Spanish. The build stops when one has no Spanish. **required**
  (`i18n.py --check`; `docs/i18n.md`).
- The title of every published file is in both languages. **required** (`contract.py`).
- Every technical word a page shows has a glossary entry with a definition in both languages and a source. **required**
  (`dictionary.py`; `tests/test_glossary.py`; `docs/glossary.md`).
- The Spanish follows the terms and the register of `docs/i18n.md`. written.
- Spanish drafted by a program is read by a native speaker before it is promoted as text for communities. written.
- Not in both languages yet: the definition, method and cautions of a dictionary entry are in English, with a Spanish summary
  (`docs/i18n.md`, "What is not translated yet"). The `lineage` of a source (section 11) is in English.

## 11. When two sources report the same thing

- A source record can state its **authority** (`contract.py`, `AUTHORITY`; **required** when the field is present):
  - `authoritative`: the figures are the publisher's own. The file may reach the observatory through an official distributor that
    passes it along as it is (the Instituto de Estadísticas, the National Transportation Atlas Database, GBIF); the lineage names it.
  - `secondary`: the file that was read is a copy or a compilation that another body made (a research institute's portal, a project's
    copy of a federal list, a study that repeats census figures). The lineage names the publisher of record.
  - No authority is stated for a source that joins its own figures with those of others (OpenStreetMap, Overture, the World Bank's
    indicators and governance indicators, the Global Innovation Index, the IMF's World Economic Outlook, FPR's checks of the transit
    apps), or whose figures a second body printed (the CRIM fiscal plan). The lineage says which is which.
- A source record can state its **lineage**: the path the figure took from the body that collected it to the file that was read, which
  other source of the register reports the same subject, and which one the observatory uses for what. Every sentence of a lineage
  restates what the source's record, a guide or a dictionary entry already says. It is written in English.
- A lineage is not shown on the data dictionary page. It is in the full dictionary file (`dictionary.json`) and, as `dcterms:provenance`,
  in the catalog (section 12).
- Public money that several sources report belongs to a group that names its authoritative source. Only that source is added up
  (`docs/spending.md`, "Rules for adding up"; `spending.py`, `DEDUP_GROUPS`). **required** (`tests/test_spending.py`).
- Every source of figures (kind `data` or `document`) states an authority, or a lineage that says it joins the figures of others.
  Map software states no figures. **required** since 2026-12-15 (`tests/test_data_standards_guide.py`).
- Each subject of the table below: **required**, standard 12 (`tests/data_standards.js`, `compareFaults`).

**Subjects that more than one source reports.** Every source named in this table has a lineage. **required**
(`tests/test_data_standards_guide.py`). The table is the register `dictionary_src/comparisons.json`, which also gives the Spanish and names
the dictionary entries that hold each subject's figures. `python comparisons.py` writes one dictionary entry for each subject (`compare.<id>`,
group "Comparing sources"), whose "how to read it" is the third column; each entry the register names links back to it (`dictionary.py`).
A new source that measures one of these subjects, or a new subject, goes into the register first; this table repeats it
(`tests/test_comparisons.py`). The Data page's search leaves these entries out: it finds datasets. On the map, the legend says when the
layers on it count different things, such as jobs where the work is done beside employed residents (`docs/engine.md`, "What a layer counts").

| Subject | Sources | What to know |
|---|---|---|
| Residents | `census_tiger`, `census_pep`, `acs5`, `un_wpp` | A count on census day, a yearly estimate and a five-year survey: three dates and methods. Each figure is cited with its source and its period. The UN's estimates only check the net migration. |
| Housing units and vacancy | `census_decennial`, `census_tiger`, `acs5` | The census count and the survey measure vacancy differently. Each is compared only with itself. |
| Jobs and work | `bls_qcew`, `econ_census_2022`, `bls_laus`, `acs5`, `bls_oews`, `census_commuting_flows` | The QCEW and the Economic Census count jobs where the work is done. LAUS and the survey count residents where they live. LAUS is the series for the latest year of unemployment. |
| Establishments | `bls_qcew`, `econ_census_2022`, `census_cbp` | The QCEW counts establishments that report to unemployment insurance, government included. County Business Patterns leaves out farms and most government offices, and the Economic Census leaves out farms and government. The Economic Census is taken every five years, and only County Business Patterns gives their size every year. Each is compared only with itself. |
| Income | `acs5`, `acs1` | The same table of median household income: five-year estimates for municipios and smaller areas, one-year estimates for Puerto Rico and the United States. |
| Prices | `dtrh_cpi`, `bls_cpi` | DTRH's index is Puerto Rico's. BLS's covers the US city average and restates the dollar layers of the Analysis tab. They are measured differently. |
| Expected inflation | `frbc_inflation_expectations`, `frbp_spf` | The Cleveland Fed's model gives the central path. The Philadelphia Fed's survey is a cross-check. |
| Deaths | `pr_death_records`, `cdc_vsrr_overdose`, `cdc_dhdsp`, `nci_scp` | The Registro Demográfico's records, counted by residence, give the figures by municipio. CDC receives the same deaths and publishes its own counts and smoothed rates. They do not match one by one. |
| Health plans | `ases_beneficiarios`, `cms_medicare_enrollment` | Platino plans are Medicare Advantage plans, so people in them are also in CMS's Medicare count. |
| Air passengers | `bts_t100`, `bts_t100_segment`, `faa_enplanements`, `fpr_vep` | BTS and FAA each count boardings: the island totals differ by less than 1%. The visitor model keeps a copy of BTS's table. |
| Official lists and OpenStreetMap | `faa_airports`, `usgs_structures`, `afdc_stations`, `cms_provider_data`, `hhs_hospital_capacity`, `osm` | Where an official list exists it is used, and OpenStreetMap fills in or places the points. |
| Buildings, shops and roads | `overture_buildings`, `overture`, `osm`, `census_tiger_lines`, `fhwa_hpms` | Overture's buildings include OpenStreetMap's. Routes follow OpenStreetMap's roads; intersections are counted on the Census Bureau's lines; traffic comes from FHWA. |
| Schools and colleges | `urban_ccd`, `urban_ipeds`, `nces_ipeds`, `urban_crdc`, `urban_edfacts`, `dde_perfil_escolar` | The Urban Institute's portal republishes federal collections. Degrees are read straight from NCES. CRECE is not comparable with the earlier test results. |
| Protected areas | `drna_anp`, `padus` | The DRNA's 2024 inventory replaces the 2018 records that PAD-US carries. Federal lands stay with PAD-US. |
| Electricity | `luma_bureau`, `eia_860m`, `eia_861m`, `eia_intl` | Rooftop solar comes from LUMA's filings. Power plants and the residential price come from EIA. |
| Home energy cost | `acs5`, `doe_lead` | The survey gives the share of homes that pay $250 or more a month for electricity, with margins of error. DOE's model uses the same survey to estimate the average cost of all home energy and its share of income, without margins of error. Neither is a sum of bills. |
| Transit | `ati_gtfs`, `muni_gtfs`, `ntd`, `iepr_publicos`, `osm`, `fpr_baseline` | Official feeds first. OpenStreetMap routes that name the AMA, ATI or Bayamón are left out, because those come from official feeds. |
| Property tax | `crim_tipos`, `fomb_crim_plan`, `ocpr_estadisticas` | Rates from CRIM's tables. Values, billing and collections from the CRIM fiscal plan. The amount each municipio budgets from the Comptroller's workbook. |
| Rainfall | `usgs_water`, `chirps` | USGS's gauges measure the rain at 54 spots, day by day, and serve for the rain of the last hours and days. CHIRPS estimates the rain of a whole municipio for each year since 1981, from satellites and gauges. A gauge and the municipio around it can differ a lot, so the two are not joined. |
| Flooding from the sea | `fema_nfhl`, `nhc_slosh`, `noaa_slr`, `noaa_slr_scenarios` | FEMA's flood area includes coastal surge, which NOAA's surge maps model apart. The counts overlap and are not added. |
| Risk and vulnerability | `fema_nri`, `census_cre`, `cdc_svi` | FEMA leaves social vulnerability and community resilience empty for Puerto Rico. The Census Bureau's estimates fill part of that gap. |
| Subsidized housing | `hud_public_housing`, `hud_lihtc`, `fpr_housing_2023` | Two separate lists of HUD. The 2023 study's own table of tax credit projects has not been compared with HUD's database. |
| Earthquakes | `usgs_comcat`, `usgs_shakemap` | One USGS service lists both. |
| Boundaries | `census_tiger`, `census_cartographic` | Areas and counts never come from the simplified outlines. |
| Education series of the innovation index | `unesco_uis`, `wb_wdi` | The World Bank mirrors UNESCO's series. The one with the most recent year is used. |
| Public money | `usaspending`, `openfema`, `fac`, `ogp`, `jp_pica` | The same dollars at different stages. They are never added together (`docs/spending.md`). |

## 12. The catalog

**The registers.** The catalog is not one file that a person edits. It is what five registers say together, and each one is checked on
every change:

| Register | File | Says |
|---|---|---|
| Data contract | `dictionary_src/datasets.json` | Each published file: title, domains, geography, time, sources, license class, how often it is updated |
| Sources | `dictionary_src/sources.json` | Each source: publisher, address, license or terms, credit line, last check |
| Ledger | `dictionary_src/data_ledger.json` | Each file's first publication, last update and versions |
| Inventory | `site/data/registry.json` (generated by `registry.py`) | The three above for each file, with its size and its counts of records and fields. The Data management page reads it |
| Data dictionary | `dictionary_src/entries/` | Each variable: definition, unit, method, cautions, sources |

**The catalog that other catalogs read.** `site/data/dcat.jsonld` says what the inventory says in DCAT version 3, the Data Catalog
Vocabulary of the World Wide Web Consortium (W3C Recommendation of 22 August 2024, https://www.w3.org/TR/vocab-dcat-3/), written as
JSON-LD. `dcat.py` builds it. `registry.py` writes it with the inventory, and `python registry.py --check` fails when it is not what
the inventory gives, so it cannot fall behind. It is served as `application/ld+json` (`site/staticwebapp.config.json`).

It lists one dataset for each published file of figures or map layers. The files that describe the site itself (the dictionary, the
inventory, the results of the checks) are not datasets and are left out.

| In the catalog | DCAT term | Comes from |
|---|---|---|
| Identifier | `dcterms:identifier` | The `id` of the contract record |
| Title and description, in English and Spanish | `dcterms:title`, `dcterms:description` | The title of the contract record; the description adds the counts of records and fields |
| Keywords, in English and Spanish | `dcat:keyword` | The names of the file's domains |
| First published, last updated, version | `dcterms:issued`, `dcterms:modified`, `dcat:version` | The ledger |
| How often it is updated | `dcterms:accrualPeriodicity` | The `cadence` of the record: daily, weekly, monthly, annual, or irregular for "as needed". A snapshot or a static file states none |
| Years covered | `dcterms:temporal` | The first and last year in the file, where the inventory has them |
| Where to download it, format and size | `dcat:distribution`: `dcat:downloadURL`, `dcat:mediaType`, `dcat:byteSize` | The file's address on the site, its extension and its size |
| The sources it was made from | `prov:wasDerivedFrom` | The `sources` of the record. Each source is described once: name, publisher, page, and the license or terms its publisher states |
| The lineage of a source | `dcterms:provenance`, on the source | The `lineage` of the source record, where it has one (section 11), in English |
| Rights | `dcterms:rights`, on the distribution | One statement: each source's license applies to its data, and FPR has stated no license for its own figures and text |
| Contact | `dcat:contactPoint` | The public form for reporting a wrong figure |

`dcterms:provenance` is a term of the Dublin Core (DCMI Metadata Terms, issued 2020-01-20,
https://www.dublincore.org/specifications/dublin-core/dcmi-terms/): a statement of the changes in ownership and custody of a resource.
DCAT 3 itself describes where a dataset came from with `prov:wasDerivedFrom`, which the catalog uses from each dataset to its sources.

What the catalog does not say:

- **A license for each file.** The license of each source applies to its data, and the source's node carries what its publisher states.
  FPR has not stated a license for its own work (`docs/governance.md`, section 7), so the catalog claims none.
- **An e-mail address.** DCAT-US 3.0, the metadata standard of the United States federal government, requires a contact with a name and
  an e-mail address that is monitored (https://resources.data.gov/standards/catalog/dcat-us-3/, read on 2026-12-13). The catalog gives a
  link instead, so it follows DCAT 3 and is not a DCAT-US file. Which address answers for the datasets is a decision of FPR.
- **The variables of each file.** They are in the data dictionary and in the Data Package below. The catalog describes files, not fields.

**The schemas of the files.** `site/data/datapackage.json` describes the columns of the same files in the Data Package standard, version 2
(https://datapackage.org/standard/data-package/, read on 2026-12-15). `datapackage.py` builds it and `registry.py` writes and checks it, like
the catalog. Nothing in it is written by hand: names, meanings and units come from the data dictionary, and each type from the values in the file.

| Kind of file | What it gets |
|---|---|
| A table: a list of records, or a member of the file that is one | A tabular resource: `type`, `dialect` (the member that holds the records) and `schema`, a Table Schema. One resource for each member |
| GeoJSON, series by area and year, and `municipalities.json` | The same column descriptions in `observatory:records`, which also says where the records are. The standard does not count these files as tables, and it allows extra properties |
| A file of another shape (nested tables, columns stored as lists) and images | Its title, size and sources, and the addresses of its dictionary entries |

- A column with no entry of its own in the dictionary has its name and type and no description.
- A key is stated (`primaryKey`) when the contract names it and its values are unique, and a link to the municipios or barrios
  (`observatory:joins`) when every value is one of theirs.
- A blank is JSON `null`. What it means is in the dictionary entry of the column (section 6).
- The tables that a page builds and saves as CSV have no schema: their columns depend on what the visitor chose and on the language. Each
  carries its sources and the meaning of its blanks inside the file (section 9).

Not done: the pages do not describe their datasets in schema.org terms, which is what dataset search engines read. That is step 9 of the
standards plan, and it waits for the project lead's decision (c) in that plan.

## 13a. Lists of classes

A list of classes is a set of codes a source sorts things into: industry sectors (NAICS), causes of death (ICD-10), flood zones, land uses,
land cover, school levels, road classes. `dictionary_src/classifications.json` registers every list the published data use (99 on
2026-12-14), each with its sources (ids of `dictionary_src/sources.json`), its revision or edition as the source states it, the file of the repository
where that is written and the words that say it (`revision_from`), the published files and fields that hold it, how the observatory groups
it when it does (`recoded`), and the table that moves one revision or grouping to another (`crosswalk`).

- `node tests/data_standards.js --check` fails when a source is not in the register of sources, when the words of `revision_from` are not
  in that file, when a file the list names is not published or holds no such field, or when a crosswalk or a dictionary entry it names
  does not exist. A list with no revision breaks standard 9 unless `dictionary_src/standards_exceptions.json` gives the reason. Two reasons are stated
  today: the source publishes its codes with its data and names no edition of them (the list is the one in the release the file was read
  from, whose date the file states), or the observatory groups the codes into its own list in the script that builds the file.
- `python classifications.py` writes one dictionary entry of kind "category" for each list (`classes.<id>`, group "Lists of classes"),
  and their Spanish names; `--check` fails when they are not current.
- A new list goes into the register in the same pull request as the file that uses it.
- Where a source changes the edition of its codes within a series, the observatory either recodes the years to one edition through a
  table, or says in the series' dictionary entry which years use which edition. The QCEW industry series do the second (NAICS 2012, 2017
  and 2022 by year).

## 13. The twelve measured standards

`node tests/data_standards.js` measures these on every published JSON and GeoJSON file and on every series the map loads, and `--check`
runs on every pull request. The results are on the Data management page; what each check reads is in `docs/data-management.md`, section 14.

| # | Standard | Kind | Section here |
|---|---|---|---|
| 1 | Places are joined by code | required | 1 |
| 2 | Boundaries have a year | required | 2 |
| 3 | Each figure states its kind of period | required | 3 |
| 4 | Dates are written one way | required | 3 |
| 5 | A count says what it counts | required | 4 |
| 6 | Dollar figures say which dollars | required | 8 |
| 7 | Each figure has a value type | required | 4 |
| 8 | Missing values are blank, not a code | required | 6 |
| 9 | Lists of classes name their revision | required | 13a |
| 10 | Files use standard formats | required | 2 and 9 |
| 11 | Files describe themselves | required | 9 |
| 12 | Sources say how they differ | required | 11 |

A file that differs from a required standard for a sound reason is listed with that reason, in both languages, in
`dictionary_src/standards_exceptions.json`. The Data management page shows it.
