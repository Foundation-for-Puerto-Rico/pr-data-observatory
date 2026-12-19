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

## College Scorecard outcomes and costs (roadmap DX-4, 2026-12-19)

`scorecard.py` reads the US Department of Education's College Scorecard, "Most Recent Institution-Level Data" (one zip on https://collegescorecard.ed.gov/data/, no key; source `college_scorecard`), keeps Puerto Rico's rows and 17 columns, and writes `site/data/scorecard_pr.json`. `colleges.py` then puts six figures in each campus it can match by IPEDS unitid (`python colleges.py --scorecard` does only that, without calling the IPEDS API).

- **License.** The data page states none. The files are a work of the US Department of Education, so the US Government copyright rule applies (public domain); the older data.gov listing gave CC0. The source cites https://www.usa.gov/government-copyright, like the FCC source.
- **Fields in `colleges.geojson`.** `comp` (% of first-time full-time students who finished within 150% of the normal time: `C150_4` for four-year institutions, else `C150_L4`), `ret` (% who came back for a second year: `RET_FT4` or `RET_FTL4`), `pell` (`PCTPELL`), `np` (average yearly net price for students with federal aid: `NPT4_PUB` or `NPT4_PRIV`), `earn` (`MD_EARN_WNE_P10`) and `debt` (`GRAD_DEBT_MDN`). `scorecard_pr.json` also has `ug` (undergraduates) and `cost` (`COSTT4_A`, else `COSTT4_P`). A suppressed figure (`PS`, `PrivacySuppressed`) or a missing one (`NA`, `NULL`) is left out.
- **Release of 2 November 2026.** 143 Puerto Rico rows, 6 not operating (left out), so 137 institutions: completion for 108, retention 107, Pell share 113, net price 110, cost 112, earnings 124, debt 80. 115 of the 123 campuses on the map get at least one figure; the 18 Scorecard institutions not on the map are not in the IPEDS directory the layer draws (closed, merged or administrative units).
- **What it shows.** Median earnings 10 years after starting: $31,231 at public campuses, $27,895 at private nonprofit ones and $23,336 at for-profit ones (medians of the campuses with a figure); from $17,252 to $50,437 (Universidad Politécnica de Puerto Rico).
- **Read with care.** Earnings and debt are counted for the whole institution under one federal aid number (6-digit OPEID), so a university's branch campuses share its figure. Earnings are of students with federal aid, whether or not they finished. Completion and retention count first-time full-time students only. Each measure pools different cohorts, and dollars are not adjusted for inflation.
- **Not published.** The field-of-study file (earnings and debt by program) and any history: each release replaces the one before (`gap` on the wanted row).
- **Freshness.** The check reads the data page every 30 days and fires when the file's date changes (unit `scorecard`, `where: ci`).
