# Flood insurance (NFIP)

Five series in `economy_series.json`, group **Housing · Flood insurance**, built by `flood_insurance.py` and written by
`python economy_series.py --nfip` (add `--refresh` for a new download). One value a year by municipio: the policies from 2009,
the claims from 1978.

| Series | What it is |
|---|---|
| `nfip_policies` | policies in force on 31 December |
| `nfip_coverage` | building and contents coverage of those policies |
| `nfip_premium` | premium of those policies, for their term |
| `nfip_claims` | claims, by calendar year of the loss |
| `nfip_claims_paid` | amount paid on those claims (building, contents, increased cost of compliance) |

## Source

FEMA, OpenFEMA, version 3: `NfipPolicies` (filter `propertyState eq 'PR'`) and `NfipClaims` (filter `state eq 'PR'`),
no key. FEMA renamed these data sets; the old `v2/FimaNfip...` addresses answer "not found". The build reads only the
columns it needs, caches them in `cache/economy/`, and stops unless it received the number of records FEMA reports.

OpenFEMA's terms ask users to cite the endpoint with its version and the access date, and to state: "This product uses
the Federal Emergency Management Agency's OpenFEMA API, but is not endorsed by FEMA."

## Method

- **In force.** A policy counts for a year when its effective date is on or before 31 December and its termination
  date, or its cancellation date if earlier, is after it. The file starts with policies effective in 2009.
- **Units, not records.** `policyCount` is added up: a condominium association policy counts once for each insured
  unit, so one building can move a small municipio's figure by a hundred or more.
- **Claims back to 1978.** FEMA's claims file starts with losses in 1978, so the two claims series start there. The policy
  file starts in 2009, so claims before 2009 cannot be set beside the policies in force. The CPI in the file (`deflator`)
  goes back to 1978 so the inflation option can adjust every year of the amount paid.
- **Place.** The first five digits of FEMA's `censusGeoid`; for a claim without one, FEMA's `countyCode`. Records with
  neither count for Puerto Rico only, so the municipios add up to less than the island. `extras.nfip_placed_share`
  gives the share placed for each series and year (85% to 100% for policies; 60% to 79% for the claims of 1978 to 1989).

## Cautions

- Only the federal program. Private flood insurance is not public, so the series cannot show who is uninsured.
- FEMA redacts the records (no name, no address, coordinates rounded). The observatory publishes totals by municipio.
- Where a municipio has one or two claims in a year, the amount paid is the payment on those claims.
- Policies in force fell from 40,027 at the end of 2013 to 14,219 at the end of 2014. FEMA's file does not say why.
- No publisher states these totals, so there are no "facts from the source" for them (`dictionary_src/facts.json`,
  `no_figure`).
