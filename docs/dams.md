# Dams (USACE National Inventory of Dams) (2026-12-10, branch `data/dams`)

Group D of the MiPR geodata plan (`docs/geodatos-mipr-plan.md`). The Planning Board's MiPR viewer shows dams; this adds them from the US Army Corps of Engineers' National Inventory of Dams (NID), the federal source.

`dams.py` writes `dams.geojson`, the map layer `dams` (`lyDams`), in the Environment and climate group after Reservoir levels, in the 2D map and the 3D view. One point per dam, about 14 KB. The file's `as_of` (and `vintage`) is the date the NID was last updated.

## The source

US Army Corps of Engineers, National Inventory of Dams, national CSV: https://nid.sec.usace.army.mil/api/nation/csv (no key; 69.9 MB on 2026-12-10). Its first line gives the date the inventory was last updated (2026-12-09).

- **License.** US Government work, public domain (source `usace_nid`, class `open`).
- **Why the CSV.** On 2026-10-14 the NID's download API refused automated requests (HTTP 403). On 2026-12-10 the national CSV answered, and so did a USACE ArcGIS copy of the NID (`NID_v1`); both count 36 dams in Puerto Rico. The build uses the CSV, the official copy.
- **Personal data.** Three dams are privately owned. The build keeps the owner type only, never the owner's name.
- **Encoding.** The CSV mixes UTF-8 and Windows-1252. The build reads it as UTF-8 and falls back to Windows-1252 byte by byte, then removes the broken sequences some names carry.

## Fields

`name`, `nid` (NID ID), `municipio` (the municipio whose 2020 Census outline holds the point; it differs from the NID's county for 1 dam) and `geoid` (its 5-digit Census code), `river`, `year` (completed), `h` (NID height, feet), `s` (NID storage, acre-feet), `purpose` (primary) and `purposes`, `owner` (owner type), `c` (condition assessment: S satisfactory, F fair, P poor, U unsatisfactory, N not rated), `cd` (date of that assessment), `insp` (last inspection), `eap` (Emergency Action Plan) and `hz` (hazard potential).

- **Hazard potential** is what a failure would cost: High means a failure would probably cost lives. It is not how likely a failure is.
- **Condition assessment** is the state or federal regulator's rating of the dam's safety at its last assessment.

## What it shows (2026-12-10)

- 36 dams, all of high hazard potential, all with an Emergency Action Plan.
- Condition: 24 satisfactory, 10 poor, 2 unsatisfactory (Garzas in Adjuntas and Matrullas in Orocovis).
- Main purpose: hydroelectric 17, irrigation 9, water supply 5, flood risk reduction 4, recreation 1. Owner type: public utility 22, state 8, local government 3, private 3.
- Completed from 1907 to 2015. The tallest are Cerrillos (323 ft), Caonillas (235 ft) and Portugués (220 ft).
- The latest inspections in the file are from 2019 to 2022.

The map colors each dam by its condition (ColorBrewer RdBu, as the bridges layer does). The pop-up gives the condition and its date, hazard potential, Emergency Action Plan, height, storage, year completed, purposes, kind of owner and last inspection.

## Open questions

- The assessments are years old. Whether the Puerto Rico agencies that regulate dams have newer ratings that the NID has not received is not known here.
- The NID's own terms of use page was not found; the license is recorded as a US Government work.

## How it is built

`python dams.py` uses the cache (`cache/dams/nid_pr.json`); `--refresh` reads the CSV again; `--check` rebuilds in memory and fails if the published file would change.

## Refresh

Unit `dams` in `refresh/sources.json`: every 30 days the freshness check reads the CSV's size (a `HEAD` request); a change asks a person to run `python dams.py --refresh` and review the diff.
