# The workspace: how the observatory looks and where things are

Since November 2026 every page shares one look, taken from a CARTO-style prototype: a compact top bar, a rail of areas down the left side, a light and a dark theme, and on the map a layers panel, widgets, a workbench and a timeline. This file says how it is built, how to run it, how data reaches it and how a change goes to production.

What was kept from the earlier pages, and what is only partly done, is in `docs/workspace-feature-parity.md`.

## Run it on your computer

```
git clone https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory.git
cd pr-data-observatory
python generate.py        # once after you clone the repository, and again after you change or pull a source (about 2 minutes; generated-files.md)
python -m http.server 8151 --bind 127.0.0.1 --directory site
```

Then open `http://127.0.0.1:8151/index.html`. The address works on that computer only. The page needs the internet for the base map, the icons and the map libraries. The pages have no build step; the dictionary, the catalog, the inventory and the Spanish bundles do (`docs/generated-files.md`).

After a change, run the checks that `tests.yml` runs:

```
pip install -r requirements.txt
python generate.py
python -m unittest discover -s tests
node --test tests/*.test.js
python contract.py
python i18n.py --check
python dictionary.py --check
python budget.py
python check_refresh.py
```

## The pieces

| Piece | File | What it does |
|---|---|---|
| The look | `site/css/ws.css` | Loaded last on every page. Tokens for the two themes, the top bar and the rail, the parts (buttons, fields, cards), the map workspace, and the three workspace pages. It holds no data and no behavior |
| Light or dark | `site/js/i18n.js` (`theme`, `setTheme`) | Sets `html[data-theme]` before the first paint and adds the switch beside ES / EN. The choice is kept in the browser as `twin.theme`. Without one the pages open dark: change `theme()` to change that. A page that draws with colors of its own listens for `themechange` on the document |
| The rail | The `<nav class="views">` of each page | Plain links, in the page's HTML. `ws.css` places them down the left side, or along the bottom under 900 px |
| The map workspace | `site/js/ws_map.js` | The project bar, the timeline, the widgets, the workbench grip, undo and redo, saved maps |
| Explore | `site/explore.html`, `site/js/ws_explore.js` | Ready-made views, topics, saved maps, topic pages |
| Data | `site/data.html`, `site/js/ws_data.js` | The catalog as cards |
| Workflows | `site/workflows.html`, `site/js/ws_flows.js` | Steps that run in the browser on the published files |

Everything else is as it was: the Leaflet map (`app.js`), the shared engine (`site/js/core/`, `docs/engine.md`), the topic pages, the 3D view and the connector. The redesign changed no renderer, no data file and no calculation.

### Themes and colors

- The dark theme replaces the tokens of `twin.css` (`--color-surface`, `--color-text`, the tints…) under `html[data-theme=dark]`. A rule written against a token follows the theme with no further work.
- White grounds and neutral grays that were written as fixed colors in the page stylesheets are now tokens (`--color-surface`, `--ws-n-ink`, `--ws-n-paper`, `--ws-n-line`…) with the same values in the light theme.
- **The data's own colors are never themed**: ramps, categories, hazard zones. A legend must keep matching its map.
- No blur behind panels (`backdrop-filter`): `tests/test_overlays.py` keeps the FPR rule.
- A new page loads `css/ws.css` after its own stylesheets and uses tokens, not fixed grays.

### The timeline

The timeline is a control for the year the engine already had (`EC.year`; `ey=` in the address; `null` means the latest). It adds no second state.

- Its steps are `ECON.api.years()`: the years that at least one moving dataset has. Nothing is hardcoded.
- Moving it calls `ECON.api.setYear()`. The engine redraws the map, the legend, the layer cards and the workbench, and the widgets follow.
- Each layer's chip gives the period it really shows, by the engine's rule (`core/time.js`): the chosen year, or the latest at or before it, and the whole window for a five-year survey estimate. A 2020–2024 estimate is never called a 2026 observation.
- Nothing is estimated between years and a missing value stays missing.
- The engine loads on first use, so the timeline is disabled until a dataset is on the map, and says so.
- Sea level rise (feet, a scenario), the timetable replay (Puerto Rico time) and the 3D view's storms keep their own controls. Their units are not years.
- `ws_map.js` hears the engine through `Core.activelayers.changed()` and `dock()`, which the engine already calls on every draw, so `economy.js` was not changed.

