// Tests for two regions or districts side by side (site/js/profile_compare.js; docs/regions.md). Every expected value is written here from the published series.
// Run: node --test tests/profile_compare.test.js   (python -m unittest tests.test_core_js runs it too)
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

globalThis.fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const ROOT = path.join(__dirname, '..'), read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8'), data = (f) => JSON.parse(read('site/data/' + f));
const core = (n) => require(path.join(ROOT, 'site', 'js', 'core', n + '.js'));
globalThis.Core = Object.fromEntries(['text', 'normalize', 'engine', 'adapters', 'datasets', 'mapby'].map(n => [n, core(n)]));
globalThis.T = (s, p = {}) => s.replace(/\{(\w+)\}/g, (m, k) => (p[k] != null ? p[k] : m));
const AGG = require(path.join(ROOT, 'site', 'js', 'profile_region.js')).agg, C = require(path.join(ROOT, 'site', 'js', 'profile_compare.js'));

const X = Core.engine.create(), muni = data('municipalities.json'), docs = {};
for (const f of Core.datasets.FILES) docs[f.name] = data(f.file);
Core.datasets.apply(X, docs, muni, +data('meta.json').generated_at.slice(0, 4));
const REG = data('geo/regions.json').regions, DIS = data('geo/districts.json').districts, reg = (id) => REG.find(r => r.id === id) || DIS.find(d => d.id === id) || { id, kind: 'muni', ids: [id] };
const field = (i, f) => { const m = muni[X.geo.names[i]]; return m && m[f] != null ? m[f] : null; };
const popOf = (y) => ({ pop: X.calc({ key: 'population', norm: 'value' }, X.resolve('population', y).y), field });
function pair(a, b, year = null) {
  const A = C.place(X, reg(a)), B = C.place(X, reg(b)), shared = C.shared(A, B), o = { agg: AGG, popOf, field, year, shared };
  return { A, B, shared, row: (k) => C.row(X, X.V[k], A, B, o) };
}
const near = (a, b, what) => assert.ok(Math.abs(a - b) <= 1e-9 * Math.max(1, Math.abs(b)), `${what}: ${a} is not ${b}`);
const sum = (p, a) => p.M.reduce((t, i, k) => t + a[i] * p.w[k], 0);

test('a count: each place shows its own sum, and the difference is between the two rates, never between the counts', () => {
  const p = pair('ersv', 'reg-capital'), r = p.row('laus_unemployed'), n = X.V.laus_unemployed.years[r.y], pop = X.pop(r.y);
  assert.strictEqual(r.L.norm, 'per1000');
  [p.A, p.B].forEach((q, k) => { near(r.r[k].value, sum(q, n), 'sum'); near(r.c[k], 1000 * sum(q, n) / sum(q, pop), 'per 1,000'); });
  near(r.d, r.c[0] - r.c[1], 'difference'); assert.strictEqual(r.m, null);
  assert.strictEqual(r.prv, n[X.geo.pr]);
});

test('every dataset: each side is the value of that place\'s own profile, in the same year, and the difference follows from the two', () => {
  let rows = 0, one = 0;
  for (const [a, b] of [['ersv', 'reg-sol-sur'], ['sd-1', 'reg-capital'], ['rd-5', 'rd-6']]) {
    const p = pair(a, b);
    for (const v of X.list()) {
      const r = p.row(v.key); if (!r) continue;
      rows++;
      [p.A, p.B].forEach((q, k) => assert.deepStrictEqual(r.r[k], AGG(X, v, q.M, r.y, popOf(r.y), q.wt), `${v.key} ${a} ${b}`));
      if (!r.r[0] || !r.r[1]) { one++; assert.strictEqual(r.d, null, v.key); }
      if (r.d != null) near(r.d, r.c[0] - r.c[1], v.key);
      if (r.trend) for (const [k, s] of r.trend.entries()) { const last = s.find(t => t[0] === r.y); if (last && r.c[k] != null) near(last[1], r.c[k], `${v.key}: the trend ends at the figure compared`); }
    }
  }
  assert.ok(rows > 1500 && one > 0, `${rows} rows, ${one} with one place`);
});

test('the margin of a difference: both margins in quadrature, for a published share; none when the places overlap or a value is an estimate', () => {
  const r = pair('ersv', 'reg-capital').row('lfpr_women');
  assert.strictEqual(r.r[0].how, 'pool'); assert.ok(r.m > 0); near(r.m, Math.hypot(r.r[0].moe, r.r[1].moe), 'margin');
  assert.strictEqual(pair('ersv', 'reg-capital').row('median_hh_income').m, null);
  const over = REG.find(x => x.id !== 'ersv' && x.id !== 'reg-mar'), own = { ...over, id: 'own', ids: over.ids.slice(0, 3) };
  const A = C.place(X, over), B = C.place(X, own), shared = C.shared(A, B);
  assert.strictEqual(shared.ids.length, 3); assert.strictEqual(shared.twice, true);
  const q = C.row(X, X.V.lfpr_women, A, B, { agg: AGG, popOf, field, year: null, shared }); assert.ok(q.r[0].moe > 0 && q.r[1].moe > 0); assert.strictEqual(q.m, null);
});

test('two districts of one chamber split a municipio and share nobody; a district and a region that overlap count it twice', () => {
  const p = pair('rd-5', 'rd-6').shared; assert.ok(p.ids.length > 0); assert.strictEqual(p.twice, false);
  assert.strictEqual(pair('rd-5', 'reg-capital').shared.twice, true);
  assert.strictEqual(pair('sd-1', 'rd-5').shared.twice, true);
});

