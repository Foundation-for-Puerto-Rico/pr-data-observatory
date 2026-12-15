# Tourism supply (decision 131, steps 1 to 7, with the map of the places)

The Knowledge Area page `tourism-supply.html`: the inventory of tourism places of Puerto Rico, counted by category, type, municipio and tourism region, with the Tourism Company's endorsed lodging and its rooms beside it. It is the first step of carrying FPR's VIEWPR application over to open data. VIEWPR was built on the Google Places API, whose terms do not allow its data to be stored, analysed by area or published; this page takes the same questions to Overture Maps. No figure here comes from Google, and the two inventories are not compared.

## Sources

- **Overture Maps Foundation, Places**, as `build.py` reads, classifies, de-duplicates and places it (`site/data/places.json`; dictionary entries `places.pipeline`, `places.dedup`, `places.counting_basis`). The license varies by contributor: CDLA-Permissive-2.0, Apache 2.0 or CC0 1.0; `docs/overture-licences.md` says what each asks and where the site does it, and the page links to the license texts and to the notice for readers who reuse the list (`site/licenses/`).
- **Puerto Rico Tourism Company, room inventory of endorsed lodging**, as `visitor_economy.py` publishes it (`site/data/visitor_lodging.json`). No license stated.
- **Puerto Rico Tourism Company, tourism regions**, and the **2020 Census** municipios and residents (`site/data/municipios.geojson`).

`tourism_supply.py` reads those three published files and nothing else: it needs no network and no cache.

## What is counted

The observatory's one basis: a listing counts when Overture's confidence score is 0.50 or more and its type is not Places of Worship. Places that `places_privacy.py` withholds (private homes, holiday rentals of an entire home, care and shelter services) stay in the counts of their municipio and are never drawn or named.

| Column | Meaning |
|---|---|
| `places` | The counted places |
| `ATTRACTIONS`, `GASTRONOMY`, `ACCOMMODATIONS`, `VISITOR_SERVICES` | The counted places of each category; they add up to `places` |
| `with_website`, `with_phone`, `with_social` | The counted places whose listing had a website, a telephone or a social account (the address, the number and the account are never published) |
| `presence0` to `presence3` | The counted places with none, one, two or all three of those signs; they add up to `places` |
| `withheld` | The counted places that are never drawn |
| `endorsed`, `rooms` | The Tourism Company's endorsed lodging in the area, and its rooms |

The columns are given for Puerto Rico (`pr`, with `duplicates`, the listings folded into another record, and `residents`), for each municipio (`municipios`, with its Census code, name, tourism region and residents) and for each of the seven tourism regions (`regions`). `types` gives the places and the digital presence columns of each type for Puerto Rico.

## Digital presence (step 2)

A place has a sign of digital presence when its Overture listing carried a website, a telephone or a social account. `places_privacy.public_row` keeps a yes or no for each (`has_website`, `has_phone`, `has_social`) and drops the value, so `places.json` never carries the address, the number or the account. The page shows the share of places with each sign and with all three, by category, municipio and type, and the places by how many signs they have. It gives no 0 to 100 score: VIEWPR's Digital Readiness Score was half Google ratings and review counts, which Overture does not have.

Figures of 2026-12-10, on the counted places: a website 7,210 (30%), a telephone 18,207 (75%), a social account 23,777 (98%); all three 6,249, none 50. Almost every listing has a social account because most of Overture's listings in Puerto Rico come from Meta, where a listing is a Facebook page: the website and the telephone are what tells places apart. About one in ten of the listed websites is a page on a social or map service (dictionary entry `places.has_website`).

The places already published got `has_phone` and `has_social` from the Overture download they were built from, without a full build: `docs/analysis/tourism-supply-2026-12/backfill_presence.py <the Overture file>` runs the first stage of `build.py` again, checks that it gives the places published (32,541 then, from Overture release 2026-09-23.1), copies the two flags (a drawn place by its Overture id, a withheld place by its municipio, category, type, Overture category, confidence step and website flag), and `python places_privacy.py` then puts the withheld rows back in their published order. A full build writes both flags by itself, and so does a refresh of the places (`places_refresh.py`).

