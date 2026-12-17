# Private schools in the E-Rate program (2026-12-15, decision 136, item D3)

`private_schools.py` writes `private_schools.geojson`, the map layer `privateschools` (`lyPrivateSchools`), in the Education group after the closed public schools, in the 2D map and the 3D view. It is off by default. About 65 KB.

## The sources

- **USAC, E-Rate Supplemental Entity Information** (source `usac_erate`, Public Domain as the dataset states): the active schools of Puerto Rico that USAC marks as private.
- **USAC, E-Rate Recipient Details And Commitments** (source `usac_erate_requests`, Public Domain as the dataset states): the newest funding year in which a request for discounts names each school.
- **Overture Maps, Places** (source `overture`; `docs/overture-licences.md`): where the school stands.

The federal survey of private schools (NCES, Private School Universe Survey) has no Puerto Rico rows (read 2026-12-14), so no federal source lists every private school of the island. The queries ask for no contact, telephone, e-mail, web or street address and no amount.

## Which schools

| Step | Schools (2026-12-15) |
|---|---|
| Active private schools in USAC's registry | 617 |
| No request for funding year 2025 or 2026 names them | 251 |
| Marked as charter schools too, so public | 3 |
| **In the layer's count** | **363** |

A registration stays active for years after a school stops taking part, so being registered is weak evidence that a school is open. A request in one of the two newest funding years is better evidence. Two years, not one, because the requests of the newest year arrive over several months. Whether a request was funded, pending, denied or cancelled does not matter for the layer.

## Where they stand

USAC derives each point from the school's address. In Puerto Rico those points are often wrong, so the layer does not use them as the location. The test of 2026-12-15:

| Compared | Schools | Half are within | Within 500 m |
|---|---|---|---|
| USAC's point and the Overture place the layer draws | 222 | 0.84 km | 93 |
| OpenStreetMap's school of the same name and the Overture place | 45 | 0.04 km | 41 |
| The Census Bureau's geocoder (exact address matches) and the Overture place | 14 | 0.10 km | 13 |

OpenStreetMap and the geocoder were used only for this test. Neither decides a point, and the published file holds nothing from them.

A school is drawn when it has one sure place:

1. **Same name.** The words are the same once accents, punctuation, text in parentheses, legal forms ("Inc."), articles and the municipio's name at the end are set aside, and the place is in the municipio of the address or within 1 km of it. For 44 schools the names differ ("Today Kids Bilingual School", "Today's Kids Bilingual Academy"): a person read each pair, and `SAME` in the script lists them. Such a pair can stand up to 6 km over a municipio line, because postal towns do not follow the lines. Second campuses and doubtful pairs were left out.
2. **One place.** When places of the name stand more than 500 m apart, USAC's point picks the one within 500 m of it. If there is none, the school is not drawn.

| Result | Schools |
|---|---|
| Drawn | 228 |
| No Overture place of the name | 106 |
| Places of the name apart | 17 |
| Reports fewer than 10 students | 6 |
| Sensitive | 5 |
| The address gives no municipio | 1 |

`notes.by_municipio` gives the schools and the points of each municipio, and the pop-up shows them. In Camuy, Comerío, Juana Díaz and Morovis no school has a point.

## Privacy

Counted, never drawn or named: schools that USAC marks as juvenile justice or detention centers, names that `places_privacy.py` treats as sensitive (homes for children, care and rehabilitation), and schools that report fewer than 10 students, which can be in a private home.

## Limits

- It is not a list of every private school.
- The students are the ones the school reported to the program, which can be from an earlier year. A figure above 5,000 is left out as a slip of the form.
- Overture is a directory of listings: a school that moved can still stand at its old place.

## Fields

`name` (USAC's), `type`, `municipio` and `geoid`, `students`, `prek` (`y`), `year` (the newest funding year of a request), `id` (USAC's entity number), `by` and `lic` (the contributor and license of the Overture record).

## How it is built

`python private_schools.py` uses the cache (`cache/private_schools/`); `--refresh` reads USAC again and the Overture download of the `places` unit (`cache/overture_pr_places.geojson`); `--check` rebuilds in memory and fails if the published file would change; `--review` lists the schools with no point and the nearest names. The build stops at fewer than 250 schools and at an Overture license that is not on the list. Refresh unit `private_schools`, `where: local`: a person runs it and reads the new pairs.
