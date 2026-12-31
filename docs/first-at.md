# Where each municipio stands out (first-at.html)

A Knowledge Area page (HANDOFF decision 124, idea 5): for each of the 78 municipios, one measure where it ranks first in Puerto Rico, or its best
place where no first place is left. Inspired by Information is Beautiful's
[Because Every Country Is the Best at Something](https://informationisbeautiful.net/visualizations/because-every-country-is-the-best-at-something/):
the idea only, no artwork, data or text.

    python docs/analysis/first-at-2026-12/rank.py       print each municipio's measure and the coverage
    python docs/analysis/first-at-2026-12/make_page.py          write site/first-at.html and i18n_src/es/first_at.json, then run python i18n.py
    python docs/analysis/first-at-2026-12/make_page.py --check  write nothing; exit 1 if the page is not what the data gives now

The page has no script and no data file of its own. `rank.py` reads the municipio series the map already publishes (`site/data/*_series.json`)
and the land area of `municipios.geojson`; `make_page.py` draws the map as a static SVG and writes the cards.

The page keeps up with the data by itself. Every rebuild of a unit (`.github/workflows/rebuild.yml`) runs `make_page.py` and `i18n.py`
after the new series, and its pull request carries `site/first-at.html`, `i18n_src/es/first_at.json` and `site/i18n/es.firstat.js` with
the data. When a series changes some other way, such as a rebuild run by hand, `tests/test_first_at.py` fails until `make_page.py` is run.

## Rules

1. **Measures of distinction only.** A curated list (`rank.MEASURES`) of measures where ranking first reads as a distinction. Deaths, disease,
   crime, poverty, hazard losses and exposure, vacant homes, toxic releases, violations and shortages are left out, and the test
   `test_no_measure_of_harm` keeps them out. For distances, drive times, rents and a few others the lowest value is first.
2. **For its population.** Counts are divided by the latest population estimate (housing series, `population`), per 1,000 residents; dollar
   totals per resident. Small municipios can lead with a handful of places; that is a true fact about them, and the page says so.
3. **Latest year only.** Each measure uses its latest year, and only if that year has a value for at least 70 of the 78 municipios
   (`MIN_COVER`). A suppressed value could hide the leader, so a measure with many gaps is skipped, not ranked.
4. **Survey estimates.** An ACS measure counts a first place only when the leader's lead over the second is larger than
   sqrt(moe1² + moe2²), the two 90% margins combined. Otherwise, or when the first place of an ACS measure is tied, the measure gives no first place.
5. **Ties.** Equal values share a place; a place shared by more than three municipios (`MAX_TIE`) is left out (58 municipios share 100% of
   schools with a nurse, which is no distinction).
6. **Gains.** Net migration and population growth give a first place only when the leader gained (a smaller loss is not a first place).
7. **One measure each.** A maximum bipartite matching (augmenting paths, the municipios with fewest options first) gives each measure to one
   municipio and as many municipios as possible a first place; among equal options, the measure with the widest relative lead.
8. **The rest.** A municipio first at nothing that is still free gets its best place among the measures no one holds, said as it is
   ("3rd of 78"), skipping places shared by more than three.

## Result (2026-12-07)

37 of 78 municipios are first at something on 179 measures (180 until 2026-12-16); the other 41 hold places 2nd to 11th. More firsts would need more
measures of distinction with full coverage: the industry job counts by NAICS sector (QCEW) are suppressed in about half the municipios and
are skipped, as are `economy.tourism_jobs`, `economy.accommodation_jobs`, `economy.food_service_jobs`, `economy.jobs_naics_31_33`, `economy.jobs_naics_11`, `economy.jobs_naics_23`, `economy.jobs_naics_42`, `economy.jobs_naics_48_49`, `economy.jobs_naics_51`, `economy.jobs_naics_52`, `economy.jobs_naics_54`, `economy.jobs_naics_56`, `economy.jobs_naics_61`, `economy.jobs_naics_62`, `economy.jobs_naics_71`, `economy.jobs_naics_81`, `energy.en_ami_pct`, `providers.prov_dentists`, `providers.prov_other_physicians`, `agriculture.ag_harvested`, `agriculture.ag_sales_crops`, `economy.industry_hhi`, `providers.prov_psychiatrists`, `providers.prov_np_pa`.

The road distance to a library left the list on 2026-12-16. It now uses only the libraries whose place is known (`docs/library-points.md`), so a first place would say where the directories are complete, not where libraries are near. No municipio's card used it.

## Map

A static SVG drawn from `municipios.geojson`: an equirectangular projection at 18.2° N, Douglas-Peucker simplification at 0.6 px, relative
path moves (about 50 KB of paths). Each municipio is coloured by the theme of its measure (six themes from the site's theme variables, so the
map reads in both themes): solid for a first place, pale for a best place. Each shape links to its card.

## Measures

| File | Key | Scaled | First is | Phrase (English) | Year |
|---|---|---|---|---|---|
| `agriculture` | `ag_coffee_farms` | per 1,000 residents | highest | coffee farms for its population | 2022 |
| `agriculture` | `ag_plantain_farms` | per 1,000 residents | highest | plantain farms for its population | 2022 |
| `agriculture` | `ag_banana_farms` | per 1,000 residents | highest | banana farms for its population | 2022 |
| `agriculture` | `ag_fruit_farms` | per 1,000 residents | highest | fruit and coconut farms for its population | 2022 |
| `agriculture` | `ag_vegetable_farms` | per 1,000 residents | highest | vegetable and melon farms for its population | 2022 |
| `agriculture` | `ag_root_farms` | per 1,000 residents | highest | root crop farms for its population | 2022 |
| `agriculture` | `ag_cattle_farms` | per 1,000 residents | highest | cattle farms for its population | 2022 |
| `agriculture` | `ag_dairy_farms` | per 1,000 residents | highest | dairy farms for its population | 2022 |
| `agriculture` | `ag_poultry_farms` | per 1,000 residents | highest | poultry and egg farms for its population | 2022 |
| `agriculture` | `ag_direct_sales` | per 1,000 residents | highest | farms selling straight to the public, for its population | 2022 |
| `agriculture` | `ag_avg_size` | as published | highest | largest average farm | 2022 |
| `agriculture` | `ag_sales` | per resident ($) | highest | farm sales per resident | 2022 |
| `agriculture` | `ag_land` | per 1,000 residents | highest | farmland for its population | 2022 |
| `broadband` | `bb_served_pct` | as published | highest | share of places with 100/20 Mbps broadband | 2026 |
| `broadband` | `bb_fiber_pct` | as published | highest | share of places where fiber is available | 2026 |
| `buildings` | `bld_per_km2` | as published | highest | buildings per km² of land | 2026 |
| `buildings` | `bld_area_med` | as published | highest | largest typical building footprint | 2026 |
| `care` | `hc_within_10km_pct` | as published | highest | share of residents within 10 km of a health center | 2026 |
| `community` | `nrhp_places` | per 1,000 residents | highest | places on the National Register of Historic Places, for its population | 2026 |
| `commuting` | `daytime_change_pct` | as published | highest | daytime population gain from people coming to work | 2020 |
| `conditions` | `street_intersection_density` | as published | highest | street intersections per square mile | 2026 |
| `conditions` | `hosp_drive_min` | as published | lowest | shortest drive to a general hospital | 2026 |
| `credit` | `bank_branches` | per 1,000 residents | highest | bank offices for its population | 2026 |
| `credit` | `bank_deposits` | per resident ($) | highest | bank deposits per resident | 2026 |
| `credit` | `hmda_purchase_loans` | per 1,000 residents | highest | home purchase loans for its population | 2025 |
| `degrees` | `deg_total` | per 1,000 residents | highest | college degrees awarded for its population | 2024 |
| `degrees` | `deg_field_stem` | per 1,000 residents | highest | science and engineering degrees for its population | 2024 |
| `degrees` | `deg_field_health` | per 1,000 residents | highest | health degrees for its population | 2024 |
| `degrees` | `deg_field_arts` | per 1,000 residents | highest | arts and humanities degrees for its population | 2024 |
| `economy` | `qcew_jobs` | per 1,000 residents | highest | jobs for its population | 2025 |
| `economy` | `qcew_estabs` | per 1,000 residents | highest | employers for its population | 2025 |
| `economy` | `qcew_avg_pay` | as published | highest | highest average pay per job | 2025 |
| `economy` | `jobs_naics_44_45` | % of its jobs | highest | share of jobs in retail | 2025 |
| `economy` | `self_employed_pct` | as published | highest | share of workers who are self-employed | 2024 |
| `economy` | `nonprofit_worker_pct` | as published | highest | share of workers at nonprofits | 2024 |
| `economy` | `commute_walk_pct` | as published | highest | share of workers who walk to work | 2024 |
| `economy` | `commute_transit_pct` | as published | highest | share of workers who take public transportation | 2024 |
| `economy` | `work_from_home_pct` | as published | highest | share of workers who work from home | 2024 |
| `economy` | `internet_subscription_pct` | as published | highest | share of homes with an internet subscription | 2024 |
| `economy` | `hh_income_75k_plus_pct` | as published | highest | share of households earning $75,000 or more | 2024 |
| `education` | `he_enroll` | per 1,000 residents | highest | college students for its population | 2024 |
| `education` | `sch_ptr` | as published | lowest | fewest public school students per teacher | 2024 |
| `energy` | `en_batteries` | per 1,000 residents | highest | home and business batteries for its population | 2026 |
| `environment` | `wetland_pct` | as published | highest | share of land in wetlands | 1983 |
| `environment` | `mangrove_km2` | as published | highest | most mangroves | 1983 |
| `essentials` | `ess_pharmacy_km` | as published | lowest | shortest road distance to a pharmacy | 2026 |
| `facility` | `libraries` | per 1,000 residents | highest | public libraries for its population | 2026 |
| `facility` | `fire_stations` | per 1,000 residents | highest | fire and EMS stations for its population | 2026 |
| `gateway` | `air_passengers` | as published | highest | most air passengers | 2025 |
| `gateway` | `ferry_passengers` | as published | highest | most ferry passengers | 2024 |
| `hazard` | `cre_risk0_pct` | as published | highest | share of residents with no risk factors (Community Resilience Estimates) | 2024 |
| `health` | `hc_sites` | per 1,000 residents | highest | health center sites for its population | 2026 |
| `housing` | `pop_change_since_2020_pct` | as published | highest | population growth since 2020 | 2025 |
| `housing` | `owner_occupied_pct` | as published | highest | share of homes lived in by their owners | 2024 |
| `housing` | `median_home_value` | as published | highest | highest median home value | 2024 |
| `housing` | `median_year_built` | as published | highest | newest homes (median year built) | 2024 |
| `housing` | `seasonal_pct` | as published | highest | share of homes for seasonal or vacation use | 2024 |
| `housing` | `apartments_5plus_pct` | as published | highest | share of homes in buildings of 5 or more units | 2024 |
| `housing` | `avg_household_size` | as published | highest | largest households | 2024 |
| `housing` | `median_hh_income` | as published | highest | highest median household income | 2024 |
| `housing` | `bachelors_pct` | as published | highest | share of adults with a bachelor's degree | 2024 |
| `infrastructure` | `power_renewable_mw` | as published | highest | most renewable generating capacity | 2026 |
| `infrastructure` | `power_mw` | as published | highest | most generating capacity | 2026 |
| `jobs_reach` | `jobs_reach_30_pct` | as published | highest | share of Puerto Rico's jobs within 30 minutes by car | 2026 |
| `labor_sex` | `lfpr_women` | as published | highest | share of women in the labor force | 2024 |
| `netmig_age` | `netmig_20_29_pct` | as published | highest | highest net migration, ages 20 to 29 (2010–2020) | 2020 |
| `netmig_age` | `netmig_65_plus_pct` | as published | highest | highest net migration, ages 65 and over (2010–2020) | 2020 |
| `nightlights` | `ntl_radiance` | as published | highest | brightest at night (from space) | 2025 |
| `nonprofit` | `npo_all` | per 1,000 residents | highest | nonprofit organizations for its population | 2026 |
| `nonprofit` | `npo_arts` | per 1,000 residents | highest | arts and culture nonprofits for its population | 2026 |
| `nonprofit` | `npo_environment` | per 1,000 residents | highest | environment and animal nonprofits for its population | 2026 |
| `nonprofit` | `npo_religion` | per 1,000 residents | highest | religious organizations for its population | 2026 |
| `nonprofit` | `npo_mutual` | per 1,000 residents | highest | mutual and membership organizations for its population | 2026 |
| `population` | `acs_under18_pct` | as published | highest | share of people under 18 | 2024 |
| `population` | `acs_age18to24_pct` | as published | highest | share of people aged 18 to 24 | 2024 |
| `population` | `acs_age65plus_pct` | as published | highest | share of people 65 and older | 2024 |
| `population` | `acs_veteran_pct` | as published | highest | share of adults who are veterans | 2024 |
| `population` | `acs_family_households_pct` | as published | highest | share of family households | 2024 |
| `proficiency` | `prof_read_pct` | as published | highest | share of public school students proficient in reading | 2018 |
| `proficiency` | `prof_math_pct` | as published | highest | share of public school students proficient in math | 2018 |
| `providers` | `prov_primary_care` | per 1,000 residents | highest | primary care physicians for its population | 2026 |
| `providers` | `prov_pharmacists` | per 1,000 residents | highest | pharmacists for its population | 2026 |
| `school_conditions` | `crdc_nurse_pct` | as published | highest | share of schools with a nurse | 2021 |
| `slope` | `slope_mean` | as published | highest | steepest land | 2026 |
| `storm_recovery` | `storm_months_back` | as published | lowest | quickest return of night-time light after Hurricane María | 2022 |
| `traffic` | `traffic_max_aadt` | as published | highest | busiest road | 2025 |
| `turnout` | `turnout_pct` | as published | highest | highest election turnout (2024) | 2024 |
| `vegetation` | `veg_ndvi_med` | as published | highest | greenest land in summer (from space) | 2026 |
| `vegetation` | `veg_dense_pct` | as published | highest | share of land with dense vegetation | 2026 |
| `agriculture` | `ag_farms` | per 1,000 residents | highest | farms for its population | 2022 |
| `agriculture` | `ag_small_farms` | per 1,000 residents | highest | small farms (under 10 cuerdas) for its population | 2022 |
| `agriculture` | `ag_large_farms` | per 1,000 residents | highest | large farms (100 cuerdas or more) for its population | 2022 |
| `agriculture` | `ag_pasture` | per 1,000 residents | highest | pasture for its population | 2022 |
| `agriculture` | `ag_sales_per_farm` | as published | highest | highest sales per farm | 2022 |
| `agriculture` | `ag_sales_livestock` | per resident ($) | highest | livestock and poultry sales per resident | 2022 |
| `agriculture` | `ag_farms_60k` | per 1,000 residents | highest | farms selling $60,000 or more, for its population | 2022 |
| `agriculture` | `ag_operator_female` | % of its farms | highest | share of farms run by women | 2022 |
| `agriculture` | `ag_operator_age` | as published | lowest | youngest farmers (average age) | 2022 |
| `bridges` | `bridges` | per 1,000 residents | highest | highway bridges for its population | 2025 |
| `bridges` | `bridges_poor_pct` | as published | lowest | smallest share of bridges in poor condition | 2025 |
| `buildings` | `bld_n` | as published | highest | most buildings | 2026 |
| `buildings` | `bld_per_km2` | as published | lowest | most open land (fewest buildings per km²) | 2026 |
| `care` | `cms_hospitals` | per 1,000 residents | highest | hospitals for its population | 2026 |
| `care` | `cms_nursing_homes` | per 1,000 residents | highest | certified nursing homes for its population | 2026 |
| `care` | `cms_home_health` | per 1,000 residents | highest | home health agencies for its population | 2026 |
| `care` | `cms_hospice` | per 1,000 residents | highest | hospice providers for its population | 2026 |
| `care` | `cms_dialysis` | per 1,000 residents | highest | dialysis centers for its population | 2026 |
| `care` | `hc_drive_min` | as published | lowest | shortest drive to a health center | 2026 |
| `commuting` | `work_elsewhere_pct` | 100 minus the published share | highest | share of workers with a job in their own municipio | 2020 |
| `community` | `bh_all` | per 1,000 residents | highest | mental health and substance use treatment centers for its population | 2024 |
| `credit` | `hmda_loan_amount` | per resident ($) | highest | home loan dollars per resident | 2025 |
| `degrees` | `deg_associate` | per 1,000 residents | highest | associate degrees for its population | 2024 |
| `degrees` | `deg_bachelor` | per 1,000 residents | highest | bachelor's degrees awarded for its population | 2024 |
| `degrees` | `deg_graduate` | per 1,000 residents | highest | master's and doctoral degrees for its population | 2024 |
| `degrees` | `deg_field_business` | per 1,000 residents | highest | business degrees for its population | 2024 |
| `degrees` | `deg_field_education` | per 1,000 residents | highest | education degrees for its population | 2024 |
| `degrees` | `deg_field_social` | per 1,000 residents | highest | social science degrees for its population | 2024 |
| `economy` | `qcew_private_jobs` | per 1,000 residents | highest | private-sector jobs for its population | 2025 |
| `economy` | `qcew_wages` | per resident ($) | highest | wages paid per resident | 2025 |
| `economy` | `jobs_per_employed_resident` | as published | highest | jobs per employed resident | 2024 |
| `economy` | `gini` | as published | lowest | most even incomes (Gini index) | 2024 |
| `education` | `sch_open` | per 1,000 residents | highest | public schools for its population | 2024 |
| `education` | `he_inst` | per 1,000 residents | highest | colleges and universities for its population | 2024 |
| `energy` | `en_battery_mwh` | per 1,000 residents | highest | battery storage for its population | 2026 |
| `environment` | `wetland_km2` | as published | highest | most wetlands | 1983 |
| `essentials` | `ess_supermarket_km` | as published | lowest | shortest road distance to a supermarket | 2026 |
| `essentials` | `ess_grocery_km` | as published | lowest | shortest road distance to a food store | 2026 |
| `essentials` | `ess_bank_km` | as published | lowest | shortest road distance to a bank or cooperativa | 2026 |
| `facility` | `police_stations` | per 1,000 residents | highest | police stations for its population | 2026 |
| `health` | `hc_vans` | as published | highest | most health center mobile vans | 2026 |
| `housing` | `population` | as published | highest | largest population | 2025 |
| `housing` | `population` | as published | lowest | smallest population | 2025 |
| `housing` | `pop_change_since_2010_pct` | as published | highest | population growth since 2010 | 2025 |
| `housing` | `detached_house_pct` | as published | highest | share of single-family detached homes | 2024 |
| `housing` | `median_gross_rent` | as published | lowest | lowest median rent | 2024 |
| `housing` | `median_owner_costs_no_mortgage` | as published | lowest | lowest monthly costs for owners without a mortgage | 2024 |
| `housing` | `median_age` | as published | lowest | youngest population (median age) | 2024 |
| `housing` | `per_capita_income` | as published | highest | highest per capita income | 2024 |
| `housing` | `employment_rate_pct` | as published | highest | highest employment rate | 2024 |
| `infrastructure` | `power_plants` | as published | highest | most power plants | 2026 |
| `jobs_reach` | `jobs_reach_45_pct` | as published | highest | share of Puerto Rico's jobs within 45 minutes by car | 2026 |
| `labor_sex` | `lfpr_women_prime` | as published | highest | share of women aged 25 to 54 in the labor force | 2024 |
| `labor_sex` | `lfpr_men` | as published | highest | share of men in the labor force | 2024 |
| `labor_sex` | `lfpr_gap` | as published | lowest | smallest gap between men and women in the labor force | 2024 |
| `netmig_age` | `netmig_10_19_pct` | as published | highest | highest net migration, ages 10 to 19 (2010–2020) | 2020 |
| `netmig_age` | `netmig_30_44_pct` | as published | highest | highest net migration, ages 30 to 44 (2010–2020) | 2020 |
| `netmig_age` | `netmig_45_64_pct` | as published | highest | highest net migration, ages 45 to 64 (2010–2020) | 2020 |
| `netmig_age` | `netmig_10_plus_pct` | as published | highest | highest net migration, ages 10 and over (2010–2020) | 2020 |
| `nightlights` | `ntl_radiance` | as published | lowest | darkest night sky (from space) | 2025 |
| `nonprofit` | `npo_501c3` | per 1,000 residents | highest | 501(c)(3) charities for its population | 2026 |
| `nonprofit` | `npo_education` | per 1,000 residents | highest | education nonprofits for its population | 2026 |
| `nonprofit` | `npo_health` | per 1,000 residents | highest | health nonprofits for its population | 2026 |
| `nonprofit` | `npo_human` | per 1,000 residents | highest | human services nonprofits for its population | 2026 |
| `nonprofit` | `npo_international` | per 1,000 residents | highest | international affairs nonprofits for its population | 2026 |
| `nonprofit` | `npo_public` | per 1,000 residents | highest | public and community benefit nonprofits for its population | 2026 |
| `population` | `acs_age_under3_pct` | as published | highest | share of children under 3 | 2024 |
| `population` | `acs_age3to4_pct` | as published | highest | share of children aged 3 and 4 | 2024 |
| `population` | `acs_age5to17_pct` | as published | highest | share of people aged 5 to 17 | 2024 |
| `population` | `acs_age25to44_pct` | as published | highest | share of people aged 25 to 44 | 2024 |
| `population` | `acs_age45to64_pct` | as published | highest | share of people aged 45 to 64 | 2024 |
| `population` | `acs_female_pct` | as published | highest | share of women and girls | 2024 |
| `population` | `acs_living_alone_pct` | as published | highest | share of people living on their own | 2024 |
| `population` | `acs_english_lt_very_well_pct` | 100 minus the published share | highest | share of people who speak English very well | 2024 |
| `providers` | `prov_mental_other` | per 1,000 residents | highest | psychologists, counselors and social workers for its population | 2026 |
| `school_conditions` | `crdc_students_counselor` | as published | lowest | fewest students per school counselor | 2021 |
| `school_conditions` | `crdc_absent_pct` | as published | lowest | lowest chronic absence from school | 2021 |
| `slope` | `slope_mean` | as published | lowest | flattest land | 2026 |
| `storm_recovery` | `storm_low_light_pct` | as published | highest | most night-time light kept after Hurricane María | 2022 |
| `traffic` | `traffic_main_km` | per 1,000 residents | highest | main roads for its population | 2025 |
| `traffic` | `traffic_poor_pct` | as published | lowest | smoothest main roads | 2025 |
| `housing` | `median_owner_income` | as published | highest | highest median income of homeowners | 2024 |
| `housing` | `median_renter_income` | as published | highest | highest median income of renters | 2024 |
| `turnout` | `ballots_per_adult_pct` | as published | highest | most ballots cast per adult (2024) | 2024 |
| `care` | `cms_hospitals_er` | per 1,000 residents | highest | hospitals with an emergency room, for its population | 2026 |
| `agriculture` | `ag_land` | as published | highest | most farmland | 2022 |
| `agriculture` | `ag_sales` | as published | highest | highest farm sales | 2022 |
| `population` | `acs_age18to44_pct` | as published | highest | share of people aged 18 to 44 | 2024 |
| `_geo` | `area_km2` | as published | highest | largest land area | 2020 |
| `_geo` | `area_km2` | as published | lowest | smallest land area | 2020 |
