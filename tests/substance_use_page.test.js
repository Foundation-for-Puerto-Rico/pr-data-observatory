// The Substance use page's arithmetic (site/js/substance_use_page.js), on made-up figures and on the published file (substance_use.py; decision 125, step 1).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'substance_use_page.js'));
const { best, firstIndex, peakIndex, ageLabel, niceTop } = globalThis.SubstanceUsePage;
const SITE = path.join(__dirname, '..', 'site');
const FILE = path.join(SITE, 'data', 'substance_use.json');

test("CDC's estimate where it gives one, else the count reported so far", () => {
  assert.deepStrictEqual(best([12, null, 30], [10, 20, null]), [12, 20, 30]);
  assert.deepStrictEqual(best([null], [null]), [null]);
});

test('the first value, the peak and the round top of an axis', () => {
  assert.strictEqual(firstIndex([null, null, 4]), 2);
  assert.strictEqual(firstIndex([null]), -1);
  assert.strictEqual(peakIndex([null, 5, 9, 9, 2]), 2, 'the first of two equal peaks');
  assert.strictEqual(peakIndex([null, null]), -1);
  assert.deepStrictEqual([0, 0.7, 3, 12, 180, 861].map(niceTop), [1, 1, 5, 20, 200, 1000]);
});

test('age groups in words', () => {
  assert.strictEqual(ageLabel('18-24'), '18-24 years');
  assert.strictEqual(ageLabel('65+'), '65 and over');
});

test('the page keeps links out of notes and loads its own script and data', () => {
  const html = fs.readFileSync(path.join(SITE, 'substance-use.html'), 'utf8');
  for (const m of html.matchAll(/<(p|div) class="[^"]*\bnote\b[^"]*"[^>]*>([\s\S]*?)<\/\1>/g)) assert.doesNotMatch(m[2], /<a\s/, 'no link inside a .note');
  assert.match(html, /js\/substance_use_page\.js\?v=\d+/);
  for (const id of ['suNow', 'suTrend', 'suDrugs', 'suAdults', 'suAdultTrend', 'suYouth']) assert.match(html, new RegExp(`id="${id}"`), id);
  const js = fs.readFileSync(path.join(SITE, 'js', 'substance_use_page.js'), 'utf8');
  assert.match(js, /data\/substance_use\.json/);
});

test('the published file: one value per month and a peak in 2022-2023', { skip: !fs.existsSync(FILE) }, () => {
  const D = JSON.parse(fs.readFileSync(FILE, 'utf8')), o = D.overdose, n = o.months.length;
  for (const [k, d] of Object.entries(o.drugs)) for (const a of Object.values(d)) assert.strictEqual(a.length, n, k);
  assert.strictEqual(o.rate.pr.length, n);
  const all = best(o.drugs.all.predicted, o.drugs.all.reported), p = peakIndex(all);
  assert.ok(o.months[p] >= '2022-01' && o.months[p] <= '2023-12', `peak at ${o.months[p]}`);
  assert.ok(firstIndex(o.drugs.synthetic.reported) > 0, 'counts by drug start later than the total');
  for (const i of D.youth.indicators) assert.strictEqual(i.pr.length, D.youth.years.length, i.key);
});
