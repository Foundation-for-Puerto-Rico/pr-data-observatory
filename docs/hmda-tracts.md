# Home loans by census tract (2026-12-18, decision 136, item H8)

`hmda_tracts.py` writes `hmda_tracts.geojson`, the map layer `tractloans` (`lyTractLoans`), in the Housing group after the home value, rent and age of homes, in the 2D map and the 3D view. It is off by default. A menu under the layer picks what shades the 939 census tracts with land.

No download of its own: it reads the Home Mortgage Disclosure Act (HMDA) rows that `credit.py` already keeps in its cache (`cache/credit/hmda<year>.csv` and the rows with a Puerto Rico municipio and no state, `hmda<year>_no_state.csv`; `docs/credit.md`). The outlines and the households are those of `tract_layers.geojson` (ACS 2020-2024).

## The four measures

All four count 2022, 2023, 2024 and 2025 together.

| Measure | Field | Puerto Rico, 2022-2025 | Tracts with a value |
|---|---|---|---|
| Home loans made a year per 1,000 households | `ln` (count `n`) | 10.9 | 864 |
| Loans to buy a home a year per 1,000 households | `pu` (count `np`) | 9.4 | 852 |
| Average amount of a home loan made (to $1,000) | `am` | $179,000 | 865 |
| Decided applications denied (%) | `dn` | 20.3% | 896 |

Lenders made 56,760 home loans in Puerto Rico in 2022-2025 (the sum of `credit_series.json`'s Puerto Rico loans made for those years). 56,532 are in a tract on the map; 96 name a tract that is only water and 132 name no tract. They are counted in the notes, not on the map.

## Rules

- **Nothing under 10.** HMDA rows describe single borrowers (income, age, race, sex). Decision 107 publishes counts and sums only, with a floor of 10, and the decision log's H8 says "nothing under 10". A tract with fewer than 10 loans made over the four years has no count, rate or average amount (74 tracts); `np` and `pu` need 10 home purchase loans; a denial share needs 10 decided applications (43 tracts have none). Until this layer, `credit.py` published HMDA by municipio only; the decision log's H8 reverses that choice for tracts with this floor.
- **Why 2022-2025 and not 2018-2025.** The decision log names the years 2018-2025. The rows of 2018-2021 carry 2010 census tracts: about one loan in six of those years names a tract that is not a 2020 tract (16.1% in 2018), and the others would be counted in a tract whose outline may have changed. From 2022 the rows carry 2020 tracts (99.4% or more match an outline). Four years on one set of tracts is what the map can draw without moving loans between tracts by guesswork.
- **Loans bought from another lender** (HMDA action 6) are left out, as in `credit.py`. A decided application is one made (1), approved and not taken (2) or denied (3).
- **Rates** divide the loans by four years and by the tract's households (ACS 2020-2024). A tract with no households has no rate.

## What the layer does not say

- **Small lenders** below HMDA's reporting thresholds, and most cooperativas, are missing, so the counts are less than all home lending.
- **Loan amounts** are the midpoint of each loan's $10,000 band in the public file; dollars of each year.
- **A denial share does not say why.** Income, debts, credit and the home all count.
- **Households are survey estimates** with a margin of error: a small tract's rate can move a lot.

## Classes

Five classes for each measure, cut near the fifths of the tracts with a value and rounded: loans made 5, 8, 11, 16 a year per 1,000 households; home purchase loans 4.5, 7, 10, 14; average amount $110,000, $125,000, $140,000, $180,000; denied 15%, 19%, 23%, 27%.

## How it is built

`python hmda_tracts.py` builds the file; `--check` rebuilds in memory and fails if the published file would change (it needs the HMDA cache: `python credit.py --refresh`). The build stops when the cache holds fewer than four years or a year lacks its no-state rows, or when the tract layer has fewer than 900 tracts. `tests/test_hmda_tracts.py` checks the published file without the cache (the floor, the rates, the notes, the sum against `credit_series.json`, the map's measures) and the rules on made-up rows; the rebuild test skips without the cache.

## Refresh

The `credit` unit of `refresh/sources.json` runs `python credit.py --refresh` and then `python hmda_tracts.py`. When HMDA publishes a new year (each spring), the layer moves to the newest four years.
