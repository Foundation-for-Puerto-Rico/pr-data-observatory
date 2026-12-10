# 2022 Economic Census by municipio

Added 2026-12-09. Four series for 2022 in `site/data/economy_series.json`, group "Jobs and employers · Economic Census":

| Key | What it is |
|---|---|
| `ecn_establishments` | Establishments (places of business) with paid employees |
| `ecn_receipts` | Their sales, value of shipments or revenue, in dollars |
| `ecn_employees` | Their paid employees in the pay period that includes March 12, 2022 |
| `ecn_payroll` | Their annual payroll, in dollars |

All are the row "Total for all sectors" of each municipio and of Puerto Rico.

## Source

U.S. Census Bureau, 2022 Economic Census of Island Areas, table IA2200BASIC01:
https://data.census.gov/table/ISLANDAREAS2022.IA2200BASIC01. The build reads the Bureau's file
https://www2.census.gov/programs-surveys/economic-census/data/2022/sector00/IA2200BASIC01.zip (no key, no login). The Census API has the same table but needs a key, so it is not used. Public domain (U.S. Government work).

## How the build reads it

`econ_census.py`; `python economy_series.py --ecn` writes the series. It takes NAICS code 00 for the 78 municipios (`0500000US72xxx`) and Puerto Rico (`0400000US72`) and stops if it does not find all 79. Dollar figures are in thousands in the file and are published in dollars.

## Noise, not suppression

The Bureau protects single businesses by adding statistical noise to dollar and employee figures, and flags how much: G under 2%, H 2% to under 5%, J 5% or more. No all-sector figure is withheld. The flags are kept in `economy_series.json`, `extras.ecn_noise`. For sales: 49 of the 79 rows are G, 29 are H and one is J.

## Limits

- Only businesses with paid employees in the sectors the census covers. Farms, government and the self-employed with no employees are not in it.
- Counted where the establishment is. A factory's shipments count in its municipio: Barceloneta ($31.9 billion) and Juncos ($20.7 billion) rank second and fourth in sales for that reason.
- Sales are money taken in, not profit or value added.
- One year. The observatory does not hold the 2017 census, so the series cannot show change.

## Not built yet

The same file has every figure by sector (9,844 municipio rows). Adding sectors, and the 2017 census, are later steps.
