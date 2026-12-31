# Development roadmap: what comes next, and how to pick it up

A living plan for future work on the PR Data Observatory. Any developer can open it, choose an item, and start. It is kept up to date in the same pull requests that do the work.

- **Last reviewed:** 2026-12-18 (area 2: the plans pilot); before that 2026-12-17, on `main` at `1d967b4`.
- **Owner:** the project lead. Any contributor may propose changes by pull request.
- **Status words:** `open` (nobody is on it), `in progress` (a branch or pull request exists; it is named), `blocked` (the reason is named), `needs decision` (FPR must decide first), `done`.

## Resumen (español)

Este documento es el plan de desarrollo del observatorio. Cualquier persona que programe puede escoger un renglón y trabajarlo. Tiene cuatro áreas:

1. **Expansión de datos.** Seguir integrando datos relevantes de Puerto Rico: la lista de datos deseados (`site/data/wanted.json`), las capas de la decisión 136 que faltan y las propuestas de fuentes ya probadas.
2. **Planes, estudios y RAG como fuente de datos.** Una función nueva: extraer de planes existentes (desarrollo económico, resiliencia, mitigación de riesgos, planes comunitarios) lo que está planificado, las acciones que necesitan fondos, los proyectos y programas, y los datos que levantan los estudios. Cada dato se mapea con el propio estudio como fuente.
3. **Gobernanza de datos.** Estandarización, armonización y actualización automatizada de los datos, a partir de `docs/governance.md`, el contrato de datos y el diccionario.
4. **Visualizaciones interactivas en las Áreas de conocimiento.** Un módulo de gráficas compartido, una plantilla de área y la salida de las áreas que siguen "En revisión".

Cada área dice qué hay hoy, qué falta (renglones con un código, como `DX-3`), dónde están los archivos y cuándo un renglón está terminado. El texto detallado está en inglés, como las demás guías de `docs/`. Las reglas para contribuir están en `CONTRIBUTING.md`.

## How to use this plan

1. **Pick an item** whose status is `open`. Read the guides it names first.
2. **Claim it.** Open a draft pull request (or an issue) whose title starts with the item's code, for example `DX-4: Head Start locations`. Change the item's status here to `in progress` with the pull request number, in the same pull request.
3. **Follow the house rules.** `CONTRIBUTING.md` (one branch per change, tests pass, generated files never committed), `docs/adding-data.md` (the checklist for a new dataset), `docs/governance.md` (sources, licenses, privacy) and `docs/i18n.md` (every visible string in Spanish and English).
4. **Finish it.** When the item meets its done criteria, mark it `done` with the pull request number, or delete it and add a line to the change log at the end.
5. **Leave the generated files out.** The dictionary, the catalog, the inventory and the Spanish bundles are built when the site is tested and published, and git ignores them (`docs/generated-files.md`). Run `python generate.py` to see them on your computer. `site/js/knowledge_items.js` is still stored: after a conflict there, run `python knowledge.py`.

"Decision N" in this repository refers to FPR's internal decision log, which is not public (see the README). Each guide describes what the decision changed.

## Area 1. Data expansion

Keep adding relevant, open data about Puerto Rico.

### Where it stands

- About 180 data sources and 270 published files, in the fields listed in `docs/domains.md`. Live counts: `python governance.py`.
- **The wanted-data list** (`site/data/wanted.json`, 207 rows, reconciled with what is published on 2026-12-16 in pull request 228): 95 live (12 of them in part, with what is missing in `gap`), 1 building, 41 checked (source tested, not built), 23 candidates (not tested), 47 blocked (the reason and date in `check`). Visitors see it on each field's "What is planned" list. `tests/test_wanted.py` keeps it honest.
- **The map layers of decision 136** (housing H, economy E, public money P, education D): H1, H2, H4 to H7, H9, E1, E2, E4, P1, P2, P4 and D1 to D5 are built (`docs/layers.md`, `docs/tract-layers.md`, `docs/program-areas.md`, `docs/money-layers.md`, `docs/school-measures.md`). H3 (vacant homes by tract) was left out on purpose: too few tracts had a reliable estimate (pull request 233).
- Earlier plans with steps still open: `docs/data-expansion-proposal-2026-11.md`, `docs/energy-proposal-2026-11.md`, `docs/geodatos-mipr-plan.md`, `docs/health-conditions-proposal-2026-11.md`, `docs/geoai-sources-proposal-2026-11.md`. Data that needs an agency's permission is in `OUTREACH_BLOCKED_DATA.md` (drafts, not sent).

