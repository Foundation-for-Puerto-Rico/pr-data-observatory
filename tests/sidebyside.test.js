// Tests for "Where all conditions hold" (decision 132, step 5; site/js/sidebyside.js, docs/side-by-side.md), on the real published series. The module is a page
// script (it reads the Economy tab's EC and the engine E), so it runs here in a sandbox with the engine, the classes and the small maps it uses.
//  - for 300 random sets of two to four datasets, each with a condition or none, the municipios the combined map names are exactly those a direct comparison
//    finds (above the grid's upper limit, at most its lower limit, above or below the Puerto Rico value), and its counts and colors agree;
//  - the words of each condition carry its limit, and a dataset without a value for the whole island offers no "Puerto Rico" condition;
//  - the link's codes (sw=) follow the maps' order.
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
const engine = core('engine'), adapters = core('adapters'), classify = core('classify'), minimap = core('minimap');
const SRC = fs.readFileSync(path.join(__dirname, '..', 'site', 'js', 'sidebyside.js'), 'utf8');

const E = engine.create(), muni = readData('municipalities.json');
adapters.series(E, readData('economy_series.json'), readData('housing_series.json'), muni);
adapters.tourism(E, muni, 2026);
const PR = E.geo.pr, NM = E.geo.names;
const P = minimap.project(readData('municipios.geojson'), NM.slice(0, PR), 600);

const T = (s, o) => String(s).replace(/\{(\w+)\}/g, (m, k) => (o && k in o ? o[k] : m));
const Tn = (n, one, other, o) => T(n === 1 ? one : other, { n, ...o });
const esc = (s) => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

let seq = 0;
function page(specs) {   // the Economy tab with these layers ([key, norm]) and the side-by-side module loaded over it
  const layers = specs.map(([key, norm]) => ({ ...E.makeLayer(key, 'fill', { norm }, []), id: ++seq }));
  const EC = { V: E.V, NM, PR, eval: E.evaluate(layers), sideCond: {}, layers };
  const ctx = vm.createContext({ EC, E, Core: { classify, minimap }, T, Tn, esc });
  vm.runInContext(SRC, ctx, { filename: 'sidebyside.js' });
  return { ctx, EC, layers };
}

// what a direct comparison finds, written apart from the module: a group's limits read as the grid's legend reads them ("up to", "above")
function expected(EC, layers, conds) {
  const met = [], none = [];
  for (let i = 0; i < PR; i++) {
    const r = layers.map((L, k) => {
      const c = conds[k]; if (!c) return true;
      const ev = EC.eval[L.id], v = ev.a[i]; if (v == null || !Number.isFinite(v)) return null;
      if (c === 'gt' || c === 'lt') { const pr = ev.a[PR]; return pr == null ? null : c === 'gt' ? v > pr : v < pr; }
      const e = E.gridBreaks(L, ev.y).edges;
      return c === 'hi' ? v > e[2] : v <= e[1];
    });
    if (r.some(x => x == null)) none.push(i); else if (r.every(Boolean)) met.push(i);
  }
  return { met, none };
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