### Widgets and their figures

The widgets compute no statistic of their own, with one rule that is theirs. A figure for several municipios (a region, a filtered set) is the **sum** when the dataset is a count or a dollar total as published, and otherwise the **median of the municipal values**, labeled with those words. It is not a pooled rate. With no filter the key figure is Puerto Rico's own published value.

A filter in the widgets changes the widgets only, and the panel says so.

### Places (points) in the Insights and the workbench

A layer of places (schools, colleges, bridges, libraries…) has points and no value by municipio, so the engine does not know it. `site/js/points.js` counts its points from the file the layer already loaded. It loads, with its Spanish, the first time such a layer is on.

- **Which layers.** Every layer of `js/facilities.js` whose features are all points with a `municipio`. Nothing is listed by hand. Areas, lines and the earthquakes (no municipio) are not counted, nor are the transit stops, the stations, the taxi stands and the tourism places, which `app.js` draws.
- **Insights.** With no dataset by municipio on the map, the first layer of places shows. With one, the dataset shows, and "Figures for" lists both. The figures are the number of places, the layer's own note, the kinds (the classes of its colors, or its types), the ten municipios with the most and those with the fewest, and the tourism regions. Closed schools also show the last school year open.
- **Filters.** A region, or "Only what the map shows", which counts the points inside the map's frame. With that switch on there is no ranking of municipios: part of a municipio can be outside the frame. "Count only: {area}" counts the places inside the area of the Region menu, a district or one municipio too, here and in the Places tab (`docs/regions.md`, "Count only this area").
- **They are counts, not rates**, and the panel says so.
- **Places with no point.** A file that counts places it has no point for (`notes.by_municipio`, today the private schools) adds a caution under the ranking of municipios: a 0 there can be a school with no point.
- **Workbench.** The "On the map" panel has a Workbench button while no dataset by municipio is on (with one, the dataset cards bring their own). It opens the **Places** tab: one row per place, to sort, search, open on the map and download with its source. `COLS` in `points.js` adds columns by layer. The table draws 300 rows at a time; the download has all of them.

### Tracts and hexagons in the Insights and the workbench

A layer drawn by census tract, hexagon, ZIP code or subbarrio has one value per area and none per municipio. `site/js/areas.js` (loaded with `points.js`) reads the measure its legend shows ("Shade by") from the file the layer already loaded.

- **Which layers.** Every layer of `core/facilities.js` with `area`, except the earthquake shaking, the legislative districts and the critical habitat. Opportunity Zones, Qualified Census Tracts and New Markets tracts are kinds: they show counts and no median.
- **The figures** are the median of the areas with the range of the middle half, how many areas fall in each class of the legend (same colors), the five highest and five lowest, and the median by tourism region. Nothing is added up or weighted: each area counts the same, so the median is not Puerto Rico's own figure, and the panel says so.
- **Ties.** When more than five areas share the highest or lowest value, the panel gives the value and the count, not five picked at random.
- **Less reliable estimates** (`<measure>_u` in the tract files) are marked in the ranking.
- **Where an area is.** Its file's municipio (`m`, or `mun`), else the municipio its center falls in (hexagons, ZIP codes). A coastal hexagon whose center is in the water takes the municipio that holds the most of its corners; one with no corner on land has none and is left out of the regions only.
- **Filters.** A region, or "Only what the map shows" (by the center of each area). "Count only this area" does not apply, and the panel says so.
- **Workbench.** The Places tab also lists these layers, with one row per area and one column per measure of the legend's "Shade by". It starts sorted by the measure on the map, the highest first. "less reliable" and "fewer than 10 homes; not shown" stand beside the values they belong to. The CSV has every area found (the table draws 300 rows at a time) and adds the area's code (GEOID, ZIP code or hexagon id), the margins of error and cautions of the file, and the latitude and longitude of its center. `table(k)` in `areas.js` makes it, and `bench()` in `points.js` draws it.

