// The figures of a comparison of municipalities (site/js/core/compare.js, site/js/compare.js, docs/municipality-focus.md), on the published files:
//  - one row is one indicator for one period: the period is resolved once for the dataset and every municipality's value is for that period;
//  - a value the source does not report stays missing (Arecibo, Plan Vital, December 2022): it is not a zero and not another year's value;
//  - a chosen year a dataset does not have gives a row with no values and the years it does have; a snapshot keeps its one date;
//  - the numbers are the engine's own (E.values, E.fmt): the comparison computes none;
//  - differences are percentage points for a percentage, the indicator's unit otherwise, and none when a value is missing;
//  - a trend keeps a missing year as a gap; CRECE and META-PR are separate datasets with separate years;
//  - the CSV says for each cell whether it is a value or missing, with ids, units and periods;
//  - the page is wired: lazy base map, one fetch of the data for every municipality, maps removed with their listeners, state in the address.
// Run: node --test tests/compare.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8').replace(/\r\n/g, '\n');
const core = (n) => require(path.join(ROOT, 'site', 'js', 'core', n + '.js'));
const CP = core('compare'), D = core('datasets'), EN = core('engine');
const get = (p) => new Promise((ok, fail) => { try { ok(JSON.parse(read('site/' + p))); } catch (e) { fail(e); } });

let E, AT;
test.before(async () => {
  const muni = await get('data/municipalities.json'), r = await D.fetchFiles(get);
  E = EN.create(); D.apply(E, r.docs, muni, 2026);
  AT = (id) => E.geo.ids.indexOf(id);
});
const ARECIBO = '72013', PONCE = '72113', SANJUAN = '72127', CULEBRA = '72049';
const four = () => [ARECIBO, PONCE, SANJUAN, CULEBRA].map(AT);

test('a row gives every municipality the same period, and the numbers are the engine\'s own', () => {
  const r = CP.row(E, { key: 'poverty_pct' }, null, four()), e = E.values('poverty_pct', {});
  assert.strictEqual(r.status, 'ok'); assert.strictEqual(r.year, e.year, 'the latest period, resolved once');
  assert.strictEqual(r.period, '2020–2024', 'a five-year survey names its whole window');
  assert.strictEqual(r.timeType, 'window'); assert.strictEqual(r.pct, true);
  r.cells.forEach((c, k) => { assert.strictEqual(c.status, 'value'); assert.strictEqual(c.value, e.values[four()[k]]); assert.strictEqual(c.text, E.fmt({ key: 'poverty_pct', norm: 'value' }, c.value)); });
  assert.strictEqual(r.pr.value, e.values[E.geo.pr], 'Puerto Rico is the published island value, kept apart from the municipalities');
  assert.strictEqual(r.dictId, E.dictId('poverty_pct'));
});

test('Arecibo has no Plan Vital value for 2022: missing, not zero, not another year', () => {
  const r = CP.row(E, { key: 'vital_enrolled' }, 2022, [AT(ARECIBO), AT(PONCE)]);
  assert.strictEqual(r.status, 'ok'); assert.strictEqual(r.year, 2022);
  assert.strictEqual(r.cells[0].status, 'missing'); assert.strictEqual(r.cells[0].value, null); assert.ok(r.cells[0].text.length > 0, 'said in words');
  assert.notStrictEqual(r.cells[0].text, E.fmt({ key: 'vital_enrolled', norm: 'value' }, 0), 'not written as 0');
  assert.strictEqual(r.cells[1].status, 'value'); assert.ok(r.cells[1].value > 50000);
  assert.strictEqual(r.pr, null, 'the island has no 2022 total either: the file\'s own total leaves Arecibo out');
  const y21 = CP.row(E, { key: 'vital_enrolled' }, 2021, [AT(ARECIBO)]), y23 = CP.row(E, { key: 'vital_enrolled' }, 2023, [AT(ARECIBO)]);
  assert.strictEqual(y21.cells[0].status, 'value'); assert.strictEqual(y23.cells[0].status, 'value');
  assert.ok(![y21.cells[0].value, y23.cells[0].value].includes(r.cells[0].value), 'no neighbor year stands in');
  const per = CP.row(E, { key: 'vital_enrolled', norm: 'per1000' }, 2022, [AT(ARECIBO)]);
  assert.strictEqual(per.cells[0].status, 'missing', 'a rescaling of a missing value is missing');
});

