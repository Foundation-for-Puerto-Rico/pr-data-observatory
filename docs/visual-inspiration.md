# Visual inspiration: from a question to a visual form

Since 2026-12-05 the project lead's rule is that every Knowledge Area draws its visualization ideas from [Information is Beautiful](https://informationisbeautiful.net/) (IIB) and from the winners of the [Information is Beautiful Awards](https://www.informationisbeautifulawards.com/), and that data artists may express themselves in the observatory. This guide says how: how to go from a dataset and a question to a visual form, a catalog of forms that fit the observatory's data (each with the piece that shows it), the steps a contributor follows, the path for data artists, and the checklist every Knowledge Area pull request uses.

The goal is visuals that a member of the public reads correctly the first time, and some that make a person want to look again. Correct is the floor, not the goal.

## 1. Inspiration, never copying

- **Take the idea, not the artwork.** What we borrow is how a piece encodes, compares, labels and guides the eye. We never copy IIB's images, illustrations, icons, layouts traced from theirs, text or data, and we never put an IIB image on a page.
- **Quote at most one short phrase**, in quotation marks, with a link to the piece. Otherwise describe it in our own words and link it.
- **Credit the idea in the pull request**: name and link the piece that inspired the form. The page itself shows no credit to IIB unless the project lead asks for one.
- **Our numbers come only from the observatory's own published files** (`site/data/`, listed in the data dictionary). An IIB piece is never a data source.

## 2. The four elements of a visualization that works

IIB's founder sums up a working visualization as four elements in one diagram, [What Makes A Good Data Visualization?](https://informationisbeautiful.net/visualizations/what-makes-a-good-data-visualization/): **information** (the data), **story** (the concept), **goal** (the function) and **visual form** (the metaphor). In that diagram, a piece with good data, a clear goal and a fine form but no story is boring; one with data, story and form but no goal is useless; data and form alone give eye candy or data art. In the observatory each element has a check:

| Element | The question we answer | The observatory's check |
|---|---|---|
| Information | Is every mark true to a published figure? | Dataset id in `dictionary_src/datasets.json`, source and year named, units and margin of error stated, the data contract and the tests pass (`docs/adding-data.md`). |
| Story | What should a reader know after ten seconds? | One sentence, in Spanish and English, that the figures support. It states a fact, not a judgment. |
| Goal | What does the reader need to do with it? | One reader task from section 3 (compare, rank, see change, see parts of a whole, see two measures at once, find a place, follow a flow, sense scale). |
| Visual form | Which form makes that task easy? | One form from the catalog in section 4, or a new one that passes the accuracy rules in section 5. |

## 3. From a dataset and a question to a form

1. **Write the question in the reader's words**, in both languages. "¿Mi municipio recibe más o menos dinero federal por residente que los demás?" is a question; "FEMA PA obligations by municipio" is a dataset.
2. **Name the reader and the task.** Readers: a resident, a journalist, a municipal planner, a funder, a student, a statistician. Tasks:
   - *How big is it?* (scale, often across orders of magnitude)
   - *How does it compare?* (rank, or against a benchmark such as the US or the island)
   - *How did it change?* (time)
   - *What is it made of?* (parts of a whole)
   - *Do two things go together?* (two measures for the same places)
   - *Where?* (place)
   - *From where to where?* (flows)
   - *Who is affected?* (people as units)
   - *How sure are we?* (uncertainty)
3. **Read the shape of the data.** Geography (island, region, municipio, barrio, tract, block group, hexagon, point, line, raster). Time (one year, annual series, monthly). Kind of measure (count, rate, share, money in current or constant dollars, index, estimate with a margin of error, modelled value). Number of categories.
4. **Pick two or three candidate forms** from the catalog below, open the piece that shows each, and write in the pull request which one you chose and why.
5. **Sketch with real numbers** before writing code: draw three places by hand or in a quick SVG, always including San Juan, a small municipio (Culebra, Maricao or Las Marías) and the island. If the small municipio vanishes or San Juan swamps everything, change the form.
6. **Run the accuracy checks** (section 5), the **accessibility checks** (section 6) and the **language checks** (section 7).
7. **Do a reading test.** Show the sketch or the built piece to someone who did not make it, ask the question from step 1, and record whether they answered it correctly from the visual alone.

