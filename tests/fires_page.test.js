// "Satellite fire detections, month by month" of the Simulations page (site/js/fires_page.js; docs/simulations.md): its counts, colors and address.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
require(path.join(SITE, 'js', 'fires_page.js'));
const { color, counts, ranked, readHash, writeHash } = globalThis.FiresPage;
const D = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'fires_monthly.json'), 'utf8'));
const S = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'fires_series.json'), 'utf8'));
const sum = (a) => a.reduce((p, q) => p + q, 0);

test('all the years together are the sum of each one, and match the island counts of fires_series.json', () => {
  const all = counts(D, 0).map(sum);
  assert.deepStrictEqual(all, all.map((_, m) => sum(D.years.map(y => sum(counts(D, y)[m])))));
  assert.deepStrictEqual(all, all.map((_, m) => S.notes.by_month_pr_all_years[m + 1]));
  for (const y of D.years) assert.strictEqual(sum(counts(D, y).map(sum)), S.notes.per_year_pr[y]);
});

test('municipios are listed from the most detections, without the ones that have none', () => {
  const d = { geo: { ids: ['a', 'b', 'c'], names: ['Z', 'Y', 'X'] } };
  assert.deepStrictEqual(ranked(d, [2, 0, 5]).map(r => r.name), ['X', 'Z']);
});

test('no color for no detections, and a darker class as they grow', () => {
  assert.strictEqual(color(0), null);
  assert.strictEqual(new Set([1, 3, 6, 15].map(color)).size, 4);
  assert.deepStrictEqual([color(2), color(5), color(14), color(69)], [color(1), color(3), color(6), color(15)]);
});

test('the address keeps the month and the year beside the other sections, and ignores anything else', () => {
  const h = writeHash('#c=3&x=-66.7,18.3&f=1&fm=2&fy=2019', { month: 4, year: 0 });
  assert.strictEqual(h, 'c=3&x=-66.7,18.3&f=1&fm=4');
  assert.deepStrictEqual(readHash('#fm=4&fy=2024', D.years), { month: 4, year: 2024 });
  assert.deepStrictEqual(readHash('#fm=13&fy=1999', D.years), { month: 1, year: 0 });
});
