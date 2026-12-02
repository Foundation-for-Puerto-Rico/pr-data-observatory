// The Visitor economy page (visitor-economy.html, js/visitor_economy.js): its arithmetic, and that the page and the data agree.
//   node --test tests/visitor_economy.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
require(path.join(SITE, 'js', 'visitor_economy.js'));
const V = globalThis.VisitorEconomy;
const D = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'visitor_economy.json'), 'utf8'));
const html = fs.readFileSync(path.join(SITE, 'visitor-economy.html'), 'utf8');

test('compact figures', () => {
  assert.strictEqual(V.compact(7816819723, true), '$7.82 B');
  assert.strictEqual(V.compact(410543631, true), '$411 M');
  assert.strictEqual(V.compact(5655095), '5.66 M');
  assert.strictEqual(V.compact(27951231), '28.0 M');
  assert.strictEqual(V.compact(312292), '312 K');
  assert.strictEqual(V.compact(499.17, true), '$499.17');
  assert.strictEqual(V.compact(null), '—');
});

test('change, shares and the projection', () => {
  assert.ok(Math.abs(V.change(100, 103) - 0.03) < 1e-12);
  assert.strictEqual(V.change(0, 5), null);
  assert.strictEqual(V.change(null, 5), null);
  assert.strictEqual(V.signed(0.032), '+3.2%');
  assert.strictEqual(V.signed(-0.015), '−1.5%');
  const p = V.project(2026, 100, 0.1, 2028);
  assert.deepStrictEqual(p.map(r => r[0]), [2027, 2028]);
  assert.ok(Math.abs(p[1][1] - 121) < 1e-9);
  const cube = { categories: ['A', 'B', 'CRUISE', 'TOTAL'], values: { 2026: { m: { A: 60, B: 20, CRUISE: 20, TOTAL: 80 }, visitor_spend_total: { A: 900, CRUISE: 100, TOTAL: 1000 }, total_unique_visitor_nights: { TOTAL: 9 } } } };
  assert.deepStrictEqual(V.shares(cube, '2026', 'm').map(r => [r[0], r[2]]), [['A', 0.6], ['B', 0.2], ['CRUISE', 0.2]], 'shares are of the groups shown, which add to 1');
  assert.deepStrictEqual(V.shares(cube, '2026', 'm', { CRUISE: 1 }).map(r => [r[0], r[2]]), [['A', 0.75], ['B', 0.25]]);
  assert.strictEqual(V.daily(cube, '2026'), 100, 'spending without cruise passengers, over visitor nights');
  assert.deepStrictEqual(V.niceTop(6.6e6), { top: 8e6, step: 2e6 });
});

test('the data file: lodging types add to the total, and every group and figure has a name', () => {
  const known = new Set(V.METRIC.flatMap(g => g[1].map(m => m[0])));
  for (const cube of [D.annual, D.region]) {
    for (const y of cube.years) {
      const s = cube.values[y].visitor_spend_total, parts = Object.keys(s).filter(k => k !== 'TOTAL').reduce((a, k) => a + s[k], 0);
      assert.ok(Math.abs(parts - s.TOTAL) <= 0.005 * s.TOTAL, `${y}: ${parts} vs ${s.TOTAL}`);
      const sh = V.shares(cube, String(y), 'visitor_spend_total').reduce((a, r) => a + r[2], 0);
      assert.ok(Math.abs(sh - 1) < 1e-9);
      for (const m of Object.keys(cube.values[y])) assert.ok(known.has(m), m);
    }
    for (const c of cube.categories) assert.ok(V.CAT[c], c);
  }
  assert.ok(D.trend.growth_visitors.length && D.trend.growth_spend.length);
  assert.strictEqual(D.trend.base[0], D.annual.years[D.annual.years.length - 1], 'the projection starts at the latest year of the model');
});

test('the page: its containers, and the held section stays hidden', () => {
  for (const id of ['veYear', 'veTiles', 'veNow', 'veGv', 'veGs', 'veTrend', 'veTrendRead', 'veTrendTable', 'veSplit', 'veSplitV', 'veDaily', 'veMatrix', 'veRegTiles', 'veRegSplit', 'veRegShare', 'veRegMatrix', 'veJobTiles', 'veJobs', 'veMult', 'veMultTable', 'veGdpTiles', 'veGdp'])
    assert.match(html, new RegExp(`id="${id}"`), id);
  assert.match(html, /<section class="block" id="gdp" hidden>/, 'GDP and GNI: hidden until the data file carries it');
  assert.match(html, /<a href="#gdp" hidden>/);
  assert.deepStrictEqual(D.held, ['gdp_gni']);
  assert.ok(!('gdp_gni' in D));
  assert.match(html, /<meta name="robots" content="noindex, nofollow">/);
  assert.doesNotMatch(html, /Xotelo|RapidAPI/i, 'the page names no collection service');
});
