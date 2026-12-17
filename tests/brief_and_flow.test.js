// Two ways to take a result out of a page (14 December 2026):
//  - the comparison brief (site/js/compare_brief.js, core/compare.js brief()): the table of a comparison as a page to print or send, with nothing the table
//    does not hold: no score, no "better", a missing value named and never a zero;
//  - a workflow's result on the map (site/js/ws_flows.js, site/js/flow_map.js): the link holds the steps, the opening browser counts again.
// Run: node --test tests/brief_and_flow.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

globalThis.fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const root = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(root, f), 'utf8').replace(/\r\n/g, '\n');
const core = (n) => require(path.join(root, 'site', 'js', 'core', n + '.js'));
const readData = (f) => JSON.parse(fs.readFileSync(path.join(root, 'site', 'data', f), 'utf8'));
const CP = core('compare'), D = core('datasets'), EN = core('engine');

// ── The brief ──
const cell = (v, text) => (v == null ? { status: 'missing', value: null, text: text || 'Not reported' } : { status: 'value', value: v, text: text || String(v) });
const row = (label, cells, o = {}) => ({ key: label, label, period: '2022', status: 'ok', cells, ...o });

test('the brief names the highest and the lowest of a row, ties together, and nothing else', () => {
  const B = CP.brief([row('Farms', [cell(81), cell(164), cell(0)]), row('Rent', [cell(500, '$500'), cell(500, '$500'), cell(410, '$410')])], ['San Juan', 'Ponce', 'Culebra']);
  assert.deepStrictEqual(B.facts[0], { label: 'Farms', period: '2022', same: false, high: { who: ['Ponce'], text: '164' }, low: { who: ['Culebra'], text: '0' }, partial: false });
  assert.deepStrictEqual(B.facts[1].high, { who: ['San Juan', 'Ponce'], text: '$500' });
  assert.deepStrictEqual(B.gaps, []);
  for (const f of B.facts) assert.deepStrictEqual(Object.keys(f).sort(), ['high', 'label', 'low', 'partial', 'period', 'same'], 'no score, no rank, no judgment');
});

test('the brief lists a missing value with its reason and never counts it as zero', () => {
  const B = CP.brief([
    row('Sales', [cell(null, 'Withheld by the source'), cell(20), cell(30)]),
    row('Payroll', [cell(null), cell(7), cell(null)]),
    { key: 'ecn', label: 'Census', status: 'none', why: 'No data for 2012. This dataset has 2022 to 2022.', cells: [] },
    { key: 'late', label: 'Late', pending: true, cells: [] },
    row('Same', [cell(3), cell(3), cell(3)]),
  ], ['A', 'B', 'C']);
  assert.deepStrictEqual(B.facts.map(f => f.label), ['Sales', 'Same'], 'one value alone is not compared; a row not loaded is not in the brief');
  assert.strictEqual(B.facts[0].low.who[0], 'B', 'the lowest is among the values there are: the missing cell is not the lowest');
  assert.strictEqual(B.facts[0].partial, true);
  assert.deepStrictEqual(B.facts[1], { label: 'Same', period: '2022', same: true, who: ['A', 'B', 'C'], text: '3', partial: false });
  assert.deepStrictEqual(B.gaps, [
    { label: 'Sales', period: '2022', who: 'A', why: 'Withheld by the source' },
    { label: 'Payroll', period: '2022', who: 'A', why: 'Not reported' }, { label: 'Payroll', period: '2022', who: 'C', why: 'Not reported' },
    { label: 'Census', period: '', who: null, why: 'No data for 2012. This dataset has 2022 to 2022.' },
  ]);
});

test('the brief on the published data: the figures are the table\'s own', () => {
  const muni = readData('municipalities.json'), docs = {};
  for (const f of D.FILES) { try { docs[f.name] = readData(f.file); } catch (e) { /* not built here */ } }
  const E = EN.create(); D.apply(E, docs, muni, 2026);
  const idx = ['San Juan', 'Ponce'].map(n => E.geo.names.indexOf(n)), rows = [CP.row(E, { key: 'ag_farms' }, 2012, idx), CP.row(E, { key: 'ecn_receipts' }, 2012, idx)];
  const B = CP.brief(rows, ['San Juan', 'Ponce']);
  assert.strictEqual(B.facts.length, 1); assert.deepStrictEqual(B.facts[0].high.who, ['Ponce']); assert.strictEqual(B.facts[0].low.text, rows[0].cells[0].text);
  assert.strictEqual(rows[0].cells[0].value, 67, 'Census of Agriculture 2012, farms in San Juan');
  assert.match(B.gaps[0].why, /No data for 2012/, 'the Economic Census has no 2012: said, not filled from 2022');
});

