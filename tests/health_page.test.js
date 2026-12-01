// The Health conditions page's arithmetic (site/js/health_page.js), checked on the published file (health_conditions.py; decision 114, step 1).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'health_page.js'));
const { latest, gap, axisMax, axisTicks, NAME, WHAT } = globalThis.HealthPage;
const D = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', 'health_conditions.json'), 'utf8'));
const src = fs.readFileSync(path.join(__dirname, '..', 'site', 'js', 'health_page.js'), 'utf8');
const page = fs.readFileSync(path.join(__dirname, '..', 'site', 'health-conditions.html'), 'utf8');

test('every published indicator has a name and a definition, and the page names no other', () => {
  const keys = D.indicators.map(i => i.key);
  assert.deepStrictEqual(Object.keys(NAME).sort(), [...keys].sort());
  assert.deepStrictEqual(Object.keys(WHAT).sort(), [...keys].sort());
  for (const k of keys) assert.ok(WHAT[k].length > 40, k);
});

test('the latest year: as surveyed it carries the interval, age-adjusted it does not', () => {
  const d = { years: [2023, 2024, 2025] };
  const ind = { last: 2024, pr: [10, 12, null], lo: [8, 10, null], hi: [12, 14, null], us: [9, 9.5, null], pr_adj: [9, 11, null], us_adj: [8, 8.4, null], n: [300, 320, null] };
  assert.deepStrictEqual(latest(d, ind, 'crude'), { year: 2024, pr: 12, lo: 10, hi: 14, us: 9.5, n: 320 });
  assert.deepStrictEqual(latest(d, ind, 'adj'), { year: 2024, pr: 11, lo: null, hi: null, us: 8.4, n: 320 });
});

test('the difference is Puerto Rico minus the median state, in points with one decimal', () => {
  assert.strictEqual(gap({ pr: 18.1, us: 12.2 }), 5.9);
  assert.strictEqual(gap({ pr: 6.8, us: 10.6 }), -3.8);
  assert.strictEqual(gap({ pr: 3.5, us: 3.5 }), 0);
  assert.strictEqual(gap({ pr: null, us: 3.5 }), null);
  assert.strictEqual(gap({ pr: 3.5, us: null }), null);
});

test('the axis ends above the largest value, on a round number', () => {
  assert.strictEqual(axisMax([18.1, 20, 12.2]), 25);
  assert.strictEqual(axisMax([46, 48.8, 34.1]), 60);
  assert.strictEqual(axisMax([3.5, null, 4.7]), 5);
  assert.strictEqual(axisMax([null]), 5);
  assert.deepStrictEqual(axisTicks(5), [0, 1, 2, 3, 4, 5]);
  assert.deepStrictEqual(axisTicks(10), [0, 2, 4, 6, 8, 10]);
  assert.deepStrictEqual(axisTicks(25), [0, 5, 10, 15, 20, 25]);
  assert.deepStrictEqual(axisTicks(60), [0, 10, 20, 30, 40, 50, 60]);
  for (const i of D.indicators) {
    const top = axisMax([...i.pr, ...i.us, ...i.hi]);
    const marks = axisTicks(top);
    assert.strictEqual(marks[marks.length - 1], top, i.key + ': the last mark is the top');
    assert.ok(marks.length >= 3 && marks.length <= 9, i.key);
    assert.ok(top >= Math.max(...i.hi.filter(v => v != null)), i.key);
    assert.ok(top % 5 === 0, i.key);
  }
});

test('on the published file, every indicator has a latest value on both bases and an interval that holds it', () => {
  for (const i of D.indicators) {
    const c = latest(D, i, 'crude'), a = latest(D, i, 'adj');
    assert.ok(c.pr != null && c.us != null && a.pr != null && a.us != null, i.key);
    assert.ok(c.lo <= c.pr && c.pr <= c.hi, i.key);
    assert.ok(Math.abs(gap(c)) < 30, i.key);
  }
  const dia = latest(D, D.indicators.find(i => i.key === 'diabetes'), 'crude');
  assert.ok(gap(dia) > 0, 'diabetes is more common in Puerto Rico than in the median state');
});

test('the page has the places the script fills, and the opening sentence uses indicators that exist', () => {
  for (const id of ['hcSel', 'hcBasis', 'hcNow', 'hcAll', 'hcAllKey', 'hcTrend', 'hcRead', 'hcTrendTable', 'hcWhoTitle', 'hcWho']) {
    assert.ok(page.includes(`id="${id}"`), id);
    assert.ok(src.includes(`'#${id}'`), id);
  }
  for (const k of ['hypertension', 'diabetes', 'fair_poor']) assert.ok(D.indicators.some(i => i.key === k), k);
  assert.ok(/data-page="healthconditions"/.test(page));
});

test('the page says the figures are for the island as a whole, at the top and in the method', () => {
  assert.ok(/the observatory does not estimate them/.test(page), 'the limit is stated at the top of the page');
  assert.ok(/the survey's public data has none/.test(page), 'and again in the method');
});
