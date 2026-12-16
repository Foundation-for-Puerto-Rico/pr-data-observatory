# Learn: lessons on maps and spatial analysis

The Learn page (`learn.html`, "Aprende" in Spanish) teaches how a map answers a question, with the observatory's own data and tools as the examples. HANDOFF decision 106; the plan, the 17 lessons and the five steps are in `docs/learn-proposal-2026-11.md`. **All five steps are built: the page, all seventeen lessons, the printable workshop guide, the link that opens a map tool, and the links from the map's tools, layers and glossary pop-ups to their lesson.** Decision 137 made every lesson one the visitor does, and its step 6 added six more ("The six lessons of step 6"). Decision 138 added one about the Workflows page: **25 lessons** in all.

| Lesson | Part | What it teaches | Real example |
|---|---|---|---|
| A1 Layers and shapes | Read a map | Points, lines, areas and grids; vector and raster | Tourism places, Watersheds and streams, Barrios, Surface heat |
| A5 Counts and rates | Read a map | A count shows where the most is; a rate shows where it is most common | Tourism places by municipio, as a count and per 1,000 residents |
| B1 How many, how much | Ask a question | Counting by area (a spatial join); the mean against the median | Tourism places by barrio; Count my points |
| B2 What overlaps | Ask a question | An overlay: what falls inside what | Tourism places inside FEMA's flood hazard area and the protected areas |
| B3 What is near | Ask a question | A buffer: a ring at a set distance, and what falls inside | Five distances around the plaza of Ponce; the Area around a point tool |
| B4 How to get there | Ask a question | Network analysis: a walk along the roads beside the ring of the same distance | Walks of 5 to 20 minutes from the plaza of Ponce; the Walking time tool |
| B5 Between measurements | Ask a question | Interpolation, and why the observatory paints no surface between stations | The rain gauges, against Slope and Contour lines |
| B6 Where things concentrate | Ask a question | Equal cells; a concentration is not a hot spot | Tourism places in hexagons of 10 km² |

## The pieces

| File | What it holds |
|---|---|
| `learn_src/lessons.json` | **The registry:** the four parts (each with its name and its goal, the line under the name on the lesson list), every lesson (built or planned) and what the figures read. |
| `learn.py` | Checks the registry and writes `site/js/learn_items.js`. `--check` fails when that file is out of date. `build.py` and the tests run it. |
| `site/js/learn_items.js` | `window.LEARN`: the parts, the **built** lessons and the number still planned. No figure. Never edited by hand. |
| `site/js/learn_links.js` | `window.LEARN_LINKS`: for each map tool, layer and glossary term, the lesson that teaches it. Written by `learn.py`; see "Links to a lesson". |
| `learn_src/figures.js` | A Node helper that `learn.py` runs: the figures the map's own code must compute (the walk, the hexagons). |
| `learn_src/do_read.js` | Called by `figures.js`: the values and the right answers of the six lessons of "Read a map" that step 3 of decision 137 rebuilt (A1, A2, A3, A5, A6, A7). |
| `learn_src/do_ask.js` | Called by `figures.js`: the values and the right answers of the six lessons of "Ask a question" that step 4 of decision 137 rebuilt (B1 to B6). |
| `learn_src/do_judge.js` | Called by `figures.js`: the values and the right answers of the five lessons of "Judge a map" and "Take it further" that step 5 of decision 137 rebuilt (C1, C2, C3, D1, D2). |
| `learn_src/do_more.js` | Called by `figures.js`: the values and the right answers of the six lessons that step 6 of decision 137 added (A8, A9, B7, B8, B9, C4). |
| `learn_src/png8.js` | Reads the pixels of the Surface heat image, for `do_read.js` (A2) and `do_more.js` (A9). |
| `learn_profile.py`, `learn_src/profile.json` | The heights of the ground along one line from coast to coast, for lesson A9, read once from the USGS 3D Elevation Program and kept in the repository. `python learn_profile.py --check` checks the file without the network. The build does not run the script. |
| `learn_src/do_flow.js` | Run by `learn.py`: the values and the right answers of lesson D3 (decision 138), computed by the Workflows page's own code, `site/js/ws_flows.js`. |
| `learn_src/draw.js` | What `do_read.js` and `do_ask.js` share to make a drawing: meters to a degree, the rings of a shape, clipping to a box, and an SVG path. |
| `site/learn.html` | The page: the lessons' own text, in English, and one card drawing for each built lesson (`<symbol id="lg-<id>">`). |
| `site/js/learn_page.js` | Draws the lesson list (the path through the four parts), opens one lesson at a time and keeps the visitor's marks. It adds the kit and the lesson's own files when a lesson is opened. |
| `site/css/learn.css` | The page's styles. |
| `i18n_src/es/learn.json` | The Spanish of the page and of the script. The top bar's "Learn" is in `common.json`. |
| `site/js/learn_kit.js` | **The kit** of the lessons the visitor does: six kinds of interaction. Loaded when such a lesson is opened. See "Lessons you do". |
| `site/js/learn_do_<id>.js` | One lesson's own part: its guess, its figure, its challenge and its questions, built with the kit. |
| `site/js/learn_do_<id>_data.js` | That lesson's values and **every right answer**, written by `learn.py`. Never edited by hand. |
| `site/js/learn_map.js` | The outlines of the 78 municipios for the lessons' small map, written by `learn.py` with the map's own code (`Core.minimap.project`). |
| `i18n_src/es/learn_kit.json`, `learn_do_<id>.json` | The Spanish of the kit and of each such lesson: modules of the page, loaded with the lesson. |

A lesson is not a Knowledge Area item (it is teaching material, not FPR research), so Learn has its own registry and is not in `knowledge_src/items.json`.

## The registry

Each lesson has:

| Field | Meaning |
|---|---|
| `id` | Short id. Its section is `id="lesson-<id>"` and its card drawing `id="lg-<id>"`. |
| `code` | The part's letter and a number (A1, B3). The cards are ordered by it. |
| `part` | `read`, `ask`, `judge` or `further`. |
| `status` | `built`: on the page. `planned`: in the registry only; nothing about it reaches the site. |
| `title`, `term` | `{ en, es }`: the lesson's name in plain words and the GIS term it teaches. |
| `tools` | `data-mt` codes of the map's Tools › Map tools pane. `learn.py` reads each tool's name from the map's own page and its Spanish from the map's scopes, so a card never names a tool differently from the map. |
| `layers` | `l=` keys of the map's address (`site/js/core/viewstate.js`). |
| `glossary` | Ids of `dictionary_src/glossary.json`. |

`learn.py` fails when: an id or a code is used twice; a title or a term lacks a language; a tool, a layer key or a glossary term does not exist; a built lesson has no section or no card drawing on the page; or the page has a lesson section the registry does not call built. **A card is drawn only for a built lesson** (the rule of decision 97 (d)).

## The figures

**No lesson types a figure.** `learn.py` computes every value from the published data files and writes it to the lesson's own file, loaded when the lesson is opened. `learn_items.js` holds the list of the lessons and no figure.

All 25 lessons are lessons the visitor does ("Lessons you do"). `learn.py` still computes the rows of the tables below by itself, for three uses: `figures()` checks with them that the lessons count the same places, `tests/test_learn.py` works each lesson's answers out a second time against them, and `learn.agree()` stops the build when a lesson and `learn.py` count differently ("The six lessons of Ask a question", "The five lessons of Judge a map and Take it further").

