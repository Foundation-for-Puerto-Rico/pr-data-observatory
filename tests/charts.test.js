// Tests for the shared charts (site/js/core/charts.js; roadmap VZ-2; docs/visualization.md). Run: node --test tests/charts.test.js
//  - the scale: round ticks that cover the values and 0, labels that do not overlap, lines that break at a blank, bands of intervals
//  - the markup of each kind of chart: every text escaped, a focusable plot with its help, a key for two series or more, the table and "Save as CSV"
//  - the table and the CSV rows behind a chart: every value, the intervals in their own columns, blanks as null
//  - the colors: the light series colors of charts.css are Core.palettes.LINES, and the dark theme gives every one of them a color
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

globalThis.fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const core = (n) => require(path.join(__dirname, '..', 'site', 'js', 'core', n + '.js'));
const C = core('charts'), palettes = core('palettes');
const SITE = path.join(__dirname, '..', 'site');

const spec = () => ({ title: 'Deaths <by> year', labels: ['2019', '2020', '2021', '2022'], format: (v) => fmt(v), head: 'Year',
  series: [{ name: 'Puerto Rico', role: 'pr', values: [10, null, 30, 40], lo: [8, null, 25, 35], hi: [12, null, 35, 45] }, { name: 'United States & DC', role: 'ref', values: [20, 22, 24, 26] }] });

test('ticks: round steps that cover the values, and a flat or empty range still has a scale', () => {
  assert.deepStrictEqual(C.ticks(0, 861).ticks, [0, 200, 400, 600, 800, 1000]);
  assert.deepStrictEqual(C.ticks(0, 1, 4).ticks, [0, 0.25, 0.5, 0.75, 1]);
  assert.deepStrictEqual(C.ticks(-12, 30).ticks, [-20, -10, 0, 10, 20, 30]);
  assert.deepStrictEqual(C.ticks(5, 5).ticks.slice(0, 1), [0], 'one value: the axis runs from 0');
  assert.deepStrictEqual(C.ticks(0, 0).ticks.slice(-1), [1]);
  assert.deepStrictEqual(C.ticks(NaN, null).ticks.slice(-1), [1]);
  for (const [a, b] of [[0.0031, 0.0094], [1234, 98765], [-5.5, -0.2], [12.3, 12.9]]) { const t = C.ticks(a, b); assert.ok(t.lo <= a && t.hi >= b, `${a}..${b} inside ${t.lo}..${t.hi}`); assert.ok(t.ticks.length >= 3 && t.ticks.length <= 7, `${a}..${b}: ${t.ticks.length} ticks`); }
});

test('thin: the axis keeps the last label and drops those that would overlap', () => {
  const labels = Array.from({ length: 20 }, (_, k) => String(2000 + k)), pos = (k) => k * 20;
  const keep = C.thin(labels, pos, 45);
  assert.strictEqual(keep[keep.length - 1], 19, 'the latest label is printed');
  keep.forEach((k, i) => { if (i) assert.ok(pos(k) - pos(keep[i - 1]) >= 45); });
  assert.deepStrictEqual(C.thin(labels, pos, 1, (l) => +l % 5 === 0), [0, 5, 10, 15], 'tick() chooses which labels may print');
  assert.deepStrictEqual(C.thin(['a', '', 'c'], pos, 1), [0, 2], 'an empty label is never printed');
});

test('path and band: a blank breaks the line, and the band covers only the runs with both bounds', () => {
  const x = (k) => k * 10, y = (v) => v;
  assert.strictEqual(C.path([1, 2, null, 4, 5], x, y), 'M0,1L10,2M30,4L40,5');
  assert.strictEqual(C.path([null, null], x, y), '');
  assert.strictEqual(C.band([1, 1, null], [3, 3, null], x, y), 'M0,3L10,3L10,1L0,1Z');
});

