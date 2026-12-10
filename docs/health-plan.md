# Government health plan enrollment (Plan Vital and Medicare Platino)

Added 2026-12-09. Three yearly series by municipio in `site/data/economy_series.json`, group "Health · Government health plan":

| Key | What it counts |
|---|---|
| `vital_platino_enrolled` | People in Plan Vital or in a Medicare Platino plan on 31 December |
| `vital_enrolled` | People in Plan Vital on 31 December |
| `platino_enrolled` | People in a Medicare Platino plan on 31 December |

Years 2019 to 2025. Puerto Rico's value is the sum of the 78 municipios, which equals each report's own total.

## Source

Administración de Seguros de Salud de Puerto Rico (ASES), "Beneficiarios Plan Vital y Platino por región y municipio": one Excel file a month since September 2019, listed by the Instituto de Estadísticas de Puerto Rico at
https://www.estadisticas.pr.gov/productos/asegurados-y-elegibles-por-region-y-municipios (no key, no login). The files hold counts by municipio and sex. No person is in them.

**License.** Neither the files nor the page state reuse terms, and the page footer reserves all rights for the Instituto's site. The source is recorded as `unstated` and a license review is open in `dictionary_src/datasets.json`: confirm with the Instituto or ASES that republishing the counts by municipio is acceptable.

## How the build reads the files

`vital_enrollment.py` does the work; `python economy_series.py --vital` writes the series (add `--refresh` to look for new files).

ASES changes the layout from month to month: the municipio is in the first or second column, some files put an ASES code before the name, some hold several sheets, and two municipio names are misspelled in places. The build:

1. reads the paged list of files and downloads each one to `cache/ases/`;
2. finds every row that names one of the 78 municipios and takes the seven figures beside it (Platino women, men, total; Vital women, men, total; both), keeping a row only when its three sums hold;
3. adds the rows of the "Virtual" region, which the reports through 2021 list by municipio in a separate block, to their municipio;
4. uses a file only when the 78 municipios add up to the file's own total.

On 2026-12-09, 81 of the 86 files pass. The five that do not (February, April, May and June 2023, and May 2025) are left out. None is a December report, so the yearly series are not affected.

The yearly value is the report the Instituto lists for December. The month comes from the file's name, because sheet names are often left over from an earlier month.

## Limits

- Enrollment only: not use or quality of care, and not people with private plans, Medicare without Platino, or no coverage.
- One day a year. The monthly files are read and checked but only December is published; a monthly series would be a later step.
- A person counts in the municipio ASES has on file.
- Plan Vital fell from 1,270,011 people in December 2023 to 1,089,752 in December 2024. The reports do not give the reason.
- The file listed for November 2024 totals 1,605,102, far above October (1,381,651) and December (1,374,150). It may be a mislabeled file. It is not used in the yearly series.

## Updating

The Instituto posts the December report early in the next year. Run `python economy_series.py --vital --refresh`, read the list of files it could not read, then follow the checklist in `docs/adding-data.md` (dictionary `last` year, example figures, data checks).

## A blank count: Arecibo, December 2022

The December 2022 file leaves Arecibo's Plan Vital count blank, in the table and in its data sheet, and its total leaves those people out. The build reads a zero count as "not reported": Arecibo and Puerto Rico have no value for 2022 in `vital_enrolled` and `vital_platino_enrolled`. `platino_enrolled` is complete. Found 2026-12-10 in the browser check (the map legend started at zero).
