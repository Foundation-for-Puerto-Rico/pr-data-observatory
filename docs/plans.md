# Plans and studies as a source (roadmap area 2)

**Status: pilot, December 2026.** 41 public plans, 883 items, drafted with AI assistance and not yet reviewed by a person: six government plans (344 items) and the community resilience plans of 35 WCRP communities (539 items). The map's WCRP communities layer shows, for each community, its own plan's actions, the items of other plans linked to it and its municipio's hazard mitigation plan ("WCRP community plans" below). No other page shows the file yet (roadmap AP-6 and AP-7).

Plans hold what public datasets do not: what a government or a community intends to do, where, at what cost, with what money and who leads it. This guide says how the observatory takes that from a plan, item by item, with the plan as the source and the page where it says so. It follows the Act 60 Knowledge Area, whose figures come from reports with a page and a table for each one (`site/data/act60.json`, `docs/analysis/act60/`).

## What is in the pilot

| Plan | Kind | Date | What was taken | Items |
|---|---|---|---|---:|
| Municipio de Trujillo Alto, Plan de Mitigación contra Peligros Naturales | hazard mitigation (municipal) | 2021 | the action plan, Tables 70 to 75 (PDF pages 246 to 267) | 61 |
| 2021 Puerto Rico State Natural Hazard Mitigation Plan | hazard mitigation (island) | 2021-08 | Table 6-3, goals, objectives and actions with agencies, funding sources and period (PDF pages 378 to 388) | 42 |
| Transformation and Innovation in the Wake of Devastation: An Economic and Disaster Recovery Plan for Puerto Rico | economic development and recovery | 2018-08-08 | the 40 courses of action of the Economic sector (ECN 1 to ECN 40) | 40 |
| Municipio de Aguadilla, Plan de Mitigación contra Peligros Naturales | hazard mitigation (municipal) | 2024 | the action plan, Tables 81 to 86 (PDF pages 323 to 350); status "al 2023" | 50 |
| Municipio de Guaynabo, Plan de Mitigación contra Peligros Naturales | hazard mitigation (municipal) | 2022 | the action plan, Tables 75 to 80 (PDF pages 356 to 397) | 105 |
| Municipio de Naguabo, Plan de Mitigación contra Peligros Naturales | hazard mitigation (municipal) | 2021 | the action plan, Tables 69 to 74 (PDF pages 340 to 380) | 46 |
| Planes de Resiliencia Comunitaria of 35 WCRP communities (one record each, `wcrp_<community>_<year>`) | community resilience | 2025 and 2026 | the numbered resilience actions: each action's card (cost, time, parties responsible) where the plan has one, and the list of the other actions | 539 |

Why the first three: they are public, they are in a table or a fixed card format that a program can read, and together they cover the three things the roadmap asks for. The municipal plan gives places (barrios and communities), costs, funding sought and status. The state plan gives island-wide actions, lead agencies and funding programs. The recovery plan gives economic development actions with cost estimates and funders. The roadmap's first recommendation, the prioritized actions of the WCRP community plans, waits on PRDOH's confirmation that their content can be re-used (`docs/wcrp.md`); the method here applies to them unchanged once it comes.

The three municipal plans added the same day (Aguadilla, Guaynabo, Naguabo) follow the project lead's choice of the next plans ("Decisions" below). They are in the Planning Board's folder of approved plans updated by the municipalities, and they share Trujillo Alto's table layout, so one reader takes them all.

## The files

```
plans_src/plans.json              the register: one record per plan (address, date, version, pages, sha256 of the PDF, terms, credit)
plans_src/curation/<plan>.json    what a person adds to the rows a tool reads: short titles in both languages, kind of item, places, text to leave out
plans_src/items/<plan>.json       the items (written by the tools, then checked and reviewed)
tools/plans/                      the tools that read a plan's PDF and draft its items (outside the build; need pdfplumber and pypdf)
plans.py                          checks the register and the items and writes site/data/plan_items.json (build.py runs it)
tests/test_plans.py               keeps the rules below
```

## One item

Each item keeps the plan's own words and adds only what the observatory needs to find, place and compare it.