### What is kept in the browser

| Key | What |
|---|---|
| `twin.theme` | Light or dark |
| `twin.maps` | Saved maps: a name, a date and the map's address |
| `twin.ws.last` | The map as it was last left, for Explore and for Data's "Add to my map" |
| `twin.ws.right`, `twin.ws.bench`, `twin.ws.closed`, `twin.ws.speed`, `twin.ws.name` | The widgets panel, the workbench height, folded widgets, playback speed, the map's name |
| `twin.flows` | Saved workflows |

Nothing is sent anywhere. There are no accounts. A saved map is its address, so it holds no data.

## How new data appears

Nothing in the workspace is a list kept by hand.

| Where | Reads | Written by |
|---|---|---|
| Data: every card, the counts, the filters | `data/catalog.json`, `data/catalog_index.json`, `data/catalog_es.json` | `catalog.py`, from `dictionary_src/` |
| Explore: topics and ready-made views | `data/catalog.json`, `data/catalog_views.json` | `catalog.py` |
| Explore: topic pages | `js/knowledge_items.js` | `knowledge.py`, from `knowledge_src/items.json` |
| Workflows: sources | `data/registry.json`: every `.geojson` whose title says "points" | `registry.py` |
| The timeline's years, the widgets' datasets | The engine (`core/datasets.js`) | `docs/adding-data.md` |

So adding a dataset is what it was (`docs/adding-data.md`): once its data file and its records are merged, the dataset is in Data, on the map and on the timeline. A new area file for Workflows is the one exception: add a line to `AREAS` in `ws_flows.js`.

## The examples of the Workflows page (15 December 2026)

The Workflows page opens with ready-made examples, so a visitor sees a workflow run before building one (HANDOFF decision 138, step 1). They are the `EXAMPLES` list of `ws_flows.js`.

| Example | Steps | What it teaches |
|---|---|---|
| Bridges in poor condition, by municipio (Transportation) | Source: bridges and tunnels (`bridges.geojson`). Keep the rows where the condition is poor. Summarize by municipio and add up the daily traffic. Output. | The step that keeps rows |
| Public schools in the 1% flood zone (Education and hazards) | Source: public schools. Mark the ones inside the FEMA 1% flood area. Summarize by municipio and add up the students. Output. | The step that tests places against an area |

What holds for every example:

- **It is marked.** Each card of the list, and the open example, carry the tag "Example". No example has the "+" of a button that creates something.
- **It cannot be overwritten.** An example is written in the script. "Save" keeps the visitor's own copy in the browser, and the copy loses the tag.
- **It has an address.** `workflows.html#example=bridges` and `workflows.html#example=schools` open and run an example. An id the page does not know opens nothing.
- **It is offered only when its file is there.** An example whose file of places is not in `data/registry.json` is left out of the list.
- **Nothing runs until the visitor asks.** The page opens as before; a click on an example runs it.

Three things changed for every workflow, not only the examples:

- **Each step says what it does** in one sentence under its name (`HELP`).
- **Columns and codes have words** where the file's own are short codes (`NAMES`): the bridges' `c` reads "Condition (c)" and its `P` reads "Poor (P)". A column with a list of codes gets a menu for the value, not a text box. For a file in `NAMES`, "add up" offers only the columns whose values can be added (daily traffic, length), never a year or a rating. A file that is not in `NAMES` works as before. The words come from the docstring of the script that writes the file (`transport_inventories.py`).
- **A place takes the municipio its source gives it** (the `geoid` of its row), and the municipio its point falls in only when the file gives none. On 2026-12-15 six of the 2,430 bridges had a point outside every municipio outline (a bridge over water) and one a point in the next municipio; each is now counted where the bridge inventory places it. All 862 public schools fall in the municipio their file names, so the schools example gives the same counts as before.
- **The note under a result is about that result.** A workflow with no "inside an area" step no longer gets the sentence about flood zones. A column with a known limit adds its own sentence (`CAVEATS`): what "poor" means, and that daily traffic added over bridges counts a vehicle once for each bridge it crosses. The years of the traffic counts are read from the file's own notes, never typed.

