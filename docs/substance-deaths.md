# Overdose and alcohol-induced deaths by municipio, 2017-2021 (decision 125, step 2)

Built 2026-12-06 (row `pr-overdose-deaths-municipio` of the wanted-data list). For every municipio: how many residents died in the five years 2017 to 2021 of a drug overdose and of an alcohol-induced cause, and the age-adjusted rate.
The code is `substance_deaths.py`. The tests are `tests/test_substance_deaths.py`, `tests/substance_deaths.test.js` and a test in `tests/core.test.js`. The file is `site/data/substance_deaths_series.json` (4 series, labeled 2021, the end of the five years).
It shows in the Analysis tab of the map (group "Health · Overdose and alcohol-induced deaths, 2017-2021"), the area profiles, and section 5 of the Knowledge Area page Substance use (`site/js/substance_deaths.js`, which uses the map helpers of `site/js/health_deaths.js`).
Step 1 of the same decision is `docs/substance-use.md`.

## 1. Rows about people: what is and is not published

The source is the file of registered deaths that `deaths_cause.py` already reads (`docs/deaths-by-cause.md`): **one row for each person who died**. The same rule applies:

- The files stay in `cache/deaths/`, which is not in the repository. The counts are made on the building machine (`cache/deaths/substance_counts.json`), never in a public runner.
- Only **counts** are written: by municipio and cause, and the island's counts by year. No row, date, age or other field of a person.
- **No count under 10**, in the municipios and in the years. A municipio with fewer shows "Fewer than 10 deaths".
- **Complementary suppression.** When one municipio alone is under 10, the smallest count of the rest is withheld too (`deaths_cause.withhold`).
- **No rate from fewer than 20 deaths.**

## 2. Results for Puerto Rico

| Cause | ICD-10 (underlying cause) | Deaths, 2017-2021 | Per 100,000 a year, age-adjusted | Municipios with a count | With a rate | Highest rates |
|---|---|---|---|---|---|---|
| Drug overdose | X40 to X44, X60 to X64, X85, Y10 to Y14 | 1,202 | 7.8 | 37 | 14 | Cayey (13.0), Ponce (11.9), Guayama (11.9) |
| Alcohol-induced | E24.4, F10, G31.2, G62.1, G72.1, I42.6, K29.2, K70, K85.2, K86.0, R78.0, X45, X65, Y15 | 1,073 | 4.4 | 40 | 12 | Guayama (7.1), Aguada (6.5), Manatí (6.1) |

Most overdose deaths: San Juan (142), Bayamón (88), Ponce (76). Most alcohol-induced deaths: San Juan (108), Bayamón (54), Caguas (47). Two overdose deaths have no municipio and count for the island only.

By year (`notes.by_year`; a dash is under 10):

| | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| Overdose deaths | 85 | 65 | 166 | 269 | 617 |
| Fentanyl and other synthetic opioids named (T40.4) | – | 18 | 42 | 199 | 510 |
| Cocaine named (T40.5) | 38 | 33 | 113 | 156 | 354 |
| Any opioid named (T40.0 to T40.4, T40.6) | 30 | 31 | 103 | 216 | 525 |
| No drug named | 36 | 25 | 11 | 21 | 29 |
| Alcohol-induced deaths | 198 | 186 | 210 | 197 | 282 |
| Alcoholic liver disease (K70) | 110 | 111 | 121 | 99 | 132 |
| Mental and behavioural disorders due to alcohol (F10) | 72 | 63 | 76 | 82 | 136 |

A death with two drugs counts under both, so the drug rows add up to more than the total.

## 3. Check against CDC

`notes.check` sets the overdose deaths counted here beside CDC's provisional 12-month count for December of each year (`substance_use.json`, step 1):

| Year | Records (residents) | CDC (deaths in Puerto Rico) | Difference |
|---|---|---|---|
| 2017 | 85 | 63 | +34.9% |
| 2018 | 65 | 63 | +3.2% |
| 2019 | 166 | 175 | -5.1% |
| 2020 | 269 | 156 | +72.4% |
| 2021 | 617 | 639 | -3.4% |

The two do not count the same deaths: the records count residents of Puerto Rico, by year of death; CDC counts deaths that happened in Puerto Rico, as reported to the National Vital Statistics System. 2018, 2019 and 2021 agree within 6%. The gaps of 2017 and 2020 are not explained by that difference; the page states them in its Limits. Earlier probes that counted every record, residents or not, gave 89, 73, 175, 282 and 646.

## 4. Method

1. **Which deaths.** Year of death 2017 to 2021; residents of Puerto Rico. 2022 is not used: the file ends in November and is preliminary.
2. **Cause**: the underlying cause code (`AcmeUnderlyingCauseCode`), on its first four characters with the dot removed, matched against CDC's definitions: the overdose codes of the National Center for Health Statistics' drug overdose reports, and the alcohol-induced codes of its Data Brief 448. A death counts under one cause at most.
3. **Drugs**: the codes of the certificate's cause lines (`DeathCause_I (ID)` to `DeathCause_X (ID)`), for the overdose deaths only.
4. **Rate**: direct age adjustment with the 2000 US standard population and the Census Bureau's population by five-year group, as in `deaths_cause.py`. Deaths of unknown age are in the counts and not in the rates.
5. **Not smoothed.**

## 5. Rebuilding

`python deaths_cause.py --refresh` first if `cache/deaths/` is empty; then `python substance_deaths.py --refresh` counts into `cache/deaths/substance_counts.json` and builds. `python substance_deaths.py` rebuilds from the counts (after `substance_use.py`, whose file the check reads; `build.py` keeps that order). `--check` compares the published file with a rebuild. Local only; refresh unit `substance_deaths`.
