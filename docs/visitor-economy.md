# Visitor economy: the results of FPR's VEP model

The Knowledge Area page `visitor-economy.html` shows the results of Foundation for Puerto Rico's Visitor Economy Performance (VEP) model. The model runs in
Microsoft Fabric and is refreshed every month. `visitor_economy.py` copies its results into `site/data/visitor_economy.json`; the page reads that file.
HANDOFF decision 116.

## What the page shows

The page has the tabs of the model's report "VE Output", without its two notes tabs.

| Report tab | Page section | Result tables read |
|---|---|---|
| VE Annual | Headline figures; 2 · Where visitors stay | `lodging_model_yoy` |
| Visitors & Spend Trend | 1 · Visitors and spending over time | `visitor_arrivals_spend_trend`, `growth_option_visitors`, `growth_option_spend` |
| (no report page yet) | 4 · By tourism region | `ve_regions_yoy` (notebook `16_ve_regions`) → `visitor_regions.json` |
| VE Annual by Region | 4 · By tourism region, "The East study" | `ve_region_yoy` |
| Job Impact | 5 · The jobs that spending supports | `job_impact_summary_txt`, `job_impact_table`, `job_impact_multipliers_txt`, `job_bls_wages_txt` |
| GDP and GNI | 8 · Contribution to GDP and GNI | `gdp_gni_summary_txt`, `gdp_gni_table` |

**Same format as the report (Francis, 2026-12-24).** The cards, tables and words follow "VE Output" as published in Fabric: cards with a colored bar on
the left in the report's colors (`card()` in `js/visitor_economy.js`), the "Visitor Spend Model" table with the report's ten rows and five columns under a dark
blue band (green for the East), and the Job Impact and GDP and GNI tables with the report's titles and columns (`fbTable()`; styles `.fb-*` in
`css/visitor_economy.css`). The trend chart already copies the report, two axes included, and must not be split or restyled. Left out on purpose: the
restricted report pages (VE Annual All Regions, Job Impact East) and the report's own mistakes (the trend subtitle says 2004, a note names a "Growth
Scenarios" page that does not exist, and the Job Impact notes page gives 71,565 jobs where its card gives 71,514; the page uses the card's figure, which the
result table holds). The page's own additions (regional estimate, daily spending, air passengers, places to stay) stay as they were.

Francis added three things on 2026-12-02, and asked that nothing else of the model be shown:

