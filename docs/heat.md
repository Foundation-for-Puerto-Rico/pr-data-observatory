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
| `heat_lst_p90` | 90th percentile: the hottest tenth of the land starts here (°C) | 40.3 |
| `heat_hot_land_pct` | Share of land above Puerto Rico's 90th percentile (%) | 10.0, by construction |
| `heat_res_hot` | 2020 residents on that land (estimate) | 1,281,345 |
| `heat_res_hot_pct` | The same, as a share of residents (estimate, %) | 39.0 |

- **Hottest municipios:** the dry south coast and the San Juan area. By median: Santa Isabel (42.7 °C), Salinas (40.8), San Juan (40.8), Lajas (40.0), Cataño (39.8) and Guánica (39.5).
- **Coolest municipios:** the Cordillera. Jayuya (29.5 °C), Maricao (29.6) and Adjuntas (29.7).
- **Residents on hot land:** 39.0% of residents live on the hottest tenth of the land. That is far above 10% because people live on the warmer lowland and urban land. Santa Isabel (91.6%), Salinas (81.3%) and Cataño (76.4%) have the highest shares. Lares and Maricao have none; Orocovis has 24 residents and Las Marías 28.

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
- **What it removes.** 768,564 observations, 0.92% of the clear ones, from 47 scenes (768,754 since the emissivity floor of 2026-12-12 below: 190 views it computes read below 0 °C). Two scenes of 2025-09-24 over the east hold 723,652 of them (72% and 70% of what those two scenes called clear). 63% of the removed observations carry the cirrus flag, against 0.3% of the rest.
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

