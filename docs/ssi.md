# SSI and Puerto Rico

The Knowledge Area page `ssi.html` (area `ssi`, domain Public money; HANDOFF decision 128). Supplemental Security Income (SSI) is not paid in Puerto Rico, which has the Aid to the Aged, Blind and Disabled program (AABD) instead. The page shows the Social Security actuary's estimate of what SSI would pay in Puerto Rico, the two programs side by side, and the estimate split among the 78 municipios.

## Files

| File | What it is |
| --- | --- |
| `ssi_gap.py` | Builds `site/data/ssi_gap.json`. `--refresh` reads ACS tables C18130 and B01003 for the municipios and the island with `acs_small.py` into `cache/ssi_gap/`; with no flag it builds from the cache; `--check` compares. |
| `site/data/ssi_gap.json` | The letter's figures (`letter`), the FY2020 payments (`aabd_fy2020`), the 2026 federal SSI payment (`fbr`), Puerto Rico's totals (`island`) and one row per municipio (`columns`, `rows`). |
| `docs/analysis/ssi-2026-12/make_page.py` | Writes `site/ssi.html` and `i18n_src/es/ssi.json` from (English, Spanish) pairs; every figure in the static text is read from the data file. Run `python i18n.py` after it. |
| `site/js/ssi_page.js` | Section 3: the map, the sentence and the sortable table. Uses the map helpers of `js/health_deaths.js`. |
| `site/css/ssi.css` | The static bar chart and the hatching of less reliable estimates. |
| `tests/test_ssi_gap.py`, `tests/ssi_page.test.js` | The split, the letter's totals, the reliability mark, the page's wording. |

## Sources

- **SSA, Office of the Chief Actuary, letter of 2024-11-08** (`ssa_oact_ssi_pr`): Table 1, federal SSI payments by calendar year 2025-2034 if SSI eligibility were extended to residents of Puerto Rico from 2025-01-01 ($20,692 million in all; $2,008 million in 2026); Table 2, the cost of ending WEP and GPO for pensions from Puerto Rico work not covered by Social Security ($2,179 million); page 2, the Section 1108 ceiling ($107.3 million), the TANF block grant ($71.6 million) and what is left ($35.7 million), unchanged since FY1997. ssa.gov answers 403 to scripts and the letter is a PDF, so these figures are written into `ssi_gap.py` (`LETTER`), each with its table. A new letter means a new `LETTER`.
- **CRS IN11793** (`crs_in11793`): AABD and SSI recipients and average monthly payments, FY2020 (`AABD_FY2020`), context only.
- **SSA, COLA information** (`ssa_cola`): the 2026 federal SSI payment for one person, $994 a month (`FBR`).
- **ACS 2020-2024, 5-year** (`acs5`): C18130 (age by disability status by poverty status) and B01003 (total population), read from the table-based summary files. `VINTAGE` names the window: raise it when the next one is published (`acs_small.latest_vintage()` can be fooled by a "Request Rejected" page answered with HTTP 200).

## The split

The actuary gives one amount for Puerto Rico. The Observatory splits it by each municipio's share of the **key**: children under 18 with a disability below poverty (C18130_004) + adults 18 to 64 with a disability below poverty (C18130_011) + everyone 65 and over below poverty (C18130_018 + C18130_021). SSI covers people 65 and over without a disability test, so all of them are counted. **key_b** leaves out the people 65 and over with no disability; the table shows the 2026 amount by both. The municipios add up to the island row exactly; the build stops if they do not.

It is the Observatory's allocation of one island amount: not an SSA figure, and not a count of the people who would qualify (SSI also tests resources and has its own definition of income). AABD is not subtracted: there are no AABD figures by municipio, and the actuary's estimate does not subtract it either. As a check, the 2026 amount is $347 a month per person of the key, 35% of the full federal payment for one person: the key is wider than the people who would be paid, as expected.

## Reliability

ACS estimates and margins are kept as the Census Bureau gives them. Each municipio's estimate of children with a disability below poverty carries the Observatory's mark (`measures.less_reliable_values`): less reliable when the 90% margin of error is more than 30% of the estimate, or the estimate is 0. With ACS 2020-2024, 69 of the 78 municipios are marked; the island figure (31,633, ±1,659) is not. The map hatches them.

## Wording (decision 128 (g))

The page states facts. It names no bill and asks for no action. The split is labelled as the Observatory's before any figure of it is shown. The area keeps the review marker and `noindex`, with an open Compliance review in `datasets.json`.
