// The Air travel page's arithmetic (site/js/air_travel_page.js), checked on made-up figures and on the published files (air_travel.py; decision 120).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'air_travel_page.js'));
const { sum12, byYear, routeRows, filled, niceTop, REGION } = globalThis.AirTravelPage;
const read = (f) => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', f), 'utf8'));

test('the 12-month total starts at the 12th month and sums the 12 months that end there', () => {
  const a = Array.from({ length: 14 }, (_, i) => i + 1);
  assert.strictEqual(sum12(a, 10), null);
  assert.strictEqual(sum12(a, 11), 78);
  assert.strictEqual(sum12(a, 13), 3 + 4 + 5 + 6 + 7 + 8 + 9 + 10 + 11 + 12 + 13 + 14);
});

test('calendar years know how many months they hold', () => {
  const months = ['2025-11', '2025-12', '2026-01'];
  assert.deepStrictEqual(byYear(months, [1, 2, 3]), [{ year: 2025, value: 3, months: 2 }, { year: 2026, value: 3, months: 1 }]);
});

test('routes of every airport add up by the airport at the other end; one airport keeps its own', () => {
  const R = { routes: { SJU: [['MCO', 0, 100, 90, 250, 2, 3], ['MCO', 1, 5, 5, 10, 1, 1]], BQN: [['MCO', 0, 10, 12, 30, 1, 1], ['EWR', 0, 50, 60, 140, 2, 2]] } };
  const all = routeRows(R, 'ALL', 0);
  assert.deepStrictEqual(all.map(r => [r.other, r.in, r.out, r.seats, r.flights, r.airlines, r.from]), [['MCO', 110, 102, 280, 3, 3, ['SJU', 'BQN']], ['EWR', 50, 60, 140, 2, 2, ['BQN']]]);
  assert.deepStrictEqual(routeRows(R, 'BQN', 0).map(r => r.other), ['EWR', 'MCO']);
  assert.deepStrictEqual(routeRows(R, 'SJU', 2), []);
});

test('seats filled and the round tops of the axes', () => {
  assert.strictEqual(filled(80, 100), 80);
  assert.strictEqual(filled(5, 0), null);
  assert.deepStrictEqual([0.7, 3, 12, 180, 7100000].map(niceTop), [1, 5, 20, 200, 10000000]);
});

test('every region of the routes file has a name, and the routes add up to the monthly arrivals', { skip: !fs.existsSync(path.join(__dirname, '..', 'site', 'data', 'air_routes.json')) }, () => {
  const R = read('air_routes.json'), D = read('air_travel.json');
  for (const g of R.regions) assert.ok(REGION[g], g);
  const y = R.years.indexOf(2025), rows = routeRows(R, 'ALL', y);
  const ks = D.months.map((m, k) => [m, k]).filter(([m]) => m.startsWith('2025')).map(([, k]) => k);
  assert.strictEqual(rows.reduce((s, r) => s + r.in, 0), ks.reduce((s, k) => s + D.monthly.ALL.in[k], 0));
  assert.strictEqual(rows[0].other, 'MCO', 'Orlando is the busiest route of 2025');
});
