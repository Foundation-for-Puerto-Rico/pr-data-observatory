// The averages of regions and districts (site/js/profile_region.js POOL, LAND, RES2020, BASE and NONE; docs/regions.md). The method that makes a region's value must give the
// published value of Puerto Rico when the "region" is the 78 municipios; a weight that has nothing to do with the figure (residents for the pay of jobs) does not.
// Run: node --test tests/region_averages.test.js   (python -m unittest tests.test_core_js runs it too)
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..'), DATA = path.join(ROOT, 'site', 'data'), read = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
const core = (n) => require(path.join(ROOT, 'site', 'js', 'core', n + '.js'));
global.Core = Object.fromEntries(['text', 'normalize', 'engine', 'adapters', 'datasets', 'mapby'].map(n => [n, core(n)]));
const R = require(path.join(ROOT, 'site', 'js', 'profile_region.js')), X = Core.engine.create(), muni = read('municipalities.json');
Core.datasets.apply(X, Object.fromEntries(Core.datasets.FILES.map(f => [f.name, read(f.file)])), muni, 2026);
const PR = X.geo.pr, ALL = [...Array(PR).keys()], field = (i, f) => { const m = muni[X.geo.names[i]]; return m && m[f] != null ? m[f] : null; };
const W = (y) => ({ pop: X.calc({ key: 'population', norm: 'value' }, X.resolve('population', y).y), field });
const at = (g) => X.geo.ids.indexOf(g), REG = read('geo/regions.json').regions;

// a rate whose average over the 78 is more than 2% from the published value of Puerto Rico, with the reason it is still shown (≈) and how far it may be
const FAR = {
  median_hh_income: 5, median_owner_income: 5, max_affordable_loan: 5, median_home_value: 5, median_owner_costs_no_mortgage: 8,   // the average of medians is not the median of all
  gini: 5,                    // inequality between municipios is not in any of their values
  rental_vacancy_pct: 4,      // its base also counts the empty homes for rent
  veg_ndvi_med: 5,            // the median of the land, not its average
  hpsa_pc_met: 5, hpsa_mh_met: 3,   // the need met in the designated part of each municipio
  netmig_30_44_pct: 3, netmig_45_64_pct: 8, netmig_65_plus_pct: 8,   // a share of the people of one age; the values are near zero
  deaths_lung_rate: 3,        // a rate adjusted for age
  lfpr_gap: 3,                // the difference of two rates with different bases
};

test('every rate, median and level: its method over the 78 municipios gives the published value of Puerto Rico', () => {
  let n = 0; const far = new Set();
  for (const v of X.list()) {
    if (v.type === 'count' || v.type === 'total$' || R.NONE.has(v.key)) continue;
    const r = X.values(v.key, {}); if (!r || r.values[PR] == null) continue;   // a score with no value for Puerto Rico cannot be checked
    const have = ALL.filter(i => r.values[i] != null), p = r.values[PR]; if (!have.length) continue;
    const got = R.agg(X, v, have, r.year, W(r.year));
    assert.ok(got, `${v.key}: a value over the ${have.length} municipios that have one`);
    const off = Math.abs(got.value - p), step = 10 ** -(v.d || 0);   // step: the published value is rounded
    n++;
    if (off <= Math.max(.02 * Math.abs(p), step)) continue;
    far.add(v.key);
    assert.ok(FAR[v.key], `${v.key} (${got.how}): ${got.value} vs ${p} published, ${(100 * off / Math.abs(p)).toFixed(1)}% off. Give it its base (BASE), its pair (POOL) or no value (NONE)`);
    assert.ok(100 * off / Math.abs(p) <= FAR[v.key], `${v.key}: ${(100 * off / Math.abs(p)).toFixed(1)}% off, more than the ${FAR[v.key]}% explained`);
  }
  assert.ok(n > 200, `${n} rates checked`);
  assert.deepStrictEqual(Object.keys(FAR).filter(k => !far.has(k)), [], 'an exception that is no longer needed is taken off the list');
});

