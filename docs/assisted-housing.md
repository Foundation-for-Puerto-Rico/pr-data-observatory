# Assisted rental housing: HUD and USDA (2026-12-14, decision 136, items H6 and H7)

`assisted_housing.py` writes `assisted_housing.geojson`, the map layer `assisted` (`lyAssisted`), in the Housing group after the tax credit projects, in the 2D map and the 3D view. One switch, two colors: buildings with a HUD rent subsidy contract (blue) and rural rental projects with a USDA Rural Development loan (orange). About 23 KB.

## The sources

**HUD, Multifamily Properties - Assisted** (eGIS feature service, no key; source `hud_multifamily_assisted`). 196 properties in Puerto Rico; date of coverage 09/2026, data last edited 2026-10-23. HUD's open data catalog gives the dataset the U.S. Public Domain license; the item page adds a disclaimer of warranty.

**USDA Rural Development, Multi-Family Housing Section 514 and 515, Active Projects - Comprehensive** (an .xlsx linked from https://www.sc.egov.usda.gov/data/MFH_section_515.html, no key; source `usda_rd_multifamily`). 82 projects in Puerto Rico in the report of 2026-11-17. The page says Rural Development offers the datasets "for public use" and states no license; recorded as a US Government work.

- **Why USDA's own file.** HUD's eGIS also republishes a USDA list ("USDA Rural Housing Assets"). Its date of coverage is 2018 and only 3 of its Puerto Rico points can be placed, so the build reads USDA's monthly file.
- **Personal data.** The build asks HUD for eight fields and keeps eleven USDA columns (`KEEP` in the script). Managers, agents, borrowers, telephones, e-mails, addresses, inspection scores and tenant figures never reach the cache. The national USDA file is read in memory and only the Puerto Rico rows are kept.

## What is drawn and what is only counted

| | HUD | USDA |
|---|---|---|
| Properties | 196 | 82 |
| Units (with a subsidy) | 21,025 (20,113) | 4,549 (3,842) |
| For older adults or people with disabilities: counted, never drawn or named | 88 (77 + 11) | 6 |
| Placed only at the center of a tract or block group: counted | 93 | — |
| No point, or a point outside its municipio: counted | 0 | 2 + 3 |
| **Drawn** | **15** | **71** |

- **Sensitive places.** Housing for older adults and for people with disabilities, and any property whose name says it is a care home (`facilities.lihtc_care_name`), is counted and never drawn or named: the rule of the tax credit layer.
- **HUD's rule for mapping.** HUD says to map only addresses its geocoder placed at the building (`LVL2KX` R) or the ZIP+4 area (4). Only 40 of the 196 properties are placed that way, and 15 of those are family housing. The layer's note says so: the HUD points are not the whole program.
- **USDA's points.** USDA does not say how it placed them. A project is drawn when its point lies in, or within 1 km of, the municipio of the project's city (76 of the 80 points do; the file's county code is USDA's own, not the Census code, and is not used).
- **The Census geocoder was tried** on the addresses HUD could not place at the building: it matched 16 of 244, so it is not used.

## Fields

`name` (in title case; " c/o ..." removed), `type`, `p` (`hud` or `usda`), `municipio` and `geoid` (its 5-digit Census code), `units`, `assisted` (units with a HUD subsidy contract, or with USDA rental assistance), `farm` (USDA farm labor housing, 2 projects), `since` (the year a USDA project began to operate) and `id` (HUD property id or USDA project key). The file's `notes` hold the counts of the table above for each source.

## Open questions

- Counts of all assisted buildings and units by municipio (drawn or not) are not published as a series yet.
- A project with a USDA loan and a HUD contract would be on both lists; the two lists are not matched to each other.

## How it is built

`python assisted_housing.py` uses the cache (`cache/assisted_housing/`); `--refresh` reads both sources again; `--check` rebuilds in memory and fails if the published file would change. The build stops when a source returns fewer rows than its floor, a client group it does not know, or a column is missing.

## Refresh

Unit `assisted_housing` in `refresh/sources.json`: the freshness check reads HUD's last edit date every 7 days and the report date in USDA's file name every 30. A person reviews the diff.