| Lesson | Figure | Read from |
|---|---|---|
| A1 | Tourism places drawn (confidence 0.50 or more, no places of worship, with a point) | `places.json` |
| A1 | Stream lines; barrios; municipios | `streams.geojson`, `barrios.geojson`, `municipios.geojson` |
| A1 | Cell size and cells across and down of Surface heat | `heat_surface.json` |
| A2 | The row of the barrio with the most tourism places, and what a join by its GEOID adds from the barrios' survey file (residents, median household income, median age, with margins); how many barrios the join matches; how many names more than one barrio shares | `barrios.geojson`, `acs_barrio.json` |
| A3 | Barrios in municipios; counted places inside a barrio outline, with a point in none, and with neither. The points in no barrio are tested against the municipios' outlines and measured to the nearest barrio outline **with the map's own point-in-polygon code** (`Core.study.inside`, in `learn_src/figures.js`) | `places.json`, `barrios.geojson`, `municipios.geojson` |
| A4 | The newest poverty rate of the 78 municipios in five classes by quantiles, equal intervals and natural breaks, **made by the map's own `Core.classify`** (in `learn_src/figures.js`), and how many municipios change class | `housing_series.json` |
| A6 | The newest five-year window; the poverty rates the map marks: a margin of error above 30% of the estimate, or a rate of exactly 100% with no margin (the rules of `Core.reliability`), for the municipios and the barrios; two barrios' rates with their margins | `housing_series.json`, `acs_barrio.json` |
| C1 | The poverty rate of the newest window by municipio and by barrio (barrios only where the margin is within 30% of the estimate): each range, the barrios above the highest and below the lowest municipio, and the municipio whose barrios are furthest apart (its barrios are not named) | `housing_series.json`, `acs_barrio.json`, `barrios.geojson` |
| C2 | Adults with a bachelor's degree against the poverty rate: the 78 municipios as points, and the correlation by municipio and by barrio, **computed by the map's own `Core.stats.correlation`** (in `learn_src/figures.js`) | `housing_series.json`, `acs_barrio.json` |
| C3 | The tourism listings withheld by the privacy rule (`docs/places-privacy.md`), by reason; how many of them the map's basis counts; the barrios with no published median household income | `places.json`, `acs_barrio.json` |
| D1 | What Count my points and Study areas accept, **read from their own code** (`MAX_PTS`, `MAX_FILE`, `MIN_SHOWN` in `js/studyareas.js`; `MAX_AREAS`, `MAX_TEXT` in `js/core/study.js`) | (the scripts, not a data file) |
| D2 | The barrios and municipios layers as published (features and size), and the three parts of Santurce's GEOID | `barrios.geojson`, `municipios.geojson` |
| A5 | Tourism places, residents (2020 Census) and places per 1,000 residents, for the 78 municipios | `municipalities.json` (the rate is the published one, so the lesson and the map agree) |
| B3 | Tourism places, residents and area inside 400 m, 800 m, 1 km, 1.6 km and 5 km of the Plaza Pública de Ponce | `places.json`, `population_blocks.json` |

| B1 | Tourism places by barrio: the total, the mean, the median, the largest, and the barrios in each class of the chart | `barrios.geojson` |
| B2 | Tourism places inside FEMA's Special Flood Hazard Area and inside a protected area, with the five municipios of the largest share | `municipalities.json` |
| B4 | The area and the residents within a walk of 5, 10, 15 and 20 minutes from the plaza, beside the ring of the same distance | `roads.bin`, `population_blocks.json` |
| B5 | The rain gauges: how many, the land for each, how far apart they are, and the ones nearest to each municipio. **Read in the browser** from `rain_gauges.geojson` when the lesson is opened | (not in any file `learn.py` writes) |
| B6 | Tourism places in hexagons of 10 km²: the hexagons, the fullest, and how few hold half of the places | `places.json` |

Three rules keep them right:

- **Only files the local build writes.** An automated rebuild commits `site/data` and nothing else, so a figure read from a file it writes would go stale behind a bot's pull request. The registry's `figures.inputs` lists what `learn.py` reads, and `tests/test_learn.py` fails if one of them is in a `"where": "ci"` unit of `refresh/sources.json` or if `learn.py` reads a file that is not listed. The nightly transit refresh rewrites two of the files, but not what is read from them: `places.json` (only its transit columns) and `population_blocks.json` (only its fourth column).
- **A4 classifies as the Analysis tab does, for the year shown.** The map cuts its classes from every year at once while "Same classes in every year" is ticked (`E.pool` in `core/engine.js`), so the lesson's three links turn it off (`e=poverty_pct.f.value.blue.<q|e|j>.1.0`): checked on 2026-11-16, the three legends gave the lesson's counts (16/16/15/16/15; 6/17/30/21/4; 6/17/29/22/4). Limits are rounded as the legend rounds them (63.65 shows as 63.6).
- **A6 flags as the map flags.** `learn.py` holds `MOE_SHARE = 0.3`; a Python and a Node test check it equals `Core.reliability`'s.
- **B3 measures as the tool measures.** Distances use the flat projection of `Core.study.ring` (110,574 m to a degree of latitude; 111,320 m × cos(latitude) to a degree of longitude), and the places are the ones the Area around a point tool counts in its summary: every listing that has a point, at any confidence and with the places of worship. So a visitor who opens the tool from the lesson gets the lesson's numbers. Checked on 2026-11-14: 800 m gave 2.0 km², 4,755 residents and 321 tourism places in the tool and in the lesson.
- **A walk moves with its start.** From points 3 m apart on the plaza, a 10-minute walk reached between 2,648 and 3,012 residents (the area is traced in cells of 25 m and a block is in or out). The lesson gives the figure for the plaza's own point and says the tool will come close, not repeat it. The ring of B3 does repeat.
- **B4 and B6 are computed by the map's own code.** `learn.py` runs `learn_src/figures.js` with Node, which calls `Core.study.walkArea` on the road graph of `js/roads.js` (the Walking time tool, 80 m a minute) and `Core.hexbin.bin` (Places in hexagons). `learn.py` and the build therefore need Node, as the tests already do.
- **B5 is read live.** The rain gauges are in a file an automated rebuild writes, so nothing about them can be kept in a file `learn.py` writes (first rule). The lesson's own script (`learn_do_between.js`) reads the layer's file when the lesson is opened, counts, and works out there the answers that need the gauges: the figures are always the day's. It is the only request a lesson makes, and it sends nothing. If the file cannot be read, the lesson says so and keeps its two practice questions, which need only what the build knows.
- **The two bases are different on purpose, and the page says which it uses.** Approved by the project lead on 2026-11-17 (decision 106, step-1 choice 3). The map draws and counts tourism places at confidence 0.50 or more without places of worship (A1, A5). The Area around a point tool counts every listing with a point (B3). Around the plaza of Ponce, 800 m holds 230 on the first basis and 321 on the second.

## The link that opens a map tool

`index.html#mt=<code>` opens a tool of Tools › Map tools, where `<code>` is the tool's `data-mt` (for example `mt=b:study:saAroundH` for Area around a point). It is a one-time request like `wb=` (`docs/view-state.md`): `app.js` reads it before the map rewrites its address (`MT_LINK`), opens the pane once the map is ready (`openToolLink`), and the map never writes it back. It runs only when the pane has a button with exactly that code, so a link can start no more than a visitor's own click could. A lesson combines it with `c=` and `l=`: the B3 button opens the map on the plaza with Tourism places on and the tool ready.

## The top bar

"Learn" is the fifth view button of every page: the 10 pages written by hand and the 11 written by a `docs/analysis/*/make_page.py`, each of which now writes the link and lists the `school` icon.

