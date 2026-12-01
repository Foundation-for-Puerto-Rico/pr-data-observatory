# Deaths by cause by municipio, 2017-2021 (decision 114, step 3)

Built 2026-12-01 (row `pr-death-records-cause` of the wanted-data list). For every municipio: how many residents died in the five years 2017 to 2021 of all causes and of seven chronic causes, and the age-adjusted rate.
The code is `deaths_cause.py`, the tests are `tests/test_deaths_cause.py`, `tests/health_causes.test.js` and a test in `tests/core.test.js`, and the file is `site/data/deaths_cause_series.json` (16 series, labeled 2021, the end of the five years).
It shows in the Analysis tab of the map (group "Health · Deaths by cause, 2017-2021"), the area profiles, and section 5 of the Knowledge Area page Health conditions (`site/js/health_causes.js`).
The plan it belongs to is `docs/health-conditions-proposal-2026-11.md`.

## 1. Rows about people: what is and is not published

The source has **one row for each person who died**, with age, sex, municipio, dates, occupation and causes. The rule of the observatory for such files applies:

- The files are read on the building machine and stay in `cache/deaths/`, which is not in the repository. The build runs locally, never in a public runner.
- Only **counts** are written: by municipio and cause. No row, date, age or other field of a person.
- **No count under 10.** A municipio with fewer shows "Fewer than 10 deaths".
- **Complementary suppression.** When one municipio alone is under 10 for a cause, the smallest count of the rest is withheld too. Otherwise Puerto Rico's total minus the other 77 would give the small count away.
- **No rate from fewer than 20 deaths**: such a rate moves a lot by chance.

## 2. Results for Puerto Rico

154,103 deaths of residents in 2017-2021 (2017: 30,820, 2018: 28,992, 2019: 29,366, 2020: 31,941, 2021: 32,984).

| Cause | ICD-10 (underlying cause) | Deaths | % of deaths | Per 100,000 a year, age-adjusted | Municipios with a count | With a rate | Highest rates |
|---|---|---|---|---|---|---|---|
| All causes | every code | 154,103 | 100.0 | 627.3 | 78 | 78 | Guánica (809.4), Vieques (804.8), Yauco (734.2) |
| Heart disease | I00 to I09, I11, I13 and I20 to I51 | 27,254 | 17.7 | 105.2 | 78 | 78 | Culebra (216.7), Guánica (149.6), Yauco (144.3) |
| Cancer | C00 to C97 | 25,824 | 16.8 | 100.8 | 78 | 77 | Vieques (136.2), Guánica (128.3), Peñuelas (120.7) |
| Diabetes | E10 to E14 | 15,786 | 10.2 | 60.9 | 76 | 76 | Guánica (103.5), Ceiba (94.4), Yauco (85.6) |
| Alzheimer's disease | G30 | 12,304 | 8.0 | 46.0 | 76 | 75 | Guayanilla (66.1), Yauco (63.3), Guánica (61.1) |
| Stroke | I60 to I69 | 6,092 | 4.0 | 23.4 | 76 | 74 | Guayama (39.7), Arroyo (38.0), Vieques (37.8) |
| Chronic lower respiratory diseases | J40 to J47 | 5,618 | 3.6 | 21.2 | 76 | 68 | Jayuya (47.7), Lares (45.5), Utuado (39.0) |
| Kidney disease | N00 to N07, N17 to N19 and N25 to N27 | 4,548 | 3.0 | 17.6 | 76 | 65 | Guánica (31.2), Camuy (26.1), Arroyo (23.9) |

Diabetes is the underlying cause of 10.2% of deaths. Each death is counted once, under its underlying cause, so a death certified as diabetes is not counted under heart disease or kidney disease even when they are on the certificate too.

## 3. Sources

- **Deaths**: Registro Demográfico de Puerto Rico, "Defunciones registradas", published by the Instituto de Estadísticas de Puerto Rico at datos.estadisticas.pr under CC BY. Two CSV files: 2017-2019, and 2020 to November 2022. The Registro Demográfico calls them preliminary: a death can be registered months later. Last updated January 2023.
- **Population**: US Census Bureau, by five-year age group and municipio on 1 July: the intercensal estimates of 2010-2020 for 2017, 2018 and 2019 (`cc-est2020int-agesex-72`), and the Vintage 2025 estimates for 2020 and 2021 (`cc-est2025-agesex-72`). The build checks the island's total of each year against the figures it expects and stops if a file changed.

The site datos.estadisticas.pr serves its certificate without the intermediate one. Python's own list of authorities cannot complete the chain, so the build falls back to `curl`, which checks the same certificate against the operating system's list. The check is never switched off.

## 4. Method

1. **Which deaths.** Year of death 2017 to 2021; residents of Puerto Rico. 1,445 deaths of people who lived elsewhere are left out. 2022 is not used: the file ends in November and is preliminary.
2. **Municipio**: of residence, matched by name. 37 deaths have none and count for the island only.
3. **Cause**: the underlying cause code (`AcmeUnderlyingCauseCode`), grouped by its first three characters into the groups of the National Center for Health Statistics' list of leading causes (table above). 1.8% of deaths have an ill-defined cause (chapter R); 18 have no code.
4. **Age**: five-year groups to 85 and over; ages given in minutes to months are under 1 year. 14 deaths have no age: they are in the counts and not in the rates.
5. **Rate**: direct age adjustment. For each age group, deaths over the five years divided by the population over the same five years, weighted by the 2000 US standard population (NCHS's standard million by five-year group). The result is deaths a year per 100,000.
6. **Not smoothed**, unlike CDC's municipio rates of step 2.

## 5. Check against CDC

The heart disease rate of ages 35 and over computed here, against CDC's own (`heart_stroke_series.json`, the mean of its windows 2017-2019 and 2019-2021, which cover the same five years):

- Puerto Rico: **203.2** per 100,000 here, **205.2** in CDC's data (-1.0%).
- Over the 78 municipios the two correlate at **0.71**. They are not expected to match one by one: CDC smooths each municipio towards its neighbours, and these rates are not smoothed.

The two use the same deaths (CDC receives them through the National Vital Statistics System), the same codes and the same standard population; the population estimates and the age groups differ a little.

## 6. Reading notes

- **One cause for each death.** The counts say what was certified as the underlying cause, which depends on certifying practice. Compare causes with that in mind.
- **Small municipios are noisy**, even over five years. Culebra's heart disease rate rests on 23 deaths.
- **The five years are not ordinary years**: 2017 includes Hurricane María, 2020 and 2021 COVID-19 (COVID-19 deaths are in "all causes" and not in the seven causes).
- **Preliminary**: late registrations are missing, mostly for the last year.
- **Population**: two series of estimates meet at 2020. The 2020 census counted more people than the earlier estimates expected; the intercensal series already carries that correction for 2017 to 2019.

## 7. Rebuilding

`python deaths_cause.py --refresh` downloads the four files (about 90 MB) into `cache/deaths/`, counts into `cache/deaths/counts.json` and builds; `python deaths_cause.py` rebuilds from the counts; `--check` compares the published file with a rebuild. Local only; refresh unit `deaths_cause`. The source is listed as static in `refresh/sources.json`: its public file has not changed since January 2023, and the scheduled check cannot read the site. If the Instituto publishes newer years, add the file to `FILES`, extend `YEARS` and `POP_YEARS`, and read the counts before publishing.
