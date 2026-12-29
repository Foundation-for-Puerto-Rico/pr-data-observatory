// Tests for "Where all conditions hold" (decision 132, step 5; site/js/sidebyside.js, docs/side-by-side.md), on the real published series. The module is a page
// script (it reads the Economy tab's EC and the engine E), so it runs here in a sandbox with the engine, the classes and the small maps it uses.
//  - for 300 random sets of two to four datasets, each with a condition or none, the municipios the combined map names are exactly those a direct comparison
//    finds (above the grid's upper limit, at most its lower limit, above or below the Puerto Rico value), and its counts and colors agree;
//  - the words of each condition carry its limit, and a dataset without a value for the whole island offers no "Puerto Rico" condition;
//  - the link's codes (sw=) follow the maps' order;
//  - with a region of whole municipios (decision 133, step 3a): the region's value is the sum over the sum, the pooled rate or the weighted average, written apart
//    here for each of the 8 regions; for 300 random sets of conditions with a random region, above / below it, and the groups cut within it or not, the municipios
//    named are those a direct comparison finds, and the ones outside the region are left out when the groups are cut within it.
// Run: node --test tests/sidebyside.test.js
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

globalThis.fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });   // the page's fmt, in English
const core = (n) => require(path.join(__dirname, '..', 'site', 'js', 'core', n + '.js'));
const readData = (f) => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', f), 'utf8'));
const engine = core('engine'), adapters = core('adapters'), classify = core('classify'), minimap = core('minimap'), normalize = core('normalize');
const SRC = fs.readFileSync(path.join(__dirname, '..', 'site', 'js', 'sidebyside.js'), 'utf8');
const AGG = fs.readFileSync(path.join(__dirname, '..', 'site', 'js', 'profile_region.js'), 'utf8');   // the regional profile's rules, which the module loads on first use

const E = engine.create(), muni = readData('municipalities.json');
adapters.series(E, readData('economy_series.json'), readData('housing_series.json'), muni);
adapters.tourism(E, muni, 2026);
const PR = E.geo.pr, NM = E.geo.names, REGIONS = readData('geo/regions.json').regions;
const regionOf = (r) => (r ? { id: r.id, name: r.name.en, idx: new Set(r.ids.map(g => E.geo.ids.indexOf(g))) } : null);
const P = minimap.project(readData('municipios.geojson'), NM.slice(0, PR), 600);

const T = (s, o) => String(s).replace(/\{(\w+)\}/g, (m, k) => (o && k in o ? o[k] : m));
const Tn = (n, one, other, o) => T(n === 1 ? one : other, { n, ...o });
const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

let seq = 0;
function page(specs, region = null) {   // the Economy tab with these layers ([key, norm]) and the side-by-side module loaded over it; region: the one picked in Reference
  const layers = specs.map(([key, norm]) => ({ ...E.makeLayer(key, 'fill', { norm }, []), id: ++seq }));
  E.gridClasses(layers);   // as economy.js does: the grid's groups are of the year shown
  const EC = { V: E.V, NM, PR, eval: E.evaluate(layers), sideCond: {}, layers };
  const ctx = vm.createContext({ EC, E, Core: { classify, minimap, adapters, normalize, stack: core('stack') }, T, Tn, esc, S: { muni }, ecRegion: () => region, isMobile: () => false, ecFmt: (M, x) => E.fmt(M, x) });
  vm.runInContext(AGG, ctx, { filename: 'profile_region.js' }); vm.runInContext(SRC, ctx, { filename: 'sidebyside.js' });
  return { ctx, EC, layers };
}

// what a direct comparison finds, written apart from the module: a group's limits read as the grid's legend reads them ("up to", "above")
function expected(EC, layers, conds, rv = () => null) {
  const met = [], none = [], out = [];
  for (let i = 0; i < PR; i++) {
    if (E.within && !E.within.idx.has(i)) { out.push(i); continue; }
    const r = layers.map((L, k) => {
      const c = conds[k]; if (!c) return true;
      const ev = EC.eval[L.id], v = ev.a[i]; if (v == null || !Number.isFinite(v)) return null;
      if (c === 'gt' || c === 'lt') { const pr = ev.a[PR]; return pr == null ? null : c === 'gt' ? v > pr : v < pr; }
      if (c === 'rg' || c === 'rl') { const r = rv(L); return r == null ? null : c === 'rg' ? v > r : v < r; }
      const e = E.gridBreaks(L, ev.y).edges;
      return c === 'hi' ? v > e[2] : v <= e[1];
    });
    if (r.some(x => x == null)) none.push(i); else if (r.every(Boolean)) met.push(i);
  }
  return { met, none, out };
}

