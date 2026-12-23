# Economic Census by municipio, 2017 and 2022

Added 2026-12-09 (2022, all sectors). On 2026-12-14 the 2017 census and the 18 sectors were added.

## What is published

**All sectors together**, 2017 and 2022, in `site/data/economy_series.json`, group "Jobs and employers · Economic Census":

| Key | What it is |
|---|---|
| `ecn_establishments` | Establishments (places of business) with paid employees |
| `ecn_receipts` | Their sales, value of shipments or revenue, in dollars of the census year |
| `ecn_employees` | Their paid employees in the pay period that includes March 12 of the census year |
| `ecn_payroll` | Their annual payroll, in dollars of the census year |

All are the row "Total for all sectors" of each municipio and of Puerto Rico.

**Each sector**, 2017 and 2022, in `site/data/econ_census_series.json`, group "Jobs and employers · Economic Census by sector": 72 series, four for each of the 18 sectors.

| Key | What it is |
|---|---|
| `ecn_estab_<sector>` | Establishments with paid employees in the sector |
| `ecn_emp_<sector>` | Their paid employees in the pay period that includes March 12 |
| `ecn_sales_<sector>` | Their sales, value of shipments or revenue, in dollars of the census year |
| `ecn_pay_<sector>` | Their annual payroll (wages, salaries, bonuses and paid leave before deductions), in dollars of the census year |

`<sector>` is the NAICS sector code, with an underscore where the code has a dash: `23`, `31_33`, `44_45`, `48_49`, `72`.

## Source

U.S. Census Bureau, Economic Census of Island Areas, "Geographic Area Statistics: Summary Statistics for Puerto Rico":

- 2022, table IA2200BASIC01: https://data.census.gov/table/ISLANDAREAS2022.IA2200BASIC01, file https://www2.census.gov/programs-surveys/economic-census/data/2022/sector00/IA2200BASIC01.zip
- 2017, table IA1700BASIC01: https://data.census.gov/table/ISLANDAREAS2017.IA1700BASIC01, file https://www2.census.gov/programs-surveys/economic-census/data/2017/sector00/IA1700BASIC01.zip

The Bureau's pages for the two censuses of Puerto Rico: https://www.census.gov/data/tables/2022/econ/economic-census/puerto-rico.html and https://www.census.gov/data/tables/2017/econ/economic-census/puerto-rico.html (both answered on 2026-12-14; the page the 2022 record named before that date no longer exists and was replaced).

The files need no key and no login. The Census API has the same tables but needs a key, so it is not used. Public domain (U.S. Government work).

## How the build reads it

`econ_census.py`. `python economy_series.py --ecn` writes the four all-sector series; `python econ_census.py` writes the sector file (`--check` compares it with the cache). The build takes NAICS code 00 and the 18 sector codes for the 78 municipios (`0500000US72xxx`) and Puerto Rico (`0400000US72`). It stops when a year does not have all 79 all-sector rows, when a sector has no row for Puerto Rico, when a sector's title is not the one expected, or when the municipios of a sector have more establishments than Puerto Rico. Dollar figures are in thousands in the files and are published in dollars.

## A cell with no value is not zero

There are two reasons a municipio has no value. The map, the profile and the comparison say "No figure published by the Census Bureau" and never show 0.

