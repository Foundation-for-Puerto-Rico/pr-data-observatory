# Homes FEMA inspected after disasters, by ZIP code (2026-12-15, decision 136, item H9)

`fema_homes.py` writes `fema_homes_zip.geojson`, the map layer `femahomes` (`lyFemaHomes`), in the Housing group after the Qualified Census Tracts, in the 2D map and the 3D view. It is off by default. A menu under the layer picks the disaster.

## The sources

**OpenFEMA, Housing Assistance Program Data - Owners - v2 and - Renters - v2** (no key; source `openfema_housing_assistance`). FEMA's Individual Assistance team publishes, for each disaster, county, city and ZIP code: the valid registrations, the homes inspected, the homes by the damage the inspector recorded, and the aid approved. FEMA says the data hold no personal information, are self-reported and are subject to human error. Read on 2026-12-15: 15,095 owner rows and 10,177 renter rows for Puerto Rico, 15 disasters from 2003 to 2022.

OpenFEMA's terms ask users to name the endpoint with its version and the date retrieved, and to say that the product uses the OpenFEMA API and is not endorsed by FEMA. The layer's source line names the dataset and the date; the dictionary entry carries the statement.

**Census Bureau, TIGERweb, 2020 Census ZIP Code Tabulation Areas** (no key; source `census_tiger`): the 132 areas of Puerto Rico with their 2020 Census housing units. Outlines generalized by the service, for drawing only.

## The four disasters

The layer holds the four disasters since 2011 with the most homes with damage.

| Disaster | Declared | Homes with damage | Drawn | ZIP codes drawn | ZIP codes under 10 | With no ZIP code area |
|---|---|---|---|---|---|---|
| Hurricane María (4339) | 2017-09-20 | 366,332 | 362,026 | 131 | 1 | 4,304 |
| Hurricane Fiona (4671) | 2022-09-21 | 62,798 | 62,123 | 128 | 4 | 653 |
| Earthquakes (4473) | 2020-01-16 | 28,577 | 28,476 | 50 | 13 | 94 |
| Hurricane Irene (4017) | 2011-08-27 | 25,010 | 24,440 | 59 | 29 | 518 |

- **Homes with damage.** For owners, the sum of the four bands of FEMA-inspected damage above zero. For renters, moderate, major and substantial damage. The damage an inspector records includes personal property, not only the building. The renters file's "inspected with no damage" column is larger than its "inspected" column in many rows, so the build does not subtract it.
- **The rate.** Homes with damage for each 100 housing units of the 2020 Census in the ZIP code area. The same 2020 count serves every disaster. An area with fewer than 500 housing units gets no rate: FEMA records the ZIP code the applicant gave, often the mailing one, so a small area can show more homes than it holds (7 areas for María, 6 for Fiona, 1 for Irene).
- **No ZIP code area.** Registrations with a post office box ZIP code or a mistyped one are counted in the notes and not drawn.

## Privacy

A row of the source can be one household. The build never writes a count from 1 to 9: when a ZIP code's registrations or damaged homes for a disaster fall in that range, every figure of that disaster is left out and `_s` is 1. The map says "fewer than 10 homes; not shown". The split of owners and renters is written only when both parts are 0 or at least 10. `tests/test_fema_homes.py` checks the published file for it.

## Fields

`z` (ZIP code), `city` (the city FEMA's rows name most for the ZIP code), `hu` (2020 Census housing units) and, for each disaster key `ma`, `fi`, `eq`, `ir`: `_reg` (valid registrations), `_dmg` (homes with damage), `_own` and `_rent`, `_usd` (aid approved under the Individuals and Households Program, dollars), the bare key (homes with damage per 100 housing units) and `_s` (1: fewer than 10, not shown).

## Review and Spanish

FEMA Individual Assistance figures are federal grant content: the dataset record carries an open Compliance review (decision 21), as the FEMA dollars of the Disaster funding and need page do. The Spanish of the dictionary entry and of the glossary term "valid registration" is held.

## How it is built

`python fema_homes.py` uses the cache (`cache/fema_homes/`); `--refresh` reads both sources again; `--check` rebuilds from the cache and fails if the published file would change. The cache keeps seven columns and the damage sum of each row. The build stops when a source returns fewer rows than its floor or a disaster of the list has no declaration.

## Refresh

Unit `fema_homes` in `refresh/sources.json` (runs in CI): the freshness check reads the row counts for Puerto Rico every 30 days. A person reviews the diff and adds a new large disaster to `DISASTERS`.