**Hot land.** The cells above Puerto Rico's 90th percentile of the composite: 40.3 °C in this build.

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
- **The cause is emissivity again.** Emissivity says how well a surface gives off heat as radiation (1 is a perfect emitter). Green land is near 0.98: the median of USGS's emissivity band (ST_EMIS, from ASTER GED) on views with an NDVI of 0.6 or more is 0.985. In those blocks it is 0.62 to 0.90. With an emissivity that low, the same radiance gives a much higher temperature. The hottest cell has an emissivity of 0.71 and an NDVI of 0.87.
- **USGS lists the cause.** Its page of known issues of Collection 2 has the entry "Vegetation Adjustment Anomaly in Surface Emissivity input for Landsat Collection 2 Surface Temperature" (https://www.usgs.gov/landsat-missions/landsat-collection-2-known-issues, read 2026-12-12). ASTER GED is an average of 2000 to 2008. USGS adjusts it to the vegetation each Landsat scene sees, and then sets the places that were bare in ASTER's years (ASTER NDVI below 0.5) back to the emissivity of bare soil. USGS says this gives a wrong emissivity and a wrong surface temperature wherever vegetation has changed much since, and that the procedure will be refined for Collection 3. The page gives no size for the error and no advice to users.
- **It is not cloud and not the gap fill.** The values are the same in every scene, and of the views of the 142 cells above 36 °C around Pico del Este, 89% were USGS's own.

### The evidence (`python heat.py --emissivity-check`)

Two measurements on the 3 clearest scenes of each path and row (18 scenes). The command prints both again from the caches.

**1. The same radiance, two emissivities.** On green views (the scene's NDVI is 0.6 or more; every third clear cell), USGS's temperature minus the build's own calculation. Both start from the scene's radiance; the build's own uses the emissivity USGS itself typically gives to land of that greenness (`EMIS_NDVI`).

| USGS's emissivity | Green views | USGS minus own, median (K) | 10th to 90th percentile (K) |
|---|---|---|---|
| below 0.90 | 5,012 | +7.12 | +5.60 to +12.28 |
| 0.90 to 0.93 | 10,643 | +3.91 | +3.36 to +4.94 |
| 0.93 to 0.95 | 35,855 | +2.39 | +1.99 to +3.02 |
| 0.95 to 0.96 | 54,770 | +1.59 | +1.31 to +1.91 |
| 0.96 to 0.97 | 88,839 | +0.98 | +0.69 to +1.28 |
| 0.97 to 0.98 | 148,247 | +0.26 | −0.04 to +0.62 |
| 0.98 and above | 1,581,937 | −0.16 | −0.26 to −0.05 |

USGS's temperature rises by 0.68 K for each 0.01 of emissivity under the build's own. Wang et al. (2015) give the same size: an emissivity error of 0.006 moves the temperature by about 0.4 K. The line has no break: this table alone does not say where USGS's emissivity stops being wrong.

**2. The same land, a few cells away.** The first table says how much the emissivity matters, not which emissivity is right. So each green cell (NDVI of 0.6 or more in `vegetation.py`'s Sentinel-2 composite) is compared with the green cells within 200 m whose emissivity is normal (0.97 or more) and whose NDVI is within 0.1 of its own (at least 5 of them). Land of the same greenness a few cells away has about the same temperature. The cell minus its neighbors, at the median:

| USGS's emissivity (the cell's median) | Cells compared | By day, USGS as given (K) | By day, this build (K) | By night, ECOSTRESS (K) |
|---|---|---|---|---|
| below 0.90 | 2,097 | +7.02 | +0.03 | 0.00 |
| 0.90 to 0.93 | 4,394 | +4.04 | +0.14 | 0.00 |
| 0.93 to 0.95 | 12,851 | +2.51 | +0.17 | 0.00 |
| 0.95 to 0.96 | 19,053 | +1.71 | +0.27 | 0.00 |
| 0.96 to 0.97 | 36,003 | +1.11 | +1.01 | 0.00 |
| 0.97 to 0.98 | 53,561 | +0.48 | +0.47 | 0.00 |
| 0.98 and above | 59,207 (of a sample of 60,000) | +0.01 | +0.01 | 0.00 |

- **The two tables agree.** The cells with a low emissivity read hotter than the same kind of land beside them by what the first table predicts from the emissivity alone: +7.0 against +7.1 K, +4.0 against +3.9, +2.5 against +2.4, +1.7 against +1.6, +1.1 against +1.0. One measurement compares places and the other compares calculations, and they agree to about 0.1 K. The excess is the emissivity's, not the land's.
- **By night the cells are like their neighbors.** `ecostress.py`'s night composite comes from a NASA product that retrieves the emissivity with the temperature from the instrument's own bands (ECO_L2T_LSTE), not from ASTER GED. At every level of USGS's emissivity the cells read as their neighbors do (10th to 90th percentile about −0.4 to +0.4 K). Night and day are different hours, so this does not measure the day's error; it shows the cells are the same land.
- **After the rule** the computed cells read within 0.3 K of their neighbors.

**The rule.** On a view where ST_EMIS is below 0.96 (`EMIS_FLOOR`) and the scene's own NDVI is at least 0.6 (`EMIS_GREEN_NDVI`), the build uses its own calculation, the gap fill's method above, and not USGS's value. NDVI comes from the same scene's red and near infrared bands, so the rule asks of each view: does the scene see green land here?

- **Why 0.96.** It is the emissivity of bare soil. For Landsat's thermal band 10, Wang et al. (2015, table 8, from the ASTER spectral library) give 0.966 for soil and 0.973 for vegetation. USGS's own emissivity over Puerto Rico has a median of 0.964 to 0.965 on bare land (views with an NDVI of 0.1 to 0.3). Green land does not have less emissivity than bare soil, so below 0.96 on a green view USGS's value is the bare-soil value of its known issue, or less. From 0.96 up, USGS's value is inside what the literature gives for soil and vegetation, and the build has no ground to replace it.
- **Why not lower.** The floor was 0.90 at first (the blocks of El Yunque), and 0.93 was considered. The tables show no break at either: just above 0.93 the cells read 2.5 K too hot, on land that by night is like its neighbors. Under 0.96 every correction is well above the method's own error: nine in ten are of more than 1.3 K, and the build's check of the method against USGS finds a bias within 0.25 K and a spread of 0.5 to 1.0 K per view (a cell's value is the median of about 30 views).
- **Why not higher.** At 0.96 to 0.97 the cells read about 1.0 K above their neighbors, and at 0.97 to 0.98 about 0.5 K. Those emissivities are inside the published range, the correction would come close to the method's own error, and it would replace USGS's value on 10% of the green views and not 5.6%. They stay as USGS gives them, and this is a stated limit.
- **Why 0.6.** From an NDVI of 0.6 up, the build's table gives 0.9795 or more, and the NDVI threshold method counts land above 0.5 as fully vegetated (Wang et al. 2015). Below 0.6 a low emissivity can be real (bare rock, metal roofs), and USGS's value stays.
- **Green land among buildings.** Of the cells the floor of 0.96 lowered by more than 1 °C, 16,892 of a sample of 40,000 have neighbors to compare with. Those with no built or bare land within 200 m read 0.1 K above their neighbors after the rule (2.1 K before). Those with 15% to 40% of built or bare land around read 1.0 K above (2.7 before), and the 43 with 40% or more, 2.2 K above (4.0 before). The rule nowhere makes green land cooler than its green neighbors. Green land beside buildings stays warmer than green land away from them, as it should under a sensor that sees about 100 m.

**What it changes.**

- **Views and cells.** 3,281,489 views are computed (3.9% of the clear ones; `notes.emissivity_floor`), on 157,652 cells; 74,354 cells (3.0% of those with a value) have most of their views computed.
- **Against USGS's values as given.** 133,202 cells changed (5.4%), all but 9 downward (those 9 by 0.3 °C at most): 84,420 by more than 1 °C, 36,194 by more than 2 °C, 4,800 by more than 5 °C, 843 by more than 10 °C, 23.6 °C at most. Of the cells lowered by more than 1 °C, 51,848 (61%) are south of latitude 18.15° N and 1,396 are around El Yunque. The 52.7 °C cell reads 29.9 °C.
- **Two steps on the same day.** The floor of 0.90 changed 6,693 cells and moved Puerto Rico's 90th percentile from 40.55 to 40.52 °C. The floor of 0.96 changed 128,395 cells against that build and moved it to 40.31 °C. The figures below compare those two builds.
- **In the figures.** Puerto Rico's median stays at 33.4 °C (33.44 to 33.40). Its 90th percentile went from 40.5 to 40.3 °C. The medians of 35 municipios changed, most in Lajas (40.6 to 40.0 °C), Guánica (40.0 to 39.5), Sabana Grande (35.0 to 34.6) and Cataño (40.1 to 39.8). The medians of 309 barrios changed, by 1.0 °C at most. Cells above 45.4 °C went from 28,931 to 27,949, and cells above 50 °C from 814 to 804.
- **Residents on hot land.** Hot land is the hottest tenth of the land, so it is always a tenth. The rule cools green land in the dry south and west, so less of that tenth is there and more is in the cities: Lajas's share of hot land went from 51.5% to 46.0%, and Guánica's from 41.7% to 37.9%. More residents live on the land that took its place: 1,239,940 became 1,281,345 (37.7% to 39.0%). By municipio the share moved most in Culebra (54.2% to 36.9%), Camuy (8.9% to 14.7%), Guánica (73.3% to 68.6%) and Juncos (34.6% to 39.3%). A small barrio's residents can sit on a few cells near the threshold: in one barrio of 367 residents, all were on hot land before and 56 are now.
- **Other files.** The water cells (11,832), the cells with a value (2,473,062), the map's scale (21.4 to 45.4 °C) and the night files do not change. In `urban_heat.json` the day value of 309 barrios and four rank correlations (by 0.01) changed; the Urban heat page's text states one of them, morning with night, now 0.83 (0.82 before). In `vegetation_series.json` the check's correlation went from −0.896 to −0.895.
- **What it does not do.** A green view with an emissivity of 0.96 to 0.97 keeps USGS's value, about 1 K high (51,909 green cells have their median emissivity there). Land that is not green keeps USGS's value whatever its emissivity: of the 804 cells above 50 °C, many have a low emissivity and a low NDVI, and this build does not decide whether those are real. A cell that is green in some scenes and bare in others gets the rule on its green views only.
- **When to look again.** USGS says Collection 3 will refine its vegetation adjustment. When `heat.py` moves to Collection 3, run the command again: if the first table is flat, the floor is no longer needed.
- **Cost.** The build reads ST_EMIS of every scene, and the gap fill's six bands under the views it computes. The first build after a change downloads them; `cache/heat` keeps them. A rebuild from the cache took 8 minutes on 2026-12-12.
- **Tests.** `tests/test_heat.py`: a forest at a known temperature, with USGS's value made from an emissivity of 0.71 or 0.959, comes back at the known temperature; bare ground and a view at 0.961 keep USGS's value; and the two tables of the command give the known answer on made-up views and cells.
- **Sources.** USGS, Landsat Collection 2 Known Issues (above). Wang et al. (2015), "An Improved Mono-Window Algorithm for Land Surface Temperature Retrieval from Landsat 8 Thermal Infrared Sensor Data", Remote Sensing 7(4), 4268, https://www.mdpi.com/2072-4292/7/4/4268 (table 8; NDVI thresholds; sensitivity to emissivity). Malakar, N. K. et al. (2018), "An Operational Land Surface Temperature Product for Landsat Thermal Data: Methodology and Validation", IEEE Transactions on Geoscience and Remote Sensing 56(10), https://doi.org/10.1109/TGRS.2018.2824828 (the method USGS's adjustment is based on, as its page says; the paper itself was not read for this check).

## The surface on the map (HANDOFF decision 88, prototype)

The 60 m composite is also drawn as one picture, so a visitor sees every cell, not only the averages by area. In the 3D view it is draped on the terrain under the 3D buildings, which gives the look of a city's heat map seen at an angle; on the 2D map it lies under every other layer. Switch: Explore › Map layers › Environment and climate › "Surface heat, summer mornings" (`l=surfheat`), and the same row in the 3D view's Layers tab.

- **Files.** `heat.py` writes `heat_surface.png` (an indexed PNG of 127 color steps, transparent where there is no value, which includes the water cells; about 1.2 MB) and `heat_surface.json` (its corners, size, pixel size and scale), with `surface_image.py`. Both pages read them only when the switch is turned on.
- **Pixels.** One pixel is about one 60 m cell, in Web Mercator (the projection both maps stretch an image in). Each pixel takes the cell under its center, so nothing is invented between cells. The image is 3,649 × 1,210 pixels, under the 4,096 that every phone's WebGL can hold as one texture; Mona, Monito and Desecheo are left out because the sea between them and the main island would make it wider.
- **Scale.** Diverging, from `core/palettes.js` DIVERGING: gray at Puerto Rico's median (33.4 °C in this build), dark blue and dark red at the median minus and plus the larger distance to the 2nd and 98th percentiles, rounded up (21.4 to 45.4 °C); on this scale values beyond are drawn in the end colors. A rainbow scale like many city heat maps was not used: it is hard to read for people with color blindness and has no neutral middle.
- **Stored range (2026-12-11).** The image keeps more than the scale draws: its steps run to twice the scale's distance from the median (9.4 to 57.4 °C in this build), in steps of the same size (0.38 °C, 127 of them), and `heat_surface.json` says so under `stored`. Before, a cell above 45.4 °C was stored at 45.4, so the colors for a city in view could not tell its hottest ground apart: 29,706 cells then, 1.20% of the land with a value, and 3.8% of a view of San Juan (27,949 cells, 1.13%, in this build). The stored colors continue the scale's own into a darker blue and a darker red, so each step has its own color and the steps inside the scale keep the scale's colors. Values outside the stored range are stored at its ends, and `stored.beyond_pct` gives their share: 11 cells above 57.4 °C and none below 9.4 °C in this build.
- **Colors that follow the view (decision 88, 2026-11-06).** By default the colors are recomputed for the land in view after each move (`site/js/core/surfscale.js`, loaded with the image): gray at the median of the land in view, the darkest blue and red at the larger distance from it to the 2nd and 98th percentiles (at least 1 °C). Over San Juan, where most land is above the island's median, the city then shows its own hot and cool places instead of one red. In the 3D view the ground in view is the lower 60% of the screen, so a tilted camera's horizon does not count. The legend's switch goes back to Puerto Rico's fixed scale, and its numbers always say which scale is drawn. No value changes: each pixel keeps its measured step (0.38 °C each); only the color given to a step changes. `tests/surfscale.test.js` checks that the page reads the steps with the image's own palette.
- **Morning and night (decision 88, 2026-11-06).** The legend's "Hora: Mañana / Noche" switch shows the night composite of `ecostress.py` instead: `night_heat_surface.png` and `.json`, drawn the same way on the same grid (ECOSTRESS read at 70 m), with its own scale around Puerto Rico's night median (24.0 °C; 19 to 29 °C; stored from 14 to 34 °C in 127 steps of 0.16 °C). At night elevation dominates: the Cordillera and El Yunque stay coolest, the coasts and the San Juan metro area warmest. The Colors switch works on either image. `ecostress.py --from-cache` writes the night image without the NASA token, and the ECOSTRESS workflow keeps it with its files.
- **What the picture cannot show.** Landsat's thermal sensor sees about 100 m, so a street or a single roof is not resolved; a 10 m estimate by thermal sharpening with Sentinel-2 was tried (branch `data/heat-sharpen`, `heat_sharpen.py`) and not published: degrading the measured heat and sharpening it back beat plain smoothing only for targets of 180 m and coarser, so detail under that is not supported by the data (decision 88).
- **Check.** `python heat.py --check` also compares the image and its description with what the cache gives.

## Checks at every build

The build stops when any of these fails:

- Puerto Rico's median is between 25 and 45 °C (33.4).
- San Juan's median is above Puerto Rico's (40.8): urban heat.
- Jayuya's (29.5) and Adjuntas's (29.7) medians are below Puerto Rico's: the Cordillera.
- At least 95% of the land cells (the cells that are not water) have a value (100%).
- At least 150 scenes are found (246).
- The gap fill matches USGS (above).

`tests/test_heat.py` checks the scene reader, the composite and the published files:

- **The scene reader, on small Landsat-like scenes written in the test:** each QA flag, the scale to °C, cells outside a scene, and a zone-19 scene landing on the right cells.
- **The gap fill:** it recovers a known temperature from radiance made with the forward model.
- **The emissivity floor:** where USGS's emissivity is below 0.96 on green land, the build's own calculation replaces USGS's value; bare ground and views at the floor or above keep it.
- **The evidence for the floor:** the two tables of `python heat.py --emissivity-check` give the known answer on made-up views and cells.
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
