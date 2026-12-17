# Where the public libraries stand (2026-12-16)

The layer `libraries.geojson` (`lyLibraries`, Public libraries) drew each library at the point USAC's E-Rate list gives it. Those points are often wrong in Puerto Rico. Since 2026-12-16 a library is drawn only at a place of the same name in Overture Maps. The count of libraries did not change: 1,228. The map draws 66 of them, where it drew 1,099.

The code is `library_points.py` (the match) and `facilities.py` (the layer and the count). The tests are `tests/test_library_points.py` and `tests/test_facilities.py`.

## The test

USAC derives each point from the library's address. The only check on it was that it fell within 1 km of the municipio of the address. On 2026-12-16 each library was compared with three independent sources:

| Compared | Libraries | Half are within | Within 150 m | Within 500 m | Over 2 km | Farthest |
|---|---|---|---|---|---|---|
| USAC's point and the Overture place of the same name | 30 | 0.58 km | 8 | 14 | 11 | 9.5 km |
| USAC's point and OpenStreetMap's place of the same name | 15 | 0.49 km | 4 | 8 | 4 | 7.3 km |
| USAC's point and the Census Bureau's geocoder, exact address matches | 17 | 0.15 km | 9 | 16 | 0 | 1.9 km |
| USAC's point and the geocoder, exact and approximate matches | 111 | 0.24 km | 38 | 76 | 18 | 13.2 km |

- **The places agree with each other, and USAC's points do not agree with them.** The Overture places and OpenStreetMap's were a median 0.03 km apart (4 libraries with both names).
- **The geocoder can check few libraries.** Of 1,230 addresses it found 18 exactly and 100 approximately. For 1,097 it found nothing, and 15 were ties. It is kinder to USAC because both work from the same street address, and the addresses it can find are the easy ones.
- **216 of the 1,099 points shared their coordinates with another library.** Several libraries at one spot means the spot is an office or the center of a place, not each library.

OpenStreetMap and the geocoder were used only for this test. Neither decides a point of the layer. The addresses were read only for the test and are not published.

## The method

USAC says which libraries there are. Overture Maps (Places, release 2026-11-18.0) says where they stand. It is the method of the private schools (`docs/private-schools.md`). A library is drawn when it has one sure place:

1. **Same name.** The words are the same once accents, punctuation, legal forms ("Inc."), articles and the municipio's name at the end are set aside, the place is in the municipio of the address, and the name says what the place is (a library, a museum, a club, a campus). "La Montaña" alone could be anything, so it does not count. For 48 libraries the names differ ("Biblioteca Electronica- Carrizales", "Biblioteca de Carrizales"): a person read each pair, and `SAME` in the script lists them. Such a pair can stand up to 6 km over a municipio line, because postal towns do not follow the lines.
2. **One place.** When places of the name stand more than 500 m apart, USAC's point picks the one within 500 m of it. If there is none, the library is not drawn.

| Result | Libraries |
|---|---|
| Drawn | 66 |
| No sure place | 1,154 |
| Sensitive (the rule of `places_privacy.py`) | 8 |
| **Counted** | **1,228** |

Two more have no municipio and are in neither figure.

**Check of the result.** OpenStreetMap has 15 of the 66 libraries under the same name. All 15 stand within 0.12 km of the point drawn, and half within 0.05 km. USAC's own points for the drawn libraries are a median 0.38 km away, and 17 are more than 2 km away.

## Limits

- **Most libraries are not on the map.** 34 municipios have no point. A place with no point can still have libraries. `notes.by_municipio` gives the libraries and the points of each municipio, the note under the switch gives the totals, and the pop-up gives the counts of its municipio.
- **The drawn libraries are not a sample.** A library with a listing in Overture is more likely to be a municipal library, a club or a museum than a technology center in a community.
- **The count may be high.** An E-Rate registration stays active for years. Of the 1,230 active libraries, 324 are named in a request for funding year 2025 or 2026. The count still holds every active library, as USAC lists it.
- Overture is a directory of listings: a library that moved can still stand at its old place.

## What else changed

| Figure | Before | After | Why |
|---|---|---|---|
| Facilities in the 1% flood area (`docs/facility-exposure.md`) | 327 of 2,274 (14.4%) | 195 of 1,461 (13.3%) | Libraries tested went from 883 to 66 |
| Facilities in the 3 ft sea level rise area | 17 (0.7%) | 5 (0.3%) | The 12 libraries counted there were at points that could not be confirmed |
| Facilities on high landslide land | 26 (1.2%) | 3 (0.2%) | The same, for 23 libraries |
| Road distance to a library, Puerto Rico (`docs/essentials.md`) | 2.41 km | 4.90 km | 160 libraries with a known place, where there were 1,099 points |

- **The road distance to a library uses more places than the map draws.** It needs where libraries are, not which ones are in the E-Rate program. So it also takes Overture's libraries and OpenStreetMap's with no other library within 300 m, as it does for supermarkets and fire stations: 66 from the map and 94 more. With only the map's 66 the average would be 6.98 km.
- **The longer distance is not a loss of libraries.** It is the distance to a library whose place is known. The old figure was shorter because it counted libraries at points that were often wrong. The distance got longer in 77 municipios and shorter in one; Florida (2.07 km) is now the nearest on average, and Maricao (19.74 km) the farthest.
- The power plants tested went from 68 to 72 in the same rebuild: the plant layer had been renewed since the last one.

## Fields

`name` (USAC's, with any telephone number removed), `type`, `municipio` and `geoid`, `id` (USAC's entity number), `by` and `lic` (the contributor and license of the Overture record). No contact, telephone, e-mail, web or street address.

## How it is built

- `python facilities.py --only usac` reads USAC and the Overture download of the `places` unit (`cache/overture_pr_places.geojson`) and rebuilds the layer and its count. `python library_points.py --review` then lists the libraries with no point and the nearest names. Refresh unit `library_points`, `where: local`: a person runs it and reads the new pairs.
- The automatic run of the unit `facilities` has no Overture download. It keeps the point each library was published with (by USAC's entity number), renews the counts, and counts a new library as one with no point.
- After the points change, run `python facility_exposure.py` and `python essentials.py`.