| Field | What it holds |
|---|---|
| `id`, `plan`, `code` | `<plan id>:<the plan's own number>`, for example `trujillo_alto_hmp_2021:PE-30`. When a plan prints the same number twice, the curation file gives one a new code (`recode`) and `printed_code` keeps the number as printed |
| `type` | `action`, `project`, `program`, `unfunded_need`, `finding` or `data_point` |
| `title` | a short title in Spanish and English; `translated` names the language that is a translation |
| `text`, `lang`, `category` | the plan's text for the item (with any text left out, see Privacy), its language, and the plan's own section or objective |
| `status` | `value` (`proposed`, `under_evaluation`, `prioritized`, `funded`, `in_progress`, `done`, `dropped`, `unknown`), `as_stated` (the plan's words) and `as_of` (the date of the statement, which is the plan's date) |
| `priority` | `high`, `medium`, `low` or `unknown`, and the plan's word |
| `cost` | `usd` (whole dollars; `usd_high` for a range), `dollars_of` (the year of the dollars: the year the cell states, as in "Costo a 2015", or else the plan's year; data standard 8, nominal dollars), `kind` (`estimate`; `sum_of_parts` when the cell gives figures for parts of one action and they are added; `unit_cost` when it gives a cost per structure, sign or square meter, so there is no total and `usd` is `null`) and `as_stated` |
| `funding` | `sources_as_stated`, `programs` (the register's list, `plans.py` `PROGRAMS`), `secured` (`approved` only when the plan says so; otherwise `not_stated`) and the benefit the plan claims |
| `timeframe`, `lead` | as stated, with the first and last year when the plan gives years |
| `places` | `level` (`island`, `municipio`, `barrio`), `geoid` from the geography crosswalk and `basis`: `stated` when the plan names the place, `inferred` when it describes a place without naming its municipio (then `place_note` says why) |
| `named_places` | communities, urbanizations and sectors as the plan writes them. They are not placed on a map until a source of community outlines is agreed |
| `citation` | `source` (the plan's address with `#page=` of the PDF page), `page`, `page_end`, `printed_page`, `source_locator` (table and item) and `quote` (up to 60 words, exactly as printed) |
| `extraction` | `manual` or `ai_assisted`, the tool and the date |
| `review` | `status` (`draft` or `reviewed`), `by` (a role, never a person's name), `date`, and `quote_check` (written by `verify.py`) |

The published file (`site/data/plan_items.json`) flattens this into one record per item, adds the centroid of the item's smallest place as `lon`/`lat` (a place to draw it, never its exact location), a table of the plans with the sum of each plan's costed items (one sum per year of dollars when a plan states costs in dollars of several years, and then no total), and the number of items by municipio.

## WCRP community plans

The Whole Community Resilience Planning (WCRP) program of the Puerto Rico Department of Housing (PRDOH), which Foundation for Puerto Rico runs, helps communities write a resilience plan. PRDOH approved 62 plans; it posts 38 of them as PDFs on the program's site (https://recuperacion.pr.gov/wcrp/). On 2026-12-19 FPR's project lead confirmed that FPR has PRDOH's agreement to re-use the content of the approved plans publicly; each register record says so in `terms.stated`, and the written record of the agreement is kept by FPR's WCRP team. The plans state no license, so their class stays `unstated`.

- **What is taken.** The numbered resilience actions ("Acción 1.2.1", "Acción de Resiliencia 3") of 35 of the 38 posted plans: 539 actions, 10 to 28 per plan. Where the plan has a card for the action (the community's prioritized actions), the card gives the cost, the time and the parties responsible, and the action's status is `prioritized`; an action only listed is `proposed`. A cost is kept as stated; it gets a dollar figure only when it is one figure or a simple range (237 actions); a cost per home or per year is a `unit_cost` with no total (38); the rest state none or a cost the reader cannot split (264). Names of residents, contact data and the plans' participant lists are not taken.
- **Not yet taken.** Three posted plans are scanned images with no text (Bélgica, Centro Urbano de Ponce, San Germán): they need text recognition and a person's check. The 24 other approved plans are not posted; FPR's copies (the WCRP search index, which gives no page numbers) would need their PDFs to be cited by page.
- **The reader.** `tools/plans/extract_wcrp.py <plan id>` reads the plan's text with `pdftotext -raw`, finds the action headings of each subrecipient's layout (summary tables, cards, one action per page), keeps the deepest numbering, joins the readings of one action that differ only by typing errors, and gives an action numbered twice with different text a new code (`-b`). `--list` prints the codes it finds, for the curation file. `verify.py` found the quote of all 539 actions on their page.
- **Links to the map's WCRP layer.** Each WCRP item names its community (`communities`, basis `plan`). `plans.py` also links an item of another plan to a community when the item names a place with the community's name in its municipio (basis `name`) or is placed in a barrio that covers more than 1% of the community's outline (basis `barrio`; outlines from `wcrp_poligonos.geojson`, barrios from `barrios.geojson`). In December 2026 that gives 4 items: three of Naguabo's plan (Río Blanco, Tropical Beach) and one of the 2018 recovery plan (Playita and Seboruco, by barrio). A link by name or barrio says where an item may apply, not that the plan meant that community. The published file gives each item's `wcrp` and `wcrp_basis` and a list `by_wcrp_community`.
- **On the map.** Clicking a WCRP community (its pin or its outline) opens its card with "What the plans say": its plan's actions (prioritized first, by page, each linked to its page), the items of other plans linked to it, and the number of actions of its municipio's hazard mitigation plan, or a line saying that plan is not on the map yet. The file loads with the first click. The card says the actions were drafted with AI assistance and not yet reviewed.

## How to add a plan

1. **Check the source and its terms** (`docs/governance.md`, rule 4.1). Record the plan in `plans_src/plans.json`: address, date, version, number of pages, the offset between PDF and printed page numbers, the sections you will take, and what its terms say on the day you read them. Add its source record to `dictionary_src/sources.json` and its Spanish to `dictionary_src/es/sources.json`, and a record in `dictionary_src/licences.json` when it states no license. Take the reference of its terms page with `python source_terms.py --record`.
2. **Draft the items with a tool.** For a municipal hazard mitigation plan, add an `extract` block to its register record (PDF pages of the action plan, municipio, the year of the status column, the six tables) and run `python tools/plans/extract_municipal_hmp.py <plan id>`: `hmp_tables.py` reads the tables by their header and the lines between rows, and reads Trujillo Alto's tables to the same text, field by field. For another kind of plan, copy the closest tool in `tools/plans/` (a table that runs across pages: `extract_trujillo_hmp.py`; a table printed sideways: `extract_state_hmp.py`; one card per item in two columns: `extract_recovery_coa.py`). A tool reads the PDF, maps the plan's words for status, priority, hazard and funding to the register's lists, and merges the curation file. It never invents a figure: what the plan does not state stays `null`.
3. **Write the curation file.** A short title in each language, the kind of item, the barrios and communities the item names, and any text to leave out. Name a barrio only when the plan names it; a place the plan calls a barrio but that is not a Census barrio stays in `named_places`, and the tool says so in `place_note`.
4. **Check every item against its page:** `python tools/plans/verify.py <plan id>`. It finds the quote and the cost on the cited page of the PDF and records the result and the PDF's sha256. An item that fails is not published.
5. **Review.** A person opens each item's page (the `source` link), reads the item against it, and sets `review.status` to `reviewed` with the reviewer's role and the date. Until then the item is published with `reviewed: false` and every page that shows it must say that it was drafted with AI assistance and not yet reviewed.
6. **Build:** `python plans.py`, then the generators listed in `docs/adding-data.md` section 3, step 11.

## Rules

- **An item is an intention, not a fact.** It says what the plan proposed on the plan's date. A status of `done` or `funded` is what the plan itself said; a page shows it as "done, according to the plan of 2021".
- **Never add costs of different plans.** Plans estimate in different ways and in dollars of different years. `plans.py` sums costs only within one plan, and only the items that have a cost.
- **Possible funding is not money awarded.** `funding.programs` lists what the plan hoped to use. Only `secured: approved` says the plan reported an approval.
- **Privacy** (`docs/governance.md`, rule 4.2). No names, e-mail addresses or telephone numbers of people, and no street number or lot of a private home. The Trujillo Alto plan's committee table (names and e-mails of officials) is not taken; two items have a lot number or a house number left out of their text and quote (`plans_src/curation/trujillo_alto_hmp_2021.json`, `redact`). The Naguabo plan names residents beside the homes where four of its projects are; their names and the place of their homes are left out of the text, the status and the quote (`plans_src/curation/naguabo_hmp_2021.json`). A pattern names the text to leave out, so that no file of the repository holds it. `plans.py` also refuses an item that names a resident ("Sr.", "Sra.", "residencia de la familia"). `plans.py` refuses an item that carries what looks like an e-mail address or a Puerto Rico telephone number.
- **Federal grant programs.** The plans name HUD CDBG-DR and CDBG-MIT and FEMA programs as funding sources. The file's contract record carries an open `compliance` review: Finance and Compliance review the wording before a page shows these items or they are used in external communication.

## What the pilot found

- **Reading the tables works and can be checked.** All 344 quotes and every stated cost were found on their cited page by a program (`tools/plans/verify.py`). In the first three plans 142 of 143 matched exactly and 1 word by word, in a table whose columns the text tools interleave. Small raised footnote marks inside a cell ("costa.92") are left out when the tables are read, and the check reads the page without them too.
- **One reader takes the municipal plans.** The four municipal plans share one table layout but draw it differently: some pages have ruled cells, others only a line between rows, and a row can continue on the next page. `tools/plans/hmp_tables.py` takes the columns from each page's header and the rows from the lines that cross the table, and gives the same text as the first, plan-specific reader for all 61 items of Trujillo Alto.
- **Costs come in dollars of different years, even within a plan.** Naguabo's plan gives costs "a 2015" (with what they represent in June 2021), "estimado 2020" and of 2021. The items keep the year each cell states; the plan has one sum per year and no total.
- **The plans use different words for the same thing.** "Estrategia del plan anterior, no completada", "Estrategia nueva", "En evaluación", "En diseño" and "Completado" in the municipal plan; "(*)" for actions carried over from 2016 in the state plan; no status at all in the recovery plan. The register's status list keeps the plan's words beside the common value.
- **Most plans name communities, not census areas.** Of the 61 municipal items, 9 name a Census barrio, 46 name a community, urbanization or sector, and 12 name no place below the municipio. A map of plan items by community needs community outlines, for example the WCRP community polygons or a gazetteer.
- **Costs are uneven.** The municipal plan gives a cost for 54 of 61 items (about $208.0 million in 2021 dollars, including 8 items it reports as done); the state plan gives none; the recovery plan gives one for 32 of its 40 economic actions (about $6.3 billion in 2018 dollars, counting the lower end of one range).
- **Plans repeat themselves.** The municipal plan lists the same storm drain study for Barriadas González and Lomas de Santa Marta twice (P-7 and PE-20, $2,210,000 each). The items keep both, as printed; a total of the plan counts it twice, and a page should say so.

## Decisions

On 2026-12-18 the project lead approved the recommended options (roadmap AP-1):

1. The item schema as built ("One item" above).
2. Unreviewed items are published with `reviewed=false`, and the file and any page that shows them say so. A person's review sets `review.status` item by item.
3. The next plans are the other municipal hazard mitigation plans, in the same format as Trujillo Alto's. The WCRP community plans follow once PRDOH confirms re-use.

On 2026-12-19 the project lead said that FPR has PRDOH's agreement to re-use the WCRP plans, and asked that the plan items be tied to the map's existing WCRP communities layer rather than a new layer: a community opens its plan's actions and the hazard mitigation actions of its area.

## Next steps (roadmap area 2)

- **Review the 883 items** (AP-5) and set `review.status`. For the WCRP plans, the program's planners know each plan best.
- **A "Planned actions" map layer and a "What is planned here" section of the municipio panel** (AP-6), from `plan_items.json`: counts by municipio, the items of a barrio at its centroid, each linked to its page.
- **A Knowledge Area "Plans and studies"** (AP-7): the list of plans, items by place, status and funding gaps.
- **More plans:** the other 74 municipal hazard mitigation plans the Planning Board publishes (`extract_municipal_hmp.py` with a curation file each; the plans the Planning Board updated itself may need a check of their table layout), the CDBG-MIT action plan, the three scanned WCRP plans and the 24 approved WCRP plans that are not posted. The hazard mitigation plans of the municipios with WCRP communities come first, so each community's card shows its municipio's actions.
- **Watch the plans for new versions** (AP-9): the 41 plans are listed as static sources in `refresh/sources.json` today. A new version of a plan is a new source and a new extraction; a check of each plan's page would report one.
