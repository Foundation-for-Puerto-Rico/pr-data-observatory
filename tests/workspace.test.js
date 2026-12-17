// The workspace (docs/workspace.md, docs/workspace-feature-parity.md): the shell every page shares, the map's timeline, the widgets' one rule and the workflows' geometry.
//  - every page loads css/ws.css last and has the eight areas in its rail, in order; the generators of the generated pages write the same;
//  - the map has the timeline's controls, each with a name a screen reader can say, and loads js/ws_map.js after the engine's shell;
//  - the timeline takes its years from the engine and names each layer's real period by the engine's own rule: no year is written in the script;
//  - a figure for part of the island is a sum for a count or a dollar total and the median of the municipal values otherwise, and says which;
//  - a point is inside an outline or not, a hole takes it out, and a point near an edge is found;
//  - the examples of the Workflows page are marked as examples, name the columns and codes they use as the published file has them, and say what the figures mean;
//  - the three workspace pages are registered for Spanish and for the page-weight budget, and read registries, not lists kept by hand.
// Run: node --test tests/workspace.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.join(__dirname, '..'), SITE = path.join(ROOT, 'site');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8').replace(/\r\n/g, '\n');
const pages = fs.readdirSync(SITE).filter(f => f.endsWith('.html')).sort();
const RAIL = ['index.html', 'explore.html', 'data.html', 'workflows.html', 'knowledge.html', 'dictionary.html', 'learn.html', 'about.html'];   // 2026-11-25: Map first, About last; the 3D view is a mode of Map
const ICONS = ['account_tree', 'dark_mode', 'explore', 'grid_view', 'info', 'light_mode'];

/** A browser script run in a bare context: enough of a page for the script to define itself without starting. */
function load(file, extra = {}) {
  const el = () => ({ innerHTML: '', textContent: '', hidden: false, style: {}, dataset: {}, classList: { add() {}, remove() {}, toggle() {}, contains: () => false }, setAttribute() {}, getAttribute: () => null, addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] });
  const window = { addEventListener() {}, matchMedia: () => ({ matches: false }), innerWidth: 1440, innerHeight: 900 };
  const ctx = { window, document: { readyState: 'loading', addEventListener() {}, getElementById: () => null, body: el(), documentElement: el() }, localStorage: { getItem: () => null, setItem() {} },
    T: (s, v) => (v ? s.replace(/\{(\w+)\}/g, (m, k) => (k in v ? v[k] : m)) : s), Tn: (n, one, other, v) => (n === 1 ? one : other).replace(/\{(\w+)\}/g, (m, k) => (k === 'n' ? n : v && k in v ? v[k] : m)),
    esc: (s) => String(s), norm: (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim(), fmt: (n) => String(n), setTimeout, clearTimeout, console, ...extra };
  Object.assign(window, extra.windowProps || {});
  vm.createContext(ctx); vm.runInContext(read(file), ctx, { filename: file });
  return ctx;
}

test('every page loads the workspace stylesheet last and has the eight areas in its rail', () => {
  assert.ok(pages.length >= 28, 'the 25 pages and the three workspace pages');
  for (const p of pages) {
    const html = read('site/' + p);
    const css = [...html.matchAll(/<link rel="stylesheet" href="(css\/[^"?]+)/g)].map(m => m[1]);
    assert.strictEqual(css[css.length - 1], 'css/ws.css', `${p}: css/ws.css comes after the page's own stylesheets, so its tokens and overrides win`);
    assert.strictEqual(css.filter(c => c === 'css/ws.css').length, 1, p);
    const nav = /<nav class="views"[^>]*>([\s\S]*?)<\/nav>/.exec(html);
    assert.ok(nav, p);
    const hrefs = [...nav[1].matchAll(/<a class="btn" href="([a-z0-9\-]+\.html)[^"]*"/g)].map(m => m[1]);
    assert.deepStrictEqual(hrefs, RAIL, `${p}: the rail's areas, in order`);
    const cur = [...nav[1].matchAll(/href="([a-z0-9\-]+\.html)[^"]*" aria-current="page"/g)].map(m => m[1]);
    if (RAIL.includes(p)) assert.deepStrictEqual(cur, [p], `${p} marks itself in the rail`);
    if (p === '3d.html') assert.deepStrictEqual(cur, ['index.html'], 'the 3D view is a mode of Map');
    for (const names of html.matchAll(/icon_names=([a-z0-9_,]+)/g)) for (const i of ICONS) assert.ok(names[1].split(',').includes(i), `${p}: the icon font holds ${i} (the rail and the light/dark switch)`);
    assert.match(html, /<script src="js\/i18n\.js\?v=\d+" data-page="\w+"><\/script>/, `${p}: i18n.js sets the theme before the first paint`);
  }
});

