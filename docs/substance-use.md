# Substance use (decision 125, step 1)

Built 2026-12-05. Rows `cdc-vsrr-overdose` and `cdc-cdi-youth` of the wanted-data list. Drug overdose deaths in Puerto Rico by month and drug since 2015, beside the United States, and how many adults and high school students drink, vape and smoke.
The code is `substance_use.py`. The tests are `tests/test_substance_use.py` and `tests/substance_use_page.test.js`. The data file is `site/data/substance_use.json`. The page is `site/substance-use.html`: the Knowledge Area "Substance use", in the Health domain. `docs/analysis/substance-use-2026-12/make_page.py` builds it, and the script `site/js/substance_use_page.js` draws it.

**Puerto Rico as a whole only.** None of the three sources has a municipio. CDC's county overdose counts (`gb4e-yj24`) and its Mapping Injury, Overdose, and Violence tool have no Puerto Rico rows. The surveys' public data stops at the island. Step 2 adds municipios from the Instituto de Estadísticas' death records, 2017 to 2021.

## 1. Results

**Overdose deaths, 12 months ending in December.** "Estimate" is CDC's predicted count. "Reported" is the count reported so far. Rates are per 100,000 residents and are not age-adjusted.

| Year | Reported | Estimate | Rate, Puerto Rico | Rate, United States |
|---|---|---|---|---|
| 2015 | 32 | 41 | 1.2 | 16.5 |
| 2017 | 63 | 90 | 2.7 | 21.9 |
| 2019 | 175 | 222 | 7.0 | 21.8 |
| 2020 | 156 | 198 | 6.0 | 28.1 |
| 2021 | 639 | 672 | 20.6 | 32.7 |
| 2022 | 792 | 799 | 24.8 | 33.1 |
| 2023 | 769 | 776 | 24.2 | 32.1 |
| 2024 | 608 | 611 | 19.1 | 23.9 |
| 2025 | 458 | 459 | 14.4 | 20.7 |

- **Latest period.** In the 12 months to June 2026: 388 deaths reported, 401 by CDC's estimate. That is 12.6 per 100,000 residents in Puerto Rico, against 19.2 in the United States.
- **Peak.** The highest 12-month count was 861 (estimate), in the 12 months to June 2023, or 26.9 per 100,000.
- **By drug.** Counts by drug start in the 12 months to August 2021. In the 12 months to June 2026, by CDC's estimate: cocaine 290, synthetic opioids (mostly fentanyl) 239, heroin 13. A death with two drugs counts under both.
- **Dropped drugs.** Methadone and psychostimulants are left out: every count is under 10.

**Adults (BRFSS).** Latest year, 2025. The range is CDC's 95% confidence interval.

| Habit | Puerto Rico | Range | Median state | Women | Men | Puerto Rico, first year |
|---|---|---|---|---|---|---|
| Binge drinking | 9.8% | 8.5 to 11.2 | 14.0% | 6.3% | 13.9% | 15.3% (2011) |
| Heavy drinking | 4.0% | 3.2 to 4.8 | 5.3% | 3.2% | 5.0% | 5.3% (2011) |
| At least one drink in 30 days | 29.5% | 27.3 to 31.7 | 50.4% | 22.9% | 37.2% | 34.1% (2011) |
| Uses e-cigarettes now | 1.6% | 1.1 to 2.2 | 8.1% | 1.1% | 2.3% | 0.7% (2016) |
| Smokes cigarettes now | 6.8% | 5.6 to 7.9 | 10.6% | 4.5% | 9.3% | 14.8% (2011) |

**High school students (YRBS, through CDC's Chronic Disease Indicators).** Share who did each on at least one of the last 30 days.

| Habit | 2019 | 2021 | 2023 | United States, 2023 | Girls, 2023 | Boys, 2023 |
|---|---|---|---|---|---|---|
| Drank alcohol | 27.5% | 20.1% | 22.6% | 22.1% | 28.0% | 16.6% |
| Binge drank | 10.1% | 6.3% | 7.8% | 8.8% | 10.6% | 4.9% |
| Vaped | 8.7% | 10.0% | 13.2% | 16.8% | 16.3% | 9.4% |
| Used any tobacco product | 8.7% | 9.5% | 12.2% | 17.9% | 15.7% | 8.4% |

Unlike the adults, girls report more drinking and vaping than boys.

## 2. Method

- **Overdose deaths.** Source: VSRR Provisional Drug Overdose Death Counts (data.cdc.gov `xkb8-kh2a`), rows `state in ('PR','US')`, period "12 month-ending". The deaths' underlying cause is ICD-10 X40-X44, X60-X64, X85 or Y10-Y14. The drugs come from the multiple-cause codes T40.0 to T40.6 and T43.6.
  - Kept: both counts (`data_value`, `predicted_value`), the share pending investigation, and the months whose footnote says "Underreported" (January to June 2026 on 2026-12-05).
  - CDC counts a death where it happened, not where the person lived. Its United States total leaves out Puerto Rico.
- **Rates.** The headline and the rates use CDC's estimate, or the reported count where CDC gives no estimate. The rate divides by the residents on 1 July of the month's year: Census Bureau state totals, NST-EST2020-ALLDATA for 2010-2019 and NST-EST2025-ALLDATA for 2020-2025. Months past 2025 use 2025.
- **Adults.** Source: BRFSS prevalence data (`dttw-5yxu`), Puerto Rico (`PR`) and CDC's median of the 50 states and DC (`UW`). Five topics, matched by exact answer:
  - binge drinking: "Yes"
  - heavy drinking: "Yes" or "Meet criteria for heavy drinking"
  - any drink in 30 days: "Yes"
  - e-cigarettes: the question that holds "current e-cigarette user", answer "Current e-cigarette user"
  - smoking: "Yes"

  The latest year is broken down by sex and age. A topic asked under two wordings in one year keeps the first.
- **Students.** Source: U.S. Chronic Disease Indicators (`hksd-2xuw`), four YRBS questions, crude prevalence, overall and by sex. Puerto Rico and the United States.
- **Floor.** Death counts and respondent numbers under 10 stay empty. Survey shares that CDC suppresses stay empty.

## 3. Choices for review

1. The headline and the rates use CDC's estimate rather than the reported count. CDC recommends the estimate for the newest months.
2. Rates are crude (not age-adjusted), on the 1 July population of the month's year.
3. Left out:
   - "Drinking and driving": its denominator in the public data is unclear.
   - "Alcohol per person": no Puerto Rico values.
   - Methadone and psychostimulants: under the floor.
4. The Knowledge Area icon is `medication`. It is added to `icon_names` on every Knowledge page and on knowledge.html.

## 4. Refresh

`python substance_use.py --refresh`: four Socrata reads and two Census files, about 3 MB, no key. Then run `python build.py`. The refresh is local (`refresh/sources.json`, unit `substance_use`). The probes `cdc_vsrr_overdose` (every 30 days) and `cdc_cdi` (every 60 days) watch the datasets' update times.

## 5. Next steps (each on the owner's word)

2. Overdose and alcohol-induced deaths by municipio, from the death records (2017 to 2021 pooled, floor 10).
3. Opioid prescribing by municipio (Medicare Part D, 2013 to 2024).
4. Treatment places counted by municipio. The observatory already publishes SAMHSA's National Directories counts (`community_series.json`, `bh_*`). FindTreatment.gov states no license.
5. Chat answers.
