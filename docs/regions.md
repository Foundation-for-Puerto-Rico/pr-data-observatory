# Regions: the map's Region tab and the regional area profile (2026-10-31)

The project lead asked for a regional profile view "just like the municipality view". A region is a **group of whole municipios**. The observatory now offers:

- the **Eastern Region** of FPR's Eastern Region Strategic Vision (ERSV): Canóvanas, Ceiba, Culebra, Fajardo, Humacao, Juncos, Las Piedras, Loíza, Luquillo, Maunabo, Naguabo, Río Grande, San Lorenzo, Vieques and Yabucoa;
- the Puerto Rico Tourism Company's **seven tourism regions** (from the crosswalk, `docs/geography.md`).

## The list: `site/data/geo/regions.json`

Written by `python regions.py` (`--check` compares a rebuild). Each region has `id` (`ersv`, or the crosswalk's `reg-` code), `kind` (`planning` or `tourism`), `name` `{en, es}`, `source` `{en, es}`, `ids` (municipio codes) and `names`. No figure is stored. `women_labor.py` takes the ERSV list from `regions.py`, so there is one list.

**To add a region:** add it to `PLANNING` in `regions.py` (codes and names; the script checks each name against the crosswalk), run `python regions.py`, `python dictionary.py`, `python registry.py`, and the tests. The map's tab, the regional profile and the Women in the labor force page pick it up. A region that is not made of whole municipios (a corridor, a watershed) belongs in the workbench's Study areas instead (`docs/study-areas.md`).

## How a region's figures are made

Never an average of percentages when the parts are published:

| Kind of value | Region's value | Mark |
|---|---|---|
| A count or a dollar total | the sum of its municipios, exact; its 90% margin is the square root of the summed squared margins (ACS General Handbook, ch. 8) | Σ |
| A share whose numerator and base are both published | the sum of the numerators over the sum of the bases, exact; the margin of a proportion | ⊕ |
| Any other rate, ratio, median or level | **Region tab:** the range of its municipios. **Regional profile:** the average of its municipios weighted by what the figure is about (below), marked as an estimate, with no margin (an average of medians is not the region's median) | ≈ |
| A figure no sum or average of municipios can give (`NONE`) | none: the dataset is left out and counted in the note | |

A value is left out when one of its municipios has none, so a sum is never short of a municipio.

**What weighs each municipio in an average (2026-12-29).** Until then nearly every average was weighted by residents, whatever the figure was about, so a region's average pay counted where people live and not where the jobs are, and some comparisons with the rest of Puerto Rico came out reversed. Now:

- **Land** (`LAND`): shares, densities and levels of land: land cover, vegetation, buildings per km², heat, slope, landslides, drought area, fires, night-time light.
- **Census 2020 residents** (`RES2020`): shares of the residents placed on a map (landslide, heat, cut off from a hospital).
- **What the figure is about** (`BASE`): households for income and internet; renters for rent and rental vacancy; owners for home value and owner costs; workers for commuting; students for school results; farms, buildings, jobs, broadband locations, Medicare members, main roads, vehicle-km, home loans, taxable property and the land under trees for theirs. A municipio with none of the base counts nothing; one with an unknown base leaves the region without a value.
- **Residents** for the rest, which are about residents.
- **No value** (`NONE`): counts that hold one thing in several municipios, so a sum counts it more than once (water systems, historic places, sargassum days); a highest value; the hottest tenth of the land; a number of species; a yes or no, a rank or a score (Uber service, the social vulnerability ranks, the shortage scores); an index of job concentration; and rates whose base is not published by municipio.

**The check** (`tests/region_averages.test.js`): the method applied to the 78 municipios must give the published figure of Puerto Rico within 2%, or be on a short list with its reason (a median, for example, is not the average of medians). A new rate that fails it needs its base in `BASE`, its pair in `POOL` or a place in `NONE`.

The pooled pairs (`POOL` in `site/js/profile_region.js`) were checked on 2026-10-31: count ÷ base × 100 equals the published rate in all 79 areas to its rounding, and `tests/profile_region.test.js` keeps that true. Today: women's labor force participation; vacancy, seasonal and other-vacant shares (survey and census); the BLS unemployment rate; the government share of jobs; and the nine age-group shares. Since 2026-12-29 also: average pay (wages over jobs), jobs per employed resident, the property tax collection rate, bridges in poor condition, farm size and sales per farm, buildings in the flood area, residents per housing unit, turnout, residents on steep streets, and the yearly age shares.

## The map's Region tab

`site/js/region.js`, loaded with its Spanish (module `region`) the first time the tab opens, so the map's first load does not carry it. The tab bar of the 2D map has five columns (`.tabs.tabs-5` in `twin.css`). The tab:

- outlines the region on the map and zooms to it (the outline goes when another tab opens);
- lists its municipios (each opens the Municipality tab);
- gives People (residents, change 2010-2020, women's labor force participation pooled with its margin, residents per km²), Visitor economy, Mobility and Housing, built from `municipalities.json` and `labor_sex_series.json` by the rules above;
- links to the regional profile and to the Women in the labor force page for that region.

## The regional area profile: `profile.html?region=<id>`

`site/js/profile_region.js`, with `profile.js`. The page loads it only for a region, a district or a comparison (since 2026-12-29), so a municipality's page is 6 KB lighter. Every dataset of the area profile, with three values: the region, the rest of Puerto Rico (the other municipios, built the same way; `weights` says which part of each municipio is in the region and which in the rest) and Puerto Rico, plus the region's trend. From 2026-12-09 to 2026-12-23 the rest of a region wrongly included the region's own municipios, so it equaled Puerto Rico; districts were right. A test now checks that a region and its rest add up to the island. Ranks and similar municipios are not shown for a region. The page's selector lists the regions first, then the municipios. "Download CSV" saves every row with its method.

## Two regions or districts side by side: `profile.html?region=<id>&vs=<id>` (2026-12-24)

The profile of a region or a district has a **Compare with** menu: every other region and legislative district. The page then shows, for every dataset, the two places, their difference (the first minus the second), Puerto Rico and one trend line for each place. The map shades both places, and the municipios in both. `vs=` keeps the second place in the address, with `region=`, `district=` or `ids=` for the first and `y=` for the year. "Compare municipalities" links here.

- **Code:** `site/js/profile_compare.js`, loaded with `core/mapby.js` and its Spanish (module `regioncompare`) the first time a second place is chosen, so the profile's first load does not carry it.
- **The values** are those of each place's own profile (`ProfRegion.agg`, same marks), always for one year in both places. A row stays when only one place has a value; the other shows "—".
- **What is compared:** a bigger place has more of everything, so a count or a total also shows, under it, the measure a shaded map starts with (`Core.normalize.defaultNorm`: per 1,000 residents, per resident, per km², a share), made by `Core.mapby.value`. The difference and the trend use that measure. A rate or a median is compared as it is, and a difference between percentages is in percentage points (pp).
- **Margin of error of a difference:** the root of the two summed squared margins, only when both values have one, the measure is the value as published, and the places share no municipio. Otherwise there is none, and the note says so.
- **Places that overlap:** the note names the municipios in both. Their figures count in both, except for two districts of the same chamber, which split a municipio's residents between them. The Eastern Region and Porta del Mar have the same 15 municipios, so the menu shows that pair but does not let it be chosen.
- **Where they differ most (2026-12-28):** a list of up to 10 datasets above the search box (`top` in `profile_compare.js`). Units differ, so each difference is divided by the standard deviation of the 78 municipios' values of the same measure and year, and the list goes from the largest down. Left out: a difference no larger than its margin of error, a count under 20 in both places, scores and series near zero (`noIsland`, `noShare`), and datasets with fewer than half the municipios. At most one row for each topic and two for each field. It is a way to start reading, not a finding: the page says that a large difference is not good or bad and does not say why.
- **The brief (2026-12-28):** the **Brief** button (`brief=1` in the address) opens a page of one or two sheets to print, save as a PDF or send: both places on the map, 18 key figures with their difference, the 5 datasets where the two places differ most, what is missing and why, how to read them, and the sources and licenses. `site/js/profile_brief.js`, loaded on first use. It adds no figure: each cell is the comparison's (`ProfCompare.cells`). The list (`KEYS`) is fixed, about two figures for each field, so it is never chosen for what it shows about a pair; a difference no larger than its margin of error says so. To change the list, edit `KEYS`. "Where they differ most" comes after it, under its own heading and with its rule: the first rows of the comparison's own list (`ProfCompare.top`), so a dataset can be in both tables.
- **A municipio and a region or district (2026-12-29):** `profile.html?area=<code>&vs=<id>`. A municipio's profile has the same **Compare with** menu; the regions and districts the municipio is in come first. The municipio shows its own published figure, with its margin of error and no mark (Σ, ⊕ and ≈ are for figures built from several municipios), and for a count the figure a shaded map shows. When the municipio is in the other place, the page says that its figures count in both, and no margin is given for a difference. In "Where they differ most" a count under 20 in the municipio is left out, because its rate jumps with a few cases. A district inside one municipio cannot be chosen beside it: its figures are the municipio's by its share of residents, so every rate is the same. Two municipios are compared on `compare.html`.
- **Checks:** `tests/profile_compare.test.js`, `tests/profile_brief.test.js`.

## The region filter of the Layers tab (2026-11-24, HANDOFF decision 113)

The project lead asked to filter by region from the Layers tab, in the Reference group. The 2D map and the 3D view both have a **Region** menu there (under the base map in 2D, first in Reference in 3D): "All of Puerto Rico", then the FPR planning regions and the tourism regions of `regions.json`, each with its number of municipios. No region is defined anywhere else.

- **What it does:** it outlines each of the region's municipios, lays a white veil (55% opacity) over the other municipios and frames the map on the region. The note under the menu says how many municipios are outlined and links to the regional profile.
- **What it does not do (the choice of decision 113):** it does not cut the data layers. A layer still draws the whole island (faded outside the region), and every legend, count, ranking, Explore panel and download still covers all of Puerto Rico. Cutting each layer to a region would change what its numbers mean in every panel without saying so; the Region tab and the regional profile already give a region's own figures, built by the rules above. The filter is a way of looking, not a new geography.
- **Clicks:** the veil and the outlines never take a click (2D: their own pane, `regionfilter`, z-index 410, above the data panes and the canvas of the points, under the markers and pop-ups, with `pointer-events: none`; 3D: a flat fill and a line under the base map's labels). The tourism places' pins and clusters sit above the veil, so they are not faded.
- **The address:** `rg=<id>` (`core/viewstate.js`, `docs/view-state.md`), written by both views and carried in their links. An address with `rg=` and its own camera (`c=`) keeps the camera; without `c=` the map frames the region. The regional profile's "Open on the map" (`index.html#rg=<id>`, no `c=`) still opens the Region tab, and now also sets the filter; an address the map wrote (it always has `c=`) does not open the tab. An id that is not in `regions.json` is dropped.
- **Code:** `site/js/core/regionfilter.js` (`split`, `bbox`, `options`, `leaflet`, `maplibre`, `control`), loaded on use by `app.js` and `twin3d.js` (`startRegionFilter`, `whenShown`), with `data/geo/regions.json` ("on_use" in `dictionary_src/routes.json`): the first time the Reference group is opened, or at ready when the address has `rg=`. Until then the menu is disabled. Nothing is added to the first load or to the libraries loaded after ready (the map's are at 196 of 200 KB). Its Spanish is the page scope `regionfilter` of both pages. The Region tab is unchanged and draws its own orange highlight while it is open.
- **Legislative districts (2026-12-09, decision 127):** the menu also lists the 8 senatorial districts (`sd-1` to `sd-8`) and the 40 representative districts (`rd-1` to `rd-40`) of the 2022 plan, after the regions. A district is not a list of whole municipios, so it is outlined by its own polygons from `data/legislative_districts.geojson` (`docs/legislative-districts.md`), read the first time a district is picked (`control`'s `districts` option; `splitDistrict`). Each representative district shows a short hint of where it is after its number ("District 1 · San Juan (Santurce)", "District 27 · Coamo, Aibonito and 2 more"): a number alone tells a reader nothing. The hints come from `data/geo/districts.json` (`district_view.py`), read with the regions file (`control`'s `places` option, `withPlaces`); without it the menu shows the numbers alone. The note gives the district's places in full and its 2020 Census residents and points to the Legislative districts layer for its legislators; the module still never switches a layer. A district in the address (`rg=rd-5`) does not open the Region tab.
- **Checks:** `tests/regionfilter.test.js` (the split, the bounding box, the menu, unknown ids) and `tests/viewstate.test.js` (`rg=` read and kept); in a browser, `tests/browser/region_filter.js` (headless Chrome: both views, the address, a base-map switch in 3D).

## Count only this area (2026-12-16)

The project lead asked how to see just the numbers of II Bayamón. Decision 113 kept every count island-wide; this is an opt-in exception for the **layers of places** (schools, bridges, libraries…).

- **Where:** a switch, "Count only this area", under the Region menu of the 2D map once an area is picked. The same switch is in the Insights and in the workbench's Places tab ("Count only: {area}"). It is off until a person turns it on, and goes off when the menu returns to all of Puerto Rico. The address keeps it as `ra=1`, beside `rg=`.
- **The menu also lists the 78 municipios**, one by one, in both views (`rg=m-72021`).
- **What follows it:** the figures of the Insights for a layer of places, the Places table and its CSV, whose name and note say the area. One area at a time: turning it on clears the tourism region filter of the Insights (`wf=`), on the map and in the table too. "Only what the map shows" can be added to it.
- **What does not:** the map (the rest is faded, as before), the legends, and every dataset by municipio. With a dataset in the Insights, the panel says its figures are not the area's and links to the area's profile. Datasets by municipio need the rules of "How a region's figures are made", with estimates for a district that divides a municipio: a later step. The 3D view keeps `ra=1` in the address and does not use it.
- **How a place is assigned** (`site/js/core/area.js`): for a region or a municipio, by the municipio the place carries. For a legislative district, a municipio that is whole in one representative district gives it all its places; in a municipio divided between districts (29 of 78), the place goes to the district whose outline holds it, or to the nearest one of its municipio when none does (a point on the coast or at a line). Each place is in one district, so the districts add up to the island: `tests/area.test.js` checks it for every layer.

## Groups within a region (2026-12-11, HANDOFF decision 133, step 3a)

The project lead asked how to look at two datasets shaded together "by PRTC region or representative area". Decision 113 kept every legend island-wide; this step adds one opt-in exception, for the two-dataset grid only.

- **Where:** the two-dataset legend has a **Groups within** menu: "All of Puerto Rico" (the default, as before), then the FPR planning regions and the tourism regions of `regions.json`, each with its number of municipios. Choosing a region there also sets the Region menu of Reference (`app.js` `setRegionFilter`): the region is outlined, the rest faded and the map framed on it. A region picked in Reference alone leaves the groups on all of Puerto Rico until it is chosen in this menu.
- **What it does:** the low, middle and high thirds of each dataset are cut from the region's municipios alone (`E.within`, `E.gridBreaks`; `engine.js` `E.pool` keeps only their values). A region of 9 to 15 municipios has 3 to 5 in each third. The squares count the region's municipios; the others take their own pale color (`E.OUTSIDE`, `#F4F4F4`) and one row, "Outside Porta Caribe: no group", never "No data". Hatching for a less reliable value, and its count, cover the region's municipios only (`reliability.js` `notes(..., keep)`). The legend's note says the thirds are within the region and about how many are in each; the hover card adds "within Porta Caribe" to a municipio's group. A chosen color is cleared, since its municipios change.
- **What it leaves alone:** one shaded dataset, circles, lines and every other count, ranking and panel keep all of Puerto Rico, as decision 113 chose. The 3D view keeps the island's groups (the link's `gw=1` is kept there, not applied).
- **Legislative districts:** not offered. A district splits municipios, so a municipio cannot simply be in or out of it; the map by district is step 3b (`docs/map-by.md`), which shades the districts themselves.
- **Following the Reference region:** the groups follow the Region menu while it holds a region of whole municipios. Picking a district or "All of Puerto Rico" there, or a municipality focus, puts them back on all of Puerto Rico.
- **The address:** `gw=1`, with the region in `rg=` (`docs/view-state.md`).
- **Above or below the region** in "Where all conditions hold" (`docs/side-by-side.md`): with a region picked, each map's Condition menu also offers above or below the region's value, made as the regional profile makes it (section above): the sum over the sum for a count or a total per resident, per home, per km² or per job (exact); a rate whose parts are published, pooled (exact); any other rate, ratio or median, the average of its municipios weighted by residents, land or what the figure is about (an estimate, shown with ≈). A count or a total itself, or its share of the island, offers no such condition: the region's sum is not comparable with one municipio's. With the groups within the region, the conditions map compares only the region's municipios and shows the rest as outside it.
- **Checks:** `tests/core.test.js` (for 3 pairs of datasets in each of the 8 regions: the thirds are those of the region's values, the squares and "No data" add up to the region, the rest are outside it, the menu shows the region, and all of Puerto Rico gives the island's thirds back) and `tests/sidebyside.test.js` (the region's value of 9 datasets in each region against the three rules written apart; 300 random sets of conditions with a random region, within it or not).

## Checks

`tests/profile_region.test.js`: the regions file (15 ERSV municipios; the tourism regions cover the 78 once each), every pooled pair, the ERSV's pooled women's participation against `women_labor.py`, a sum and its margin, a missing municipio, and the residents-weighted estimate. `tests/region_averages.test.js`: the averages against the published figures of Puerto Rico (section above).

## Legislative districts in the area profile (decision 127, step 4)

`profile.html?district=rd-27` (or `sd-6`) shows every dataset of the area profile for one of the 48 legislative districts of the plan of 2022, with the rest of Puerto Rico and Puerto Rico beside it. The page's selector lists the senatorial and representative districts after the regions. The map's district pop-up and card and section 10 of the Public spending page link to it.

A district is not a region: 29 municipios are split between representative districts. `district_view.py` writes `site/data/geo/districts.json` from `legislative_districts.geojson`: for each district, its municipios and a weight, 1 for a whole municipio and, for a split one, the share of its 2020 Census residents who live in the district. `profile_region.js` uses the same rules as for a region, with each municipio counted by its weight:

| Kind of value | District's value | Mark |
|---|---|---|
| A count or a dollar total | the weighted sum of its municipios; exact with its margin when every municipio is whole, otherwise an estimate with no margin | Σ or Σ* |
| A share whose parts are published | the weighted sum of the numerators over the weighted sum of the bases; exact when every municipio is whole | ⊕ or ⊕* |
| Any other rate, ratio, median or level | the average of its municipios weighted by what the figure is about, each by its part in the district (an estimate) | ≈ |

The weight is an estimate for anything but residents: vacant homes, jobs or federal money are not spread like the residents of 2020. The rest of Puerto Rico takes the other part of each split municipio, so a district's sum and the rest's sum add up to the island (a test checks it). Five representative districts are made of whole municipios only, so their values are exact. A finer weight, by barrio, would need the datasets by barrio; most are published by municipio only.