### Pending work

| Code | Item | Status | Start here |
|---|---|---|---|
| DX-1 | **D6: CRECE test results by municipio** as a map layer. | in progress (pull request 294) | `docs/crece.md`, `crece_results.py`; the layer pattern of pull request 251 |
| DX-2 | **P3 and E7** of decision 136. The decision log (outside the repo) says: P3 = New Markets Tax Credit investments by tract, by year (CDFI Fund public release; investor and lender names not shown; whether the tract column is complete for Puerto Rico was not confirmed). E7 = businesses by 1 km² hexagon (Overture places, counts only). Both approved, not built. H8 (home loans by census tract) was built in pull request 303 (`docs/hmda-tracts.md`). E3 = night-time light by barrio, 2012-2025 (NASA Black Marble, already held): the project lead said no for now on 2026-12-14. | open (P3, E7); E3 declined for now | P3: open the CDFI Fund release file and count Puerto Rico rows with a tract first. Each follows the layer pattern of pull request 251. |
| DX-3 | **The next ACS 5-year window (2021-2025)**, due in December 2026. The freshness check reports it; a few scripts name their years in the code. | open | Issue 11 lists the edits (`small_area.VINTAGES`, `housing.LATEST`, `ssi_gap.VINTAGE`, `women_labor.WINDOWS`) and the rebuild order, ending with `python wcrp_rvi.py`. Needs a local machine (the files are large). |
| DX-4 | **Build the "checked" rows** of the wanted-data list: the source is tested and the license is known. Good first items: Head Start locations, College Scorecard, ACS education, ACS race and ethnicity, population estimates by age, EIA-923, wind turbines, antenna towers, tide gauges, EPA air quality. | in progress (2026-12-19: tide gauges, air quality monitors, antenna towers and wind turbines built, `docs/dx4-point-layers.md`; population by age group 2010-2025, `pep_age.py`; generation by fuel and plant, `eia923.py` (`docs/energy.md`); ACS graduate degrees, private school and race and ethnicity (`docs/small-area.md` section 9); College Scorecard outcomes and costs, `scorecard.py` (`docs/colleges.md`); San Juan National Historic Site visits 1979-2025, `nps_visits.py`; municipal bus stops without a timetable, `ntm_stops.py` (`docs/dx4-point-layers.md`); 30 checked rows left) | `site/data/wanted.json` (`status: "checked"`), `docs/adding-data.md` section 3 |
| DX-5 | **Test the candidate rows** (23): try the source with a real request, record the license, and move each row to `checked` or `blocked` with the date. Examples: County Business Patterns, Nonemployer Statistics, BEA GDP, building permits, vital statistics by municipio, DOE energy burden. | open | `site/data/wanted.json` (`status: "candidate"`) |
| DX-6 | **Close the gaps of rows that are live in part** (12 rows with a `gap`), for example outage events by place, internet by block group, electricity costs by tract. | open | `site/data/wanted.json` (`status: "live"` with `gap`) |
| DX-7 | **Blocked sources.** Recheck each blocked row once a year (the reason may no longer hold, as happened with the election results), and keep the permission letters ready for FPR to send. | open | `OUTREACH_BLOCKED_DATA.md`; never download a blocked source before its permission is on file. |
| DX-8 | **Planning Board geodata** (MiPR): the groups not yet built, including zoning (Calificación). | open | `docs/geodatos-mipr-plan.md` section 4 |

### Done when

- A new dataset passes every check of `docs/adding-data.md` section 4: a contract record, a dictionary entry for every field, its source with license and credit line, Spanish for every label, the twelve data standards (`docs/data-standards.md`, section 13), and the page budgets.
- Its row in `site/data/wanted.json` says `live` (with `gap` if it is partial) and names its files.
- If it has a refresh rhythm, it has an entry in `refresh/sources.json` (area 3, GV-8).

## Area 2. Plans, studies and RAG indexes as a source

A new capability: bring existing plans and studies into the observatory, so a person can see what is planned for a place, not only what has happened.

