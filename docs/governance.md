# Data governance of the PR Data Observatory: the policy and how it is kept

**Version 0.1, 11 December 2026. In review: Foundation for Puerto Rico (FPR) has not adopted this policy yet.** The project lead asked for it
(decision 134). Until FPR adopts it, it describes the rules the Observatory already follows and names what is still missing.

This guide is the one place where the Observatory's rules about data are stated. The other guides hold the detail of each rule and link back here.
The public page `site/governance.html` ("Data governance" / "Gobernanza de datos") says the same in plain language and shows the state of the
registers. Section 8 says how the page is built.

## 1. Purpose and scope

Data governance is how an organization decides who may make which decisions about its data, under which rules, and how it shows that the rules
are followed. It has seven parts: a policy, roles, standards, procedures, registers, checks and a regular review.

This policy covers everything the Observatory publishes: the data files of `site/data/`, the pages that show them, the data dictionary, the
downloads and the answers of the chat. It covers the whole life of a dataset: choosing a source, reading its terms, building the file, checking
it, publishing it, refreshing it, correcting it and taking it down.

It does not cover FPR's internal records, which FPR's own policies govern.

## 2. Principles

1. **Open data only.** Read a source's terms before using it. If the terms do not allow the use, the data are not used. If they allow it with
   conditions, the Observatory meets them and gives its readers what they need to meet them too (`docs/overture-licences.md`).
2. **No personal data and no business contact details.** Private homes and sensitive places are counted, never drawn or named
   (`docs/places-privacy.md`).
3. **Every number has a source, a definition and a date, and says what it is**: a count, an estimate, a proxy, a scenario
   (`docs/adding-data.md`).
4. **A broken rule stops publication.** The rules are checked by the build, not by memory (`contract.py`, section 5 below).
5. **Errors are corrected in public**, with what the figure was, what it is now and how the error was found (`docs/data-management.md`,
   section 13).
6. **Spanish and English, in plain language.** Every technical word has a definition with its source (`docs/i18n.md`, `docs/glossary.md`).
7. **The freshest source a script can read.** The Observatory uses data that are published on the internet and does not ask publishers for
   files.
8. **Do no harm.** A dataset that can stigmatize or expose a community is shown at a level that does not, or not at all. Crime counts, for
   example, are shown only by municipio.

## 3. Roles

Proposed roles. FPR assigns each one when it adopts the policy, in a record kept outside this repository. The public repository names roles,
never people.

| Role | Decides or does | Proposed holder (FPR confirms) |
|---|---|---|
| Data owner | Adopts this policy, accepts risks and settles disagreements. | A member of FPR's leadership |
| Data steward | Approves new sources and standards, keeps the registers, answers reports of wrong figures and signs the corrections. | The project lead |
| Compliance reviewer | Clears the reviews of federal grant content. This is FPR's Finance and Compliance team, as today. | Finance and Compliance |
| Legal reviewer | Reviews the Terms & Conditions, FPR's position on licenses and the license of FPR's own work. | FPR's legal counsel |
| Technical custodian | Keeps access to the repository, the credentials, the hosting and the backups. | Whoever administers FPR's GitHub and Azure |
| Contributor | Adds and maintains data under these rules. | Staff with access to the repository |
| Independent reviewer | Does the monthly spot check on figures that person did not build. | A staff member who did not build the dataset |

One person may hold more than one role, but the second approval of rule 4.8 and the independent review always come from a person other than
the author.

Today every change enters through a reviewed change request (a pull request) that must pass the checks, and a contributor may merge their own
change (`CONTRIBUTING.md`, rules 1, 3 and 5).

## 4. The rules

### 4.1 Sources and their terms

- Every source has a record in the source register: publisher, link, license, license class, the credit line to use, how the Observatory gets
  the data, a note on its terms and the date its link and terms were last checked (`dictionary_src/sources.json`).
- A license class is one of: open, open with conditions, not stated, FPR's own, licensed and not open.
- A published file takes the most restrictive class of its sources.
- A file with licensed content carries a license review, and a file with federal grant content carries a Compliance review. The build fails
  otherwise (`docs/adding-data.md`, sections 4 and 5).
- Data that a source licenses and does not open carry a license review that says what permission is needed. They stay flagged until the
  review is cleared.
