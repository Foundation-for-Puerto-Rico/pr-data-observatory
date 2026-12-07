# Places that offer substance use treatment, by municipio (decision 125, step 4)

Built 2026-12-06. Section 7 of the Knowledge Area page Substance use (`site/substance-use.html#treatment`) counts, for each municipio, the places that offer treatment for substance use. It adds no data file: it reads the counts that `community_assets.py` already publishes in `site/data/community_series.json` (series `bh_su` and `bh_both`, documented in `docs/community.md`).
The code is `site/js/treatment_places.js`, which uses the map helpers of `site/js/health_deaths.js`, and the section's static text in `docs/analysis/substance-use-2026-12/make_page.py`. The test is `tests/treatment_places.test.js`.
Steps 1 to 3 of the same decision are `docs/substance-use.md`, `docs/substance-deaths.md` and `docs/opioid-prescribing.md`.

## 1. Source

SAMHSA's **National Directories** of Drug and Alcohol Use and of Mental Health Treatment Facilities, 2025 edition, which list the facilities that answered the 2024 National Substance Use and Mental Health Services Survey (N-SUMHSS) and agreed to be listed. Public domain (SAMHSA's Public Domain Notice). `community_assets.py` reads the two Excel files in memory and keeps, for each Puerto Rico row, only the city, the type-of-care codes and a one-way key that joins the two directories. No name, address, telephone or point is kept or published.

## 2. What is counted

| On the page | Series | What |
|---|---|---|
| All places that offer substance use treatment | `bh_su` + `bh_both` | A facility in the drug and alcohol directory, or in the mental health directory with substance use treatment in its type of care. A facility listed in both directories counts once. |
| Substance use treatment only | `bh_su` | Substance use treatment and not mental health treatment |
| Substance use and mental health treatment | `bh_both` | Both |

Each facility is counted in the municipio of the city in its listing. The facilities that offer mental health treatment only (`bh_mh`) are not part of this section; they stay in the Analysis tab.

The map has five classes of counts: no places (a neutral fill, not the first step of the colour ramp), 1, 2, 3 to 4, 5 or more. The page's paragraph gives the residents of the municipios with no place, from the 1 July population in `site/data/housing_series.json` (computed when the page is written).

## 3. Results (2025 directories, 2024 survey)

- 70 places offer substance use treatment: 28 substance use only and 42 also mental health.
- They are in 29 of the 78 municipios. The other 49 have none, and about 40% of residents (1,276,000 people in 2025) live in those 49.
- Most places: San Juan 11, Bayamón 7, Mayagüez 6, Caguas 5, Ponce 5.
- By class: 49 municipios with none, 14 with one, 8 with two, 2 with three or four, 5 with five or more.

## 4. Limits

- The directories hold only the facilities that answered the survey and agreed to be listed. Most doctors who treat substance use in their own offices, such as those who prescribe buprenorphine, are not in them.
- A place is counted where it is, not where the people it treats live, and the count says nothing about how many people a place can take.
- The directories describe the year of the survey. A place that opened or closed later is not counted.

## 5. Sources not used

- **FindTreatment.gov** (SAMHSA's live locator) would give current services, such as medication for opioid use disorder, detoxification and 24-hour care. Its export answered for Puerto Rico without a key on 2026-12-06. But the API guide states no license and speaks to approved users, and the locator's page loads a CAPTCHA for its downloads. The observatory does not read it (wanted row `samhsa-locator`, blocked).
- On 2026-12-06 SAMHSA's National Directories page answered 403 to scripts. So a newer edition cannot be read by `community_assets.py --refresh samhsa`, and the published 2025 counts stay until a script can read the page again.
