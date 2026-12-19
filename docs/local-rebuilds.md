# Rebuilds that run on a person's computer

Most sources are rebuilt by GitHub's servers (`docs/automation.md`). The ones below are rebuilt on a person's computer, because the download is
too large or too slow for a clean server, the source refuses servers, the file holds one row for each person, or a person must read the new
figures before they are published. This runbook lets someone other than the project lead do it (`docs/governance.md`, rule 4.8).

## 1. What the computer needs

- Git, the GitHub command line (`gh`) and an account with write access to the repository.
- Python 3.12 with `pip install -r requirements.txt`. Some rebuilds need a program outside Python: `pdftotext` (from Poppler) for the
  Planning Board's investment program, the police reports and the Energy Bureau's orders. An Energy Bureau order that is a scanned image also
  needs `pip install pypdfium2 rapidocr-onnxruntime` (`docs/electricity-bill.md`).
- Node.js 22, for the browser-code tests.
- About 6 GB of free disk for the downloads (`cache/`, below), more for the full build.
- The credentials the rebuild reads, as environment variables. One is used only by local rebuilds: `FAC_API_KEY`, the api.data.gov key of
  the Federal Audit Clearinghouse. Without it the public demonstration key is used, which allows about ten calls an hour. The register of
  credentials (`dictionary_src/credentials.json`) lists every credential, the role that keeps it and its guide. Never put a value in a file
  of the repository.

## 2. Where the downloads are kept

Every builder keeps what it downloads in `cache/` at the root of the repository. Git ignores that folder: the raw downloads are not in the
repository and are not backed up by it. A rebuild with an empty `cache/` downloads everything again, which works for every source that is
still online; a source whose earlier files are gone can only be rebuilt from a kept copy.

Today the downloads are on the project lead's computer, about 5.6 GB on 2026-12-11, some working files included. Where FPR keeps them, and for
how long, is a decision of FPR (`docs/governance.md`, section 7): it needs a place FPR backs up and a check that each source's terms allow
keeping a copy.

## 3. How to run one

1. Start from the latest published branch: `git switch main && git pull`, then `git switch -c data/<unit>-<date>`.
2. Run the command of the unit in the table below. A command with `--refresh` downloads the newest release; without it, the build uses the
   files already in `cache/`.
3. Read what changed: `git diff --stat`, and the figures of any page the table's last column names.
4. Run the checks the Tests workflow runs: `python -m unittest discover -s tests`, `node --test tests/*.test.js`, `python contract.py`,
   `python i18n.py --check`, `python registry.py --check` and `python catalog.py --check`. A rebuild that changes a register also needs
   `python dictionary.py` and `python registry.py`.
5. Open a pull request. A refresh that brings a new year of data needs a fresh reading of the source's terms (`python source_terms.py`). A
   pull request that changes a file of rule 4.8 needs a second person's approval.
6. After the merge, the daily issue "Data freshness" stops listing the release.

## 4. The rebuilds

Each unit is one command. The schedule of every source, local or not, is in `docs/automation.md`, part 2; this table comes from the same file
(`refresh/sources.json`).