1. **No row.** The Bureau publishes a row for a sector in a municipio only where it has a figure to publish. The table below counts the municipios with a row.
2. **2017, flag S.** In 2017 some rows carry the flag S in place of sales and payroll: "Estimate does not meet publication standards because of high sampling variability, poor response quality, or other concerns about the estimate quality" (the table's notes on data.census.gov). In those rows the number of employees is replaced by a letter for a range (a: 0 to 19, b: 20 to 99, c: 100 to 249, e: 250 to 499, f: 500 to 999, g: 1,000 to 2,499, h: 2,500 to 4,999, i: 5,000 to 9,999). The observatory leaves these cells empty. It does not turn a range into a number. The count of establishments is always given. For all sectors together this affects Juncos and Maricao in 2017. The 2022 table has no such flag.

Puerto Rico's value is the Bureau's own figure, not a sum of the municipios, so it also counts the businesses of the municipios with no published figure.

Municipios (of 78) with a published figure:

| NAICS | Sector | Establishments 2017 | Establishments 2022 | Sales 2017 | Sales 2022 |
|---|---|---|---|---|---|
| 21 | Mining and quarrying | 2 | 3 | 1 | 3 |
| 22 | Utilities | 1 | 5 | 1 | 5 |
| 23 | Construction | 72 | 74 | 70 | 74 |
| 31-33 | Manufacturing | 73 | 73 | 59 | 73 |
| 42 | Wholesale trade | 61 | 62 | 56 | 62 |
| 44-45 | Retail trade | 78 | 78 | 78 | 78 |
| 48-49 | Transportation and warehousing | 60 | 66 | 55 | 66 |
| 51 | Information | 41 | 42 | 35 | 42 |
| 52 | Finance and insurance | 65 | 63 | 63 | 63 |
| 53 | Real estate and rental and leasing | 63 | 68 | 58 | 68 |
| 54 | Professional, scientific and technical services | 71 | 73 | 70 | 73 |
| 55 | Management of companies | 7 | 7 | 5 | 7 |
| 56 | Administrative, support and waste services | 61 | 68 | 59 | 68 |
| 61 | Educational services | 30 | 32 | 27 | 32 |
| 62 | Health care and social assistance | 77 | 77 | 77 | 77 |
| 71 | Arts, entertainment and recreation | 36 | 38 | 33 | 38 |
| 72 | Accommodation and food services | 78 | 78 | 78 | 78 |
| 81 | Other services (except public administration) | 72 | 74 | 72 | 74 |

Mining, utilities and management of companies have a figure in fewer than 10 municipios. Their maps are mostly empty; Puerto Rico's figure is the useful one.

## Noise

The Bureau protects single businesses by adding statistical noise to dollar and employee figures, and flags how much: G low, H medium, J high noise infusion, in the words of the tables' notes. The flags of the all-sector figures are kept in `economy_series.json`, `extras.ecn_noise`, by year. For the sectors, `econ_census_series.json`, `notes.high_noise` lists the municipios whose figure carries the high flag (J), by series and year; every other published dollar and employee figure carries G or H. The count of establishments carries no noise.

## Limits

- Only businesses with paid employees. Farms, government and the self-employed with no employees are not in it.
- Counted where the establishment is. A factory's shipments count in its municipio: Barceloneta ($31.9 billion in 2022) and Juncos ($20.7 billion) rank second and fourth in sales for that reason.
- Sales are money taken in, not profit or value added.
- Two census years, five years apart. They are separate counts, each on the industry classification of its year (NAICS 2017, NAICS 2022); the 18 sectors have the same codes and titles in both. A change can come from a business that opened, closed, moved or was classified differently, as well as from growth. Utilities show it: 350 employees in 2017 and 3,740 in 2022 for Puerto Rico.
- The year 2017 includes the months after Hurricanes Irma and María (September 2017).
- Dollars are those of each census year, not adjusted for inflation.

## Subsectors (three digits)

Added 2026-12-22. `site/data/econ_census_industries.json`, built by `econ_census_industries.py` from the same two files. It is a table for download (Data page), not map series: there are 89 subsector codes, and a municipio has a row for 27 of them on average.

For each municipio and Puerto Rico, and each census year, `rows[geoid][year]` lists the subsectors with a published row. Each is a list in the order of `columns`: the code, establishments, employees, sales, payroll, and the figures of the row that carry the high noise flag (J). `industries` gives each code's sector, its title in each year, and the years it is in.

| | 2017 | 2022 |
|---|---|---|
| Subsector codes | 81 | 76 |
| Rows of municipios | 2,016 | 2,111 |
| Rows with a figure held back (flag S) | 177 | 0 |

How to read it:

- **A subsector that is not listed has no published row. It is not zero.**
- **A null is a figure the Bureau held back** (2017, flag S). The count of establishments is still given.
- **21 codes are in only one year** (`notes.only_one_year`). NAICS 2022 renumbered subsectors of retail trade (442 to 454 became 449 to 459) and information (511 and 515 became 513 and 516). They are not industries that appeared or disappeared. A retail code that is in both years may also cover a somewhat different set of stores in each; compare retail at the sector level (44-45).
- Puerto Rico's row is the Bureau's own figure, not a sum of the municipios.
- The build stops when the subsectors of a sector have more establishments in a municipio than the sector itself.

## Not built yet

- The industries below the subsector (four and five digits of NAICS). The files hold them: 2,820 and 3,087 rows of municipios in 2017, 3,194 and 3,480 in 2022.
- A view of the subsectors on the profile or the map.

## Tests

`tests/test_econ_census.py`: the reader against the two files when they are in the cache (values checked against the tables, flag S left empty, no row left empty), and the published files (no zero stands for a missing figure, Puerto Rico is never less than the municipios shown, both years present).
