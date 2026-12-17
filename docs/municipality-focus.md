# One municipality in focus, and the comparison of municipalities (2026-12-10)

Two things, built on what the map already had (`selectMuni`, the engine, the view state, the base map):

1. **Focus.** Picking a municipality on the 2D map shows that municipality's own map: the streets, labels, places and chosen data layers inside its boundary, with everything outside covered.
2. **Compare municipalities** (`compare.html`). Two to four municipalities side by side: one map each, and one table with the same indicators for the same period.

This is not "Compare two maps" (the Compare tab), which puts two datasets of the whole island side by side.

## 1. Focus on the 2D map

| What | How |
|---|---|
| Opens | **Focus on this municipality** in the municipality panel (`selectMuni(name, { focus: true })`), or a link with `mf=` |
| Does not open | a pick from the municipality selector, the search or a boundary, and an old link by name (`#Ponce`): they select the municipality as before and the island stays as it was. The focus is a choice, not the default. While a focus is open, picking another municipality moves the focus to it (`focus` left out keeps the current mode) |
| The bar | `#focusBar` on the map: a selector to change municipality, **Show surroundings** / **Hide surroundings**, **Compare municipalities**, **Back to Puerto Rico** |
| The address | `mf=1` (the municipality alone) or `mf=s` (with its surroundings), after the municipality's name. The 3D view does not use the key and keeps it (`docs/view-state.md`) |
| Back to Puerto Rico | clears the selection and `mf=`, fits the island. Datasets, year, layers and base map stay |

**The cover.** `core/munifocus.js` `mask(geometry)` gives one polygon that is the whole world with a hole for each part of the municipality, so Vieques, Culebra's islets and Ponce's Caja de Muertos stay in sight; a hole inside a part is covered again. The page draws it in its own pane (`focusmask`, z-index 645: over the layer panes, the markers, the clusters and the town labels, under the pop-ups) with its own SVG renderer, filled with the theme's map ground (`--ws-map-bg`). The cover is interactive, so nothing under it takes a pointer; the map's click handler also drops any click outside the municipality (`focusOut`), which covers canvas layers. The route planner, the measure and draw tools and the Economy tab answer their clicks first, as before.

**The boundaries layer** need not be on: the focus draws its own outline.

**Display is not statistics.** The focus hides; it does not filter. A count or total in the Insights still covers the places its heading names, and a note says so while a municipality is alone on the map. No island total is relabeled as local.

**The region filter** (`rg=`, `docs/regions.md`) and the focus do not hold together. Whichever is chosen last wins and the page says so in a message; in a link with both, the focus wins and `rg=` leaves the address.

## 2. Compare municipalities (`compare.html`)

Reached from the focus bar, the municipality panel and the area profile. Each carries the current municipality as the first one; the map also carries its dataset, year and base map.

**The address** (`core/munifocus.js` `readCompare` / `writeCompare`):

| Key | Meaning |
|---|---|
| `m=72013,72113` | the municipalities, by GEOID, in order; two to four are compared, each once |
| `i=key,key~norm` | the rows, in order: dataset keys, with a rescaling (`perkm2`, `per1000`…) where the dataset offers one. A row is a dataset **and** a rescaling, so `population` and `population~perkm2` are two rows. `i=` with nothing after it is a table the person emptied; an address with no `i` at all is an older link and opens with the overview |
| `mi=key~norm` | the indicator the maps are shaded by |
| `y=2022` | the year for every row; absent = each indicator's own latest period |
| `t=` | the set the rows came from (`overview` or a topic); it goes away when a row is added, removed or rescaled |
| `bm=` | the base map |
| `ss=1` | same map scale |
| `d=1` | differences from the first municipality |
| `pp=0,3` | on a phone, the two shown |

Unknown ids, unknown datasets and rescalings a dataset does not offer are left out when read; the page names the indicators it left out in its status line. A row whose file has not arrived yet is kept while the files load. Each change is a history entry, so Back and Forward work. What a person does while looking for data (the search text, the open groups, the panel open or closed) is not in the address and makes no history entry. "Save view" keeps a comparison in this browser (`twin.compare`); it is apart from the map's saved maps, which open `index.html`.