The bar keeps the rule of 2026-11-14 (PR #252): **on a PC, wider than 860 px, every view button says what it is.** A fifth word did not fit on two pages, the map and the 3D view, whose bars also hold a search box and the snapshot date. `site/css/twin.css` makes room there and changes nothing on the other 20 pages:

| On the map and the 3D view | Before | Now |
|---|---|---|
| The page name and the snapshot date come back at | 1,401 px | 1,520 px |
| The line under the name comes back at | 1,520 px | 1,660 px |
| Spanish: the page name comes back at | 1,601 px | 1,660 px |
| Spanish: the snapshot date comes back at | 1,641 px | 1,780 px |
| Spanish: the search box is 150 px, the buttons are tighter and Ask is a round button, up to | 1,180 px | 1,320 px |
| Spanish: the buttons lose their icons below | 1,061 px | 1,121 px |
| Spanish: below 961 px the search box is 90 px and the buttons tighten once more | no such step | new |

Measured on 2026-11-14 with every page in an iframe, in English and Spanish, at 34 widths from 862 to 1,920 px (each width where something enters or leaves the bar, and between them): no bar is wider than its screen, every one of the five buttons shows its word, and the least room to spare is 10 px, on the map in English. A phone (860 px or less) keeps its two rows: the five round icons take 212 px of the second.

## Links to a lesson

Help where people need it (step 2). `learn.py` writes `site/js/learn_links.js` from the registry: each map tool (its `data-mt`), each layer (the key of its "?" button) and each glossary term (its id) points to the first built lesson, in the order of the codes, that names it.

| Where | What a visitor sees | Code |
|---|---|---|
| Tools › Map tools | "Lesson: What is near" under a tool's description | `js/maptools.js`, with `learnLinks()` of `app.js` |
| A layer's "?" | The same link under the help text, on the 2D map and in the 3D view | `app.js` and `twin3d.js` (`#helpLearn` in `index.html` and `3d.html`); `learn.py` reads the help keys of both pages, and the 3D tourism places' key `places3d` |
| A glossary pop-up, on every page | The link above "See in the glossary" | `js/core/glossary.js` (`tipHtml`, `opts.lesson`) |

A fault that was live blocked the second row and is fixed with it: a layer's "?" did nothing until the Analysis tab had been opened, because `js/help.js` used `TK` from `economy.js`, which loads on first use since PR #104. `help.js` now declares its own inside a block, so `economy.js` can still declare the page's.

The file is never part of a first load: the map asks for it the first time a help button is pressed or the Tools pane opens, and the glossary with its first definition. A pop-up or a pane works without it when it does not come. Adding a lesson to the registry adds its links; nothing else is edited.

## What a lesson is made of

1. The question, as a line under the title.
2. **Guess first:** one question before any explanation, and the figure the visitor changes.
3. **The idea** in plain words.
4. **Challenge:** something to reach with the figure.
5. **Try it on the map:** one or two buttons that open the live map, and one thing to find there.
6. **Watch out:** the one mistake people make most; then two practice questions. No answer is stored or sent.
7. **Go further:** one outside source, checked when the lesson is written.

Rules (decision 106 (e) and (g)): a lesson states methods and facts, recommends no policy and judges no agency; no example draws or names a private home; no lesson uses a dataset whose Spanish is held for review (`i18n_src/held_for_review.json`). The page keeps its "In review" notice, the AI sentence and `noindex` until the project lead takes them off.

## How to add a lesson

1. Write its section in `learn.html` (`<section class="block lesson" id="lesson-<id>">`), its card drawing (`<symbol id="lg-<id>">`) and its link in the `.toc` bar.
2. In `learn_src/lessons.json`, set its `status` to `built` and check its tools, layers and glossary terms.
3. Its figures and right answers are computed, never typed: follow "How to turn a lesson into one the visitor does". Add every file they are read from to `figures.inputs`; only files the local build writes may be there.
4. Add every new term to `dictionary_src/glossary.json` in English and Spanish with a source, and the Spanish of the lesson to `i18n_src/es/learn.json`.
5. Run `python learn.py`, `python i18n.py`, `python dictionary.py`, then the tests.

## Lessons you do (decision 137)

A lesson can ask the visitor to act, not only to read. The plan is HANDOFF decision 137. Its step 1 built the kit and rebuilt **A4, Colors and classes**, as the model. Its step 3 rebuilt the six other lessons of "Read a map" on that model: **A1, A2, A3, A5, A6 and A7**. Its step 4 rebuilt the six lessons of "Ask a question": **B1 to B6**. Its step 5 rebuilt the last five, of "Judge a map" and "Take it further": **C1, C2, C3, D1 and D2**. Its step 6 added six new ones: **A8, A9, B7, B8, B9 and C4**. Every lesson has this form.

### The parts of such a lesson

1. **Guess first.** One question, one click, before any explanation.
2. **Change the figure.** The figure answers a switch, a stepper, a slider or a click on the small map. It shows real data.
3. **The idea.** Two or three sentences, with the glossary term.
4. **Challenge.** One or two goals the visitor reaches with the figure's controls. The lesson says when each is done, and why it worked.
5. **Try it on the map.** The links to the live map, with one thing to find there.
6. **Check yourself.** Two practice questions, with a reason for each answer, right or wrong.

"Watch out" and "Go further" stay as they were.

### The kit

`site/js/learn_kit.js` has six kinds of interaction. Every lesson uses the same ones, so a visitor learns them once.

| Kind | In the kit | In A4 |
|---|---|---|
| Choose one, with a reason for each option | `LearnKit.choose` | The guess, the question on the real map, the second practice question |
| Estimate a number: low, high, close enough or right | `LearnKit.estimate` | The first practice question |
| A switch | `LearnKit.chips` | The method of the classes |
| A stepper or a slider | `LearnKit.stepper`, `LearnKit.slider` | The number of classes; where the darkest class starts |
| Pick a place: a menu and the small map of the municipios | `LearnKit.picker`, `LearnKit.map` | The municipio to follow |
| Put in order, or in groups, with buttons | `LearnKit.order`, `LearnKit.group` | Not used in A4. A1 sorts six layers into groups. No lesson uses `order` yet; `tests/learn.test.js` tests both. |

Step 3 added four helpers and widened two kinds. A lesson uses them in place of its own code:

| In the kit | What it does |
|---|---|
| `LearnKit.goals(list, all)` | The goals of a challenge. Each goal shows "Done." and its reason once the figure has reached it; `all` is the line under them when every goal is reached. |
| `LearnKit.practice(Id)` | Puts the lesson's two practice questions in the place of the two `<details>` questions written into the page, and returns the two elements to draw them in. |
| `LearnKit.show(lesson)` | Shows the parts of the lesson that its script drew (they are `hidden` in the page). |
| `LearnKit.list(names)` | Joins names as the page's language joins them: "a, b, and c" in English, "a, b y c" (or "e") in Spanish. Uses the browser's own `Intl.ListFormat`. |
| `LearnKit.chips` with a `Set` | A switch where several can be on at once (the layers of A1, the datasets of A7). |
| `LearnKit.estimate` with `d` | A typed number with decimals: the answer is shown with `d` decimals (a rate in A5, a percent in A6). |

### Rules

- **No answer is typed by hand.** `learn.py` computes a lesson's values and every right answer (`learn_src/figures.js` where the map's own code must do it) and writes them to `site/js/learn_do_<id>_data.js`. The lesson's script marks the right option by comparing with that file. Its sentences hold no number: each number is a placeholder. The build stops if two options of a question would be equal, or if a goal of the challenge could not be reached or is reached before the visitor does anything. `tests/test_learn.py` checks all of this.
- **The map's own code.** A4 cuts its classes with `Core.classify`, as the Analysis tab does, draws its small map with `Core.minimap` and takes its colors from `Core.palettes`. The limit it shows for equal intervals is the one the real map's legend shows.
- **For everyone.** Every control is a button, the browser's own slider or the browser's own menu, so each works with a keyboard and on a phone. The small map has a menu beside it. Nothing needs dragging and nothing has a time limit. A result is read to a screen reader through one live region. Right and wrong are said in words, never by color alone.
- **A lesson stores nothing and sends nothing.** A test fails if the kit or a lesson's script reads, stores or sends anything. One lesson reads one published file: B5 reads the rain gauges' own file ("The figures", "B5 is read live"), and the test allows that one line and nothing else. The one thing the page keeps is the visitor's own mark on a finished lesson: see "One lesson at a time, and the marks".
- **It loads when the lesson is opened.** `learn_page.js` adds the kit and the lesson's files when the lesson comes within 600 px of the screen, or when a link opens it. Until then, and if a file does not load, the lesson shows its text, its map links and its two questions as `<details>`; the parts the script draws are `hidden`.
- **It prints.** A question prints with its answer and the reason. The figure prints as it stands.
- **Both languages.** The kit and each lesson have their own Spanish module (`es.learn.kit.js`, `es.learn.<id>.js`), loaded before the lesson draws. Spanish uses "usted".
- **Each part has its own weight limit** (`dictionary_src/routes.json`, `"parts"`; `python budget.py`): the kit 8 KB, the small map of the municipios 17 KB, and each lesson its own part: A1 9 KB, A2 11 KB, A3 8 KB, A4 13 KB, A5 9 KB, A6 10 KB, A7 11 KB, B1 8 KB, B2 14 KB, B3 9 KB, B4 9 KB, B5 9 KB, B6 10 KB, C1 11 KB, C2 11 KB, C3 9 KB, D1 7 KB, D2 8 KB, D3 8 KB, A8 10 KB, A9 9 KB, B7 9 KB, B8 8 KB, B9 11 KB, C4 8 KB. A lesson reuses the kit and the small map, and adds only its own part. What the page loads first stays within its 66 KB. See `docs/performance.md`.

