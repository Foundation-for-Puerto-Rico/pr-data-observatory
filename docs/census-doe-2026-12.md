# Establishments, building permits and energy burden

Three datasets by municipio, added on 2026-12-30. Each has its own builder, file and source. `muni_series.py` holds what the three builders share.

| Dataset | Years | Builder | File | Source |
|---|---|---|---|---|
| Establishments with employees, and with fewer than 5 | 2003-2023 | `cbp.py` | `cbp_series.json` | Census Bureau, County Business Patterns (CBP) |
| New homes in building permits, and their value | 2022-2025 | `building_permits.py` | `permits_series.json` | Census Bureau, Building Permits Survey (BPS) |
| Share of income spent on home energy, and its cost | 2018-2022 survey, in 2022 dollars | `energy_burden.py` | `energy_burden_series.json` | US Department of Energy (DOE), LEAD Tool |

Every builder keeps its downloads in `cache/`. `--refresh` downloads them again. `--check` rebuilds in memory and fails if the published file would change. No source asks for a key.

## Figures to check a rebuild against

| Series | Puerto Rico | San Juan |
|---|---|---|
| Establishments, 2023 | 50,332 | 12,333 |
| Establishments, 2003 | 45,890 | 12,137 |
| Fewer than 5 employees, 2023 | 27,828 (55.3%) | 6,932 (56.2%) |
| New homes in permits reported, 2025 | 3,407 | 92 |
| Their value, 2025 | $532,947,994 | $45,831,372 |
| Energy burden | 4.37% | 3.61% |
| Home energy cost a year | $1,639 | $1,712 |

## Establishments (County Business Patterns)

**Years.** The series starts in 2003, the first year with NAICS industries: the files of 1998 to 2002 use the older SIC system. The file is `cbp<yy>prc.zip` up to 2007 and `cbp<yy>pr_ia_co.zip` since 2008. The columns the build reads are the same in all of them (in capitals in 2006). Only one changes name: `n1_4` became `n<5` in 2017.

**Code 999.** The Bureau gives this code to establishments with no fixed place or an unknown municipio. It is not a municipio. Those establishments (8 in 2003, 102 in 2023) are in Puerto Rico's figure and in no municipio.

**What is left out.** The Bureau adds noise to employees and payroll, and it withheld some of them up to 2014, so they are not published. Establishments by sector are not published either. The Bureau's page on methods says that it is no longer current, because a Commerce Department order prohibits adding noise. Read it again before adding 2024.

**Other counts of establishments.** Three sources count them, each with its own rules. They are never added or joined.

- QCEW (`economy.qcew_estabs`): establishments that report to unemployment insurance, government included.
- Economic Census (`economy.ecn_establishments`): the years that end in 2 and 7.
- County Business Patterns: every year, with the size of the establishment. It leaves out the self-employed with no employees, farms and most government offices.

## Building permits (Building Permits Survey)

**The files.** The regular county files have no rows for Puerto Rico. The Island Areas files have the 78 municipios. The Bureau said in 2024 that its 2022 figures were the first for Puerto Rico since 2016.

**What a zero means.** The Bureau's documentation does not say. Each row gives the figures with the Bureau's estimates for offices that did not answer, and the reported figures alone. The two are equal in every row of Puerto Rico, so nothing was estimated. The Bureau's master file has a column for the number of months reported, and it is blank for Puerto Rico. So a zero can be "no permits" or "no report". The map has no mark for a doubtful value (only for blanks, wide margins of error and counts from 1 to 9), so it shades a zero like any other. The warning is in the short description of each figure and in the definition that opens from its name in the pop-up, and the labels say "reported to the survey". The zeros are Cataño in 2022 and 2024, and Maricao in 2024 and 2025. The build stops if the Bureau starts to estimate for Puerto Rico.

## Energy burden (LEAD)

**The formula.** DOE's methodology says: "Energy burden is defined as the average annual housing energy costs divided by the average annual household income." Its data dictionary gives, for each amount, a sum over homes (`HINCP*UNITS`) and the homes with a value for it (`HINCP UNITS`: "Sum of UNITS without null value for HINCP"). So each average uses its own homes:

    burden = (ELEP*UNITS / ELEP UNITS + GASP*UNITS / GASP UNITS + FULP*UNITS / FULP UNITS) / (HINCP*UNITS / HINCP UNITS)

ELEP is electricity, GASP is gas, FULP is other fuels and HINCP is household income. The result is 4.37% for Puerto Rico and 3.61% for San Juan. Dividing the sums directly gives 4.34% and 3.55%, because some homes have no value for one of the amounts. That is not DOE's definition.

**How to read it.** These are estimates from a model of the American Community Survey, scaled to what utilities reported for 2022. Every text gives the period as "2018-2022 survey, in 2022 dollars": DOE's methodology says that the Census factors put all estimates "in the most recent data year". They have no margins of error. A municipio with an average income under $1,000 a year would be blank. None is.

**What is left out.** Census tracts, and the burden by income group. Both are in DOE's files.

## Next year's data

`refresh/sources.json` checks the two yearly sources. A new year needs a small edit first: `LAST` in `cbp.py`, or `YEARS` in `building_permits.py`. DOE's file is finished: a later update has another address.
