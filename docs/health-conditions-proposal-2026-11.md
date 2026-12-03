# Health conditions in the observatory: what data exists and how to add it

Proposal, 30 November 2026. Status: **approved by the project lead on 2026-11-30 ("Start step 1"): decision 114. Step 1, the Knowledge Area page Health conditions (`health-conditions.html`, `docs/health-conditions.md`), was merged on 2026-12-01. Step 2, deaths from heart disease and stroke by municipio (`docs/heart-stroke-deaths.md`), was started on the project lead's word on 2026-12-01; it reads eight 3-year windows, not the four listed below, because CDC's catalog holds eight. Step 2 was merged on 2026-12-01. Step 3, deaths by cause by municipio from the death records (`docs/deaths-by-cause.md`), was started on the project lead's word on 2026-12-01, who confirmed the rule of decision (c): counts only, none under 10. Step 3 was merged on 2026-12-01. Step 4, cancer by type for the island (`docs/cancer-by-type.md`), was started on the project lead's word on 2026-12-01. Step 4 was merged on 2026-12-01. Step 5, the chat answers from the new data (`docs/ask.md`, "Health questions"), was started on the project lead's word on 2026-12-01; the glossary terms it lists were added with steps 1 to 4. With it the plan is complete.**

## Short answer

- **Puerto Rico as a whole: yes.** A federal health survey gives the share of adults with each chronic condition, every year from 2011 to 2025, with breakdowns by age, sex, income and education.
- **By municipio: only deaths.** Open data gives death rates from heart disease and stroke for all 78 municipios, and death records let us count deaths by cause for each municipio (2017 to 2022).
- **How many people in a municipio have diabetes, asthma or hypertension: no open source says.** CDC models this for every US county but leaves Puerto Rico out. Rechecked on 2026-11-30: it still does.

## What the observatory has today

The Health domain describes **care**, not **illness**:

- health centers, hospitals, dialysis, nursing homes and other facilities, by municipio
- doctors, dentists, psychiatrists and other providers, by municipio
- shortage areas for primary, dental and mental health care
- distance and drive time to a health center and to a hospital
- residents cut off from hospitals by floods
- Medicare enrollment, disability and health insurance

It has nothing on how many people are sick, with what, or what they die of.

## What is available

Every source below was read today by a script, with no key or account.

### Usable

| Source | What it gives | Level | Years | Notes |
|---|---|---|---|---|
| CDC health survey (BRFSS), prevalence data | Share of adults with diabetes, high blood pressure, high cholesterol, asthma, COPD, heart disease, stroke, kidney disease, arthritis, depression, obesity; also smoking, alcohol, physical activity, self-rated health, access to care | Puerto Rico | 2011–2025 | By age, sex, income and education. Each figure comes with its confidence interval. Public domain. |
| CDC Chronic Disease Indicators | The same survey plus cancer, maternal health (PRAMS) and teenagers (YRBSS), with age-adjusted values for comparing with the states | Puerto Rico | 2015–2023 | 18 topics for Puerto Rico. Public domain. |
| CDC heart disease and stroke death rates | Deaths per 100,000 adults aged 35 and over, age-adjusted, by sex | 78 municipios | 3-year averages, 2018–2020 to 2022–2024 | Smoothed across neighbouring municipios by CDC. Public domain. |
| Registered deaths, Instituto de Estadísticas | One row per death: municipio of residence, age, sex, cause (ICD-10) | Individual records | 2017 to November 2022 | Licence CC BY. We would publish counts only (see "Rules"). Older files go back to 1994. |
| NCI State Cancer Profiles | New cases and deaths per 100,000 by type of cancer and sex | Puerto Rico | Cases 2019–2023, deaths 2020–2024 | No municipio figures. Public domain. |

### Checked and not usable

| Source | Why not |
|---|---|
| CDC PLACES (conditions by county and census tract) | Excludes Puerto Rico. Rechecked today: 0 rows. |
| CMS Medicare Geographic Variation | Puerto Rico appears only as a whole, and only for traditional Medicare, which covers about 1 in 10 beneficiaries here (89% are in Medicare Advantage). No chronic-condition measures. |
| CDC diabetes estimates by county | CDC's pages for them returned "not found" today. Earlier CDC notes say they covered municipios for diagnosed diabetes only. |
| Department of Health Biostatistics service | Its terms bar republishing without written consent (checked in October). |
| Puerto Rico Central Cancer Registry, rates by municipio | The site is copyrighted with terms of use that have not been read in full. Link to it; do not copy. |
| Department of Health survey tables by health region | Published only inside PDF reports. |

### Not checked

