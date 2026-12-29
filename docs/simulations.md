# Simulations (`simulations.html`)

A page of the Knowledge Area for simulations: what could happen, step by step, on the map. The first one is storm surge, the second closes roads. A third section plays real fire records month by month, the fourth walks out of a tsunami zone, and the fifth shows the shaking of five earthquakes. Built 2026-12-23, 24, 28 and 29.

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

## 5. Earthquake shaking, by magnitude

**The maps are the USGS's ShakeMaps** (public domain). Each step is one earthquake, from the smallest magnitude to the largest. Four happened. The fifth is a scenario, the only one for Puerto Rico in the [USGS catalog of scenarios](https://earthquake.usgs.gov/scenarios/) in December 2026.

| File | What it does |
|---|---|
| `quake_shaking.py` | Writes `site/data/quake_shaking.json`, with the zones and the residents in each one by municipio. Reads the maps with the functions of `shakemap.py`. `--check` rebuilds from the cache and compares. |
| `site/js/quake_page.js` | The map, the steps, the figures, the chart and the table. `simulations_page.js` loads it when the section comes near. The address keeps the step (`#eq=<0 to 4>`). |
| `docs/analysis/simulations-2026-12/quake_check.py` | Our count of the residents against the USGS's own. |

| Earthquake | Residents at VII or more | at VIII or more | What the map rests on |
|---|---|---|---|
| Magnitude 5.4, May 2020 | 52,123 | 0 | 28 stations, 80 reports, model |
| 6.4, January 2020 | 183,757 | 10,937 | 31 stations, 116 reports, model |
| 7.1, 1918 | 1,095,000 | 332,235 | 53 historical reports, model |
| 7.7, 1943 | 5,071 | 0 | model alone |
| 8.5, scenario Puerto Rico Trench | 3,285,874 (all) | 2,182,626 | model alone |

**Why 1943 shakes less than 1918.** The USGS places the fault of 1918 about 6 km from the coast, and the earthquake of 1943 at one point about 43 km from it. The map of 1943 has no reports to correct it, so it is the least certain, and the page says so.

**How we count.** Each 2020 census block counts whole, with the intensity of the USGS's grid (about 1.8 km, interpolated) at one point inside it, rounded to the nearest number. The residents are those of 2020 for every earthquake.

**The check.** After a strong earthquake the USGS publishes its own count of the people in each zone (PAGER), with another source of population. For the magnitude 6.4, on the same version of the map:

| Intensity | IV | V | VI | VII | VIII |
|---|---|---|---|---|---|
| Ours | 1,124,934 | 1,774,547 | 221,730 | 161,417 | 554 |
| PAGER | 1,134,369 | 1,758,478 | 223,768 | 164,604 | 1,691 |

For two others of January 2020 (magnitudes 5.8 and 5.9) the two counts of zones V and VI differ by 1% to 8%. Small zones differ more. For the 5.4, PAGER used a version of the map that is no longer in the catalog. The other three maps have no PAGER count that we found. The page shows the newer ShakeMap Atlas version of the 6.4, so its figures are not the ones in this table.

**What it leaves out.** The condition of each building, landslides, liquefaction, tsunamis and aftershocks. It counts people who would feel each level of shaking, not damage or injuries.

## Adding a simulation

`js/sim_player.js` is the shared play control (numbered steps and a Play button). A new simulation gets its own section on the page, its own data file and a section here.
