# Data management: what is published, how much of it, since when, and under what review

The Data management page (`site/data-management.html`, "Gestión de datos") is the public account of every data file the observatory publishes. It grew out
of the "Published data files" table of the data dictionary (the project lead, 2026-10-19). For each file it gives what the file holds, its domain, its **records**,
**fields** and **values** (data points), its size, the date it was **first published** and **last updated**, the dictionary items that **document** it and
the state of its **compliance review**; for the whole folder it gives the totals, how they grew, and what is **not published**, as counts only.

The rules these files follow are stated once, in `docs/governance.md` (the policy). This guide holds the detail of the registers and the checks.

| Piece | What it does |
|---|---|
| `ledger.py` | Counts each file (one adapter per family of files, section 2) and computes its content hash (section 4). Keeps the ledger. `python ledger.py --count FILE [--fields]` prints the counts of a file and the fields counted; `python ledger.py --backfill [REF]` rebuilds the ledger from git. |
| `dictionary_src/data_ledger.json` | The ledger, committed: for each file `first_published`, `last_updated`, `versions`, `hash`, `bytes`, `kind`, `records`, `fields`, `values`, `vertices`; files no longer published under `removed`; `history`, the totals on each date they changed. Written by the nightly job (section 4), never by hand and never in a pull request. |
| `header.py` | Gives each data file the header its builder leaves out: `built`, the day its content last changed, and `source_ids`, the sources of its contract record. `registry.py` runs it first. Neither field counts as a change of content. `python header.py --check` says which files lack it. |
| `registry.py` | Runs on every build (and on the nightly transit refresh): brings the ledger up to the files in memory, then writes `site/data/registry.json` only when something other than the date changed. `python registry.py --check` fails when `registry.json` does not describe the files as they are. It also writes `site/data/dcat.jsonld`, the same inventory in the format other catalogs read (`dcat.py`; `docs/data-standards.md`, section 12), and `--check` fails when that file is not what the inventory gives. Neither file lists itself or the other. |
| `site/data/registry.json` | What the page reads (one request, about 11 KB compressed): the file rows with their counts, dates, documenting items and review; `totals`, `history`, `domain_names`, `withheld`. The data dictionary and the chat read it too. |
| `site/js/datamgmt.js`, `site/css/datamgmt.css` | The page. Its pure functions (`DM`: sorting, totals, CSV, axis ticks) are tested in Node (`tests/datamgmt.test.js`). |
| `dictionary_src/datasets.json` | The data contract: the reviews (with a short `summary`, the `opened` day, the `owner` role and the `due` day for an open one, and the `date` of a cleared one) and the `flags` the Compliance review column shows (section 5). |

## 1. Definitions

The register is that of a statistician: the standard terms, each defined once. The page repeats these definitions in its last section, and the glossary has
them as terms (section 8).

- **Record**: an observation unit. In a GeoJSON file, a feature. In a table, a row: a place, a stop, a trip, a road edge, a census block, a municipio. In a
  series file (`geo.ids` × the years of each variable), an area in a period that holds at least one value: a municipio in a year, a barrio in a five-year
  window. A file with several tables (patterns, routes and stops of each day in `transit_supply.json`) adds the rows of all of them.
- **Field**: a variable the records carry: a GeoJSON property, a series variable, a column. A margin of error is a field of its own. An object inside a
  record is a group of fields (`by_category.ATTRACTIONS`). A cell that holds a list (24 hourly counts, the stop times of a trip) is one field. A field is
  counted when at least one record has a value in it; in a file with several tables, the fields of each table are counted (`(table, field)` pairs).
