# Simulations (`simulations.html`)

A page of the Knowledge Area for simulations: what could happen, step by step, on the map. The first one is storm surge, the second closes roads. A third section plays real fire records month by month, the fourth walks out of a tsunami zone, and the fifth shows the sea level by year. Built 2026-12-23, 24, 28 and 30.

## Rules for every simulation

1. It says "Simulation, not a forecast" beside the map, and what it assumes and leaves out on the same page.
2. A model of our own is published only after a check against real events, with the result shown, and a review by a specialist. A model run by an agency is named as theirs.
3. It points to the official source for emergencies and evacuation, and never replaces it.
4. Results are for areas, never for one house: the surge map stops at zoom 14.
5. It works in both languages, with the keyboard and on a phone. Nothing starts playing on its own.
6. It runs in the visitor's browser: no choice is sent anywhere.

## 1. Storm surge by hurricane category

**The model is NOAA's.** The National Hurricane Center's SLOSH "Maximum of MEOWs" maps for Puerto Rico (November 2018): the deepest water that surge may bring to each place, at high tide, over many simulated hurricanes of one category. They are the maps `exposure.py` already counts residents with (`docs/exposure.md`, section 9).

**`surge_surface.py`** draws them smaller:

- Cells of about 10 m are grouped in blocks of 6 by 6 (about 60 m). A block is wet when at least half of its cells are, with the median depth of the wet ones.
- Depth is kept in the four classes of NOAA's map: up to 3 ft, 3 to 6, 6 to 9, more than 9.
- The five categories go in one indexed PNG of 79 KB. The color of a pixel is a code (its class in each category), not a color to look at. The page reads it once and paints only the pixels on screen, so changing category loads nothing.

