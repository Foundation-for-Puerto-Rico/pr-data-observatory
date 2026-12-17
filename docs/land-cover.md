# Land cover (GeoAI sources step B)

Plan: `docs/geoai-sources-proposal-2026-11.md`, section B (HANDOFF decision 91). Code: `landcover.py` (the figures and the image), `site/js/landcover.js` (the map layer, loaded on first use).

## What visitors get

- **Explore › Environment and climate › Land:** a new **Land cover** layer on the 2D map. Each cell of about 60 m is drawn in the most common class of the latest year: trees, rangeland (grass and shrubs), crops, built area, bare ground, flooded vegetation (such as mangroves) and water. The legend lets a reader untick classes to hide them; a click gives the class under the point.
- **Seven datasets by barrio and municipio, every year since 2017** (group "Environment · Land cover (Impact Observatory)"), for the map's shading, the area profiles, the workbench and the study areas: the share of the land in each of the six land classes, and the share of the area that is water.

- **Land cover change** (the same menu): the land that was one class in 2017-2019 and another in 2022-2024, in the color of what it became. The legend gives the hectares each class gained and hides classes; a click gives the old and the new class. Four datasets by barrio and municipio go with it: the share of the land that changed class, became built area, became trees, and stopped being trees.

## The source

Impact Observatory, Microsoft and Esri, *10m Annual Land Use Land Cover (9-class)*, version 2: one map a year from 2017, made by a deep-learning model from a year of Sentinel-2 images, at 10 m. The publisher states an average accuracy above 75%. A new year is added each January.

- **Licence:** CC BY 4.0. Credit: Impact Observatory, Microsoft and Esri. The layer's attribution and the source card carry it.
- **Access:** the open bucket `io-10m-annual-lulc` of the Registry of Open Data on AWS, no account. Impact Observatory's STAC catalog lists the files; Puerto Rico is in the UTM supercells 19Q (west of 66° W, EPSG:32619) and 20Q (east of it, EPSG:32620). Only the tiles over Puerto Rico are read, by HTTP range requests (`raster.py`).
- **One version for every year:** the publisher advises against mixing versions, so every year comes from version 2. When a new version replaces it, all years are read again.
- **Classes:** 1 water, 2 trees, 4 flooded vegetation, 5 crops, 7 built area, 8 bare ground, 9 snow and ice, 10 clouds, 11 rangeland; 0 is no data. Clouds mean the model had no clear image: those pixels are left out, not counted as land.

## How the figures are made (`landcover.py`)

1. **Cells.** The 60 m grid of `heat.py` (UTM zone 20): the cells whose center is in a barrio, about 2.5 million. A cell counts whole in the barrio that holds its center.
2. **Points.** Each cell holds 36 points 10 m apart, the centers of the 10 m pixels under it. East of 66° W the grid and the 20Q map share their projection and pixel edges, so the 36 points are exactly the cell's 36 pixels. West of it the points are moved into UTM zone 19 and each takes the 19Q pixel under it.
3. **Counts.** For each year and cell, how many of the 36 points fall in each class. They are kept in `cache/landcover/` (outside the synced folder), so a rebuild and `--check` read no map again.
4. **Shares.** Land classes as a share of the land (the points that are not water, clouds, snow or no data). Water as a share of the area (the points that are not clouds or no data). Municipios and Puerto Rico pool their barrios' points; they are not averages of barrio shares.
5. **The image.** Each cell's most common class in the latest year, one cell per pixel, in Web Mercator like the heat and slope images. Mona, Monito and Desecheo are left out of the image, not of the figures.

6. **The change** (`landcover_change.py`, called by `landcover.py`): see the next section.

**Checks that stop the build:** each year, Puerto Rico's trees between 40% and 80% of the land and built area between 6% and 25%; San Juan and Cataño more than 35% built; Maricao and Las Marías more than 70% trees; clouds under 2% of the points; the points cover 97% to 112% of the barrios' area; Puerto Rico's built share moves less than 3 points from one year to the next.

**Colors.** Seven classes told apart by color alone, so every pair was measured with `docs/analysis/palettes-2026-10/colour_vision.py` (CIEDE2000 under normal vision and the three kinds of dichromacy). The closest pair is trees and built area under tritanopia, 7.3 apart (5 is clear). Crops are orange, not yellow: yellow crops sat 3.6 from rangeland under protanopia. The change layer draws small marks, so over a dark base map or a satellite picture its trees and built area take lighter colors (`ON_DARK`; closest pair 8.0).

