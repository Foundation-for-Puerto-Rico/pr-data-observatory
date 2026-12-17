# Program areas: Qualified Census Tracts and New Markets Tax Credit tracts (2026-12-15, decision 136, items P2 and E4)

`program_areas.py` writes two map layers of census tracts that federal programs name. Both are off by default, in the 2D map and the 3D view.

| Layer | File | Switch | Group | Tracts |
|---|---|---|---|---|
| Qualified Census Tracts | `qct_tracts.geojson` | `qct` (`lyQct`) | Housing, after assisted rental housing; also Public money | 224 of 939 |
| Low-income community tracts (New Markets Tax Credit) | `nmtc_tracts.geojson` | `nmtctracts` (`lyNmtcTracts`) | Economy, after the Opportunity Zones; also Communities and Public money | 857 of 981 |

Both say where a tax incentive applies. Neither says where money was spent or a project was built.

## The sources

**HUD, Qualified Census Tracts** (eGIS feature service, no key; source `hud_qct`). The service's address says 2026; its description gives "Date of Coverage: 2027" (updated 09/2026; data last edited 2026-10-23), and the build reads the year from the description. HUD names the tracts under section 42(d)(5)(B) of the Internal Revenue Code: at least 50% of households with an income below 60% of the area median gross income, or a poverty rate of at least 25%. The list gives the tracts and no figure for each. The item's license text is HUD's disclaimer of warranty; it is a US Government work.

**US Treasury, CDFI Fund, New Markets Tax Credit 2016-2020 ACS Low-Income Communities and Distress** (an .xlsx linked from https://www.cdfifund.gov/documents/geographic-reports, no key; source `cdfi_nmtc_lic`). 10.3 MB for the whole country, posted 2026-09. The build reads it in memory, keeps nine columns of Puerto Rico's 981 rows and deletes the file. The file's NOTES sheet gives the rules:

- **Low-income community** (26 U.S.C. 45D(e)): a poverty rate of 20% or more, or a median family income at or below 80% of the benchmark (the greater of the metropolitan area's and the state's; the state's outside a metropolitan area). A tract of a high migration rural county qualifies at 85%.
- **Severe distress**: a low-income community with a poverty rate above 30%, a median family income at or below 60% of the benchmark, or an unemployment rate at least 1.5 times the national rate (5.4%).
- **Deep distress**: a poverty rate above 40%, a median family income at or below 40%, or an unemployment rate at least 2.5 times the national rate.

The investments made with the credit are another CDFI Fund file (source `nmtc`), a series by municipio.

## What is drawn

| | Tracts |
|---|---|
| In the CDFI Fund's file | 981 |
| Not a low-income community: counted, not drawn | 124 |
| Low-income community, no distress mark | 33 |
| Severe distress only | 151 |
| Deep distress | 673 |
| **Drawn** | **857** |

All 224 Qualified Census Tracts have an outline, and all of them are also low-income communities. The outlines are the display outlines of `site/data/geo/tracts.geojson` (939 tracts), to 4 decimals: for drawing, not for measuring.

## Fields

`qct_tracts.geojson`: `g` (tract GEOID), `t` (tract number), `m` (municipio), `c` (always 1).

`nmtc_tracts.geojson`: `g`, `t`, `m`, `c` (1 low-income community with no distress mark, 2 severe distress, 3 deep distress), `pv` (poverty rate, %), `mr` (median family income as a percent of the benchmark; absent in 18 tracts where the file gives "N/A"), `ur` (unemployment rate, %), `mt` (1 in a metropolitan area, 827 tracts), `hm` (1 when the tract qualifies as part of a high migration rural county, 10 tracts).

The figures are the American Community Survey 2016-2020 as the CDFI Fund published them, with no margins of error. They are the program's figures. The observatory's own tract estimates are for 2020-2024 and differ.

## Not built: the CDBG low and moderate income areas (item P1)

HUD publishes the share of low and moderate income residents (ACS 2016-2020) by block group and by barrio. The rule of decision 136 gives a small-area measure a switch only when fewer than half of the areas are less reliable (a margin of error above 30% of the estimate). This measure fails it at both levels, so it has no switch:

| Level | Areas with residents | Less reliable | Margin crosses the 51% line |
|---|---|---|---|
| Block group (`LOW_MOD_INCOME_BY_BG`, edited 2025-04-24) | 2,484 | 1,945 | 1,398 |
| Barrio (`LMISD_layers`, edited 2024-09-17) | 882 | 472 | 535 |

HUD's tract service is on the 2010 tracts and carries no margins. 42 of HUD's block groups have no outline in `site/data/geo/blockgroups.geojson`.

## How it is built

`python program_areas.py` uses the cache (`cache/program_areas/`); `--refresh` reads both sources again; `--check` rebuilds in memory and fails if a published file would change. The build stops when a source returns fewer rows than its floor (150 Qualified Census Tracts, 900 tracts in the CDFI Fund's file), when a column of the CDFI Fund's sheet is missing or doubled, when a cell that should say YES or NO says something else, when a tract is marked as distressed and not as a low-income community, or when a Qualified Census Tract has no outline.

## Refresh

Unit `program_areas` in `refresh/sources.json`: the freshness check reads HUD's last edit date and the name of the CDFI Fund's file every 30 days. A person reviews the diff. HUD has opened a new service for each year's list, so a person also points the script at the next one.
