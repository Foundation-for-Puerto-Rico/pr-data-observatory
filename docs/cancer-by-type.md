# Cancer by type (decision 114, step 4)

Built 2026-12-01 (row `nci-state-cancer-profiles` of the wanted-data list). New cases and deaths for 20 types of cancer in Puerto Rico, by sex, beside the United States.
The code is `cancer_types.py`, the tests are `tests/test_cancer_types.py` and `tests/health_cancer.test.js`, the file is `site/data/cancer_types.json`, and it shows in section 6 of the Knowledge Area page Health conditions (`site/js/health_cancer.js`).
The plan it belongs to is `docs/health-conditions-proposal-2026-11.md`.

**Puerto Rico as a whole only.** The source has no figures by municipio. The Puerto Rico Central Cancer Registry publishes some; the page links to it and copies nothing.
**Nothing is estimated here**: every figure is the source's.

## 1. Results

Rates per 100,000 a year, age-adjusted. New cases 2019-2023; deaths 2020-2024. A type of one sex is given for that sex.

| Type | New cases, Puerto Rico | United States | Cases a year | Trend | Deaths, Puerto Rico | United States | Deaths a year |
|---|---|---|---|---|---|---|---|
| All cancers | 342.3 | 453.4 | 16,277 | stable | 98.6 | 143.2 | 5,364 |
| Prostate (men) | 140.4 | 119.9 | 3,312 | stable | 18.3 | 18.9 | 474 |
| Breast (women) | 98.7 | 133.0 | 2,452 | stable | 15.0 | 18.9 | 426 |
| Colon and rectum | 36.4 | 36.9 | 1,738 | falling | 12.3 | 12.7 | 646 |
| Lung and bronchus | 14.4 | 51.8 | 773 | falling | 10.3 | 30.2 | 582 |
| Uterus | 32.3 | 28.2 | 781 | stable | 5.3 | 5.4 | 150 |
| Thyroid | 21.5 | 13.0 | 766 | falling | 0.4 | 0.5 | 23 |
| Non-Hodgkin lymphoma | 13.2 | 18.5 | 623 | stable | 3.1 | 4.8 | 169 |
| Bladder | 9.6 | 18.7 | 521 | falling | 2.1 | 4.1 | 128 |
| Kidney and renal pelvis | 9.3 | 17.9 | 428 | stable | 1.7 | 3.4 | 91 |
| Mouth and throat | 8.5 | 12.3 | 411 | falling | 2.2 | 2.7 | 120 |
| Liver and bile duct | 7.9 | 8.7 | 423 | stable | 6.6 | 6.6 | 369 |
| Pancreas | 8.3 | 13.9 | 433 | stable | 6.8 | 11.3 | 373 |
| Stomach | 6.3 | 6.6 | 325 | falling | 2.8 | 2.7 | 157 |
| Leukemia | 9.6 | 14.5 | 425 | stable | 4.0 | 5.7 | 209 |
| Cervix | 10.9 | 7.5 | 199 | falling | 2.2 | 2.1 | 49 |
| Ovary | 8.0 | 10.1 | 182 | stable | 3.8 | 5.7 | 103 |
| Brain and nervous system | 3.8 | 6.2 | 157 | falling | 2.4 | 4.4 | 122 |
| Melanoma of the skin | 3.3 | 23.8 | 152 | stable | 0.6 | 2.0 | 29 |
| Esophagus | 2.7 | 4.6 | 143 | falling | 1.7 | 3.7 | 94 |

All cancers, men: 379.5 new cases (490.4 in the United States); women: 316.4 (428.9).

Puerto Rico's rate of new cases is below the United States' for all cancers together. The types whose rate in Puerto Rico is above the United States', beyond the two confidence intervals: Prostate, Uterus, Thyroid, Cervix.

## 2. Source

State Cancer Profiles (statecancerprofiles.cancer.gov), of the National Cancer Institute and CDC.

- **New cases** come from the Puerto Rico Central Cancer Registry, through CDC's National Program of Cancer Registries (2025 submission).
- **Deaths** come from the National Vital Statistics System.
- **Rates** are five-year averages, age-adjusted to the 2000 US standard population, with a 95% confidence interval.
- **Trend** is the source's own: rising, falling or stable by whether the confidence interval of its average annual percent change is above, below or across zero.
- **The United States figures do not include Puerto Rico.**
- **Suppression**: the source shows no rate or count from fewer than 16 cases or deaths in the period.

**Terms.** A US Government work. The site's data use restrictions allow statistical reporting and analysis only and bar any attempt to identify a person. The file holds island totals by type and sex, nothing finer.

## 3. What the build does

`--refresh` asks the site for its CSV table of Puerto Rico for each type, sex and measure: about 125 small requests, half a second apart. Each table holds one row for Puerto Rico and one for the United States. The build keeps the rate, its interval, the average count a year and the trend. It stops if a table is missing, if the site answers with its form (which it does for a query it cannot serve), or if the tables are not all of one period.

The site stopped serving the query by state for Puerto Rico between 2026-11-30 and 2026-12-01 and returns its form for it. The build uses the query by county for Puerto Rico, which returns the island's row.

Left out: childhood cancers and breast cancer in situ, which the site tabulates apart.

## 4. Reading notes

- **A case is counted when it is found.** Types that are screened for, such as prostate, breast, colon and thyroid, show more cases where more people are tested.
- **Cases and deaths are different periods** (2019-2023 and 2020-2024) and different people: do not divide one by the other.
- **Compare with the interval in mind.** A difference smaller than the two intervals may be chance.
- **Not the same as section 5.** Section 5 counts 25,824 cancer deaths in 2017-2021 from the Registro Demográfico's file; this source gives 5,364 a year for 2020-2024. The years, the population estimates and the age groups differ.

## 5. Rebuilding

`python cancer_types.py --refresh` reads the tables into `cache/cancer/` and builds; `python cancer_types.py` rebuilds from the cache; `--check` compares the published file with a rebuild. Local; refresh unit `cancer_types`, source `nci_scp` (the probe reads the five-year period named in Puerto Rico's incidence table). When a new period arrives: rebuild, read section 6 of the page, and update the table above and the figures in `tests/test_cancer_types.py`.