- **Value (data point)**: a non-null scalar in a field of a record. A list cell counts its non-null elements. **Missing**: `null`, an absent key, the empty
  string, NaN. A blank that is a limit (a distance beyond the search limit, status "capped" in the data contract's `value_status`) counts as missing
  here too; until 2026-12-14 those distances were written as 99,999 and 9,999 and counted as values.
- **Not values**: metadata (titles, labels, units, definitions, notes, sources, about, build stamps, method and check blocks, the `type` members of GeoJSON);
  geometry coordinates (counted as vertices); the keys a file stores once as a lookup (`geo.ids`, `geo.names`, the `years` list), which identify a record but
  are not observations of it; and lookup tables (the land-use legend, the CPI deflator of `economy_series.json`, the gazetteer). A key stored *inside* each
  record (a GeoJSON `geoid` property, a place's Overture id) is a value: the record carries it.
- **Vertex**: a position of a geometry: a GeoJSON coordinate pair (the closing position of each ring counts), a point's latitude and longitude in a table, a
  point of a route path (with its meters along the path, a measure coordinate), a node or interior shape point of `roads.bin`. Reported apart; a file
  without geometry has none.
- **Kind**: `data` (counted); `documentation`, a file whose primary domain is `system.docs` (the dictionary files, the catalog files, `meta.json`,
  `wanted.json`); `index`, `system.tools` (`gazetteer.json`, a search lookup of names already in other files). Documentation and index files are listed and
  sized but not counted; the table shows their entries ("859 entries") instead.
- **Size**: the bytes of the file with line ends counted as one byte (as GitHub Pages serves the repository's LF copy); 1 MB = 1,048,576 bytes. `registry.PAGES_SITE_LIMIT`
  (1,000 MB) is an old planning value from GitHub Pages; the site has been on Azure since 2026-11-11 (`docs/azure.md`), so no page shows a share of it.
- **Totals**: records, fields and values add the data files; size adds every listed file. A value repeated in two files counts in each (the barrio values
  of `municipalities.json` and `barrios.geojson`, the trips of `trips.json` and `transit_supply.json`), so the totals measure what is published, not distinct
  facts. The table's totals row adds the files shown. `registry.json` itself is not listed: it describes the others and is written after them.
- **Documented by**: the number of dictionary entries whose `where.files` name the file. An entry that names two files counts in each.

## 2. Adapters: what a record is in each family of files

| Family | Files | Record | Fields | Left out |
|---|---|---|---|---|
| GeoJSON | every `.geojson` (also `geo/`) | feature | properties | the collection's `source`, `vintage`, `notes`, `built`; geometry → vertices |
| Series | `*_series.json`, `acs_*.json`, `conditions_barrio.json`, `landslide_barrio.json`, `population_age.json` (three tables: municipio, barrio, tract), `wcrp_rvi_barrio.json` | area × period with a value | each variable, each margin of error; `economy_series.json` also `top_sector` (per area and year) and the island's `fed_unplaced_share` and `fema_pa_statewide_share`; `housing_series.json` the island's four cost-burden distributions (`tables.*`) | `geo`, `years`, `vars[].label/unit/definition/basis…`, `notes`, `sources`, `deflator` |
| Columnar | `exposure_*.json`, `wcrp_rvi_inputs.json`, `place_access.json` (with `tw_straight`, a flag stored as the list of the records that have it), `wcrp_social.json` (and its 710 communities, whose code has one character per asset flag: `1`, `0`, `-` missing) | position with a value | every list of one value per record, by its path | labels, parameters (`near_m`, `cap_m`), `geo` |
| Lists of records | `places.json` (the 1,005 rows counted but not drawn are records), `transport.json`, `municipalities.json` (keyed by name), `hurricanes.json` (a storm; its track is one field: each fix gives a vertex and three values: time, wind, status), `population_blocks.json` (a block: residents, meters to a stop, meters walking) | object | keys | latitude and longitude → vertices |
| Own tables | `transit_supply.json` (patterns, routes, stops for each day, and one island row per day), `trips*.json` (trips; paths with their kind and stops; path points → vertices), `operators.json` (operators, coverage, transfers), `geo/crosswalk.json` (units of every level; barrio–tract weights), `housing.json` (the study's island figures, the LIHTC table), `landuse_summary.json` (78 municipios, Puerto Rico, unassigned) | row of each table | columns | parameters, legends, live-feed notes, totals already in the rows |
| Binary | `roads.bin` | road edge (header `n_edges`) | length, road class, one-way | end nodes (topology); nodes and shape points → vertices (header `n_nodes + n_shape`) |
| Not counted | documentation and index files | — | — | entries are shown instead |

A new data file needs an adapter when it is neither GeoJSON nor a series file: `tests/test_ledger.py` (`test_every_published_data_file_has_an_adapter`) fails
until `ledger.FAMILY` knows it. Old versions read by the backfill go through the same adapters (trips files of format 1 included); a version an adapter cannot
read keeps the counts of the version before (the backfill of 2026-10-19 needed none).

## 3. Validation

- **Independent count.** `tests/test_ledger.py` (`IndependentCount`) counts four files again without `ledger.py`'s helpers, with plain loops, and compares:
  `municipalities.json` 78 records, 96 fields (nested objects flattened), 7,350 values; `barrios.geojson` 901, 13, 11,713 and 39,965 vertices (ring
  positions summed by hand); `places.json` 32,541, 24, 518,250 and 31,536 vertices (the rows with a point); `acs_barrio.json` 3,604 records (901 barrios × 4
  windows, every one with a value), 76 fields (38 variables and their margins), 261,296 values. All four agree.
- **By arithmetic.** `trips.json` 3,519 records = 3,297 trips + 222 paths; `transit_supply.json` 5,283 = (222 + 144 + 2,875 + 1) + (99 + 52 + 1,772 + 1) +
  (16 + 7 + 93 + 1); `operators.json` 488 = 44 operators + 78 municipios + 366 transfers; `geo/crosswalk.json` 6,580 = 4,523 units + 2,057 weights;
  `hurricanes.json` 27,168 values = 207 storms × 7 + 8,573 fixes × 3 (157 storms and 20,971 values before the storm distance fix of 2026-12-04); `population_age.json` 7,844 = 79 × 4 + 901 × 4 + 981 × 4.
- **Unit tests** on small documents for every family, missing values, the content hash and the ledger rules; **mutants**: eleven deliberate errors in
  `ledger.py` and `registry.py` (first_published moving, every build an update, stamps hashed, empty text a value, coordinates as values, two history rows on a
  day, an empty area-period a record, a returning file dated anew, the build date compared, a clearance hiding an open review, the roads header misread) were
  each caught by `tests/test_ledger.py`.
- **Data checks** (decision 122, step 1, 2026-12-05; section 10): nine consistency rules over every series the map loads, on every pull request, with the
  flags a person reviewed. They compare the figures with each other and with the rules of their sources, not with what each publisher states: facts from the
  source are step 2 of `docs/data-audit-proposal-2026-12.md`.

### The crude count and this one

A crude count of the non-null scalar leaves of every JSON file, GeoJSON geometry left out, gave about 3.47 million (2.71 million numeric) before this work;
on the files of 2026-10-19 it gives 3,477,787. The rigorous count of the JSON data files is lower; with the binary road network, which the crude count could
not read, the total is higher:

| Step | Values |
|---|---:|
| Crude count, every JSON and GeoJSON file | 3,477,787 |
| less `registry.json` (the inventory) | −2,018 |
| less documentation (dictionary, catalog, `meta.json`, `wanted.json`) | −95,923 |
| less the place-name index (`gazetteer.json`, a lookup) | −249,853 |
| = crude count of the JSON data files | 3,129,993 |
| less coordinates inside records (latitude and longitude of places, stops, blocks, crosswalk units, transfers; storm fixes; path points), counted as vertices | −258,702 |
| less empty strings (missing) | −286 |
| less metadata, GeoJSON `type` members, lookups and keys stored once | −29,822 |
| = values of the JSON data files | 2,841,183 |
| plus `roads.bin` (226,421 edges × 3 fields) | +679,263 |
| = values of the 60 data files | 3,520,446 |

## 4. The ledger: first published, last updated, versions, growth

- **Content hash**: SHA-256 (first 16 hexadecimal digits) of the file's JSON in canonical form (keys sorted, no spaces), with the build stamps `built`,
  `generated_at` and `snapshot_built` left out wherever they are not inside a record (a key inside a list, such as a field of a row, is data). A file that is
  not JSON is hashed as bytes. So a rebuild that only writes a new date has the same hash; the hash does not depend on line ends or key order.
- **On each build** (`ledger.update`, called by `registry.apply`): a file whose hash changed gets `last_updated` = the build's Puerto Rico date and one more
  version; a new file gets both dates (or keeps its old `first_published` when it was published before and removed); `first_published` never moves; counts
  and sizes follow the files without moving a date; a file no longer published moves to `removed` with the date. The history gets a row when the totals
  (files, bytes, records, fields, values, dictionary items) differ from its last row; a second build on the same day replaces that day's row. A rebuild with
  the same content changes nothing at all, so `registry.json` is not rewritten either (its `built` is the date its content last changed, and compressed sizes,
  which can differ by a few bytes between zlib versions, do not count as a change).
- **Backfill** (`python ledger.py --backfill origin/main`, run once on 2026-10-19 and again after merging main): the first-parent history of main, oldest first
  (`git log --first-parent --reverse`): each commit is a publication, since GitHub Pages publishes what reaches main. For each commit, the files under
  `site/data/` that changed against its first parent (`git diff-tree`) are read from git (`git cat-file --batch`), hashed and counted (cached by blob), and the
  same `update` runs with the commit's Puerto Rico date (committer time, UTC−4). 98 commits; 14 history rows from 2026-10-01 (13 files, 728,325 values) to
  2026-10-19 (77 files, 3,520,446 values). Backfilled dates are the days changes were merged into main; from 2026-10-19 on, the date of the build that changed
  the file, usually the day of the merge or a few days before it.
- **First-published dates** (backfilled): `flood.geojson`, `municipalities.json`, `municipios.geojson`, `places.json`, `landuse.geojson`, `barrios.geojson`,
  `housing.json`, `transport.json`, `trips.json`, `hurricanes.json`, `transit_routes.geojson`, `protected.geojson` and `meta.json` 2026-10-01;
  `roads.bin`, `gazetteer.json`, `housing_series.json`, `operators.json`, `population_blocks.json` 2026-10-02; `economy_series.json`, `dictionary.json`
  2026-10-05; the exposure files, the crosswalk, the WCRP points and `catalog.json` 2026-10-06; `transit_supply.json` 2026-10-09; `health_series.json`
  2026-10-12; the ACS small-area files and the education, health, infrastructure and environment series 2026-10-14; the facility, conditions and
  nonprofit files 2026-10-17; the community, landslide and age files 2026-10-18; the WCRP index and Social Capital files 2026-10-19.
- **Who writes it**: only the nightly job (`refresh-transit.yml`), with `python registry.py --record`. A pull request leaves it alone, so two that change data
  do not conflict on it. Until the next record, `registry.py` works out in memory the rows of the files that changed since the last one
  (`registry.ledger_now`), and the site publishes those.
- **Dates of a change**: the Puerto Rico date of the last first-parent commit that touched the file, which on main is the merge that published it
  (`ledger.publication_days`). So the page shows the same date before and after the nightly record. The files that are built, not stored
  (`docs/generated-files.md`), take the date of the last commit. Git needs its whole history for this: a shallow clone, as in the Tests workflow, gives every change the date of its last commit.
- **Versions** count one more for each record that finds new content: two merges of one file on the same day count once.

## 5. The Compliance review column

From the file's record in `dictionary_src/datasets.json` (`registry.review_of`):

| Status | Shown | When |
|---|---|---|
| `open` | Pendiente: *reason* / Open: *reason* (open for *n* days; owner: *role*; due *date*), one line per open review | a review is open; *reason* is the review's `summary` (`en`, `es`); the days count from its `opened` day, *role* is its `owner` and *date* its `due` day, which reads "was due" once it has passed (`docs/governance.md`, rule 4.10) |
| `cleared` | Aprobada AAAA-MM-DD / Cleared YYYY-MM-DD | every review was cleared; the latest `date` |
| `unstated` | Licencia sin declarar: *sources* / License not stated: *sources* | no review, and at least one source states no license: a file takes the most restrictive license class of its sources (`contract.py` enforces it), so the cell names the sources that set it (`review.licence_from`, from their `short` names in `sources.json`) |
| `none` | No requiere / Not required | nothing to review |

Flags beside it: **Contenido de fondos federales / Federal grant content** (`flags: ["federal-grant"]`: HUD CDBG-DR, FEMA assistance, federal awards; the
contract fails a file so flagged that has no compliance review), **Solo conteos / Counts only** (`counts-only`), **Licencia sin declarar: *sources*** (license
class `unstated`, when the status is not already that) and **Con licencia, no abierta: *sources*** (`licensed-not-open`). A file's other sources may well be
licensed: `barrios.geojson` takes "License not stated" from the municipal GTFS feeds alone. The review filter's "License not stated" keeps every file of that
class (status `unstated` or the `licence-unstated` flag: 24 files). `contract.py` checks the flags and warns about an open
review with no summary or a cleared one with no date. The Spanish summaries of federal grant reviews say only "revisión de Finanzas y Cumplimiento del
contenido de fondos federales": Spanish that names the programs waits for Finance and Compliance (`i18n_src/held_for_review.json`, decisions 20 and 21).

On 2026-10-19: **7 open reviews in 6 files**: `places.json` (personal data: names of drawn places), `municipalities.json` and `housing.json` (license: the
short-term rental figures licensed to FPR; withdrawn on 2026-11-23 with the figures), `housing.json`, `housing_series.json` and `economy_series.json` (federal grant content), `health_series.json`
(license: HRSA's terms). Cleared: the four WCRP files (2026-10-19), `historic_places.geojson` (2026-10-18), `public_housing.geojson`,
`facility_series.json`, `conditions_series.json`, `conditions_barrio.json` (2026-10-17). Federal grant content: the four WCRP files, `housing.json`,
`housing_series.json`, `economy_series.json`. Counts only: `places.json`, `historic_places.geojson`, `community_series.json`, `public_housing.geojson`,
`facility_series.json`, `health_series.json`, `care_series.json`, `nonprofit_series.json`. License not stated: 24 files, from 9 sources (the municipal GTFS
feeds set it for 15 files).

Three source classes were checked again on 2026-10-19 (`sources.json`, `terms_note` and `verified`): **NOAA's Sea Level Rise Viewer** (the Digital Coast data
page and the 2017 metadata state no license or public-domain notice: access constraints "None", use constraints that are cautions), **USAspending.gov** (no
terms for the data on its pages; Data.gov's record of its raw files says no license information was provided; GAO-19-72 found the site gives no comprehensive
licensing information) and **NOAA's 2022 sea level rise scenarios** (no license; the notice restricts one use). None states public domain, so all three stay
`unstated` until the publisher states its terms. This is a record of what the publishers state, not a legal opinion.

## 6. What is not published

`registry.withheld` reads each count from the published file at every build; the page shows the count, the rule (in both languages) and the dictionary entry
that gives it. No name and no location appears.

| Row | Count on 2026-10-19 | Read from | Rule in the dictionary |
|---|---|---|---|
| Tourism places counted but not drawn | 1,005 of 32,541 (holiday rentals 971, named by a street address 34) | rows of `places.json` with `withheld` | `places.withheld` |
| Listings that are not tourism, left out | 2,577 | `meta.json` `counts.not_tourism_dropped` | `places.withheld` |
| Health center service sites (points kept in the local cache) | 160 (127 permanent, 33 mobile vans) | `health_series.json` `notes.sites` | `health.sites_method` |
| Shelters | 0 published (hurricane lists state no license: `wanted.json` row `shelters`, blocked; domestic-violence and children's shelters never) | `wanted.json` | `data.wanted` |
| National Register listings that are private homes | 73 of 342 | `community_series.json` `notes.historic_places` | `layers.historic_places` |
| Public housing at an approximate location | 132 of 304 | `facility_series.json` `notes.public_housing` | `layers.public_housing` |
| Treatment facilities (counts by municipio only) | 87 | `community_series.json` `notes.treatment_facilities` | `community.bh_all` |
| Tax-exempt organizations (counts only) | 2,572 | `nonprofit_series.json` `notes.organizations` | `nonprofits.npo_all` |

## 7. The page

- **Summary first**: files, size (and its share of the 1 GB limit), records, values (and fields), documented items, last update. Then the table (sortable on
  every column, numbers right-aligned in tabular figures, a totals row for the files shown, a text filter, filters by kind and by review, a CSV of what is shown
  with a final totals row; the file column stays in view when the table scrolls, which it does in its own box at phone width), the growth chart (one measure at
  a time as a step line, with a crosshair readout by pointer and arrow keys, and the table of every date), what is not published, and the definitions.
- **Language**: page `datamgmt` in `i18n_src/pages.json` (scopes `common` and `datamgmt`), Spanish released. "License not stated" is "Licencia sin declarar"
  everywhere now (the common scope said "Licencia no indicada").
- **Public and indexable** (the project lead, 2026-10-20, HANDOFF decision 56(a): "La página de gestión de datos debe aparecer a todo el mundo para ser
  transparentes (pero solamente nosotros podemos hacer cambios)."): the page has no robots tag, and its canonical link and share tags (`og:*`,
  `twitter:card`) are those of the other pages. The site has no sitemap or `robots.txt`, so nothing else lists it. The dictionary, the Housing page and the
  area profile stay `noindex, follow` until Compliance reviews the pages that describe grant-funded and federal-award data (decision 13), and the WCRP page
  `noindex, nofollow` while its "In review" marker is on (decision 51). `tests/test_ledger.py` (`Page`) fails if the page gets a robots tag again.
- **Read-only**: the page is static. It has no editing control, and the CSV button builds a download of the table in the browser; nothing is sent back. Its
  hero says so in both languages ("Esta página se genera automáticamente a partir del repositorio del observatorio; solo el equipo de Foundation for Puerto
  Rico puede modificar los datos, mediante cambios que deben pasar las verificaciones."; scope `datamgmt`). What it shows changes only when `site/data` changes, and that reaches
  the site only through a pull request to the repository, which is public: Azure Static Web Apps publishes what reaches `main` (`pages.yml`, on push to `main`),
  and a ruleset on `main`, with no bypass, requires a pull request and the `checks` job of `tests.yml`, and blocks force pushes and deleting the branch.
  A second ruleset requires one approving review; the repository's administrators and the automation that refreshes the data are exempt from it
  (both rulesets as GitHub reported them on 2026-12-13). The automatic refreshes
  (`refresh-transit.yml`, `rebuild.yml`) open pull requests too: a routine source merges itself once the same `checks` pass, and a new vintage, a license
  under review or public money waits for a person (`docs/automation.md`). Who can write to the repository is set in its GitHub settings; neither the page
  nor these docs name anyone.
- **Links**: the dictionary's "Published data files" section (anchor `#files`, kept) is now a summary with a link; the About texts of the map and the 3D view
  name the page; no top-bar button.
- **Weight** (`dictionary_src/routes.json`, route `datamgmt`: first `registry.json`; budget 35 KB of scripts, 33 KB of data, compressed). `registry.json` grows by one row for each published file: the data line went from 25 to 30 KB and, on 2026-11-24 with the jobs within reach series (30.1 KB), to 33 KB. On 2026-12-09, with the public money by legislative district (`spending_district.json`), the data line reached 36.2 KB (36.3 before main's 2026-12-09 legends merge) and the budget went from 36 to 37 KB.

## 8. Glossary terms

Added to `dictionary_src/glossary.json` in the schema of the glossary (both languages, a source, match forms, highlight, priority), each citing this page's
definitions: Record, Field, Value (data point), Vertex, First published, Last updated, Content hash, Compliance review. Record and Field are not highlighted
(too common in running text); the others are. Part 2 (the highlighter) needs nothing more. Added on 2026-10-20 for the read-only note: Repository /
Repositorio (source: GitHub Docs, About repositories), highlighted.

## 9. Checks

```
python registry.py --check          registry.json is current
python ledger.py --count places.json --fields
python -m unittest tests.test_ledger tests.test_workflows
node --test tests/datamgmt.test.js
node tests/browser/datamgmt_page.js http://127.0.0.1:8041 <shots folder>     (a headless Chrome on CDP_PORT and serve_gzip.js; es and en, 1400 and 390 px)
node tests/data_checks.js --check   every flag of the data checks is explained and data_checks.json is current (section 10)
node --test tests/data_checks.test.js
node tests/facts.js --check          every fact from the source agrees with the published file (section 11; also run before publishing)
node tests/facts.js --list           each fact, what the source says and what is published
node tests/spot_check.js draw YYYY-MM  draw a month of the spot check (section 12; once a month)
node tests/spot_check.js --check     every month of the spot check is valid
node --test tests/facts.test.js
node tests/data_standards.js --check  every file that differs from a required standard has its reason and data_standards.json is current (section 14)
node tests/data_standards.js --list   each file that differs, with what was found
node --test tests/data_standards.test.js
```

## 10. Data checks

Decision 122, step 1 (approved by the project lead on 2026-12-05; the proposal is `docs/data-audit-proposal-2026-12.md`). On the page: the section "Data checks"
(`#checks`), after the table of files.

| Piece | What it does |
|---|---|
| `tests/data_checks.js` | Loads every series the map's engine loads (`site/js/core/datasets.js`: 615 on 2026-12-05, the 78 municipios and Puerto Rico, every year) and applies the rules below. `node tests/data_checks.js` writes `site/data/data_checks.json`; `--check` fails when a flag is not explained, an explanation matches no flag, or the file is not current; `--list` prints every flag with what was found. |
| `dictionary_src/audit_exceptions.json` | The flags a person reviewed: rule, dataset, periods (`"all"` when the reason is a rule of the source or of the method), status (`explained`, or `to_fix` for a difference from the source that a later change corrects), the reason and what was checked, in English and Spanish, and the date. |
| `site/data/data_checks.json` | What the page shows: each rule with its result, and each flag with its label in both languages, its dictionary entry, periods, reason, what was checked and status. It holds no values, so a refresh that raises no new flag leaves it as it is; `changed` is the date the results last changed. Contract record `data_checks` (`system.docs`). |
| `site/js/datachecks.js` | The page's section. `datamgmt.js` loads it after the page is ready, with its Spanish module `checks` (`i18n_src/es/datachecks.json`); route `datamgmt` lists it under `deferred` (6 KB) and the file under `later`. |
| `tests/data_checks.test.js` | Runs the check on the published data; tests each rule on a small engine, the matching of explanations, the page's helpers, and that the fixes of the first run stay fixed. Part of `node --test tests/*.test.js`, so every pull request runs it. |

**Rules.** (1) For a count with a value in every municipio, the municipios add up to Puerto Rico within 0.5% (not where the source withholds small figures).
(2) Counts are not negative. (3) Percentages of a whole are between 0 and 100 (changes and differences are left out). (4) Every value is a number or blank.
(5) Years are from 1800 to the year of the build. (6) A year with municipio values has a Puerto Rico value, unless the dataset has none by design (`noIsland`)
or the source withholds it. (7) No year has the values of the year before in all 79 places (when 20 or more municipios are not zero). (8) No count in a
municipio changes five times or more from one year to the next (when it is 100 or more in one of them). (9) A figure named as a highest value, a median, an
average or a rate is not typed as a count or a total, which the map adds up across places.

**When a check fails.** A new flag fails the pull request. Fix the data, or add the flag to `audit_exceptions.json` with what was compared with the source,
then run `node tests/data_checks.js` and commit `data_checks.json`. A refresh by the automatic pull requests that raises a new flag fails the same way and
waits for a person. A flag is a candidate, not an error: most are right.

**First run (2026-12-05).** 106 flags in 41 datasets on main, each compared with its source or its definition.

- **Fixed in the same change.** Electricity sales: LUMA's "Total" line for January 2022 says 1,493.8 GWh, while its 78 municipio lines and its sales by
  customer class both give 1,245.3; Puerto Rico's 2022 sales were 15,935.8 GWh and are 15,687.6, the sum of the municipios, which is now the rule for every
  year (`energy_municipios.py`; `docs/energy.md`). The busiest road (`traffic_max_aadt`) is a highest value that was typed as a count, so the map shaded it
  per 1,000 residents and an area added it up (the municipios add up to 3.45 million vehicles a day); it is now a level, shaded as published and averaged in
  an area as a median is. Rent change and the Uber listing have no Puerto Rico value, but the map offered an index and a difference from it; they are now
  `noIsland` (`adapters.js`). Rule 9 had flagged "Public libraries (USAC E-Rate)" for the program's name; it leaves "E-Rate" out.
- **Fixed in a later change (2026-12-05).** Unemployed residents (`laus_unemployed`) were worked out as labor force times the rate, which BLS rounds to one
  decimal; they are now BLS's own count (measure 04), and employed residents BLS's measure 05. The municipios still differed from the island by up to 0.7%
  because the island row was the mean of twelve months of the seasonally adjusted series (LASST72). The facts of step 4 found that this mean is not BLS's
  island figure (2025: 5.58% against 5.6%); the island now reads BLS's annual averages of LAUST72, not seasonally adjusted like the municipios
  (`economy_series.py --laus`), and the municipios add up to it within 11 people, so the flag is gone.
- **Explained.** After the fixes, 100 flags in 36 datasets remain: 35 datasets explained and the one to fix. The trial's two copied years are real: the same 847 public schools were open in 2018 and 2019 (NCES CCD:
  same school ids, 819 with a different enrollment), and the same 2,334 bridges were in the 2020 and 2021 inventories (FHWA NBI: 1,353 new inspection
  dates). Jobs by industry and establishments agree with BLS QCEW, including its "Unknown or undefined" area; the jumps in degrees and college enrollment are
  institutions that changed the municipio they report from (IPEDS); the agriculture jumps agree with USDA's tables; broadband swings follow the providers'
  filings in each FCC release; the rest are rules that the definitions state (zone rows of NOAA's storm events, systems that serve several municipios).
  Each reason, with what was checked, is on the page.

## 11. Facts from the source

Decision 122, steps 2 and 4. The consistency rules (section 10) compare figures with each other; a fact compares one figure with what its **publisher** states.
On the page: "Facts from the source" in the section "Data checks": the count by topic, the series no publisher states, and the list of every fact, which loads when it is opened.

| Piece | What it does |
|---|---|
| `dictionary_src/facts.json` | `topics_done`: each finished topic and its date. `no_figure`: series no publisher states (the observatory's own estimates), with a label and the reason in both languages. `facts`: one record per fact: where the published value is (`at`), the value the source states (`value`) or a range (`tol` with `min` and `max`, for a source that gives a bound), how close it must be (`tol`: `abs` or `rel`; exact by default), what the source says (English and Spanish), the source's name, link and place in it (`where`, both languages) and the date it was read. A fact on a file other than a series also has a label in both languages. |
| `tests/facts.js` | Finds each published value and compares it. `at.series` is a dataset of the map's engine, by place (72 is Puerto Rico) and year (with `at.level`, such as `barrio`, for a dataset published only at a finer level: `at.place` is then that area's GEOID and `at.name` its name); `at.file` is a file of `site/data`, with `list` (the array in it), `find` (the one item: two matches are a disagreement, never the first) and `field`. |
| `tests/facts.js --topics` | For each topic (the top domains of `dictionary_src/domains.json`, a series by its dictionary entry's domain), the series the map loads, those with two facts or more, those on `no_figure`, and the date it was finished. `--check` also fails when a finished topic has a series with neither. |
| `tests/facts.test.js` | Every fact agrees; every fact has a source, link, date and both languages; every dataset has at least two facts (from different places or years), the storm layer facts from at least two storms; a finished topic covers every series; every series belongs to one topic. |
| `data_checks.json`, `facts` | What the page shows first: how many facts agree, and the count by topic with the series on `no_figure`. |
| `data_facts.json` | Every fact with its topic, the published value and whether it agrees. Written by `node tests/data_checks.js`; the page reads it when its list of facts is opened (`routes.json`, `on_use`), so the list can grow topic by topic without weighing on the page. Contract record `data_facts` (`system.docs`). |
| `.github/workflows/pages.yml` | Runs `node tests/facts.js --check` before the site is uploaded: a fact that disagrees stops publishing. |

**Rules for a fact.** It comes from the publisher's own page, table, report or file: never from the observatory's files and never from a third party. It
records the link and the date it was read, so anyone can check it. Facts that test the method are preferred: a storm that crossed land and one that did
not, the smallest municipio, a total that a revision can move (with the tolerance it needs, said in the fact's own words).

**A share or a change.** When the publisher states the counts but not the share or the change the observatory shows (a percentage of all people, a
change since a census), the fact gives the publisher's counts and works the figure out from them, and says so in its own words. Where the observatory
has a second way to get the same figure, the fact uses it: the share who speak English less than "very well" adds the "well", "not well" and "not at all"
cells of every language, where the build subtracts "only English" and "very well" from the total.

**When a fact fails.** Decide whether the file or the fact is wrong. A wrong file is fixed like any data error, with a correction note. A fact that the
publisher has revised is read again: new value, new date read.

**First batch (2026-12-05), 36 facts, all agree.**

- **Storms** (`hurricanes.json`): María, Georges and Fiona crossed Puerto Rico; Irma passed north of it. NOAA National Hurricane Center reports give
  the wind and category at landfall or closest approach and each storm's peak (María 135 kt, category 4, peak 150; Georges 100 kt, category 3, peak 135;
  Fiona 75 kt, peak 120; Irma category 5, eye about 50 n mi north of the northern shore, peak 155). Run on the storm file as it was before the fix of
  2026-12-04 (PR #77), 8 of these 14 facts fail: María was category 5 at 26 km, Fiona 67 km from land. The method error would have stopped publishing.
- **Population** (`population`): Puerto Rico 2010, 2020 and 2025, San Juan 2025 and Culebra 2024, from the Census Bureau's state and municipio estimate
  files. San Juan's 2020 value is the estimates base (342,263), not the census count (342,259); the dataset's definition says so.
- **Housing** (`census_housing_units`): Puerto Rico, San Juan and Vieques, 2020 census table H1.
- **Jobs** (`qcew_jobs`, `qcew_estabs`): Puerto Rico and San Juan, BLS QCEW 2024 annual averages.
- **Unemployment** (`laus_unemployed`, `laus_employed`): San Juan, Culebra and Ponce, BLS LAUS measures 04 and 05.
- **Public money**: federal grants and all awards, fiscal years 2023 and 2024, USAspending (within 0.1%: USAspending revises past years); the state
  budget approved for fiscal years 2025 and 2026, OGP's approved budget sheet for 2025-2026.

**Step 4, facts for every series the map loads, one topic per pull request** (in the order of the site's topics). A topic is finished when every
series has two facts or more, from different places or years, or is on `no_figure` with the reason. Files that are not series (the storm tracks, the
budget tables, the layers of places) get facts as their topic's pull request finds figures to compare.

- **Population and households, finished 2026-12-05** (42 series: 35 with facts, 7 with no published figure; 68 facts, 104 in all). The ACS 2020-2024
  tables B01003, B01001, B09001, B11001, B21001, B18101, B16004, B01002, B25003 and B25010, read from the Census Bureau's summary file by byte range
  (the API now asks for a key) for Puerto Rico and one municipio each, a different one across the series: Adjuntas, Arecibo, Bayamón, Caguas, Culebra,
  Guaynabo, Las Piedras, Maricao, Mayagüez, Ponce, San Juan, Vieques and Yauco. The Population Estimates (cc-est2025-agesex-72, PRM-EST2020,
  NST-EST2025) for the share 65 and older and the change since each census. The daytime population, its change and the share who work in another
  municipio from the Census Bureau's commuting flows table (ACS 2016-2020) and the 2020 census redistricting file (P1). All agree. On `no_figure`:
  the seven net migration series by age, the observatory's cohort survival estimate (its own check is in `docs/net-migration-age.md`).
- **Economy, finished 2026-12-05** (127 series: 103 with facts, 24 with no published figure; 200 facts, 304 in all). BLS QCEW's annual area files for
  jobs, wages, pay, the 19 sectors, tourism jobs and the industry concentration index (worked out from the disclosed sectors), for Puerto Rico and 13
  municipios. The ACS 2020-2024 summary file for income, poverty, work, commuting, PAN and women's work (B19013, B19301, B25119, B19083, B17001, B19001,
  B23025, B24080, B08301, B08303, B22010, B23001). BLS LAUS annual averages (M13) from the BLS API, version 2. The FDIC API's own count of offices and sum
  of deposits by municipio (Summary of Deposits). Table 88 of the 2022 Census of Agriculture, Puerto Rico and one municipio of its first page for each of
  the 25 series. The IRS Exempt Organizations file of 2026-11-09: Puerto Rico's counts from every row, and one municipio each by the map's rule (city, then
  the ZIP code's municipio in the Census ZCTA file). All agree once the island LAUS fix above is in. On `no_figure`: the 18 tourism place series (Overture
  points laid over flood zones, protected areas and stops by the observatory), the four jobs-within-reach estimates and the two night-time light series
  (NASA publishes pixels, not municipios).
- **Public money, finished 2026-12-05** (39 series, all with facts; 78 facts, 382 in all). USAspending's own sums by place of performance
  (`spending_by_geography`, state and county layers) for the five award types and the seven assistance listings; the total of awards is worked out from
  the five. OpenFEMA's Public Assistance projects and Hazard Mitigation subapplications, summed by the year of the declaration (old disasters, whose
  projects are closed) or the fiscal year; Housing Assistance for owners and renters for the disasters of 2008 and 2011. The CDFI Fund's New Markets Tax
  Credit release of 2026-08-06. The single audits of Ponce (fiscal year 2022) and Mayagüez (2021) from the Federal Audit Clearinghouse API. All agree.
  Two things found: USAspending has revised federal contracts in a few municipios since the map read it on 2026-10-04 (fiscal years 2020 and 2023 to
  2025, up to 0.4% of a year's total; the facts use years it has not revised). The refresh plan (`refresh/sources.json`, "usaspending") already marks
  that refresh as due after a fiscal year closes on November 15. And the CDFI Fund's page now writes its links without quotes, which the NMTC download
  pattern did not read; `economy_series.py` reads both forms.
- **Housing, finished 2026-12-06** (48 series: 41 with facts, 7 with no published figure; 80 facts, 462 in all). The ACS table-based summary files
  for 2020-2024 and 2018-2022 (with the 2012 sequence files for the change in median rent); the maximum loan and the price-to-loan ratio are worked out
  from the ACS figures. The 2010 and 2020 redistricting files (PL 94-171) for vacant units and residents per unit. The HMDA Data Browser API, by state
  and by municipio. HUD's eGIS services for public housing developments and for CHAS 2016-2020 by tract, with the server's own counts and sums. HUD's
  LIHTC database, release of 2026-04-30. The buildings from Overture Maps have no published figure (the counts are the observatory's own). All agree.
  One thing found: some lenders report a Puerto Rico municipio but no state, so the Data Browser's state total leaves those loans out (51 of the loans
  made in 2023, $6.8 million; 315 rows over 2018-2025). `credit.py` now adds them, so the municipios sum to the Data Browser's own county totals and
  Puerto Rico's total includes them; the correction is in the corrections list.
- **Health, under way 2026-12-07** (66 series: 57 with facts, 5 with no published figure, 4 waiting; 114 facts). CDC's heart disease and
  stroke atlas (data.cdc.gov); Medicare enrollment, five Provider Data Catalog lists and the Medicare Part D opioid prescribing rates (data.cms.gov); HRSA's health center sites and shortage-area
  files; the ACS 2020-2024 and 2018-2022 (B27010); the Registro Demográfico's registered deaths with the Census Bureau's population by age, counted and
  age-adjusted by the check's own code; and the NPPES file of November 2026. The distances and drive times to care have no published figure (the
  observatory routes them). All agree. Four things found: (1) HRSA renamed the values of its sites file in December 2026 ("Service Site", "Mobile"),
  which would stop `health_series.py` on its next refresh; it now reads both forms. (2) HRSA's shortage-area files no longer list Puerto Rico's facility
  designations, so the check of `docs/health.md` against HRSA's totals needs redoing at the refresh. (3) HRSA's count changed since the map read it
  (permanent sites 120 to 119, vans 35 to 33); the site facts use municipios whose counts did not change. (4) SAMHSA's site now refuses scripts, so the
  4 treatment facility series are not checked yet and Health is not finished; moving them to a source a script can read is its own change.
- **Education, finished 2026-12-08** (27 series, all with facts; 56 facts, 857 in all). The ACS 2020-2024 and 2018-2022 (B15002). NCES's
  own files rather than the Urban Institute's copy: IPEDS completions, directory and fall enrollment (2022-23 and 2023-24); the Common Core of Data
  school directory, membership and staff files for 2024-25 (and the directories of 2022-23 and 2023-24 for closures), placed by NCES's EDGE school
  locations. The Office for Civil Rights' own CRDC files for 2017-18 and 2021-22, read table by table from the ZIP. USAC's E-Rate entity list. All
  agree after two fixes. (1) NCES now keeps IPEDS files from 2023 on in a new folder (`ipeds/complete-data-files/`); the old folder that `degrees.py`
  read still serves the first release of 2023-24, one award short of the revision (Bayamón). `degrees.py` asks the new folder first; the correction
  is in the corrections list. (2) One school in the CRDC 2021-22 file is not in the Common Core of Data directory, and `school_conditions.py` left it
  out of Puerto Rico's figures as well as the municipios'; it now counts in Puerto Rico's (schools with a nurse 96.2% to 96.1%). The two test-score
  series: the US Department of Education's site still refuses scripts, but Puerto Rico's Department of Education, which gives the test, has its
  school results for 2016-17 ("Resultados de pruebas META-PR para cada escuela 2016-17", public domain) on the Instituto de Estadísticas' open data site. Every one of the 1,272 schools in
  the EDFacts file matches by its state school code (the CCD's `seasch`), and each school's reading share falls inside the range EDFacts gives it.
  Pooled by the students EDFacts says were tested, they give Puerto Rico 48.8% in Spanish and 32.7% in math, the map's figures; municipios differ by
  1 point or less in Spanish and 2 or less in math, because the map uses the middle of a small school's range. The facts (Puerto Rico, San Juan and
  Ponce) allow 0.5 points. The CRDC ZIP for 2021-22 has no
  chronic absence table, so the facts check 2017-18, whose ZIP carries one.
- **Environment, finished 2026-12-08** (35 series: 6 with facts, 29 with no published figure; 14 facts, 640 in all). EPA's TRI basic
  data file for 2024, its Facility Registry Service (current National Priorities List sites) and its LMOP landfill list, counted by the county each
  record names rather than by the site's point, so the municipio facts use places where both counts agree (the totals agree: 104, 18, 32 and 22). The
  Planning Board's 2015 land-use plan shapefile, read from its attribute table: all 156 urban and protected shares agree. The satellite, terrain,
  wetland and protected-area exposure series and EPA's area shares are worked out by the observatory and no publisher states them. The Risk
  Management Plan series has no published figure now: on 2026-10-17 EPA's registry marked 33 of Puerto Rico's 157 RMP records active, and since its
  reload of April 2026 it marks all 157 active. ECHO gives no RMP status and EPA's RMP Public Data Tool is offline. EPA's RMP database through 2025,
  released under the Freedom of Information Act (Data Liberation Project), has 32 Puerto Rico facilities not deregistered, so the October count
  stands; `conditions.py` keeps it while the registry states no status (docs/conditions.md). The daily freshness check did not report the change,
  likely because its saved answers start on 2026-11-24, after the change.
  The 28 explanations were left out of `facts.json` by the change that added the facts (pull request 124) and were added with Hazards.
- **Hazards, finished 2026-12-08** (123 series: 19 with facts, 104 with no published figure; 38 facts, 678 in all). CDC/ATSDR's SVI 2022 county file
  for Puerto Rico; FEMA's National Risk Index counties service (version December 2025; FEMA's download page now leads elsewhere); the Census
  Bureau's Community Resilience Estimates 2024; the US Drought Monitor's statistics by area for 2015; NOAA's Storm Events details file for 2025
  (Puerto Rico is state 99 in it, not 72). All agree. The exposure counts (flood zones, sea level rise, low-lying areas, storm surge), the facilities,
  students and roads in hazard areas, the residents cut off from hospitals, the night-time light after the hurricanes, and the counts of fires,
  landslides and earthquakes from points are worked out by the observatory and no publisher states them.
- **Infrastructure, under way 2026-12-08** (87 series: 50 with facts, 36 with no published figure, 1 waiting; 141 facts, 851 in all). The ACS 2020-2024
  and 2018-2022 (B25044, B28002, B25132); EPA ECHO's drinking water, wastewater, air, hazardous waste and all-programs searches; EPA's TRI file for
  2024; EIA-860M of October 2026 (sheet Operating_PR); the National Bridge Inventory 2025; FARS 2024; BTS T-100 and FAA enplanements for 2025; the
  2024 ferry census; LUMA's metrics workbook (December 2025 values); the Police's December 2022 report. All agree. Facilities are counted by the county
  code each publisher gives, not by their point, so the municipio facts use places where both agree; EIA leaves the county blank for the PREPA
  plants, which count in Puerto Rico's total only. ECHO and EIA-860M rebuild on their own every week, so their facts allow 10% before they stop a
  rebuild; the others are exact. The 6 broadband series (2026-12-08): a script written apart from the build (`docs/analysis/broadband-2026-11/fcc_recount.py`,
  run in GitHub Actions by a tag `broadband-facts-*` with the project's FCC account) recounts the FCC's Puerto Rico location files of the four June
  releases; every count and share of Puerto Rico and the 78 municipios agrees exactly with the published file, including the June 2026 files the FCC
  republished on 2026-11-24. The FCC's own summary files are not a check: they count housing and business units, not locations. The FCC republishes a
  release as challenges settle, so these facts allow 1% for counts and 0.5 points for shares. `uber_listed` waits: Uber's page builds its list of cities
  in the browser, so a script cannot read it.
- **Communities, finished 2026-12-08** (28 series: 13 with facts, 15 with no published figure; 32 facts, 837 in all). The election commission's
  general canvass of 2024 and 2020 (governor's ballot: registered voters, ballots, turnout), the National Park Service's list of National Register
  properties of 22 May 2026, the Planning Board's Comunidades Especiales service and Hunter College's Risk and Vulnerability Indicators service. All
  agree. The map reads the National Register's map service, which rebuilds on its own every 30 days, so those facts allow 10%: the list has 345
  listings with a public address in Puerto Rico and the map 342. The original vulnerability index is published by barrio only, so its facts point at
  two barrios (`at.level`); all 901 barrios agree with Hunter College's service in all seven areas. The distances to essentials, the updated index and
  the ballots for each 100 adults are the observatory's own.

Not used: Hugo's 1989 report is not at the NHC address of the others, and Marilyn's 1995 report is a scanned image with no text. OGP's budget site and
the Census API refused automated reading on 2026-12-05 (the API now asks for a key); the facts use OGP's sheet and the Census Bureau's files instead.

## 12. Monthly spot check

Decision 122, step 3. The rules (section 10) and the facts (section 11) cover what was chosen in advance; the spot check covers any published figure.
On the page: the table "Monthly spot check" in the section "Data checks".

| Piece | What it does |
|---|---|
| `tests/spot_check.js draw YYYY-MM` | Draws the month's 20 values and writes `dictionary_src/spot_checks/YYYY-MM.json`. A month is drawn once: the script refuses to draw over a file that exists. |
| `dictionary_src/spot_checks/YYYY-MM.json` | The record of the month: the seed, the date drawn, each value (dataset, source, place, year, value) and, once reviewed, each result, the date reviewed and the reviewer's role. |
| `tests/spot_check.test.js` | Every month file is valid; the draw is repeatable, never takes a series twice and gives only published values; over a year every source is drawn. |
| `data_checks.json`, `spot` | What the page shows: the latest month, with labels, places and source links. |

**The draw.** The seed is the month's digits (2026-12 gives 202612) and the generator is mulberry32 (`site/js/core/stats.js`, `prng`), so anyone can
repeat a draw from the same files. The values come from the series the map loads, each with its dictionary entry's first source (596 series with a municipio or island value, 80
sources, on 2026-12-05; the WCRP index is by barrio only and is not drawn). First, up to 8 sources not drawn in the 12 months before give one series each; then series are drawn at random, those the
site features (the Data Catalog's headline figures and views) three times as often as the rest, no series twice. One value of each
series is drawn evenly from every place and year that has one. With 80 sources and 8 a month, every source is drawn at least once a year. Every
series once a year would need 596 values a year, against 240: the rotation is by source instead.

**The review.** A staff member who did not build the dataset opens each source, finds the place and year and marks the value:

- `right`: the source gives the same figure, or the figure the definition says follows from it;
- `wrong`: it does not. Report it as an issue in the observatory's GitHub repository and put the issue's link in `issue`;
- `cannot_tell`: the source does not show it (for example, a figure the observatory works out from two sources). Say why in `note`.

Then fill in `reviewed` (the date) and `reviewer_role` in English and Spanish, never a name, and run `node tests/data_checks.js`. The check refuses a
wrong value without its report, a reviewed month with values left blank, and a role that looks like a name. A wrong value fixed later goes to the list
of corrections. Estimate (not measured): 30 to 45 minutes a month.

**First month.** 2026-12, drawn 2026-12-05: 20 values from 17 sources, not yet reviewed.

## 13. Reports and corrections

Decision 122, step 5, decisions (d) and (e). The project lead chose (2026-12-05) that reports of a wrong figure go to the data audit, not to a mailbox:
they are public GitHub issues of this repository, and the corrections they lead to are listed in the Data checks section.

| Piece | What it does |
|---|---|
| `.github/ISSUE_TEMPLATE/wrong-figure.yml` | The form, in English and Spanish: the page, what the observatory shows, what the source says (with a link), anything else. The title starts with "Wrong figure:". It warns that the report is public. A GitHub account (free) is needed to send it. |
| `site/js/common.js`, `reportLink()` and `addReport()` | The link "Report a wrong figure". It opens the form with the title (the figure's name) and the page's address filled in. `addReport` puts it at the end of every map pop-up, 2D (`app.js`, Leaflet's `popupopen`) and 3D (`twin3d.js`, `popup()`). |
| `site/js/core/knowledge_more.js`, `foot()` | The link in the foot of every published Knowledge page, after "How to cite this page". |
| `dictionary_src/corrections.json` | The public list: one entry per correction of a published figure or of how it is worked out, oldest first: the date it went live, the figure (linked to its dictionary entry when it has one), what it was, what it is now, how it was found and the pull request or issue that fixed it, in English and Spanish. |
| `data_checks.json`, `corrections` | What the page shows, newest first. `node tests/data_checks.js --check` refuses an entry without a date, both languages or its change. |

**When a report comes in.** A person compares the figure with its source and answers on the issue. Right figure: say where the source
shows it and close the issue. Wrong figure: fix it in a pull request that links the issue, then add an entry to `corrections.json` in the same pull
request, with the issue's link in "found" if it helps the reader and the pull request in "change". The spot check (section 12) and the facts (section 11)
add their corrections the same way.

No label is created for these issues: the title prefix finds them (the page links that search). A label needs the repository's owners.

The Data checks section loads after the page is ready (`js/datachecks.js` and its Spanish module): with the reports and the corrections it is 6.3 KB compressed, so its budget (`dictionary_src/routes.json`, `deferred_kb`) went from 6 to 8 KB on 2026-12-05. The link's code in `common.js` put the Energy page 0.1 KB over its 37 KB of scripts; that budget went to 38 KB.

**First entries (2026-12-04 and 2026-12-05):** the storm distance and category (PR #77), the Federal Audit Clearinghouse figure per resident for
Puerto Rico (PR #76), the three fixes of the data checks (PR #83: Puerto Rico's electricity sales in 2022, the busiest road, rent change and Uber
listings) and the BLS unemployed and employed counts (PR #84).

## 14. Data standards

The standards themselves, with the rules that are not measured here (margins of error, small numbers, money, names of files, languages)
and the catalog in DCAT, are in `docs/data-standards.md`. This section is how the twelve measured ones are checked and shown.

Decision 135, step 2 (the plan is `docs/data-standards-plan-2026-12.md`; the dictionary group "Data standards" explains each standard to users). On the page: the
section "Data standards" (`#standards`), after the data checks.

| Piece | What it does |
|---|---|
| `tests/data_standards.js` | Measures the twelve standards on every published JSON and GeoJSON file (235 on 2026-12-11) and on every series the map's engine loads (658). `node tests/data_standards.js` writes `site/data/data_standards.json`; `--check` fails when a file breaks a required standard with no stated reason, when a stated reason matches nothing, or when the file is not current; `--list` prints what was found. |
| `dictionary_src/value_status.json` | The one list of value statuses (step 6): each status with its SDMX code, its name and meaning in both languages, `blank_reasons` (each series' `noValue` tied to a status; a reason with none fails `--check`) and `series_marks`. The row of standard 8 shows how many series have blanks, how many say why, and the list with the number of series that take each status (`#value-status`). |
| `dictionary_src/standards_exceptions.json` | The files that differ from a required standard, in groups: the standard, the reason in English and Spanish, and the items (`"file: part"`, or `"*: part"` for a part that every file may have). A group with `"ok": true` and a `note` holds items a person reviewed that do not break the standard (a field of transit operators named after towns); the page does not show those. |
| `site/data/data_standards.json` | What the page shows: each standard with its name and what it asks in both languages, how many files, series or records meet it, and the files that differ under each reason. It holds no values, so a refresh that breaks no standard leaves it as it is; `changed` is the date the results last changed. Contract record `data_standards` (`system.docs`). |
| `site/js/datastandards.js` | The page's section. `datamgmt.js` loads it after the page is ready, with its Spanish module `standards` (`i18n_src/es/datastandards.json`); route `datamgmt` lists both under `deferred` and the file under `later`. |
| `tests/data_standards.test.js` | Runs the check on the published data; tests each detection on small files, the matching of reasons, and the page's helpers. Part of `node --test tests/*.test.js`, so every pull request runs it. |

**Two kinds of standard.** All twelve are **required** since 2026-12-15 (five were on 2026-12-11; the others since the step of the plan that added what they need: steps 3, 4, 5, 7, 8 and 9): a file that breaks one fails its pull request
until it is fixed or its reason is stated (decision (d) of the plan, taken as recommended). A new standard may start as **counted**: the check counts how
many files or series have the field it needs and stops nothing, until a step adds the field everywhere.

| # | Standard | Kind | What the check reads | 2026-12-11 |
|---|---|---|---|---|
| 1 | Places are joined by code | required | A field names municipios when nine in ten of its values (five rows or more) are one of the 78 names, without accents or capital letters. The same list of records must then carry a field of GEOIDs, as text, of one length. Lists side by side, objects keyed by name and rows stored as lists are read the same way. The `notes` of a file are for readers and are not judged. A file keyed by names counts as coded when each value carries the code. Since 2026-12-14 every file carries it (`place_codes.py`); the items left are reviewed: transit operators, LUMA's districts, and a land-use table keyed by the names whose codes sit in the list beside it. | 143 of 143 files that name municipios |
| 2 | Boundaries have a year | required since 2026-12-13 | `geography.boundary_year` in the contract record of a file with Census areas, or of shapes joined to them (`joins_to`): 2020, the year of the crosswalk's areas. `contract.py` stops a record without it. | 130 of 130 records |
| 3 | Each figure states its kind of period | required since 2026-12-12 | `Core.time.faults` on each series: its time type; the kind of year (calendar, Puerto Rico fiscal, federal fiscal, school) when a year names its periods; the date of a snapshot, in ISO 8601 (`docs/engine.md`, "Time"). | 380 of 658 series (658 of 658 on 2026-12-12) |
| 4 | Dates are written one way | required | The top-level fields `built`, `generated`, `generated_at`, `snapshot_built`, `updated`, `as_of`, `asof`, `vintage`, `accessed`, `retrieved` and `release`: text in ISO 8601 (`YYYY`, `YYYY-MM`, `YYYY-MM-DD` or a date and time; a month is 01 to 12, so a school year `2024-25` is not a date). The date a file refers to is in `as_of`: a file with `vintage` and no `as_of` breaks the standard (since 2026-12-13). | 233 of 238 files |
| 5 | A count says what it counts | required since 2026-12-13 | The dictionary entry of each series (its `dictId`) points to a unit of the one list, `dictionary_src/units.json` (`unit_id`); a count, a rate per 100,000 or a ratio also says what it counts (`counts`). `dictionary.py` stops when a variable's unit text points to nothing in the list. | 658 of 658 series |
| 6 | Dollar figures say which dollars | required since 2026-12-13 | The field `dollars` of the dictionary entry of a dollar series: `nominal` (dollars of each year, as reported), `acs_window_end` (dollars of the last year of a survey window), `assessed_1957` (the CRIM's 1957 values) or `unstated` (the source does not say). | 75 of 75 series |
| 7 | Each figure has a value type | required | `count`, `rate`, `total$`, `level$`, `ratio` or `level`. | 658 of 658 series |
| 8 | Missing values are blank, not a code | required | No Census survey code (-222222222 to -999999999) anywhere, and no number made of nines (9999, 99999, 999999, 9999999, -999, -9999) that repeats ten times or more outside a geometry. | 190 of 192 files |
| 9 | Lists of classes name their revision | required | The lists of classes in `dictionary_src/classifications.json` (step 7, 2026-12-14): each names its source and the revision the source states, or the stated reason it has none. | 27 of 99 |
| 10 | Files use standard formats | required | Field names of records in lower case with underscores (a key made of digits is a year or a code); GeoJSON with no reference system other than WGS 84, six decimals at most, and longitude before latitude. | 136 of 192 files |
| 11 | Files describe themselves | required since 2026-12-15 | A file states at its top when it was built (`built`) and its sources (`sources`, `source` or `source_ids`); `source_ids` are those of its contract record. `header.py` writes what is missing. | 100 of 192 files; 201 of 206 on 2026-12-15 |
| 12 | Sources say how they differ | required since 2026-12-15 | Each subject of `dictionary_src/comparisons.json` names two sources or more, each with a `lineage` in its source record; says what differs; has its dictionary entry (`compare.<id>`, `comparisons.py`); and each entry it names exists, shares a source with it and links back to it. | 23 of 23 subjects (until 2026-12-14 the standard counted source records with `authority` or `lineage`: 10 of 169 source records (89 of 169 on 2026-12-13; 91 of 174 on 2026-12-14; 91 of 175 with the dams; 93 of 177 with HUD's assisted properties and USDA's rural rental projects; 95 of 179 with HUD's Qualified Census Tracts and the CDFI Fund's low-income communities); 96 of 180 with OpenFEMA's Housing Assistance data; 97 of 181 with USAC's E-Rate requests) |

Files of the domains `system.docs` and `system.tools` (the registry, the catalog, the results of the checks) are measured for dates only: they hold texts and
settings, not figures. That is why standards 1, 8, 10 and 11 count 192 files and standard 4 counts 235.

**When the check fails.** Fix the file in its build script. When the difference has a sound reason (a publisher's field name that a user needs to match the
publisher's documentation; a code the file itself names), add the item to `standards_exceptions.json` under an existing reason or a new one, in both languages,
then run `node tests/data_standards.js` and commit `data_standards.json`. A reason is for users: it says what differs and what to do about it, not who decided it.
When a file is fixed, its item becomes stale and the check asks to remove it.

**First run (2026-12-11).** No file was changed. The check found, and the page lists with reasons: 15 files that identify municipios by name with no code
(18 fields); four files whose date of the data is a five-year range or a number; two distance fields that hold a code or a cap (99,999 in `place_access.json`,
9,999 in `population_blocks.json`); and 56 files with field names that are not in lower case with underscores (51 series files with settings the map reads by
name, six files with the publisher's field names, one with two added fields written like the publisher's). Steps 5 to 7 of the plan close them; step 6b (2026-12-14) turned the two distance codes into blanks with a status. Numbers that look
like codes and are not were reviewed and left: -99 is a longitude in the hurricane tracks, and the few single values of 9,999 or 999,999 are real figures, which
is why a number made of nines counts only when it repeats ten times.

**Weight** (`python budget.py`, 2026-12-12, compressed). The section loads after the page is ready, like the data checks: route `datamgmt` lists
`js/datastandards.js` (2.2 KB) and its Spanish module (1.2 KB) under `deferred`, and `data_standards.json` (4.8 KB) under `later`. With them the scripts the page
adds after it is ready are 10.5 KB, so `deferred_kb` went from 8 to 11. Before the page is ready, the section adds its heading, its link in the list of sections
and two Spanish strings: scripts 36.0 of 36 KB (36,831 bytes; the check trips above 36,915), and `registry.json` gained the row of `data_standards.json`
(data 39.2 of 40 KB with the licenses file of the same day). The script line is full: the next string on this page needs room made or the budget raised.
