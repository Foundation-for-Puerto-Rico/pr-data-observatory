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
| `i=key,key~norm` | the rows: dataset keys, with a rescaling (`perkm2`, `per1000`…) where the dataset offers one |
| `mi=key~norm` | the indicator the maps are shaded by |
| `y=2022` | the year for every row; absent = each indicator's own latest period |
| `t=` | the topic chosen |
| `bm=` | the base map |
| `ss=1` | same map scale |
| `d=1` | differences from the first municipality |
| `pp=0,3` | on a phone, the two shown |

Unknown ids, unknown datasets and rescalings a dataset does not offer are left out when read. Each change is a history entry, so Back and Forward work. "Save view" keeps a comparison in this browser (`twin.compare`); it is apart from the map's saved maps, which open `index.html`.

**The maps.** One Leaflet map for each municipality, with the base map (lazy, as on the main map), the same cover, a scale bar and the boundary. Each is fitted to its municipality; "Same map scale" gives all the zoom of the largest. Centers are never tied together. The shading uses the engine's classes cut from all 78 municipios for the period shown (`E.breaks`), so a color means the same range in every map and does not change when a municipality is added or removed. A municipality without a value is left unshaded and says so.

**The figures** (`core/compare.js`; the page computes none of its own):

- `row(E, indicator, year, places)` resolves the period **once** for the dataset, then reads every municipality's value for that period from `E.values`.
- A value the source does not report has status `missing` and shows the engine's own words. It is never a zero and never another year's value (Arecibo, Plan Vital, December 2022: `docs/health-plan.md`).
- A chosen year a dataset does not have gives a row with no values and the years it has. A snapshot keeps its one date.
- The "Period" column keeps each dataset's kind of time: a five-year survey window, a fiscal or school year, a single date.
- A rescaling is offered only where `Core.normalize.options` offers it.
- Differences are in percentage points for a percentage and in the indicator's unit otherwise, from the first municipality, which is labeled the baseline. None is given when a value is missing. There is no overall score.
- The line chart shares one scale and lifts its pen at a missing year. CRECE and META-PR are separate datasets and are never joined.
- The overview rows are `OVERVIEW` in `core/compare.js`; topics and the "Add indicator" list come from the engine's datasets, so a new municipal dataset appears without a change here.
- The CSV has one line for each municipality and indicator: ids, value, unit, period, kind of period, and whether the cell is a value, missing, or has no data for the period.

**On a phone** two municipalities show at a time, with a selector for which two; the comparison keeps all of them.

## What it does not do

- The comparison maps show the base map, the boundary and the shaded indicator. They do not draw the main map's point and line layers (schools, stops, flood zones).
- There is no 3D comparison, and the 3D view does not draw the focus; it keeps `mf=` for the way back.
- "Same map scale" sets one zoom level. Leaflet's scale at a zoom changes slightly with latitude; across Puerto Rico the difference is under 1%.

## Tests

`tests/munifocus.test.js` (the cover, inside and outside, the comparison's set and address, `mf=`), `tests/compare.test.js` (periods, missing values, differences, trends, CSV, on the published files), and `tests/browser/muni_focus.js` (the journey in a real browser).
