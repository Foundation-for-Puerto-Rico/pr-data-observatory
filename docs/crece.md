# CRECE test results by municipio

Added 2026-12-09. Four series for the school year 2024-25 (stored as 2025) in `site/data/economy_series.json`, group "Education · Test results (CRECE, 2024-25)":

| Key | Subject |
|---|---|
| `crece_spanish_pct` | Spanish |
| `crece_math_pct` | Math |
| `crece_english_pct` | English |
| `crece_science_pct` | Science |

Each is the share of public school students at the level "Proficiente" or "Sobresaliente", all tested grades together.

## Source

Departamento de Educación de Puerto Rico, Perfil Escolar, page "Pruebas estandarizadas": https://perfilescolar.dde.pr/.
The page draws its map and charts from requests that need no key and no login. The build makes eight, with a pause between them.

The site states no reuse terms. A license review is open in `dictionary_src/datasets.json`: FPR should decide whether to ask the Department to confirm reuse.

## How the build reads it

`crece_results.py`; `python economy_series.py --crece` writes the series.

- Municipios: the share for all students, by subject. The build stops unless it finds all 78.
- Puerto Rico: the students the site counts at each level for the island; the share is those at the two top levels over all four.
- CRECE or META-PR: the site holds both tests and names their levels differently. The build takes a year only when the island's rows carry the four CRECE levels. On 2026-12-09 that is 2024-25 only; 2021-22 to 2023-24 carry the META-PR levels.
- Only the figure for all students is read. The site also gives shares for small groups (foster care, homeless, military parents) by municipio; the observatory does not read them.

## What was checked

The island's shares agree with the Department's report "Progreso académico sostenido: Resultados CRECE 2025-2026"
(https://www.estadisticas.pr.gov/productos/progreso-academico-sostenido-resultados-crece-2025-2026), column 2025:

| Subject | Observatory | Report |
|---|---|---|
| Spanish | 50.6% (63,641 of 125,668) | 51%, 63,641 students |
| Math | 42.9% | 43% |
| English | 39.4% | 39% |
| Science | 50.9% | 51% |

No municipio figure was checked against a second source: the report gives the island and regions only.

## Limits

- One year. CRECE is a new test and is not comparable with the META-PR series (`docs/proficiency.md`).
- No count of students by municipio, so no weighting and no warning for small groups: a few students move a small municipio's share.
- Public schools only.
- 2025-26 is in the Department's report for the island (Spanish 55%) but was not on the site by municipio on 2026-12-09.

## Adding a year

Add the academic year id to `YEARS` in `crece_results.py` (2026 is the school year 2025-26), run `python economy_series.py --crece --refresh`, and compare the island with the Department's report. The series names carry "2024-25": rename them when a second year is added.
