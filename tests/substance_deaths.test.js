// Section 5 of the Substance use page (site/js/substance_deaths.js), checked on the published file (substance_deaths.py; decision 125, step 2).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'health_deaths.js'));
require(path.join(__dirname, '..', 'site', 'js', 'substance_deaths.js'));
const { island, rows, yearValue, CAUSES } = globalThis.SubstanceDeaths;
const read = (f) => fs.readFileSync(path.join(__dirname, '..', 'site', f), 'utf8');
const D = JSON.parse(read('data/substance_deaths_series.json'));
const page = read('substance-use.html'), src = read('js/substance_deaths.js');

test('the script names both causes of the file, and no other', () => {
  const keys = D.vars.filter(v => !v.key.endsWith('_rate')).map(v => v.key.replace('deaths_', ''));
  assert.deepStrictEqual(CAUSES.map(c => c[0]), keys);
});

test('the island\'s two causes carry the figures of the file', () => {
  for (const r of island(D)) {
    const c = D.notes.island[r.key];
    assert.deepStrictEqual([r.deaths, r.rate, r.withCount, r.withRate], [c.deaths, c.rate, c.municipios_with_count, c.municipios_with_rate]);
  }
});

test('the municipios of a cause: 78 rows, in the order asked, a missing rate last', () => {
  const R = rows(D, 'overdose', ['rate', -1]);
  assert.strictEqual(R.length, 78);
  const k = R.findIndex(r => r.rate == null);
  assert.ok(k > 0 && R.slice(k).every(r => r.rate == null));
  for (let i = 1; i < k; i++) assert.ok(R[i - 1].rate >= R[i].rate);
  assert.strictEqual(rows(D, 'alcohol', ['name', 1])[0].name, 'Adjuntas');
  for (const r of rows(D, 'alcohol', ['deaths', -1])) assert.ok(r.deaths == null || r.deaths >= D.notes.floor);
});

test('the years: the records, CDC\'s provisional count beside them, nothing under 10', () => {
  for (const y of D.notes.years.map(String)) {
    assert.strictEqual(yearValue(D, 'overdose', y), D.notes.by_year.overdose[y]);
    assert.strictEqual(yearValue(D, 'cdc', y), D.notes.check.years[y].cdc);
    for (const k of Object.keys(D.notes.by_year)) { const v = yearValue(D, k, y); assert.ok(v == null || v >= 10, k + ' ' + y); }
  }
  assert.strictEqual(yearValue(D, 'no_such_column', '2019'), null);
});

test('the page has the places the script fills, loads it after the page, and says how small numbers are treated', () => {
  for (const id of ['sdIsland', 'sdControls', 'sdRead', 'sdMap', 'sdLegend', 'sdOpen', 'sdYears', 'sdTable']) {
    assert.ok(page.includes(`id="${id}"`), id);
    assert.ok(src.includes(`'#${id}'`), id);
  }
  const sp = read('js/substance_use_page.js');
  assert.ok(/'substance_deaths\.js\?v=\d+'/.test(sp) && !page.includes('src="js/substance_deaths.js'), 'substance_use_page.js adds it once the page is ready');
  assert.ok(sp.indexOf("'health_deaths.js") < sp.indexOf("'substance_deaths.js") && /s\.async = false/.test(sp), 'the helpers load first, in order');
  assert.ok(/A municipio with fewer than 10 deaths shows no count, and one with fewer than 20 shows no rate/.test(page));
  assert.strictEqual(D.notes.floor, 10);
  assert.strictEqual(D.notes.rate_floor, 20);
  assert.ok(!/<div class="note[^"]*">[^<]*<a /.test(page), 'no link inside a note');
});