`tests/workspace.test.js` runs the transportation example on a small file, and checks every column and code that an example or `NAMES` uses against the published files: a code the source adds later fails the test until it has a name.

To add an example: add it to `EXAMPLES`, add its file to the page's `on_use` list in `dictionary_src/routes.json`, give its columns words in `NAMES` if they are codes, and write the Spanish in `i18n_src/es/workspace_pages.json`.

**The button "Learn how to use Workflows"** beside the title opens lesson D3 of the Learn page, "Steps that give a result" (`learn.html#lesson-workflow`; `docs/learn.md`). The lesson runs this page's code when it is built, so a change to a step, to the schools example or to a button's words needs `python learn.py` and a look at the lesson.

## A new page

1. Copy the `<header class="topbar">` of an existing page, with its eight links. `tests/test_learn.py` checks the Learn link on every page.
2. Load `css/ws.css` after the page's stylesheets.
3. Register the page in `i18n_src/pages.json` (with the `glossary` module) and in `dictionary_src/routes.json`.
4. For a page written by a generator in `docs/analysis/`, change the generator: its header is a template there.

## From GitHub to production

1. Work on a branch from an up-to-date `main`. Nobody pushes to `main`: a ruleset blocks it (`CONTRIBUTING.md`).
2. Open a pull request. `tests.yml` runs on it; the ruleset requires its `checks` job.
3. **Merging publishes.** `pages.yml` runs on every push to `main` that touches `site/` or `connector/` and deploys them to Azure Static Web Apps, which serves `observatory.foundationpr.org` (`docs/azure.md`). It first runs the privacy checks and bundles the connector's data. Keep a pull request as a draft if it must not go out yet.
4. **To undo a release**, open a pull request that reverts the merge (`git revert -m 1 <merge commit>`) and merge it. The site is published again from the reverted `main`. Do not rewrite the history of `main`.
5. Files are cached for 10 minutes (`staticwebapp.config.json`). Publishing gives a changed script or stylesheet a new `?v=` in every page that loads it (`docs/generated-files.md`, "Version stamps"), so do not raise it by hand.

## Navigation and names since 25 November 2026

Older parts of this file and of `docs/workspace-feature-parity.md` use the earlier names. These are the names people see now.

| Before | Now | Where |
|---|---|---|
| Rail: Explore, Data, Map, Workflows, 3D + Time, Knowledge, Data dictionary, Learn | Map, Map Gallery, Data, Workflows, Knowledge, Data dictionary, Learn, About. About sits at the foot of the rail | The `<nav class="views">` of every page and of the 14 page generators |
| The page Explore (`explore.html`) | Map Gallery. The address is the same | `site/explore.html` |
| The map panel's Explore tab | Home. In code it is still `data-main="explore"` and `showTab('explore')` | `site/index.html` |
| Widgets | Insights. In code the names are unchanged (`Workspace.widgets`, `#wsRight`) | `site/index.html`, `site/js/ws_map.js` |
| The map panel's About tab | The page About (`about.html`): About this initiative, How to use the Observatory, Terms & Conditions | `site/about.html`, `site/js/ws_about.js` |
| 3D + Time in the rail | A 2D / 3D switch in the map's project bar and at the top of the 3D view | `site/index.html`, `site/js/ws_map.js`, `site/js/ws_mode3d.js` |

**The 2D / 3D switch.** Both views read and write one address (`docs/view-state.md`). The switch writes the address of the moment and opens the other view with it, so the place, the datasets, the layers, the region and the year go across. A layer that a view cannot draw stays in the address and is back on the return trip; the 3D view names those layers under its switch. `3d.html` keeps its address, so old links open as before. Insights, the timeline slider, the workbench, undo and saved-map buttons are in 2D only; the 3D view sets the year in its Time tab.