HIV and other infections (CDC AtlasPlus), clinical results of health centers (HRSA), kidney failure (USRDS) and births (the Instituto's birth records).

## Headline figures (adults, Puerto Rico)

From the CDC survey, crude prevalence. The range is the 95% confidence interval.

| Condition | Share of adults | Year |
|---|---|---|
| High blood pressure | 46.0% | 2025 |
| High cholesterol | 45.4% | 2025 |
| Obesity | 35.9% (33.2–38.6) | 2025 |
| Fair or poor health (self-rated) | 33.0% (30.3–35.8) | 2025 |
| Arthritis | 26.2% (23.9–28.5) | 2025 |
| Diabetes | 18.1% (16.2–20.0) | 2025 |
| Depression (ever told) | 18.0% (15.9–20.2) | 2025 |
| Asthma (current) | 13.1% (11.5–14.7) | 2025 |
| COPD | 6.5% (5.3–7.7) | 2025 |
| Coronary heart disease | 5.7% (4.5–6.8) | 2025 |
| Kidney disease | 5.3% (4.2–6.4) | 2025 |
| Heart attack (ever) | 4.8% (3.8–5.8) | 2025 |
| Stroke (ever) | 3.5% (2.2–4.7) | 2025 |

Heart disease deaths, 2022–2024: 197.2 per 100,000 adults aged 35 and over in Puerto Rico. Municipios range from 138.8 to 266.3.

Cancer: 342.3 new cases per 100,000 a year (2019–2023) and 98.6 deaths per 100,000 (2020–2024), both below the US rates (453.4 and 143.2).

## Proposed steps

Each step is its own pull request, merged only on the project lead's word.

1. **Knowledge Area page "Health conditions in Puerto Rico" (M). Shows on the site first.**
   - The share of adults with each chronic condition, 2011 to 2025, with its confidence interval.
   - Who is affected: by age, sex, income and education.
   - Puerto Rico beside the median US state.
   - Source: the CDC survey. Island level only, and the page says so.
2. **Heart disease and stroke deaths by municipio (S).**
   - Datasets in Explore, the Analysis tab and the area profiles, under Health.
   - Four 3-year windows, by sex.
   - A map section on the page from step 1.
3. **Deaths by cause by municipio (M).**
   - From the Instituto's death records, 2017–2021 pooled: diabetes, heart disease, cancer, Alzheimer's, kidney disease, chronic lung disease and others.
   - Counts and age-adjusted rates. No figure under 10 deaths is shown.
   - Labelled as 2017–2021; the open file ends in November 2022.
   - Check: the heart disease pattern against CDC's rates from step 2.
4. **Cancer by type (S).**
   - New cases and deaths by type and sex for Puerto Rico, on the page.
   - A link to the cancer registry for municipio figures.
5. **Find it by asking (S).**
   - The chat answers questions such as "how many people have diabetes" from the new data.
   - Glossary terms with sources, in both languages: prevalence, age-adjusted rate, confidence interval, BRFSS.

Effort: S under 1 day, M 2 to 4 days.

## Rules that apply

- **Individual records:** the death file has one row per person. The build reads it and publishes counts only, never below 10, as with other records about people.
- **No modelling of municipio prevalence.** Spreading the island's diabetes rate over municipios by age or income would draw a pattern nobody measured. Decision 107 set this line; this proposal keeps it.
- **Survey figures show their margin.** Every prevalence figure carries its confidence interval.
- **No requests to agencies.** Everything above is already public.

## Decisions for the project lead

- **(a)** Approve the plan as decision 114.
- **(b)** Step 1 as a Knowledge Area page (proposed), or only as datasets.
- **(c)** Step 3: read the death records and publish counts of 10 or more (proposed: yes).
- **(d)** Include depression and other mental health figures at island level (proposed: yes; they are survey shares, not records).

## Sources

- CDC, BRFSS Prevalence Data (2011 to present): https://data.cdc.gov/d/dttw-5yxu
- CDC, U.S. Chronic Disease Indicators: https://data.cdc.gov/d/hksd-2xuw
- CDC, Heart Disease Mortality Data Among US Adults (35+) by State/Territory and County, 2022–2024: https://data.cdc.gov/d/mri7-5jtw
- CDC, Stroke Mortality Data Among US Adults (35+) by State/Territory and County, 2022–2024: https://data.cdc.gov/d/y5ii-knwc
- CDC, PLACES: County Data: https://data.cdc.gov/d/swc5-untb
- Instituto de Estadísticas de Puerto Rico, Defunciones registradas: https://datos.estadisticas.pr/dataset/defunciones-registradas
- NCI, State Cancer Profiles: https://statecancerprofiles.cancer.gov/
- CMS, Medicare Geographic Variation: https://data.cms.gov/
- Registro Central de Cáncer de Puerto Rico: https://rcpr.org/
- CDC, Small area variation in diabetes prevalence in Puerto Rico: https://stacks.cdc.gov/view/cdc/32886
- CDC, diabetes data and statistics FAQs: https://www.cdc.gov/diabetes/php/data-research/data-and-statistics-faqs.html
- Instituto de Estadísticas, BRFSS product page: https://www.estadisticas.pr.gov/en-us/productos/factores-de-riesgo-del-comportamiento-behavioral-risk-factor-surveillance-system-brfss