test('the page\'s year is kept: a dataset without it is left out, never shown with another year', () => {
  const p = pair('ersv', 'reg-capital', 2020);
  for (const v of X.list()) { const r = p.row(v.key); assert.ok(!r || r.off || r.y === 2020, v.key); }
  assert.ok(X.list().some(v => { const r = p.row(v.key); return r && r.off; }));
});

test('a difference has its sign, percentage points between percentages, and no sign when it rounds to zero', () => {
  const pct = { key: 'poverty_pct', norm: 'value' }, usd = { key: 'median_hh_income', norm: 'value' };
  assert.strictEqual(C.diffText(X, pct, 2.44), '+2.4 pp'); assert.strictEqual(C.diffText(X, pct, -2.44), '−2.4 pp'); assert.strictEqual(C.diffText(X, pct, -0.01), '0.0 pp');
  assert.strictEqual(C.diffText(X, usd, -4899.4), '−$4,899');
});

test('the comparison is loaded on first use, with its Spanish, and stays in the address', () => {
  const html = read('site/profile.html'), js = read('site/js/profile.js');
  assert.ok(!html.includes('profile_compare.js') && html.includes('id="pVs"'));
  assert.match(js, /I18N\.load\('regioncompare'\)[\s\S]{0,120}core\/mapby\.js\?v=\d+[\s\S]{0,40}profile_compare\.js\?v=\d+/);
  assert.match(js, /searchParams\.set\('vs', P\.vs\.id\)/);
  const es = JSON.parse(read('i18n_src/es/regioncompare.json')), own = read('site/js/profile_compare.js');
  for (const k of own.matchAll(/\bTn\(\w+, '([^']+)'/g)) if (k[1] in es) assert.ok(Array.isArray(es[k[1]]) && es[k[1]].length === 2, 'one and other in Spanish: ' + k[1]);
  const mv = (f) => read(f).match(/core\/mapby\.js\?v=(\d+)/)[1]; assert.strictEqual(mv('site/js/profile.js'), mv('site/js/economy.js'), 'one version of core/mapby.js');
});

test('where they differ most: the difference over the standard deviation of the 78 municipios, largest first, no noise, no subject twice', () => {
  for (const [a, b] of [['ersv', 'reg-capital'], ['reg-sol-norte', 'reg-cordillera'], ['rd-5', 'rd-6']]) {
    const p = pair(a, b), rows = X.list().map(v => p.row(v.key)).filter(Boolean); rows.forEach(r => { r.dom = String(r.v.group).split(' · ')[0]; });
    const t = C.top(X, rows); assert.strictEqual(t.length, 10, a);
    t.forEach(({ r, z }, k) => {
      const xs = X.calc(r.L, r.y).slice(0, 78).filter(x => x != null), m = xs.reduce((s, x) => s + x, 0) / xs.length;
      near(z, Math.abs(r.d) / Math.sqrt(xs.reduce((s, x) => s + (x - m) ** 2, 0) / xs.length), r.v.key); assert.ok(xs.length >= 39, r.v.key);
      if (k) assert.ok(z <= t[k - 1].z, 'largest first');
      assert.ok(r.m == null || Math.abs(r.d) > r.m); if (r.v.type === 'count') assert.ok(Math.max(...r.r.map(x => x.value)) >= C.FEW, r.v.key);
      assert.ok(!r.v.noIsland && !r.v.noShare, r.v.key);
    });
    const topics = t.map(x => String(x.r.v.group).split(' · ')[1] || x.r.v.group); assert.strictEqual(new Set(topics).size, topics.length);
    for (const d of new Set(t.map(x => x.r.dom))) assert.ok(t.filter(x => x.r.dom === d).length <= 2, d);
    assert.deepStrictEqual(C.top(X, rows.slice().reverse()).map(x => x.z), t.map(x => x.z), 'the order of the datasets does not matter');
  }
});

test('a municipio beside a region: its own published figures, with their margins and no mark, and the figure a shaded map shows', () => {
  const g = X.geo.ids[X.placeIndex('Aguada')], i = X.geo.ids.indexOf(g), A = C.place(X, { id: g, kind: 'muni', ids: [g] }); assert.strictEqual(A.one, i);
  for (const id of ['reg-sol-norte', 'reg-capital']) {
    const p = pair(g, id), rows = X.list().map(v => p.row(v.key)).filter(Boolean), inside = id === 'reg-sol-norte'; assert.ok(rows.length > 400);
    for (const r of rows) {
      const own = X.calc(r.L0, r.y)[i]; if (own == null) { assert.strictEqual(r.r[0], null, r.v.key); continue; }
      assert.deepStrictEqual([r.r[0].value, r.r[0].how], [own, 'one'], r.v.key);
      const fair = (X.calc(r.L, r.y) || [])[i]; assert.strictEqual(r.c[0], fair == null || !isFinite(fair) ? null : fair, r.v.key);
      if (inside) assert.strictEqual(r.m, null, r.v.key + ': the municipio is in the region, so no margin for the difference');
    }
    if (!inside) assert.ok(rows.some(r => r.m != null));
    rows.forEach(r => { r.dom = String(r.v.group).split(' · ')[0]; });
    const t = C.top(X, rows); assert.ok(t.length >= 5); t.forEach(({ r }) => { if (r.v.type === 'count') assert.ok(r.r[0].value >= C.FEW, r.v.key); });
  }
  const js = read('site/js/profile.js'); assert.match(js, /ProfCompare\.render\(firstPlace\(\), P\.vs/); assert.match(js, /ProfCompare\.csv\(firstPlace\(\), P\.vs/);
});