- A new source is added only after its terms are read (`docs/adding-data.md`, section 3).
- A source that is open with conditions has a record in the register of licenses (`dictionary_src/licences.json`): what its license or terms
  ask, where the Observatory meets it and what a person who reuses its data must do, in English and Spanish, with the date the text was
  read. Only what was read on the publisher's own page goes in the register. The build fails without the record.
- **A source that states no license** (class not stated) has a record in the same register, under `unstated`: the kind of its publisher
  (a federal agency, a body of Puerto Rico's Executive Branch, another public body of Puerto Rico, FPR or one of its programs, a private
  company) and what its publisher states about reuse, in English and Spanish. Only what was read on the publisher's own page goes in the
  record. The build fails without the record. Whether FPR may publish such a source is FPR's position to adopt, one per kind of publisher:
  the register holds a position only when FPR adopted it, with its day, the roles that signed it and its basis, and the page shows it
  then. Until then the kind is shown as "No position adopted" and its files keep the mark "License not stated".
- The official text of a license is kept in `site/licenses/` when its publisher offers a plain text and says how the text may be copied
  (the Creative Commons 4.0 licenses, besides the texts of `docs/overture-licences.md`). For the others the register gives the address of
  the official text: those licenses accept a link in place of a copy.
- Every file a page saves for a visitor names the sources of its data, with the license or terms and the credit line of each, and gives the
  date and the address of the page. One function writes it (`saveFile` in `site/js/common.js`, `site/js/download.js`) from
  `site/data/credits.json`, which `governance.py` builds from the source register and the data contract. A script that saves a file another
  way, or does not say where its data come from, fails the tests (`tests/download.test.js`). Three kinds of file are saved as they are: the
  visitor's own work (saved maps, scenarios, drawn areas), the map image, which draws the map's credit line itself, and a published data
  file saved whole. When the data say why a cell is blank, the same block names the status and what it means (rows "Blank cells"; data
  standards, rule 8): a published file whose contract record gives its fields a status, or a reason a series gives for its blanks.
- **The 12-month clock.** The link and terms of every data source are checked again at least every 12 months, and the text of every license
  of the register of licenses is read again as often. The build fails when a check has run out, and warns from 60 days before
  (`source_terms.py`, `contract.py`). From 13 December 2026 a check records what the reading of the terms found: the license as the
  register states it (`verified`), a license stated on the page (`link-works-licence-stated`) or no clear license
  (`link-works-licence-unclear`). A link that answers is not a check. The 12 months are the Observatory's choice: no standard sets them.
  When a check runs out the published site stays as it is, and no change passes the Tests workflow until the terms are read again.
- **The daily watch.** The register of terms pages (`dictionary_src/terms_pages.json`) keeps, for the address of each license or set of
  terms, a mark of what the page said on the day its reference was taken. Each morning the freshness check reads every page again and
  reports the ones whose words changed, and a person reads those again (`docs/automation.md`, "Source terms"). A page that a program cannot
  compare has a record that says why, and is read by a person when its check runs out.
- **A new year of data.** A change that moves a published file's last year passes the Tests workflow only when the terms of one of the
  file's sources were read in the 30 days before (`python source_terms.py --vintage`). FPR's own sources do not count.

### 4.2 Privacy

- No personal data. No telephone numbers, e-mail addresses or other contact details of businesses.
- Private homes, short-term rentals named by an address, and sensitive services (for example treatment and care services) are counted and not
  drawn or named. The Data management page lists what is withheld, as counts (`docs/places-privacy.md`; `docs/data-management.md`, section 6).
- Counts that a publisher suppresses stay suppressed. Each publisher's own rule for small numbers is followed.
- The site has no accounts, cookies or analytics (`site/about.html`, "Privacy").

### 4.3 Quality

- Every published file has a record in the data contract: domains, geography, time, sources, license class and reviews. A file without a
  record stops the build (`contract.py`, `dictionary_src/datasets.json`).
- Areas are matched to Census codes. The build stops when more than 1% of a file's area codes have no match (`contract.py`, `UNMATCHED_FAIL`).
- Survey estimates carry their margins of error. An estimate whose margin is above 30% of its value is marked as less reliable
  (`site/js/core/reliability.js`).
