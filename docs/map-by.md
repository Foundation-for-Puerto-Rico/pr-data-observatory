# The map by region or district (decision 133, step 3b, 2026-12-11)

The 2D map can shade its datasets on larger areas than the 78 municipios: the 7 tourism regions of the Puerto Rico Tourism Company, the 8 senatorial districts or the 40 representative districts of the plan of 2022. It answers "show me the 40 House districts shaded" with one value for each district.

- **Where:** Settings › Area of any shaded layer card. The menu keeps "Municipalities" (the default) and "Barrios" (when the dataset has them, `econ_level.js`), then a group "Larger areas, for the whole map": Tourism regions (7), Senatorial districts (8), Representative districts (40).
- **For the whole map:** the choice applies to the one or two datasets the map shades. Choosing it on one card shows it on the other; a barrio choice is cleared. "Municipalities" on any card, or "Back to municipalities" in the legend, puts the map back.
- **The address:** `mb=tourism`, `mb=senate` or `mb=house` (`docs/view-state.md`).

## How an area gets its value

Each value is made from the area's municipios by `core/mapby.js` (`Core.mapby.value`), with the rules of the regional and district profiles (`profile_region.js`, `docs/regions.md`):

| Kind of value | Area's value | Mark |
|---|---|---|
| A count or a dollar total (shown as published, or as a share of the island) | the sum of its municipios | Σ |
| A count per resident, per 1,000 residents or homes, per km², per job, or its change; a rate whose parts are published (unemployment, vacancy) | the sum of the parts over the sum of the base | ⊕ |
| Any other rate, ratio, median or level | the average of its municipios weighted by what the figure is about: residents, land for a share of land, households, renters, workers… (`docs/regions.md`) | ≈ (an estimate) |
| A figure no sum or average of municipios can give (`NONE` in `profile_region.js`) | no value; the legend says so | |
| The same with a municipio split between districts | the municipio counted by the share of its 2020 Census residents who live in the district (`data/geo/districts.json`) | Σ*, ⊕* (estimates) |

- An area has no value when one of its municipios has none, so a sum is never short of a municipio.
- A percentile among the municipios has no meaning for an area: that layer is not shown by area, and the legend names it.
- The island's own value (for an index or a difference from Puerto Rico) is the island's, as on the municipal map.
- Dollars are adjusted for inflation when the layer is.

## What the map and the legend show

- **One dataset:** its five classes, cut from the areas' values with the layer's own method (quantiles, equal intervals, natural breaks or its own limits). The rows count areas.
- **Two datasets:** the two-dataset grid, each dataset cut in thirds of the areas' values; the squares count areas, and a chosen square lights its areas and names them.
- **The year shown:** by area, the classes are cut from the year shown, not from all years together ("Same classes in every year" applies to the municipal map). Building every year's values for every area would slow each redraw.
- **Seven or eight areas:** thirds and fifths of seven values say little, so the legend also lists the areas' values in order, both datasets side by side.
- **The note under the legend:** how the values shown were made (only the marks used), and three limits of the data:
  - the pattern a map shows depends on the areas it is drawn on (the modifiable areal unit problem [1]);
  - an area's value says nothing of each person or barrio in it;
  - circles stay at the municipios.
- **Hover** an area for its name, each dataset's value with its mark, and its municipios (a split one marked "part"); a representative district gives the places it holds (`districts.json` `where`).
- **No hatching:** a municipio's margin of error or small count says nothing of an area's value (`reliability.js` returns no flag for an area engine). The "withheld" note still counts areas left without a value.

## What stays by municipio

- Circles.
- The pop-up of a click, the workbench, the table and side by side.
- The 3D view (it keeps `mb=` in the link, not applied).
- "Groups within" (step 3a) is not offered while the map is by area: the areas already are the groups.

## Code

- `core/mapby.js`: `value()` (one area's value and how it was made) and `engine()`, an engine whose places are the areas. It shares the datasets of the municipal engine and replaces `calc` and `moe`, so the legend (`core/stack.js`), the colors and the grid read areas as they read municipios. `E.units` gives the noun the legend counts with ("40 representative districts").
- `econ_mapby.js`: loads the outlines and the area lists, draws the areas, the hover card and the legend block. It is loaded on first use with `core/mapby.js` and `profile_region.js` (`economy.js` `ecMapByDraw`), with its Spanish (`I18N.load('mapby')`). The map's first load does not grow.
- `mapby_geo.py` writes `data/geo/mapby.geojson`: the 7 tourism regions as the union of their municipios, the 8 senatorial districts as the union of their 5 representative districts. The representative districts are drawn from `data/legislative_districts.geojson`. `--check` compares the published file with a fresh build.

## Tests

- `tests/mapby.test.js`:
  - the areas' weights add up to each municipio once;
  - 9 dataset views in each of the 55 areas against the sums, pooled rates and weighted averages written apart, with their marks; a withheld municipio leaves its area empty;
  - a count summed over the areas of each kind gives the island;
  - the legend counts areas, cuts thirds of the areas' values, names a chosen square's areas and hatches none.
- `tests/test_mapby_geo.py`: the published outlines are a fresh build, valid, and cover their parts' land to within 0.5%.

## Sources

- [1] Openshaw, S. (1984). *The Modifiable Areal Unit Problem.* Concepts and Techniques in Modern Geography 38. Norwich: Geo Books.
- The areas: `docs/regions.md` (tourism regions) and `docs/legislative-districts.md` (the districts of the plan of 2022).
