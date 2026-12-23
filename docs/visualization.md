# Visualization guide: how the observatory draws a chart

Roadmap VZ-1 (19 Dec 2026). This is the rulebook for every chart on a reading page (the Knowledge Areas, the profile, the comparison and the Learn pages). The shared module that follows it is `site/js/core/charts.js` (VZ-2), styled by `site/css/charts.css` and tested by `tests/charts.test.js`. Maps keep their own rules (`docs/palettes.md`, `docs/engine.md`, `docs/layers.md`).

A chart on this site is read by people with different reading levels, on phones, in two languages, with screen readers and with color-vision deficiency. The rules below are what it takes for all of them to read the same figure.

## 1. Which chart for which question

| The reader's question | Draw | Module call |
|---|---|---|
| How did it change over time? | a line over ordered periods (years, months); a bar per period when there are 12 or fewer periods and each is a total | `line`, or `bar` |
| How do the parts add up, period by period? | stacked bars; at most five parts, the rest folded into "Other" | `bar` with `stacked: true` |
| Which places are highest or lowest? | horizontal bars, sorted, one row per place, the place in question stressed | `rows` with `mark` |
| How does Puerto Rico compare with the United States, group by group? | a dot plot, with the interval of each estimate as a line | `dots` |
| Is the same pattern true in several places or groups? | small multiples on one shared scale | `small` |
| What is the trend, in a table or next to a figure? | a sparkline, with the figure written in the text beside it | `spark` |
| Where is it high or low? | **a map, not a chart**: link to the map with the layer on (`docs/view-state.md`) | — |
| One number that matters | **not a chart**: write the figure, its year and its unit in the opening sentence | — |

Never two value axes on one chart. Two measures of different size go in two charts, in small multiples, or are indexed to a common base year (and the chart says so). Never a pie chart: a row of bars reads better. Never 3D effects.

## 2. What a chart always has

