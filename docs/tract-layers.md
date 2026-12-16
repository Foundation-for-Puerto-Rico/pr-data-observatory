# Map switches on data already held: homes per km² and the census tract measures (2026-12-14, decision 136)

The project lead found the Housing, Economy, Public money and Education groups of the "Map layers" list nearly empty and approved a list of layers to add (HANDOFF decision 136). Most of the approved items are measures the observatory already publishes below the municipio, shown until now only as shaded datasets of the Analysis tab. This is the first step: two switches in the Housing group, in the 2D map and the 3D view. Both start switched off.

## Homes per km² (`homes`, `lyHomes`)

The housing inventory. It draws the property `h` (housing units of the 2020 Census) of `hex_grid.geojson` with the classes and colors of the hexagon grid's "Housing units" measure. No file is built: the layer is a second entry of `core/facilities.js` on the hexagon grid's file (`docs/hexgrid.md`). The hexagon grid of the Reference group keeps the measure in its picker.

## Persons per household (`hhsize`, `lyHhSize`)

`tract_layers.py` writes `site/data/tract_layers.geojson` (1.3 MB, read only when a tract switch is used): the outline of each census tract (`geo/tracts.geojson`, 939 tracts) with the newest window of two measures of `acs_tract.json`:

| Property | Measure | `acs_tract.json` key |
|---|---|---|
| `hs` | Persons per household (average household size, ACS table B25010) | `avg_household_size` |
| `la` | People living alone, % of households | `acs_living_alone_pct` |

Each has its margin of error at 90% confidence (`_m`) and 1 in `_u` when the margin is above 30% of the estimate or the value is a share of exactly 100% with no margin (one tract, for poverty), the observatory's rule for "less reliable" (`site/js/core/reliability.js`). Nothing is downloaded and no value is recalculated.

- **Source and license.** US Census Bureau, American Community Survey 5-year estimates (source `acs5`) and the Census cartographic boundary file: US Government work.
- **What the reader must know.** Measured on the file of 2026-12-14 (ACS 2020-2024, 920 tracts with a value): persons per household runs from 1.90 (5th percentile) to 2.98 (95th), the middle tract has 2.45, and the middle margin of error is 0.29. Many neighboring tracts differ by less than the margin. One tract is flagged less reliable for persons per household and 459 for people living alone. The layer's note states the count for the measure in view, the pop-up gives each value with its margin, and the help text says so.
- **Left out: overcrowded homes.** The first build held it as a third measure. By the observatory's rule the value is less reliable in all 920 tracts that have one (an estimate of zero with any margin counts), so a map of it would be noise. It stays in the Analysis tab, where the hatching says so. This follows the rule of `docs/small-area.md`: below the municipio, publish a measure only when under half of the areas are flagged.
- **Privacy.** Published survey estimates by tract; no household is identified.

## Home value, rent and age of homes; income, poverty and work; adults with a bachelor's degree (items H4, H5, E1, E2, D5)

Three more switches read the same file, one in each topic group, so the tract outlines are downloaded once:

| Switch (key, checkbox) | Group | Property | Measure | `acs_tract.json` key | Less reliable, of tracts with a value |
|---|---|---|---|---|---|
| `tracthome`, `lyTractHome` | Housing | `hv` | Median value of owner-occupied homes, US dollars (B25077) | `median_home_value` | 71 of 908 |
| | | `gr` | Median gross rent, US dollars per month (B25064) | `median_gross_rent` | 330 of 857 |
| | | `yb` | Median year the structure was built (B25035) | `median_year_built` | 0 of 915 |
| `tractincome`, `lyTractIncome` | Economy | `mi` | Median household income, US dollars per year (B19013) | `median_hh_income` | 331 of 911 |
| | | `pv` | People below the poverty level, % (B17001) | `poverty_pct` | 320 of 920 (319 with a wide margin, 1 at exactly 100% with none) |
| | | `em` | Employed civilians, % of residents 16 and over (B23025) | `employment_rate_pct` | 117 of 921 |
| `tractschool`, `lyTractSchool` | Education | `ba` | Adults 25 and over with a bachelor's degree or higher, % (B15002) | `bachelors_pct` | 350 of 921 |

A measure of `core/facilities.js` may carry `fmt`: `'usd'` writes the value and its margin in dollars, `'year'` writes a calendar year with no thousands separator. The classes are near the fifths of the tract values of 2020-2024, on round numbers. For year built the ramp runs from dark (older) to light (newer), because the older homes are the ones to look at beside the hazard layers.

### The rule that decides which measures get a switch

`docs/small-area.md` publishes a measure below the municipio only when under half of the areas are less reliable. `tract_layers.py` applies it: the build stops when a measure of `MEASURES` is flagged in half or more of the tracts that have a value, and `tests/test_tract_layers.py` checks it. Measured on `acs_tract.json` of 2026-12-14 (ACS 2020-2024), these measures that decision 136 approved fail, and have no switch:

| Approved item | Measure | Less reliable, of tracts with a value |
|---|---|---|
| H3 Vacant homes | Vacant homes, % (`vacancy_pct`) | 607 of 922 |
| | Vacant for no stated reason, % (`other_vacant_pct`) | 825 of 922 |
| | Seasonal homes, % (`seasonal_pct`) | 894 of 922 |
| H5 Rent and home value | Rent as a share of income (`median_rent_pct_income`) | 534 of 804 |
| E2 Work and car access | Unemployment rate (`unemployment_rate_pct`) | 914 of 919 |
| | Households with no vehicle, % (`no_vehicle_hh_pct`) | 880 of 920 |
| D5 Schooling of adults | Adults with no high school diploma, % (`acs_no_hs_pct`) | 525 of 921 |
| H2 | Overcrowded homes, % (`overcrowded_pct`) | 920 of 920 |

So item H3 has no switch at all, E2 shows the share of residents who work in place of unemployment, and H5 and D5 show the measures that pass. The failing measures stay in the Analysis tab, where the hatching marks the less reliable areas. A later ACS window can change the counts either way: the build's stop and the test say so when it does.

### Adding another tract measure

Add it to `MEASURES` in `tract_layers.py`, run the file (it stops when the measure fails the rule above), and add it to a switch of `core/facilities.js` with `file: 'tract_layers.geojson'`, or a new switch as `docs/layers.md` describes ("Adding a layer"); a new switch also goes in the `TRACT` table of `core/facilities.js`, which gives it the tract pop-up and note.

## Checks

`python tract_layers.py --check` rebuilds from the inputs and fails when the published file differs. `tests/test_tract_layers.py` checks the file against `acs_tract.json`, the flags and the classes of the legend.