| Category | Land that may flood (NOAA's cells) | Drawn in blocks | Residents |
|---|---|---|---|
| 1 | 99.5 km² | 93.8 km² | 15,961 |
| 2 | 159.3 km² | 155.2 km² | 27,108 |
| 3 | 223.6 km² | 220.2 km² | 46,689 |
| 4 | 289.2 km² | 287.4 km² | 70,504 |
| 5 | 368.2 km² | 367.3 km² | 120,934 |

The residents and homes are those of `exposure_municipio.json`. The block drawing loses some narrow strips of coast, most in category 1 (6%).

**Rebuild.** `python surge_surface.py`, only when NOAA replaces the 2018 maps (refresh source `nhc_slosh`, with `python exposure.py --surge --refresh` first). `--check` builds again and compares. Text: edit `docs/analysis/simulations-2026-12/make_page.py`, run it, then `python i18n.py`.

## 2. Close a road or a bridge

**The model is the Observatory's own estimate.** A visitor closes any road at a point, up to ten at once. The page counts the residents left with no open road to a hospital, and those whose drive to one grows by 5 minutes or more, by barrio.

| File | What it does |
|---|---|
| `road_closures.py` | Writes `site/data/road_closures.json`: where each 2020 Census block and each hospital joins the road graph, and the result of closing each bridge of the National Bridge Inventory alone. `--check` rebuilds and compares. About half a minute. |
| `site/js/closures.js` | The same model in the browser. One closure takes about 60 ms. |
| `site/js/closures_page.js` | The map, the lists, the flood button and the address (`#x=<lng>,<lat>;…&f=1`). |

**How it works.** Roads, blocks and hospitals are those of `cutoff.py`: the OpenStreetMap graph (`roads.bin`) read in both directions, 36,390 blocks on their nearest road, 71 hospitals. The drive is the fastest one at the planning speed of each road class. A closure is one point: the rest of the road stays open up to it. On a divided road the roadway in the other direction, within 45 m, closes too.

**The flood button.** It closes at once the 23,477 stretches of road that `cutoff.py` closes in FEMA's 1% annual chance flood area, by the same rules: expressways and the spans of sound bridges stay open. The file holds the first and the last closed point of each one, because no one can pass either.

| Result | This model | Published (`cutoff_series.json`) |
|---|---|---|
| Residents with no open road to a hospital | 531,988 (16.2%) | 532,031 (16.2%) |
| of them, on a street that floods | 257,286 | 255,628 |
| of them, on a dry street | 274,702 | 276,403 |
| Residents with a drive 5 minutes or more longer | 601,706 | not measured |

The two agree because they use the same roads and the same rules. On the same census table, `cutoff.py` gives exactly the figures of this model: the small differences come from block points that the Census has moved since November. This shows that the program is right, not that the model matches a real flood. It is a worst case, with the 1% flood everywhere at once.

**Nothing loads until the visitor opens it.** The road graph is 3.4 MB compressed, so it is under "on first use" in the page's budget.

**The hospitals.** They are the places of OpenStreetMap whose name says hospital or medical center. On 2026-12-28 two were taken out that do not serve residents: a veterinary hospital and a prison's medical center (`conditions.NOT_FOR_RESIDENTS`). No one more is cut off without them; the residents with a longer drive in the flood case went from 597,792 to 601,706. The list still has places that look psychiatric or for rehabilitation: which ones should count is a question for the specialist.

**The bridges.** Of 2,426 bridges, 1,890 were closed one at a time. The other 536 have no road within 60 m, or another road passes within 15 m without meeting theirs (an overpass), so the inventory's point does not say which road they carry. 85 bridges cut someone off and 373 delay someone by 5 minutes or more. Those with the same result as another are listed once. The lists say who depends on a bridge, not how likely it is to close.

**The check: four bridges that hurricanes closed.** The news gives the place, not the bridge's number. We matched each one in the inventory by its road, river and position, and three of the four also have a temporary bridge there (numbers that begin with E).

| Bridge | What the news said | What the model gives | Match |
|---|---|---|---|
| 014991, Río Abajo, Utuado (Maria, 2017) | [27 families with no road out](https://ensegundos.do/2017/10/20/a-un-mes-del-huracan-puerto-rico-batalla-sin-electricidad-y-con-areas-inaccesibles) | 96 residents with no open road | yes |
| 014621, San Lorenzo, Morovis (Maria, 2017) | [Reached only through Orocovis, with difficulty](https://www.metro.pr/noticias/2017/10/02/la-isla-menos-morovis-se-queda-sin-puente-rio-grande) | No one cut off; 607 residents delayed, up to 14.5 minutes more | yes |
| 005051, PR-603, Utuado (Fiona, 2022) | [Residents have other routes](https://www.primerahora.com/noticias/policia-tribunales/notas/colapsa-puente-en-barrio-salto-arriba-de-utuado-arrastrado-por-la-creciente/) | Less than 1 minute more | yes |
| 006721, PR-752, Antigua, Arroyo (Maria, 2017) | [The only connection of about 130 families](https://www.primerahora.com/noticias/puerto-rico/notas/indignacion-y-frustracion-en-el-barrio-antigua-de-arroyo/) | No one cut off; 218 residents delayed, up to 23.8 minutes more | no |

Four cases are few, and the model was too optimistic in one: a road on the map may not be passable. The times were not checked against real trips.

**Still missing (rule 2):** the review of a specialist in roads or emergency management. Until then the page stays in review and says so.

**Rebuild.** `python road_closures.py` after any new `roads.bin`, `flood.geojson`, `bridges.geojson` or `gazetteer.json`. The file holds the hash of its `roads.bin`; a test fails when they differ.

## 3. Satellite fire detections, month by month

**Real records, not a simulation**, and the page says so. A fire spread model was tested in December 2026 on seven mapped fires and was not accurate enough to publish: it overlapped the real burned areas by 35%, and a plain circle by 33%.

| File | What it does |
|---|---|
| `fires.py` | Writes `site/data/fires_monthly.json` with `fires_series.json`; `--months` writes it alone, without a key. The detections of the complete years (2019 to 2025) by month and municipio. |
| `site/js/fires_page.js` | The map, the month control, the year menu, the chart and the table. The address keeps the month and the year (`#fm=<1-12>&fy=<year>`). |

The data and the municipio outlines load when the section comes near. The map colors whole municipios and never draws a point, because a 375 m pixel can hold a house (`docs/fires.md`). The color classes are the same for all the years together and for one year, so a single year looks lighter.

**The check.** The twelve months add up to the yearly count of `fires_series.json` in each of the 78 municipios and seven years (`tests/test_fires.py`).

**Refresh.** The refresh unit `fires` rebuilds both files. A new year enters when NASA publishes its complete file.

## 4. Walk out of a tsunami zone

**The model is the USGS's**, in two data releases of 2025 (both CC0): [walking-time maps for 16 simulated tsunamis](https://doi.org/10.5066/P13QYXUT) and [residents by census place](https://doi.org/10.5066/P13GXERU), with those whose walk takes longer than the wave if they leave right away, after 5 minutes or after 10.

| File | What it does |
|---|---|
| `tsunami_walk.py` | Writes `site/data/tsunami_walk.json` and one picture for each coast. About 15 seconds. `--check` rebuilds and compares. |
| `site/js/tsunami_page.js` | The map, the coast and wait menus, the minutes, the chart and the table. The address keeps them (`#tc=<n or s>&td=<0, 5 or 10>&tm=<minute>`). |
| `docs/analysis/simulations-2026-12/tsunami_check.py` | Our own count of the residents in the zones, to compare with the USGS's. |

**One tsunami for each coast**: of the 16, the one with the most residents in its zone. It is the most severe one on the maps, not the most likely.

| Residents | North (PR_FEMA03, magnitude 8.2) | South (PR_MuTr15, magnitude 7.5) |
|---|---|---|
| In the zone | 51,854 | 2,488 |
| Without enough time, leaving right away | 1,164 | 23 |
| After waiting 5 minutes | 5,955 | 44 |
| After waiting 10 minutes | 21,085 | 100 |

**How we read the minutes.** The metadata says that 0 is less than one minute, but only 0.1% of the streets have a 0 and 30% have a 1. We read a value of n as up to n minutes.

**The check.** With 2020 census blocks and street lengths we counted the residents of the zones again: 52,979 on the north coast (2% more than the USGS) and 2,902 on the south (17% more). In San Juan, 16,841 against 18,805. Where few people live in the zone the difference is large (Manatí: 570 against 40), because we spread a block's residents evenly along its streets and the USGS places them on buildings. The residents without enough time were not checked: that needs the wave's arrival times.

**What the page does not show.** The minute at which the wave arrives, because the files do not have it. The rest of the coast: the USGS measured no walking time for the west, and the official zones (Red Sísmica) state no license. The page links to them and says that it does not replace them.

## 5. Sea level rise by year

**Both parts are NOAA's**: the heights by year and scenario (its 2022 report, at the San Juan tide gauge) and the maps of the land under water at each foot. We only join them, and count the 2020 residents with `exposure.py`.

| File | What it does |
|---|---|
| `sea_level_rise.py` | Writes `site/data/sea_level_rise.json` (heights at two gauges, areas, places) and `sea_level_rise.png` (131 KB). About half a minute. `--check` rebuilds and compares; `--refresh` asks NOAA for the heights again. |
| `site/js/sea_level_page.js` | The map, the scenario and year controls, the figures, the chart and the tables. `simulations_page.js` loads it when the section comes near. The address keeps the choices (`#ls=<0 to 4>&ly=<year>&lb=1`; `lb` is the table by barrio, which loads `exposure_barrio.json`). |
| `site/js/twin3d.js` (`SCENARIOS`) | The same heights in the 3D view, to 2150. A test compares them with the JSON. |

NOAA's central value in feet above the level of the maps, and the residents of the map below and of the map above:

| Scenario | 2050 | 2070 | 2100 |
|---|---|---|---|
| Low | 0.7: 3,392 to 11,005 | 0.95: 3,392 to 11,005 | 1.3: 11,005 to 16,777 |
| Intermediate-Low | 0.9: 3,392 to 11,005 | 1.3: 11,005 to 16,777 | 1.9: 11,005 to 16,777 |
| Intermediate | 0.98: 3,392 to 11,005 | 1.6: 11,005 to 16,777 | 3.5: 25,302 to 42,393 |
| Intermediate-High | 1.2: 11,005 to 16,777 | 2.4: 16,777 to 25,302 | 5.1: 63,851 to 87,127 |
| High | 1.4: 11,005 to 16,777 | 3.1: 25,302 to 42,393 | 6.9: 87,127 to 111,795 |

**Always two numbers.** A height falls between two of NOAA's maps, so the page gives the count of the map below and of the map above, never a number in between. Under 1 ft the map below is NOAA's 0 ft map (3,392 residents). `sea_level_rise.py` counts it with `exposure.py`'s own blocks, point rule and barrios, because the exposure files start at 1 ft.

**The two numbers are not a minimum and a maximum.** They hold for NOAA's central value. NOAA also gives a low and a high value, and the page shows their counts beside them: from the map at or below the low value to the map at or above the high one. Intermediate in 2050 goes from 3,392 (0 ft) to 16,777 (2 ft), and High in 2100 from 87,127 (6 ft) to 150,858 (8 ft). The maps have their own error too. NOAA's [FAQ](https://coast.noaa.gov/data/digitalcoast/pdf/slr-faq.pdf) says: "Based on the accuracy of the elevation and tidal surface data used as mapping inputs, users should round to the nearest one-foot mapping increment to view potential impacts."

**What a count is.** Residents of the 2020 census blocks whose internal point (at or near the center) falls in the flooded area. A block counts whole, in or out.

**Where the heights start.** From mean higher high water of 1983-2001, which the page calls the average high tide of 1983-2001. By 2020 all five scenarios were already 10 cm (0.3 ft) above it: 7 cm since 2005 and the 3 cm explained below. A height just under a foot is printed with two decimals (0.98 ft), so that it does not read as the whole foot.

**The two starting points.** NOAA's API gives the heights above 2005 (its value for 2005 is zero in every scenario; the [Sea Level Rise Viewer FAQ](https://coast.noaa.gov/data/digitalcoast/pdf/slr-faq.pdf) says "The 2022 projections actually start in 2005"). The maps start from mean higher high water of the 1983-2001 tidal epoch. The [2022 report](https://cdn.oceanservice.noaa.gov/oceanserviceprod/hazards/sealevelrise/noaa-nos-techrpt01-global-regional-SLR-scenarios-US.pdf), section 2.4, says: "Note that the current National Tidal Datum Epoch (NTDE) has a baseline of 1992 (midpoint of the 1983–2001 epoch). Comparisons between the projections here and calculations tied to the NTDE will require an adjustment between 1992 and 2000 (see Table A1.2 for offsets)." NOAA gives two sizes, 2 cm from 1992 to 2000 and 1 cm from 2000 to 2005, in Table A1.2 for the Caribbean and in its [API for each gauge](https://api.tidesandcurrents.noaa.gov/dpapi/prod/webapi/product/slr_projectionOffsets.json?station=9755371). So we add 3 cm (0.1 ft): the sum is ours. From 2030 to 2100 it moves two of the 40 cases over a whole foot, both from under 1 ft to over it: Low in 2080 and Intermediate-Low in 2060.

**Why San Juan stands for all of Puerto Rico.** NOAA gives projections for one more gauge, Magueyes Island (Lajas). To 2100 the two differ by 2 cm at most, and with the 3 cm they always fall between the same two maps. Without them they would differ in two cases (Intermediate-High in 2090 and 2100), because the heights there are within 1 cm of a whole foot. After 2100, which only the 3D view shows, they differ in two (Intermediate-High in 2110 and 2140).

**The picture.** A cell of 0.0005 degrees (about 55 m) takes what NOAA's polygons say at its center. Land under water, without what is already wet on the 0 ft map:

| Feet | NOAA's polygons, km² | Drawn, km² | | Feet | NOAA's polygons, km² | Drawn, km² |
|---|---|---|---|---|---|---|
| 1 | 91.4 | 91.5 | | 6 | 341.9 | 342.0 |
| 2 | 152.3 | 152.7 | | 7 | 386.0 | 386.3 |
| 3 | 199.3 | 200.0 | | 8 | 432.0 | 432.4 |
| 4 | 246.4 | 246.7 | | 9 | 468.1 | 468.3 |
| 5 | 298.1 | 298.2 | | 10 | 500.9 | 500.5 |

NOAA's areas are measured on a grid five times finer. The low areas not connected to the sea (9 to 25 km²) are drawn within 0.3 km².

**Residents already on wet ground.** 3,392 of the residents counted at every foot (of 11,005 at 1 ft) are in blocks whose point is wet in NOAA's 0 ft map. The page says so beside the figures.

**A recount with current GDAL.** Counting the exposure files' residents again with a current GDAL gives slightly different totals at three heights: 87,113 at 6 ft (published: 87,127), 111,765 at 7 ft (111,795) and 185,639 at 9 ft (185,279). The differences are in Luquillo, Toa Baja and Loíza. The cause is not confirmed. The published files were not rebuilt.

**Shared links.** The section's script loads late, and by then a link of the page's menu may have replaced the address. `simulations_page.js` keeps the address the page opened with, and the fires, tsunami and sea level sections read it behind the current one. A link with `ls` or `ly` opens on this section.

**What it leaves out.** Surge, rain, groundwater, erosion, subsidence beyond the trend of the gauge, and new construction. NOAA calls its maps a screening-level tool.

**Not verified.** The API calls its low and high values a confidence interval and does not state the level. The report uses the 17th and 83rd percentiles for its likely ranges, but we did not confirm that these are the same, so the page says only "low and high values".

## Adding a simulation

`js/sim_player.js` is the shared play control (numbered steps and a Play button). A new simulation gets its own section on the page, its own data file and a section here.