```
python landcover.py               # read the maps (first time: the tiles of 16 files) and write the four files
python landcover.py --year 2019   # count one year into the cache only; several can run at once
python landcover_check.py         # the comparison with ESA WorldCover (about 45 MB the first time; needs the maps' tiles in cache/landcover/ and cache/buildings/)
python landcover.py --check       # rebuild from the cache, no network; exit 1 if a published file differs
```

## The change, 2017-2019 to 2022-2024

A cell counts as changed when its most common class is the same in 2017, 2018 and 2019, the same in 2022, 2023 and 2024, and the two differ. Measured on 2026-12-15 over the 2,485,382 cells:

| Way to compare | Cells marked as changed |
|---|---|
| 2017 against 2024 | 9.8% (about 88,000 ha); only 55% of them changed class once, the rest flipped back and forth |
| Two steady years at each end | 3.3% (29,490 ha) |
| **Three steady years at each end (used)** | **1.3% (11,345 ha)** |
| The same rule on alternating years (2017, 2019, 2021 against 2018, 2020, 2022), where a lasting change cannot show | 0.08% (739 ha) |

The last row is the flicker that passes the rule by chance, about 7% of what the rule finds. It does not measure errors that last for years.

- **What is missed.** 17.0% of the cells hold no class through one of the periods. They are never counted as changed and stay in the shares' denominator, so the shares are more likely low than high there.
- **Shares.** Changed cells over all the area's cells, cells that are water in both periods left out.

| Was, 2017-2019 | Became, 2022-2024 | Hectares |
|---|---|---|
| Rangeland | Trees | 4,583 |
| Trees | Built area | 1,761 |
| Built area | Trees | 1,153 |
| Rangeland | Built area | 856 |
| Trees | Rangeland | 816 |
| Rangeland | Crops | 636 |
| Crops | Rangeland | 468 |

- **Built area to trees is a warning.** Built land seldom becomes forest. Many of those 1,153 ha are homes among trees that the model reads as built in one period and as trees in the other, and the same happens the other way (next section).
- **Hurricane María.** The first period holds September 2017 and the two years after it, but the new trees are not regrowth after the storm: only 0.8% of the land that went from rangeland to trees lost tree cover in 2017, against 11.5% of the land that stayed trees (`docs/tree-cover-loss.md`).
- **Where.** New built area is largest in Rincón (1.70% of the land), Dorado (1.01%) and Las Piedras (0.75%). New trees are largest in Vega Alta (2.56%), Mayagüez (2.55%) and San Sebastián (1.61%).
- **The image.** One color per pair of classes: the new class's color, with three more steps of blue for each place of the old class, so the page reads both from one picture. At the island's scale a 60 m cell is smaller than a screen pixel, so below zoom 11 the page draws squares of 180 or 300 m in the most common change of their cells, and the legend says they are larger than the land that changed.

## A second map: ESA WorldCover (2026-12-15)

`landcover_check.py` compares this map with ESA WorldCover 10 m of 2020 (v100) and 2021 (v200), at the same 89.5 million points, and counts the building footprints of `buildings.py` in each cell. Every figure is in `docs/analysis/worldcover-2026-12/agreement.json`. Neither map is the truth: agreement says how sure a class is, not which map is right.

The two maps agree on 72.8% of the points in 2020 and 74.2% in 2021 (kappa 0.50 and 0.53). Comparing each cell's most common class gives almost the same (73.1% and 74.5%), so the disagreement is not about pixels that do not line up.

| 2021 | This map, % of the land | ESA, % of the land | ESA agrees, % of this map's class | This map agrees, % of ESA's class |
|---|---|---|---|---|
| Trees | 57.3 | 72.1 | 96.0 | 76.2 |
| Rangeland (ESA shrubland and grassland) | 14.0 | 16.0 | 63.3 | 55.4 |
| Crops | 2.6 | 0.8 | 25.5 | 87.4 |
| Built area | 25.3 | 9.3 | 36.2 | 98.2 |
| Bare ground | 0.1 | 0.2 | 53.3 | 15.9 |
| Flooded vegetation (ESA wetland and mangroves) | 0.6 | 1.5 | 64.2 | 26.8 |
| Water (not land) | | | 74.7 | 84.7 |

- **Trees are sure where this map shows them** (96%). It shows fewer than ESA.
- **Built area is the main difference.** ESA's built land is almost all inside this map's. In the other two thirds of this map's built area ESA sees trees, mostly, and grass. That land is not empty: it holds 5.3 buildings a hectare, with roofs on 5.7% of it, against 15.7 and 24.5% where both maps say built. It is mostly homes among yards and trees, which this map calls built and ESA does not.
- **Crops are weak.** ESA confirms a quarter of them and reads grass or shrubs in about half.