### The seven lessons of Read a map

Each lesson has the six parts above. The table says what the visitor does in each and where its values come from. Every value and every right answer is computed by `learn_src/do_read.js` (A4: `learn_src/figures.js`) from the files named, with the map's own code where the map has code for it.

| Lesson | Guess first | The figure, and what changes it | Challenge | On the real map | Read from |
|---|---|---|---|---|---|
| A1 Layers and shapes | Which of four layers holds the most pieces | A real piece of the map around the plaza of Ponce: tourism places (points), a stream (line), barrios (areas), Surface heat (grid). Each layer turns on and off; the drawing order is the map's or upside down | Leave only the vector layers; then draw the four upside down | Which layer is drawn under all the others | `places.json`, `streams.geojson`, `barrios.geojson`, `heat_surface.json` and its image `heat_surface.png`; the drawing order from the panes of `site/js/app.js` |
| A2 What a shape knows | How many barrio names more than one barrio uses | The barrios of San Juan on a small map: pick one and read its row; join the survey table by name or by GEOID | Find a barrio whose name finds more than one row; then make the same barrio find one row | A figure in the pop-up of one barrio | `barrios.geojson`, `acs_barrio.json` |
| A3 How shapes relate | How many counted places fall in no barrio | A point moved along a real line, from inside one barrio, across the edge two barrios share, to past the drawn coast. Each position is tested with the map's own `Core.study.inside` | Put the point exactly on the shared edge; then in no barrio | How many municipios share an edge with one municipio | `barrios.geojson`, `municipios.geojson`, `places.json`, `municipalities.json`, `housing_series.json` |
| A4 Colors and classes | (step 1; see the rules below) | | | | `housing_series.json` |
| A5 Counts and rates | Which municipio has the most places for each 1,000 residents | The 78 municipios as a count, per 1,000 residents and per km², on the small map and as the ten highest; follow one municipio through the three | Follow one that leaves the first ten when the count becomes a rate; then one that enters it | The class of one municipio on the map per 1,000 residents | `municipalities.json`, `housing_series.json` (the residents of the newest year, as `Core.normalize` divides on the map) |
| A6 How old, how sure | How many barrios the map marks as less reliable | A limit on the margin of error, from 10% to 100% of the estimate: how many municipios and barrios a map would keep. Two municipios side by side, each with its margin | Move the limit until more than half of the barrios are kept; then choose two municipios the survey cannot tell apart | How many municipios the legend hatches | `housing_series.json`, `acs_barrio.json` |
| A7 Several layers at once | How many colors a legend needs for two datasets in three groups each | The small map with poverty as a color, degrees as a second color (the nine-box grid) and residents as circles, hollow or filled. A box of the grid lists its municipios | Find the box with the most municipios; then one with the fewest | The count in one box of the real legend | `housing_series.json`, `municipalities.json`, `municipios.geojson`; the nine colors are the map's own (`Core.palettes.BIVARIATE`) and each dataset is cut in three groups as the map cuts a grid (quantiles of three, `Core.classify`) |

Three things hold for all of them:

- **The second figure of the challenge is the first one again**, with its own controls (as in A4).
- **A count of one reads right.** Sentences that list names use `LearnKit.list`, and no sentence depends on a number being plural.
- **Tested against the real map on 2026-12-14** (the local preview, in English): the pop-up of Santurce gives the lesson's 1,294 places and 157 in the flood hazard area; the barrio legend marks 473 barrios and the municipio legend hatches 1; the map per 1,000 residents divides by the 2025 residents, as the lesson does; the link "Poverty and degrees together" opens a legend with the lesson's nine counts (18, 6, 1; 8, 11, 7; 1, 9, 17), and a click on a box shows only its municipios.

### The six lessons of Ask a question

Step 4 of decision 137. Each lesson has the six parts above. Every value and every right answer is computed by `learn_src/do_ask.js` from the files named, with the map's own code where the map has code for it (`Core.study.inside`, `Core.study.walkArea`, `Core.hexbin.bin`).

| Lesson | Guess first | The figure, and what changes it | Challenge | On the real map | Read from |
|---|---|---|---|---|---|
| B1 How many, how much | How many places the barrio in the middle of the row has, given the mean | The mean and the median on one line, and the barrios in classes. A stepper and a slider leave out the largest barrios, one at a time | Leave out only the largest barrio (the mean falls, the median stays); then the fewest barrios that move the median | The tourism places in the box of the second-largest barrio | `barrios.geojson`, `places.json` |
| B2 What overlaps | How many places of the piece are inside the flood hazard area | A real piece of San Juan with its tourism places as points. The flood hazard area and the protected areas turn on and off under them; with both on, the count is of "at least one" or of "both" | Count the places inside both layers; then inside at least one | The places of one barrio outside the flood hazard area, from the two numbers of its box | `places.json`, `flood.geojson`, `protected.geojson`, `barrios.geojson`, `municipalities.json` |
| B3 What is near | Twice the distance gives how many times the area | A ring around the plaza of Ponce, from 200 m to 1.6 km in steps of 200 m, with the places and the residents inside | The shortest distance that holds more than half of the places within 1.6 km; then more than half of the residents | The residents the Area around a point tool gives at 1 km | `places.json`, `population_blocks.json` |
| B4 How to get there | How many residents a walk of 10 minutes reaches, given the ring's | The area a walk of 5, 10, 15 or 20 minutes reaches along the roads, drawn inside the ring of the same distance | The walk with the smallest share of its ring's residents; then the shortest walk that reaches as many residents as the 800 m ring holds | Which number the Walking time tool's summary is closest to | `roads.bin`, `population_blocks.json` |
| B5 Between measurements | Which of three municipios is farthest from any rain gauge | The small map with the rain gauges as points. Pick a municipio: a line to each of its three nearest gauges, and their distances | Find one of the ten municipios farthest from a gauge; then one of the ten nearest | Which layer has a value between two gauges: the gauges or Slope | `rain_gauges.geojson` (in the browser), `municipios.geojson`, `municipalities.json`, `heat_surface.json`, `slope_surface.json` |
| B6 Where things concentrate | How many hexagons hold half of all places | Puerto Rico in hexagons of 2, 10 or 50 km², the sizes the map offers. A switch shows in red the fullest hexagons that hold half of the places | The size where half of the places fit in the smallest share of the hexagons; then the size where the fullest hexagon holds at least twice the next | The number of hexagons the note under the map's legend gives at 50 km² | `places.json`, `population_blocks.json` |

Five things hold for them:

