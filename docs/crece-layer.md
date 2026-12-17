# CRECE test results by municipio (2026-12-17, decision 136, item D6)

`crece_layers.py` writes `crece_munis.geojson`, the map layer `crece` (`lyCrece`), in the Education group after the private schools, in the 2D map and the 3D view. It is off by default. A menu under the layer picks the subject that shades the 78 municipios.

No download: the shares are the CRECE series the observatory already publishes in `economy_series.json` (`crece_results.py`, `python economy_series.py --crece`). The script joins them to the municipios' outlines.

## What is in the file

| Field | Subject | Puerto Rico, 2024-25 | Municipios above Puerto Rico |
|---|---|---|---|
| `sp` | Spanish | 50.6% | 39 |
| `ma` | Math | 42.9% | 37 |
| `en` | English | 39.4% | 37 |
| `sc` | Science | 50.9% | 40 |

Each value is the percent of public school students at the level *Proficiente* or *Sobresaliente*, all tested grades together, as the Department of Education's Perfil Escolar gives it for the schools of each municipio. `notes.island_pct` holds Puerto Rico's share and `notes.above_island` the counts above. Only the newest school year all four subjects share is drawn; on 2026-12-17 that is 2024-25, stored as 2025.

## Classes

One set of five classes for the four subjects: under 35%, 35 to 44.9%, 45 to 54.9%, 55 to 64.9%, 65% or more. The same color means the same share whichever subject is picked, so math and English, where shares are lower, show more light municipios than Spanish and science. In 2024-25: Spanish 3, 18, 28, 23 and 6 municipios in the five classes; math 20, 23, 20, 11, 4; English 30, 22, 15, 7, 4; science 2, 18, 29, 23, 6.

## What the layer does not say

- **One school year.** CRECE replaced META-PR; the two tests are never joined.
- **Puerto Rico's own line for proficient.** Do not compare with a state's test.
- **Public schools only.** Private schools are not in the Department's site.
- **No counts by municipio.** The site gives no number of students by municipio, so a small municipio's share (Culebra, Vieques) can rest on few students. The pop-up says so.

## License

The Department's site states no reuse terms. The file follows the open license review of the CRECE series in `economy_series.json` (`review` in its dataset record).

## How it is built

`python crece_layers.py` builds the file; `--check` rebuilds in memory and fails if the published file would change. The build stops when a CRECE series is missing, when the four subjects share no year, or when a municipio has no outline. `tests/test_crece_layers.py` runs the check, so a rebuild of the CRECE series without this file fails the tests.

## Refresh

Run `python crece_layers.py` after the `crece` unit of `refresh/sources.json`; the unit says so.
