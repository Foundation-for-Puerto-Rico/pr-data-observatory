# Housing switches on data already held: homes per km² and persons per household (2026-12-14, decision 136, items H1 and H2)

The project lead found the Housing, Economy, Public money and Education groups of the "Map layers" list nearly empty and approved a list of layers to add (HANDOFF decision 136). Most of the approved items are measures the observatory already publishes below the municipio, shown until now only as shaded datasets of the Analysis tab. This is the first step: two switches in the Housing group, in the 2D map and the 3D view. Both start switched off.

## Homes per km² (`homes`, `lyHomes`)

The housing inventory. It draws the property `h` (housing units of the 2020 Census) of `hex_grid.geojson` with the classes and colors of the hexagon grid's "Housing units" measure. No file is built: the layer is a second entry of `core/facilities.js` on the hexagon grid's file (`docs/hexgrid.md`). The hexagon grid of the Reference group keeps the measure in its picker.

## Persons per household (`hhsize`, `lyHhSize`)

`tract_layers.py` writes `site/data/tract_layers.geojson` (1.2 MB, read only when the switch is used): the outline of each census tract (`geo/tracts.geojson`, 939 tracts) with the newest window of two measures of `acs_tract.json`:

| Property | Measure | `acs_tract.json` key |
|---|---|---|
| `hs` | Persons per household (average household size, ACS table B25010) | `avg_household_size` |
| `la` | People living alone, % of households | `acs_living_alone_pct` |

Each has its margin of error at 90% confidence (`_m`) and 1 in `_u` when the margin is above 30% of the estimate, the observatory's rule for "less reliable" (`site/js/core/reliability.js`). Nothing is downloaded and no value is recalculated.

- **Source and license.** US Census Bureau, American Community Survey 5-year estimates (source `acs5`) and the Census cartographic boundary file: US Government work.
- **What the reader must know.** Measured on the file of 2026-12-14 (ACS 2020-2024, 920 tracts with a value): persons per household runs from 1.90 (5th percentile) to 2.98 (95th), the middle tract has 2.45, and the middle margin of error is 0.29. Many neighboring tracts differ by less than the margin. One tract is flagged less reliable for persons per household and 459 for people living alone. The layer's note states the count for the measure in view, the pop-up gives each value with its margin, and the help text says so.
- **Left out: overcrowded homes.** The first build held it as a third measure. By the observatory's rule the value is less reliable in all 920 tracts that have one (an estimate of zero with any margin counts), so a map of it would be noise. It stays in the Analysis tab, where the hatching says so. This follows the rule of `docs/small-area.md`: below the municipio, publish a measure only when under half of the areas are flagged.
- **Privacy.** Published survey estimates by tract; no household is identified.

## Adding the next tract measures

Decision 136 also approved vacant homes, age of homes, rent and home value, income and poverty, work and car access, and the schooling of adults, all held in `acs_tract.json`. For each: add the measure to `MEASURES` in `tract_layers.py`, run it, and add the switch as `docs/layers.md` describes ("Adding a layer"), with `file: 'tract_layers.geojson'`. One file serves every tract switch, so the outlines are downloaded once.

## Checks

`python tract_layers.py --check` rebuilds from the inputs and fails when the published file differs. `tests/test_tract_layers.py` checks the file against `acs_tract.json`, the flags and the classes of the legend.
