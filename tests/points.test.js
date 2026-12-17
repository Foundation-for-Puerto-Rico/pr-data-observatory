// The places of the 2D map in the Insights and the workbench (site/js/points.js; docs/workspace.md, "Places").
//  - a layer counts only when every feature is a point with a municipio; the counts by kind and municipio add up to the file;
//  - every municipio of the files is one the map knows, or it would be missing from the ranking;
//  - a year with no places is a zero in the chart, a municipio with none is in "the fewest";
//  - the table sorts, searches without accents, and keeps the places with no value last;
//  - the panel's Workbench button shows while no dataset by municipio is on the map.
// Run: node --test tests/points.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.join(__dirname, '..'), read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8').replace(/\r\n/g, '\n');
const data = (f) => JSON.parse(read('site/data/' + f));
const T = (s, o = {}) => s.replace(/\{(\w+)\}/g, (m, k) => (k in o ? o[k] : m));
const ctx = { window: {}, document: { getElementById: () => null }, T, Tn: (n, a, b, o = {}) => T(n === 1 ? a : b, { n, ...o }), esc: String, fmt: String, WeakMap, Map, Set };
vm.runInNewContext(read('site/js/points.js'), ctx);
const P = ctx.window.PointsView._test, F = require(path.join(ROOT, 'site', 'js', 'core', 'facilities.js'));
const plain = (x) => JSON.parse(JSON.stringify(x));
const MUNIS = data('municipios.geojson').features.map(f => f.properties.municipality || f.properties.NAME || f.properties.name);
const LAYERS = Object.entries(F.LAYERS).filter(([, L]) => !L.area && !L.line && L.file && fs.existsSync(path.join(ROOT, 'site/data', L.file))).map(([k, L]) => [k, L, data(L.file)]).filter(x => P.isPoints(x[2]));

test('the layers of places: the schools are in, the earthquakes and the areas are not', () => {
  const ks = LAYERS.map(x => x[0]);
  for (const k of ['schools', 'closedschools', 'colleges', 'libraries', 'bridges', 'plants', 'pubhousing', 'assisted', 'dams']) assert.ok(ks.includes(k), k);
  assert.ok(!ks.includes('quakes'), 'an earthquake has no municipio');
  assert.ok(!P.isPoints({ features: [] }) && !P.isPoints(data('tract_layers.geojson')) && !P.isPoints(null));
  assert.deepStrictEqual(Object.keys(P.COLS).filter(k => !ks.includes(k)), [], 'columns only for layers of places');
});

test('the counts of every layer add up to its file, and every municipio is one the map knows', () => {
  assert.strictEqual(MUNIS.length, 78);
  for (const [k, L, d] of LAYERS) {
    assert.deepStrictEqual([...new Set(d.features.map(f => f.properties.municipio))].filter(m => !MUNIS.includes(m)), [], k);
    assert.strictEqual(plain(P.kinds(L, d.features)).reduce((a, x) => a + x.n, 0), d.features.length, k + ': by kind');
    const t = P.table(k, L, d); assert.strictEqual(t.rows.length, d.features.length); assert.ok(t.rows.every(r => r.v.length === t.head.length), k);
    for (const c of P.COLS[k] || []) assert.ok(d.features.some(f => f.properties[c[0]] != null), `${k}: ${c[0]} is in the file`);
  }
});

test('closed schools by last year open: every year from the first to the last, and all the schools', () => {
  const d = data('closed_schools.geojson'), ys = plain(P.years(d.features, 'last'));
  assert.deepStrictEqual(ys.map(r => r[0]), Array.from({ length: ys.length }, (_, i) => ys[0][0] + i), 'no year is skipped');
  assert.strictEqual(ys.reduce((a, r) => a + r[1], 0), d.features.length);
  for (const [y, n] of Object.entries(d.notes.by_last_year_open)) assert.strictEqual(ys.find(r => r[0] === +y)[1], n, 'the same counts as the file states');
  assert.strictEqual(P.schoolYear(2017), '2017-18'); assert.strictEqual(P.schoolYear(1999), '1999-00');
});