**What it says about the change.** ESA has no map of 2017-2019 or 2022-2024, so it cannot confirm a change. The footprints have one date only (Overture's October 2026 release, traced from pictures of many dates). Together they show which changes are plausible. ESA's columns count the cells where its two maps agree.

| Cells | Hectares | Hold a building today | Buildings a hectare | ESA trees | ESA built |
|---|---|---|---|---|---|
| Built area in both periods | 186,566 | 80.9% | 10.1 | 50.6% | 38.9% |
| Trees in both periods | 451,149 | 4.9% | 0.2 | 98.9% | 0.0% |
| Rangeland in both periods | 67,947 | 2.4% | 0.1 | 15.5% | 0.2% |
| Trees to built area | 1,761 | 47.3% | 2.8 | 94.2% | 0.1% |
| Built area to trees | 1,153 | 42.1% | 2.2 | 96.3% | 0.1% |
| Rangeland to built area | 856 | 39.9% | 3.1 | 26.0% | 1.7% |
| Rangeland to trees | 4,583 | 2.6% | 0.1 | 77.1% | 0.1% |

- **Trees to built area and built area to trees look alike today.** Real construction would hold clearly more buildings than land that stopped being built. Many of both are homes among trees that the maps read one way and then the other. Neither is proof of construction or of regrowth, and the legend and the dictionary say so.
- **Rangeland to built area is more plausible:** the cells hold about as many buildings as those, but land that stayed rangeland holds almost none. The footprints have no date, so when they were built is not known.
- **Rangeland to trees is the best supported:** ESA already read trees in 77.1% of those cells, against 15.5% of steady rangeland.

ESA WorldCover is CC BY 4.0: © ESA WorldCover project / Contains modified Copernicus Sentinel data (2020, 2021) processed by ESA WorldCover consortium. [Data on AWS](https://registry.opendata.aws/esa-worldcover-vito/).

## How to read it

- **A model's reading, not a survey.** About three pixels in four are right on average. A pixel can change class from one year to the next without a change on the ground (a pasture read as crops one year, rangeland the next). Read changes between years as a trend over several years, not as one year's jump.
- **Classes are about cover, not use.** "Built area" is buildings, roads and paved ground; a park with trees reads as trees. "Crops" are crops planted by people below tree height; a crop grown under trees or as tall as trees reads as trees.
- **Coastal barrios.** The Census outlines include a strip of sea in some coastal barrios, so their water share counts some sea.
- **Small barrios.** A barrio of a few blocks has few cells; one cell is 0.36 hectares.

## Results (2026-12-14)

| Puerto Rico, % of the land | 2017 | 2019 | 2021 | 2023 | 2024 |
|---|---|---|---|---|---|
| Trees | 58.5 | 55.2 | 57.3 | 58.1 | 61.6 |
| Rangeland | 14.2 | 15.4 | 14.0 | 12.4 | 10.7 |
| Crops | 2.8 | 3.2 | 2.6 | 2.9 | 2.8 |
| Built area | 23.8 | 25.6 | 25.3 | 25.9 | 24.0 |

Water is 1.1% to 1.2% of the area, bare ground 0.1% to 0.3% and flooded vegetation 0.6% to 0.7% of the land. Clouds cover 0.01% to 0.21% of the points, and the points cover 100.9% of the barrios' area (the Census outlines' land and water area). In 2024 the most built municipios are San Juan (83.9%), Bayamón (68.4%) and Trujillo Alto (67.5%); the most wooded are Maricao (94.5%), Ciales (91.9%) and Las Marías (91.7%); Santa Isabel has the most crops (47.8%) and Lajas the most rangeland (40.4%).

- **Built area is broad.** About a quarter of Puerto Rico's land reads as built, more than the 25% first set as the check's ceiling, which was raised to 30%. The comparison with ESA WorldCover (above) measures why: two thirds of it are homes among yards and trees.
- **Year-to-year noise.** Trees move from 55.2% to 61.6% and rangeland from 15.4% to 10.7% between 2019 and 2024, mostly in 2024. Read such moves as the model's reading of each year's images until the other sources confirm them; the change layer counts only classes held for three years.

## Not done here

- **Tree cover loss by year** (Hansen): built on 2026-12-16, `docs/tree-cover-loss.md`. The **"How the land changed" page** is a later step of section B.
- **3D view:** no land cover or change layer yet.