test('the generators of the generated pages write the same header', () => {
  const dir = path.join(ROOT, 'docs', 'analysis'), gens = fs.readdirSync(dir).map(d => path.join('docs', 'analysis', d, 'make_page.py')).filter(f => fs.existsSync(path.join(ROOT, f)));
  assert.ok(gens.length >= 14);
  for (const g of gens) {
    const s = read(g);
    if (!s.includes('<nav class="views"')) continue;
    for (const h of ['explore.html', 'data.html', 'workflows.html', 'about.html']) assert.strictEqual(s.split(`<a class="btn" href="${h}"`).length - 1, 1, `${g}: one ${h} link`);
    assert.ok(s.indexOf('href="explore.html"') < s.indexOf('href="data.html"') && s.indexOf('href="data.html"') < s.indexOf('href="workflows.html"') && s.indexOf('href="workflows.html"') < s.indexOf('href="about.html"'), g);
    assert.ok(!/<a class="btn" href="3d\.html/.test(s), `${g}: no 3D link in the rail`);
    assert.match(s, /<link rel="stylesheet" href="css\/ws\.css\?v=\d+">/, `${g}: css/ws.css`);
    for (const i of ICONS) assert.ok(s.includes(i), `${g}: the icon ${i}`);
  }
});

test('the theme is set before the first paint, kept in the browser, and told to the page', () => {
  const s = read('site/js/i18n.js');
  assert.match(s, /doc\.documentElement\.dataset\.theme = theme\(\);/, 'init() sets html[data-theme], and init() runs from the script in <head>');
  assert.match(s, /getItem\('twin\.theme'\) === 'light' \? 'light' : 'dark'/, 'the saved choice, else dark');
  assert.match(s, /new Event\('themechange'\)/);
  const css = read('site/css/ws.css');
  assert.match(css, /html\[data-theme=dark\] \{[^}]*--color-surface: var\(--ws-surface\)/, "the dark theme replaces twin.css's tokens");
  assert.doesNotMatch(css, /backdrop-filter/, 'no frosted glass (FPR brand, as tests/test_overlays.py asks of twin.css)');
  assert.doesNotMatch(css, /--ramp-|--flood-|--cat-|--protected/, "the data's own colors are never themed: a legend must keep matching its map");
});

test('the map has the timeline, named for a screen reader, and loads the workspace after the engine shell', () => {
  const html = read('site/index.html');
  assert.match(html, /<body class="ws-map">/);
  assert.match(html, /<input type="range" id="wtRange" min="0" max="0" step="1" value="0" aria-label="[^"]+" aria-describedby="wtLayers" disabled>/, 'a native range: arrow keys, Home and End, touch; disabled until the engine gives its years');
  for (const [id, attr] of [['wtPrev', 'aria-label'], ['wtNext', 'aria-label'], ['wtPlay', 'aria-label'], ['wtLatest', 'title'], ['wtSpeed', 'aria-label'], ['wsUndo', 'aria-label'], ['wsRedo', 'aria-label'], ['wsGrip', 'aria-label'], ['wsRightHide', 'aria-label']])
    assert.match(html, new RegExp(`id="${id}"[^>]*\\s${attr}="[^"]+"|\\s${attr}="[^"]+"[^>]*id="${id}"`), `${id} has a name`);
  assert.match(html, /id="wtLabel" aria-live="polite"/, 'the chosen period is announced');
  assert.match(html, /role="separator" aria-orientation="horizontal"[^>]*tabindex="0"/, 'the workbench grip can be reached and moved with the keyboard');
  const scripts = [...html.matchAll(/<script src="(js\/[^"?]+)/g)].map(m => m[1]);
  assert.ok(scripts.indexOf('js/ws_map.js') > scripts.indexOf('js/econ_shell.js') && scripts.indexOf('js/ws_map.js') > scripts.indexOf('js/app.js'), 'ws_map.js after app.js and econ_shell.js');
  assert.match(read('site/css/ws.css'), /body\.ws-map #alDock \.ec-year:not\(\.ec-base\), body\.ws-map #alDock #ecRange \{ display: none; \}/, 'the old year menu is hidden, not removed: the engine and the captures still read it');
});

test('the timeline takes its years from the engine: none is written in the script', () => {
  const s = read('site/js/ws_map.js').replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/[^\n]*/g, '');
  assert.doesNotMatch(s, /\b(?:19\d\d|20[1-9]\d)\b/, 'no year is written in the code: the bounds, the ticks and the labels all come from the data');
  assert.match(s, /years = tlYears\(\)/, 'the steps are the years of the datasets on the map, never before the first of ECON.api.years()');
  assert.match(s, /a\.setYear\(y\)/, 'a move sets the engine\'s own year (ey= in the address)');
  assert.match(s, /TL\.raf = requestAnimationFrame/, 'rapid moves are applied once per frame; the last one wins');
  assert.match(s, /Math\.max\(reduced\(\) \? 2000 : 0/, 'reduced motion: never faster than one step in two seconds');
});