test('a line chart: escaped text, a focusable plot with its help, a key, end names, the band of the interval, the table and the CSV button', () => {
  const s = spec(); s.csv = { name: 'deaths.csv', from: ['substance_use.json'] };
  const { html, plot } = C.render('line', s, 720);
  assert.ok(html.includes('Deaths &lt;by&gt; year') && !html.includes('<by>'), 'the title is escaped');
  assert.ok(html.includes('United States &amp; DC'), 'a series name is escaped');
  assert.match(html, /<div class="ch-plot" tabindex="0" role="group" aria-roledescription="chart" aria-label="Deaths &lt;by&gt; year\. Use the left and right arrow keys/);
  assert.match(html, /<svg class="ch-svg"[^>]*aria-hidden="true"/, 'the drawing is hidden from screen readers: the plot speaks and the table holds the numbers');
  assert.match(html, /class="ch-band"/); assert.match(html, /class="ch-endtag"[^>]*>Puerto Rico</);
  assert.match(html, /<ul class="ch-key">/); assert.match(html, /<details class="ch-more"><summary>Show the numbers<\/summary>/);
  assert.match(html, /<button type="button" class="ch-csv">/);
  assert.match(html, /<p class="sr-only ch-live" aria-live="polite">/);
  assert.match(html, /stroke-dasharray="5 4"/, 'the comparison is dashed');
  assert.strictEqual(plot.n, 4); assert.strictEqual(plot.pick(10000), 3); assert.strictEqual(plot.pick(-50), 0);
  const narrow = C.render('line', spec(), 360).html;
  assert.ok(!narrow.includes('ch-endtag'), 'no names at the ends of the lines on a phone: the key names them');
  assert.match(narrow, /width="360"/, 'drawn at the width it has, so the text keeps its size on a phone');
});

test('the 4th series and later are dashed, so a line is never told apart by color alone', () => {
  const s = { labels: ['a', 'b'], series: [0, 1, 2, 3, 4].map(i => ({ name: 'S' + i, values: [i, i + 1] })) };
  const html = C.render('line', s, 720).html, lines = html.match(/<path class="ch-line[^>]*>/g);
  assert.strictEqual(lines.length, 5);
  assert.deepStrictEqual(lines.map(l => /stroke-dasharray/.test(l)), [false, false, false, true, true]);
  assert.match(lines[0], /--c:var\(--ch-1\)/); assert.match(lines[4], /--c:var\(--ch-5\)/, 'colors follow the series in order, never cycled before the eighth');
});

test('a bar chart: grouped and stacked, negative values below zero, whiskers for intervals', () => {
  const g = C.render('bar', { labels: ['2023', '2024'], series: [{ name: 'In', values: [5, -3], lo: [4, -4], hi: [6, -2] }, { name: 'Out', values: [2, 1] }] }, 600).html;
  assert.strictEqual((g.match(/class="ch-bar"/g) || []).length, 4);
  assert.strictEqual((g.match(/class="ch-whisker"/g) || []).length, 2);
  assert.match(g, /class="ch-axis"/, 'a zero line when a value is below 0');
  const s = C.render('bar', { stacked: true, labels: ['a'], series: [{ name: 'x', values: [3] }, { name: 'y', values: [4] }] }, 600);
  assert.strictEqual((s.html.match(/class="ch-bar"/g) || []).length, 2);
  assert.strictEqual(C.extent([{ values: [3] }, { values: [4] }], true)[1], 7, 'a stack reaches the sum of its parts');
  assert.strictEqual(C.render('bar', { values: true, labels: ['a', 'b'], series: [{ name: 'x', values: [30, 40] }] }, 600).html.match(/class="ch-val"/g).length, 2, 'values at the bars when asked');
});

test('rows and dots: a row per label, long names cut with the full name kept, the stressed row, intervals as lines', () => {
  const long = 'A municipio with a very long name indeed, longer than the room';
  const r = C.render('rows', { labels: ['Adjuntas', long, 'Yauco'], mark: 2, series: [{ name: 'Rate', values: [3, 2, null] }] }, 400).html;
  assert.match(r, new RegExp(`<title>${long}</title>`)); assert.match(r, /…</);
  assert.match(r, /ch-name ch-hotname/);
  assert.strictEqual((r.match(/class="ch-bar"/g) || []).length, 2, 'a blank draws no bar');
  assert.strictEqual((r.match(/class="ch-val"/g) || []).length, 2, 'one series: its values at the bars');
  assert.match(r, /up and down arrow keys/);
  const d = C.render('dots', { labels: ['Men', 'Women'], series: [{ name: 'PR', role: 'pr', values: [10, 12], lo: [8, 9], hi: [12, 15] }, { name: 'US', role: 'ref', values: [11, 11] }] }, 600).html;
  assert.strictEqual((d.match(/class="ch-pt"/g) || []).length, 4); assert.strictEqual((d.match(/class="ch-int"/g) || []).length, 2);
});

test('the table and the CSV rows: every label, intervals in their own columns, blanks as null and as a dash with the reason', () => {
  const s = spec(); s.blank = 'Fewer than 10 deaths';
  assert.deepStrictEqual(C.rowsOf(s), [
    ['Year', 'Puerto Rico', 'Puerto Rico, low', 'Puerto Rico, high', 'United States & DC'],
    ['2019', 10, 8, 12, 20], ['2020', null, null, null, 22], ['2021', 30, 25, 35, 24], ['2022', 40, 35, 45, 26]]);
  assert.strictEqual(C.rowsOf(Object.assign(spec(), { order: 'desc' }))[1][0], '2022', 'latest first when asked');
  const t = C.tableHtml(s);
  assert.match(t, /<span title="Fewer than 10 deaths">—<\/span>/);
  assert.match(t, /<small>interval: 25 to 35<\/small>/);
  assert.match(C.render('line', s, 720).html, /<p class="ch-note">— Fewer than 10 deaths<\/p>/, 'the reason for a blank is written under the table');
  assert.match(C.tipHtml(s, 1), /<strong>Fewer than 10 deaths<\/strong> Puerto Rico/, 'the tooltip says why a value is missing');
  assert.strictEqual(C.sayOf(s, 2), '2021. Puerto Rico: 30 (interval: 25 to 35). United States & DC: 24');
  assert.doesNotMatch(C.render('line', Object.assign(spec(), { table: false }), 720).html, /ch-more/);
});

test('a spec that does not fit is refused with a reason', () => {
  assert.throws(() => C.render('line', { labels: ['a', 'b'], series: [{ name: 'x', values: [1] }] }), /"x" has 1 values for 2 labels/);
  assert.throws(() => C.render('line', {}), /labels and series/);
});

test('a sparkline: a path that breaks at a blank and a dot on the last value', () => {
  const s = C.spark([1, 2, null, 4], { width: 40, height: 10 });
  assert.match(s, /^<svg class="ch-spark" width="40" height="10"[^>]*aria-hidden="true"/);
  assert.strictEqual((s.match(/M/g) || []).length, 2); assert.match(s, /<circle cx="38.5"/);
  assert.strictEqual(C.spark([null]), '');
});

test('the series colors of charts.css: Core.palettes.LINES in the light theme, and all eight again in the dark theme', () => {
  const css = fs.readFileSync(path.join(SITE, 'css', 'charts.css'), 'utf8');
  const block = (sel) => css.slice(css.indexOf(sel), css.indexOf('}', css.indexOf(sel)));
  const vars = (b) => Object.fromEntries([...b.matchAll(/--ch-(\d): (#[0-9A-Fa-f]{6})/g)].map(m => [+m[1], m[2].toUpperCase()]));
  const light = vars(block(':root {')), dark = vars(block('html[data-theme=dark] {'));
  assert.deepStrictEqual(Object.values(light), palettes.LINES.map(c => c.toUpperCase()));
  assert.deepStrictEqual(Object.keys(dark).map(Number), [1, 2, 3, 4, 5, 6, 7, 8]);
});

test('every page that draws a shared chart loads the module, its text helper first, and its styles', () => {
  for (const f of fs.readdirSync(SITE).filter(f => f.endsWith('.html'))) {
    const html = fs.readFileSync(path.join(SITE, f), 'utf8');
    if (!/js\/core\/charts\.js/.test(html)) continue;
    assert.match(html, /css\/charts\.css\?v=\d+/, `${f} loads charts.css`);
    assert.ok(html.indexOf('js/core/text.js') > -1 && html.indexOf('js/core/text.js') < html.indexOf('js/core/charts.js'), `${f} loads core/text.js before core/charts.js`);
  }
});

test('a projection: a shaded area from spec.from with its name, the line dashed after it, lighter bars, an outer band, and "(projected)" in the tooltip and the table', () => {
  const s = { labels: ['2023', '2024', '2025', '2026'], from: 2, interval: '80%', interval2: '90%',
    series: [{ name: 'PR', role: 'pr', values: [1, 2, 3, 4], lo: [null, null, 2.5, 3], hi: [null, null, 3.5, 5], lo2: [null, null, 2, 2], hi2: [null, null, 4, 6] }] };
  const l = C.render('line', s, 600).html;
  assert.match(l, /class="ch-projarea"/);
  assert.match(l, /class="ch-projlab"[^>]*>Projection</);
  assert.strictEqual((l.match(/ch-projline/g) || []).length, 1, 'one dashed piece for the projected values');
  assert.match(l, /class="ch-band ch-band2"/);
  assert.match(l, /2025 \(projected\)/, 'the table marks projected rows');
  assert.match(C.tipHtml(s, 3), /2026 \(projected\)[\s\S]*80%: 3 to 5; 90%: 2 to 6/);
  assert.match(C.tipHtml(s, 1), /<b class="ch-tiph">2024<\/b>/);
  assert.deepStrictEqual(C.rowsOf(s)[0], ['', 'PR', 'PR, low', 'PR, high', 'PR, wider low', 'PR, wider high']);
  assert.strictEqual(C.extent(s.series)[1], 6, 'the outer band is inside the scale');
  const b = C.render('bar', { labels: ['a', 'b', 'c'], from: 1, series: [{ name: 'x', values: [1, 2, 3] }, { name: 'y', values: [1, 2, 3] }] }, 600).html;
  assert.strictEqual((b.match(/class="ch-bar ch-proj"/g) || []).length, 4);
  assert.match(b, /ch-projkey/, 'the key names the projection');
  assert.doesNotMatch(C.render('line', spec(), 600).html, /ch-proj/, 'no projection without spec.from');
});

test('bars thinner than 3 px lose their edge, so many months still show', () => {
  const labels = Array.from({ length: 300 }, (_, k) => String(k));
  const h = C.render('bar', { labels, series: [{ name: 'x', values: labels.map(() => 1) }] }, 600).html;
  assert.strictEqual((h.match(/class="ch-bar ch-thin"/g) || []).length, 300);
});

test('dots: two series in a row sit on lines of their own, so their intervals never hide each other', () => {
  const h = C.render('dots', { labels: ['a'], series: [{ name: 'x', values: [5], lo: [4], hi: [6] }, { name: 'y', values: [5], lo: [4], hi: [6] }] }, 600).html;
  const ys = [...h.matchAll(/class="ch-pt"[^>]*cy="([\d.]+)"/g)].map(m => +m[1]);
  assert.strictEqual(ys.length, 2);
  assert.ok(Math.abs(ys[0] - ys[1]) >= 10);
});

test('stacked rows: the parts of a row end to end from zero, the total at the end, and the tooltip names only the parts a row has', () => {
  const s = { labels: ['North', 'South'], stacked: true, values: true, format: (v) => fmt(v),
    series: [{ name: 'Hotels', values: [30, null] }, { name: 'Bars', values: [10, 25] }] };
  const h = C.render('rows', s, 600).html, bars = [...h.matchAll(/<rect class="ch-bar" [^>]*x="([\d.]+)"[^>]*width="([\d.]+)"/g)].map(m => [+m[1], +m[2]]);
  assert.strictEqual(bars.length, 3);
  assert.ok(Math.abs(bars[0][0] + bars[0][1] - bars[1][0]) < 0.2, 'the second part starts where the first ends');
  assert.ok(Math.abs(bars[0][1] - 3 * bars[1][1]) < 0.5, 'the parts keep their sizes');
  assert.deepStrictEqual([...h.matchAll(/class="ch-val"[^>]*>([^<]+)</g)].map(m => m[1]), ['40', '25']);
  const tip = C.tipHtml(s, 1);
  assert.ok(!/Hotels/.test(tip) && /Bars/.test(tip));
  assert.ok(!/Hotels/.test(C.sayOf(s, 1)));
});

test('rows the page can select (spec.go): each name and part carries its data-go, escaped, and the help says Enter selects', () => {
  const s = { labels: ['A & B', 'C'], stacked: true, series: [{ name: 'x', values: [1, 2] }, { name: 'y', values: [3, null] }],
    go: (k, i) => (k === 0 ? 'r=A & B' : 'r=C') + (i == null ? '' : '&c=' + i), goHelp: 'Press Enter to open its list.' };
  const h = C.render('rows', s, 600).html;
  assert.ok(h.includes('data-go="r=A &amp; B" data-gok="0"'), 'the name of a row carries its own selection');
  assert.ok(h.includes('data-go="r=A &amp; B&amp;c=1"'), 'a part carries the row and its series');
  assert.strictEqual((h.match(/class="ch-bar ch-go"/g) || []).length, 3);
  assert.ok(h.includes('Press Enter to open its list.'));
  assert.ok(!C.render('rows', { labels: ['a'], series: [{ name: 'x', values: [1] }] }, 600).html.includes('data-go'), 'no go, no data-go');
});