test('every pooled pair gives the published rate in each municipio and in Puerto Rico, to its rounding', () => {
  for (const [k, [n, d, by = 100]] of Object.entries(R.POOL)) {
    const v = X.V[k]; assert.ok(v && X.V[n] && X.V[d], `${k}: the datasets of its pair exist`);
    const r = X.values(k, {}), a = X.calc({ key: n, norm: 'value' }, r.year), b = X.calc({ key: d, norm: 'value' }, r.year); assert.ok(a && b, `${k}: its parts have the year ${r.year}`);
    let seen = 0, bad = 0;
    for (const i of [...ALL, PR]) {
      if (r.values[i] == null || a[i] == null || !b[i]) continue;
      seen++; if (Math.abs(by * a[i] / b[i] - r.values[i]) > Math.max(.6 * 10 ** -(v.d || 0), .001 * Math.abs(r.values[i]))) bad++;
    }
    assert.ok(seen > 30 && bad === 0, `${k}: ${bad} of ${seen} areas differ`);
  }
});

test('the keys of the tables are datasets, each in one table', () => {
  const none = [...R.NONE], base = Object.keys(R.BASE), pool = Object.keys(R.POOL);
  for (const k of [...none, ...base, ...pool]) assert.ok(X.V[k], `${k} is a dataset`);
  for (const b of new Set(Object.values(R.BASE))) assert.ok(['renters', 'owners', 'trees'].includes(b) || X.V[b].type === 'count' || X.V[b].type === 'total$', `${b}: a base is a count or a total`);
  const all = [...none, ...base, ...pool, ...X.list().map(v => v.key).filter(k => R.LAND.test(k))];
  assert.deepStrictEqual(all.filter((k, i) => all.indexOf(k) !== i), [], 'no dataset has two methods');
});

test('average pay and poor bridges: the Eastern Region, from the published wages, jobs and bridges', () => {
  const ersv = REG.find(r => r.id === 'ersv').ids.map(at), rest = ALL.filter(i => !ersv.includes(i));
  for (const [k, n, d, by] of [['qcew_avg_pay', 'qcew_wages', 'qcew_jobs', 1], ['bridges_poor_pct', 'bridges_poor', 'bridges', 100]]) {
    const y = X.resolve(k).y, sum = (key, ids) => { const a = X.calc({ key, norm: 'value' }, y); return ids.reduce((t, i) => t + a[i], 0); };
    for (const ids of [ersv, rest]) { const r = R.agg(X, X.V[k], ids, y, W(y)), want = by * sum(n, ids) / sum(d, ids); assert.ok(Math.abs(r.value - want) < 1e-9 * want && r.how === 'pool', `${k}: ${r.value} = ${want}`); }
  }
  const y = X.resolve('qcew_avg_pay').y, pay = (ids) => R.agg(X, X.V.qcew_avg_pay, ids, y, W(y)).value;
  assert.ok(pay(ersv) < pay(rest), 'pay per job is lower in the Eastern Region than in the rest of Puerto Rico');   // the average by residents said the opposite
});

test('what no sum or average can give has no value for a region, and one thing counted in several municipios is why', () => {
  const ersv = REG.find(r => r.id === 'ersv').ids.map(at);
  for (const k of R.NONE) { const y = X.resolve(k).y; assert.strictEqual(R.agg(X, X.V[k], ersv, y, W(y)), null, k);
    for (const norm of ['value', 'per1000', 'sharePR', 'index']) assert.strictEqual(Core.mapby.value(X, { key: k, norm }, y, ersv, null, { agg: R.agg, field }), null, `${k}/${norm}: nor on the map by region, or beside another place`); }
  const more = [];   // a count whose municipios add up to more than Puerto Rico has
  for (const v of X.list()) {
    if (v.type !== 'count') continue;
    const r = X.values(v.key, {}); if (!r || r.values[PR] == null) continue;
    const s = ALL.reduce((t, i) => t + (r.values[i] || 0), 0); if (r.values[PR] > 0 && s > r.values[PR] * 1.005 + 1) more.push(v.key);
  }
  assert.deepStrictEqual(more.filter(k => !R.NONE.has(k)), [], 'a new count like these goes in NONE');
});