- Consistency rules run on every change, and each exception is explained in public (`docs/data-management.md`, section 10).
- Facts from the source: figures of each dataset on the map are compared with what its publisher states. A fact that disagrees stops publication
  (`docs/data-management.md`, section 11).
- Each month a person compares a random sample of figures with their sources (`docs/data-management.md`, section 12).
- The data standards are stated in one guide, `docs/data-standards.md`: identifiers, geography, time, units and kinds of figure, margins
  of error, missing values, small numbers, money, names of files and languages, each with the program that checks it. Twelve of them are
  measured on every change, and a file that breaks a required one stops the change (`docs/data-management.md`, section 14).

### 4.4 Changes and publication

- Every change enters through a pull request and must pass the checks before it is merged. Nobody writes to the published branch directly
  (`CONTRIBUTING.md`).
- A merge publishes the site. A publication is undone by a change that reverts it.
- Automatic refreshes follow the same path. A refresh that brings a new year of data, or touches a source under review, waits for a person
  (`docs/automation.md`, "Who approves").
- Some routine updates merge without a person reading them: the nightly transit refresh, and rebuilds whose sources are all routine (such as drought and energy) when they bring no new year. The checks must pass first. The transit refresh also stops when a file cannot be read, is empty or
  loses more than a quarter of its records (`check_refresh.py`).

### 4.5 Corrections

- Anyone can report a wrong figure from the link on every map pop-up and Knowledge page. Reports are public.
- A person compares the figure with its source and answers. A wrong figure is fixed, and the correction is added to the public list
  (`docs/data-management.md`, section 13).

### 4.6 What is not published

- Personal data and the items of section 4.2.
- Data whose terms do not allow publication (principle 1).
- Content under an open Compliance review is not promoted in external communication until the review is cleared.
- The Data management page shows the review state of every file: open, cleared, license not stated, or not required.

### 4.7 Language

- Every label, note and definition exists in Spanish and English. The build stops when a label has no Spanish (`docs/i18n.md`).
- Every technical word a page shows has a glossary entry with a source (`docs/glossary.md`).

### 4.8 Access, credentials and continuity

- **A second approval.** A change to one of these files needs the approval of a person other than its author: the data contract
  (`contract.py`, `dictionary_src/datasets.json`), the source register (`dictionary_src/sources.json`), the license register, the terms pages
  and the license texts (`dictionary_src/licences.json`, `dictionary_src/terms_pages.json`, `site/licenses/`), the privacy rules
  (`places_privacy.py`, `check_refresh.py`, `docs/places-privacy.md`), this policy and its program (`docs/governance.md`, `governance.py`)
  and the register of credentials. The list is `PROTECTED` in `governance.py`; the Tests workflow names these files in the summary of every
  pull request that changes them (`python governance.py --protected`).
- **Credentials.** Every key, token or account that a workflow or a build uses has a record in the register of credentials
  (`dictionary_src/credentials.json`): its names, the service, what it is for, where it is used, the role that keeps it, the day it runs out
  and its guide. Never its value: the values are GitHub secrets of the repository, or environment variables of the computer that runs a
  local rebuild. The data contract fails when a workflow or a script uses a credential with no record, and warns 30 days before one runs out;
  the daily issue "Data freshness" lists it too (`python governance.py --credentials`).
- **Continuity.** The rebuilds that run on a person's computer are written down, with what the computer needs and where the downloads are kept
  (`docs/local-rebuilds.md`), so that a backup person can run them. The technical custodian keeps the credentials and renews them.

### 4.9 Withdrawal, incidents and retention

- **Withdrawal.** A published file leaves the site only through a pull request, decided by the data steward, and with an entry in the register
  of withdrawals (`dictionary_src/withdrawals.json`): the day, the files, the reason, the role that decided and a public note that never
  repeats what was withdrawn or names who asked. The data contract fails when the ledger records a removed file with no entry. The Data
  governance page lists the entries. A wrong figure is corrected (rule 4.5), not withdrawn.
- **Incidents.** Published data that should not be (personal data, a place that rule 4.2 counts and does not draw, a suppressed count, data
  whose terms do not allow publication) is taken off the site within one working day of the report, without repeating it in public.
  Rewriting the repository's history to erase it is decided by the data owner with the legal reviewer.
