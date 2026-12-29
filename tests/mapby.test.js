// Tests for the map by region or district (decision 133, step 3b): site/js/core/mapby.js, the legend it feeds (core/stack.js) and the areas' files
// (data/geo/regions.json, data/geo/districts.json, data/geo/mapby.geojson). Run: node --test tests/mapby.test.js
// Every expected value is written here from the published series and the districts' weights, apart from mapby.js and profile_region.js.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

globalThis.fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const ROOT = path.join(__dirname, '..');
const core = (n) => require(path.join(ROOT, 'site', 'js', 'core', n + '.js'));
const readData = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, 'site', 'data', f), 'utf8'));
const engine = core('engine'), adapters = core('adapters'), mapby = core('mapby'), stack = core('stack'), classify = core('classify'), reliability = core('reliability');
const ProfRegion = require(path.join(ROOT, 'site', 'js', 'profile_region.js'));

function realEngine() {
  const E = engine.create(), muni = readData('municipalities.json'), meta = readData('meta.json');
  adapters.series(E, readData('economy_series.json'), readData('housing_series.json'), muni);
  adapters.tourism(E, muni, +((meta.generated_at || '').slice(0, 4)) || 2026);
  E.base = 2014;
  return E;
}
const E = realEngine(), PR = E.geo.pr;
const REG = readData('geo/regions.json').regions, DIS = readData('geo/districts.json').districts;
const idx = (g) => E.geo.ids.indexOf(g);
const KINDS = {
  tourism: REG.filter(r => r.kind === 'tourism').map(r => ({ id: r.id, name: r.name.en, ids: r.ids.map(idx), w: r.ids.map(() => 1) })),
  senate: DIS.filter(d => d.kind === 'senate').map(d => ({ id: d.id, name: d.name.en, ids: d.ids.map(idx), w: d.w })),
  house: DIS.filter(d => d.kind === 'house').map(d => ({ id: d.id, name: d.name.en, ids: d.ids.map(idx), w: d.w })),
};
const noun = (one, many) => ({ count: (n) => `${n} ${n === 1 ? one : many}`, word: many, the: 'the ' + many });
const layer = (key, norm, id = 1) => ({ ...E.makeLayer(key, 'fill', {}, []), id, norm: norm || E.makeLayer(key, 'fill', {}, []).norm });

test('the areas: 7 tourism regions, 8 senatorial and 40 representative districts, whose parts add up to each municipio once', () => {
  assert.deepStrictEqual(Object.fromEntries(Object.entries(KINDS).map(([k, u]) => [k, u.length])), { tourism: 7, senate: 8, house: 40 });
  for (const [k, us] of Object.entries(KINDS)) {
    assert.ok(us.every(u => u.ids.every(i => i >= 0 && i < PR) && u.ids.length === u.w.length), `${k}: every municipio of an area is a place of the engine`);
    const part = new Array(PR).fill(0); us.forEach(u => u.ids.forEach((i, j) => { part[i] += u.w[j]; }));
    // a municipio split between districts is shared by its residents' shares, which districts.json gives to 6 decimals
    assert.ok(part.every(x => Math.abs(x - 1) < 1e-4), `${k}: the parts of each of the 78 municipios add up to 1 (${part.map(x => x.toFixed(4)).filter(x => x !== '1.0000').join(', ')})`);
  }
  const g = readData('geo/mapby.geojson').features.map(f => f.properties.id).sort();
  assert.deepStrictEqual(g, [...KINDS.tourism.map(u => u.id), ...KINDS.senate.map(u => u.id)].sort(), 'mapby.geojson outlines each tourism region and senatorial district once');
  const h = readData('legislative_districts.geojson').features.map(f => f.properties.n).sort((p, q) => p - q);
  assert.deepStrictEqual(h, Array.from({ length: 40 }, (_, i) => i + 1), 'the representative districts are outlined in legislative_districts.geojson');
});

// an area's value, written from the series: Σ w·x for a count; Σ w·x / Σ w·d for a count over a base or a pooled rate; Σ w·pop·x / Σ w·pop for a rate of residents, and with the households for the income of households
function expected(L, y, u) {
  const at = (k, yy) => E.V[k].years[yy], { ids, w } = u, sw = (a) => ids.reduce((t, i, j) => (t == null || a[i] == null ? null : t + a[i] * w[j]), 0);
  const q = (n, d, k) => { const p = sw(n), r = sw(d); return p == null || !r ? null : k * p / r; };
  const pop = E.calc({ key: 'population', norm: 'value' }, E.resolve('population', y).y);
  switch (L.key + '/' + L.norm) {
    case 'qcew_jobs/value': case 'population/value': case 'jobs_naics_72/value': return sw(at(L.key, y));
    case 'jobs_naics_72/per1000': return q(at('jobs_naics_72', y), E.pop(y), 1000);
    case 'qcew_jobs/per1000': return q(at('qcew_jobs', y), E.pop(y), 1000);
    case 'population/perkm2': return q(at('population', y), E.geo.area, 1);
    case 'laus_unemp_rate/value': return q(at('laus_unemployed', y), at('laus_labor_force', y), 100);
    case 'poverty_pct/value': case 'median_hh_income/value': { const a = E.calc(L, y), b = L.key === 'poverty_pct' ? pop : at('households', E.resolve('households', y).y); if (ids.some(i => a[i] == null)) return null; return sw(a.map((x, i) => i < PR && x != null ? x * b[i] : null)) / sw(b); }
  }
  return undefined;
}
const CASES = [['jobs_naics_72', 'value'], ['jobs_naics_72', 'per1000'], ['qcew_jobs', 'value'], ['qcew_jobs', 'per1000'], ['population', 'value'], ['population', 'perkm2'], ['laus_unemp_rate', 'value'], ['poverty_pct', 'value'], ['median_hh_income', 'value']];