**The Overture release.** Step 2 kept the release the site had (2026-09-23.1). The places were renewed on 2026-12-11 with release 2026-11-18.0 by `places_refresh.py`, which rebuilds only the place files (the map, the municipio and barrio counts and this page's two files) and leaves every other file as it was.

## Density, variety and concentration (step 3)

Three measures that say what the offer of a municipio is like, beside how much there is.

- **Density.** The places divided by the land area (`km2`, the Census Bureau's AREALAND of 2020) and by the residents of the 2020 Census. The page computes both from the counts. Places per 1,000 residents compares supply with the resident population, not with visitors: it runs high in Culebra and Vieques.
- **Variety.** `types_n` is the number of types present. `diversity` is the effective number of types: the exponential of the Shannon entropy of the shares of the types (a Hill number of order 1; Jost 2006). One type alone gives 1; all types in equal shares give the number of types. Puerto Rico's 26 types are as varied as 8.3, because restaurants, bars and cafes are most of the places.
- **Concentration** (municipios only). Over the places that have a barrio: `top_barrio`, the barrio with the most places; `top_barrio_share`, its share of them in percent; `barrios_half`, the fewest barrios that together hold half. 350 of the 25,643 counted places have no barrio (a point on the shore outside every barrio outline) and are left out of this measure.

The supply density by hexagon is a view of the page's own map of section 1 (hexagons of 2 or 10 km²; `core/hexbin.js`), which counts the places that are drawn. No hexagon file is published: a count of the withheld places by small hexagon would place homes and holiday rentals to within a kilometer or two.

`tourism_supply.py --check` also fails when the effective number of types is not between 1 and the types present, when the busiest barrio's share and the barrios that hold half disagree, or when the land areas do not add up.

## The map of the places and the filters

Section 1 opens with a map of the places, one pin each, in the color of its category. A tourism region, a municipio, the categories and one type can be chosen; the map, the ring of the four categories and the bars of the types follow the choice. The buttons over the map choose how the places are drawn:

- **Pins** (the default): every place on its own, in small circles on one canvas that grow with the zoom. They are drawn in a fixed mixed order, so where pins cover each other the colors on top show in the proportion of the categories. When several places share one point (1,870 places at 563 points), the popup lists all of those on the map.
- **Grouped pins:** pins that are close together become one circle with their count (Leaflet.markercluster).
- **Heat map:** the places per km², by kernel density. Each place is spread over the 2 km around it (quartic kernel, cells of 250 m), so the surface adds up to the places drawn. Colors run on the square root of the density, up to the highest value of the choice; the key gives the value at the middle and the end. On a dark background the ramp is reversed, so the fullest areas stand out in both themes. Near the coast part of a place's spread falls on the sea, so the density there reads a little low.
- **Hexagons** of 2 or 10 km² (`core/hexbin.js`, the main map's grid), in five classes of about the same size.

- **The counts** come from `type_counts` in `tourism_supply.json`: for each municipio, the places of each type, in the order of `types`. Every figure of the ring and the bars is a sum of those numbers, so it includes the withheld places and always agrees with the rest of the page.
- **The pins** come from `tourism_places.json`: the counted places that the map may draw (24,824 of the 25,643), as columns: the name as listed, the type, the municipio, the point to five decimals, the signs of digital presence as one number (1 a website, 2 a telephone, 4 a social account, added), and the contributor of the listing (`source`, a position in `contributors`, which pairs each contributor with the license of its records, as `meta.json` holds them). Everything in it is already in `places.json`; it is the part the page needs, about a seventh of the weight. It holds no withheld place, no Overture id and no contact detail.
- **What is counted and not drawn.** Under the map the page writes the places of the choice and, when some have no pin, how many: the private homes, holiday rentals of an entire home, and care and shelter services (`places_privacy.py`). The hexagons and the heat map count the pins only, and their legends say "places drawn".
- **Loading.** Leaflet, `js/tourism_supply_map.js`, the base map and `tourism_places.json` load after the page has drawn its figures (the route's `deferred` and `later` lists in `dictionary_src/routes.json`), so the first load stays light. The marker clusters (8 KB) load the first time the grouped pins are chosen. The filters work from the first moment, on the counts.

`tourism_supply.py --check` also fails when the types of a municipio do not add up to its places and categories, when a pin is not a counted place of its municipio and type, when the places of a municipio with no pin are not its withheld places, or when a place has no contributor with a license.

## From a number to its list (step 4)

Every count of places on the page opens the places behind it. A slice of the ring, a bar of a type, a part of a region's bar, and a row or a cell of the tables (the municipios, the regions, the places to stay, the types of digital presence, density and variety) carry `data-go`: `m` a municipio code, `r` a tourism region, `c` a category, `t` a type. In a table the column adds a category or a sign of digital presence (`COLUMNS` in `js/tourism_supply_list.js`; `tests/tourism_supply_list.test.js` fails when a table's columns move). The button "See the list of these places" under the map opens the list of the filters as they stand.

- **The window.** A list opens in a window over the page (`<dialog>`), so the page keeps its place and its filters. It has a title that says what and where, a search box (every word must be in the name, the type or the municipio; accents and capitals do not count), headings that sort, 100 rows at a time, and for each row a button that closes the window and shows the place on the page's map with the list's filter.
- **What a list holds.** The rows of `tourism_places.json` that pass the filter: the same places as the pins, so a withheld place is in no list and no saved file. The window says how many places of the count are not listed (the count from `type_counts` less the rows), in the words the map uses. A list by a sign of digital presence has no such number, because the counts by type and municipio do not carry the signs; it says that the page's figures also count the places that are not listed.
- **What a row shows.** The name as listed, the type, the category, the municipio, the tourism region and the signs of digital presence as words. Never an address, a telephone number, a web address or an account.
- **The saved file.** "Save this list (CSV)" saves the rows as they are searched and sorted, through `saveFile` (`js/common.js`, data governance rule 4.1), which adds the sources, their licenses and credit lines. Each row also carries its point, the contributor that gave the listing to Overture, the license of that row, the credit line and the address of the terms of reuse (`licenses/OVERTURE-PLACES-NOTICE.txt`), because the rows are under three licenses (`docs/overture-licences.md`). The headings and the yes or no are in the reader's language; the names of contributors and licenses are as the register holds them.
- **A keyboard and a screen reader.** The parts of a chart that open a list are buttons (`role="button"`, with the figure in their name); the name of a table row is put in a button. The script does this when it has loaded, so nothing looks like a button before it works.
- **Loading.** `js/tourism_supply_list.js` loads with the map, after the figures (the route's `deferred` list). `js/download.js` and `credits.json` load on the first save. The marks on the page (`data-go`) and the Spanish of the window are part of the first load: the route's script budget went from 40 to 41 KB (40.7 used).

The three tables that sort drew their arrow twice (once in the script, once in `css/public_money.css`); the script's arrow is gone.

## The Eastern Region baseline (step 5)

Section 7 is one table for the Eastern Region of FPR's Eastern Region Strategic Vision: the types of tourism places down the side, grouped under their four categories, the 15 municipios across, and the region as their sum; under them, the Tourism Company's endorsed lodging and its rooms. It carries VIEWPR's baseline matrix over to open data.

- **The region** is the list `ersv` of `site/data/geo/regions.json` (`regions.py`, `docs/regions.md`), read after the page is ready. Its 15 municipios are today the same as those of the Tourism Company's region Porta del Mar; the script checks this and says it only when it holds.
- **The figures** are counts the page already holds in `tourism_supply.json` (`type_counts`, the categories, `endorsed`, `rooms`). No new data file. They include the places that are counted and not drawn, so the table agrees with the rest of the page. A type with no place in the region has no row.
- **From a number to its list.** A row opens the places of its type in the region; a cell opens those of its municipio (step 4). The two rows of endorsed lodging open nothing: they come from the Tourism Company's inventory, not from Overture.
- **The saved file.** "Save this table (CSV)" saves the table through `saveFile`, with its sources. It holds counts only.
- **Loading.** `js/tourism_supply_east.js` loads after the page has drawn its figures, apart from the map, so the table does not wait for the map's libraries. Its section and its Spanish are part of the first load: the route's script budget went from 41 to 42 KB (41.2 used).

## The profile, the chat and the maps (step 6)

- **The area profile** (`profile.html`) has a "Tourism supply" block under its title, drawn by `js/profile_tourism.js` from `tourism_supply.json` (the profile route's `later` files): the municipio's tourism places by category, per 1,000 residents beside Puerto Rico, the share with a website, and the Tourism Company's endorsed lodging and rooms. A tourism region and the Eastern Region get the sum of their municipios. A legislative district or a drawn area gets no block, because it does not follow municipio lines.
- **Three links** under it: the Tourism supply page opened on the area, the 2D map and the 3D view with the tourism places on (`#<municipio>&l=places`, or `#l=places&rg=<region>`).
- **The page opens on an area from its link**: `tourism-supply.html?m=<municipio code>` or `?r=<tourism region name>`; the Eastern Region goes to `#east`. Without one, or with a code the file does not know, the page opens on Puerto Rico as before.
- **Links into the maps** under the map of section 1 follow the municipio or region chosen.
- **The chat** ("Ask the observatory"): a question on tourism places or tourism supply (topic `tourism_supply` in `ask.js`), or any answer that shows the tourism places, offers a button to the page (`chat.js`). Tourism jobs and other topics do not.

## Change over time (step 7)

Section 8 shows how the tourism supply changes from one Overture release to the next. Overture keeps only its last two releases online, so each release is counted as it comes and the counts are kept; the downloads are not.

- **The history** is `site/data/tourism_change.json` (`tourism_change.py`): for each release kept, its name, the day of its download, the listings in Puerto Rico's box, and the counted places of each municipio by type, on the page's one basis (confidence of 0.50 or more, places of worship left out, withheld places counted). Counts only.
- **One set of rules.** Every release is classified, de-duplicated, cleared of what is not tourism and placed in its municipio by the same code as the newest one (`build.py`, `places_privacy.py`), so the releases compare. The newest release must equal `tourism_supply.json` type by type (`tourism_change.py --check`, run by the publishing workflow).
- **It starts with three releases**: 2026-09-23.1 (the download of 2026-10-01), 2026-10-21.0 (downloaded 2026-12-13, the last day it was still online beside the newest) and 2026-11-18.0. Counted by today's rules, September gives 24,210 places; the page published 24,209 for it at the time, before the review file changed.
- **Each refresh adds its release**: `places_refresh.py` calls `tourism_change.record` after it writes the supply files. A type that appears for the first time becomes a new column, 0 in the earlier releases.
- **To add a release by hand** from a download and its `.state` file: `python tourism_change.py --add FILE`.
- **What a change means.** A change between releases can come from Overture's sources (a contributor added, dropped or matched differently) as well as from places opening or closing. The page says so above the tables.
- **Loading.** `js/tourism_supply_change.js` and `tourism_change.json` load after the page's figures (the route's `deferred` and `later` lists); its Spanish is part of the first load, so the route's script budget went from 42 to 43 KB (42.6 used).

## What is published

`site/data/tourism_supply.json` (first load of the page, about 3 KB compressed). Counts only.

## The rule and its check

The file carries no name of a place, no point, no Overture id and no contact detail. `python tourism_supply.py --check`, which the tests run, fails when:

- any key names a place, a point, an id or a contact (`name`, `oid`, `lat`, `lng`, `address`, `phone`, `email`, `nearest_stop`…), or a pair of numbers falls in Puerto Rico's latitude and longitude;
- a section by area carries anything but its counts;
- the municipios or the regions do not add up to Puerto Rico, the four categories or the types do not add up to the places, or there are not 78 municipios;
- the published file is not what a rebuild from the published inputs gives.

`tests/test_tourism_supply.py` puts each of these into a copy of the file and checks that the rule catches it.

## Checks (2026-12-11, Overture release 2026-11-18.0)

- 25,643 counted places: 18,240 gastronomy, 4,832 attractions, 1,920 accommodations, 651 visitor services; 26 types; all 78 municipios, from San Juan (3,549) to Maricao (36). With release 2026-09-23.1 (checks of 2026-12-10): 24,209 places, 17,170, 4,591, 1,831 and 617.
- The municipio counts are the `assets` of `municipalities.json`, municipio by municipio, and the places with a website (7,027; 7,210 with the release before) are its `with_website`.
- 819 counted places are withheld (802 of them accommodations); 1,407 duplicate listings were folded. With the release before: 742 (726) and 863.
- 151 endorsed lodgings with 14,446 rooms in 34 municipios (the inventory of December 2025), as on the Visitor economy page.

## Limits

- A listing is not a business: a place nobody listed is missing, and a listing can outlive a place that closed. Overture has no field for whether a place is open, its size, its visits or its ratings.
- The newest listing in the file is dated 2026-11-09 (Overture release 2026-11-18.0, downloaded on 2026-12-11). `tourism_supply.json` and `tourism_places.json` name the release and the day of the download (`sources.overture`). A new release is read with `python places_refresh.py --download` (refresh unit `places`), after a person reads the new listings against `docs/places-privacy.md`.
- A listing can lack a website that the business has, so the shares of digital presence are a floor; a sign says nothing about the quality of a site or how active an account is.
- The Overture accommodations and the endorsed lodging are two lists made in different ways; they are not matched to each other.
- The refresh of the Visitor economy files rebuilds this file too, because the endorsed lodging is one of its inputs: `visitor_economy.py` calls `tourism_supply.build()` after it writes its files, and the file is listed in the unit `visitor_economy` of `refresh/sources.json`.

## Rebuild

```
python tourism_supply.py
python docs/analysis/tourism-supply-2026-12/make_page.py
python i18n.py
```