- **Requests to remove something**, from a publisher or a person, are answered within ten working days, through a private contact.
- **Retention.** Every published version stays in the repository's history. Each quarter the Snapshot workflow makes a dated snapshot of
  the published data, `data-YYYY-qN`, as a GitHub release that can be cited (`python snapshot.py`). A snapshot is never changed, except under
  the privacy procedure.
- The procedures, step by step: `docs/withdrawals.md`. The times are targets of this policy, which FPR confirms when it adopts it.

### 4.10 Reviews and their rhythm

- **Every open review has an owner and a target date.** In the data contract (`dictionary_src/datasets.json`) each open review states the
  day it opened (`opened`), the role that owns it (`owner`: the compliance reviewer for federal grant content, the legal reviewer for a
  license, the data steward for personal data, or the data owner) and its target date (`due`, 90 days after it opened unless the owner sets
  another). The contract fails on an open review without them, and warns once the target date has passed. The Data management page shows
  how long each review has been open, its owner and its target date.
- **A quarterly governance review.** On the second day of each quarter, the Governance review workflow opens an issue with the agenda
  (`python governance.py --agenda`): the open reviews by age, the sources that state no license, the monthly spot checks, the corrections,
  withdrawals, new files, new sources and changes to this policy since the last quarter, the credentials that run out within 90 days and the
  day of the yearly review. The data owner, the data steward and the reviewers hold it. Its decisions go to FPR's decision log, and the issue
  is closed when it is held.
- **The monthly spot check** is done by the independent reviewer (section 3), who did not build the figures checked. The record of each month
  names the role, never the person (`dictionary_src/spot_checks/`).

## 5. Registers and checks

| Register | File | What it holds |
|---|---|---|
| Sources | `dictionary_src/sources.json` | Every source with its license, class, credit, terms note and last check. Where another source reports the same subject, or the figures came through another publisher: its authority and its lineage (`docs/data-standards.md`, section 11) |
| Licenses and reuse | `dictionary_src/licences.json` | For every source that is open with conditions: what its license asks, where the Observatory meets it and what a re-user must do. For every source that states no license (`unstated`): the kind of its publisher, what its publisher states and, when FPR has adopted one, FPR's position |
| Terms pages | `dictionary_src/terms_pages.json` | For the address of each license or set of terms: a mark of what the page said on the day its reference was taken, or why a program cannot compare it |
| Data contract | `dictionary_src/datasets.json` | Every published file with its sources, class, reviews and flags |
| Credits for saved files | `site/data/credits.json` (generated) | For every published file its sources, and for each source its name, license or terms, credit line and license address: what a saved file says |
| Ledger | `dictionary_src/data_ledger.json` | First published, last updated and versions of every file |
| Inventory | `site/data/registry.json` (generated) | Every published file with its size, counts, dates and review: what the Data management page shows |
| Catalog in DCAT | `site/data/dcat.jsonld` (generated) | The inventory in the format other catalogs read (W3C DCAT 3): each published file of figures or map layers with its dates, version, download address and sources (`docs/data-standards.md`, section 12) |
| Schemas of the files | `site/data/datapackage.json` (generated) | The columns of each published file of figures or map layers, with type, meaning and unit, in the Data Package standard (`docs/data-standards.md`, section 12) |
| Data dictionary | `dictionary_src/entries/` | The definition, method, cautions and sources of every variable |
| Glossary | `dictionary_src/glossary.json` | Every technical term with its definition and source |
| Explained exceptions | `dictionary_src/audit_exceptions.json` | Every flag the consistency rules raise, with its reason |
| Facts from the source | `dictionary_src/facts.json` | Figures as their publishers state them |
| Corrections | `dictionary_src/corrections.json` | Every correction of a published figure |
| Wanted data | `site/data/wanted.json` | Sources considered, and why each is live, blocked or waiting |
| Freshness | `refresh/sources.json` | When each source is checked for new data and who approves its refresh; for the rebuilds that run on a person's computer, the command (`docs/local-rebuilds.md`) |
| Withdrawals | `dictionary_src/withdrawals.json` | Every published file that left the site: the day, the reason, the role that decided, a public note and the change (rule 4.9). The ledger's `removed` list must match it |
| Credentials | `dictionary_src/credentials.json` | Every key, token or account a workflow or a build uses: the role that keeps it, the day it runs out and its guide; never its value (rule 4.8) |