test('a zero is a value', () => {
  const zeroKey = E.list().find(v => v.type === 'count' && !v.level && E.values(v.key, {}) && E.values(v.key, {}).values.slice(0, E.geo.pr).some(x => x === 0));
  assert.ok(zeroKey, 'some published count has a true zero');
  const e = E.values(zeroKey.key, {}), i = e.values.findIndex((x, k) => k < E.geo.pr && x === 0), r = CP.row(E, { key: zeroKey.key }, null, [i]);
  assert.strictEqual(r.cells[0].status, 'value'); assert.strictEqual(r.cells[0].value, 0);
});

test('a year a dataset does not have gives no values and says which years it has', () => {
  const r = CP.row(E, { key: 'vital_enrolled' }, 2012, four());
  assert.strictEqual(r.status, 'none'); assert.strictEqual(r.year, null);
  assert.ok(r.cells.every(c => c.status === 'none' && c.value === null));
  assert.match(r.why, /2012/); assert.match(r.why, /2019/); assert.match(r.why, /2025/);
  const crece = CP.row(E, { key: 'crece_math_pct' }, 2018, four());
  assert.strictEqual(crece.status, 'none', 'CRECE has no 2018: the META-PR result of that year is not shown under its name');
});

test('CRECE and META-PR stay separate: different datasets, different years, no shared trend', () => {
  const c = E.V.crece_math_pct, m = E.V.prof_math_pct;
  assert.ok(c && m && c.key !== m.key);
  assert.deepStrictEqual(c.ys.filter(y => m.ys.includes(y)), [], 'no year in common');
  const tc = CP.trend(E, { key: 'crece_math_pct' }, [AT(ARECIBO)]), tm = CP.trend(E, { key: 'prof_math_pct' }, [AT(ARECIBO)]);
  assert.deepStrictEqual(tc.map(p => p.year), c.ys); assert.deepStrictEqual(tm.map(p => p.year), m.ys);
  assert.match(read('site/js/compare.js'), /CRECE \(2024-25\) and META-PR \(2014-15 to 2018-19\) are different tests/);
});

test('a snapshot keeps its one date whatever year is chosen, and land area is the boundaries\' own', () => {
  const snap = E.list().find(v => v.static && !v.level && E.values(v.key, {}));
  const a = CP.row(E, { key: snap.key }, null, four()), b = CP.row(E, { key: snap.key }, 2015, four());
  assert.strictEqual(a.fixed, true); assert.strictEqual(b.status, 'ok'); assert.strictEqual(a.year, b.year); assert.strictEqual(a.period, b.period);
  const land = CP.row(E, { key: CP.AREA }, 2015, [AT(ARECIBO), AT(CULEBRA)]);
  assert.strictEqual(land.cells[0].value, E.geo.area[AT(ARECIBO)]); assert.ok(land.cells[0].value > land.cells[1].value); assert.strictEqual(land.pr, null);
});

test('a rescaling is used only when the dataset offers it', () => {
  const d = CP.row(E, { key: 'population', norm: 'perkm2' }, null, [AT(SANJUAN), AT(CULEBRA)]), e = E.values('population', { norm: 'perkm2' });
  assert.strictEqual(d.norm, 'perkm2'); assert.strictEqual(d.cells[0].value, e.values[AT(SANJUAN)]); assert.ok(d.cells[0].value > d.cells[1].value);
  assert.strictEqual(CP.row(E, { key: 'poverty_pct', norm: 'per1000' }, null, [AT(PONCE)]).norm, 'value', 'a rate is not offered per 1,000 residents: it is shown as published');
  assert.strictEqual(CP.row(E, { key: 'no_such_dataset' }, null, [0]), null);
});

test('differences: percentage points for a percentage, the unit otherwise, none when a value is missing', () => {
  const p = CP.row(E, { key: 'poverty_pct' }, null, [AT(ARECIBO), AT(PONCE)]), d = CP.difference(E, p, p.cells[1], p.cells[0]);
  assert.ok(Math.abs(d.value - (p.cells[1].value - p.cells[0].value)) < 1e-9); assert.match(d.text, /^[+−±]\d+\.\d pp$/);
  const n = CP.row(E, { key: 'population' }, null, [AT(ARECIBO), AT(PONCE)]), dn = CP.difference(E, n, n.cells[1], n.cells[0]);
  assert.doesNotMatch(dn.text, /pp/); assert.match(dn.text, /^[+−]/);
  const v = CP.row(E, { key: 'vital_enrolled' }, 2022, [AT(ARECIBO), AT(PONCE)]);
  assert.strictEqual(CP.difference(E, v, v.cells[1], v.cells[0]), null, 'no difference from a missing baseline');
});