| Addition | Page section | Read from | File |
|---|---|---|---|
| Daily spending by category | 3 · What a visitor spends on in a day | `spend_output_composition` (a result table of the same model) | `visitor_economy.json` (`spend`) |
| Air passengers by month, airport and origin | 6 · Arriving by air | `t_t100d_segment_silver` of the model "Passenger Data - BTS", summed by month, Puerto Rico airport and origin airport | `visitor_air.json` |
| Endorsed lodging by municipio, with the list | 7 · Places to stay | `gold_prtc_hotels` of the model "VEP Final Output Model" (the Tourism Company's room inventory; until 2026-12 it was read from "Hotel Pricing Model") | `visitor_lodging.json` (`endorsed`) |
| Non-endorsed lodging by municipio, with the list | 7 · Places to stay | `visitor_lodging_non_endorsed.csv` in this repository | `visitor_lodging.json` (`non_endorsed`) |

- **Air passengers** are public data (US Bureau of Transportation Statistics, T-100 segments). The airline is summed away. An origin with under 0.5% of an
  airport's passengers is added into `OTHER`; origins inside Puerto Rico are added into `PR` and left out of the island's total. The origin is the airport of
  the last flight, not where the trip began, and every passenger counts, visitor or resident.
- **Endorsed lodging** is the Tourism Company's published room inventory: name, kind, municipio and rooms. No license is stated for it (`unstated`).
- **Non-endorsed lodging** is FPR's own list, typed into a notebook of the model (table `dim_non_endorsed_hotels`, which no semantic model exposes). The file
  in this repository was copied from that table on 2026-12-02 with the name and the municipio only. **Its room counts are not published.** Until
  2026-12 they were placeholders; since then the model has a real count for 90 of the 109 places and leaves the other 19 blank (the model team, 2026-12-22). One place ("Hotel Villas del Abey") has no municipio
  in the list and is shown without one. To refresh the file, copy the table again, or add the table to the semantic model and read it there.

The page adds only arithmetic the reader can check: each group's share, spending per overnight visitor per day (the year's
spending without cruise passengers and day visitors, divided by visitor nights), and the projection the model defines (the current year grown by one of the
model's growth rates).

**No change from the year before** is shown for any figure of the model (since 2026-12-21). In 2026 the model began to use observed hotel prices and better
ranges of spending, so 2026 beside 2025 can look like a fall that did not happen. The air passengers of section 6 keep their change from the 12 months before:
airlines report them the same way every month.

**How to cite.** The line under the headline figures (`#veCite`) names the model, the year chosen and if it is a projection, the day the model was read (`read`
in the data file) and the public address, `https://observatory.foundationpr.org/visitor-economy.html`. Section 4 has two
more: one for the region selected (`#vrCite`, the estimate by region) and one for the East study (`#veRegCite`), because the East has two sets of figures and a
reader must know which one was used. Each has a button that copies it. They say "draft" while the Knowledge Area is in review:
remove that word, there and in the Sources note, when the review ends.

## The East has two sets of figures

| | The East study | The estimate by region |
|---|---|---|
| Result table | `ve_region_yoy` (notebook `15_ve_region_east`) | `ve_regions_yoy`, region `reg-mar` (notebook `16_ve_regions`) |
| Data file | `visitor_economy.json`, `region` | `visitor_regions.json`, `values.reg-mar` |
| Status | **The official figures for the East** | An estimate, for comparing the seven regions |
| Method | The East's own stay, non-resident share and hotel rates; the latest year scales the year before by the island's change | The island's figures divided among the regions with the island's averages, so the regions add up to Puerto Rico |
| Day visitors | Counted | Not counted: no source for the seven regions |

Never copy a figure from one set into the other, and never "correct" one to match the other. The page shows both side by side (`#vrTwo`, `twoSets()` in
`js/visitor_regions.js`), and all of it is worked out from the two data files, so a monthly refresh needs no edit.

**Why the page and the study once read 17.6% and 16.8%** (projection 2026, reviewed 2026-12-23 against the result tables of the model):

1. The page opened section 4 on the East with the *estimate by region*. The study was below it, in a closed fold. Both figures were right for their own table.
2. 17.6% came from an earlier run, with placeholder room counts for non-endorsed lodging. Since the real counts were loaded (2026-12-22) the estimate reads 17.1%.
3. What is left is method. In total the study is only $23.2 million below the estimate, but group by group they are far apart: hotels +$47.4 million, non-endorsed
   lodging +$94.0 million, day visitors +$138.4 million, short-term rentals −$291.9 million, family and friends −$11.0 million. The differences cancel out.

**The share of the island.** The model gives no share for the East: the page divides the study's spending by the island's. The study counts $138.4 million of day
visitors and the island's table has no line for them, so the page also gives the share without them (15.1% beside 16.8%).

**Jobs are for Puerto Rico only.** The job tables read the island's spending (`lodging_model_yoy`). The model has no jobs for the East, with or without day
visitors, so the page gives none. Multiplying a region's spending by the island's jobs per $1 billion is not a result of the model. It also looks as if it does not
move when day visitors are added, because the two totals of the East are close.

What only the model can settle: a jobs figure for the East; whether the island's spending already holds what day visitors spend in another region; a yearly source for
the number of day visitors in the East, which is a projection today; and rental nights by municipio, the group where the two methods differ most.

`check_east()` refuses a file in which the study's groups do not add to its totals, or in which the jobs rest on another run of the island's spending.
`tests/visitor_east.test.js` keeps the two sets apart and labelled.

The comparison takes the page's scripts from 55.7 to 57.7 KB compressed, so its limit in `dictionary_src/routes.json` went from 56 to 58 KB (2026-12-23).

## What is published, and what is not

The rule: **results are published; inputs are not.**

- **Published.** Totals by year and lodging type for Puerto Rico and for the East region, the yearly trend, and the workers supported by spending category.
  These are FPR's own estimates: a few hundred figures. Two public sources the model keeps are published too (air passengers; the Tourism Company's room
  inventory), and FPR's list of non-endorsed lodging by name and municipio. No rate, price, rental listing, airline or address is in any file.
- **Not published: the model's inputs.** Advertised room rates by hotel (collected through the Xotelo API), short-term rental figures (AirDNA, received through
  Discover Puerto Rico), hotel demand files (Discover Puerto Rico) and price observations. Their terms do not allow republishing, and FPR decided that visitors
  to the observatory see them only inside the model's totals.
- **GDP and GNI: published since 2026-12-02.** The model's report marked that tab "not for external use"; the model team cleared it that day. The hold is
  still built in: a section named in `HELD` is not read unless `--include-held` is given, and the page hides a section the file does not carry.

How the rule is enforced:

