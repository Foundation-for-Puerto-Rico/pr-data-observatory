# Public money per resident, by municipio (2026-12-15, decision 136, item P4)

`money_layers.py` writes `money_munis.geojson`, the map layer `munimoney` (`lyMuniMoney`), in the Public money group after the legislative districts, in the 2D map and the 3D view. It is off by default. A menu under the layer picks what shades the 78 municipios.

No download: every figure is one the observatory already publishes. The script divides it by residents and joins it to the municipios' outlines.

## The four measures

| Measure | Field | From | Years | Placed in a municipio | All of Puerto Rico |
|---|---|---|---|---|---|
| Capital plan (the Planning Board's four-year program, PICA) | `cp` | `spending_pica.json` | fiscal years 2026 to 2029 | $10.18 billion | $11.86 billion |
| Disaster recovery grants (subawards of the Department of Housing's CDBG-DR and CDBG-MIT grants) | `dr` | `spending_cdbgdr.json` | federal fiscal years 2019 to 2025 | $4.33 billion | $19.10 billion |
| FEMA Public Assistance, federal share obligated | `pa` | `public_money_need.json` | 2017 to 2025 | $8.54 billion | $38.90 billion |
| Yearly CDBG (entitlement grants and state program subawards) | `cd` | `spending_cdbg.json` | federal fiscal years 2019 to 2025 | $336 million | $382 million |

Each measure is in the file twice: in dollars (`cp_usd`) and in dollars per resident, to the dollar (`cp`). `pop` is the count of residents: the Census Bureau's estimate of July 1, 2025, the one the spending files carry. One count divides all four, so the per-resident figures of the Disaster funding and need page, which divide by the 2020 Census, differ a little from these.

## What the layer does not say

- **Only placed money is on the map.** A source records much public money for the whole island or for an agency. The layer's note gives, for the measure picked, the dollars placed and the dollars for all of Puerto Rico. A low figure does not mean little was spent in a municipio.
- **The capital plan is planned money**, not money spent. The other three are money awarded or obligated in past years.
- **A project recorded in one municipio can serve several** (an aqueduct, a highway).
- **Small municipios** can show high figures from one large project.
- The four measures cover different years and stages, so the layer never adds them.

## Classes

Five classes for each measure, cut near the fifths of the 78 municipios and rounded: capital plan $1,000, $2,500, $3,500, $5,000; disaster recovery $15, $100, $300, $600 (11 municipios have none placed and fall in the first class); FEMA Public Assistance $1,200, $1,700, $2,400, $5,000; yearly CDBG $80, $95, $110, $130.

## Review and Spanish

The four input files are under an open Compliance review of federal grant content (decision 21), and this file follows it (`review` in its dataset record). Spanish that names HUD or CDBG is held (`i18n_src/held_for_review.json`); those lines show in English.

## How it is built

`python money_layers.py` builds the file; `--check` rebuilds in memory and fails if the published file would change. The build stops when the input files list the municipios in different orders, carry different counts of residents, or when the CDBG sums of `public_money_need.json` differ from the two CDBG files. `tests/test_money_layers.py` runs the check, so a rebuild of an input file without this one fails the tests.

## Refresh

Run `python money_layers.py` after the `economy` or `spending-pica` units of `refresh/sources.json`; both say so.
