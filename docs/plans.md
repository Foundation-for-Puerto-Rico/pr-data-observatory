# Plans and studies as a source (roadmap area 2)

**Status: pilot, December 2026.** Three public plans, 143 items, drafted with AI assistance and not yet reviewed by a person. The file is published as data only; no page, map layer or panel shows it yet (roadmap AP-6 and AP-7).

Plans hold what public datasets do not: what a government or a community intends to do, where, at what cost, with what money and who leads it. This guide says how the observatory takes that from a plan, item by item, with the plan as the source and the page where it says so. It follows the Act 60 Knowledge Area, whose figures come from reports with a page and a table for each one (`site/data/act60.json`, `docs/analysis/act60/`).

## What is in the pilot

| Plan | Kind | Date | What was taken | Items |
|---|---|---|---|---:|
| Municipio de Trujillo Alto, Plan de Mitigación contra Peligros Naturales | hazard mitigation (municipal) | 2021 | the action plan, Tables 70 to 75 (PDF pages 246 to 267) | 61 |
| 2021 Puerto Rico State Natural Hazard Mitigation Plan | hazard mitigation (island) | 2021-08 | Table 6-3, goals, objectives and actions with agencies, funding sources and period (PDF pages 378 to 388) | 42 |
| Transformation and Innovation in the Wake of Devastation: An Economic and Disaster Recovery Plan for Puerto Rico | economic development and recovery | 2018-08-08 | the 40 courses of action of the Economic sector (ECN 1 to ECN 40) | 40 |

