# Surface heat by barrio and municipio (`heat.py`)

Step 1 of the terrain and climate plan (`docs/terrain-climate-proposal-2026-11.md`, HANDOFF decision 80, approved 2026-11-04). Built on 2026-11-04 on branch `data/urban-heat-landsat`.

`heat.py` writes two files:

- `heat_series.json`: 5 datasets for the 78 municipios and Puerto Rico.
- `heat_barrio.json`: the same 5 datasets for the 901 barrios.

They are shaded on the map's Economy tab, in the group "Environment · Surface heat (Landsat)", by municipio or by barrio.

## What it measures, and what it does not

**Land surface temperature** is the radiative temperature of the ground, roofs, pavement and tree canopy, measured by Landsat's thermal infrared sensor (TIRS, about 100 m). It is **not the air temperature** people breathe. On a sunny morning, a dark roof or a parking lot can be 20 °C or more above the air, and a forest stays close to it.

Landsat passes Puerto Rico at about **10:30 local time**. The figures are mid-morning values on **clear** days of **June to September of the last three complete summers** (2024–2026 in this build). They do not show the afternoon peak, the night (step 2 of the plan, ECOSTRESS) or cloudy days.

**Elevation cools the land.** The Cordillera's barrios are cooler than the coast's because they are higher, as well as because of their trees. Compare places at similar heights.

## The figures (build of 2026-12-12)

| Key | What | Puerto Rico |
|---|---|---|
| `heat_lst_med` | Median land surface temperature, summer mornings (°C) | 33.4 |
| `heat_lst_p90` | 90th percentile: the hottest tenth of the land starts here (°C) | 40.5 |
| `heat_hot_land_pct` | Share of land above Puerto Rico's 90th percentile (%) | 10.0, by construction |
| `heat_res_hot` | 2020 residents on that land (estimate) | 1,239,940 |
| `heat_res_hot_pct` | The same, as a share of residents (estimate, %) | 37.7 |

- **Hottest municipios:** the dry south coast and the San Juan area. By median: Santa Isabel (42.8 °C), Salinas (41.1), San Juan (41.0), Lajas (40.6), Cataño (40.1) and Guánica (40.0).
- **Coolest municipios:** the Cordillera. Jayuya (29.5 °C), Maricao (29.6) and Adjuntas (29.7).
- **Residents on hot land:** 37.7% of residents live on the hottest tenth of the land. That is far above 10% because people live on the warmer lowland and urban land. Santa Isabel (91.1%), Salinas (80.1%) and Ponce (75.7%) have the highest shares. Lares and Maricao have none, and Orocovis has 10 residents.

## How it is made

**Scenes.** Every Landsat 8 and 9 Collection 2 Level-2 scene over Puerto Rico from June to September of the three summers, with less than 70% cloud cover.
- This build found 246 scenes, and 244 had at least one clear cell.
- They come from six path/rows (004–006 by 047–048), in UTM zones 19 and 20.
- They are read from Microsoft Planetary Computer's copy with its anonymous token. The AWS copy is requester-pays.