**The tutorial.** `about.html#how` holds eight steps. With the script it shows one step at a time (Back, Next, Start again, All steps; the left and right arrow keys); without the script every step is listed. It does not open by itself.

**The terms.** `terms.html` is a draft for FPR and legal review, marked as a draft on the page and kept out of search engines (`noindex`). The About page links to it with the sentence "By using the PR Data Observatory, you agree to its Terms & Conditions." There is no pop-up and no checkbox.

**Not built: accounts.** The site has no login. A tutorial that opens after a person's first login waits for accounts; until then the tutorial is opened from About.

**Not renamed.** The data dictionary's own texts and the older documents still say "Explore" in a few places for the map's first tab.

## The timeline offers only the years on the map (30 November 2026)

The slider used to offer every year of the engine (2010 to the latest), whatever was on the map, so a map of 2022 farm figures could be "moved" to 2015
and nothing changed. It now offers only the years the visible datasets hold (`tlYears()` in `site/js/ws_map.js`): a one-year dataset gives its one year,
a series gives each of its years. With one year, the slider and its buttons are off and the label reads "2022 only". A year the map no longer has (its
dataset was removed or hidden) is replaced as the next paragraphs say. Each layer still names its own period beside the slider: a one-year dataset
shown with a series keeps its own year and says so ("snapshot 2022"); nothing is redrawn under another year.

**A dataset is drawn only at a year it holds (same day).** On the 2D map (`E.strictYears`, set in `economy.js`, read by `E.evaluate` in `core/engine.js`) a layer
has no values at a year its dataset does not have: it is not drawn, its chip beside the slider reads "no data for 2015, not drawn", and Insights shows no
figures for it. Nothing is carried over from an earlier year and a one-year dataset is not kept under other years. When the datasets on the map change,
the map goes to the latest year they all hold (2022 for the farm figures beside a series that runs to 2024); "Latest" goes to that same year. Comparing
different years of different datasets is a separate function and is not built. The 3D page, the profiles and the chat keep the engine's older rule
(the latest period at or before the year).

**Datasets that share no year: "Latest of each" (10 December 2026).** Bridges in poor condition run to 2025 and the water systems with a health-based
violation are a 2026 snapshot. They share no year, and "Latest" used to go to the last year of the timeline, 2026, where only the water was drawn: the
Map Gallery view "Bridges and drinking water" never showed its two-dataset grid. Now "Latest" (`tlLatest()`) is the latest year every visible dataset
holds when they end in different years and share one, as before; when they share none it is the engine's latest, each dataset at its own last year
(`E.year` null, which `E.evaluate` does not restrict). The label then reads "Latest of each", never one year; the slider's spoken value names the years
("Latest of each dataset: 2025, 2026"); each chip names its dataset's own year ("2025", "snapshot 2026"); a hint says that at a year one chooses only
the datasets with data for it are drawn; and the legend says the layers cover different periods. A year one chooses keeps the rule above: at 2026 the
bridges are not drawn, at 2020 the water snapshot is not. When the datasets on the map change and the chosen year is not one they all hold, the map goes
to this "Latest" (`tlBuild()`). Checked against the real datasets in `tests/workspace.test.js`: every Map Gallery view, the Analysis tab's seven views,
the chat's answers that pair datasets with no shared year, and every pair of the map's datasets (on 10 December 2026: 655 datasets, 214,185 pairs,
113,191 with no shared year) open with each dataset drawn and a label that names no year a dataset does not show. The views that open at "Latest of
each" are Bridges and drinking water (the grid: bridges 2025, water 2026, all nine colors, 6 to 12 municipios each) and Landslides (residents on highly
susceptible land 2020, landslides mapped after María 2017, both snapshots).

## One year, one filter (14 December 2026)

Before this date a visitor could set the timeline to 2012 and still read 2022 figures in the rankings and in the area profile, with nothing on the page to say so. The Insights' filters changed the Insights only.

**The year.** The map's timeline is the year of the analysis. `ECON.api.state().year` holds it; `null` means "Latest", where each dataset shows its own latest period.

