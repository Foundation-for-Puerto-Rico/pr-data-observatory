# Flood insurance (NFIP) by municipio (2026-12-10, branch `data/nfip`)

Group B of the MiPR geodata plan (`docs/geodatos-mipr-plan.md`). The Planning Board's MiPR guide lists repetitive flood losses; FEMA does not publish the list of repetitive-loss properties openly, so this adds what FEMA does publish: the National Flood Insurance Program's (NFIP) policies and claims, counted by municipio.

`nfip.py` writes `nfip_series.json`: three datasets for the 78 municipios and Puerto Rico, in the shape of the other `*_series.json` files.

- `nfip_policies`: policies in force on June 30 of each year, 2010 to 2026.
- `nfip_claims`: claims by year of loss, 1978 to 2025.
- `nfip_paid`: what those claims paid (building, contents and Increased Cost of Compliance), in each year's dollars, 1978 to 2025.

## The source

FEMA, OpenFEMA API, no key:

- NFIP Redacted Claims, version 3: https://www.fema.gov/api/open/v3/NfipClaims (25,387 Puerto Rico rows on 2026-12-10, filter `state eq 'PR'`).
- NFIP Redacted Policies, version 3: https://www.fema.gov/api/open/v3/NfipPolicies (315,745 Puerto Rico rows, filter `propertyState eq 'PR'`; the earliest term starts 2009-01-01).

- **License.** US Government work, public domain; OpenFEMA's terms of use ask for a citation. Recorded as `fema_nfip` in `dictionary_src/sources.json` (class `open`).
- **Personal data.** FEMA redacts names, addresses and exact locations. The build keeps only the year, the amounts, the dates, the policy count, the county code and the census block group, and publishes counts by municipio.
- **Not a grant.** The NFIP is an insurance program. The file does not carry the `federal-grant` flag; the pull request asks Finance and Compliance to confirm.
- **Not used.** FEMA's residential penetration rates (`NfipResidentialPenetrationRates`) have no Puerto Rico rows. `NfipMultipleLossProperties` (repetitive loss) is listed but did not answer. FEMA's mitigation grants (HMGP, BRIC, FMA) are already in the observatory (`economy.hma_*`).

## How it is built

1. Read both datasets for Puerto Rico, with only the fields above, and cache them in `cache/nfip/`.
2. Place each row in a municipio by its county code or, when that is blank, the first five digits of its census block group. 15.6% of the claims (3,966) have neither and count only in Puerto Rico's total; for policies the unplaced share runs from 0% to 16.6% a year (the notes list each year).
3. Policies in force: add the policy counts of the records in force on June 30 (started, not ended, not cancelled). A condominium association's policy counts once per unit.
4. Claims and paid: by year of loss. The current year is left out until it ends.

`python nfip.py` uses the cache; `--refresh` reads OpenFEMA again; `--check` rebuilds in memory and fails if the published file would change.

## What it shows (2026-12-10)

- Policies in force on June 30: 61,808 in 2010, 5,896 in 2017, 3,692 in 2022 and 10,964 in 2026. Most in 2026: San Juan (3,020), Carolina (1,823), Guaynabo (753), Ponce (511).
- Claims since 1978: 25,383 counted. The largest year is 1998 (Hurricane Georges): 4,951 claims, $27.1 million paid; Toa Baja had 1,097 of them. 2017 (Hurricanes Irma and María): 734 claims, $28.0 million.

## Open questions (in the pull request)

- **Possible double counting of policies.** FEMA describes the rows as policy transactions. Of the 6,527 records in force on June 30, 2026, 800 share their block group and start and end dates with another record. Some may be endorsements of one policy, which would overstate the count. FEMA's NFIP data FAQ, which would settle it, no longer answers at its address. The numbers should be checked against FEMA's own policies-in-force figure for Puerto Rico before they are quoted.
- The drop from about 60,000 policies (2010 to 2012) to about 6,000 (2016 to 2017) is in FEMA's records; this guide does not explain it.

## Data checks and facts

- `dictionary_src/audit_exceptions.json` explains the flags of the data checks for this file: the municipios add up to less than Puerto Rico (rows not placed), claims jump with flood years, and policies jump when the island total does or when a condominium's master policy starts or ends.
- `dictionary_src/facts.json` has no fact for these series yet. Its `no_figure` entry says why: FEMA's own statistics for Puerto Rico have not been compared with this file. Two facts from FEMA would replace it.
- The file adds a row to `registry.json`, which the Data management page loads first: its data budget goes from 37 to 38 KB, as it did for `birds.json`.

## Refresh

Unit `nfip` in `refresh/sources.json`: monthly, the freshness check reads OpenFEMA's dataset list for the `lastRefresh` of NfipClaims and NfipPolicies; a change asks a person to run `python nfip.py --refresh` and review the diff.