- **Two counts that must agree.** `learn.py` counts the barrios, the island's overlay, the rings, the walks and the hexagons of 10 km² for the rest of the page. `do_ask.js` counts them again for the lessons. `learn.agree()` compares them and stops the build on any difference. It found one in the work: `do_ask.js` first measured from the plaza's unrounded point, and the 15-minute ring held 11,263 residents against `learn.py`'s 11,342. Both now measure from the point the lesson's links give the tools (five decimals).
- **A conceptual answer is guarded.** Six questions have an answer that is a reason, not a number (for example "no, a walk never reaches farther than its ring"). `do_ask.js` names that answer and stops the build if the data no longer supports it (a walk that covers more than its ring, a municipio with both the largest share and the most places inside).
- **B5 draws no surface.** Decision 93 (c) holds: the gauges are points, a municipio shows lines to its nearest gauges, and nothing is filled between them. Its data file holds no gauge. A test checks both.
- **A sentence holds no number.** As in step 3. A value's name may end in a digit (`{a0}` is the value before a change); the tests look at the sentence around the values.
- **Tested against the real map on 2026-12-15** (the local preview, in English): the box of San Juan Antiguo gives 580 tourism places and 57 in the flood hazard area (B1, B2); Area around a point at 1 km from the plaza gives 8,063 residents (B3); "Hexagons of 50 km²" gives "24,824 places in 232 hexagons" (B6). Walking time at 10 minutes gave 2,648 residents against the lesson's 2,839: a walk moves with its start ("The figures"), so B4 asks which number the summary is closest to, and a test keeps the other choices more than 30% away.

### Step 4 (decision 137), decided in the work, for the project lead's OK

- **B1 leaves out the largest barrios, up to 90.** The median first moves at the seventh. The practice list is a real municipio's: of the municipios with six barrios, the one whose mean is furthest above its median (Dorado). A rule picks it, not a person.
- **B1 has a new first map link, "See the barrios",** because its question on the real map is about a barrio's box. Count my points stays as the second link.
- **B2 shows a real piece of the map, chosen by a rule:** of the pieces of 4.8 km by 2.9 km centered on a place inside one of the two layers, the one where the layer with fewer places inside has the most. It falls in San Juan. Its outlines are drawn in whole units of the drawing, to keep the file small.
- **B2 counts the piece with the outlines the map draws, and says so.** The build counts with FEMA's full outlines. Across Puerto Rico 62 of 24,824 places change sides between the two, and the lesson's small print gives that count.
- **B2's map link now turns on the barrios too, and its question says where to click.** Where the flood layer covers a barrio, a click opens the flood zone's box. The question asks for a click "on land the flood layer does not cover".
- **B3's slider stops at 1.6 km.** The old table also had 5 km. At that size the places near the plaza could not be told apart in the drawing. The tool still offers 5 km.
- **B4 draws the walk from the tool's own cells** (rows of 25 m cells), inside its ring, in place of two bars.
- **B5 measures to the middle of a municipio:** the center of the rectangle around its outline. It is simple to say and to check. The lesson says so in its small print.
- **B5's challenge accepts any of ten municipios** at each end, so the goal does not depend on which single gauge is added or removed by the next refresh.
- **B6 compares with residents.** Its second practice question counts how many of the ten fullest hexagons for tourism places are also among the ten with the most residents (9 of 10 at 50 km², 2 of 10 at 2 km²): at a large size the map mostly shows where people live.
- **The old figures of the six lessons are gone** from the file that drew them.
- **No new glossary term.** The lessons say "at least one" and "both" and do not introduce "union" or "intersection".

### The five lessons of Judge a map and Take it further

Step 5 of decision 137. Each lesson has the six parts above. Every value and every right answer is computed by `learn_src/do_judge.js` with the map's own code (`Core.stats.correlation`, `Core.classify`, `Core.reliability`, `Core.hexbin.bin`, `Core.study.points`). That file reads nothing from disk: `figures.js` hands it the data.

| Lesson | Guess first | The figure, and what changes it | Challenge | On the real map | Read from |
|---|---|---|---|---|---|
| C1 The size of the area | How many barrios are above the highest municipio | The poverty rate as one dot for each area, by municipio or by barrio; pick a municipio to see its barrios in red. Or the fullest area for tourism places, by municipio, barrio or hexagon | A municipio below the middle one with a barrio above every municipio; then one whose barrios are close to each other | The class of a municipio that hides a high barrio | `housing_series.json`, `acs_barrio.json`, `barrios.geojson`, `municipalities.json`, `places.json` |
| C2 Two patterns that match | Whether degrees and poverty move together, apart or not at all | A point for each municipio and the correlation. Click a point, or choose its name, to leave it out. Switch to barrios | A municipio whose absence makes the relation stronger; then one whose absence makes it weaker | How many municipios are in the box that is high in both, in the two-color legend | `housing_series.json`, `acs_barrio.json` |
| C3 What a map leaves out | How many listings are published with no point and no name | The small map, with two gaps: the counted places that are never drawn, and the barrios with no published income | A municipio with at least one in ten of its places not drawn; then one with no income for at least one in three barrios | The places counted minus the points drawn, in one municipio | `places.json`, `acs_barrio.json`, `barrios.geojson`, `municipalities.json` |
| D1 Bring your own data | Where the file goes | A small file with three switches (column names, minus sign, order), and what the tool's own reader answers | Repair the broken file until it is read; then until its points are in Puerto Rico | The most points the tool accepts | `barrios.geojson`, and the tools' code for the limits |
| D2 From the observatory to QGIS | The unit of the published layers | A barrio's code, with its first two, five or ten digits lit, and what each part names | Put the five steps in order | The tourism places in the box of one barrio | `barrios.geojson` |

What holds for them:

- **The counts must agree.** `learn.agree()` also compares C1 (barrios kept, range, above, below) and C3 (withheld, reasons, barrios without income) with `learn.py`'s own counts.
- **No barrio is named with its poverty rate.** C1's file holds the rates of each municipio's barrios in order, with no names. Only the barrios with the most tourism places for each km² are named, and with that figure alone. A barrio counts only where its estimate has a margin of error and the map does not mark it as less reliable. Thirteen barrios have a published rate of 100% with no margin (2020-2024). The map has no margin to judge them by, so it does not mark them. The lesson drew them until step 5; it now leaves them out, as its own text says.
- **A small count is not a number.** In C3, a municipio with one to four places not drawn gets "fewer than five" (`MIN_SHOWN`, the limit of Count my points). The file holds `-1` for it, not the count. No withheld listing, point, name or barrio is in the file.
- **D1's answers are the tool's.** Each of the eight versions of the file, and each sample file, is read at build time by `Core.study.points`, the reader of Count my points. A test reads the eight again.
- **D1's sample rows are barrios**, at the middle of the box around their outline. No business or home is in a sample.

### Step 5 (decision 137), decided in the work, for the project lead's OK

- **C1 has two figures in one:** the poverty rate (one dot for each area) and the fullest area. The second shows that the municipio with the highest number changes with the size of the area. The survey publishes no poverty rate for a hexagon, and the lesson says so there.
- **C2 counts a change of 0.02 or more** in the correlation, written with two decimals, as "moves". Five municipios reach one of the two goals.
- **C2's points by barrio have no names** and cannot be chosen.
- **C3's map link now turns on the municipio outlines too** (`#l=places,muni`). Before, a click on a municipio opened nothing, so the lesson's own instruction did not work.
- **C3 says two different numbers and explains both:** every listing withheld, and the part of them the map's count includes.
- **D1's challenge has its own file, broken from the start,** so exploring the first file does not finish it.
- **D2's practice measures a degree as the map's tools do** (`lat_m` and `lng_m` of `js/core/study.js`; a test compares them).
- **The kit's menu can leave out its empty choice,** for D2, where one code is always shown.
- **The five links of "On the real map" were answered on the local preview on 2026-12-15** and gave the lesson's answer: C1's municipio in the lightest class, C2's box with 1, C3's 141 counted and 116 drawn, D1's note with the same limits, and D2's barrio with 383.
- **No new glossary term.**

### The six lessons of step 6

