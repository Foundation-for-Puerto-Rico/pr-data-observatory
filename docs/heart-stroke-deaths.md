# Deaths from heart disease and stroke by municipio (decision 114, step 2)

Built 2026-12-01 (row `cdc-heart-stroke-mortality` of the wanted-data list). For every municipio: the deaths from heart disease and from stroke each year for every 100,000 residents aged 35 and over, age-adjusted, averaged over three years, for everyone, men and women.
The code is `heart_stroke.py`, the tests are `tests/test_heart_stroke.py`, `tests/health_deaths.test.js` and a test in `tests/core.test.js`, and the file is `site/data/heart_stroke_series.json` (6 series, 8 three-year windows).
It shows in three places: the Analysis tab of the map (group "Health · Deaths from heart disease and stroke"), the area profiles, and section 4 of the Knowledge Area page Health conditions (`site/js/health_deaths.js`).
The plan it belongs to is `docs/health-conditions-proposal-2026-11.md`.

**Nothing is estimated here**: every figure is CDC's. These are the only open figures on health outcomes that exist for each municipio; the survey of conditions (`docs/health-conditions.md`) stops at the island.

## 1. Results

2022-2024, deaths a year per 100,000 aged 35 and over, age-adjusted:

| Series | Puerto Rico | United States | Lowest municipio | Highest municipio | Puerto Rico, 2014-2016 |
|---|---|---|---|---|---|
| Heart disease, everyone | 197.2 | 315.3 | 138.8 (Barranquitas) | 266.3 (Lajas) | 217.1 |
| Heart disease, men | 262.6 | 398.8 | 188.2 (Barranquitas) | 378.6 (Villalba) | 279.5 |
| Heart disease, women | 145.6 | 246.1 | 118.0 (Barranquitas) | 195.5 (Hormigueros) | 168.5 |
| Stroke, everyone | 39.8 | 75.9 | 27.1 (Rincón) | 48.6 (Guánica) | 52.8 |
| Stroke, men | 45.1 | 77.0 | 31.1 (Guayama) | 58.5 (Guánica) | 61.0 |
| Stroke, women | 35.2 | 73.8 | 26.1 (Loíza) | 49.3 (Canóvanas) | 46.2 |

By window, everyone:

| Three years | Heart disease, Puerto Rico | United States | Stroke, Puerto Rico | United States |
|---|---|---|---|---|
| 2014-2016 | 217.1 | 324.3 | 52.8 | 72.2 |
| 2015-2017 | 216.8 | 323.1 | 50.1 | 72.9 |
| 2016-2018 | 216.3 | 320.0 | 47.5 | 72.6 |
| 2017-2019 | 211.3 | 317.4 | 46.1 | 72.3 |
| 2018-2020 | 206.0 | 319.5 | 45.3 | 73.1 |
| 2019-2021 | 199.1 | 325.7 | 44.8 | 75.7 |
| 2021-2023 | 197.1 | 325.5 | 42.6 | 77.5 |
| 2022-2024 | 197.2 | 315.3 | 39.8 | 75.9 |

The municipios with the highest heart disease rate in 2022-2024: Lajas (266.3), Villalba (264.3), Guánica (260.7), Sabana Grande (258.3), Florida (255.6). The lowest: Barranquitas (138.8), Cayey (161.3), Maunabo (166.8), Naranjito (166.8), Humacao (167.9).

Puerto Rico's rates are below the United States' in every window. The file does not say why. A rate counts deaths by the underlying cause on the death certificate, so it also depends on how causes are certified in each place.

## 2. Source

CDC's Interactive Atlas of Heart Disease and Stroke (Division for Heart Disease and Stroke Prevention), which publishes one dataset on data.cdc.gov for each cause and three-year window: "Heart Disease Mortality Data Among US Adults (35+) by State/Territory and County" and "Stroke Mortality Data Among US Adults (35+) by State/Territory and County". Read through the Socrata API with no key; US Government works.

- Heart disease: `48mw-5apu` (2014-2016), `mfvi-hkb9` (2015-2017), `6x7h-usvx` (2016-2018), `s6p7-fvbw` (2017-2019), `jiwm-ppbh` (2018-2020), `55yu-xksw` (2019-2021), `th8y-thx5` (2021-2023), `mri7-5jtw` (2022-2024).
- Stroke: `kgsi-35re` (2014-2016), `v246-z5tb` (2015-2017), `tqwu-4a7k` (2016-2018), `ua33-yiiu` (2017-2019), `g5fg-bgtw` (2018-2020), `vutr-sfkh` (2019-2021), `cpdh-8cna` (2021-2023), `y5ii-knwc` (2022-2024).

CDC publishes no dataset for the window 2020-2022, so the series has no year 2022.

CDC's method (its page "Statistical Methods" of the Atlas):

- **Deaths**: residents, by the underlying cause on the death certificate, from the National Vital Statistics System. Heart disease is ICD-10 I00-I09, I11, I13 and I20-I51; stroke is I60-I69.
- **Ages**: 35 and over.
- **Age adjustment**: direct, to the 2000 US standard population.
- **Three years**: the rate is the average of three years.
- **Spatial smoothing**: county and municipio rates are smoothed with a Local Empirical Bayes method that borrows from the neighbouring areas. State, territory and national rates are not smoothed.
- **Suppression**: a rate CDC cannot make reliable is marked "Insufficient Data". All 78 municipios have a rate in every window for the six series published here.

## 3. What the build does

1. **Finds the datasets.** `--refresh` searches data.cdc.gov's catalog for the two names, so a new window is read as soon as CDC publishes it. The 16 datasets known on 2026-12-01 are listed in the script (`KNOWN`): a refresh that reads fewer stops.
2. **Reads Puerto Rico's rows and the nation's**, for everyone, men and women. The rows by race and ethnicity are not read (for Puerto Rico's municipios CDC marks them all "Insufficient Data").
3. **Labels each window by its last year** (2024 is 2022 to 2024), as the observatory does for the Census Bureau's five-year survey windows. CDC labels it by the middle year.
4. **Keeps one dataset per cause and window**: if CDC publishes a window twice, the one updated last.
5. **Writes the series file**: the 78 municipios and Puerto Rico (key list ending in 72), with the nation's rates in `notes.nation` for the page.

## 4. Reading notes

- **Smoothed.** A municipio's rate is pulled towards its neighbours'. It is steadier than its own deaths would give, and neighbours look more alike than they are. A small municipio's rate says as much about its area as about itself.
- **Puerto Rico's rate is not smoothed**, so it is not the average of the municipios' rates.
- **Windows overlap.** 2021-2023 and 2022-2024 share two years: compare windows three years apart.
- **Cause of death.** A death certified with another underlying cause, such as diabetes, is not counted as a heart disease death.
- **Residents, by where they lived**, not by where they died.
- **The page's map uses one set of classes for every window** of a series (quintiles of all its municipio rates), so a color means the same rate in each.

## 5. Rebuilding

`python heart_stroke.py --refresh` finds and reads the datasets (under 1 MB) into `cache/heart_stroke/` and builds; `python heart_stroke.py` rebuilds from the cache; `--check` compares the published file with a rebuild. Local; refresh unit `heart_stroke`, source `cdc_dhdsp` (the probe reads the newest window named in data.cdc.gov's catalog). CDC adds a window about once a year (2022-2024 came in July 2026). When a new one arrives: rebuild, read section 4 of the page, update the tables above from the new file and the figures in `tests/test_heart_stroke.py`.
