# Colleges and universities (NCES IPEDS) (2026-12-14, decision 136, item D1)

`colleges.py` writes `colleges.geojson`, the map layer `colleges` (`lyColleges`), in the Education group after the public schools, in the 2D map and the 3D view. One circle per campus, its area by the students of the fall, its color by who controls the institution (public, private nonprofit, private for-profit). About 36 KB.

## The source

NCES, Integrated Postsecondary Education Data System (IPEDS): the directory and the fall enrollment, through the Urban Institute's Education Data API (no key; source `urban_ipeds`, ODC Attribution License: credit the Urban Institute and NCES).

- **Two years.** The API's list of endpoints says which years it holds. On 2026-12-14 the directory reaches 2025 and the fall enrollment 2024. The file's `vintage` is the directory year; `notes.fall_year` is the year of the students. The pop-up names both.
- **The API is slow and often times out**, and a year it does not hold hangs for two minutes before HTTP 524. So the build reads the list of endpoints first, and the refresh is run by a person (unit `colleges`, `where: local`).
- **Personal data.** The build keeps eleven directory columns (`KEEP`): id, name, county, point, sector, control, level, degree granting, active and system name. The chief administrator, telephone, address and web addresses never reach the cache.

## What it shows (2026-12-14)

- 123 active campuses with 168,847 students in the fall of 2024: 19 public, 48 private nonprofit, 56 private for-profit.
- By level: 68 of four years or more, 14 of two years, 41 of less than two years (39 of them for-profit).
- Not in the file: 3 administrative offices of a system (IPEDS sector 0) and 5 institutions IPEDS marks as not active.
- The largest circle is NUC University in Bayamón (30,794 students): an institution that teaches online or reports several sites as one campus has all its students at one point.

## Fields

`name`, `type` (control and level), `municipio` and `geoid`, `students` (undergraduate plus graduate students, IPEDS `level_of_study` rows added), `c` (`pub`, `np`, `fp`), `lv` (4, 2, 1), `deg` (grants degrees), `system` and `id` (IPEDS unitid). The municipio is the one IPEDS gives when the point lies in or within 1 km of it, else the municipio that holds the point.

## How it is built

`python colleges.py` uses the cache (`cache/colleges/`); `--refresh` reads the API again; `--check` rebuilds in memory and fails if the published file would change. The build stops on a control or level code it does not know, or under 60 campuses.