Step 6 of decision 137. Six new lessons about parts of the map that had none. Each has the six parts above. Every value and every right answer is computed by `learn_src/do_more.js` with the map's own code where the map has code for it (`Core.classify`, `Core.palettes`, `Core.stats.correlation`).

| Lesson | Guess first | The figure, and what changes it | Challenge | On the real map | Read from |
|---|---|---|---|---|---|
| A8 Two datasets on one map | How many municipios each of the nine boxes would hold if the two had nothing to do with each other | Median rent and the share of empty homes: the nine-box legend, the small map or the same municipios as points. A box opened shows its count and its names | The fullest box; then a municipio high in both | The count of the box high in both | `housing_series.json` |
| A9 The 3D view | The true height of the highest mountain if the line across the island is drawn 60 cm wide | A real line of ground from the south coast to the north coast, through Cerro de Punta: its exaggeration, a point to move, and the color of its surface heat | The highest ground; then ground at least 10 °C hotter than by the highest point | The exaggeration the 3D view opens with | `learn_src/profile.json`, `heat_surface.json` and its image, `3d.html` |
| B7 Side by side, and where all conditions hold | In how many municipios poverty, empty homes and median age are all high | Three small maps with one municipio marked in all. Then a condition on each, and one map of the places that meet them all | Three conditions that one to three municipios meet; then three that none meets | How many are above Puerto Rico in all three | `housing_series.json` |
| B8 Regions and districts | Whether a municipio above Puerto Rico is always above its region too | A region's municipios, above and below the region's own value or Puerto Rico's | A municipio below Puerto Rico and above its region; then the reverse | The tourism region with the largest share of empty homes | `housing_series.json`, `geo/regions.json`, `geo/districts.json` |
| B9 Change over time | How much the average of five years moved when the jobs of one year fell | Jobs each year and the average of the five years that end in it. Two windows to move, with the years they share | Two windows with no year in common; then a place and a year where jobs fell by 5% or more while the average rose | The year the timeline shows for two datasets that end in different years | `economy_series.json`, `housing_series.json` |
| C4 Where a number comes from | What to look for when two reports give two poverty rates | The caption of a map, part by part, and what a reader still cannot know | The shortest caption that lets someone find the number again; then the map whose license requires a credit, with its license | The license the data dictionary gives for the poverty rate | `dictionary_src/sources.json`, `housing_series.json`, `heat_surface.json` |

What holds for them:

- **A word answer has a guard too.** Where the right answer is a word and not a number, `do_more.js` holds it behind a `need()` that looks at the data or at the map's own page. The build stops when it is no longer true: for example, if a new year of data made rent and empty homes rise together, or if two regions tied.
- **The conditions are the map's.** High, low, above and below Puerto Rico follow the rules of the map's side by side (`docs/side-by-side.md`). The build tries all 64 choices of three conditions and stops if a goal cannot be reached, or if one more condition ever let a municipio in.
- **A region's value is exact.** B8 uses the share of empty homes because the region's value is a sum over a sum (empty homes over all homes). Nothing is estimated.
- **The peak has no heat value.** The satellite image has none for the highest point itself. The nearest point of the line that has one, 250 or 500 m away, speaks for it, and the text says "by the highest point".
- **The heights are between points 250 m apart,** so the highest is 1,305 m and not the 1,338 m of the summit. The text says "the highest ground on the way".
- **The names of the sources and their licenses stay in English** on the Spanish page, as in the data dictionary, and the lesson says so.

### A tool with no lesson

A test of `tests/learn.test.js` lists the map tools that no lesson names. It reports and never fails, so a new tool can reach the map before its lesson. Ten tools had none before step 6, and now none is missing. Each got a sentence in the lesson that fits it: Measure distance and area (B3), What drains here (A9), Property parcels (C3), Land cover and Watersheds and streams (A1), Sea level rise (B2), Small multiples (B7), and Scenarios, Save the map as an image and Copy a link to this view (C4).

### Step 6 (decision 137), decided in the work, for the project lead's OK

- **The codes.** A8, A9, B7, B8, B9 and C4: each lesson is the last of its part. D3 is left free for the Workflows lesson of decision 138.
- **Ten tools and not nine.** The plan counted nine tools without a lesson. The map has one more since then.
- **A8 uses median rent and empty homes,** a pair that no other lesson uses. They are not opposites: every box has some municipios in it. The lesson says that the two go together loosely, and gives no cause.
- **The nine-box legend's term moved from A7 to A8,** so the pop-up of "Bivariate map" opens the lesson about it. A7 keeps its first look at the nine colors.
- **B9 uses the count of jobs** (QCEW), because it has a value for each year and each municipio. The survey gives no yearly value for most municipios, so its windows are shown with an average of five years of jobs.
- **C4 takes the sources from the list in the repository** (`dictionary_src/sources.json`) and not from the published credits file, which an automated rebuild writes.
- **Four new glossary terms,** each with a source read on 2026-12-15: vertical exaggeration, attribute query, moving average and small multiples.
- **The workshop guide did not change.** Its plan still fits in 90 minutes with the lessons it had.
- **The questions on the real map were answered on the local preview on 2026-12-15** and gave the lessons' answers: 5 municipios high in both (A8), 1.3 times (A9), 20 of 78 (B7), Porta del Sol Sur with 29.2% (B8), 2024 (B9) and the Census Bureau's terms (C4).

### D3, Steps that give a result (decision 138, 15 December 2026)

The lesson that the button "Learn how to use Workflows" opens, beside the title of `workflows.html`. It teaches the idea of a workflow and the five things to do on that page.

| Guess first | The figure, and what changes it | Challenge | On the real page | Read from |
|---|---|---|---|---|
| Which results change when the second step changes | Five steps on the public schools, each with what it gives. Change the limit of students (second step) or the flood area (third step): each step says "As before" or "Worked out again" | Fewer than half of the schools on the list; then more of them inside, with the same list | The schools inside the flood area in one municipio, in the example "Public schools in the 1% flood zone" | `public_schools.geojson`, `flood.geojson`, `municipios.geojson` |

- **The numbers are the page's.** `learn_src/do_flow.js` runs `ws_flows.js` itself on every setting the lesson offers, and on the schools example as it opens. A change in how the page counts changes the lesson at the next build. `tests/test_learn.py` counts the schools again with another tool (shapely).
- **It quotes no bridge figure.** An automated rebuild writes `bridges.geojson`, so a number from it would go stale here (the first rule of "The figures"). The lesson links to the bridges example, which computes its own.
- **The order question is checked, not assumed.** The build runs the 24 orders of the four steps on the page's code and stops unless exactly one gives a table that says how many places lie inside.
- **The second practice question says what the page can do.** A test fails when the page gets a new kind of step, so that someone reads the question again.
- **The names of the steps, the columns and the buttons are the page's own,** in both languages (a test compares them).
- **One new glossary term:** workflow.

### How to turn a lesson into one the visitor does

