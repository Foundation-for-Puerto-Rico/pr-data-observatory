# Data audit: checking that the observatory's figures are right

Proposal, 4 December 2026. Status: **approved by the project lead on 5 December 2026 (decision 122).** Step 1 is built: `docs/data-management.md`, section 10, and the "Data checks" section of the Data management page. Step 2 is built: section 11, "Facts from the source". Step 3 is built: section 12, "Monthly spot check". Step 5 is built: section 13, "Reports and corrections". Step 4 is under way, one topic per pull request: Population and households, Economy, Public money, Housing, Hazards and Communities are finished, and Health, Education, Environment and Infrastructure are under way (section 11).

## Short answer

- **Today the observatory checks that its files are well formed and that its code does what it was written to do. It does not check that its figures agree with what each source publishes.**
- That gap let a wrong method stay live for two months: the storm layer measured distance to a point in the middle of the island and took the strongest category anywhere within 250 km of it. Marilyn (1995) showed "Category 3, closest 111 km". It passed 14 km from Culebra as a Category 2. Every test passed, because the code did exactly what its method said. It was fixed on 2026-12-04 (pr-data-observatory PR #77).
- **Proposed: three checks that each catch what the others miss.**
  1. **Facts from the source**, checked on every build: for each dataset, figures the publisher states, with a link. A disagreement stops the build.
  2. **Automatic consistency checks** on every series: municipios add up to the island, shares stay between 0 and 100, years are in range, no year is a copy of the year before, no sudden jumps without a reason.
  3. **A monthly spot check by a person**: a random sample of published values, each shown next to its source page, marked right or wrong.
- A trial of part 2, run today on all 613 series the map loads, raised 44 flags in about two seconds. Most have a known reason. One is a rule problem, and two need checking against the source (see "Trial").

## Why the storm error was not caught

| Kind of error | Example | Caught today? |
|---|---|---|
| A file is malformed or a field is missing | a municipio code with no match | **Yes**: the data contract (`contract.py`) |
| The code does not do what its method says | a sum that skips a municipio | **Usually**: unit tests |
| **The method itself is wrong** | storm distance to the center of the island, not the coast | **No** |
| **The source changed or was read wrong** | a year read twice, a column shifted, a revised release | **Only for transit** (`check_refresh.py`) |
| **A figure contradicts what the publisher says** | Marilyn "Category 3" against NOAA's own report | **No** |

The last three rows need a reference from outside the code: the publisher's own figures, or a person reading the source.

## What is checked today

| Check | What it does | What it does not do |
|---|---|---|
| Data contract (`contract.py`) | Every published file (215: 169 data, 46 system) has a record, a source, a licence class and a tier. Stops the build when more than 1% of join keys do not match. | Look at the values. |
| Tests (1,563 Python, 558 Node) | Check the code. 162 of the 169 data files are read by at least one test, mostly to check form and internal sums. | Compare figures with the source. A few tests check single figures from a report; none did for storms. |
| Data ledger (`ledger.py`, `tests/test_ledger.py`) | Counts records, fields and values. Counts four files a second, independent way. | Judge whether a value is right. |
| Freshness (`freshness.py`) | Tells when a source publishes a new release. | Check what the release says. |
| Transit refresh check (`check_refresh.py`) | Stops the nightly transit update when a count drops by more than a quarter. | Cover any other dataset. |
| Dictionary and translation checks | Every figure has a definition in English and Spanish. | Check that the definition matches the method. |

## Trial of the automatic checks (2026-12-04)

A script loaded every series the map's engine loads (613 datasets, 78 municipios and Puerto Rico, every year) and applied eight rules. Population was also compared with the Census: 3,725,789 in 2010 and 3,285,874 in 2020, both equal to the Census counts.

| Rule | Flags | What they are |
|---|---|---|
| Municipios do not add up to the island (more than 0.5% off) | 14 datasets | Mostly expected: jobs and establishments the source does not assign to a municipio (QCEW, LAUS, HMDA, energy sales), and water systems and historic places that span more than one municipio. **One rule problem:** "Busiest road, vehicles a day" is the highest value, not a total, but it is typed as a count, so anything that adds it up gets a meaningless number. |
| Negative counts | 1 | Expected: net migration can be negative. |
| Shares outside 0–100% | 1 | Expected: Culebra's night light after Fiona was 102% of the year before (brighter, not darker). |
| Not a number | 0 | |
| Years outside 1800–2026 | 0 | |
| Municipio values but no island value | 8 | Mostly expected: island job counts the source withholds. To confirm. |
| A year identical to the year before, in all 79 places | 2 | **To check against the source:** public schools open, 2018 and 2019 (847 both years, every municipio the same); highway bridges, 2020 and 2021 (2,334 both years). Either can be real. Both need a look at the source. |
| A count jumps 5 times or more in one year | 18 datasets | Mostly expected: FEMA aid after disasters, the 2020 earthquakes, air travel in 2020, and agriculture census years five years apart. |

**Reading the trial:** 3 of the 44 flags need a closer look; the rest have a known reason. That is the point of the design. Each flag is reviewed once. A flag with a known reason goes on a list of explained exceptions, with the reason in words. After that, only new flags show.

## Proposed audit

### 1. Facts from the source (every build)

A file `dictionary_src/facts.json` holds, for each dataset, figures that the **publisher** states: the place, the period, the value, how close it must be (exact, or a rounding margin), the link, and the date it was read. One example per row:

| Dataset | Fact | Source |
|---|---|---|
| Storm tracks | María (2017) crossed land at 135 kt (Category 4) | NOAA National Hurricane Center, Tropical Cyclone Report AL152017 |
| Storm tracks | Hugo (1989) crossed the northeast of Puerto Rico as a Category 3 | NOAA NHC report on Hugo |
| Population | Puerto Rico, 1 April 2020: 3,285,874 | Census Bureau, 2020 Census |
| Unemployment | Puerto Rico's unemployed, annual average of a given year | BLS Local Area Unemployment Statistics, annual averages |

A test reads each fact and compares it with the published file. A disagreement fails the build, and nothing is published until a person decides whether the file or the fact is wrong.

Rules:
- A fact comes from the publisher's own page, table or report. Never from our own files, and never from a third party.
- Whoever adds a fact records the link and the date, so anyone can check it.
- Each dataset gets at least two facts, from different places or years. Facts that test the method are preferred, such as a storm that crossed land or a municipio at the edge of a range.

### 2. Automatic consistency checks (every build and every pull request)

The trial's rules become a check (`audit.py` or a Node script beside the engine tests) with a file of explained exceptions (`dictionary_src/audit_exceptions.json`, one line and a reason each). A new flag fails the pull request until it is fixed or explained.

Rules, from the trial plus:
- **Type rules.** A highest value, a median or a rate is never added up across places. The "busiest road" case above.
- **Time rules.** Every period in a file is inside the coverage the dictionary states, and the newest period is not older than the source's newest release by more than the dataset's stated cadence (with `freshness.py`'s answers).
- **Change rules.** A rebuilt file compared with the published copy: a count that moves by more than a quarter, or rows added or removed, is shown to a person, as `check_refresh.py` already does for transit.
- **A second method for derived figures.** Where the observatory computes a value, such as a distance, a share or a pooled rate, a test computes a few of them a second, independent way, as the ledger already does for counts.

### 3. Monthly spot check by a person

- Each month a script draws a sample of published values, for example 20. The draw uses a fixed seed (`stats.js` mulberry32), so anyone can repeat it. More-used datasets are drawn more often, and every dataset is drawn at least once a year.
- A page under Data management lists the sample: the value, the place and period, the dataset's definition, and a link to the exact source page or table.
- The reviewer marks each value right, wrong or "cannot tell from the source". The results go into the data ledger with the date and the reviewer's role, never a name on the public page.
- A wrong value opens an issue. When it is fixed, a short correction note is added to the page that shows it.

Estimate (not measured): 20 values take a reviewer 30 to 45 minutes.

## Proposed steps

Each step is its own pull request, merged only on the project lead's word.

1. **Consistency checks and the explained exceptions**, with the trial's 44 flags reviewed. Includes checking the three open items against their sources: schools 2018–2019, bridges 2020–2021, and the busiest-road figure. Adds a "Data checks" section to the Data management page with each check, its last result and its date. **This is the first step that shows on the site.**
2. **Facts from the source, first batch**: storms, population, housing, jobs and unemployment, and the public money totals, two or more facts each, with links.
3. **The monthly spot check**: the sample script, the page and the ledger record, and the first month's sample.
4. **Facts for every active dataset**, one domain per pull request.
5. **If approved (decision (e)):** a "Report a wrong figure" link in the map pop-ups and on the Knowledge pages, and a public list of corrections.

## Rules that apply

- No outreach and no data requests: every fact comes from a page already on the internet.
- The audit page shows published values only. No personal data, and no reviewer names.
- Wording follows the site's rules: facts about the figures, plain language, English and Spanish.

## Decisions for the project lead

- **(a)** Approve the three-part audit and the order of the steps.
- **(b)** Who does the monthly spot check, and how many values. Recommended: 20 a month, by a staff member who did not build the dataset.
- **(c)** What a failed check does. Recommended: a failed source fact stops publishing. A new consistency flag stops the pull request until it is fixed or explained. A failed spot check opens an issue and a correction note.
- **(d)** A public list of corrections. Recommended: yes, from now on, one line each (what was wrong, what it is now, the date). The storm fix of 2026-12-04 would be the first entry.
- **(e)** A "Report a wrong figure" link. Recommended: yes. It needs a place for reports to go (a GitHub issue form needs an account; an FPR mailbox does not).
- **(f)** The three open items from the trial are checked in step 1, and any correction goes through the usual pull request.

## Sources

- The storm case: NOAA National Hurricane Center, HURDAT2 (file `hurdat2-1851-2025-092326.txt`) and its Tropical Cyclone Reports; `docs/` and the data dictionary entries of the storm layer.
- Population facts: US Census Bureau, 2010 and 2020 Census counts for Puerto Rico.
- The trial script and its output were kept outside the repository (`C:/t/audit_tools/trial.js`, `trial_out.txt`). Step 1 turns them into a check.
