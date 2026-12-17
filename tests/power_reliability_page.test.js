// The Electric service reliability page's arithmetic (site/js/power_reliability_page.js) and the part of data/energy.json it reads (energy_series.py, block
// "saidi"): the fiscal year and its month, the page's shape of the data, the months in order with one value each, the 16 districts with the three of the
// east, the grid's split into distribution and transmission, and the EIA-861 figures section 4 compares with.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

globalThis.T = (s) => s;
require(path.join(__dirname, '..', 'site', 'js', 'power_reliability_page.js'));
const { fy, fyIdx, shape } = globalThis.PowerPage;
const S = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', 'energy.json'), 'utf8')).saidi;
const D = shape(S);

test('a fiscal year runs July to June and is named by the year it ends', () => {
  assert.strictEqual(fy('2025-07'), 2026);
  assert.strictEqual(fy('2026-06'), 2026);
  assert.strictEqual(fy('2026-07'), 2027);
  assert.deepStrictEqual(['2025-07', '2025-12', '2026-01', '2026-06'].map(fyIdx), [0, 5, 6, 11]);
});

test('the months run one after another from June 2021, and every series has one value per month', () => {
  assert.strictEqual(D.months[0], '2021-06', 'the page says June 2021 (make_page.py checks it too)');
  for (let i = 1; i < D.months.length; i++) {
    const [y, m] = D.months[i - 1].split('-').map(Number), next = m === 12 ? `${y + 1}-01` : `${y}-${String(m + 1).padStart(2, '0')}`;
    assert.strictEqual(D.months[i], next, `month ${i}`);
  }
  for (const [k, v] of Object.entries(D.system)) assert.strictEqual(v.length, D.months.length, k);
  for (const x of D.districts) { assert.strictEqual(x.saidi.length, D.months.length, x.name); assert.strictEqual(x.saifi.length, D.months.length, x.name); }
});

test('the page reads the same figures as the Energy page: SAIDI in minutes, SAIFI per customer, the districts in alphabetical order', () => {
  assert.strictEqual(D.system.saidi, S.td);
  assert.strictEqual(D.system.saifi, S.saifi);
  assert.deepStrictEqual(D.districts.map(x => x.name), Object.keys(S.districts).sort((a, b) => a.localeCompare(b, 'es')));
  for (const x of D.districts) { assert.strictEqual(x.saidi, S.districts[x.name]); assert.strictEqual(x.saifi, S.saifi_districts[x.name]); }
});

test('the grid\'s split into distribution and transmission adds up to its total', () => {
  D.months.forEach((m, i) => {
    const s = D.system, d = s.saidi_dist[i], t = s.saidi_trans[i];
    if (d != null && t != null && s.saidi[i] != null) assert.ok(Math.abs(d + t - s.saidi[i]) < 0.15, `${m}: distribution ${d} + transmission ${t} against ${s.saidi[i]}`);
  });
});

test('the 16 districts are LUMA\'s, with the three of the east, and no value is negative', () => {
  assert.strictEqual(D.districts.length, 16);
  for (const n of ['Canóvanas', 'Fajardo', 'Humacao', 'San Juan', 'Utuado']) assert.ok(D.districts.some(x => x.name === n), n);
  for (const x of D.districts) for (const v of x.saidi.concat(x.saifi)) assert.ok(v == null || v >= 0, x.name);
});

test('section 4 has its EIA-861 figures for 2025 and twelve months of 2025 to add up', () => {
  for (const k of ['saidi_all', 'saifi_all', 'saidi_no_med', 'saifi_no_med']) assert.ok(D.eia[k] > 0, k);
  assert.ok(D.eia.saidi_all > D.eia.saidi_no_med, 'every outage counts more minutes than every outage but major event days');
  assert.strictEqual(D.months.filter(m => m.startsWith('2025-')).length, 12);
});