**Reading.** `raster.py` (`docs/raster.md`) reads each scene's surface temperature (ST_B10) and pixel quality (QA_PIXEL) at their first overview, 60 m.
- It uses HTTP range requests and only the tiles that hold land cells (`COG.values_at`): about 2 MB a scene for these two bands. The gap fill reads six more bands where USGS has no value, so the cache in `cache/heat/` holds 1.6 GB for the 246 scenes (measured 2026-11-04; this page first said 250 MB, which left out the gap fill's bands). Keep it outside a synced folder.
- A rebuild from the cache takes under 3 minutes and needs no network.

**Grid.** One 60 m grid in UTM zone 20 (EPSG:32620): 2,485,382 cells whose center is in a barrio.
- Each cell takes the scene pixel under its center.
- Scenes in zone 19 are mapped onto the grid with pyproj.

**Clear observations.** An observation counts when all of these hold:
- QA_PIXEL bit 6 says clear;
- bit 4 says no cloud shadow;
- bit 7 says not water;
- bit 0 says not fill.

There are 83.8 million clear observations in all.

**Cloud the flags miss (2026-12-11).** A clear observation colder than 0 °C is left out (`MIN_GROUND_C`): it is cloud, not ground. No ground in Puerto Rico is frozen on a summer morning, and the coolest cell of the build is at 22.0 °C.
- **Why the rule exists.** QA_PIXEL's clear bit looks at its cloud and dilated cloud flags, not at its cirrus flag, so high thin cloud can pass as clear and reads far below freezing. Up to this rule the median absorbed such views in most cells. It could not where a cell had few views: 244 cells around Pico del Este, in the El Yunque forest (barrios of Ceiba and Naguabo), had 4 views each, 2 or more of them cloud, and medians of -50 to -17 °C.
- **What it removes.** 768,564 observations, 0.92% of the clear ones, from 47 scenes (768,610 since the emissivity floor of 2026-12-12 below: 46 views it computes read below 0 °C). Two scenes of 2025-09-24 over the east hold 723,652 of them (72% and 70% of what those two scenes called clear). 63% of the removed observations carry the cirrus flag, against 0.3% of the rest.
- **What it changes.** 283 cells are left with fewer than 3 views and have no value, the 244 among them; 488 land cells in all have none. 444,392 cells' medians moved, 16,623 of them by more than 0.5 °C and 177 by more than 2 °C (8.0 °C at most), all upward. Puerto Rico's median stays at 33.4 °C; its 90th percentile went from 40.5 to 40.6 °C. 19 municipios' medians rose by 0.1 or 0.2 °C (Vieques 33.8 to 34.0) and 147 of the 901 barrios' medians changed, by 0.3 °C at most. The residents on the hottest tenth of the land went from 1,231,532 to 1,235,026 (Gurabo: 36.3% to 41.1% of its residents).
- **What it does not do.** Cloud that reads between 0 °C and the ground's temperature stays in; the median handles it as before. The water rule counts the views as the quality band gives them, so the water cells did not change.
- The test `test_a_clear_view_colder_than_freezing_is_cloud_and_is_left_out` covers the rule, and `notes.composite.cloud_floor` in `heat_series.json` records what it removed.

**Water.** A cell is water, and has no value, when QA_PIXEL calls it water in at least half of its cloud-free views (`WATER_SHARE`). The cloud-free views are the clear land observations above plus the views that differ from them only by the water bit.
- **Why the rule exists.** The water bit fails on murky water in some scenes. Before this rule (builds up to 2026-11-05) those few views counted as land, three were enough for a value, and the lagoons and reservoirs were drawn as the coolest ground: in Laguna San José the typical cell had 17 views of water and 5 wrongly called land. 92.6% of the cells that are water by this rule had a value then, with a median of 30.7 °C.
- **What it removes.** 11,832 cells, 0.48% of the grid: the lagoons of the San Juan area (San José, Los Corozos, La Torrecilla, Piñones, Condado), the reservoirs and the wide river mouths. Puerto Rico's median (33.4 °C) and 90th percentile (40.5 °C) did not move at one decimal. Ten municipios' medians rose by 0.1 or 0.2 °C (Carolina 35.3 to 35.5, Cataño 39.9 to 40.1), and 62 of the 901 barrios' medians changed, the most where a lagoon fills part of the barrio (one barrio of Carolina, 39.7 to 41.4 °C). The hottest tenth of the land now leaves the water out of its count, so its threshold rose a little and the residents on it went from 1,236,030 to 1,231,532.
- **What it keeps.** A cell seen as water in fewer than half of its views keeps its land observations: a shore, a river bank, the exposed bed of a reservoir at low level, a bridge over a lagoon. Its value comes only from the views the quality band calls land.
- **The file.** `heat.py` writes the water cells to `site/data/heat_water.json` (19 KB): runs along the grid's cell order (cells to skip, cells that are water), with the grid's corner, size and number of cells. `vegetation.py` reads it and leaves out the same cells (`docs/vegetation.md`, "Water"). No page loads it. `heat.py --check` compares it with the cache like the other files.
- The tests `test_a_cell_seen_as_water_in_half_of_its_views_has_no_value`, `test_water_cells_go_to_runs_and_back` and `test_the_water_file_is_read_only_for_its_own_grid` cover the rule and the file.

**Composite.** Each cell's value is the **median** of its clear views. A thin cloud edge that the flags miss reads cold, and a median barely moves because of it.
- The typical cell has 30 views. A cell needs at least 3; 488 of the 2,473,550 land cells have fewer and no value in this build.
- The median is exact: all observations are kept in memory.
- A mean clipped at 2.5 standard deviations was tried first and dropped. With fewer than 8 views, one outlier widens the spread so much that it can never be clipped. The test `test_composite_median_and_minimum_views` covers this case.

**Areas.**
- A cell belongs to the barrio whose outline (`barrios.geojson`) holds its center, as in `landslide.py`.
- Municipios and Puerto Rico **pool the cells** of their barrios. They are not averages of barrio figures.

**Hot land.** The cells above Puerto Rico's 90th percentile of the composite: 40.5 °C in this build.

**Residents.** Each 2020 census block with residents counts whole on the cell under its internal point.
- It counts in the barrio that the geography crosswalk gives it (`network.load_block_table` and `geo.block_barrios`, the rule of `exposure.py`). So the barrios' residents never exceed the crosswalk's and add up to the municipios'.
- 3,038 residents live in blocks whose point falls on a water cell (1,061, in 14 blocks) or off the generalized outlines (1,977). They count as not on hot land.
- These are estimates, rough for a barrio, where the edge of hot land can cut a block.

## Where USGS has no surface temperature (the gap fill)

The first build stopped on its own coverage check: only 86.8% of the cells had 3 clear views.
- **The gap is in the source, not the reader.** The cells without views were not cloudy. They formed whole areas: almost all of Aguada and Aguadilla, most of Rincón and Moca, about half of Isabela, and parts of the east (Fajardo, Luquillo).
- **The cause is emissivity.** USGS computes surface temperature with an emissivity from **ASTER GED**, a global emissivity dataset. Where ASTER GED has no value, USGS leaves ST_B10 empty in every scene. The scenes' emissivity band (ST_EMIS) is empty at those places, and their thermal radiance band (ST_TRAD) is not. Checked 2026-11-04 on LC09_L2SP_005047_20240608 and five other dates.

So there, and only there, `heat.py` computes the surface temperature itself with the same physics USGS uses:

- **Radiance and atmosphere.** It reads the scene's thermal radiance at the top of the atmosphere, upwelling and downwelling radiance, and atmospheric transmittance (ST_TRAD, ST_URAD, ST_DRAD, ST_ATRAN, all in every Level-2 scene).
- **Surface radiance.** It removes the atmosphere: L_surface = ((TRAD − URAD) / ATRAN − (1 − ε) · DRAD) / ε.
- **Temperature.** It inverts Planck's law with the band's constants K1 and K2 (Landsat 8: 774.8853, 1321.0789; Landsat 9: 799.0284, 1329.2405).
- **Emissivity ε.** It reads ε from NDVI (red and near infrared surface reflectance, SR_B4 and SR_B5) on a table fitted to **USGS's own emissivity**: the median of ST_EMIS for each NDVI step of 0.05, on six summer scenes of paths 004 and 005, 2.69 million clear pixels (`EMIS_NDVI` in `heat.py`).

**How good it is.**

- With USGS's own emissivity, this formula gives USGS's surface temperature within 0.15 K. That shows the radiance terms are read correctly.
- With the fitted emissivity, leaving each of the six scenes out of the fit in turn, the method gives USGS's value with a bias of −0.12 to +0.18 K and a spread of 0.60 to 0.85 K per pixel and view. A generic textbook emissivity from NDVI did worse: +0.52 K bias and 0.83 K spread.
- **Every build checks it again** (`fill_check`): on the three clearest scenes, every 7th clear cell where USGS has a value. The build stops if the bias passes 0.5 K or the spread 1.2 K. In this build:

| Scene | Pixels | Bias (K) | Spread (K) |
|---|---|---|---|
| LC08_L2SP_005047_20260926 | 215,211 | −0.12 | 0.81 |
| LC08_L2SP_005048_20260926 | 79,867 | −0.24 | 1.00 |
| LC09_L2SP_006048_20250704 | 1,850 | +0.21 | 0.48 |

- **What changes for a reader.** 13.5% of the cells are mostly filled. A cell's value is the median of about 30 views, and a barrio's of many cells, so the spread shrinks; the bias, a few tenths of a degree, stays. By comparison, the municipios range from 29.5 to 42.8 °C. The files record how much of each municipio was filled (`notes.gap_fill`): Aguada 99.8%, Aguadilla 99.7%, Rincón 95.2%, Moca 83.0%, Isabela 56.3%, Maricao 41.8%, Añasco 40.5%, Lares 35.0%, Las Marías 34.5%, Luquillo 29.0%, Fajardo 29.0%, San Sebastián 28.2%. Each dataset's caveats say so.

## Where USGS's emissivity is wrong (the emissivity floor, 2026-12-12)

USGS has a surface temperature at these places, but it is too high, in every scene.

- **What was seen.** Small blocks of 36 to 53 °C inside the forest of El Yunque, which reads about 30 °C around them. The hottest, at −65.7782, 18.2703, read 52.7 °C.
- **The cause is emissivity again.** In those blocks USGS's emissivity band (ST_EMIS, from ASTER GED) is 0.62 to 0.90. Dense vegetation has an emissivity near 0.98: the median of ST_EMIS on this grid's cells with NDVI of 0.8 or more is 0.986, and its first percentile on cells with NDVI of 0.6 to 0.8 is 0.932. With an emissivity that low, the same radiance gives a much higher temperature. The hottest cell has an emissivity of 0.71 and an NDVI of 0.87.
- **How far off.** On three clear scenes over El Yunque (LC09_L2SP_004047_20240921, LC09_L2SP_004048_20260826, LC08_L2SP_004047_20260903), USGS's temperature minus this build's own calculation, by USGS's emissivity: below 0.90, +6.8 to +9.3 K at the median (30 K at most); 0.90 to 0.93, +3.8 to +4.2 K; 0.98 and above, −0.1 to −0.2 K. USGS was never more than 2 K below.
- **It is not cloud and not the gap fill.** The values are the same in every scene, and of the views of the 142 cells above 36 °C around Pico del Este, 89% were USGS's own.

**The rule.** On a view where ST_EMIS is below 0.90 (`EMIS_FLOOR`) and the scene's own NDVI is at least 0.6 (`EMIS_GREEN_NDVI`), the build uses its own calculation, the gap fill's method above, and not USGS's value. NDVI comes from the same scene's red and near infrared bands, so the rule asks of each view: does the scene see vegetation here?

- **Why 0.90 and 0.6.** 0.90 is below the first percentile of USGS's own emissivity on vegetated cells, so the rule leaves USGS's value wherever its emissivity is merely low. From an NDVI of 0.6 up, the build's emissivity table gives 0.98 or more. Below 0.6 a low emissivity can be real (bare rock, metal roofs), and USGS's value stays.
- **What it changes.** 145,981 views are computed (`notes.emissivity_floor`), on 7,007 cells; 4,287 cells have most of their views computed. 6,693 cells' values changed, 6,692 of them downward: 5,467 by more than 2 °C, 3,953 by more than 5 °C, 839 by more than 10 °C, 23.6 °C at most. More than half (3,854) are in the south, below latitude 18.15° N; 375 are around El Yunque. The 52.7 °C cell reads 29.9 °C.
- **Check against the neighbors.** 5,084 of the cells lowered by more than 2 °C have three or more vegetated cells within 200 m that the rule did not touch. Before, they read 6.1 °C above those neighbors at the median; now 0.2 °C below (10th to 90th percentile: −2.3 to +1.5 °C).
- **What it changes in the figures.** Puerto Rico's median stays at 33.4 °C. Its 90th percentile went from 40.55 to 40.52 °C, which rounds to 40.5 and not 40.6. Seven municipios' medians fell by 0.1 °C (Cabo Rojo, Fajardo, Guánica, Lajas, Sabana Grande, San Germán, Trujillo Alto), and 44 barrios' medians changed, by 0.3 °C at most. Cells above 45.4 °C went from 29,706 to 28,931, and cells above 50 °C from 980 to 814.
- **Residents on hot land.** The lower threshold puts more cells just above it, so the residents on the hottest tenth of the land went from 1,235,026 to 1,239,940 (37.6% to 37.7%). A barrio whose residents sit on cells near the threshold can move a lot: Barceloneta went from 17.6% to 21.3% of its residents. Three barrios lost all their residents on hot land (31, 216 and 159 residents) because their hot cells were this error.
- **What it does not do.** A view with an emissivity of 0.90 to 0.93 keeps USGS's value, about 4 K high on vegetation in the El Yunque check. Land that is not vegetated keeps USGS's value whatever its emissivity: of the 814 cells above 50 °C, many have a low emissivity and a low NDVI, and this build does not decide whether those are real.
- **Cost.** The build reads one more band (ST_EMIS) of every scene, and the gap fill's six bands under the views it computes. The first build after this change downloads them; `cache/heat` keeps them.
- **Test.** `tests/test_heat.py`, "where USGS emissivity is impossible for vegetation the build computes the temperature": a forest at a known temperature, with USGS's value made from an emissivity of 0.71, comes back at the known temperature; bare ground and a view at 0.901 keep USGS's value.

## The surface on the map (HANDOFF decision 88, prototype)

The 60 m composite is also drawn as one picture, so a visitor sees every cell, not only the averages by area. In the 3D view it is draped on the terrain under the 3D buildings, which gives the look of a city's heat map seen at an angle; on the 2D map it lies under every other layer. Switch: Explore › Map layers › Environment and climate › "Surface heat, summer mornings" (`l=surfheat`), and the same row in the 3D view's Layers tab.

- **Files.** `heat.py` writes `heat_surface.png` (an indexed PNG of 127 color steps, transparent where there is no value, which includes the water cells; about 1.2 MB) and `heat_surface.json` (its corners, size, pixel size and scale), with `surface_image.py`. Both pages read them only when the switch is turned on.
- **Pixels.** One pixel is about one 60 m cell, in Web Mercator (the projection both maps stretch an image in). Each pixel takes the cell under its center, so nothing is invented between cells. The image is 3,649 × 1,210 pixels, under the 4,096 that every phone's WebGL can hold as one texture; Mona, Monito and Desecheo are left out because the sea between them and the main island would make it wider.
- **Scale.** Diverging, from `core/palettes.js` DIVERGING: gray at Puerto Rico's median (33.4 °C in this build), dark blue and dark red at the median minus and plus the larger distance to the 2nd and 98th percentiles, rounded up (21.4 to 45.4 °C); on this scale values beyond are drawn in the end colors. A rainbow scale like many city heat maps was not used: it is hard to read for people with color blindness and has no neutral middle.
- **Stored range (2026-12-11).** The image keeps more than the scale draws: its steps run to twice the scale's distance from the median (9.4 to 57.4 °C in this build), in steps of the same size (0.38 °C, 127 of them), and `heat_surface.json` says so under `stored`. Before, a cell above 45.4 °C was stored at 45.4, so the colors for a city in view could not tell its hottest ground apart: 29,706 cells then, 1.20% of the land with a value, and 3.8% of a view of San Juan (28,931 cells, 1.17%, in this build). The stored colors continue the scale's own into a darker blue and a darker red, so each step has its own color and the steps inside the scale keep the scale's colors. Values outside the stored range are stored at its ends, and `stored.beyond_pct` gives their share: 11 cells above 57.4 °C and none below 9.4 °C in this build.
- **Colors that follow the view (decision 88, 2026-11-06).** By default the colors are recomputed for the land in view after each move (`site/js/core/surfscale.js`, loaded with the image): gray at the median of the land in view, the darkest blue and red at the larger distance from it to the 2nd and 98th percentiles (at least 1 °C). Over San Juan, where most land is above the island's median, the city then shows its own hot and cool places instead of one red. In the 3D view the ground in view is the lower 60% of the screen, so a tilted camera's horizon does not count. The legend's switch goes back to Puerto Rico's fixed scale, and its numbers always say which scale is drawn. No value changes: each pixel keeps its measured step (0.38 °C each); only the color given to a step changes. `tests/surfscale.test.js` checks that the page reads the steps with the image's own palette.
- **Morning and night (decision 88, 2026-11-06).** The legend's "Hora: Mañana / Noche" switch shows the night composite of `ecostress.py` instead: `night_heat_surface.png` and `.json`, drawn the same way on the same grid (ECOSTRESS read at 70 m), with its own scale around Puerto Rico's night median (24.0 °C; 19 to 29 °C; stored from 14 to 34 °C in 127 steps of 0.16 °C). At night elevation dominates: the Cordillera and El Yunque stay coolest, the coasts and the San Juan metro area warmest. The Colors switch works on either image. `ecostress.py --from-cache` writes the night image without the NASA token, and the ECOSTRESS workflow keeps it with its files.
- **What the picture cannot show.** Landsat's thermal sensor sees about 100 m, so a street or a single roof is not resolved; a 10 m estimate by thermal sharpening with Sentinel-2 was tried (branch `data/heat-sharpen`, `heat_sharpen.py`) and not published: degrading the measured heat and sharpening it back beat plain smoothing only for targets of 180 m and coarser, so detail under that is not supported by the data (decision 88).
- **Check.** `python heat.py --check` also compares the image and its description with what the cache gives.

## Checks at every build

The build stops when any of these fails:

- Puerto Rico's median is between 25 and 45 °C (33.4).
- San Juan's median is above Puerto Rico's (41.0): urban heat.
- Jayuya's (29.5) and Adjuntas's (29.7) medians are below Puerto Rico's: the Cordillera.
- At least 95% of the land cells (the cells that are not water) have a value (100%).
- At least 150 scenes are found (246).
- The gap fill matches USGS (above).

`tests/test_heat.py` checks the scene reader, the composite and the published files:

- **The scene reader, on small Landsat-like scenes written in the test:** each QA flag, the scale to °C, cells outside a scene, and a zone-19 scene landing on the right cells.
- **The gap fill:** it recovers a known temperature from radiance made with the forward model.
- **The emissivity floor:** where USGS's emissivity is below 0.90 on vegetation, the build's own calculation replaces USGS's value; bare ground and views at the floor or above keep it.
- **The median:** odd, even and empty cells, and a cold outlier.
- **The water rule:** a cell seen as water in half of its cloud-free views has no value; one seen as water less often keeps its land views.
- **The published files:** shapes, ranges, residents that add up, Puerto Rico's 10%, and the physics above.

## Refresh

- **Unit `heat`** in `refresh/sources.json` runs `python heat.py --refresh`.
- **When it changes.** The source check (`usgs_landsat_c2_st`, calendar rule `summer`) turns each October, when a new summer is complete. The figures move then and only then.
- **Review.** A person reads the rebuild (review `human`), because a new summer moves every barrio's figures.
- **Cache.** `rebuild.yml` caches `cache/heat`, so a run downloads only the new summer's scenes.
- **Inputs.** The block table and the block-to-barrio table (`cache/network`, `cache/geo`) come from `network.py` and `geo.py`, as for `exposure.py`.

## License

USGS Landsat data are US Government work in the public domain; USGS asks for credit ("courtesy of the U.S. Geological Survey"). The source card is `usgs_landsat_c2_st` in `dictionary_src/sources.json`. Planetary Computer's terms cover access to its copy, not the data. No image is published, only figures by area.