test('each area\'s value is the weighted sum, the pooled rate or the weighted average, and says how it was made', () => {
  let n = 0, nulls = 0;
  for (const [key, norm] of CASES) {
    assert.ok(E.V[key], key + ' is published');
    const L = layer(key, norm), y = E.resolve(key).y;
    for (const [k, us] of Object.entries(KINDS)) for (const u of us) {
      const want = expected(L, y, u), got = mapby.value(E, L, y, u.ids, u.w, { agg: ProfRegion.agg });
      if (want == null) { assert.strictEqual(got, null, `${key}/${norm} ${u.id}: a municipio without a value leaves the area without one`); nulls++; continue; }
      assert.ok(got && Math.abs(got.v - want) <= 1e-9 * Math.max(1, Math.abs(want)), `${key}/${norm} ${u.id}: ${got && got.v} = ${want}`);
      const split = u.w.some(x => x < 1), count = E.V[key].type === 'count';
      const how = count && norm === 'value' ? (split ? 'sum-split' : 'sum') : key === 'poverty_pct' ? 'avg' : key === 'median_hh_income' ? 'avg-base' : split ? 'pool-split' : 'pool';
      assert.strictEqual(got.how, how, `${key}/${norm} ${u.id}: made as ${how}`);
      n++;
    }
  }
  assert.ok(n > 300, `${n} area values checked`);
  assert.ok(nulls > 0, `${nulls} areas have no value because one of their municipios has none (jobs_naics_72 is withheld in some)`);
});

test('a count summed over the areas of each kind gives the island\'s total, and a percentile among municipios has no value by area', () => {
  for (const key of ['population', 'qcew_jobs']) {
    const L = layer(key, 'value'), y = E.resolve(key).y, isl = E.calc(L, y).slice(0, PR).reduce((t, x) => t + x, 0);
    for (const [k, us] of Object.entries(KINDS)) {
      const t = us.reduce((s, u) => s + mapby.value(E, L, y, u.ids, u.w, {}).v, 0);
      assert.ok(Math.abs(t - isl) / isl < 1e-5, `${key} by ${k}: ${t} = ${isl}`);
    }
  }
  const P = layer('poverty_pct', 'pctile'), U = mapby.engine(E, KINDS.house, { agg: ProfRegion.agg });
  assert.strictEqual(U.calc(P, E.resolve('poverty_pct').y), null, 'a percentile among the municipios has no meaning for a district');
});

test('the legend by area: one dataset counts its areas in its classes; two datasets cut thirds of the areas\' values and count areas, not municipalities', () => {
  for (const [k, us] of Object.entries(KINDS)) {
    const nn = noun(k + ' area', k + ' areas'), U = mapby.engine(E, us, { noun: nn, agg: ProfRegion.agg });
    const A = layer('poverty_pct', 'value', 1), B = layer('laus_unemp_rate', 'value', 2), ev0 = E.evaluate([A, B]);
    const As = { ...A, fixed: false }, Bs = { ...B, fixed: false }, ev = U.evaluateFrom([As, Bs], ev0);
    assert.strictEqual(ev[1].a.length, us.length + 1, `${k}: one value per area, and the island's`);
    assert.strictEqual(ev[1].a[us.length], ev0[1].a[PR], `${k}: the island keeps its own value`);
    // one dataset: the rows count the areas
    const one = stack.blocks(U, [As], { 1: ev[1] }, false, {})[0], rows = [...one.matchAll(/<div class="row"><span class="sw"[^>]*><\/span>[^<]*<small>(\d+)<\/small>/g)].map(m => +m[1]);
    assert.ok(rows.length >= 3, `${k}: the class rows are read`); assert.strictEqual(rows.reduce((t, x) => t + x, 0), us.length, `${k}: the classes hold the ${us.length} areas`);
    // two: thirds of the areas' values, written apart, and the grid counts sum to the areas with both values
    for (const [L, e] of [[As, ev[1]], [Bs, ev[2]]]) {
      const vals = e.a.slice(0, us.length).filter(x => x != null).sort((p, q) => p - q), o = U.out(L);
      assert.deepStrictEqual(U.gridBreaks(L, e.y).edges, classify.make(vals, { method: 'quantile', k: 3, div: o.div, center: o.center }).edges, `${k} ${L.key}: thirds of the areas' values`);
    }
    const two = stack.blocks(U, [As, Bs], ev, false, {})[0], cells = stack.bivCells(U, As, Bs, ev[1], ev[2]);
    const counts = [...two.matchAll(/data-ecbiv="\d,\d"[^>]*>(\d+)<\/button>/g)].map(m => +m[1]);
    assert.strictEqual(counts.reduce((t, x) => t + x, 0), cells.filter(Boolean).length, `${k}: the squares count the areas with both values`);
    assert.ok(two.includes(`the same number of ${k} areas`) && two.includes(`The numbers count the ${k} areas of each color`) && !/municipalit/.test(two), `${k}: the grid's notes name the areas, never municipalities`);
    assert.ok(!/class="row rel"/.test(two) && reliability.notes(U, As, ev[1]).every(r => r.kind === 'withheld'), `${k}: no area is hatched for a municipio's margin of error`);
    const colors = U.fillColors([As, Bs], ev); assert.strictEqual(colors.length, us.length, `${k}: one color per area`);
    const sel = stack.blocks(U, [As, Bs], ev, false, { biv: '2,2' })[0], want = us.filter((u, i) => cells[i] && cells[i].join() === '2,2').map(u => u.name);
    assert.ok(sel.includes(nn.count(want.length)) && want.every(nm => sel.includes(nm)), `${k}: a chosen square names its ${want.length} areas`);
  }
});