1. `visitor_economy.py` holds an allowed list (`ALLOWED`): eleven result tables and, for each, the columns it may read, plus two fixed queries (`QUERIES`) for the two public sources. Its reader refuses anything else.
2. It keeps only the lodging types and figures it knows (`CATEGORIES`, `METRICS`), so a new column in the model is not published by accident.
3. `check()` refuses a file where the lodging types do not add to the total, where the series are empty, or where a held section is present.
4. `tests/test_visitor_economy.py` checks the allowed list against the names of the input tables, checks the published file for input field names, and checks
   that no workspace or dataset id is in the script.

A stronger separation, recommended (see "Connecting the refresh"): the identity that the refresh uses can read only the semantic model "VEP Final Output
Model", not the workspace, so the inputs are out of its reach even if this script were changed.

## Running it

```
set FABRIC_WORKSPACE_ID=<id of the workspace VEP Model>
set FABRIC_DATASET_ID=<id of the semantic model VEP Final Output Model>
set FABRIC_DATASET_AIR_ID=<id of the semantic model Passenger Data - BTS>
python visitor_economy.py
python docs/analysis/visitor-economy-2026-12/make_page.py
python i18n.py
```

The script signs in with a service principal when `FABRIC_TENANT_ID`, `FABRIC_CLIENT_ID` and `FABRIC_CLIENT_SECRET` are set; otherwise with the Fabric CLI
(`fab auth login`) of the person running it. It sends one DAX query per table to the Power BI REST API (`executeQueries`). If Fabric cannot be reached, it keeps
the file it has and exits 0.

Run it after the model's final monthly run (the 10th). The model also runs on the 1st (automatic inputs) and mid-month (air passengers).

## Connecting the refresh

The automatic refresh is the unit `visitor_economy` of `refresh/sources.json`. The daily freshness check (`freshness.yml`) counts a new month for the source
`fpr_vep` on the 11th, the day after the model's final monthly run, and starts `rebuild.yml` with that unit. The rebuild runs `python visitor_economy.py`; if
the data changed, it opens a pull request that waits for a person (`review: "human"`), because a new month changes the headline figures. To run it at any
time: **Actions**, **Rebuild a data source**, **Run workflow**, unit `visitor_economy`.

What it needs, and where each part stands (2026-12-28; all done):

1. **An identity for the refresh.** Done: an app registration (service principal) in FPR's Microsoft Entra tenant, with no other permissions. Its secret
   is kept in FPR's Azure Key Vault and expires on 2027-12-02; renew it before then and update the GitHub secret.
2. **Fabric tenant settings** (a Fabric administrator). Done, confirmed on 2026-12-07: "Service principals can call Fabric public APIs" (Developer settings) and
   "Semantic Model Execute Queries REST API" (Integration settings, once called "Dataset Execute Queries REST API") are on for the whole organization.
3. **Access to the results only.** Done. The identity must stay a member of the security group, because the group holds the permissions. To set it up again: share two semantic models with that group (Read and Build): "VEP Final Output Model" and "Passenger Data - BTS". Do not
   add it to the workspace (the script asks for each model by its own address, `datasets/<id>/executeQueries`, which needs no workspace role), and do not share "Hotel Pricing Model": it holds the hotel rate tables. The room inventory the page shows (`gold_prtc_hotels`)
   is exposed in "VEP Final Output Model" for this reason. If a query fails because the models are Direct Lake, bind them to a fixed-identity connection
   so the identity needs no access to the lakehouse (this changes the live models: the workspace owner decides).
4. **Secrets and variables in this repository** (**Settings**, **Secrets and variables**, **Actions**). Done:
   - Secrets: `FABRIC_TENANT_ID`, `FABRIC_CLIENT_ID`, `FABRIC_CLIENT_SECRET` (the value from the Key Vault; never in a file or a commit).
   - Variables: `FABRIC_WORKSPACE_ID`, `FABRIC_DATASET_ID` ("VEP Final Output Model") and, optional, `FABRIC_DATASET_AIR_ID` ("Passenger Data - BTS").
     Without the optional one, the air file is left as it is.

   `rebuild.yml` passes them to this unit only.
5. **The schedule.** Done: `fpr_vep` is checked daily and turns with the month on the 11th (`probe` `calendar`, `from_day` 11). The Tourism Company's room
   inventory (`prtc_room_inventory`) follows it.
6. **The capacity.** The Fabric capacity must be running when the refresh runs.

The runs of December 9, 10 and 11, 2026 signed in, but every query answered 404. The script then stopped using
the address `groups/<workspace>/datasets/<id>`, which also asks for access to the workspace, but a test on December 23 still answered 404 (`PowerBIEntityNotFound`): the
identity could not see the models. A test on December 28 read every table, and the data were the same as the published files.