| Where | What it does with the year |
|---|---|
| Map, legend, Insights, workbench | Follow the timeline (as before). |
| Rankings (`renderRank` in `app.js`) | Rank the values of the map's year. A dataset with no figure for that year ranks nothing and lists the years it has. "Show the latest available" switches to the dataset's latest year, and the note says it is not the map's year. |
| Area profile and regional profile (`profile.html?y=2012`) | Each row is the figure its source gives for that year, with the rank and Puerto Rico's value of the same year. A dataset without that year is left out and counted in a note. The "Period" menu offers "Latest available" and every year some dataset has. |
| Comparison (`compare.html#y=`) | Already took a year; links from the map and from a profile now carry it. |
| Links (`carryYear` in `ws_map.js`) | A link to a profile or a comparison gets the map's year when it is followed. On "Latest" it carries none. |
| Municipality panel | A current snapshot (places, stops, services). It does not follow the timeline and says so when a year is chosen. |
| Downloads | The profile's CSV has the year in its name and a period column; the workbench CSV states its period in its notes (as before). |

Rules the code keeps: no figure of another year is ever shown under the chosen year; nothing is interpolated; a dataset without the year is "left out", never zero; a five-year estimate is labeled with its window (2018–2022), a fiscal or school year with its own label, by the engine's `chip`.

**The filter.** The Insights' filters (regions, a range of values, "only what the map shows") are kept in the address as `wf=`, so a copied link, a saved map and a reload give them back. `ws_map.js` alone reads and writes this key; `core/viewstate.js` keeps keys it does not know. Format: `k:<dataset>;r:<region>|<region>;v:<low>~<high>;m;a`.

With the switch "Also on the map and in the table" (`a`), `Workspace.scope()` gives the set of municipios to:

- the map: a veil over the municipios left out (pane `wsveil`). The colors and the legend's classes do not change;
- the workbench table and its CSV: only those rows, plus Puerto Rico's own published row, with a note that says so.

What does not follow, and says so in the Insights panel: the legend and its classes, the rankings, the scatter and the correlations. Puerto Rico's row is always the published island figure, never a sum of the filtered municipios.

Tests: `tests/analysis_context.test.js`.

## A workflow's result on the map (14 December 2026)

Before this date a workflow ended in a download. To see the result on the map a person had to save a file and load it by hand as a model output.

Now the last card of a finished workflow has **Show on map**. It opens `index.html#e=flow_<key>.f.value&wfo=<steps>`.

- **The link holds the steps, not the numbers.** `wfo=` is the workflow's name and steps (`Workflows.toToken`, base64url of a small JSON). The opening browser runs the steps again on the published files (`Workflows.compute`), and `js/flow_map.js` adds each column of the table to the engine as a dataset of the 78 municipios. So a copied link, a saved map and a reload give the result to anyone, and a result is never older than the files.
- **What the map calls it.** The name starts with "Computed from", the group is "Computed from published data (not a forecast)", and the definition names the workflow, the date, the files, and what a count of points cannot say. A model output loaded by hand keeps its own label, "Model output (not observed data)": a workflow's result is a count that anyone can repeat, a model's is a prediction under assumptions.
- **Credits.** The dataset's sources are the files the workflow read, so a download of the layer carries their sources and licenses.
- **Zero and missing.** A municipio with no such place has 0: a true count of the file. Puerto Rico is the sum of the municipios. A place that lies in no municipio is left out, and the definition says how many.
- **When it cannot run.** A link with an unknown step, a file that is gone or text that is not a workflow adds nothing to the map, and a message says why. `Workflows.fromToken` reads only the fields a step has and refuses anything else.
- **The key leaves the address** when the layer leaves the map.

Limits: 2D only. The result is a snapshot of the day it is counted; it has no years, so the timeline does not move it.

Code: `site/js/ws_flows.js` (`compute`, `variables`, `toToken`, `fromToken`, `keyOf`, `mapHref`), `site/js/flow_map.js`, `economy.js` (`ecFlowLib`, the `wfo` key). Dictionary entry: `measures.workflow_output`. Tests: `tests/brief_and_flow.test.js`.