<!-- local:start (python freshness.py --runbook) -->
| Unit | Sources | Command | Why on a computer |
|---|---|---|---|
| `act60` | Act 60 annual reports and quarterly evidence review | Check https://senado.pr.gov/informes-agencias and DDEC, Hacienda, GAO, CPI and ACS releases. Follow docs/analysis/act60/review.md and run python docs/analysis/act60/make_page.py | Compare tax years and reporting populations before adding results. |
| `education` | NCES schools (Urban Institute mirror); IPEDS colleges (Urban Institute mirror) | python education_series.py (where cache/education holds the earlier years) | On a clean runner it downloads every school year from the Urban Institute's API, which timed out (HTTP 524) after 13 minutes in a test on 2026-10-15. |
| `care` | HRSA health center sites; CMS facility lists | python care_series.py --refresh | It needs cache/network/census_blocks_ids.json, which only the full build makes (test on 2026-10-15). |
| `economy` | BLS QCEW jobs and pay; BLS unemployment (LAUS); BLS consumer prices (CPI); USAspending federal awards; OpenFEMA assistance; Federal Audit Clearinghouse single audits; CDFI Fund New Markets Tax Credit public data release | python economy_series.py (delete the source's cache files first; see the source's note), then python federal_awards.py (federal money by function for the Public spending page), python federal_outlays.py --refresh (federal grants and contracts obligated and paid out), python unused_funds.py --refresh (federal grants that ended with an unpaid balance), python taken_back.py --refresh (federal grant money taken back), python cdbg_dr.py (disaster recovery subawards by municipio), python fema_pa_stage.py --refresh (FEMA Public Assistance by stage and age), python cdbg_regular.py (HUD's yearly CDBG by municipio) and python public_money_need.py (the Disaster funding and need page reads the FEMA series and the two CDBG files); then python money_layers.py (the Public money per resident map layer reads these files) | — |
| `housing` | Census ACS 5-year; Census population estimates (PEP) | python housing_series.py, python economy_series.py, python small_area.py, python women_labor.py, then python wcrp_rvi.py (the WCRP rebuild reads acs_barrio.json) | — |
| `police` | Police Type I crimes (December reports) | python economy_series.py --police --refresh | — |
| `build` | FEMA flood hazard areas; USGS protected areas (PAD-US); DRNA protected natural areas inventory (Áreas Naturales Protegidas 2024); FAA airports (NTAD); NOAA hurricane tracks (HURDAT2) | delete the source's cache file, then python build.py (the full build, about 3 GB of downloads) | — |
| `places` | Overture Maps places | python places_refresh.py --download (downloads the newest Overture places, about 130 MB, and rebuilds only the place files; the flood zones and the land-use plan are read from cache/, about 1.3 GB, downloaded when missing). Then python places_privacy.py --check and python places_refresh.py --check, node tests/browser/golden_places.js (the place counts in the golden file of the map engine), python learn.py, the page of the Tourism supply area, i18n.py, dictionary.py, catalog.py and registry.py, python businesses_hex.py (businesses by hexagon, from the same download), and the tests (docs/overture-licences.md lists the steps). A person reads the new places against docs/places-privacy.md and Overture's attribution page against docs/overture-licences.md before publishing. | New listings can be private homes or sensitive sites, which the patterns of places_privacy.py do not always catch, and a new contributor can bring another licence. Both are read by a person. |
| `exposure` | NOAA sea level rise; NOAA NHC storm surge maps (SLOSH MOM, Puerto Rico) | python exposure.py --refresh | — |
| `osm` | OpenStreetMap roads and places (Geofabrik) | python roads.py, python gazetteer.py, then python build.py --refresh-network; python facilities.py --refresh osm (police stations); python community_assets.py --refresh townhall (city halls); python power_lines.py --refresh (transmission lines) | — |
| `wcrp` | WCRP Risk and Vulnerability Indicators (ArcGIS, PlanningCDBG) | python wcrp_rvi.py --refresh | WCRP is a HUD CDBG-DR program: its files wait for Finance and Compliance review (HANDOFF), so a rebuild is run and reviewed by a person, never merged by itself. |
| `spending-pica` | Planning Board four-year investment program (PICA) | python pica.py --refresh (needs pdftotext from poppler); then python money_layers.py (the Public money per resident map layer reads these files) | The program is a PDF read with pdftotext, which the clean runner does not have. |
| `inflation` | DTRH consumer price index of Puerto Rico; Cleveland Fed inflation expectations; Philadelphia Fed Survey of Professional Forecasters; Census ACS 1-year (median household income) | python inflation.py --refresh, then python docs/analysis/inflation-2026-11/make_page.py (the page's figures are written into it) and python i18n.py; raise js/i18n.js ?v= on inflation.html when its Spanish bundle changes | The page's text carries the latest month's figures, so a new month rewrites the page and its Spanish bundle, which a person checks before it is published. |
| `essentials` | (no source of its own) | python essentials.py --refresh (downloads the newest Overture places, about 130 MB, and Geofabrik's Puerto Rico extract, about 75 MB; the OpenStreetMap check needs osmium) | — |
| `degrees` | NCES IPEDS completions | python degrees.py --refresh (downloads two IPEDS ZIP files a year, about 10 MB each, from NCES) | — |
| `school_conditions` | Civil Rights Data Collection (Urban Institute portal) | python school_conditions.py --refresh (Puerto Rico's all-students rows of three CRDC files a year from the Urban Institute's portal) | — |
| `proficiency` | EDFacts state assessments (Urban Institute portal) | python proficiency.py --refresh (Puerto Rico's all-students rows of the EDFacts assessment file, one a year, from the Urban Institute's portal) | — |
| `providers` | CMS NPPES monthly full file | python providers.py --refresh (downloads the newest NPPES monthly file, about 1.1 GB, and keeps Puerto Rico's counts) | — |
| `hexgrid` | (no source of its own) | python hexgrid.py (no network: the census blocks, the building cache, flood.geojson and the caches of heat.py, vegetation.py and slope.py; run it after those) | — |
| `netmig_age` | (no source of its own) | python netmig_age.py --refresh (reads three Census Bureau CSV files, under 1 MB, and the UN's life tables, about 160 MB streamed and filtered to Puerto Rico) | — |
| `jobs_reach` | (no source of its own) | python jobs_reach.py --refresh (reads the Census Bureau's commuting flows, about 6 MB; needs scipy and the Overture places of cache/essentials; about 20 minutes) | — |
| `commute_roads` | (no source of its own) | python commute_roads.py (no download: reads the caches of jobs_reach.py, roads.bin, population_blocks.json and traffic_roads.geojson; needs scipy and shapely; about 10 minutes, or seconds with --reuse to redraw from cache/commute_roads/model.npz) | — |
| `cutoff` | (no source of its own) | python cutoff.py (no download: reads roads.bin, flood.geojson, bridges.geojson, gazetteer.json and wcrp.geojson, and the census block cache; about a minute) | — |
| `upstream` | (no source of its own) | python upstream.py --refresh (reads EPA's wastewater plants and USGS's drainage areas, a few seconds; the rest is published layers and the census block cache) | — |
| `health_conditions` | CDC BRFSS prevalence data | python health_conditions.py --refresh (two Socrata reads from data.cdc.gov, about 15 MB; no key) | A new survey year changes the page's headline figures, which a person reads before they are published. |
| `heart_stroke` | CDC heart disease and stroke death rates by county | python heart_stroke.py --refresh (finds CDC's datasets in data.cdc.gov's catalog and reads Puerto Rico's rows, under 1 MB; no key) | A new 3-year window changes the figures of the Health conditions page, which a person reads before they are published. |
| `deaths_cause` | (no source of its own) | python deaths_cause.py --refresh (two CSV files of death records, about 90 MB, and two Census Bureau population files; no key). The records stay in cache/deaths/: only counts are published. | The file has one row for each person: it is read on a person's machine, never in a public runner, and a person reads the counts before they are published. |
| `cancer_types` | NCI State Cancer Profiles | python cancer_types.py --refresh (about 125 small CSV tables from statecancerprofiles.cancer.gov, half a second apart; no key) | A new five-year period changes the figures of the Health conditions page, which a person reads before they are published. |
| `turnout` | (no source of its own) | python turnout.py --refresh (79 small XML files for each general election from the election commission's results sites, and two Census Bureau population files; no key) | A general election every four years: a person adds the new canvass to EVENTS in turnout.py and reads the figures before they are published. |
| `air_travel` | BTS T-100 Segment (All Carriers) | python air_travel.py --refresh (one form post a year to TranStats, the last two years again; about 40 to 80 KB a year; no key) | The download is a form on TranStats, not tried from GitHub's servers; a person reads the new month's figures before they are published. |
| `substance_use` | CDC provisional drug overdose death counts; CDC U.S. Chronic Disease Indicators | python substance_use.py --refresh (four Socrata reads from data.cdc.gov and two Census files, about 3 MB; no key) | A new month changes the page's headline figures, and CDC revises earlier months, which a person reads before they are published. |
| `ssi_gap` | (no source of its own) | python ssi_gap.py --refresh (two ACS 5-year tables, C18130 and B01003, read in byte ranges from the Census Bureau's summary files with acs_small.py; no key) | A new ACS window moves every municipio's share; a person reads the new split before it is published. A new actuary letter is a code edit (LETTER in ssi_gap.py). |
| `substance_deaths` | (no source of its own) | python substance_deaths.py --refresh (the same two CSV files of death records that deaths_cause.py reads, about 90 MB, and the Census Bureau's population by age; no key). The records stay in cache/deaths/: only counts are published. | The file has one row for each person: it is read on a person's machine, never in a public runner, and a person reads the counts before they are published. |
| `opioid_prescribing` | CMS Medicare Part D opioid prescribing by geography | python opioid_prescribing.py --refresh (one data.cms.gov API read, about 1 MB; no key) | A new year changes the page's headline figures, which a person reads before they are published. |
| `legislative_districts` | (no source of its own) | python legislative_districts.py --refresh (three Census Bureau shapefiles, a few MB, the House's list of representatives and the Senate's list and pages of senators; no key) | The legislators' names, e-mail and telephone change when a seat changes; a person reads the differences the build lists before they are published. |
| `birds` | eBird Observation Dataset through GBIF; USFWS ECOS species with a range in Puerto Rico; GBIF bird records of Puerto Rico (licences) | python birds.py --refresh (GBIF facets and the ECOS list, keyless; about 800 requests, a few minutes, GBIF slows a burst with 429s that the script retries), then python birds_hex.py --refresh (every eBird record of the five years, about 3,400 pages of 300, about 30 minutes) | A new eBird edition reaches GBIF once a year; a person reads the new figures and the privacy checks (birds.py --check, birds_hex.py --check) before they are published. |
| `ptax` | CRIM property tax rates (certified table of the fiscal year) | add the new year's 78 rows to crim_tax_rates.csv (the CRIM posts a scan: see docs/property-tax.md), then python economy_series.py --ptax | The CRIM's table is a scanned page with no text layer: a person transcribes it and the build checks the sums. |
| `vital` | ASES enrollment in Plan Vital and Platino (monthly Excel report) | python economy_series.py --vital --refresh (then read the list of files it could not read) | ASES changes the layout of the Excel file from month to month. The build uses a file only when its 78 municipios add up to its own total; a person reads which files failed before publishing. |
| `audits` | Comptroller audit report list (municipal branch) | python economy_series.py --audits --refresh | The list takes about 142 requests to the Comptroller's site, ten rows each: run it by hand once a year, not on a schedule. |
| `muni` | Comptroller municipal statistics (workbook Banco Central Municipios) | python economy_series.py --muni --refresh | The Comptroller replaces one workbook about once a year and can move its columns. The build stops if a heading is missing; a person reads what changed before publishing. |
| `crece` | Department of Education school profile: CRECE results by municipio | python economy_series.py --crece --refresh (after adding the new year to YEARS in crece_results.py); then python crece_layers.py (the CRECE test results map layer reads the series) | A new school year is added by hand: a person checks that the site holds it for the 78 municipios and that the island agrees with the Department's report. |
| `federal_civil` | Federal Judicial Center Integrated Database: civil cases | python federal_civil.py --refresh (one file of 333 MB from the Federal Judicial Center; no key), then python docs/analysis/federal-civil-2026-12/make_page.py and python i18n.py | The file is large and the page's text quotes its figures: a person reads the new counts before they are published. |
| `landcover` | Impact Observatory 10 m land cover (yearly maps) | python landcover.py --year <new year> (reads the year's two maps over Puerto Rico; several years can run at once), then add the year to YEARS in landcover.py and run python landcover.py (no network for the years already counted); a new version of the maps means every year is read again | Impact Observatory adds a year each January; a person adds it to YEARS after reading the release notes, and reads the build's checks (built area, trees, clouds, cover) before publishing. |
| `treeloss` | Hansen Global Forest Change (yearly tree cover loss) | set VERSION and LAST in treeloss.py to the new release, then python treeloss.py (downloads about 14 MB) and python treeloss.py --landcover (needs the cache of landcover.py) | Each release has a new address and can change earlier years; a person reads the release notes and the build's checks before publishing. |
| `electricity_bill` | Energy Bureau orders on the bill's factors (NEPR-MI-2020-0001); EIA Electric Power Annual (Puerto Rico tables 12.1 to 12.4); EIA Brent spot price, monthly | python electricity_orders.py (reads the Energy Bureau's case pages and downloads its new orders; no key; needs pdftotext, and for a scanned order pip install pypdfium2 rapidocr-onnxruntime), then python electricity_bill.py --refresh (five EIA Excel files and the Brent file, about 120 KB; no key), python docs/analysis/electricity-bill-2026-12/make_page.py and python i18n.py | The factors are read from the PDF of each new order, which can be a scanned image: a person adds the order's reference bill to REFERENCE in electricity_bill.py, which the build must match, before publishing. |
| `colleges` | (no source of its own) | python colleges.py --refresh | The Urban Institute's API often times out, and hangs on a year it does not have yet (HTTP 524 after two minutes on 2026-12-14); a person runs it and reviews the diff. |
| `closed_schools` | (no source of its own) | python closed_schools.py (where cache/facility_exposure holds the school directory of each year from 2010) | On a clean runner it downloads fifteen school years from the Urban Institute's API, which times out (see the unit education). |
| `school_measures` | (no source of its own) | python school_measures.py --refresh (after facility_exposure.py, whose Public schools layer gives the schools and the points) | It must be read for the same year as the Public schools layer, which a person rebuilds, and the Urban Institute's API often times out (see the unit education). |
| `private_schools` | USAC E-Rate requests (private schools) | python private_schools.py --refresh (reads USAC, and the Overture places that places_refresh.py --download left in cache/), then python private_schools.py --review (lists the schools with no pin and the nearest names, for a person to add the sure pairs to SAME) | The points come from the Overture download of the places unit (about 130 MB), and a person reads the pairs of names that differ. |
| `library_points` | (no source of its own) | python facilities.py --only usac (reads USAC, and the Overture places that places_refresh.py --download left in cache/), then python library_points.py --review (lists the libraries with no point and the nearest names, for a person to add the sure pairs to SAME), then python facility_exposure.py and python essentials.py | The points come from the Overture download of the places unit (about 130 MB), and a person reads the pairs of names that differ. The automatic run of the unit facilities keeps the published points and renews the list and the counts. |
<!-- local:end -->

## 5. Continuity

Rule 4.8 asks for a backup person who can do every rebuild of this table and holds, or can obtain, the credentials it needs. FPR names that
person; the repository names roles, never people. FPR has not named one yet.