**The data panel** (`#cmpPanel`). The list of indicators is the main map's: `Core.panel.browse` (`core/panel.js`) draws both, from the engine's datasets. The comparison passes its own options: `filter` (only datasets with a value for each municipality; a barrio-only dataset is left out, and places, routes and zones are not in the engine at all, so a note sends the reader to the main map for them), `actions` (a "Selected" tick and a "Maps" button in place of the map's Shade and Symbols), `extra` (under a selected dataset, its other rescalings, each a row of its own) and `open` (the groups the person opened). The page loads no part of the map application. On a wide screen the panel is a column that stays in sight and scrolls by itself; the `‹` button closes it and "Choose data" opens it. At 900 px or less it is a drawer: a dialog that takes the keyboard, closes with Escape, the backdrop or `‹`, and gives the keyboard back to the button that opened it. The page under the drawer is not scroll-locked, so closing it has nothing to undo.

**One selection.** `CMP.s.rows` (the table's rows, in order) and `CMP.s.map` (the row every map is shaded by) change in one place: `choose()` and `commit()` in `compare.js`. The panel, the "shaded by" menu and the table's buttons all call them.

- Adding an indicator adds its row and puts it on the maps. Asking for a row that is already there moves the maps to it; it is never added twice.
- "Selected" (in the table) and "On maps" (shading the maps) are shown apart, in words, in the panel and in the table.
- Removing a row that is not on the maps leaves the maps as they are. Removing the row on the maps moves them to the next row, or the nearest one before it when it was the last. Land area is never on the maps.
- Removing the final row leaves an empty table and unshaded maps, and the page says so. The overview does not come back unless the person asks ("Start from the overview").
- "Start again from a set" (the overview or a topic) **replaces** the rows; the panel says so beside the menu.

**Scrolling.** The page is a document and the window scrolls it. `twin.css` fixes `body` to the window (`height: 100%; overflow: hidden`) for the full-screen map; the other pages undo that in `housing.css` or `dictionary.css`, and `compare.html` loads neither, so nothing below the first screen could be reached. `compare.css` undoes it for `body.cmp-page` only. No wheel or touch listener is involved. A map does not take the wheel (`scrollWheelZoom: false`) and, on a touch screen, is not dragged (`dragging: !coarse()`), so one finger scrolls the page; a map zooms by its + and − buttons or a pinch. The table scrolls sideways inside its own frame.

**The maps.** One Leaflet map for each municipality, with the base map (lazy, as on the main map), the same cover, a scale bar and the boundary. Each is fitted to its municipality; "Same map scale" gives all the zoom of the largest. Centers are never tied together. When the maps' boxes change width (the panel opens or closes, the window is resized) each map is told its new size: the shared scale is worked out again, and without it a map the person has not moved is fitted again. The shading uses the engine's classes cut from all 78 municipios for the period shown (`E.breaks`), so a color means the same range in every map and does not change when a municipality is added or removed. A municipality without a value is left unshaded and says so.

**The figures** (`core/compare.js`; the page computes none of its own):

- `row(E, indicator, year, places)` resolves the period **once** for the dataset, then reads every municipality's value for that period from `E.values`.
- A value the source does not report has status `missing` and shows the engine's own words. It is never a zero and never another year's value (Arecibo, Plan Vital, December 2022: `docs/health-plan.md`).
- A chosen year a dataset does not have gives a row with no values and the years it has. A snapshot keeps its one date.
- The "Period" column keeps each dataset's kind of time: a five-year survey window, a fiscal or school year, a single date.
- A rescaling is offered only where `Core.normalize.options` offers it.
- Differences are in percentage points for a percentage and in the indicator's unit otherwise, from the first municipality, which is labeled the baseline. None is given when a value is missing. There is no overall score.
- The line chart shares one scale and lifts its pen at a missing year. CRECE and META-PR are separate datasets and are never joined.
- The overview rows are `OVERVIEW` in `core/compare.js`; the sets and the data panel's list come from the engine's datasets, so a new municipal dataset appears without a change here.
- The CSV has one line for each selected municipality and each row of the table (every municipality, also when a phone shows two): ids, value, unit, period, kind of period, and whether the cell is a value, missing, or has no data for the period.

**On a phone** two municipalities show at a time, with a selector for which two; the comparison keeps all of them.

### The brief (14 December 2026)

The **Brief** button turns the comparison into a page to print, save as a PDF or send as a link (`js/compare_brief.js`). Its address is the comparison's with `brief=1`, so the link gives the same municipalities, indicators and year.

It holds, in this order: the municipalities and the period; the table as it is on the page; for each row with a value in two or more municipalities, which has the highest and which the lowest; every cell without a value, with its reason; how to read the periods (a five-year estimate, a single date, a rescaled row); and the source and license of every indicator, from the same file the downloads use (`data/credits.json`).

It adds no figure and no score. "Highest" and "lowest" restate a row, and the page says a larger number is not always the better one (`Core.compare.brief`). A missing value is listed with its reason and is never a zero. The brief is in the page's language; a link opens the same brief in the other one. When printed, only the brief is on the paper. Its code and its Spanish are fetched on first use (the button, or a link with `brief=1`), so the comparison page loads no heavier than before.

## What it does not do

- The comparison maps show the base map, the boundary and the shaded indicator. They do not draw the main map's point and line layers (schools, stops, flood zones).
- There is no 3D comparison, and the 3D view does not draw the focus; it keeps `mf=` for the way back.
- Land area is a row of the overview only: once removed, it comes back with "Start from the overview", not from the data panel.
- On a touch screen a map cannot be dragged with one finger (that scrolls the page). After zooming in, a pinch moves it.
- "Same map scale" sets one zoom level. Leaflet's scale at a zoom changes slightly with latitude; across Puerto Rico the difference is under 1%.

## Tests

`tests/munifocus.test.js` (the cover, inside and outside, the comparison's set and address, `mf=`), `tests/compare.test.js` (periods, missing values, differences, trends, CSV, on the published files), and `tests/browser/muni_focus.js` (the journey in a real browser).

`tests/browser/compare_panel.js` measures the data panel, the selection and the scrolling in a real browser: `scrollY`, the list's `scrollTop` and each map's zoom, for the wheel over the page, a map and the panel, the PageDown / PageUp / Space / Home / End keys, a one-finger swipe on a map, the drawer, links, Back / Forward, the CSV, and the main map's own list. Its input is Chrome's own wheel, key and touch events sent through the DevTools Protocol. That is not a physical trackpad or finger. To check those by hand:

1. On a laptop, put the pointer over a map and scroll with two fingers: the page moves and the map does not zoom. The same over the table and over the data panel (the list scrolls first; at its end the page goes on).
2. Pinch on the trackpad over a map: the browser zooms the page, as anywhere else; the map keeps its zoom.
3. On a phone, swipe up with one finger starting on a map: the page scrolls. Pinch on a map: the map zooms.
4. On a phone, open "Choose data", scroll the list to its end and keep swiping: the page behind does not move. Close it: the page is where it was and scrolls.
5. Scroll to the end of the page: the last row of the trend is above the navigation bar.
