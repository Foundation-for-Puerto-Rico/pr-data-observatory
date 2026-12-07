// Section 6 of the Substance use page (site/js/opioid_prescribing.js), checked on the published file (opioid_prescribing.py; decision 125, step 3).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'health_deaths.js'));
require(path.join(__dirname, '..', 'site', 'js', 'opioid_prescribing.js'));
const { island, rows, quintiles, MEASURES } = globalThis.OpioidPrescribing;
const read = (f) => fs.readFileSync(path.join(__dirname, '..', 'site', f), 'utf8');
const D = JSON.parse(read('data/opioid_prescribing_series.json'));
const page = read('substance-use.html'), src = read('js/opioid_prescribing.js');
const last = String(D.years[D.years.length - 1]);

test('the two measures are series of the file, with the island\'s and the nation\'s figures', () => {
  for (const [k, key] of MEASURES) {
    assert.ok(D.vars.some(v => v.key === k), k);
    const I = island(D, key);
    assert.strictEqual(I.length, D.years.length);
    for (const r of I) {
      assert.strictEqual(r.pr, D.notes.island[r.year][key]);
      assert.strictEqual(r.us, D.notes.national[r.year][key]);
    }
  }
});

test('the municipios of a year: 78 rows, in the order asked, a missing value last', () => {
  const R = rows(D, 'opioid_rx_long_acting_pct', last, ['v', -1]);
  assert.strictEqual(R.length, 78);
  const k = R.findIndex(r => r.v == null);
  assert.ok(k > 0 && R.slice(k).every(r => r.v == null), 'CMS leaves many out');
  for (let i = 1; i < k; i++) assert.ok(R[i - 1].v >= R[i].v);
  const up = rows(D, 'opioid_rx_long_acting_pct', last, ['v', 1]), j = up.findIndex(r => r.v == null);
  assert.ok(j === k && up.slice(j).every(r => r.v == null), 'a missing value is last in either order');
  for (let i = 1; i < j; i++) assert.ok(up[i - 1].v <= up[i].v);
  assert.strictEqual(rows(D, 'opioid_rx_rate', last, ['name', 1])[0].name, 'Adjuntas');
  const sj = rows(D, 'opioid_rx_rate', last, ['claims', -1])[0];
  assert.strictEqual(sj.name, 'San Juan');
  assert.strictEqual(sj.v0, D.vars[0].years[String(D.years[0])][D.geo.ids.indexOf(sj.id)]);
});

test('the map classes: at most four cuts, rising, to the measure\'s decimals', () => {
  for (const [k, , , d] of MEASURES) {
    const c = quintiles(rows(D, k, last, ['v', -1]).map(r => r.v), d);
    assert.ok(c.length >= 1 && c.length <= 4, k);
    for (let i = 1; i < c.length; i++) assert.ok(c[i] > c[i - 1]);
    for (const x of c) assert.strictEqual(Math.round(x * Math.pow(10, d)) / Math.pow(10, d), x);
  }
  assert.deepStrictEqual(quintiles([null, 1, 1, 1], 2), [1]);
  assert.deepStrictEqual(quintiles([], 2), []);
});

test('the page has the places the script fills, loads it after the page, and says where a prescription is counted', () => {
  for (const id of ['opControls', 'opIsland', 'opRead', 'opMap', 'opLegend', 'opOpen', 'opTable']) {
    assert.ok(page.includes(`id="${id}"`), id);
    assert.ok(src.includes(`'#${id}'`), id);
  }
  const sp = read('js/substance_use_page.js');
  assert.ok(/'opioid_prescribing\.js\?v=\d+'/.test(sp) && !page.includes('src="js/opioid_prescribing.js'), 'substance_use_page.js adds it once the page is ready');
  assert.ok(sp.indexOf("'health_deaths.js") < sp.indexOf("'opioid_prescribing.js"), 'the helpers load first');
  assert.ok(page.includes('id="prescribing"') && page.includes('href="#prescribing"'));
  assert.ok(/not where the patient lives/.test(page));
  assert.ok(!/<div class="note[^"]*">[^<]*<a /.test(page), 'no link inside a note');
});