test('a trend keeps a missing year as a gap', () => {
  const t = CP.trend(E, { key: 'vital_enrolled' }, [AT(ARECIBO), AT(PONCE)]), y22 = t.find(p => p.year === 2022);
  assert.deepStrictEqual(t.map(p => p.year), E.V.vital_enrolled.ys);
  assert.strictEqual(y22.values[0], null); assert.ok(y22.values[1] > 0);
  assert.ok(t.filter(p => p.year !== 2022).every(p => p.values[0] > 0));
  const snap = E.list().find(v => v.static && !v.level);
  assert.deepStrictEqual(CP.trend(E, { key: snap.key }, [0]), [], 'a snapshot has no line');
  const js = read('site/js/compare.js');
  assert.match(js, /if \(x == null\) \{ pen = false; return; \}/, 'the chart lifts its pen at a missing year');
});

test('the CSV names ids, units, periods and whether each cell is a value or missing', () => {
  const ids = [ARECIBO, PONCE], rows = [CP.row(E, { key: 'vital_enrolled' }, 2022, ids.map(AT)), CP.row(E, { key: 'poverty_pct' }, 2022, ids.map(AT)), CP.row(E, { key: 'crece_math_pct' }, 2022, ids.map(AT))];
  const lines = CP.table(rows, ids, ['Arecibo', 'Ponce']);
  assert.strictEqual(lines[0].join(','), 'municipality_id,municipality,indicator_id,indicator,rescaling,value,unit,period,period_type,status,note');
  assert.strictEqual(lines.length, 1 + 6);
  const parse = (l) => { const out = []; let cur = '', q = false; for (let i = 0; i < l.length; i++) { const ch = l[i]; if (q) { if (ch === '"' && l[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; } else if (ch === '"') q = true; else if (ch === ',') { out.push(cur); cur = ''; } else cur += ch; } out.push(cur); return out; };
  const cells = lines.slice(1).map(r => Array.from(r, x => String(x == null ? '' : x)));
  const a = cells.find(c => c[0] === ARECIBO && c[2] === 'vital_enrolled');
  assert.strictEqual(a[5], '', 'the missing value is an empty cell, not 0'); assert.strictEqual(a[9], 'missing'); assert.strictEqual(a[7], '2022');
  const p = cells.find(c => c[0] === PONCE && c[2] === 'vital_enrolled'); assert.ok(+p[5] > 50000); assert.strictEqual(p[9], 'value');
  assert.strictEqual(cells.find(c => c[2] === 'poverty_pct')[8], 'window');
  assert.strictEqual(cells.find(c => c[2] === 'crece_math_pct')[9], 'no data for the period');
  assert.strictEqual(CP.table([{ key: 'k', label: 'a "quoted", name', norm: 'value', unit: '', period: '2020', cells: [{ status: 'value', value: 1 }] }], ['72001'], ['Adjuntas'])[1][3], 'a "quoted", name', 'the table holds the text as it is: js/download.js quotes the cells');
});

test('the overview and the topics come from the datasets themselves', () => {
  CP.OVERVIEW.forEach(r => assert.ok(E.V[r.key], r.key + ' is a published dataset'));
  assert.ok(CP.OVERVIEW.every(r => !r.norm || core('normalize').options(E.V[r.key]).some(o => o[0] === r.norm)));
  const tp = CP.topics(E, D.sortGroups), keys = tp.flatMap(t => t.keys);
  assert.strictEqual(new Set(keys).size, keys.length, 'a dataset is in one topic');
  assert.strictEqual(keys.length, E.list().filter(v => v.level !== 'barrio').length, 'every municipality dataset is in a topic: none is listed by hand');
  for (const k of ['ptax_', 'nfip_policies', 'vital_enrolled', 'crece_math_pct']) assert.ok(keys.some(x => x.startsWith(k)), k + ' can be compared');
  assert.ok(tp.every(t => /^[a-z0-9-]+$/.test(t.id) && t.sample.split(' · ')[0] === t.group));
});

test('the page: one load for every municipality, the base map on use, maps removed when they leave, the state in the address', () => {
  const js = read('site/js/compare.js'), html = read('site/compare.html'), css = read('site/css/compare.css');
  assert.match(js, /Core\.datasets\.fetchFiles\(fetchJson, FIRST\)/); assert.match(js, /Core\.datasets\.FILES\.map\(f => f\.name\)\.filter\(n => !FIRST\.includes\(n\) && !LEFT_OUT\.includes\(n\)\)/);
  assert.doesNotMatch(js, /fetchJson\([^)]*\$\{/, 'no file is fetched for one municipality');
  assert.doesNotMatch(html, /core\/basemap\.js/, 'the base map loads on use'); assert.doesNotMatch(html + js, /<iframe/);
  assert.match(js, /m\.map\.remove\(\); m\.el\.remove\(\); CMP\.maps\.delete\(id\)/, 'a map that leaves is removed with its listeners');
  assert.match(js, /history\.pushState/); assert.match(js, /addEventListener\('popstate'/);
  assert.match(js, /E\.breaks\(Lr, r\.year\)/, 'the classes are the engine\'s, cut from every municipio');
  assert.match(js, /scrollWheelZoom: false/, 'a map does not take the page\'s scroll');
  assert.match(js, /dragging: !coarse\(\)/, 'nor a finger\'s: on a touch screen a map is not dragged');
  assert.match(html, /<table|id="cmpTable"/); assert.match(html, /role="status" aria-live="polite"/);
  assert.match(css, /prefers-reduced-motion/); assert.match(css, /@media \(max-width: 760px\)/);
  assert.doesNotMatch(css, /backdrop-filter/);
  for (const f of ['site/js/app.js', 'site/js/profile.js', 'site/index.html']) assert.match(read(f), /compare\.html|compareHref/, f + ' leads to the comparison');
});

test('the data panel is the main map\'s list of datasets, with the comparison\'s own controls', () => {
  const P = core('panel'), order = D.sortGroups(E.list().map(v => v.group));
  const frag = (html, re) => (html.match(re) || []).length;
  // the main map's call, unchanged: Shade and Symbols for every dataset, one group open
  const map = P.browse(E, '', order, 'Jobs and employers', (k, m) => k === 'poverty_pct' && m === 'fill');
  assert.strictEqual(map.n, E.list().length);
  assert.strictEqual(frag(map.html, /data-add="fill"/g), map.n); assert.strictEqual(frag(map.html, /data-add="symbol"/g), map.n); assert.strictEqual(frag(map.html, /data-add="fill" checked/g), 1);
  assert.strictEqual(frag(map.html, /<details class="ec-grp"[^>]* open>/g), 1); assert.match(map.html, /data-group="Jobs and employers" open/);
  // the comparison's call: only what has a value for each municipality, its own controls, the groups the person opened
  const eligible = (v) => v.level !== 'barrio', n = E.list().filter(eligible).length;
  const cmp = P.browse(E, '', order, null, () => false, { filter: eligible, actions: (v) => `<button data-act="map">${v.key}</button>`, extra: (v) => (v.key === 'population' ? '<div class="cmp-also"></div>' : ''), state: (v) => (v.key === 'population' ? 'sel onmap' : ''), open: new Set(order.slice(0, 2)) });
  assert.strictEqual(cmp.n, n, 'every municipal dataset, from the engine\'s own list: none is listed by hand');
  assert.strictEqual(frag(cmp.html, /data-act="map"/g), n); assert.strictEqual(frag(cmp.html, /data-add=/g), 0, 'the map\'s checkboxes are not offered where they would do nothing');
  assert.strictEqual(frag(cmp.html, /<details class="ec-grp"[^>]* open>/g), 2); assert.strictEqual(frag(cmp.html, /class="cmp-also"/g), 1);
  assert.match(cmp.html, /class="ec-ds sel onmap" data-key="population"/);
  const found = P.browse(E, 'gross rent', order, null, () => false, { filter: eligible, open: new Set() });
  assert.ok(found.n > 0 && found.n < 20 && /data-key="median_gross_rent"/.test(found.html) && !/<details class="ec-grp"[^>]*"\s*>/.test(found.html), 'a search opens the groups it finds');
  assert.match(P.browse(E, 'zzzz', order, null, () => false, { empty: 'Nothing here.' }).html, /Nothing here\./);
  // the page uses it, and holds no list of its own
  const js = read('site/js/compare.js'), html = read('site/compare.html');
  assert.match(js, /Core\.panel\.browse\(E, UI\.q, order, null, \(\) => false, \{ filter: eligible, actions: panelItem, extra: panelExtra, open: UI\.open/);
  assert.match(html, /js\/core\/panel\.js\?v=\d+/); assert.doesNotMatch(html, /economy\.js|econ_shell\.js|js\/app\.js/, 'the map application is not loaded for its list');
  assert.doesNotMatch(js, /cmpAddList|CMP\.pick/, 'the old second list of indicators is gone');
  assert.match(read('site/js/economy.js'), /Core\.panel\.browse\(E, \$\('#ecFind'\)\.value, ecGroupsOrder\(\), 'Jobs and employers', ecOn\)/, 'the main map still draws its list with the same function');
});

test('one selection and one path: every control goes through choose() and commit()', () => {
  const js = read('site/js/compare.js');
  assert.match(js, /\$\('#cmpMapInd'\)\.onchange = \(e\) => e\.target\.value && choose\('show', fromToken\(e\.target\.value\), '#cmpMapInd'\)/, 'the "shaded by" menu');
  assert.match(js, /c\.checked \? choose\('show', \{ key, norm: 'value' \}\) : choose\('remove', \(r\) => r\.key === key\)/, 'the panel\'s tick');
  assert.match(js, /choose\('show', mine \|\| \{ key, norm: 'value' \}\)/, 'the panel\'s Maps button: the row that is there, never a second one');
  assert.match(js, /choose\('show', \{ key: also\.dataset\.also, norm: also\.value \}\)/, 'another measure of a dataset is a row of its own');
  assert.match(js, /choose\('remove', s\.rows\[i\]/, 'the table\'s remove'); assert.match(js, /choose\('show', s\.rows\[\+el\.dataset\.rowmap\]/, 'the table\'s "Show on maps"');
  assert.strictEqual((js.match(/history\.pushState/g) || []).length, 1, 'one place writes a history entry: commit()');
  assert.match(js, /find\.oninput = \(\) => \{ UI\.q = find\.value; box\.scrollTop = 0; renderPanel\(\); \};/, 'typing in the search draws the list again and nothing else: no commit, no history entry');
  assert.match(js, /if \(!s\.rows\.length && !s\.given\) \{ s\.rows = defaults\(\); s\.topic = 'overview'; \}/, 'the overview is for a link that names no rows, not for a table the person emptied');
  assert.match(js, /for \(let k = at \+ 1; k < rows\.length; k\+\+\) if \(ok\(k\)\) return rows\[k\];\s+for \(let k = at - 1; k >= 0; k--\) if \(ok\(k\)\) return rows\[k\];/, 'the row on the maps leaves: the next row takes them, else the nearest before');
  assert.match(js, /const all = E\.geo\.ids\.slice\(0, E\.geo\.pr\)\.map\(\(_, i\) => i\), r = CP\.row\(E, s\.map, s\.year, all\)/, 'the classes are still cut from all 78 municipios');
  assert.match(js, /const pos = CMP\.s\.m\.map\(\(_, k\) => k\), rows = rowsNow\(pos\)/, 'the CSV still takes every selected municipality, not only the two a phone shows');
});

test('the page scrolls as a document, and only this page was changed for it', () => {
  const css = read('site/css/compare.css'), html = read('site/compare.html'), twin = read('site/css/twin.css');
  assert.match(twin, /\nbody \{[^}]*overflow: hidden;/, 'the full-screen map keeps its rule');
  assert.match(css, /body\.cmp-page \{ height: auto; min-height: 100%; overflow: visible; \}/, 'undone for the comparison alone');
  assert.match(html, /<body class="[^"]*\bcmp-page\b/);
  assert.ok(html.indexOf('css/twin.css') < html.indexOf('css/compare.css'), 'compare.css comes after twin.css, so its rule is the one that counts');
  assert.doesNotMatch(read('site/js/compare.js'), /addEventListener\('(wheel|touchmove|scroll)'|preventDefault\(\)[^\n]*wheel/, 'no wheel or touch listener stands in for the layout');
  assert.doesNotMatch(css, /\.cmp \{[^}]*overflow/, 'the comparison is not a scrolling box inside the page');
  assert.match(css, /@media \(max-width: 900px\)[\s\S]*\.cmp-panel\.open/, 'the panel is a drawer on a narrow screen');
  // scroll positions and zooms are measured in a browser: tests/browser/compare_panel.js
  assert.match(read('tests/browser/compare_panel.js'), /scrollY/);
});