1. In `learn_src/lessons.json`, give the lesson `"do": true`, and put what its figure needs under `figures.<id>` (sizes of drawings, steps of sliders and tolerances; never an answer).
2. Compute its values and answers in `learn.py` (or in Node, `learn_src/figures.js`, `learn_src/do_read.js`, `learn_src/do_ask.js`, `learn_src/do_judge.js` and `learn_src/do_more.js`, where the map's own code must do it) and return them in `out["_do"]["<id>"]`. Use `distinct()` for the options of a question, so the build stops if two are equal.
3. Write `site/js/learn_do_<id>.js` with the kit. Words are `T()` keys; numbers are placeholders.
4. In `learn.html`, mark the section `data-do="<id>"`, and add the parts the script draws: each a `<div class="ln-part" hidden>` with its heading and an empty `<div class="ln-do" id="ln<Id>Guess" data-t="skip">` (then `Fig`, `Goal`, `Back`). Wrap the two `<details>` questions in `<div class="ln-do" id="ln<Id>Check">`.
5. In `learn_page.js`, list the lesson's files in `DO`, its own script last.
6. Write its Spanish in `i18n_src/es/learn_do_<id>.json` and add its module to the page in `i18n_src/pages.json`.
7. In `dictionary_src/routes.json`, add its files to the page's `deferred` list and give it a part with its limit, set from what `python budget.py` measures.
8. Add its tests, then run the steps of "How to add a lesson".

### Decided in the work, for the project lead's OK

- **The challenge has its own controls.** They show the same classes as the figure's. A goal counts only when it is reached with the challenge's controls, so a visitor who explored the figure first does not find the challenge already done.
- **The number of classes goes from 3 to 7.** The observatory's maps always use five, and the lesson says so. Other maps a reader meets use more or fewer.
- **The limit the visitor moves is the one where the darkest class starts.** The map has the same choice: "My own limits", under "Classes" in the Analysis tab. The lesson names it.
- **A municipio to follow.** The lesson's own question is why one municipio is dark on one map and light on another. The visitor picks one and reads its class under each method.
- **The practice questions use two other real datasets:** the number of barrios, and the tourism places by municipio, where one value is far above the rest.
- **A lesson that has not loaded still reads.** The parts the script draws stay hidden, and the two questions stay as `<details>`.
- **In dark mode, a pressed switch was white on white.** This was so in the five lessons that already had a switch. `learn.css` now sets its text dark.

### Step 3, decided in the work, for the project lead's OK

- **A1 shows a real piece of the map, not a sketch.** It is 1.8 km by 1.1 km around the plaza of Ponce, the place of lesson B3, with the real points, the real stream, the real barrio outlines and the real cells of Surface heat. The lesson's map link opens the same piece.
- **A2 uses the barrios of San Juan,** the municipio of the barrio with the most tourism places (Santurce). The rule picks them, not a person. The figures are public counts for public areas.
- **A3 moves a point along a real line:** the meridian through the middle of Santurce, from inside its neighbor to 300 m past the drawn coast. The lesson keeps the fact step 3 of decision 106 found (counted places past the drawn coast) and lets the visitor reach it.
- **A5 divides by the residents the map divides by** (the newest year of the population estimates, 2025), not by the 2020 Census count the old figure used. The lesson and the map it opens now give the same order.
- **A5 has a third way to show the count, per km²,** and a new map link for it ("Municipios per km²"). The Analysis tab already offered it.
- **A6 compares two municipios with the Census Bureau's own test:** two estimates differ when their gap is larger than the margin of error of the gap (the root of the sum of the two margins squared, at the 90% confidence of the published margins). The lesson says "can tell them apart" and "cannot tell", never "is higher".
- **A6 counts what the map marks.** Since 2026-12-15 the map also marks a share of exactly 100% with no margin of error. In 2020-2024 that is 13 barrios for poverty, beside the 473 with a margin above 30%: 486 of 885. The slider keeps those 13 at no limit, and the lesson says so.
- **A6's question on the real map uses the legend's word, "hatched".** The municipio legend says "Hatched: margin of error above 30% of the estimate".
- **A7 uses poverty and degrees,** the pair of lesson C2, and has a new map link for them ("Poverty and degrees together"). Its last sentence says the map shows that the two go together and does not say why.
- **A7 draws the circles hollow first,** as the map draws them over a shaded map, and lets the visitor fill them to see what they would hide. On the small map the largest circle has a radius of 7 units.
- **The page's file no longer carries these lessons' figures.** It keeps only what a figure of another lesson quotes ("The figures").
- **One new glossary term: Table join** (`table-join`), with its source. A2 names it.
- **The ± buttons beside a slider** now say when the slider has reached an end (A3).

## One lesson at a time, and the marks (decision 137, step 2)

The Learn page opens on the lesson list. A lesson opens alone. The address says what is open, so every link the site already had still works.

| Address | What is on the screen |
|---|---|
| `learn.html` (also `#lessons`, `#about`, `#part-<id>`) | **The list:** the four parts in order, each with its letter, name, goal and lessons. Below it, "About these lessons". |
| `learn.html#lesson-<id>` | **That lesson alone.** Above it: "All lessons", where the lesson is in its part, and the lessons before and after. Below it: "Mark as done" and the next lesson. |
| `learn.html#guide` | **The workshop guide alone.** |
| `learn.html?view=all` | **The whole page,** as it was before this step: the list, every lesson and the guide. For reading or printing. |

- **Nothing jumps.** The page's own HTML is the list (`data-view="home"` on `<main>`; a rule in `learn.css` hides the lessons). A link straight to a lesson shows it before any script runs (`:target`). `learn_page.js` then sets what is open (`hidden` on each section).
- **Without scripts** the page shows every lesson (`<noscript>` in the page's head).
- **The path.** The lessons run A1 to D3 in the order of the registry's parts. "Previous lesson" and "Next lesson" cross from one part to the next. The first lesson has no previous and the last has no next.
- **Moving.** What opens starts at the top of the screen, and its heading takes the keyboard focus. Back on the list, the visitor is at the card of the lesson just left.
- **The bar under the top bar.** A part's name opens the list at that part. In the whole page it goes to the part's first lesson, as before; that is also where it goes without scripts.
- **Printing.** A lesson that is open prints alone, without its buttons, and starts right under the notice. The guide still prints alone from its own button. The whole page prints from `?view=all`. The site's top bar and menu stay off the paper: `css/ws.css` shows them on screens up to 900 px wide with `!important`, a printed page is that narrow, and so the print rule of `learn.css` names `body.research .topbar` to win. Before this step they printed on every page.
- **A lesson's code loads when the lesson is opened.** The list needs none of it. When a lesson opens, `learn_page.js` adds the kit and the lesson's own files; with the whole page, it adds them all. If a file does not come, the lesson keeps its text, its map links and its questions.
- **The language switch keeps the lesson.** The switch now reloads the page at the address it has when it is pressed (`site/js/i18n.js`), not the address the page opened at. This holds on every page of the site: the map keeps its current view when the language changes.

### The marks

- **Set by the visitor.** "Mark as done", at the end of a lesson, puts a check mark on its card. Pressed again, it takes the mark back. The page does not decide when a lesson is done: it counts no answers and keeps no score.
- **Kept in this browser only.** One name in the browser's own store, `twin.learn`, holds the ids of the marked lessons, separated by commas (for example `shapes,rates`). No date, answer or score is kept. Nothing is sent. The site keeps the visitor's language, background and base map the same way.
- **Read with care.** What is read back counts only when it is a lesson's id. A browser that keeps nothing (a private window that refuses) does not stop the page: a mark then lasts while the page is open.
- **Cleared on request.** "Clear my progress", under the list, asks once and then removes the name from the store.
- **On the list:** each part says how many of its lessons are marked, and one button opens the first lesson without a mark ("Start with…", then "Continue with…").
- **This changes decision 106 (f),** which said the lessons store nothing. Decision 137 (b) approved it. The page's "About these lessons" says what is kept.

No points, no count of days in a row, no ranks, accounts or tracking: decision 137 rules them out.

### Decided in the work, for the project lead's OK

- **A lesson is done when the visitor says so.** The other choice was to mark it when the questions are answered. That would mean keeping answers, and a lesson read without its questions would never count.
- **Each part has a goal:** one line under its name, in the registry in both languages.
- **The guide opens alone too.** It is a section of the same page, so it follows the same rule.
- **"All lessons on one page" is a link under the list.** In the whole page the same place offers "One lesson at a time".
- **The page asks before it clears the marks.** One press by mistake would otherwise lose them.
- **The language switch on every page** now uses the address at the moment it is pressed. It was needed here, and it is the same code for the whole site.
- **The figures moved out of the first load.** With the list, the views and the marks, the page's first load reached 67.2 KB, over its 66 KB, so the figures' code was moved to load with a lesson (57.8 KB then). Since step 5 there is no shared file of figures: each lesson draws its own.
- **The other pages still print the top bar and the menu.** The cause is the same rule of `css/ws.css`. This step fixed the Learn page only.

## Checks

- `tests/test_learn.py`: the registry is sound and written; only built lessons reach the site; the rules catch a broken registry; no figure reads a file an automated rebuild writes; the figures agree with the data files; every lesson has its parts; every page and every page generator has the Learn link and its icon.
- `tests/learn.test.js`: `learn_page.js` run on a page of its named elements (the cards in both languages, the figures, both demos, the links); `mt=` is read once, dropped on write and opens only a tool the pane has.
- For the lessons the visitor does: `tests/test_learn.py` checks that A4's values and answers are computed from the published files (equal intervals worked out a second time in the test itself), that no answer or number is typed, that the page has the lesson's parts, and that nothing is stored or sent. `tests/learn.test.js` runs the kit and the lesson as a visitor would press them: every kind of interaction, the right answer of each question, both goals of the challenge, a limit moved by hand, Spanish, and the loading when opened.
- For the six lessons of step 3: `tests/test_learn.py` (`LessonsYouDo`) works each lesson's answers out again in Python from the published files (the neighbors of a municipio from the shared corners of the outlines, the region's rate weighted by residents, the counts in the nine boxes), checks that every file `do_read.js` reads is in the registry's `figures.inputs`, and that the page's file holds no figure. `tests/learn.test.js` runs each lesson as a visitor would: every option of every question (the right one is the data's, and each gives its own reason), every control of the figure, both goals of the challenge, and one pass in Spanish that fails on a sentence without Spanish, on a "tú" form, on a value left unfilled or on an English word left on the page.
- For the six lessons of step 4 (decision 137): `tests/test_learn.py` (`AskAQuestion`) works each lesson's answers out again in Python (the mean and the median at each step, the rings, the walks beside `learn.py`'s, the middles of the municipios, the marks of the hexagons), replays six changes that `learn.agree()` must catch, and checks that `do_ask.js` reads only files in the registry's `figures.inputs` and that no gauge is in a file the build writes. `tests/learn.test.js` runs each lesson as a visitor would, counts again from the published files with the map's own modules (the places inside each ring, the cells of each walk, the hexagons of the three sizes), runs B5 on five made-up gauges and on a file that cannot be read, and checks the Spanish of every sentence.
- For the five lessons of step 5 (decision 137): `tests/test_learn.py` (`JudgeAndFurther`) works each lesson's answers out again in Python from the published files (the barrios kept and their range, the correlation without each municipio, the boxes of the two-color legend, the counts not drawn, the parts of every code), checks that a small count, a withheld listing and a barrio's name beside a poverty rate are in no file, and that `do_judge.js` reads nothing from disk. `tests/learn.test.js` runs each lesson as a visitor would, recomputes the 78 correlations with the map's own module, reads D1's eight files with the tool's own reader, and checks the Spanish of every sentence.
- For the six lessons of step 6 (decision 137): `tests/test_learn.py` (`SixLessons`) works the answers out again in Python from the published files (the boxes and the correlation, the conditions, each region's sum over its sum, the averages of five years, the licenses), and checks that `do_more.js` reads only the files it names. `tests/learn.test.js` runs each lesson as a visitor would: all nine boxes, every point of the line, all 125 choices of conditions, every region both ways, every pair of windows and every part of the caption; then all six in Spanish.
- For one lesson at a time and the marks: `tests/learn.test.js` checks that the list asks for none of the figures' code and that a lesson does, once; it opens the page at each address, walks the path from the first lesson to the last, sets and takes back marks, clears them, reads back a store that holds something else, and runs the page in a browser that keeps nothing. `tests/test_learn.py` checks that the page script touches the browser's store in one place, under one name, and writes lesson ids only. `tests/i18n_core.test.js` checks the address the language switch goes to.
- By hand on 2026-11-14 (headless and in the preview): the page in English and Spanish, the three "Try it" links on a fresh load, and the tool's summary against the lesson's figures.

## Decided in the work, for the project lead's OK

- **"Aprende" (settled).** Step 1 used "Aprender" because the site's Spanish rule (`docs/i18n.md`, "Address") asks for the infinitive on menu items. The project lead chose "Aprende" on 2026-11-16, as decision 106 (a) said; `docs/i18n.md` records the exception.
- **The figures are in `js/learn_items.js`, not `site/data/learn.json`.** Approved by the project lead on 2026-11-17. The proposal named a data file. A script file (as the Knowledge registry does) needs no dataset record, license or ledger entry, and holds nothing that is not already published.
- **Six page generators were behind their pages.** Making the pages again would have set `chatboot.js?v=45` back to 35 or 36 on all six, and on two of them (Inflation, Route analysis) dropped three icons the pages list for the "All areas" menu (`bolt`, `price_change`, `wifi`). The generators now write what their pages already said. A test caught the icons; nothing checks the versions.

## Step 3, decided in the work

- **A real gap in place of a made-up one.** A3 needed an example of points and areas that do not fit. The data had one: 317 counted places have a point in no barrio, and 314 of them lie past the drawn coast, a median of 20 m out (beaches, piers). The lesson teaches with them and says what the build does with them; nothing on the map changes.
- **The Spanish of A4's link sentence names the panel's own words** ("Mismas clases en todos los años"), and A6 says "marks" rather than "hatches", because the barrio legend writes "less reliable" without the word "hatched".
- **Two barrios are named in A6** (the most populous with a published rate, and the one at the tenth of the barrios with the fewest residents): public Census Bureau estimates for public areas, chosen by a rule, not by hand.

## Step 4, decided in the work

- **C1 compares only sure barrio estimates.** With every barrio, the widest spread inside a municipio was 0% against 100%: the noise of tiny samples, which is lesson A6's point, not C1's. The lesson counts a barrio only where its margin is within 30% of the estimate (412 of 885), and says so.
- **C1 names the municipio, not its barrios.** The widest spread (Toa Baja, 32.4%: barrios from 28.9% to 95.6%) is given without the barrios' names, so the page does not single out a poor barrio. A test checks it.
- **C2 uses degrees and poverty** because the relation is strong by municipio (r = −0.73) and weaker by barrio (r = −0.54): it shows that a correlation depends on the areas, and the lesson says neither measure causes the other.
- **C3 counts the privacy rule's withheld listings** (1,005: 971 holiday rentals, 34 units named by an address), with no name or place, and links to no withheld listing.

## The workshop guide (step 5)

The section `#guide` of `learn.html`, after the lessons: a plan for 60 to 90 minutes (A1, A5, B3 and B4, C1 and C2, D1, then C3 and A6), three exercises on the live map, notes for the facilitator, and a one-page handout ("five questions before you trust a map"). It is part of the page, so it switches language with the page and needs no new page, route or generator.

**It prints alone.** The button "Print the guide and the handout" marks the body (`ln-print-guide`) while the browser prints; `learn.css` then hides everything in `main` but `#guide`, and the handout starts a new page. Checked on 2026-11-16 with headless Chrome: two pages, the guide and then the handout, nothing else from the page.

## Step 5, decided in the work

- **The guide is a section of the Learn page, not a separate page.** The plan asked for a printable guide in Spanish and English: the page's language switch gives both, and a separate page would have needed its own top bar, route, budget and Spanish scope.
- **D1's exercise needs no practice file.** A new sample data file would need a dataset record and a license. Instead the exercise draws an area, downloads the tourism places inside it as a CSV from Study areas (which writes `lat` and `lon`) and loads that file into Count my points.
- **D2 recommends EPSG:32161** (NAD83 / Puerto Rico & Virgin Is.) to measure in meters, and says the published files are GeoJSON in longitude and latitude (RFC 7946; `learn.py` fails if a file names another `crs`).

## Not yet

Decision 106 (h): a native Spanish reader reads each lesson, and a person who teaches workshops reads the guide, before the "In review" marker goes.
