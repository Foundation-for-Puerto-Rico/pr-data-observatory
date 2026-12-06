# Health conditions of adults (decision 114, step 1)

Built 2026-11-30 (row `brfss-prevalence` of the wanted-data list). The share of adults in Puerto Rico who report each of 15 chronic conditions and risk factors, every year from 2011 to 2025, beside the median US state.
The code is `health_conditions.py`, the tests are `tests/test_health_conditions.py` and `tests/health_page.test.js`, the file is `site/data/health_conditions.json`, and the page is `site/health-conditions.html` (Knowledge Area "Health conditions", built by `docs/analysis/health-conditions-2026-11/make_page.py` with the script `site/js/health_page.js`).
The plan it belongs to is `docs/health-conditions-proposal-2026-11.md`.
Since step 2 (2026-12-01) the page also has section 4, deaths from heart disease and stroke by municipio: see `docs/heart-stroke-deaths.md`.
Since step 3 (2026-12-01) it has section 5, deaths by cause by municipio in 2017 to 2021: see `docs/deaths-by-cause.md`.
Since step 4 (2026-12-01) it has section 6, cancer by type for the island: see `docs/cancer-by-type.md`.
Since decision 124, step 1 (2026-12-05), section 2 opens with the chosen condition as surveyed out of every 100 adults, Puerto Rico beside the median US state (`site/js/core/units.js`, tests `tests/units.test.js`): 100 figures, the filled ones carry the share rounded to whole figures, and the sentence below gives the exact shares and the difference in percentage points as adults of every 100.
The scripts of sections 4 to 6 load once the page is ready (`health_page.js` adds them; `docs/performance.md`).

**Puerto Rico as a whole only.** The survey's public data has no municipio, and the observatory models none: CDC's small-area model (PLACES) leaves Puerto Rico out (0 rows on 2026-11-30), and spreading the island's figure over the municipios would draw a pattern nobody measured.

## 1. Results

Latest year of each indicator. "Range" is CDC's 95% confidence interval of Puerto Rico's share.

| Indicator | Year | Puerto Rico | Range | Median state | Puerto Rico, age-adjusted | Median state, age-adjusted | Puerto Rico, first year |
|---|---|---|---|---|---|---|---|
| High blood pressure | 2025 | 46.0% | 43.3 to 48.8 | 34.1% | 40.3% | 30.5% | 36.8% (2011) |
| High cholesterol | 2025 | 45.4% | 42.6 to 48.1 | 37.8% | 40.8% | 34.1% | 38.2% (2011) |
| Diabetes | 2025 | 18.1% | 16.2 to 20.0 | 12.2% | 15.1% | 10.5% | 13.5% (2011) |
| Arthritis | 2025 | 26.2% | 23.9 to 28.5 | 26.4% | 21.7% | 23.2% | 19.7% (2011) |
| Depression | 2025 | 18.0% | 15.9 to 20.2 | 22.6% | 17.5% | 23.7% | 16.8% (2011) |
| Asthma (current) | 2025 | 13.1% | 11.5 to 14.7 | 10.8% | 12.8% | 10.7% | 10.1% (2011) |
| COPD | 2025 | 6.5% | 5.3 to 7.7 | 6.2% | 6.1% | 5.2% | 3.1% (2011) |
| Coronary heart disease or angina | 2025 | 5.7% | 4.5 to 6.8 | 4.1% | 4.5% | 3.4% | 7.2% (2011) |
| Heart attack (ever) | 2025 | 4.8% | 3.8 to 5.8 | 4.2% | 3.7% | 3.6% | 4.8% (2011) |
| Stroke (ever) | 2025 | 3.5% | 2.2 to 4.7 | 3.5% | 2.7% | 2.8% | 1.7% (2011) |
| Kidney disease | 2025 | 5.3% | 4.2 to 6.4 | 3.8% | 4.7% | 3.2% | 2.0% (2011) |
| Fair or poor health (self-rated) | 2025 | 33.0% | 30.3 to 35.8 | 18.1% | 28.2% | 17.4% | 34.5% (2011) |
| Obesity | 2025 | 35.9% | 33.2 to 38.6 | 33.6% | 36.3% | 33.5% | 26.3% (2011) |
| No exercise in the past month | 2025 | 40.5% | 37.8 to 43.1 | 21.7% | 38.6% | 20.2% | 47.3% (2011) |
| Smokes now | 2025 | 6.8% | 5.6 to 7.9 | 10.6% | 6.8% | 10.7% | 14.8% (2011) |