1. **A title that says what is measured, where and when**, in plain words: "Overdose deaths in Puerto Rico in the 12 months to each month", not "Overdoses". The unit is in the title or on the axis, never only in a footnote.
2. **A sentence beside it that says what the chart shows** (the "read" paragraph under each chart): the latest figure, its date and how it compares. The chart illustrates the sentence; a reader who cannot see the chart still gets the finding.
3. **A source line** for the section (the page's Sources section and the CSV block do the rest).
4. **The numbers behind it.** The module adds "Show the numbers", a table of every value, and "Save as CSV", which goes through `saveFile` so the file carries its sources and licenses (`docs/governance.md`, rule 4.1).
5. **A legend for two series or more.** With two to four series the module also writes each name at the end of its line on screens wider than 480 px, so a line is never identified by color alone.

## 3. Colors

- **The colors come from the shared palettes, never from a page.** Series colors are `--ch-1` … `--ch-8` in `css/charts.css`: in the light theme they are `Core.palettes.LINES` in the same order (a test checks it); the dark theme has its own lighter step of the same hue, so a series keeps its identity when the theme changes.
- **Puerto Rico is the site's blue** (`role: 'pr'`). **A comparison** (the United States, the median state, an earlier year) is the muted text color, dashed (`role: 'ref'`).
- **Assign colors in order, never by rank**: the same series keeps its color when a filter changes what else is shown. A ninth series is not a new color: fold it into "Other" or use small multiples.
- **The 4th series and later are dashed** by the module. This answers finding 4 of `docs/palettes.md`: the 4th and 5th line colors (`#79901E`, `#B56D00`) cannot be told apart with deuteranopia, so color must not be the only cue.
- **Text is never the series color** (except the name at the end of a line, which sits on its own line). Values, labels and the legend use the text colors.
- Sequential and diverging scales follow `docs/palettes.md`.

**What a check found (19 Dec 2026).** A color-vision check of the eight line colors as categorical colors (OKLab distance between neighbors, simulated protanopia, deuteranopia and tritanopia) fails in both themes: neighbors 4 and 5 are 1.6 apart under deuteranopia in the light theme, and the charcoal first color is too dark and gray to read as a series color. A tested alternative from the same brand ramps, blue `#338CB3`, gold `#FFA600`, dark red `#8C180D`, green `#A6BF33`, keeps every neighbor at least 24 apart under all three deficiencies, but gold and green fall under 3:1 contrast on white and need the labels and the table (which the module always gives). Changing `LINES` is a decision for the design owner (`docs/palettes.md`, "To change a palette"). Until then, the dashes, the end labels, the legend and the table carry what color alone cannot.

## 4. Axes, labels and units

- A bar always starts at zero. A line starts at zero by default; a page may set `zero: false` when the change is the point and the range is narrow (an index, a rate between 60% and 70%), and the title or the read sentence must say the axis does not start at zero.
- Ticks are round numbers (1, 2, 2.5 or 5 times a power of ten). The module chooses four to six of them.
- The axis prints only the labels that fit and always the latest one. For months, print the year at January (`tick`, `short`) and name the month in the tooltip and the table (`tip`).
- Numbers are written with the page's `fmt` (US form in both languages: 1,234.5). Give a chart its `format` for values and, if the axis needs fewer decimals, `axis`.
- Grid lines are light; the zero line is darker when values go below zero.

## 5. Margins of error and intervals (data standards, rule 5)

An estimate from a survey is shown with its interval wherever the source gives one:

- a **band** around a line (`lo`, `hi` on the series),
- a **whisker** on a bar, or a **line** through a dot (dot plot).

The tooltip and the table write it out ("95% interval: 12.1 to 14.3"), the CSV puts the bounds in their own columns (`name, low` and `name, high`), and the page names the interval in `interval` (90% for the Census Bureau's margins of error, 95% for CDC's surveys). Say in the read sentence when two values overlap enough that the difference may be chance.

## 6. Missing values (data standards, rule 8)

A missing value is never drawn as zero. A line breaks at a blank; a value alone between blanks is a dot; a bar is not drawn. The tooltip and the table say why the value is missing, in the words the source gives (`blank`: "Fewer than 10 deaths", "Too few respondents to publish"); otherwise "No data". The CSV leaves the cell empty, and its block names the reason (`csv.blank`).

## 7. Tooltips and the keyboard

- A pointer anywhere over the plot shows the values at the nearest period (lines and bars) or row (rows and dots). The tooltip lists every series at once, value first, then name and interval.
- The plot is one stop in the tab order. Once it has focus, the arrow keys move from period to period (left and right) or from row to row (up and down); Home and End jump to the ends; Escape hides the tooltip. A polite live region reads the same values to a screen reader.
- The drawing itself is hidden from screen readers (`aria-hidden`), because the plot's label, the live readout and the table carry everything it shows.
- A tooltip enhances, it never gates: every value is also in the table.

## 8. Phones

The module draws at the width the chart actually has (and again when it changes), so text keeps its size on a 360 px screen instead of shrinking with the drawing. On a narrow screen it drops the names at the ends of lines (the legend stays), thins the axis labels, and lowers the plot. Horizontal bars cut a long name with "…" and keep the full name in the table and as a hover title. Check every chart at 360 px and at 1280 px, in both themes.

## 9. Both languages

Every text a chart shows goes through `T()` where it is drawn: the page passes translated titles, series names and blanks, and the module translates its own words (scope `charts`, `i18n_src/es/charts.json`). A page that draws a shared chart lists `charts` in its `scopes` and `core/charts.js` in its `scripts` in `i18n_src/pages.json` (`docs/i18n.md`, rule 13). Spanish runs about 20% longer: keep series names under 24 characters, or the end labels give way to the legend.

## 10. Using the module

Load `css/charts.css` with the page's styles, and `js/common.js`, `js/core/text.js` and `js/core/charts.js` before the page's script (a test checks the order). Then:

```js
Core.charts.line(document.getElementById('suAdultTrend'), {
  title: T('Binge drinking: share of adults by year'),
  aria: T('Share of adults, 2011 to 2024'),          // what a screen reader hears first (default: the title)
  labels: years.map(String),                          // in full: the table and the tooltip use them
  series: [
    { name: T('Puerto Rico'), role: 'pr', values: pr, lo: lo, hi: hi },
    { name: T('Median of the 50 states and DC'), role: 'ref', values: us },
  ],
  format: (v) => fmt(v, 1) + '%', axis: (v) => fmt(v, 0) + '%',
  interval: T('95% interval'), blank: T('Too few respondents to publish'),
  head: T('Year'),                                    // the first column of the table
  csv: { name: 'substance-use.csv', from: ['substance_use.json'] },
});
```

| Call | Draws |
|---|---|
| `line(el, spec)` | lines over ordered labels, with intervals (`lo`, `hi`) as a band |
| `bar(el, spec)` | bars over ordered labels, grouped or stacked (`stacked`); negative values go below zero; intervals as whiskers |
| `rows(el, spec)` | horizontal bars, one row per label; `mark` is the row to stress; values at the bars by default with one series |
| `dots(el, spec)` | a dot per series in each row, its interval as a line |
| `small(el, spec)` | `spec.panels: [{ title, series }]`: one small line chart per panel on one shared scale, one table and one CSV for all |
| `spark(values, { width, height, mark })` | returns the SVG markup of a sparkline (decorative: write the figure beside it) |

The keys of a spec (all but `labels` and `series` are optional):

| Key | What it is |
|---|---|
| `title`, `aria` | the heading (an `<h3>`) and what a screen reader hears first (default: the title) |
| `labels` | the x labels (line, bar) or the row names (rows, dots), in full: the table and the tooltip use them |
| `tick(label, k)` | true for the labels the axis may print (default: all); overlapping ones are then dropped, keeping the last |
| `short(label, k)` | the text the axis prints for a label: `'2024'` for the month `'2024-01'` |
| `tip(k)` | the heading of the tooltip and of the table row (default: the label) |
| `series` | `[{ name, values, lo, hi, lo2, hi2, color, dash, role }]`: `lo2`, `hi2` an outer interval drawn as a lighter band around `lo`, `hi` (80% inside 95%); `role` `'pr'` or `'ref'`; `color` any CSS color (default: the series colors in order); `dash` true, false or a pattern |
| `format`, `axis` | the value as text; the axis text (default: `format`) |
| `zero`, `domain` | include 0 (default: yes, except dots); `[lo, hi]` to fix the axis |
| `interval`, `blank` | the name of the interval; what a missing value says (default "No data") |
| `interval2` | the name of the outer interval (`lo2`, `hi2`) |
| `from`, `projected` | the index of the first projected label: from there a line is dashed (joined to the last value before it) over a shaded area named `projected` (default "Projection"), bars are lighter with a dashed edge, the key names the projection, and the tooltip and the table add "(projected)" to the label |
| `head`, `order` | the first column's heading in the table; `'desc'` lists the table from the last label |
| `height`, `values`, `stacked`, `mark`, `ends`, `key` | plot height in px; values at the bars; stacked bars or rows (a stacked row prints its total, and its tooltip names only the parts it has); the stressed row; `false` to drop the end names or the legend |
| `csv` | `{ name, from, note, blank }`: adds "Save as CSV"; `from` lists the published files or sources (`docs/governance.md`, rule 4.1) |
| `table` | `false` to leave out "Show the numbers" |
| `go(k, i)`, `goHelp` | what selecting row `k` (or its part from series `i`) means to the page, written as `data-go` on the row's name and parts (rows only); the page's own click handler reads it. Enter on the row being read clicks its name. `goHelp` replaces the default help "Press Enter to choose it." |

Calling the same function again on the same element redraws it (a menu that changes the measure): the open table and the keyboard position survive. Without a page, `Core.charts.render(type, spec, width)` returns the markup, which is how `tests/charts.test.js` checks it.

## 11. Moving a page onto the module (VZ-3)

One area per pull request. For each chart: replace the page's own drawing function with the module call, pass full labels (not the `''` placeholders the old functions used), give `tip`, `blank`, `interval` and `csv`, delete the page's chart CSS that nothing else uses, add `charts` and `core/charts.js` to the page in `pages.json`, run `python i18n.py`, and raise the page's script budget in `dictionary_src/routes.json` by what the module adds (about 9 KB compressed, once per visit: the browser keeps it for the next page) less what the page lost. Take a capture of the page before and after at 360 and 1280 px, in both themes.

Done: **Substance use** (sections 1 to 3, 19 Dec 2026; section 6's opioid prescribing by year, 22 Dec 2026), **Air travel** (sections 1, 2, 4 and 5, 21 Dec 2026; the routes stay tables), **Electricity bill** (sections 2 to 4, 21 Dec 2026; the pieces of the bill keep the calculator's colors), **Energy** (the mix, rooftop solar, SAIDI, one district and the price, 21 Dec 2026; the fuels keep the Power plants layer's colors; the fiscal-year chart, with a label at the end of each year's line, stays the page's own), **Birds** (months and years, 21 Dec 2026), **Inflation** (the monthly rates with their projection and 80% and 95% bands, the years, the groups since 2020 and income, 22 Dec 2026; the module learned `from`, `lo2` and `hi2` for it). **Reservoirs** (the last year by day with its usual band, every month, and Puerto Rico's share below usual, 22 Dec 2026; the same month in every year stays dots of the page's own, with this year's larger). **Power reliability** (one district by month beside the whole grid, and the hours by where outages started, 22 Dec 2026; the fiscal-year lines, labelled at their ends like Energy's, and the three ways of counting 2025, whose long names would be cut, stay the page's own). **Tourism supply** (places by type, by tourism region and by how many signs of digital presence their listing had, 22 Dec 2026; the module learned stacked rows and `go`, which puts the page's `data-go` on each row and part, so a click, or Enter on the row being read, opens the list of its places; the ring of categories stays the page's own). **Public money** (the share of each FEMA program placed in a municipio, 22 Dec 2026; the bivariate map, its key and the scatter plot stay the page's own). **Women in the labor force** (women and men by area, age, children and over time, with their 90% margins, 22 Dec 2026; the 100 squares, the gap's split by age and the municipio dots with the area's lines stay the page's own). **Health conditions** (one condition over the years, Puerto Rico with its 95% range beside the median US state, 22 Dec 2026; the bars inside the tables stay). **Housing** (the population line, broken where the estimates change census base, rent and owner costs as a share of income, owners by age, and the trend of the municipalities picked in a dataset's full data, 22 Dec 2026; the 28 ranked bar charts tied to their maps, which `tests/browser/capture_housing.js` reads, and the income and home value scatter plot stay on Chart.js). Opportunity Zones has nothing to move: a map, a scatter plot and tables. **Public spending** (the proposed, approved and spent columns of each fiscal year, 23 Dec 2026; the module loads with the page's after-ready charts, off the first load, and the fund-to-function bands, the hexagon map and the method card stay in `public_spending_charts.js`). The other Health sections (deaths by cause, heart disease and stroke, cancer, drug deaths) draw only maps and tables, which the module does not draw. **Visitor economy** (the trend, 23 Dec 2026: the model report's one chart with two axes is now two charts over the same years, visitors as bars and spending as a line, each on its own scale, as Francis chose; and the jobs counted with suppliers and workers' spending, low to high; the air arrivals, the stay and spend splits and the regions stay the page's own). Every page that drew its own bars or lines in the same way is now on the module.

## 12. Before a chart ships

- [ ] The title says what, where and when; the unit is on the axis or in the title.
- [ ] A sentence beside it gives the finding without the chart.
- [ ] Intervals are drawn where the source gives them; blanks say why.
- [ ] Two series or more have a legend; Puerto Rico is blue and the comparison dashed.
- [ ] It reads at 360 px and at 1280 px, in the light and the dark theme, in English and in Spanish.
- [ ] Tab reaches it; the arrow keys read every value; the table opens; the CSV saves with its sources.
- [ ] No new technical word without its glossary entry (`CONTRIBUTING.md`, rule 7).