test('the brief page: a button, its own address key, print rules, and both languages', () => {
  const html = read('site/compare.html'), js = read('site/js/compare_brief.js'), css = read('site/css/compare.css'), cmp = read('site/js/compare.js');
  const es = { ...JSON.parse(read('i18n_src/es/compare.json')), ...JSON.parse(read('i18n_src/es/comparebrief.json')) };
  assert.match(html, /<button type="button" class="btn" id="cmpBrief"/);
  assert.match(html, /<article class="cmp-brief" id="cmpBriefDoc"[^>]*hidden>/);
  assert.ok(!html.includes('compare_brief.js'), 'the brief is not part of the first load: the page fetches it on first use');
  assert.match(cmp, /const CMP_BRIEF = \{ start: \/\(\^#\|&\)brief=1\(\?=&\|\$\)\/\.test\(location\.hash\), p: null \};/, 'the key is read before compare.js rewrites the address');
  assert.ok(cmp.indexOf('const CMP_BRIEF') < cmp.indexOf('const CMP = {'));
  assert.match(cmp, /I18N\.load\('comparebrief'\)[\s\S]{0,200}js\/compare_brief\.js\?v=1/);
  assert.match(cmp, /if \(typeof CmpBrief !== 'undefined'\) CmpBrief\.sync\(\);[^\n]*\n\s*else if \(CMP_BRIEF\.start\) briefLib\(\)\.then\(\(\) => CmpBrief\.sync\(\)/);
  assert.match(cmp, /\$\('#cmpBrief'\)\.onclick = briefOpen;/);
  assert.match(cmp, /addEventListener\('popstate', \(\) => \{ if \(typeof CmpBrief !== 'undefined'\) CmpBrief\.nav\(\); if \(CMP\.ix\)/, 'on Back the brief reads the address before the page is drawn again');
  assert.match(cmp, /The brief could not be loaded\. Check your connection and try again\./);
  assert.deepStrictEqual(JSON.parse(read('i18n_src/pages.json')).pages.compare.modules.comparebrief, { scopes: ['comparebrief'], scripts: ['compare_brief.js'] });
  assert.match(js, /\(\^#\|&\)brief=1/); assert.match(js, /window\.print\(\)/); assert.match(js, /Download\.sources\(C, fromOf\(r\)\)/, 'the sources and licenses come from the code the downloads use');
  assert.match(css, /@media print \{[\s\S]*body\.cmp-briefing > :not\(#cmpBriefDoc\)[^{]*\{ display: none !important; \}/, 'only the brief is printed');
  assert.doesNotMatch(js.replace(/\/\*[\s\S]*?\*\//, ''), /T\('[^']*\b(score|ranking|best|worst)\b/i, 'the brief scores nothing');
  for (const k of ['Brief', 'Print or save as PDF', 'What is missing', 'A missing value is not a zero. The reason is the one the source or the Observatory gives.', 'Sources and licenses']) assert.ok(es[k], 'Spanish for: ' + k);
  for (const k of js.matchAll(/\bT\('((?:[^'\\]|\\.)+)'/g)) { const key = k[1].replace(/\\'/g, "'"); assert.ok(key in es || fs.readdirSync(path.join(root, 'i18n_src/es')).some(f => key in JSON.parse(read('i18n_src/es/' + f))), 'no Spanish for: ' + key); }
});

// ── A workflow's result on the map ──
function flows() {
  const el = () => ({ innerHTML: '', addEventListener() {}, querySelector: () => null, querySelectorAll: () => [] });
  const window = { addEventListener() {} };
  const ctx = { window, document: { readyState: 'loading', addEventListener() {}, getElementById: () => null, body: el() }, localStorage: { getItem: () => null, setItem() {} }, location: { search: '?lang=en' },
    T: (s, v) => (v ? s.replace(/\{(\w+)\}/g, (m, k) => (k in v ? v[k] : m)) : s), Tn: (n, one, other) => (n === 1 ? one : other).replace('{n}', n), esc: String, fmt: String, I18N: { lang: 'en' },
    norm: (s) => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim(), btoa, atob, escape, unescape, encodeURIComponent, decodeURIComponent, setTimeout, console,
    fetchJson: async (p) => JSON.parse(fs.readFileSync(path.join(root, 'site', p), 'utf8')) };
  vm.createContext(ctx); vm.runInContext(read('site/js/ws_flows.js'), ctx, { filename: 'ws_flows.js' });
  return ctx.window.Workflows;
}
const EXAMPLE = { id: 'x', name: 'Escuelas públicas en la zona del 1%', steps: [{ op: 'source', ref: 'public_schools.geojson' }, { op: 'within', area: 'flood:sfha' }, { op: 'group', sum: 'students' }, { op: 'output', name: 'Schools in the flood zone' }] };

test('a workflow goes into a link and comes back the same; anything else is refused', () => {
  const W = flows(), t = W.toToken(EXAMPLE);
  assert.match(t, /^[A-Za-z0-9_-]+$/); assert.ok(t.length < 600);
  const back = W.fromToken(t);
  assert.strictEqual(back.name, EXAMPLE.name, 'accents survive'); assert.deepStrictEqual(JSON.parse(JSON.stringify(back.steps)), EXAMPLE.steps);
  assert.strictEqual(W.keyOf(t, 'in'), W.keyOf(t, 'in')); assert.notStrictEqual(W.keyOf(t, 'in'), W.keyOf(t, 'n')); assert.match(W.keyOf(t, 'in'), /^flow_[a-z0-9]+$/);
  const b64 = (o) => Buffer.from(JSON.stringify(o)).toString('base64url');
  for (const bad of ['', 'not a token!', 'bm90LWEtd29ya2Zsb3c', b64({ n: 'x', s: [] }), b64({ n: 'x', s: [{ op: 'eval', code: '1' }] }), b64({ n: 'x', s: Array(13).fill({ op: 'filter' }) }), b64([1, 2]), 'A'.repeat(4001)]) assert.strictEqual(W.fromToken(bad), null, bad.slice(0, 30));
  const odd = W.fromToken(b64({ n: 'x', s: [{ op: 'source', ref: 'a.geojson', extra: '<script>', run: 1 }] }));
  assert.deepStrictEqual(JSON.parse(JSON.stringify(odd.steps)), [{ op: 'source', ref: 'a.geojson' }], 'only the fields a step has are read');
});

test('the example workflow, counted from the published files: the same figures on the page and for the map', async () => {
  const W = flows(), r = await W.compute(JSON.parse(JSON.stringify(EXAMPLE))), V = W.variables(r.table, EXAMPLE);
  assert.strictEqual(r.name, 'Schools in the flood zone');
  assert.deepStrictEqual([...V.vars].map(v => v.id), ['n', 'in', 'sum', 'sumin']);
  assert.deepStrictEqual([...V.files], ['public_schools.geojson', 'flood.geojson', 'municipios.geojson'], 'the files the result is credited to');
  const inside = V.vars[1].by, all = V.vars[0].by;
  assert.strictEqual(Object.keys(inside).length, 78, 'every municipio has a figure');
  assert.ok(Object.values(inside).every(v => Number.isInteger(v) && v >= 0));
  assert.ok(Object.values(inside).some(v => v === 0), 'a municipio with no school in the zone has 0, a true count');
  for (const id of Object.keys(r.table.by)) { assert.strictEqual(all[id], r.table.by[id].n); assert.strictEqual(inside[id], r.table.by[id].n_in); }
  const again = await W.compute(JSON.parse(JSON.stringify(W.fromToken(W.toToken(EXAMPLE)))));
  assert.deepStrictEqual(JSON.parse(JSON.stringify(again.table.by)), JSON.parse(JSON.stringify(r.table.by)), 'the link gives the same result: it is deterministic');
  assert.match(W.mapHref(EXAMPLE, r.table), /^index\.html\?lang=en#e=flow_[a-z0-9]+\.f\.value&wfo=[A-Za-z0-9_-]+$/);
});

test('a workflow that cannot run says why, in the step\'s own words', async () => {
  const W = flows();
  await assert.rejects(W.compute({ id: 'x', name: 'x', steps: [{ op: 'source', ref: 'no_such_file.geojson' }, { op: 'group' }, { op: 'output', name: 'x' }] }), /Choose a set of places/);
  await assert.rejects(W.compute({ id: 'x', name: 'x', steps: [{ op: 'source', ref: 'public_schools.geojson' }, { op: 'group' }] }), /does not end with an output step/);
});

test('the map names the result as computed, not as a model or a published figure, and keeps it in the address', () => {
  const fm = read('site/js/flow_map.js'), ec = read('site/js/economy.js'), app = read('site/js/app.js'), sc = read('site/js/scenarios.js');
  assert.match(fm, /const GROUP = 'Computed from published data \(not a forecast\)';/);
  assert.match(fm, /label: T\('Computed from \{source\}: \{what\}'/);
  assert.match(fm, /sources: V\.files\.slice\(\)/, 'a download of the layer credits the files it was counted from');
  assert.match(fm, /it is a count, not the result of a model, not a forecast and not a statistic a source published/);
  assert.match(sc, /const NOT_OBSERVED = 'Model output \(not observed data\)';/, 'a model output keeps its own, different label');
  assert.match(ec, /if \(h\.wfo\) \{[\s\S]{0,400}FlowMap\.restore\(safeDecode\(h\.wfo\)\)[\s\S]{0,300}could not be run, so its result is not on the map/);
  assert.match(ec, /EC\.flow && EC\.layers\.some\(l => EC\.flow\.keys\.includes\(l\.key\)\) \? 'wfo=' \+ EC\.flow\.token : ''/, 'the key leaves the address when the layer leaves the map');
  assert.match(app, /wfo: ex\.wfo \|\| null/);
  const dict = JSON.parse(read('dictionary_src/entries/measures_methods.json')).find(e => e.id === 'measures.workflow_output');
  assert.ok(dict && /not a forecast/.test(dict.plain) && dict.caveats.length >= 2);
});