let s0 = 20261210; const rnd = () => { s0 |= 0; s0 = s0 + 0x6D2B79F5 | 0; let t = Math.imul(s0 ^ s0 >>> 15, 1 | s0); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };   // mulberry32
const POOL = [['poverty_pct', 'value'], ['laus_unemp_rate', 'value'], ['qcew_jobs', 'per1000'], ['median_hh_income', 'value'], ['per_capita_income', 'value'], ['gov_job_share_pct', 'value'], ['qcew_avg_pay', 'value'], ['jobs_naics_72', 'per1000'], ['ptax_real_rate', 'value']];

test('where all conditions hold: the municipios named are those a direct comparison finds, for 300 random sets of conditions', () => {
  const seen = new Set();
  for (let t = 0; t < 300; t++) {
    const n = 2 + Math.floor(rnd() * 3), pick = [...POOL].sort(() => rnd() - .5).slice(0, n).filter(([k]) => E.V[k]);
    const { ctx, EC, layers } = page(pick);
    const conds = layers.map(() => [null, 'hi', 'lo', 'gt', 'lt'][Math.floor(rnd() * 5)]);
    if (!conds.some(Boolean)) conds[0] = 'hi';
    layers.forEach((L, k) => { if (conds[k]) EC.sideCond[L.id] = conds[k]; });
    const html = ctx.sbsWhere(layers, P, null), want = expected(EC, layers, conds);
    const named = [...html.matchAll(/data-pick="(\d+)"/g)].map(m => +m[1]);
    assert.deepStrictEqual(named, want.met, `${pick.map(p => p[0])} ${conds}`);
    const rows = [...html.matchAll(/<div class="row"><span class="sw[^"]*"[^>]*><\/span>([^<]+)<small>(\d+)<\/small>/g)].map(m => [m[1], +m[2]]);
    assert.deepStrictEqual(rows.slice(0, 2).map(r => r[1]), [want.met.length, PR - want.met.length - want.none.length], 'meets, does not');
    assert.strictEqual(rows.some(r => r[0] === 'No value for one of the datasets'), want.none.length > 0);
    assert.strictEqual((html.match(/fill="#3b4994"/g) || []).length, want.met.length, 'one color for the municipios that meet every condition');
    assert.match(html, new RegExp(`<b>${want.met.length} of ${PR} municipalit`));
    assert.strictEqual(EC.sideSw, conds.map(c => c || '-').join('.'), 'the link names each map\'s condition, in their order');
    seen.add(want.met.length === 0 ? 'none met' : want.met.length === PR - want.none.length ? 'all met' : 'some met');
    if (want.none.length) seen.add('some without a value');
  }
  assert.ok(seen.has('none met') && seen.has('some met') && seen.has('some without a value'), [...seen].join(', '));
});

test('where all conditions hold: each condition says its limit; no Puerto Rico condition without an island value; no condition, no map', () => {
  const { ctx, EC, layers } = page([['poverty_pct', 'value'], ['ptax_real_rate', 'value']]);
  const [pov, tax] = layers, e = E.gridBreaks(pov, EC.eval[pov.id].y).edges, f = (x) => E.fmt(pov, x, true);
  assert.strictEqual(ctx.sbsCondLabel(pov, 'hi'), `High: above ${f(e[2])}`);
  assert.strictEqual(ctx.sbsCondLabel(pov, 'lo'), classify.single(E.gridBreaks(pov, EC.eval[pov.id].y), 0) ? `Low: ${f(e[0])}` : `Low: up to ${f(e[1])}`);
  assert.strictEqual(ctx.sbsCondLabel(pov, 'gt'), `Above Puerto Rico (${f(EC.eval[pov.id].a[PR])})`);
  assert.ok(E.V.ptax_real_rate.noIsland && EC.eval[tax.id].a[PR] == null, 'the property tax rate has no value for the whole island');
  assert.strictEqual(ctx.sbsCondLabel(tax, 'lt'), 'Below Puerto Rico');
  for (let i = 0; i < PR; i++) assert.strictEqual(ctx.sbsCondOk(tax, 'gt', i), null, 'above Puerto Rico cannot be met without an island value');
  const ev = EC.eval[pov.id], kept = ev.a; ev.a = kept.slice(); ev.a[7] = ev.a[PR];   // a municipio exactly at the island's value is neither above nor below it
  assert.deepStrictEqual([ctx.sbsCondOk(pov, 'gt', 7), ctx.sbsCondOk(pov, 'lt', 7)], [false, false]);
  ev.a[7] = E.gridBreaks(pov, ev.y).edges[2];   // and a value on the upper limit is not high: a value on a limit is in the lower group, as in the grid
  assert.strictEqual(ctx.sbsCondOk(pov, 'hi', 7), false); ev.a = kept;
  const html = ctx.sbsWhere(layers, P, null);
  assert.match(html, /class="sbs-hint"/); assert.ok(!html.includes('sbs-where'), 'no condition: a hint, no extra map');
  assert.strictEqual(EC.sideSw, '', 'and no sw= in the link');
  EC.sideCond[pov.id] = 'hi';
  const one = ctx.sbsWhere(layers, P, 5);
  assert.match(one, /<h3 id="sbsWhereT">Where the condition holds<\/h3>/);
  assert.match(one, /<path [^>]*data-i="5"/); assert.strictEqual((one.match(/stroke-width="2.2"/g) || []).length, 1, 'the place picked out is outlined in this map too');
});

// the region's value, written apart from the module and from profile_region.js: what each method means, on the published series
function regionValue(L, y, idx) {
  const ids = [...idx], sum = (a) => ids.reduce((t, i) => (t == null || a[i] == null ? null : t + a[i]), 0), at = (k, yy) => E.V[k].years[yy];
  const q = (n, d, k) => { const p = sum(n), r = sum(d); return p == null || !r ? null : { v: k * p / r, est: false }; };   // left out when a municipio has no value, as the profile does
  const pop = E.calc({ key: 'population', norm: 'value' }, E.resolve('population', y).y);
  switch (L.key + '/' + L.norm) {
    case 'qcew_jobs/per1000': return q(at('qcew_jobs', y), E.pop(y), 1000);   // a count per 1,000 residents: the sum over the sum
    case 'jobs_naics_72/per1000': return q(at('jobs_naics_72', y), E.pop(y), 1000);
    case 'laus_unemp_rate/value': return q(at('laus_unemployed', y), at('laus_labor_force', y), 100);   // the unemployed over the labor force
    case 'gov_job_share_pct/value': return q(at('qcew_gov_jobs', y), at('qcew_jobs', y), 100);
    case 'qcew_avg_pay/value': { const r = q(at('qcew_wages', y), at('qcew_jobs', y), 1); return r && { v: r.v * (L.real ? E.cpiFactor(y) : 1), est: false }; }   // the wages over the jobs, in dollars of one year when the map shows them so
    case 'poverty_pct/value': case 'ptax_real_rate/value':   // a rate with no published parts: the average weighted by what it is about, an estimate
    case 'median_hh_income/value': case 'per_capita_income/value': {
      const a = E.calc(L, y), k = { 'ptax_real_rate': 'ptax_real_taxable_value', 'median_hh_income': 'households' }[L.key], b = k ? at(k, E.resolve(k, y).y) : pop; if (ids.some(i => a[i] == null)) return null;
      return { v: ids.reduce((t, i) => t + a[i] * b[i], 0) / sum(b), est: true };
    }
  }
  return undefined;
}

test('above / below the region: its value is the sum over the sum, the pooled rate or the weighted average (≈), in each of the 8 regions', () => {
  let n = 0; const seenNull = new Set();
  for (const r of REGIONS) {
    const R = regionOf(r), { ctx, EC, layers } = page(POOL.filter(([k]) => E.V[k]), R);
    for (const L of layers) {
      const want = regionValue(L, EC.eval[L.id].y, R.idx); if (want === undefined) continue;
      const got = ctx.sbsRegionValue(L);
      if (want === null) { assert.strictEqual(got, null, `${r.id} ${L.key}: a municipio without a value leaves the region without one`); seenNull.add(L.key); n++; continue; }
      assert.ok(got && Math.abs(got.v - want.v) <= 1e-9 * Math.max(1, Math.abs(want.v)), `${r.id} ${L.key}/${L.norm}: ${got && got.v} vs ${want.v}`);
      assert.strictEqual(got.est, want.est, `${r.id} ${L.key}: an estimate is marked`);
      assert.strictEqual(ctx.sbsCondLabel(L, 'rg'), `Above ${R.name} (${want.est ? '≈ ' : ''}${E.fmt(L, want.v, true)})`);
      n++;
    }
    const [jobs] = page([['qcew_jobs', 'value']], R).layers, p2 = page([['qcew_jobs', 'value']], R);
    assert.strictEqual(p2.ctx.sbsRegionValue(p2.layers[0]), null, `${r.id}: a count itself has no region value a municipio compares with`);
    assert.ok(jobs && p2.ctx.sbsCell(p2.layers[0], 0, P, null, false).includes('<option value="rg" disabled>'), 'so its "above the region" is offered, not chosen');
  }
  assert.strictEqual(n, REGIONS.length * 9, 'nine datasets in each region');
  assert.ok(seenNull.size >= 1 && seenNull.size < 9, `some regions miss a value of ${[...seenNull]}; most datasets have one everywhere`);
  const { ctx, layers } = page([['poverty_pct', 'value']]);
  assert.ok(!ctx.sbsCell(layers[0], 0, P, null, false).includes('value="rg"'), 'no region picked: no region condition');
  const R = regionOf(REGIONS[0]), t = page([['poverty_pct', 'value']], R), pov = t.layers[0], ev = t.EC.eval[pov.id], k = [...Array(PR).keys()].find(i => !R.idx.has(i));
  const r = t.ctx.sbsRegionValue(pov).v, kept = ev.a; ev.a = kept.slice(); ev.a[k] = r;   // a municipio exactly at the region's value is neither above nor below it
  assert.deepStrictEqual([t.ctx.sbsCondOk(pov, 'rg', k), t.ctx.sbsCondOk(pov, 'rl', k)], [false, false]);
  ev.a[k] = r + 1e-9; assert.deepStrictEqual([t.ctx.sbsCondOk(pov, 'rg', k), t.ctx.sbsCondOk(pov, 'rl', k)], [true, false]); ev.a = kept;
});

test('above / below the region, and the groups cut within it: the municipios named are those a direct comparison finds, for 300 random sets', () => {
  const seen = new Set();
  try {
    for (let t = 0; t < 300; t++) {
      const r = REGIONS[Math.floor(rnd() * REGIONS.length)], R = regionOf(r), inside = rnd() < .5;
      const n = 2 + Math.floor(rnd() * 3), pick = [...POOL].sort(() => rnd() - .5).slice(0, n).filter(([k]) => E.V[k]);
      E.within = inside ? R : null;
      const { ctx, EC, layers } = page(pick, R);
      const conds = layers.map(() => [null, 'hi', 'lo', 'gt', 'lt', 'rg', 'rl', 'rg', 'rl'][Math.floor(rnd() * 9)]);
      if (!conds.some(c => c === 'rg' || c === 'rl')) conds[0] = rnd() < .5 ? 'rg' : 'rl';
      layers.forEach((L, k) => { if (conds[k]) EC.sideCond[L.id] = conds[k]; });
      const html = ctx.sbsWhere(layers, P, null), want = expected(EC, layers, conds, (L) => { const x = regionValue(L, EC.eval[L.id].y, R.idx); return x ? x.v : null; });
      const named = [...html.matchAll(/data-pick="(\d+)"/g)].map(m => +m[1]);
      assert.deepStrictEqual(named, want.met, `${r.id} within=${inside} ${pick.map(p => p[0])} ${conds}`);
      assert.strictEqual(want.out.length, inside ? PR - R.idx.size : 0);
      if (inside) {
        assert.ok(named.every(i => R.idx.has(i)), 'only the region\'s municipios can meet the conditions');
        assert.ok(html.includes(`Outside ${R.name}: no group<small>${want.out.length}</small>`) && html.includes(`The thirds are cut within ${R.name}, from its ${R.idx.size} municipalities.`));
        assert.strictEqual((html.match(/fill="#F4F4F4"/g) || []).length, want.out.length, 'the rest of the island in the outside color');
      } else assert.ok(!html.includes('Outside '), 'groups of all Puerto Rico: nothing is outside');
      assert.match(html, new RegExp(`<b>${want.met.length} of ${PR - want.out.length} municipalit`));
      assert.ok(html.includes(`Above or below ${R.name} compares with the value of the region`), 'the note says how the region\'s value is made');
      assert.strictEqual(EC.sideSw, conds.map(c => c || '-').join('.'));
      seen.add((inside ? 'within, ' : 'island, ') + (want.met.length ? 'some met' : 'none met'));
    }
  } finally { E.within = null; }
  assert.strictEqual(seen.size, 4, [...seen].join(' | '));
});