test('each layer names the period it really shows, by the engine rule', () => {
  const time = require(path.join(SITE, 'js', 'core', 'time.js'));
  const V = { acs: { ys: [2014, 2019, 2024], time: { type: 'window', windowYears: 5 } }, jobs: { ys: [2014, 2015, 2016, 2025], time: { type: 'period' } }, flood: { ys: [2026], time: { type: 'snapshot' } }, late: { ys: [2020, 2021], time: { type: 'period' } } };
  let year = 2026;
  const ECON = { api: { meta: (k) => V[k], state: () => ({ year, layers: [] }), years: () => [2014, 2015, 2016, 2019, 2020, 2021, 2024, 2025, 2026], places: () => [] } };
  const ctx = load('site/js/ws_map.js', { windowProps: { ECON, Core: { time } }, ECON, Core: { time } });
  const P = ctx.window.Workspace.period;
  assert.deepStrictEqual({ ...P('acs') }, { text: 'no data for 2026, not drawn', kind: 'none' }, 'a 2020–2024 survey estimate is never called a 2026 observation: at 2026 it is not drawn');
  assert.deepStrictEqual({ ...P('flood') }, { text: 'snapshot 2026', kind: 'fixed' });
  year = 2019; assert.deepStrictEqual({ ...P('acs') }, { text: '2015–2019', kind: 'exact' });
  assert.deepStrictEqual({ ...P('jobs') }, { text: 'no data for 2019, not drawn', kind: 'none' }, 'no value is made up or carried over for 2017 to 2019');
  assert.deepStrictEqual({ ...P('flood') }, { text: 'no data for 2019, not drawn', kind: 'none' }, 'a one-year dataset is drawn at its year only');
  assert.deepStrictEqual({ ...P('late') }, { text: 'no data for 2019, not drawn', kind: 'none' }, 'a dataset that starts later is not drawn before its first year');
  year = null; assert.deepStrictEqual({ ...P('jobs') }, { text: '2025', kind: 'exact' }, 'Latest: each dataset shows its own last period');
});

test('a figure for part of the island says what it is', () => {
  const time = require(path.join(SITE, 'js', 'core', 'time.js'));
  const V = { people: { type: 'count', ys: [2020] }, rate: { type: 'rate', ys: [2020] } };
  const ECON = { api: { meta: (k) => V[k], state: () => ({ year: null, layers: [] }), years: () => [2020], places: () => [] } };
  const A = load('site/js/ws_map.js', { windowProps: { ECON, Core: { time } }, ECON, Core: { time } }).window.Workspace._test.aggregate;
  const d = { v: [10, 20, null, 40, 100] };
  assert.deepStrictEqual({ ...A({ key: 'people', norm: 'value' }, d, [0, 1, 2, 3]) }, { v: 70, how: 'Sum of 3 municipios' }, 'a count as published is added up; a missing value is not a zero and is not counted');
  assert.deepStrictEqual({ ...A({ key: 'rate', norm: 'value' }, d, [0, 1, 3, 4]) }, { v: 30, how: 'Median of the values of 4 municipios' }, 'a rate is never averaged or pooled without its denominators');
  assert.deepStrictEqual({ ...A({ key: 'people', norm: 'per1000' }, d, [0, 1]) }, { v: 15, how: 'Median of the values of 2 municipios' }, 'a count shown per resident is a rate');
  assert.deepStrictEqual({ ...A({ key: 'rate', norm: 'value' }, d, [2]) }, { v: null, how: 'No value' });
});

test('a point is inside an outline, outside it, in a hole or near its edge', () => {
  const W = load('site/js/ws_flows.js').window.Workflows._test;
  const sq = [[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]], [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]];   // a square with a square hole
  const ix = W.index([{ type: 'Feature', properties: { name: 'A' }, geometry: { type: 'Polygon', coordinates: sq } }, { type: 'Feature', properties: { name: 'B' }, geometry: { type: 'MultiPolygon', coordinates: [[[[20, 20], [21, 20], [21, 21], [20, 21], [20, 20]]]] } }, { type: 'Feature', properties: {}, geometry: null }]);
  assert.strictEqual(ix.length, 2, 'a feature with no shape is skipped');
  assert.strictEqual(W.hit(ix, 1, 1).p.name, 'A');
  assert.strictEqual(W.hit(ix, 5, 5), null, 'a hole takes the point out');
  assert.strictEqual(W.hit(ix, 20.5, 20.5).p.name, 'B');
  assert.strictEqual(W.hit(ix, 11, 1), null);
  const real = W.index([{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [[[-66.10, 18.40], [-66.09, 18.40], [-66.09, 18.41], [-66.10, 18.41], [-66.10, 18.40]]] } }]);
  assert.ok(W.edge(real, -66.09998, 18.405, 5) <= 5, 'about 2 m inside the west edge: close enough to fall on either side');
  assert.strictEqual(W.edge(real, -66.095, 18.405, 5), Infinity, 'the middle of the area is far from any edge');
});

