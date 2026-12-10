# Tourism supply (decision 131, step 1)

The Knowledge Area page `tourism-supply.html`: the inventory of tourism places of Puerto Rico, counted by category, type, municipio and tourism region, with the Tourism Company's endorsed lodging and its rooms beside it. It is the first step of carrying FPR's VIEWPR application over to open data. VIEWPR was built on the Google Places API, whose terms do not allow its data to be stored, analysed by area or published; this page takes the same questions to Overture Maps. No figure here comes from Google, and the two inventories are not compared.

## Sources

- **Overture Maps Foundation, Places**, as `build.py` reads, classifies, de-duplicates and places it (`site/data/places.json`; dictionary entries `places.pipeline`, `places.dedup`, `places.counting_basis`). The license varies by contributor: CDLA-Permissive-2.0, Apache 2.0 or CC0 1.0.
- **Puerto Rico Tourism Company, room inventory of endorsed lodging**, as `visitor_economy.py` publishes it (`site/data/visitor_lodging.json`). No license stated.
- **Puerto Rico Tourism Company, tourism regions**, and the **2020 Census** municipios and residents (`site/data/municipios.geojson`).

`tourism_supply.py` reads those three published files and nothing else: it needs no network and no cache.

## What is counted

The observatory's one basis: a listing counts when Overture's confidence score is 0.50 or more and its type is not Places of Worship. Places that `places_privacy.py` withholds (private homes, holiday rentals of an entire home, care and shelter services) stay in the counts of their municipio and are never drawn or named.

| Column | Meaning |
|---|---|
| `places` | The counted places |
| `ATTRACTIONS`, `GASTRONOMY`, `ACCOMMODATIONS`, `VISITOR_SERVICES` | The counted places of each category; they add up to `places` |
| `with_website` | The counted places whose listing had a website (the address itself is never published) |
| `withheld` | The counted places that are never drawn |
| `endorsed`, `rooms` | The Tourism Company's endorsed lodging in the area, and its rooms |

The columns are given for Puerto Rico (`pr`, with `duplicates`, the listings folded into another record, and `residents`), for each municipio (`municipios`, with its Census code, name, tourism region and residents) and for each of the seven tourism regions (`regions`). `types` gives the places of each type for Puerto Rico.

## What is published

`site/data/tourism_supply.json` (first load of the page, about 3 KB compressed). Counts only.

## The rule and its check

The file carries no name of a place, no point, no Overture id and no contact detail. `python tourism_supply.py --check`, which the tests run, fails when:

- any key names a place, a point, an id or a contact (`name`, `oid`, `lat`, `lng`, `address`, `phone`, `email`, `nearest_stop`…), or a pair of numbers falls in Puerto Rico's latitude and longitude;
- a section by area carries anything but its counts;
- the municipios or the regions do not add up to Puerto Rico, the four categories or the types do not add up to the places, or there are not 78 municipios;
- the published file is not what a rebuild from the published inputs gives.

`tests/test_tourism_supply.py` puts each of these into a copy of the file and checks that the rule catches it.

## Checks (2026-12-10)

- 24,209 counted places: 17,170 gastronomy, 4,591 attractions, 1,831 accommodations, 617 visitor services; 26 types; all 78 municipios, from San Juan (3,424) to Maricao (36).
- The municipio counts are the `assets` of `municipalities.json`, municipio by municipio, and the places with a website (7,210) are its `with_website`.
- 742 counted places are withheld (726 of them accommodations); 863 duplicate listings were folded.
- 151 endorsed lodgings with 14,446 rooms in 34 municipios (the inventory of December 2025), as on the Visitor economy page.

## Limits

- A listing is not a business: a place nobody listed is missing, and a listing can outlive a place that closed. Overture has no field for whether a place is open, its size, its visits or its ratings.
- The newest listing in the file is dated 2026-09-14. Step 2 of decision 131 reads the newest Overture release.
- The Overture accommodations and the endorsed lodging are two lists made in different ways; they are not matched to each other.
- The refresh of the Visitor economy files rebuilds this file too, because the endorsed lodging is one of its inputs: `visitor_economy.py` calls `tourism_supply.build()` after it writes its files, and the file is listed in the unit `visitor_economy` of `refresh/sources.json`.

## Rebuild

```
python tourism_supply.py
python docs/analysis/tourism-supply-2026-12/make_page.py
python i18n.py
```