Why these three: they are public, they are in a table or a fixed card format that a program can read, and together they cover the three things the roadmap asks for. The municipal plan gives places (barrios and communities), costs, funding sought and status. The state plan gives island-wide actions, lead agencies and funding programs. The recovery plan gives economic development actions with cost estimates and funders. The roadmap's first recommendation, the prioritized actions of the WCRP community plans, waits on PRDOH's confirmation that their content can be re-used (`docs/wcrp.md`); the method here applies to them unchanged once it comes.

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
| `id`, `plan`, `code` | `<plan id>:<the plan's own number>`, for example `trujillo_alto_hmp_2021:PE-30` |
| `type` | `action`, `project`, `program`, `unfunded_need`, `finding` or `data_point` |
| `title` | a short title in Spanish and English; `translated` names the language that is a translation |
| `text`, `lang`, `category` | the plan's text for the item (with any text left out, see Privacy), its language, and the plan's own section or objective |
| `status` | `value` (`proposed`, `under_evaluation`, `prioritized`, `funded`, `in_progress`, `done`, `dropped`, `unknown`), `as_stated` (the plan's words) and `as_of` (the date of the statement, which is the plan's date) |
| `priority` | `high`, `medium`, `low` or `unknown`, and the plan's word |
| `cost` | `usd` (whole dollars; `usd_high` for a range), `dollars_of` (the plan's year: data standard 8, nominal dollars), `kind` (`estimate`) and `as_stated` |
| `funding` | `sources_as_stated`, `programs` (the register's list, `plans.py` `PROGRAMS`), `secured` (`approved` only when the plan says so; otherwise `not_stated`) and the benefit the plan claims |
| `timeframe`, `lead` | as stated, with the first and last year when the plan gives years |
| `places` | `level` (`island`, `municipio`, `barrio`), `geoid` from the geography crosswalk and `basis`: `stated` when the plan names the place, `inferred` when it describes a place without naming its municipio (then `place_note` says why) |
| `named_places` | communities, urbanizations and sectors as the plan writes them. They are not placed on a map until a source of community outlines is agreed |
| `citation` | `source` (the plan's address with `#page=` of the PDF page), `page`, `page_end`, `printed_page`, `source_locator` (table and item) and `quote` (up to 60 words, exactly as printed) |
| `extraction` | `manual` or `ai_assisted`, the tool and the date |
| `review` | `status` (`draft` or `reviewed`), `by` (a role, never a person's name), `date`, and `quote_check` (written by `verify.py`) |

The published file (`site/data/plan_items.json`) flattens this into one record per item, adds the centroid of the item's smallest place as `lon`/`lat` (a place to draw it, never its exact location), a table of the plans with the sum of each plan's costed items, and the number of items by municipio.

## How to add a plan

1. **Check the source and its terms** (`docs/governance.md`, rule 4.1). Record the plan in `plans_src/plans.json`: address, date, version, number of pages, the offset between PDF and printed page numbers, the sections you will take, and what its terms say on the day you read them. Add its source record to `dictionary_src/sources.json` and its Spanish to `dictionary_src/es/sources.json`, and a record in `dictionary_src/licences.json` when it states no license. Take the reference of its terms page with `python source_terms.py --record`.
2. **Draft the items with a tool.** Copy the closest tool in `tools/plans/` (a table that runs across pages: `extract_trujillo_hmp.py`; a table printed sideways: `extract_state_hmp.py`; one card per item in two columns: `extract_recovery_coa.py`). A tool reads the PDF, maps the plan's words for status, priority, hazard and funding to the register's lists, and merges the curation file. It never invents a figure: what the plan does not state stays `null`.
3. **Write the curation file.** A short title in each language, the kind of item, the barrios and communities the item names, and any text to leave out. Name a barrio only when the plan names it; a place the plan calls a barrio but that is not a Census barrio stays in `named_places`, and the tool says so in `place_note`.
4. **Check every item against its page:** `python tools/plans/verify.py <plan id>`. It finds the quote and the cost on the cited page of the PDF and records the result and the PDF's sha256. An item that fails is not published.
5. **Review.** A person opens each item's page (the `source` link), reads the item against it, and sets `review.status` to `reviewed` with the reviewer's role and the date. Until then the item is published with `reviewed: false` and every page that shows it must say that it was drafted with AI assistance and not yet reviewed.
6. **Build:** `python plans.py`, then the generators listed in `docs/adding-data.md` section 3, step 11.

## Rules

- **An item is an intention, not a fact.** It says what the plan proposed on the plan's date. A status of `done` or `funded` is what the plan itself said; a page shows it as "done, according to the plan of 2021".
- **Never add costs of different plans.** Plans estimate in different ways and in dollars of different years. `plans.py` sums costs only within one plan, and only the items that have a cost.
- **Possible funding is not money awarded.** `funding.programs` lists what the plan hoped to use. Only `secured: approved` says the plan reported an approval.
- **Privacy** (`docs/governance.md`, rule 4.2). No names, e-mail addresses or telephone numbers of people, and no street number or lot of a private home. The Trujillo Alto plan's committee table (names and e-mails of officials) is not taken; two items have a lot number or a house number left out of their text and quote (`plans_src/curation/trujillo_alto_hmp_2021.json`, `redact`). `plans.py` refuses an item that carries what looks like an e-mail address or a Puerto Rico telephone number.
- **Federal grant programs.** The plans name HUD CDBG-DR and CDBG-MIT and FEMA programs as funding sources. The file's contract record carries an open `compliance` review: Finance and Compliance review the wording before a page shows these items or they are used in external communication.

## What the pilot found

- **Reading the tables works and can be checked.** All 143 quotes and every stated cost were found on their cited page by a program (142 exactly, 1 word by word in a table whose columns the text tools interleave).
- **The plans use different words for the same thing.** "Estrategia del plan anterior, no completada", "Estrategia nueva", "En evaluación", "En diseño" and "Completado" in the municipal plan; "(*)" for actions carried over from 2016 in the state plan; no status at all in the recovery plan. The register's status list keeps the plan's words beside the common value.
- **Most plans name communities, not census areas.** Of the 61 municipal items, 9 name a Census barrio, 46 name a community, urbanization or sector, and 12 name no place below the municipio. A map of plan items by community needs community outlines, for example the WCRP community polygons or a gazetteer.
- **Costs are uneven.** The municipal plan gives a cost for 54 of 61 items (about $208.0 million in 2021 dollars, including 8 items it reports as done); the state plan gives none; the recovery plan gives one for 32 of its 40 economic actions (about $6.3 billion in 2018 dollars, counting the lower end of one range).
- **Plans repeat themselves.** The municipal plan lists the same storm drain study for Barriadas González and Lomas de Santa Marta twice (P-7 and PE-20, $2,210,000 each). The items keep both, as printed; a total of the plan counts it twice, and a page should say so.

## Decisions

On 2026-12-18 the project lead approved the recommended options (roadmap AP-1):

1. The item schema as built ("One item" above).
2. Unreviewed items are published with `reviewed=false`, and the file and any page that shows them say so. A person's review sets `review.status` item by item.
3. The next plans are the other municipal hazard mitigation plans, in the same format as Trujillo Alto's. The WCRP community plans follow once PRDOH confirms re-use.

## Next steps (roadmap area 2)

- **Review the 143 items** (AP-5) and set `review.status`.
- **A "Planned actions" map layer and a "What is planned here" section of the municipio panel** (AP-6), from `plan_items.json`: counts by municipio, the items of a barrio at its centroid, each linked to its page.
- **A Knowledge Area "Plans and studies"** (AP-7): the list of plans, items by place, status and funding gaps.
- **More plans:** the other municipal hazard mitigation plans the Planning Board publishes (same table format as Trujillo Alto for most of them), the CDBG-MIT action plan, and the WCRP community plans once PRDOH confirms re-use.
- **Watch the plans for new versions** (AP-9): the three plans are listed as static sources in `refresh/sources.json` today. A new version of a plan is a new source and a new extraction; a check of each plan's page would report one.