test('the examples open marked as examples, run on the named columns and say what the figures mean', async () => {
  const body = { innerHTML: '', addEventListener() {} }, sq = (x) => ({ type: 'Polygon', coordinates: [[[x, 0], [x + 1, 0], [x + 1, 1], [x, 1], [x, 0]]] });
  // five bridges in two square municipios: three in poor condition (two in the first), one good, one tunnel
  const bridges = { notes: { adt_years: [2000, 2023] }, features: [['P', 100, .5], ['P', 50, .6], ['G', 900, .4], ['P', 7, 1.5], ['T', 1, 1.6]].map(([c, a, x], i) => ({ type: 'Feature', properties: { name: 'B' + i, c, a, y: 1960 + i }, geometry: { type: 'Point', coordinates: [x, .5] } })) };
  const ctx = load('site/js/ws_flows.js', { document: { readyState: 'loading', addEventListener() {}, getElementById: (id) => (id === 'wfBody' ? body : null) }, fetchJson: async (f) => { assert.strictEqual(f, 'data/bridges.geojson'); return bridges; }, btoa, atob, escape, unescape, location: { search: '', hash: '', href: 'https://example.test/workflows.html', pathname: '/workflows.html' } });   // the link to the map carries the workflow as a token
  const W = ctx.window.Workflows, S = W.state, X = W._test;
  S.sources = [{ file: 'public_schools.geojson', title: 'Public schools' }];
  assert.deepStrictEqual([...X.EXAMPLES().map(x => x.id)], ['schools'], 'an example is offered only when the registry holds its file');
  S.sources.push({ file: 'bridges.geojson', title: 'Bridges and tunnels' });
  assert.deepStrictEqual([...X.EXAMPLES().map(x => x.id)], ['bridges', 'schools'], 'the transportation example comes first');
  S.muni = X.index([{ type: 'Feature', properties: { GEOID: '72001', municipality: 'Adjuntas' }, geometry: sq(0) }, { type: 'Feature', properties: { GEOID: '72003', municipality: 'Aguada' }, geometry: sq(1) }]);

  bridges.features.push({ type: 'Feature', properties: { name: 'B5', c: 'F', a: 3, y: 1990, geoid: '72003' }, geometry: { type: 'Point', coordinates: [9, 9] } });   // over water, outside both outlines: the file says its municipio
  assert.strictEqual(W.example('no-such-example'), false);
  assert.strictEqual(W.example('bridges'), true); await W.run();
  assert.strictEqual(S.W.example, 'bridges'); assert.strictEqual(S.results.length, 4, 'the four steps ran');
  assert.strictEqual(S.results[1].rows.length, 3, 'the bridges in poor condition are kept; the good one and the tunnel leave the list');
  assert.strictEqual(S.results[0].rows[5].g, '72003', 'a place takes the municipio its source gives it; one without takes the municipio its point falls in');
  const t = S.results[2].table;
  assert.deepStrictEqual([t.by['72001'].n, t.by['72001'].sum, t.by['72003'].n, t.by['72003'].sum], [2, 150, 1, 7]);
  assert.deepStrictEqual([t.label, t.csv], ['Daily traffic, vehicles a day', 'daily_traffic_vehicles_a_day'], 'the table and the download name the column in words');
  assert.strictEqual(S.notes.length, 2, 'what "poor" means, and what adding up daily traffic counts');
  assert.match(S.notes[0], /does not mean unsafe/); assert.match(S.notes[1], /counted twice\. The counts were taken in different years, from 2000 to 2023\./, "the years come from the file's own notes");
  const html = body.innerHTML;
  assert.strictEqual(html.split('<span class="ws-tag">Example</span>').length - 1, 3, 'the tag: on the two cards of the list and beside the name of the open example');
  assert.doesNotMatch(html, /\(example\)/, 'no example looks like a button that creates something');
  for (const s of ['<h2>Examples</h2>', 'Transportation', 'Condition (c)', '<option value="P" selected>Poor (P)</option>', 'Keeps the places whose column matches the value.', 'the example stays as it is']) assert.ok(html.includes(s), s);
  const sum = /<select data-wf="sum"[^>]*>(.*?)<\/select>/s.exec(html)[1];
  assert.ok(sum.includes('<option value="a" selected>Daily traffic, vehicles a day (a)</option>') && !sum.includes('value="y"'), 'only a column whose values can be added up is offered: never the year built');
  assert.ok(html.includes(S.notes[0]) && html.includes('It counts the places left on the list'), 'the note under the result is about this result, not about flood zones');
  assert.match(read('site/js/ws_flows.js'), /\/\^#example=\(\[a-z\]\+\)\$\//, 'workflows.html#example=<id> opens an example');

  // against the published files: every column and code an example or NAMES uses is in the file, and no code of a named column is left without a name
  for (const x of X.EXAMPLES()) {
    const fs_ = JSON.parse(read('site/data/' + x.file)).features, N = X.NAMES()[x.file] || {};
    assert.strictEqual(x.steps[0].op, 'source'); assert.strictEqual(x.steps[0].ref, x.file); assert.strictEqual(x.steps[x.steps.length - 1].op, 'output');
    for (const st of x.steps) {
      if (st.op === 'filter') { assert.ok(fs_.some(f => String(f.properties[st.field]) === st.value), `${x.id}: the file has rows where ${st.field} is ${st.value}`); if (N[st.field]) assert.ok(N[st.field][1][st.value], `${x.id}: ${st.value} has a name`); }
      if (st.op === 'group' && st.sum) { assert.ok(fs_.some(f => typeof f.properties[st.sum] === 'number') && fs_.every(f => f.properties[st.sum] == null || typeof f.properties[st.sum] === 'number'), `${x.id}: ${st.sum} is a number, or blank, in every row`); if (Object.keys(N).length) assert.ok(N[st.sum][2], `${x.id}: ${st.sum} can be added up`); }
    }
    for (const [c, [, codes]] of Object.entries(N)) {
      assert.ok(fs_.some(f => c in f.properties), `${x.file}: the column ${c} exists`);
      if (codes) for (const v of new Set(fs_.map(f => f.properties[c]).filter(v => v != null))) assert.ok(codes[v], `${x.file}: the code ${v} of ${c} has a name`);
    }
  }
  assert.ok(JSON.parse(read('dictionary_src/routes.json')).routes.workflows.on_use.includes('bridges.geojson'), 'routes.json: the Workflows page loads the bridges on use');
});

test('the workspace pages read registries and are registered for Spanish and for the budget', () => {
  const routes = JSON.parse(read('dictionary_src/routes.json')).routes, i18n = JSON.parse(read('i18n_src/pages.json')).pages;
  for (const [name, page, script, files] of [['explore', 'explore.html', 'ws_explore.js', ['data/catalog.json', 'data/catalog_views.json']], ['data', 'data.html', 'ws_data.js', ['data/catalog.json', 'data/catalog_index.json']], ['workflows', 'workflows.html', 'ws_flows.js', ['data/registry.json', 'data/municipios.geojson']]]) {
    assert.strictEqual(routes[name].page, page); assert.strictEqual(i18n[name].file, page);
    assert.ok(i18n[name].scripts.includes(script), `${name}: i18n.py reads the strings of ${script}`);
    assert.ok(i18n[name].modules.glossary, `${name}: the glossary module`);
    const js = read('site/js/' + script);
    for (const f of files) { assert.ok(js.includes(`'${f}'`), `${script} reads ${f}`); assert.ok(routes[name].first.includes(f.replace('data/', '')), `routes.json: ${name} loads ${f} first`); }
    assert.match(read('site/' + page), new RegExp(`<script src="js/${script.replace('.', '\\.')}\\?v=\\d+"></script>`));
  }
  assert.ok(i18n.map.scripts.includes('ws_map.js') && i18n.map.scopes.includes('workspace'));
  assert.match(read('site/js/ws_flows.js'), /\/\\bpoints\\b\/i\.test\(f\.title/, "the sources are the registry's files of points, not a list");
  assert.doesNotMatch(read('site/js/ws_data.js'), /site\/workspace|\.\.\/data\//, 'no path into the prototype');
});

test('the Spanish of the workspace keeps every placeholder', () => {
  for (const f of ['workspace.json', 'workspace_pages.json']) {
    const d = JSON.parse(read('i18n_src/es/' + f));
    for (const [k, v] of Object.entries(d)) { if (k.startsWith('_')) continue;
      const want = (k.match(/\{\w+\}/g) || []).sort().join();
      for (const s of [].concat(v)) assert.strictEqual((s.match(/\{\w+\}/g) || []).sort().join(), want, `${f}: ${k}`);
    }
  }
});

test('2026-11-25: Insights, the 2D / 3D switch, About and the terms', () => {
  const map = read('site/index.html'), d3 = read('site/3d.html'), about = read('site/about.html'), terms = read('site/terms.html');
  assert.match(map, /<aside class="ws-right" id="wsRight" aria-label="Insights">/); assert.doesNotMatch(map, /[Ww]idgets/, 'the map page says Insights');
  assert.doesNotMatch(read('site/js/ws_map.js'), /T\('[^']*[Ww]idget/, 'no text shown to people says widget');
  assert.match(map, /id="wsMode" role="group" aria-label="Map view"><button type="button" id="wsMode2d" aria-pressed="true"[^>]*>2D<\/button><a id="wsMode3d" href="3d\.html"/, 'the switch on the 2D map');
  assert.match(d3, /<script src="js\/ws_mode3d\.js\?v=\d+"><\/script>/, 'the switch on the 3D view');
  assert.match(read('site/js/ws_mode3d.js'), /They are kept and come back in 2D/);
  assert.doesNotMatch(map, /id="t-about"|id="tab-about"/, 'About is a page, not a tab of the map');
  for (const id of ['initiative', 'how', 'terms']) assert.match(about, new RegExp(`<section class="ws-sec[^"]*" id="${id}"`), id);
  assert.match(about, /By using the PR Data Observatory, you agree to its <a href="terms\.html">Terms &amp; Conditions<\/a>\./);
  assert.match(terms, /Draft for FPR\/legal review/); assert.match(terms, /<meta name="robots" content="noindex, nofollow">/);
  for (const bad of [/arbitrat/i, /indemnif/i, /governing law/i, /\bcookies?\b/i]) assert.doesNotMatch(terms.replace(/<nav[\s\S]*?<\/nav>/, ''), bad, String(bad));
  for (const page of [map, about, terms]) assert.doesNotMatch(page, /log ?in|sign ?in/i, 'no login in this release');
  assert.match(read('site/explore.html'), /<title>Map Gallery · PR Data Observatory<\/title>[\s\S]*<h1>Map Gallery<\/h1>/);
});

test('the timeline offers only the years the datasets on the map hold', () => {
  const s = read('site/js/ws_map.js');
  assert.match(s, /years = tlYears\(\); ready = years\.length > 0; TL\.sig = tlSig\(\);/, 'the years come from the visible layers, not from every year of the engine');
  assert.doesNotMatch(s, /years = a\.years\(\)/, 'no year is offered that no dataset on the map has');
  assert.match(s, /r\.disabled = !many;/, 'one year: the slider does not move');
  assert.match(s, /T\('\{year\} only', \{ year: y \}\)/, 'and the label says so');
  assert.match(s, /if \(ready && \(y == null \? want != null : !tlShared\(\)\.includes\(y\)\)\) a\.setYear\(want\);/, 'a year the datasets do not all hold (one removed, hidden or added) is replaced by "Latest"');
  assert.match(read('site/js/core/engine.js'), /if \(E\.strictYears && E\.year != null && r\.y !== E\.year\) r = \{ y: null, exact: false, off: true \};/, 'a layer is drawn only at a year its dataset holds');
  assert.match(read('site/js/economy.js'), /E\.strictYears = true;/, 'on the 2D map');
  assert.match(s, /const sh = tlShared\(\); return sh\.length \? sh\[sh\.length - 1\] : null;/, 'new datasets: the map goes to the latest year they share, or with none to the latest of each');
});

// 2026-12-10, after decision 132, step 2: "Bridges and drinking water" never showed both datasets. Bridges end in 2025 and the water violations are a 2026
// snapshot; on the 2D map a dataset is drawn only at a year it holds, and "Latest" went to the last year of the timeline when the datasets shared none, so
// only the water was drawn. Now "Latest" is the latest year they share or, with none, each dataset's own last year, with the label "Latest of each" (never
// one year) and each layer's own year beside the slider (docs/workspace.md, docs/engine.md).
test('datasets that share no year: "Latest" draws each at its own last year and the label says so', () => {
  const time = require(path.join(SITE, 'js', 'core', 'time.js'));
  const series = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
  const V = { bridges: { ys: series(2016, 2025), time: { type: 'period' } }, water: { ys: [2026], time: { type: 'snapshot' }, static: true }, farms: { ys: [2007, 2012, 2022], time: { type: 'period' } },
    pov: { ys: series(2010, 2024), time: { type: 'window', windowYears: 5 } }, jobs: { ys: series(2014, 2025), time: { type: 'period' } }, slides: { ys: [2017], time: { type: 'snapshot' }, static: true }, susc: { ys: [2020], time: { type: 'snapshot' }, static: true } };
  let year = null, layers = [];
  const ECON = { api: { meta: (k) => V[k], state: () => ({ year, layers }), places: () => [] } };
  const ctx = load('site/js/ws_map.js', { windowProps: { ECON, Core: { time } }, ECON, Core: { time } });
  const W = ctx.window.Workspace, on = (...keys) => { layers = keys.map(key => ({ key, visible: true })); };
  on('bridges', 'water');
  assert.strictEqual(W.timeline.latest(), null, 'no shared year: Latest is each dataset at its own last year, not the last year of the timeline');
  assert.deepStrictEqual({ ...W.timeline.label() }, { text: 'Latest of each', aria: 'Latest of each dataset: 2025, 2026', each: true }, 'the label names no single year');
  assert.deepStrictEqual([{ ...W.period('bridges') }, { ...W.period('water') }], [{ text: '2025', kind: 'exact' }, { text: 'snapshot 2026', kind: 'fixed' }], 'each layer names its own year');
  year = 2026; assert.deepStrictEqual({ ...W.period('bridges') }, { text: 'no data for 2026, not drawn', kind: 'none' }, 'a chosen year still draws only the datasets that hold it');
  assert.deepStrictEqual({ ...W.timeline.label() }, { text: '2026', aria: '2026', each: false });
  year = 2020; assert.deepStrictEqual({ ...W.period('water') }, { text: 'no data for 2020, not drawn', kind: 'none' }, 'a snapshot is drawn at its own year only (or at Latest)');
  year = null; on('slides', 'susc');
  assert.strictEqual(W.timeline.latest(), null, 'two snapshots of different dates (the landslides view): both drawn at Latest');
  assert.strictEqual(W.timeline.label().text, 'Latest of each');
  on('farms', 'pov');
  assert.strictEqual(W.timeline.latest(), 2022, 'a shared year is still the one year for all (the 2022 farm census beside a survey to 2024)');
  on('jobs', 'bridges');
  assert.strictEqual(W.timeline.latest(), null, 'the same last year: Latest');
  assert.deepStrictEqual({ ...W.timeline.label() }, { text: 'Latest (2025)', aria: 'Latest available, 2025', each: false });
  on('water');
  assert.deepStrictEqual({ ...W.timeline.label() }, { text: '2026 only', aria: '2026 only: the data on the map has one year', each: false });
  const s = read('site/js/ws_map.js');
  assert.match(s, /lab\.each \? `<span class="wt-hint">\$\{html\(T\('Each dataset shows its own last year\. At a year you choose, only the datasets with data for it are drawn\.'\)\)\}/, 'and a hint beside the layers says why');
});

/** The datasets of the map, as the map loads them (core/datasets.js), with the 2D map's rule. */
async function mapEngine() {
  const core = (n) => require(path.join(SITE, 'js', 'core', n + '.js'));
  const engine = core('engine'), datasets = core('datasets'); core('adapters');
  const E = engine.create(); E.strictYears = true;
  const data = (f) => JSON.parse(fs.readFileSync(path.join(SITE, 'data', f), 'utf8'));
  await datasets.load(E, (p) => Promise.resolve(data(p.replace(/^data\//, ''))), data('municipalities.json'), 2026);
  let year = null, layers = [];
  const ECON = { api: { meta: (k) => E.V[k] || null, state: () => ({ year, layers }), places: () => [] } };
  const time = core('time'), ctx = load('site/js/ws_map.js', { windowProps: { ECON, Core: { time } }, ECON, Core: { time } });
  const TLm = ctx.window.Workspace.timeline;
  /** A map of these datasets opened from an empty one, as a view, the chat or a link puts them on: the year it goes to (tlBuild), what each layer shows there, the label. */
  const open = (shows) => {
    layers = shows.map(([key]) => ({ key, visible: true })); year = null;
    year = TLm.latest(); E.year = year;
    const Ls = [], stack = [];
    shows.forEach(([key, mode, o = {}], i) => { const L = E.makeLayer(key, mode, o, stack); if (L && !L.error) { L.id = 'l' + i; Ls.push(L); stack.push(L); } });
    return { year, layers: Ls, ev: E.evaluate(Ls), label: TLm.label() };
  };
  return { E, open, time, data };
}
/** Every layer has values at the map's year, and a label that names one year is the year of every layer. */
function drawnWhole(E, time, name, o) {
  const bad = []; if (!o.layers.length) return bad;   // a view of map layers only (fire and police stations): no dataset, no year
  for (const L of o.layers) if (!o.ev[L.id].a) bad.push(`${name}: ${L.key} not drawn at ${o.year ?? 'Latest'}`);
  const one = /^(\d{4})$|^Latest \((\d{4})\)$|^(\d{4}) only$/.exec(o.label.text);
  if (one) { const y = +(one[1] || one[2] || one[3]); for (const L of o.layers) if (o.ev[L.id].y !== y) bad.push(`${name}: the label says ${y}, ${L.key} shows ${o.ev[L.id].y}`); }
  else if (o.label.text !== 'Latest of each' || o.year != null) bad.push(`${name}: label ${o.label.text} at ${o.year}`);
  return bad;
}

test('every Map Gallery view, Analysis tab view and chat pairing is drawn whole at its opening year', async () => {
  const { E, open, time, data } = await mapEngine(), bad = [], each = [];
  const views = Object.entries(data('catalog_views.json').presets).flatMap(([dom, vs]) => vs.map(v => [`${dom}.${v.id}`, v.show]));
  const P = /const P = (\[\[T\('Jobs and pay'\).*?\]\]\]);/.exec(read('site/js/economy.js'));
  assert.ok(P, 'the Analysis tab views are read');
  const analysis = [...P[1].matchAll(/\[T\('([^']+)'\), \[(.*?)\]\]/g)].map(m => [`analysis.${m[1]}`, [...m[2].matchAll(/\['(\w+)', '(fill|symbol)'/g)].map(x => [x[1], x[2]])]);
  assert.strictEqual(analysis.length, 7, 'the seven views of the Analysis tab');
  // the chat's answers in tests/ask_dev.json that put datasets sharing no year on the map (each a snapshot beside a series, or two snapshots), found on 2026-12-10
  const chat = [['salud y pobreza', [['poverty_pct', 'fill'], ['hc_sites', 'fill']]], ['envejecientes y hospitales', [['age65_pct', 'fill'], ['cms_hospitals', 'fill']]],
    ['derrumbes y carreteras', [['street_intersection_density', 'fill'], ['landslides_maria', 'fill']]], ['poverty and flood risk', [['poverty_pct', 'fill'], ['nri_eal_inland_flood', 'fill']]],
    ['home values vs flood risk', [['median_home_value', 'fill'], ['nri_eal_inland_flood', 'fill']]], ['escuelas y bibliotecas en Arecibo', [['sch_open', 'fill'], ['libraries', 'fill']]],
    ['bridges and drinking water', [['bridges', 'fill'], ['water_health_vio', 'fill']]]].map(([q, s]) => ['chat: ' + q, s]);
  for (const [name, show] of [...views, ...analysis, ...chat]) {
    const known = show.filter(([k]) => E.V[k]); if (known.length < show.length) bad.push(`${name}: a dataset the engine does not have`);
    const o = open(known); bad.push(...drawnWhole(E, time, name, o)); if (o.label.each) each.push(name);
  }
  assert.deepStrictEqual(bad, []);
  assert.ok(each.includes('infrastructure.water') && each.includes('hazards.landslides') && each.includes('chat: poverty and flood risk'), `the views that open at "Latest of each": ${each.join(', ')}`);
  // Bridges and drinking water is the two-dataset grid at its opening: bridges 2025, water violations 2026, both cut in thirds
  const w = open(views.find(([n]) => n === 'infrastructure.water')[1]), fills = w.layers.filter(L => L.mode === 'fill');
  assert.deepStrictEqual(fills.map(L => [L.key, w.ev[L.id].y]), [['bridges_poor_pct', 2025], ['water_health_vio', 2026]]);
  const colors = new Set(E.fillColors(fills, w.ev)); colors.delete(require(path.join(SITE, 'js', 'core', 'palettes.js')).NOVAL);
  assert.ok(colors.size >= 6, `the grid uses ${colors.size} of its 9 colors`);
});

test('any two datasets of the map are both drawn when the map opens, and the label says their years', async () => {
  const { E, open, time } = await mapEngine(), keys = Object.keys(E.V).filter(k => E.V[k].ys && E.V[k].ys.length), bad = [];
  const calc = E.calc; E.calc = () => [];   // the rule is about the years: E.evaluate is asked which year each layer shows, the values are not needed
  let n = 0, each = 0;
  try {
    for (let i = 0; i < keys.length; i++) for (let j = i + 1; j < keys.length; j++) {
      const o = open([[keys[i], 'fill'], [keys[j], 'fill']]); n++; if (o.label.each) each++;
      if (bad.length < 10) bad.push(...drawnWhole(E, time, `${keys[i]} + ${keys[j]}`, o));
    }
  } finally { E.calc = calc; }
  assert.deepStrictEqual(bad, []);
  assert.ok(keys.length > 500 && n === keys.length * (keys.length - 1) / 2, `${n} pairs of ${keys.length} datasets`);
  assert.ok(each > 50000, `${each} pairs share no year and open at "Latest of each"`);
});

test('the Data page subtitle is one sentence, and each of its three terms has a glossary entry in both languages', () => {
  const html = read('site/data.html'), css = read('site/css/twin.css');
  const sub = /<div class="brand"><b>Data<\/b><span data-t="html">(.*?)<\/span><\/div>/.exec(html);
  assert.ok(sub, 'the subtitle is translated as one unit (data-t="html"), so its marked words keep their place in the Spanish sentence');
  const ids = [...sub[1].matchAll(/<span data-gloss="([\w-]+)">/g)].map(m => m[1]);
  assert.deepStrictEqual(ids, ['dataset', 'layer', 'place']);
  const gl = JSON.parse(read('dictionary_src/glossary.json'));
  for (const id of ids) { const g = gl.find(x => x.id === id); assert.ok(g && g.plain && g.plain_es && g.source && g.source.url, `${id} has a sourced definition in English and Spanish`); }
  const es = JSON.parse(read('i18n_src/es/workspace_pages.json'))[sub[1]];
  assert.ok(es, 'the subtitle has its Spanish');
  assert.deepStrictEqual([...es.matchAll(/<span data-gloss="([\w-]+)">/g)].map(m => m[1]), ids, 'the Spanish marks the same three terms');
  assert.doesNotMatch(html.replace(/<nav[\s\S]*?<\/nav>/, '') + read('site/js/ws_data.js'), /sets? of places/, 'the page calls them places');
  // ws.css and twin.css style the subtitle as ".topbar .brand span" (a block, cut with an ellipsis): a marked word is a span inside it and must stay in the line
  assert.match(css, /\.topbar \.brand span span \{[^}]*display: inline !important;/, 'a glossary word in a top bar subtitle is not put on a line of its own');
});