const pt = (name, municipio, extra = {}) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: [-66, 18] }, properties: { name, municipio, type: 'Public school', ...extra } });
test('a municipio with no places is in "the fewest", with a zero', () => {
  const r = plain(P.byMuni([pt('a', 'Ponce'), pt('b', 'Ponce'), pt('c', 'Añasco')], ['Añasco', 'Lares', 'Ponce']));
  assert.deepStrictEqual(r, { top: [['Ponce', 2], ['Añasco', 1]], min: 0, fewest: ['Lares'], withAny: 2, n: 3 });
});

test('the total of an area: only a column that adds up, and the places with no figure are told', () => {
  const s = [pt('a', 'Ponce', { students: 5 }), pt('b', 'Ponce', { students: 1 }), pt('c', 'Ponce')];
  assert.strictEqual(P.added('schools', s), 'Students: 6 (1 place has no figure)');
  assert.strictEqual(P.added('closedschools', s), '', 'each closed school has the count of another year');
  assert.strictEqual(P.added('schools', [pt('c', 'Ponce')]), '');
});

test('the table searches without accents and keeps the places with no value last, both ways', () => {
  const d = { features: [pt('Uno', 'Añasco', { students: 5 }), pt('Dos', 'Ponce'), pt('Tres', 'Lares', { students: 90 })] }, t = P.table('schools', F.LAYERS.schools, d);
  const names = (st) => plain(P.pick(t.rows, { col: 0, dir: 1, find: '', ...st })).map(r => r.v[0]);
  assert.deepStrictEqual(names({ find: 'anasco' }), ['Uno']);
  assert.deepStrictEqual(names({ col: 3, dir: -1 }), ['Tres', 'Uno', 'Dos']);
  assert.deepStrictEqual(names({ col: 3, dir: 1 }), ['Uno', 'Tres', 'Dos'], 'numbers sort as numbers');
});

test('the map: the panel has a Workbench button without a dataset, the workbench has the tab, and a saved list names its source', () => {
  assert.match(read('site/js/app.js'), /actions: \(\) => ECON\.api\.active\(\)\.length \? \[\] : \[\{ label: T\('Workbench'\)/);
  assert.match(read('site/js/economy.js'), /\['places', T\('Places'\)\]/);
  assert.match(read('site/js/points.js'), /from: \[L\.file\]/);
  const C = data('credits.json'); for (const [k, L] of LAYERS) assert.ok(C.files[L.file], `${k}: credits.json names the source of ${L.file}`);
  assert.ok(JSON.parse(read('i18n_src/pages.json')).pages.map.modules.points.scripts.includes('points.js'));
});

test('the Spanish of every count has its singular and its plural', () => {
  const es = JSON.parse(read('i18n_src/es/points.json')), calls = [...read('site/js/points.js').matchAll(/Tn\([^'"]*?'([^']*\{n\}[^']*)', '([^']*)'/g)];
  assert.ok(calls.length >= 3, 'the calls of Tn are found');
  for (const [, one] of calls) assert.ok(Array.isArray(es[one]) && es[one].length === 2 && es[one][0] !== es[one][1], `"${one}" needs [one, other] in points.json`);
});

test('a layer with places that have no point says so under the ranking of municipios; the others do not', () => {
  const d = data('private_schools.geojson'), drawn = new Set(d.features.map(f => f.properties.municipio));
  assert.ok(Object.entries(d.notes.by_municipio).some(([m, v]) => v[0] > 0 && !drawn.has(m)), 'a municipio with schools and no point exists');
  assert.match(P.noPoint(d), /a municipio with 0 here can still have some/);
  const l = data('libraries.geojson');
  assert.ok(Object.values(l.notes.by_municipio).some(([n, k]) => n > 0 && k === 0), 'a municipio with libraries and no point exists');
  assert.match(P.noPoint(l), /a municipio with 0 here can still have some/);
  for (const [k, , x] of LAYERS) if (k !== 'privateschools' && k !== 'libraries') assert.strictEqual(P.noPoint(x), '', k);
});
