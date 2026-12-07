# Opioid prescribing in Medicare Part D by municipio, 2013-2024 (decision 125, step 3)

Built 2026-12-06 (row `cms-partd-opioid-geo` of the wanted-data list). For every municipio and year: of the Medicare Part D prescriptions that prescribers in the municipio wrote and that were filled, the share that were opioids; the share of those that were long-acting; and the number of opioid prescriptions.
The code is `opioid_prescribing.py`. The tests are `tests/test_opioid_prescribing.py`, `tests/opioid_prescribing.test.js` and a test in `tests/core.test.js`. The file is `site/data/opioid_prescribing_series.json` (3 series, one value a year from 2013 to 2024).
It shows in the Analysis tab of the map (group "Health · Opioid prescribing in Medicare Part D"), the area profiles, and section 6 of the Knowledge Area page Substance use (`site/js/opioid_prescribing.js`, which uses the map helpers of `site/js/health_deaths.js`).
Steps 1 and 2 of the same decision are `docs/substance-use.md` and `docs/substance-deaths.md`.

## 1. Source

CMS, **Medicare Part D Opioid Prescribing Rates by Geography** on data.cms.gov (dataset `94d00f36-73ce-4520-9b3f-83cd3cded25c`), a free public use file read through the data API with no key. US federal government data, in the public domain. The build keeps:

- the **national** rows (CMS's nation: the 50 states, DC and the territories, Puerto Rico among them);
- the **state** row of Puerto Rico (the island's figure, code 72);
- the **county** rows of Puerto Rico (the 78 municipios), all with `Breakout_Type` "Totals" and `Breakout` "Overall". The rural and urban breakouts and the ZIP code rows are not used.

The file holds counts of claims and of prescribers, never a person. CMS's own rules (methodology, May 2023):

- A claim is placed in the county of the **prescriber's** ZIP code in NPPES, not where the patient lives.
- An opioid claim count of **1 to 10** is replaced with no value, and a second count is withheld when the first could be worked out from it. The observatory keeps these as no value, never zero. A published 0 is a real zero.
- The list of opioids comes from the Part D Overutilization Monitoring System of each year and **can change from year to year**.

## 2. Series

| Key | What | CMS column |
|---|---|---|
| `opioid_rx_rate` | Opioid claims divided by all Part D claims, times 100 | `Opioid_Prscrbng_Rate` |
| `opioid_rx_long_acting_pct` | Long-acting opioid claims divided by opioid claims, times 100 | `LA_Opioid_Prscrbng_Rate` |
| `opioid_rx_claims` | Opioid claims (prescriptions filled, originals and refills) | `Tot_Opioid_Clms` |

The figures are CMS's, as published, not recomputed. `notes.island` holds Puerto Rico's figures by year (with all claims and the number of prescribers), and `notes.national` the national rates.

## 3. Results for Puerto Rico

| Year | Opioid rate, PR | Opioid rate, nation | Long-acting, PR | Long-acting, nation | Opioid claims, PR | Municipios with a rate | With a long-acting value |
|---|---|---|---|---|---|---|---|
| 2013 | 2.57% | 5.82% | 1.64% | 12.73% | 624,648 | 77 | 66 |
| 2014 | 2.28% | 5.73% | 1.63% | 12.75% | 620,360 | 77 | 67 |
| 2015 | 1.61% | 5.50% | 2.03% | 13.12% | 451,746 | 77 | 65 |
| 2016 | 1.53% | 5.33% | 2.14% | 12.88% | 421,645 | 78 | 64 |
| 2017 | 1.34% | 5.06% | 2.20% | 12.45% | 367,956 | 78 | 64 |
| 2018 | 1.20% | 4.68% | 2.05% | 11.79% | 336,704 | 78 | 57 |
| 2019 | 0.97% | 4.41% | 2.11% | 11.02% | 277,937 | 77 | 52 |
| 2020 | 0.84% | 4.22% | 2.31% | 10.53% | 239,687 | 77 | 53 |
| 2021 | 0.82% | 4.08% | 2.22% | 9.90% | 236,681 | 77 | 49 |
| 2022 | 0.75% | 3.88% | 2.19% | 9.37% | 222,321 | 77 | 49 |
| 2023 | 0.67% | 3.67% | 1.80% | 8.88% | 200,789 | 78 | 48 |
| 2024 | 0.59% | 3.52% | 1.54% | 8.44% | 183,307 | 78 | 36 |

In 2024 the highest rates are Culebra (2.56%), Hormigueros (1.31%) and Comerío (1.26%); the lowest Patillas (0.18%), Cabo Rojo (0.24%) and Jayuya (0.24%). Culebra has few prescribers, so its rate moves a lot from year to year. Most opioid claims: San Juan (32,818), Bayamón (11,225), Ponce (10,538).

Maricao has no county row for 2013 to 2015 and no published rate for 2019 to 2022 (1 to 10 opioid claims). The drop from 2014 to 2015 (2.28% to 1.61%) falls between two of CMS's yearly opioid lists; the page does not give it a cause.

## 4. Limits stated on the page

Where a prescription is counted (the prescriber's office), who is counted (people with Medicare drug coverage only), what counts as an opioid (CMS's yearly list), and that a prescription says nothing about whether the care was right.

## 5. Rebuilding

`python opioid_prescribing.py --refresh` reads the API into `cache/cms/opioid_prescribing.pr.json` (about 1 MB) and builds; `python opioid_prescribing.py` rebuilds from the cache; `--check` compares the published file with a rebuild and never downloads. Local; refresh unit `opioid_prescribing`. The probe `cms_opioid_prescribing` counts Puerto Rico's yearly state rows, so a new year shows as a change. CMS has published each new year in the same dataset so far; if a new year appears under a new dataset id, `DATASET` in the script changes.