### Why

Plans and studies hold information that public datasets do not:

- **What is planned:** actions, projects, initiatives and programs, with where, when and who leads them.
- **What needs money:** unfunded needs and actions waiting for a source of funds, with cost estimates where the plan gives them.
- **Data a study collected:** surveys, counts and inventories that a study gathered but did not publish as a dataset, or published only as a table in a PDF.

Much of this can be mapped (to a municipio, a barrio, a community or a point) and shown beside the observatory's other data, **with the plan or study itself as the source**.

### Where it stands

- **The precedent: the Act 60 Knowledge Area** (`act60.html`, pull request 292). Its data come from reports, not from a public dataset: DDEC's 2024 performance evaluation of the incentives, DDEC's 2026 annual report and a GAO report. `site/data/act60.json` holds one row per figure, with its program, year, measure, value and unit, and with `source` (the report's address down to the page, `#page=18`), `source_locator` (the figure or table, for example "Fig 17"), `evidence` and `verification_note`. The brief (`docs/analysis/act60/README.md`, built by `make_page.py`) links every number to its page and shows the arithmetic checks against the report's own totals. `tests/test_act60.py` keeps it. **Area 2 follows this pattern:** a figure or item taken from a report carries the report as its source, the exact page and table, and a note on how it was checked.
- **The pilot (2026-12-18, `docs/plans.md`).** `plans.py` builds `site/data/plan_items.json`: 344 items (actions, projects, programs and costs) from six public plans: the hazard mitigation plans of Trujillo Alto (2021), Aguadilla (2024), Guaynabo (2022) and Naguabo (2021), the State Hazard Mitigation Plan 2021 (its table of mitigation actions) and the 2018 recovery plan's economic development courses of action. Each item has its page (`#page=`), table or section, a quote checked against the PDF's text, and its municipio or barrio where the plan names one. The items are AI-assisted drafts: every one says `reviewed=false` until a person checks it (AP-5). The brief is `docs/analysis/plans-pilot-2026-12/README.md`.
- Before the pilot, nothing in the repository extracted items from plans in bulk. Close relatives that already exist:
  - The Planning Board's four-year capital program by municipio (`pica.py`, `spending_pica.json`; `docs/spending.md`): planned public investment, from a published table.
  - The WCRP Knowledge Area (`docs/wcrp.md`): the vulnerability index and the Social Capital map of the Whole Community Resilience Planning program, a HUD CDBG-DR program. Its files' license reviews stay open until PRDOH confirms re-use.
  - FPR's own studies turned into live pages ("FPR Research in Data", `housing.html`).
- **Candidate sources** (each needs its terms checked before use, rule 4.1 of `docs/governance.md`):
  - FPR's searchable index (RAG) of WCRP community resilience plans and deliverables: 79 communities in 25 municipios, 62 with a plan approved by PRDOH. It holds existing conditions, vulnerability and capacity analyses, resilience actions and prioritized actions by community. **Start here:** it is FPR's own program, already split by community and stage, and its prioritized actions are what this area wants.
  - The Puerto Rico State Hazard Mitigation Plan and the municipal hazard mitigation plans (mitigation actions by municipio, with priority and lead agency).
  - Municipal recovery plans, municipal land-use plans (Planes Territoriales) and the island land-use plan.
  - The CDBG-DR and CDBG-MIT action plans and their amendments (programs and money by program).
  - Economic development strategies and plans (island, regional and municipal).
  - Studies by universities, agencies and nonprofits that publish tables in reports.

### Design (proposed; the project lead approves it before AP-2 starts)

- **One register of plans and studies:** `plans_src/plans.json`. One record per document: title, publisher, date, version, address, kind (`hazard_mitigation`, `community_resilience`, `economic_development`, `land_use`, `recovery`, `action_plan`, `study`), geography it covers, license or terms as stated, the date its terms were read, and whether its content may be republished.
- **One file of extracted items per plan:** `plans_src/items/<plan_id>.json`. Each item has:
  - `type`: `action`, `project`, `program`, `unfunded_need`, `finding` or `data_point`;
  - title and description in the plan's language, with an English or Spanish version marked as a translation;
  - place: the GEOID of a municipio, barrio or tract, a community id of `wcrp.geojson`, or a point; `null` with a reason when the plan names no place;
  - status as the plan states it (`proposed`, `prioritized`, `funded`, `in_progress`, `done`, `unknown`) and the date of that statement;
  - cost estimate, funding sought and funding source, as text and as a number in dollars of the plan's year (data standard 6);
  - timeframe, lead agency or partner, hazard or topic, and the observatory domains it belongs to;
  - **the citation:** the plan, the page or section, and a short quote, in the same fields Act 60 uses (`source` with `#page=`, `source_locator`, `verification_note`); every item must point back to where it is written;
  - how it was extracted (`manual` or `ai_assisted`), who reviewed it and when.
- **A builder:** `plans.py` checks the register and the items and writes `site/data/plan_items.json` (and a GeoJSON for items with a point). It joins items to places through the crosswalk (`docs/geography.md`).
- **Extraction helpers** live outside the build (`tools/plans/`): they read a PDF or query the RAG index and write a draft items file. **A draft is never published as is.** A person checks each item against its page before the item's `reviewed` field is set. *Decided 2026-12-18 (AP-1):* `plans.py` publishes unreviewed items with `reviewed=false` and the file says so, so the drafts can be seen and checked; a page shows that mark beside each item.
- **On the site:** a map layer "Planned actions" (points and municipio counts, filtered by plan kind, type and status), a municipio panel section "What is planned here", and a Knowledge Area "Plans and studies" that lists the plans and lets a reader compare what different plans say about the same place.

### Pending work

| Code | Item | Status | Start here |
|---|---|---|---|
| AP-1 | **Decide the design and the first plans.** The project lead approves the schema above (or changes it) and picks two or three plans for a pilot. *2026-12-18:* the pilot used three public plans instead of WCRP (WCRP content waits for PRDOH's re-use review). The project lead approved the recommended options: the schema as built (`docs/plans.md`); unreviewed items are published with `reviewed=false` and the file says so; the next plans are the other municipal hazard mitigation plans. | done | `docs/plans.md`, "Decisions" |
| AP-2 | **The register and the schema.** `plans_src/plans.json`, the items schema, `plans.py --check`, a test that fails on an item with no citation, no review or an unknown place, and contract records for the outputs. | done (pilot, 2026-12-18) | `plans.py`, `tests/test_plans.py`, `docs/plans.md` |
| AP-3 | **Terms and permission for each plan.** Record what each plan's publisher allows (rule 4.1). For WCRP content, the PRDOH re-use review of `docs/wcrp.md` applies (*2026-12-19:* FPR's project lead confirmed PRDOH's agreement to re-use the approved plans publicly); content about federal grant programs keeps its Finance and Compliance review. *2026-12-18:* the three pilot plans are recorded as "not stated" (government documents with no stated license), with a Compliance review on `plan_items.json` because the plans name CDBG-DR, CDBG-MIT and FEMA programs. | in progress | `docs/governance.md` 4.1, `dictionary_src/licences.json`, `dictionary_src/datasets.json` |
| AP-4 | **Extraction tooling.** A script that turns a PDF section or a RAG answer into a draft items file, with page numbers and quotes. Uses AI only to draft; marks every item `ai_assisted`. Keeps personal names and contact details out (rule 4.2). *2026-12-18:* PDF extractors for the pilot plans, one general reader for the municipal hazard mitigation plans (`hmp_tables.py`, `extract_municipal_hmp.py`) and `tools/plans/verify.py`, which checks every quote and cost against its page. *2026-12-19:* `extract_wcrp.py` reads the WCRP community plans PRDOH posts (35 plans). *2026-12-21:* the hazard mitigation plans of 21 municipios with WCRP communities (1,025 items), with patterns that remove residents' names, house numbers and home coordinates, and shorter quotes where the text tools mix columns. Not yet: the RAG path, and text recognition for scanned plans. | in progress | `tools/plans/` |
| AP-5 | **Pilot extraction and review.** Extract the pilot plans, review every item against its page, and build `plan_items.json`. *2026-12-18:* extracted and built (143 items from three plans, then 201 more from the Aguadilla, Guaynabo and Naguabo plans; all quotes found on their page). *2026-12-19:* 539 actions of 35 WCRP community plans, all quotes found on their page. The person's review of each item is still to do. | in progress | `docs/plans.md`, "One item" and "Next steps" |
| AP-6 | **Map layer and municipio panel.** A "Planned actions" layer and a "What is planned here" section, both linking each item to its page in the plan. *2026-12-19:* the project lead chose to show plan items on the existing WCRP communities layer first: a community's card lists its plan's actions, items of other plans linked to it, and its municipio's hazard mitigation plan (`docs/plans.md`, "WCRP community plans"). | in progress | `docs/adding-data.md` section 6, `site/js/core/layers.js`, `site/js/core/panel.js` |
| AP-7 | **Knowledge Area "Plans and studies".** The list of plans, items by place, status and funding gaps, and a comparison across plans for one place. | open (after AP-5) | `docs/knowledge-areas.md` |
| AP-8 | **Study data that is not published as a dataset.** For a table inside a report: extract it as a series with the report as its source, a dictionary entry that says it comes from a study (with its method and limits), and a check of a few values against the report. | open | The Act 60 pattern (`site/data/act60.json`, `docs/analysis/act60/`, `tests/test_act60.py`); `docs/adding-data.md`; data standard 12 (`docs/data-standards.md`, section 11) |
| AP-9 | **Keep plans current.** A plan has versions and amendments. Record the version in the register, let the freshness check watch each plan's page (area 3), and show the date of each item's statement. | open | `freshness.py`, `refresh/sources.json` |

### Done when

- Every published item points to a plan in the register and to a page or section in it, and a person has reviewed it.
- The plan's terms are on record, and the plan is credited on the map, in the panel and in every saved file (`site/data/credits.json`).
- A reader can tell a plan's intention from a fact: items say "planned", "prioritized" or "funded" as the plan states, with the date of the plan, and never "done" unless a source says so.
- No personal data is published (rule 4.2), and the area carries the AI-assisted notice while AI-drafted items are on it.

## Area 3. Data governance: standards, harmonization and automated updates

### Where it stands

- **The policy:** `docs/governance.md`, version 0.1, not yet adopted by FPR. The page is `governance.html`, marked as in review.
- **The data contract:** `dictionary_src/datasets.json`, checked by `contract.py`, which fails the build on an unregistered file, an unknown source, a license laxer than its sources and more.
- **The data dictionary:** `dictionary_src/` (entries, sources, glossary), built by `dictionary.py`; every published field needs an entry.
- **The twelve data standards:** `docs/data-standards.md`. All twelve are now `required`: `node tests/data_standards.js --check` stops a pull request that breaks one. Steps 1 to 9b of the harmonization plan (`docs/data-standards-plan-2026-12.md`) are merged: periods and dates, units and dollars, places and boundaries, statuses for missing values, a register of 99 lists of classes, a register of 23 subjects that two or more sources measure, a header in every file, and a Data Package schema for every file. The files that differ for a stated reason are listed in `dictionary_src/standards_exceptions.json`.
- **Automated updates:** `docs/automation.md`. A cheap daily check (`freshness.py`, `freshness.yml`) asks each source whether it published something new; `rebuild.yml` rebuilds only what changed and opens a pull request as the GitHub App; the nightly transit refresh merges by itself. The report is issue 11, "Data freshness". The same run watches the terms pages of the sources and the expiry of credentials.

### Pending work: governance and standards

| Code | Item | Status | Start here |
|---|---|---|---|
| GV-1 | **Adopt the policy and assign the roles in writing.** | needs decision | `docs/governance.md` section 7, steps 1 and 6 |
| GV-2 | **A license for FPR's own figures and text**, and the license and credits inside a published file saved whole from the Data management page or the dictionary. | needs decision, then open | Section 7, step 2; `site/js/download.js` does it for files the pages make |
| GV-3 | **A position on sources that state no license** (28 sources, 59 files), by kind of publisher. | needs decision | Section 7, step 4; `dictionary_src/licences.json` (`unstated`) |
| GV-4 | **Replace "the link works" with a reading of the terms** for the sources whose last check recorded only that. Each reading is recorded with `source_terms.py --renew`. | open | Section 7, step 3; `python source_terms.py` |
| GV-5 | **The catalog in schema.org terms** (data standards step 9, last part), so dataset search engines can list the datasets. | needs decision | `docs/data-standards-plan-2026-12.md`, decision (c); it waits for the Compliance review of the grant-funded pages |
| GV-6 | **Show the lineage and the comparison of sources** on the data dictionary page (today it is only in the full dictionary file and the DCAT catalog), in both languages. | open | Section 7 ("lineage"); `dictionary_src/sources.json` (`authority`, `lineage`) |
| GV-7 | **One rule for small numbers** checked by a program for every new file, instead of each dataset's own floor. | open | `docs/data-standards.md` section 7 |
| GV-8 | **Shrink the standards exceptions.** Work through `dictionary_src/standards_exceptions.json` (most are lists of classes and formats) and fix the files that can be fixed. | open | `docs/data-management.md` section 14 |
| GV-9 | **FPR decisions on continuity:** a DCAT contact address, a backup person for local rebuilds, where raw downloads are kept, the times for incidents and removal requests, a persistent identifier for the quarterly snapshot, the independent reviewer of the monthly spot check, and the legal review of the Terms & Conditions. | needs decision | Section 7, rows marked "FPR" |
| GV-10 | **Enforce the second approval** of rule 4.8 in the repository settings. | needs decision | Section 7; an administrator changes the ruleset |

### Pending work: automated updates

| Code | Item | Status | Start here |
|---|---|---|---|
| AU-1 | **Fix the ACS 5-year and EIA power plant checks.** | done (pull request 280, merged 2026-12-17) | `freshness.py` |
| AU-2 | **Confirm the ACS check after pull request 280.** The first report after the merge (2026-12-17) shows the ACS row going from 2026 to 2024, which looks like the old answer meeting the new probe, not a new release. Check that the next run settles, and that the row then reports the 2021-2025 window only when the Census Bureau publishes it (then do DX-3). | open | Issue 11; `refresh/sources.json` (`acs5`) |
| AU-3 | **SAMHSA treatment facilities check** answers 403 since 2026-11-24. The site refused all the programs tried on 2026-12-31 (this check's own name, curl and a web reader), even for its robots.txt; a contact address alone, as for BLS, was not tried. So the check is now a quarterly reminder for a person, and the unit `community` keeps the published counts. Left to do before the next edition (the 2025 one came out in March 2026): a way for the build to read the two Excel files a person downloads. | in progress | Issue 11; `refresh/sources.json`; `docs/community.md` |
| AU-4 | **IEPR públicos check** fails on the site's certificate since 2026-11-24. The site leaves out its intermediate certificate; the check now adds it from `refresh/ca/`, with the certificate check on. On 2026-12-31 the certificate passed, but the site itself answered 503 (out of service). | in progress: confirm when the site is back | Issue 11; `freshness.py` |
| AU-5 | **Terms pages that changed** (19 in the report of 2026-12-17): a person reads each page and records it, or re-records the reference when only a date or counter changed. | in progress (pull request 293 re-records 18) | Issue 11; `python source_terms.py --renew` / `--read` |
| AU-6 | **The NASA Earthdata credential runs out on 2027-01-02.** Renew it and record the new day. | open | `dictionary_src/credentials.json`; `docs/automation.md`, "Credentials" |
| AU-7 | **More units that rebuild by themselves.** Today every automatic rebuild opens a `[review]` pull request because each unit reads at least one reviewed source. Split units so routine sources can merge alone, and record the expiry day of the 6 credentials that have none. | open | `refresh/sources.json` (`review`, `human_if_changed`); `docs/automation.md` section 2 |
| AU-8 | **Stale bot pull requests.** A rebuild pull request that falls far behind `main` should close itself when a newer one replaces it, so they do not pile up. | open | `rebuild.yml` |
| AU-9 | **Every new dataset gets a freshness entry** (or a written reason why not), so the check covers the whole source register. A test can compare `refresh/sources.json` with the contract. | open | `refresh/sources.json`, `tests/` |

### Done when

- An item of section 7 of `docs/governance.md` is removed from that table, and the counts there are updated from `python governance.py`.
- A standards item leaves fewer exceptions, and `node tests/data_standards.js --check` passes.
- A freshness item makes its row in issue 11 pass or disappear, and `docs/automation.md` says how it works.

## Area 4. Interactive visualizations in the Knowledge Areas

Make it easy and consistent to build good interactive charts and maps in the Knowledge Areas.

### Where it stands

- **30 Knowledge Areas** are published (`knowledge_src/items.json`; `docs/knowledge-areas.md`). Four are plain published (Housing, Women in the labor force, Budget and public spending, Opportunity Zones 2.0); 26 keep the "In review" marker.
- Maps use MapLibre and the shared engine (`site/js/core/`). Colors come from one place, `site/js/core/palettes.js`, checked for color-vision deficiency (`docs/palettes.md`).
- **Charts are written page by page.** About 56 page scripts draw their own SVG, and the same kinds of chart are written again and again (`lineChart`, `spark`, `bars` appear in several files). One page loads Chart.js. 27 analyses have a page generator under `docs/analysis/*/make_page.py`.
- In flight: the Electric service reliability area (pull request 232), stalled and in conflict with `main`.

### Pending work

| Code | Item | Status | Start here |
|---|---|---|---|
| VZ-1 | **A visualization guide**, `docs/visualization.md`: which chart for which question, the palettes, labels and units, how to show margins of error and missing values (data standards 5 and 8), tooltips, keyboard use, phone sizes, both languages, and when to use a map instead. | done (19 Dec 2026: `docs/visualization.md`) | `docs/palettes.md`, `docs/workspace.md`, `docs/data-standards.md` |
| VZ-2 | **A shared chart module**, `site/js/core/charts.js`: line, bar, small multiples, dot plot and sparkline, with tooltips, keyboard focus, `T()` strings, the shared palettes, margins of error, a "save as CSV" through `saveFile` and an accessible table behind each chart. Tests in `tests/` like the other core modules. | done (19 Dec 2026: also rows of bars, `css/charts.css`, `tests/charts.test.js`) | `site/js/core/stats.js` and `format.js` for the pattern; the repeated functions in `site/js/*_page.js` |
| VZ-3 | **Move existing areas to the shared module**, one area per pull request, with before and after captures from `tests/browser/`. Start with the pages that repeat `lineChart` and `spark`. | in progress (Substance use done with VZ-2; the order is in `docs/visualization.md`, section 11) | `tests/browser/README.md` |
| VZ-4 | **A Knowledge Area template** (a generator like the `make_page.py` scripts) that writes a new area's page, registry item, Spanish scope, route budget and tests, so a new area starts with the shared top bar, tabs, notice and charts. | open | `docs/knowledge-areas.md`, "Adding an area" |
| VZ-5 | **Finish the Electric service reliability area** (pull request 232): bring it up to date with `main`, rebuild the generated files and make its checks pass. | in progress (pull request 232, stalled) | `docs/knowledge-areas.md` |
| VZ-6 | **Take areas out of review.** For each of the 26 areas with the marker, list who must review it (the `reviewer` field), collect the review, and drop the marker when it is done. | needs decision | `knowledge_src/items.json` (`review`, `reviewer`) |
| VZ-7 | **Planned actions in the areas.** Once area 2 has items, show what is planned beside what has happened in the relevant areas (for example, WCRP and hazards). | open (after AP-5) | Area 2 |
| VZ-8 | **Accessibility and phone checks for charts**: contrast, focus order, screen-reader text and narrow screens, measured on every area page. | open | `tests/browser/` |
| VZ-9 | **Simulations**: one area page that plays simulated hazards step by step with one shared control (`site/js/sim_player.js`). Storm surge by hurricane category first (NOAA SLOSH), then road closures (own estimate, needs a specialist's review). | in progress (both built 2026-12-23; the flood button and the fires by month 2026-12-24; tsunami evacuation on foot 2026-12-28) | `docs/simulations.md`, `surge_surface.py`, `road_closures.py`, `fires.py`, `tsunami_walk.py` |

### Done when

- A chart on an area page uses the shared module, has a table and a CSV behind it, reads well on a phone, works with the keyboard, and has every string in both languages.
- The page stays within its budget in `dictionary_src/routes.json`.
- A new area can be started from the template and passes `tests/knowledge.test.js` with no hand edits to generated files.

## Change log

- 2026-12-17: first version, with the four areas set by the project lead. Same day: the Act 60 Knowledge Area added as the pattern for area 2.