The Tests workflow runs on every pull request: the Python and Node tests, the data contract (with the 12-month clock on source terms), the
check that a new year of data comes with a fresh reading of its source's terms, the Spanish check, the generated files, the page weight and
the privacy check. A rule on the published branch requires it. Because the clock counts days, the build can start to fail on a day when
nothing else changed: the contract warns 60 days before, and the daily issue "Data freshness" lists the checks that run out.

## 6. Review of this policy

- FPR reviews this policy at least once a year, and whenever a rule changes. The next yearly review is due by 11 December 2027
  (`POLICY["review_by"]` in `governance.py`); the contract warns 60 days before.
- Each version has a number and a date. The earlier versions stay in the repository's history.
- A change to this policy enters like any other change, and the data owner approves it.

## 7. What is not in place yet

These are the gaps of version 0.1. Each one is a step of the governance plan (decision 134).

| Gap | Step |
|---|---|
| FPR has not adopted the policy, and the roles are not assigned in writing. | 1 and 6 |
| A published data file saved whole, from the Data management page or the data dictionary, does not carry the license and credit of its sources inside. A file a page makes from the data does (rule 4.1). | 2 |
| FPR has not stated a license for its own figures and text. The source register says "FPR work; no license stated". The code is under the MIT License (`LICENSE`), which does not cover the data. | 2 |
| For 61 of the 154 data sources the last check recorded that the link works, and no more. Those checks count until they run out (the first on 3 October 2027); the reading that replaces each one says what the terms state (rule 4.1). | 3 |
| A program cannot compare 19 of the 85 terms pages: 7 servers refuse programs, 7 pages show their text only in a browser, 2 servers have a certificate a program cannot verify, 1 file gives no size, 1 address is gone and 1 page changes between readings. A person reads them when their check runs out. Five sources name no terms page at all. | 3 |
| The references of the terms pages were taken on 12 December 2026, not on the day each source was last checked: a page that changed between the two days is not reported. | 3 |
| 92 data sources state no license; 64 published files hold data from at least one of them. They are on record by kind of publisher, with what each publisher states (rule 4.1). FPR has not adopted a position on their use: it is a decision of FPR, with its legal counsel and Finance and Compliance, for each kind of publisher. | 4 |
| No program checks a new file against one rule for small numbers. Each dataset applies the rule of its publisher or its own floor, and its own tests keep it (`docs/data-standards.md`, section 7). | Decision 135 |
| The catalog in DCAT gives a link for contact and no e-mail address, so it does not meet DCAT-US, the metadata standard of the United States federal government. Which address answers for the datasets is a decision of FPR. | FPR |
| The pages do not describe their datasets in schema.org terms, which dataset search engines read. | Decision 135, step 9 |
| The lineage of a source (where its figures came from, and which other source reports the same subject) is written in English, and the data dictionary page does not show it. It is in the full dictionary file and in the catalog in DCAT. No dictionary entry yet compares the sources of each subject in one place. | Decision 135, step 8 |
| The second approval of rule 4.8 is not enforced. A rule on the published branch asks one approval of other contributors; an administrator of the repository can merge with none, also a change to the files of rule 4.8 (as GitHub reported it on 2026-12-13). Enforcing it is a change to the repository's settings, which its administrators make. | 6, FPR |
| For 6 of the 8 credentials the register does not record the day they run out: the service's own page shows it, and a person records it there. | 6 |
| FPR has not named a backup person for the rebuilds that run on a person's computer. | FPR |
| The raw downloads are kept on the project lead's computer, not in a place FPR backs up. Where FPR keeps them, and for how long, is a decision of FPR: it needs a check that each source's terms allow keeping a copy. | FPR |
| The times of rule 4.9 (one working day for an incident, ten for a request) are targets that FPR has not confirmed, and no private address for requests to remove something is named apart from the contact of the Terms & Conditions. | FPR |
| The quarterly snapshot is a GitHub release with no persistent identifier (such as a DOI). Whether to register one is a decision of FPR. | FPR |
| The owners and target dates of the open reviews are the defaults of rule 4.10: FPR has not confirmed them, and has not named the people who hold each role. | FPR |
| FPR has not named the independent reviewer of the monthly spot check. No month has been reviewed yet. | FPR |
| The Terms & Conditions are a draft for legal review. | FPR |