Reading it:

- High blood pressure, high cholesterol and diabetes are more common in Puerto Rico than in the median state, and stay so once age is taken into account.
- Part of each gap is age: Puerto Rico's adults are older than those of the median state. That is why the page offers both bases. For arthritis the crude shares are about equal and, age-adjusted, Puerto Rico's is lower.
- One adult in three rates their own health as fair or poor, against fewer than one in five in the median state. Two in five did no exercise in the past month.
- Fewer adults smoke or report depression than in the median state. A survey counts the diagnoses people report: a lower share can also mean fewer diagnoses.
- Diabetes (2025) by education: 31.7% of adults who did not finish high school and 13.6% of college graduates. By age: 10.4% at 35 to 44 and 31.8% at 65 and over.

## 2. Source

CDC's Behavioral Risk Factor Surveillance System (BRFSS), the yearly telephone survey of adults that each state and territory carries out with CDC; in Puerto Rico, the Department of Health. Two public datasets on data.cdc.gov, read through its API with no key (US Government works):

- `dttw-5yxu`, BRFSS Prevalence Data (2011 to present): the crude share with its 95% confidence interval and the number of respondents who gave the answer, for Puerto Rico (`PR`) and for CDC's median of the 50 states and DC (`UW`), overall and by sex, age, household income and education.
- `d2rk-yvas`, BRFSS Age-Adjusted Prevalence Data (2011 to present): the share adjusted to the 2000 US standard population, overall only, for every state and Puerto Rico.

The series starts in 2011, the first year of both datasets: CDC changed the survey's weighting and added cell phones that year, and publishes earlier years apart.

## 3. Method

1. **Indicators.** `INDICATORS` in the script names each one by CDC's topic, a word of the question and the answer. "Yes" and "No" are matched exactly: "Yes, pregnancy-related" and "No, pre-diabetes or borderline diabetes" are other answers of the diabetes question and are not counted.
2. **Series.** Puerto Rico's crude share by year with its interval and number of respondents; the median state's share; the two age-adjusted series.
3. **Median state, age-adjusted.** CDC publishes the median of the states for the crude shares only. For the age-adjusted shares the build computes the median of the 50 states and DC that have a value that year (`state_median`). The territories and CDC's own summary rows are left out.
4. **Groups.** For each indicator's latest year: the share by sex, age group, household income and education, with its interval.
5. **Small numbers.** A share CDC suppresses for too few respondents stays empty (57 of 285 group rows in this file), and its number of respondents is not published. No number of respondents under 10 is published.

Nothing is estimated here: every figure is CDC's, except the median of the age-adjusted state values, which is a median of CDC's figures.

## 4. Reading notes

- **Self-reported.** The survey asks whether a health professional has told the person they have the condition. It misses people who have it and were never diagnosed, and it depends on access to care.
- **Adults in households.** People under 18 and people in nursing homes, prisons and other group quarters are not surveyed.
- **A sample.** Each share has a range; a difference between two years or two groups that lies inside the ranges may be chance. Group figures rest on fewer people and have wide ranges.
- **Odd years.** High blood pressure and high cholesterol are asked in odd years only.
- **The median state is not the US rate.** Half the states are above it and half below; it is CDC's own point of comparison in this dataset.
- **Out of every 100 adults is the crude share.** The figures in section 2 count adults as surveyed, so they always use the crude share, whichever figures section 1 shows.
- **Crude and age-adjusted answer different questions.** The crude share says how many adults have the condition, which is what care has to serve. The age-adjusted share compares places as if their adults had the same ages.

## 5. Rebuilding

`python health_conditions.py --refresh` reads the two datasets (about 15 MB) into `cache/health_conditions/` and builds; `python health_conditions.py` rebuilds from the cache; `--check` compares the published file with a rebuild. Local; refresh unit `health_conditions`, source `cdc_brfss` (the probe reads the dataset's update time). CDC adds a survey year once a year, usually in late summer. When a new year arrives: rebuild, read the page, update the table above and the figures in `tests/test_health_conditions.py`, and rebuild the page with `python docs/analysis/health-conditions-2026-11/make_page.py` if its text names a year.