When Fabric cannot be read (no secrets yet, the tenant settings off, the capacity paused), the script keeps the published files and exits 0, so the page
never goes blank. On GitHub Actions it says why as a warning on the run and in its summary, and the rebuild ends with "Nothing to publish". A 401, 403 or
404 from Fabric adds a hint about steps 2 and 3, and the message carries Fabric's own error code.

After a change to any of these steps, start the rebuild by hand and read its summary. If it publishes, review the pull request against the model's "VE Output"
report.

## Reading the figures

- Estimates, not counts. The model starts from measured nights and rates and adds assumptions (people per room, length of stay, spending per day).
- The latest year is a projection until its twelve months are measured: measured months, then the same months of the year before raised by 3%.
- Section 1 is the chart of the report page "Visitors & Spend Trend", with the report's own words: title, subtitle, the two scale titles, the four legend names,
  the titles of the two growth selectors and the note under them. The model team reviewed those words, so the page copies them and only draws the chart with
  more care (`tests/visitor_economy.test.js` holds the words). When the report's words change, change them in `make_page.py` and in the test. The Spanish is this
  repository's translation of them. Two things differ from the report since 2026-12-22, until the report is corrected: the subtitle starts
  in 2014, the first year of the data (the report says 2004), and the note leaves out the Growth Scenarios page, which this site does not have.
- Section 4 is a first estimate by tourism region (HANDOFF decision 117). The model's notebook `16_ve_regions` splits the island's figures of each lodging type
  among the seven tourism regions by one measure of each region's size, and writes the table `ve_regions_yoy`. Every region uses the island's averages, so the
  regions add up to Puerto Rico: `check_regions` refuses a file where they do not. See "The regional estimate" below.
- Up to 2023 the trend uses earlier estimates (spending from Tourism Economics). From 2024 it uses the model, which also counts stays with family or friends
  and short-term rentals. Part of the rise between 2023 and 2024 is the change of method.
- The total of visitors and of visitor nights counts visitors who stay at least one night. Cruise passengers have their own column and are in the spending
  total.
- Jobs are workers on a payroll, from sales per worker in the 2022 Economic Census of Island Areas. Self-employed people and contractors are not counted. Jobs
  supported by residents' spending are an earlier estimate (2024), and the page says it is under review. The model has no update: it would need residents' spending by
  type of purchase.
- The East region is the only region the model covers. Its latest year scales the East's previous year by the island's change for each lodging type.

## The regional estimate

Francis asked on 2026-12-02 for a profile of each tourism region, built the way the East study was built (lodging demand drives the result), with the island's
averages standing in for regional data until those are found. The page shows what is missing so it can be looked for.

| Group | Split among the regions by | Basis |
|---|---|---|
| Hotels and endorsed lodging | Endorsed rooms (`gold_prtc_hotels`, latest inventory) | Model data |
| Non-endorsed lodging | Room counts of the non-endorsed places (`dim_non_endorsed_hotels`): real counts for 90 of 109, the other 19 blank | Model data |
| Short-term rentals | Seasonal housing units, ACS 2020-2024 | Proxy |
| With family or friends | Residents, ACS 2020-2024 | Proxy |
| Cruise passengers in transit | All in the Metro region | Assumption |
| Day visitors from other regions | Not estimated | Missing |

- **What is published.** `visitor_regions.json`: for each region, year and lodging type, visitors, lodging nights, visitor nights, spending per day and spending in
  the year; each region's share of the island by lodging type; its municipios; and its outline for the map (the municipio outlines of the site joined by region,
  without Mona and Desecheo). The measure behind a share (a region's rooms) is not published, and no room count of any place.
- **How the file is made.** `python visitor_economy.py` reads `ve_regions_yoy` with the other tables. Until the semantic model carries that table, run the
  notebook's calculation outside Fabric and pass its rows: `python visitor_economy.py --regions-rows rows.json`. The outline needs `shapely`.
- **Still missing by region.** Room counts of 19 of the 109 non-endorsed places; rental nights by municipio; where visitors who stay with family or friends sleep; day visitors between regions; length of stay,
  room rates and the part of non-resident guests; cruise passengers by port. Each one replaces a proxy or an island average.
- **The East has two sets of figures.** The East study has the official ones (the model team, 2026-12-22); the regional estimate is for comparing regions. The study (`ve_region_yoy`) has its own length of stay and non-resident share and counts day visitors. The regional
  estimate uses the island's averages. Spending is close in both; visitors are not. The page keeps the study inside section 4.
