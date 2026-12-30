# Establishments, building permits, energy burden and Veterans Affairs spending

Four datasets by municipio, added on 2026-12-30. Each has its own builder, file and source. `muni_series.py` holds what the four builders share.

| Dataset | Years | Builder | File | Source |
|---|---|---|---|---|
| Establishments with employees, and with fewer than 5 | 2008-2023 | `cbp.py` | `cbp_series.json` | Census Bureau, County Business Patterns (CBP) |
| New homes in building permits, and their value | 2022-2025 | `building_permits.py` | `permits_series.json` | Census Bureau, Building Permits Survey (BPS) |
| Share of income spent on home energy, and its cost | 2022 | `energy_burden.py` | `energy_burden_series.json` | US Department of Energy (DOE), LEAD Tool |
| Veterans Affairs spending: total and three categories | fiscal years 2008-2025 | `va_gdx.py` | `va_gdx_series.json` | US Department of Veterans Affairs (VA), GDX report |

Every builder keeps its downloads in `cache/`. `--refresh` downloads them again. `--check` rebuilds in memory and fails if the published file would change. No source asks for a key.

## Figures to check a rebuild against

| Series | Puerto Rico | San Juan |
|---|---|---|
| Establishments, 2023 | 50,332 | 12,333 |
| Fewer than 5 employees, 2023 | 27,828 (55.3%) | 6,932 (56.2%) |
| New homes in permits reported, 2025 | 3,407 | 92 |
| Their value, 2025 | $532,947,994 | $45,831,372 |
| Energy burden, 2022 | 4.37% | 3.61% |
| Home energy cost a year, 2022 | $1,639 | $1,712 |
| VA spending, fiscal year 2025 | $2,691.4 million | $281.1 million |

## Establishments (County Business Patterns)

**Years.** The Bureau's files for Puerto Rico and the Island Areas (`cbp<yy>pr_ia_co.zip`) have the same columns from 2008. Only one changes name: `n1_4` became `n<5` in 2017.

**Code 999.** The Bureau gives this code to establishments with no fixed place or an unknown municipio. It is not a municipio. Those establishments (19 in 2008, 102 in 2023) are in Puerto Rico's figure and in no municipio.

**What is left out.** The Bureau adds noise to employees and payroll, and it withheld some of them up to 2014, so they are not published. Establishments by sector are not published either. The Bureau's page on methods says that it is no longer current, because a Commerce Department order prohibits adding noise. Read it again before adding 2024.

**Other counts of establishments.** Three sources count them, each with its own rules. They are never added or joined.

- QCEW (`economy.qcew_estabs`): establishments that report to unemployment insurance, government included.
- Economic Census (`economy.ecn_establishments`): the years that end in 2 and 7.
- County Business Patterns: every year, with the size of the establishment. It leaves out the self-employed with no employees, farms and most government offices.

## Building permits (Building Permits Survey)

**The files.** The regular county files have no rows for Puerto Rico. The Island Areas files have the 78 municipios. The Bureau said in 2024 that its 2022 figures were the first for Puerto Rico since 2016.

**What a zero means.** The Bureau's documentation does not say. Each row gives the figures with the Bureau's estimates for offices that did not answer, and the reported figures alone. The two are equal in every row of Puerto Rico, so nothing was estimated. The Bureau's master file has a column for the number of months reported, and it is blank for Puerto Rico. So a zero can be "no permits" or "no report", and the labels say "reported to the survey". The zeros are Cataño in 2022 and 2024, and Maricao in 2024 and 2025. The build stops if the Bureau starts to estimate for Puerto Rico.

## Energy burden (LEAD)

**The formula.** DOE's methodology says: "Energy burden is defined as the average annual housing energy costs divided by the average annual household income." Its data dictionary gives, for each amount, a sum over homes (`HINCP*UNITS`) and the homes with a value for it (`HINCP UNITS`: "Sum of UNITS without null value for HINCP"). So each average uses its own homes:

    burden = (ELEP*UNITS / ELEP UNITS + GASP*UNITS / GASP UNITS + FULP*UNITS / FULP UNITS) / (HINCP*UNITS / HINCP UNITS)

ELEP is electricity, GASP is gas, FULP is other fuels and HINCP is household income. The result is 4.37% for Puerto Rico and 3.61% for San Juan. Dividing the sums directly gives 4.34% and 3.55%, because some homes have no value for one of the amounts. That is not DOE's definition.

**How to read it.** These are estimates from a model of the American Community Survey of 2018-2022, scaled to what utilities reported for 2022. They have no margins of error. A municipio with an average income under $1,000 a year would be blank. None is.

**What is left out.** Census tracts, and the burden by income group. Both are in DOE's files.

## Veterans Affairs spending (GDX)

**Two series for each figure.** VA changed its categories in fiscal year 2024, so each figure has a series for 2008-2023 and another since 2024. They are never joined.

- Compensation and pensions no longer has payments to survivors and burial benefits.
- Education no longer has adapted homes and cars.
- The total no longer has general operating expenses, and it adds memorial benefits.

Fiscal years 2006 and 2007 are left out: until then education also had the loan guaranty program.

**Units.** VA gives thousands of dollars up to fiscal year 2023 and dollars since. The file has dollars.

**Direct and indirect.** They are not published apart. In 2024 the loan guaranty program is direct and adapted homes are indirect. In 2025 it is the other way around.

**Place.** Medical care is placed where the patient lives. Construction, research and operating expenses are placed where VA has its facilities (in fiscal year 2025, half of the construction money is in Morovis and half in San Juan). Most operating expenses are in San Juan from 2010 to 2021, and in Guaynabo in 2008, 2022 and 2023, so the total is not what residents receive.

**Sums.** Puerto Rico is the sum of the 78 municipios. In fiscal year 2009 VA's own total for the territory is 0.5% higher ($1,093.3 million against $1,087.7 million).

**Never add it to USAspending.** `economy.fed_prog_va_compensation` is VA's disability compensation (listing 64.109) as USAspending reports it. The same money is in this report's compensation and pensions. In fiscal year 2025, USAspending has $1,348.5 million for Puerto Rico and this report has $1,397.6 million for all compensation and pensions.

**Review.** Federal money: the contract has an open Compliance review. The Spanish of its dictionary entries and source card is held until it closes, as for the other federal figures.

## Next year's data

`refresh/sources.json` checks the three yearly sources. A new year needs a small edit first: `LAST` in `cbp.py`, `YEARS` in `building_permits.py`, or `NEW` and `NEW_COLS` in `va_gdx.py`. DOE's file is finished: a later update has another address.
