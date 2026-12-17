// The page "What we pay for electricity" (site/js/electricity_bill_page.js): the bill's pieces on made-up rates, and on the published file against the
// Energy Bureau's reference bills (electricity_bill.py; docs/electricity-bill.md).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'electricity_bill_page.js'));
const { PARTS, GROUPS, baseOf, billParts, total, periodOf, averages, niceTop } = globalThis.ElectricityBillPage;
const FILE = path.join(__dirname, '..', 'site', 'data', 'electricity_bill.json');

const D = {
  base: [{ rate: 'GRS', from: '2019-05', to: '2026-06', customer: 4, block1_kwh: 425, energy1: 0.05, energy2: 0.06 },
         { rate: 'GRS', from: '2026-07', to: null, customer: 8, block1_kwh: 425, energy1: 0.08, energy2: 0.08 },
         { rate: 'GSS', from: '2019-05', to: null, customer: 5, block1_kwh: 0, energy1: 0.1, energy2: 0.1 }],
  factors: { keys: ['fca', 'ppca', 'fos', 'cilta', 'suba_hh', 'suba_nhh', 'ee', 'pension', 'provisional'],
             periods: [{ from: '2026-06', to: '2026-06', f: [0.1, 0.05, 0.02, 0.01, 0.01, 0.001, 0.001, 0.02, 0.01] },
                       { from: '2026-07', to: '2026-07', f: [0.1, 0.05, 0.02, 0.01, 0.01, 0.001, 0.001, 0, 0] }],
             months: ['2026-06', '2026-07'], period_of: [0, 1] },
};

test('a bill is the customer charge, the energy charge by block and the factors, without FOS', () => {
  const p = billParts(D, 'GRS', 500, 0);
  assert.strictEqual(p.length, PARTS.length);
  assert.strictEqual(p[0], 4);
  assert.ok(Math.abs(p[1] - (425 * 0.05 + 75 * 0.06)) < 1e-9);
  assert.ok(Math.abs(p[2] - 50) < 1e-9, 'fuel');
  assert.ok(Math.abs(p[5] - 500 * 0.011) < 1e-9, 'both subsidies');
  assert.ok(Math.abs(total(p) - (4 + 25.75 + 500 * (0.1 + 0.05 + 0.01 + 0.011 + 0.001 + 0.02 + 0.01))) < 1e-9, 'no FOS in the total');
  assert.strictEqual(billParts(D, 'GSS', 0, 1)[0], 5);
  assert.strictEqual(baseOf(D, 'GRS', '2026-07').customer, 8);
  assert.strictEqual(periodOf(D, '2026-07'), 1);
  assert.strictEqual(periodOf(D, '2019-01'), -1);
});

test('a refund is a piece below zero that lowers the bill', () => {
  const R = { base: D.base, factors: { keys: ['fca', 'tup'], periods: [{ from: '2019-07', to: '2019-07', f: [0.1, -0.008] }], months: ['2019-07'], period_of: [0] } };
  const p = billParts(R, 'GRS', 800, 0), i = PARTS.findIndex(x => x.id === 'refund');
  assert.ok(Math.abs(p[i] + 6.4) < 1e-9);
  assert.ok(Math.abs(total(p) - (4 + 425 * 0.05 + 375 * 0.06 + 80 - 6.4)) < 1e-9);
});

test('every piece belongs to one group of the chart', () => {
  const ids = GROUPS.flatMap(g => g.parts).sort();
  assert.deepStrictEqual(ids, PARTS.map(p => p.id).sort());
  assert.deepStrictEqual([0.7, 2.3, 24, 180].map(niceTop), [1, 2.5, 25, 200]);
});

test('the published file gives the Energy Bureau\'s reference bills and EIA\'s 2025 averages', { skip: !fs.existsSync(FILE) }, () => {
  const P = JSON.parse(fs.readFileSync(FILE, 'utf8'));
  assert.ok(P.reference.length >= 9);
  for (const r of P.reference) {
    const got = total(billParts(P, r.rate, r.kwh, periodOf(P, r.from)));
    assert.ok(Math.abs(got - r.dollars) <= 0.02, `${r.rate} ${r.kwh} kWh ${r.from}: ${got.toFixed(2)} against ${r.dollars}`);
  }
  const a = averages(P, 'residential').find(x => x.year === 2025);
  assert.ok(Math.abs(a.bill - 113.47) < 0.01 && Math.abs(a.kwh - 460.4) < 0.1, JSON.stringify(a));
});