The counts are those of `python governance.py` and `python source_terms.py` on 2026-12-12.

## 8. The page

`site/governance.html` is a static page in English, with its Spanish in `i18n_src/es/governance.json`. It carries a draft marker and
`noindex` until FPR adopts the policy, as the Terms page does.

- **The state of the registers** comes from `governance.py`. `summary()` counts the data sources by license class and by the kind of check
  last made of their terms, and the published files by license class, with their reviews by type and state. It leaves out the record of
  the inventory itself (`registry.json`), as the Data management page does, so both pages give the same number of files. `dictionary.py` writes it into
  `site/data/dictionary_summary.json` under `governance`, so it is rebuilt with every change to a register, and the Tests workflow fails when
  it is stale. It holds no date of its own. For the clock on source terms it gives the checks counted by their day (`clock`), and the page
  counts on the reader's day how many are in date, run out within 60 days or have run out. `watch` says how many terms pages the daily
  check compares, how many a program cannot compare and how many sources name no terms page.
- **The data checks** (rules, flags, facts, the month's spot check and the corrections) are read from `site/data/data_checks.json` after the
  page is drawn.
- **Licenses and reuse** comes from `governance.py` too. `licences()` builds `site/data/licences.json` from the register of licenses and the
  credit lines of the source register, `dictionary.py` writes it, and the page reads it after the figures are drawn. `licence_problems()` is
  the check that `contract.py` runs; `python governance.py --licences` prints what the register lacks.
- **Sources that state no license** comes in the same file, under `unstated`: `unstated()` lists those sources by kind of publisher, with
  what each publisher states, the day its terms were last checked and the number of published files with its data. `unstated_problems()` is
  the check that `contract.py` runs. To record a position FPR adopted, add `position` to the kind in `dictionary_src/licences.json`
  (`date`, `signed` with the roles that signed it, `basis` in both languages) and change the sentence in "Not in place yet" on the page and
  in section 7. Nobody writes a position that FPR has not adopted.
- **Data standards** is read last, from `site/data/data_standards.json` (`tests/data_standards.js`). `standardsLead()` counts how many
  standards are required and how many of those every file meets, as the Data management page does. The section links to that page's
  table, to `docs/data-standards.md` and to the catalog in DCAT, `site/data/dcat.jsonld` (`dcat.py`, written by `registry.py`).
- `site/js/governance_page.js` draws the five. Without it the page still shows the policy.
- **The clock on source terms** is `source_terms.py`: the clock itself (`clock_problems`, which `contract.py` runs), the register of terms
  pages and the daily watch (`freshness.py` runs `daily`), and the rule for a new year of data (`--vintage`, a step of the Tests workflow).
  `python source_terms.py` prints the state of the clock; `--renew`, `--read`, `--record` and `--accept` record a reading.
- **Saved files** are not drawn on the page, but rule 4.1 rests on them. `credits()` in `governance.py` builds `site/data/credits.json`;
  `credit_problems()` is the check that `contract.py` runs, and `python governance.py --credits` prints what a saved file could not name.
  The words of the block, in both languages, and the ids that stand for several sources are in `dictionary_src/licences.json` under
  `download`.
- **Links to the page:** the About page (section "Data governance") and the Data management page.
- **Tests:** `tests/test_governance.py` (the summary agrees with the registers, the page and this guide carry the same version, the page names
  no person, the register of licenses lacks nothing, every source that states no license is on record, the license texts are the
  official ones and the credits file is current),
  `tests/governance.test.js` (the page's script), `tests/download.test.js` (every file a script saves goes through `saveFile` and says
  where its data come from), `tests/test_source_terms.py` (the clock, the watch and the rule for a new year of data, with no network),
  `tests/test_dcat.py` (the catalog says what the registers say, claims no license and gives no e-mail address) and
  `tests/test_data_standards_guide.py` (every number and list in `docs/data-standards.md` is the one in the code).

To adopt the policy: set `POLICY` in `governance.py` to the new version, status `adopted` and date, change the status line of this guide and of
the page, remove the draft marker and the `noindex` line of the page, and run `python dictionary.py` and `python i18n.py`.