Two references help with step 4 when nothing below fits: [From Data to Viz](https://www.informationisbeautifulawards.com/showcase/2727) (IIB Awards 2018, Bronze), a chooser that goes from the kind of data to the forms that suit it, and [1 dataset 100 visualizations](https://www.informationisbeautifulawards.com/showcase/6223-1-dataset-100-visualizations) (IIB Awards 2023, Bronze), which draws one small table a hundred ways and shows how much the form changes the story.

## 4. A catalog of forms that fit our data

Each row says when to use the form, which of our data fits it, the piece that shows it, and whether the observatory already has the tool. "Page chart" means an SVG drawn by the page's own script, the pattern of most Knowledge Areas today (there is no shared chart module; Housing alone uses Chart.js); "map layer" means a layer type of the shared map (`site/js/core/layers.js`); "missing" means the tool must be built first (section 9). On 2026-12-05 neither the 2D nor the 3D map had a flow (origin to destination) layer, a swipe between two maps, an isochrone layer or a dot-density layer.

### How big is it?

| Form | Use it when | Our data that fits | Inspired by | Tool |
|---|---|---|---|---|
| **Area blocks**: one square per amount, area in proportion to the value, grouped by kind | Readers cannot picture millions or billions; amounts of very different size must sit side by side | Budget by function and agency, federal funds, disaster funds, generation by fuel | [The Billion Dollar Gram](https://informationisbeautiful.net/visualizations/the-billion-dollar-gram/), [Trillions](https://informationisbeautiful.net/visualizations/trillions-what-is-a-trillion-dollars/) | Page chart (treemap layout, about 2 KB of code). The Federal grants page has one, written as HTML blocks by its `make_page.py`, with no script: agencies by the dollars obligated, the part not paid out at each block's foot (decision 124, step 3) |
| **Income and spending side by side** | A budget's sources and uses must be read together | Commonwealth budget by fund and by function | [UK Government Spending: Incomes & Outcomes](https://informationisbeautiful.net/visualizations/uk-government-spending-incomes-outcomes/) | Page chart |
| **Scale ladder**: each step zooms out by a factor of ten, the last step's block shown small inside the next | Values span 1 to 1,000,000 and a log axis would lose the public | Passengers by airport, federal award sizes, energy by source, earthquake magnitudes | [Million Lines of Code](https://informationisbeautiful.net/visualizations/million-lines-of-code/), [Radiation Dosage Chart](https://informationisbeautiful.net/visualizations/radiation-dosage-chart/), [How Many Gigatons of CO2?](https://informationisbeautiful.net/visualizations/how-many-gigatons-of-co2/) | Page chart. The Energy page has one: of every 1,000 kWh made in the last full year, the renewables 10 times larger and hydroelectric and landfill gas 100 times larger, each bar joined to the part of the bar above it by a shaded band; HTML bars, so the figures stay readable on a phone (decision 124, step 4) |
| **Everyday unit**: a large amount restated in a unit people know | A total means nothing alone | Water in reservoirs as days of supply, energy as homes powered, money per resident | [Mega What?](https://informationisbeautiful.net/visualizations/mega-what-the-worlds-biggest-and-most-notable-power-plants/) | Text and page chart; the unit must come from a published figure. The Public spending page's Total tile adds the budget per resident per day: the fiscal year's days (366 when it holds a February 29) and the page's one population, the Census Bureau's estimate for July 1, 2025 (decision 124, step 4) |

### How does it compare?

| Form | Use it when | Our data that fits | Inspired by | Tool |
|---|---|---|---|---|
| **Bars against a benchmark line** | Each place or group is judged against one reference | Puerto Rico against the median US state (health), women's labor force participation against the US, municipio against the island | [Diversity in Tech](https://informationisbeautiful.net/visualizations/diversity-in-tech/) | Page chart |
| **Focus and peers**: one place picked, the rest shown faintly behind it on every measure | A reader asks "how is my municipio doing?" across many measures | Any municipio series; the profile page | [How do we compare?](https://www.informationisbeautifulawards.com/showcase/6559-how-do-we-compare) (IIB Awards 2023, Gold) | Page chart; the profile has the data |
| **Each place is first at something**: a labelled map, one record per place | Inviting curiosity: a cover for an area or the map | The series where each municipio ranks first, per resident or as a rate | [Because Every Country Is the Best at Something](https://informationisbeautiful.net/visualizations/because-every-country-is-the-best-at-something/) | Static SVG map and cards. The page Where each municipio stands out (first-at.html) ranks the 78 municipios on 180 measures: counts per 1,000 residents, ACS leads only when they beat both margins of error, ties shared by at most three, one measure per municipio by a maximum matching, and the best place said as it is where no first place is left (decision 124, idea 5; docs/first-at.md) |

### How did it change?

| Form | Use it when | Our data that fits | Inspired by | Tool |
|---|---|---|---|---|
| **Timeline of events as bubbles**: x is time, size is magnitude, color is kind | Discrete events of very different size | Storms and their damage, earthquakes, federal awards after each disaster | [World's Biggest Data Breaches & Hacks](https://informationisbeautiful.net/visualizations/worlds-biggest-data-breaches-hacks/) | Page chart |
| **Annotated peaks**: a line or area with each peak named in words | A series is driven by a few events the reader must recognise | Federal outlays (María, COVID-19), passengers (2017, 2020), outages | [Mountains Out of Molehills](https://informationisbeautiful.net/visualizations/mountains-out-of-molehills/) | Page chart |
| **Small multiples of the island**: one small map per year or period, same scale | Change in place over time | Population and net migration by municipio, broadband by barrio by release | [Die Stadtflucht / The Urban Escape](https://www.informationisbeautifulawards.com/showcase/5910-die-stadtflucht-the-urban-escape) (2023, Silver), [The Millions Who Left](https://www.informationisbeautifulawards.com/showcase/4025) (2019, Silver) | Page chart from `municipios.geojson` (missing as a map tool) |

### What is it made of?

| Form | Use it when | Our data that fits | Inspired by | Tool |
|---|---|---|---|---|
| **Nested whole**: the whole as one shape, divided step by step into its parts | Following a total down to a small part | Where the budget goes, where electricity comes from, where all of Puerto Rico's land is | [Water World](https://informationisbeautiful.net/visualizations/water-world-distribution-of-the-all-the-water-in-all-the-world/) | Page chart |
| **Land as a grid of squares**: the island rearranged so each square is the same area of one use | Land use or cover, where map shapes hide the totals | Land cover, protected areas, flood zones, solar rooftops | [Here's How America Uses Its Land](https://www.informationisbeautifulawards.com/showcase/3257) (Bloomberg, 2018, Gold) | Page chart |

### Do two things go together?

| Form | Use it when | Our data that fits | Inspired by | Tool |
|---|---|---|---|---|
| **Quadrant scatter with named corners**: each place a dot, the four corners named in plain words | Two measures per place, and the reader must find places that are high on one and low on the other | Need against money, heat against tree cover, broadband available against adopted | [Best in Show](https://informationisbeautiful.net/visualizations/best-in-show-whats-the-top-data-dog/), [The MicrobeScope](https://informationisbeautiful.net/visualizations/the-microbescope-infectious-diseases-in-context/), [Caffeine vs. Calories](https://informationisbeautiful.net/visualizations/caffeine-and-calories/) | Page chart; Public money, Urban heat, Route analysis and Opportunity Zones have one (decision 124, step 2), and the Federal grants page's programs, with circle area for a third measure (step 3). The corners count the places on each side of the medians; the dots keep a band free at the top and bottom for the corners' names. A skewed measure goes in order from lowest to highest, equal values sharing a place, with ticks at the lowest, median and highest value. Places with the same two values share one bigger dot. The two-dataset map legend is decision 123 |
| **Evidence bubbles**: each claim a bubble, its height the strength of the evidence | Readers must see how sure a figure is, not only its size | Estimates with margins of error, modelled values, survey results | [Snake Oil?](https://informationisbeautiful.net/visualizations/snake-oil-scientific-evidence-for-health-supplements/) | Page chart |

### Where? From where to where?

| Form | Use it when | Our data that fits | Inspired by | Tool |
|---|---|---|---|---|
| **3D height from data**: a measure raised as terrain or columns | The measure is height-like or the 3D view adds a sense of mass; always with a 2D reading | Night lights, building heights, population density | [Earth At Night, Mountains Of Light](https://www.informationisbeautifulawards.com/showcase/4257) (2019, Gold), [Spain lives in flats](https://www.informationisbeautifulawards.com/showcase/5409) (2022, Bronze) | 3D view (exists for buildings and columns; terrain from a raster is missing) |
| **Path and exposure**: a hazard's path drawn over what lies under it | Who and what were in the way | Storm tracks, flood zones, landslides | [What Lies in Irma's Path](https://www.informationisbeautifulawards.com/showcase/3435) (2018, Silver) | Map layers (exist) |
| **Before and after a fix**: the same place under two conditions | A remedy has a measured effect | Surface heat with and without tree cover | [Seeking shadow. A cool fix for hot cities](https://www.informationisbeautifulawards.com/showcase/6995-seeking-shadow-a-cool-fix-for-hot-cities) (2024, Silver) | Map swipe (missing) or two page charts |
| **Flows**: curved lines from origin to destination, width in proportion to the count | Movements between places | Commuting between municipios, air routes | [Flowmap.blue](https://www.informationisbeautifulawards.com/showcase/3815) (2019, Bronze) | Being built under decision 123; reuse it, do not rebuild it |

### Who is affected? How sure are we?

| Form | Use it when | Our data that fits | Inspired by | Tool |
|---|---|---|---|---|
| **Unit chart**: one dot for each person (or for each 100, 1,000) | A share must feel like people | Adults with a condition out of 100, homes without broadband, deaths by cause | [This is a Teenager](https://www.informationisbeautifulawards.com/showcase/7177-this-is-a-teenager) (The Pudding, 2024, Gold), [Senseless](https://informationisbeautiful.net/visualizations/senseless-conflict-deaths-per-hour/) | Page chart; never one dot for one real, identifiable person |
| **Everyday item as a lens**: one familiar thing whose parts or price tell the larger story | Abstract indexes (prices, budgets) | Inflation by category, the cost of a basket | [What's driving up burger prices?](https://www.informationisbeautifulawards.com/showcase/7147-what-s-driving-up-burger-prices) (ABC News, 2024, Silver) | Page chart; the item's figures must be published figures. The Inflation page has one: what $100 of 2000 buys every five years, as $100 bills whose area is what they buy at the year's average prices, Puerto Rico and the United States (decision 124, step 4) |
| **Uncertainty shown, not footnoted**: ranges, fans or blurred ends | Estimates, forecasts and models | ACS estimates, inflation forecasts, the visitor model | [Degrees of Uncertainty](https://www.informationisbeautifulawards.com/showcase/5495) (2022, Gold) | Page chart |
| **One chart, one fact, one sentence** | The headline of a page | Each area's lead figure | [Beautiful News](https://informationisbeautiful.net/beautifulnews/) | Page chart |

### Expressive pieces

These are for data artists (section 10). They trade some precision for feeling, so they always come with a plain chart or table of the same figures nearby.

| Form | Inspired by | Our data that could carry it |
|---|---|---|
| Rings of a tree, one ring per period | [Simulated Dendrochronology of U.S. Immigration 1790-2016](https://www.informationisbeautifulawards.com/showcase/3312) (2018, Gold and Most Beautiful) | Net migration by decade, population by census |
| A woven or quilted pattern | [Aguayos](https://www.informationisbeautifulawards.com/showcase/7588-aguayos-exploring-the-beauty-of-migratory-flows-within-latin-america-and-the-caribbean) (2024), [Material Interactions: Data-Driven Community Quilting](https://www.informationisbeautifulawards.com/showcase/7043-material-interactions-data-driven-community-quilting) (2024, Silver) | One patch per municipio; flows in and out |
| Objects you can hold | [Databeads](https://www.informationisbeautifulawards.com/showcase/7521-databeads) (2024, Silver) | A year of rainfall or reservoir levels as a bracelet, photographed with its data file |
| Sound | [Commute](https://www.informationisbeautifulawards.com/showcase/4203) (2019, Silver), [Ripple Effect](https://www.informationisbeautifulawards.com/showcase/6320-ripple-effect) (2023, Gold) | River levels, earthquakes, bus departures; always with a silent reading |

## 5. Accuracy rules (they bind everyone, data artists included)

- **Every mark comes from a published file.** It is read from `site/data/` by the page's script or by the generator that writes the page (`docs/analysis/<area>/make_page.py`); no number is typed by hand. The pull request lists the dataset ids.
- **Area shows value**: a square's or a circle's area, never its radius or side, is in proportion to the value. Bars start at zero. No perspective, tilt or 3D on a quantity unless height is the quantity, and then a 2D reading is one click away.
- **Rates for shading, totals for symbols.** A shaded map of places of different size shows a rate, a share or a value per resident; a total is a sized symbol.
- **One scale when things are compared.** Side-by-side maps or charts share a scale, and a scale held across years says so (decision 123 found a legend called "terciles" that were not thirds in a single year).
- **Money says its dollars**: current or constant (and of which year), fiscal or calendar year.
- **Estimates carry their uncertainty.** Show the margin of error, or say when two places cannot be told apart. A rank inside the margin of error is not a rank.
- **Privacy holds.** Private homes and sensitive places are counted by area, never drawn or named (`docs/places-privacy.md`). Counts about people below the floor of 10 are not shown.
- **The metaphor must not say more than the data.** A leaking bucket, a drain or a fire says something the figures may not support. The words rules of each area still hold (for example, the Public money pages' own wording rules in their docs).
- **Limits are stated about the figures**, never about the page ("What the figures leave out", not "What this page does not do").
- **Colors come from `site/js/core/palettes.js`** (`docs/palettes.md`). A new palette is allowed, data artists included, after it passes the color-vision test in section 6.

## 6. Accessibility

- **Not by color alone.** Every class or series is also told by a label, a position or a pattern (WCAG 2.2, 1.4.1).
- **Color vision.** A new palette runs `docs/analysis/palettes-2026-10/colour_vision.py`; pairs that must stay apart reach a CIEDE2000 difference of 5 or more under all three simulations (`docs/palettes.md`).
- **Contrast**: 4.5:1 for text (1.4.3), 3:1 for marks, lines and legend swatches against their background (1.4.11).
- **Keyboard, focus and tap.** Anything a hover shows is also shown on focus and on tap, as the glossary's terms are.
- **A text alternative.** Each visual has a one-sentence description and a link to its published file or a table of its values.
- **Motion.** No animation that cannot be paused, and every animation stops under `prefers-reduced-motion` (as `reservoirs.css` and `twin.css` do).
- **Phone width.** It reads at 360 px without sideways scrolling; legends and labels stay legible.
- **Plain language** (ISO 24495-1): the title states the finding in words; axes and legends carry units.

## 7. Spanish and English

- Every word on the page goes through `T()` with its Spanish in `i18n_src/es/*.json` (`docs/i18n.md`).
- Every technical term gets a sourced definition in both languages in `dictionary_src/glossary.json` (`docs/glossary.md`).
- Spanish runs about a quarter longer than English: leave room in labels, legends and corners.
- A title or metaphor must work in both languages. A pun that works in one is replaced, not translated.

## 8. Size

Every page has a weight budget (`dictionary_src/routes.json`, checked by `budget.py`). A new visual states in its pull request how many KB it adds. Prefer an SVG drawn by the page's own script to a charting library; load a heavy piece only when its section is opened or scrolled into view.

## 9. When a visual needs a new map tool

A saved view of the Map Gallery can only combine the layer types the map already has. When a visualization needs a new kind of layer or tool (flows on roads, small multiples of the island, a swipe between two maps, terrain raised from a raster), the tool is built first, in its own pull request, with its own tests and Learn notes; the view or the Knowledge Area piece comes after it.

## 10. The data artist path

The observatory welcomes data artists: designers, illustrators, students, musicians and anyone who wants to make an expressive piece from its published data.

**What is open.** The form, the metaphor, the palette (once it passes section 6), motion, sound, hand-made or physical pieces (photographed, with the data file they were made from).

**What still binds.** The accuracy rules (section 5), privacy, the accessibility rules (section 6), both languages (section 7), and the observatory's data rule: only data already published in `site/data/`. New data enters the observatory first through the data contract (`docs/adding-data.md`), never through a piece.

**How to propose.** Open an issue titled "Data art proposal: …" with:
1. the question or the feeling the piece should leave, in one sentence;
2. the dataset ids it uses;
3. a sketch;
4. the piece that inspired it, if any;
5. how a reader learns to read it (one line of "how to read");
6. the plain chart or table that will sit next to it;
7. its size and where it would live: a section of a Knowledge Area, or a saved view of the Map Gallery when it only uses existing layers;
8. the credit wanted (a name or handle, and a link).

**How it is reviewed.**
1. *Data check*: a person who did not make the piece traces every kind of mark to its file and checks five values against the file.
2. *Reading test*: three people who did not make it answer the piece's question from the piece alone; the answers are recorded in the pull request.
3. *Accessibility and language*: the checks of sections 6 and 7, and a native reader of Spanish.
4. *Publication*: the project lead approves it. Like any area content, it may carry the "In review" marker first (`docs/knowledge-areas.md`).

**Credit.** The piece carries a credit line with the artist's chosen name and link, with the artist's written agreement; the pull request records the inspiration. The artist confirms the work is their own and agrees to publish it under the repository's license.

**Keeping it true.** A piece drawn by code from the data files updates with them. A hand-made or physical piece is frozen: it states the date of its data ("Datos de junio de 2026" / "Data of June 2026"), and it is taken down or redone if a correction changes its figures.

## 11. Checklist for every Knowledge Area pull request

Copy this into the pull request and tick each line.

- [ ] The question in one sentence, in Spanish and English; the reader and the task named.
- [ ] The form chosen and the piece that inspired it linked in the pull request; nothing copied.
- [ ] Every mark read from a published file; the dataset ids listed.
- [ ] Honest encodings: area in proportion to value, bars from zero, rates for shading, one scale when compared, dollars stated, margins of error shown or named.
- [ ] Privacy: sensitive places counted, not drawn; no count about people below 10.
- [ ] Palette from `palettes.js`, or a new one that passes `colour_vision.py`; nothing told by color alone.
- [ ] Contrast 4.5:1 for text and 3:1 for marks; focus and tap for every hover; reduced motion respected; a text alternative and a link to the data.
- [ ] Reads at 360 px wide.
- [ ] Every word through `T()`; every technical term in the glossary with a source.
- [ ] No sentence about the page itself; limits stated about the figures.
- [ ] `budget.py` passes; the KB added stated.
- [ ] Any new map tool merged first, in its own pull request.
- [ ] Reading test: someone who did not build it answered the question from the visual alone.

### Lista para cada pull request de un Área de conocimiento

- [ ] La pregunta en una oración, en español e inglés; el lector y la tarea nombrados.
- [ ] La forma elegida y la pieza que la inspiró enlazadas en el pull request; nada copiado.
- [ ] Cada marca leída de un archivo publicado; los identificadores de los conjuntos de datos listados.
- [ ] Codificación honesta: área proporcional al valor, barras desde cero, tasas para sombrear, una sola escala al comparar, dólares indicados, márgenes de error mostrados o nombrados.
- [ ] Privacidad: lugares sensibles contados, no dibujados; ningún conteo de personas menor de 10.
- [ ] Paleta de `palettes.js`, o una nueva que pase `colour_vision.py`; nada dicho solo con color.
- [ ] Contraste 4.5:1 para texto y 3:1 para marcas; foco y toque para todo lo que muestra el cursor; movimiento reducido respetado; una alternativa en texto y un enlace a los datos.
- [ ] Se lee a 360 px de ancho.
- [ ] Toda palabra por `T()`; todo término técnico en el glosario con su fuente.
- [ ] Ninguna oración sobre la página misma; los límites dichos sobre las cifras.
- [ ] `budget.py` pasa; los KB añadidos indicados.
- [ ] Toda herramienta nueva del mapa fusionada antes, en su propio pull request.
- [ ] Prueba de lectura: alguien que no lo construyó contestó la pregunta solo con la visualización.
