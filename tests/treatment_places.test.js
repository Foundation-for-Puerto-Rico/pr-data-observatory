// Section 7 of the Substance use page (site/js/treatment_places.js), checked on the published file (community_assets.py; decision 125, step 4).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'health_deaths.js'));
require(path.join(__dirname, '..', 'site', 'js', 'treatment_places.js'));
const { rows, island, classOf, MEASURES, CLASSES } = globalThis.TreatmentPlaces;
const read = (f) => fs.readFileSync(path.join(__dirname, '..', 'site', f), 'utf8');
const D = JSON.parse(read('data/community_series.json'));
const page = read('substance-use.html'), src = read('js/treatment_places.js');
const col = (k) => { const v = D.vars.find(x => x.key === k); return v.years[Object.keys(v.years)[0]]; };

test('the counts are the published series: all = substance use only + both, and they add up to the island\'s', () => {
  const R = rows(D), A = col('bh_su'), B = col('bh_both');
  assert.strictEqual(R.length, 78);
  for (const r of R) {
    const i = D.geo.ids.indexOf(r.id);
    assert.strictEqual(r.only, A[i] || 0);
    assert.strictEqual(r.both, B[i] || 0);
    assert.strictEqual(r.su, r.only + r.both);
  }
  const I = island(R, 'su');
  assert.strictEqual(I.only, A[A.length - 1], 'the island value of bh_su is the sum of the municipios');
  assert.strictEqual(I.both, B[B.length - 1], 'the island value of bh_both is the sum of the municipios');
  assert.strictEqual(I.su, I.only + I.both);
  assert.strictEqual(I.with + I.without, 78);
  assert.ok(island(R, 'bh_su').with <= I.with && island(R, 'bh_both').with <= I.with);
  for (const [k] of MEASURES) assert.ok(k === 'su' || D.vars.some(v => v.key === k), k);
});

test('the order asked, ties by name; the classes cover every count once', () => {
  const R = rows(D, ['su', -1]);
  for (let i = 1; i < R.length; i++) assert.ok(R[i - 1].su > R[i].su || (R[i - 1].su === R[i].su && R[i - 1].name.localeCompare(R[i].name, 'es') <= 0));
  assert.strictEqual(rows(D, ['name', 1])[0].name, 'Adjuntas');
  const up = rows(D, ['only', 1]);
  for (let i = 1; i < up.length; i++) assert.ok(up[i - 1].only <= up[i].only);
  for (let v = 0; v <= 40; v++) assert.strictEqual(CLASSES.filter(([a, b]) => v >= a && v <= b).length, 1, String(v));
  assert.deepStrictEqual([0, 1, 2, 3, 4, 5, 30].map(classOf), [0, 1, 2, 3, 3, 4, 4]);
  assert.strictEqual(CLASSES.length, 5, 'none, then four classes coloured hd-c1 to hd-c4');
  assert.ok(src.includes("i === 0 ? 'tp-0'"), 'none has its own neutral fill');
});

test('the page has the places the script fills, loads it after the page, and states the island\'s figures from the file', () => {
  for (const id of ['tpControls', 'tpRead', 'tpMap', 'tpLegend', 'tpTable']) {
    assert.ok(page.includes(`id="${id}"`), id);
    assert.ok(src.includes(`'#${id}'`), id);
  }
  const sp = read('js/substance_use_page.js');
  assert.ok(/'treatment_places\.js\?v=\d+'/.test(sp) && !page.includes('src="js/treatment_places.js'), 'substance_use_page.js adds it once the page is ready');
  assert.ok(sp.indexOf("'health_deaths.js") < sp.indexOf("'treatment_places.js"), 'the helpers load first');
  assert.ok(page.includes('id="treatment"') && page.includes('href="#treatment"'));
  const I = island(rows(D), 'su');
  assert.ok(page.includes(`${I.su} places offer it: ${I.only} treat substance use only and ${I.both} also treat mental health. They are in ${I.with} of the 78 municipios; the other ${I.without} have none`));
  assert.ok(/not where the people it treats live/.test(page));
  assert.ok(!/<div class="note[^"]*">[^<]*<a /.test(page), 'no link inside a note');
});

test('counts only: the script and the page name no place and draw no point', () => {
  assert.ok(!/circle|marker|latitude|longitude|name1|street/i.test(src), 'no point, no listing field');
  const s = page.slice(page.indexOf('id="treatment"'), page.indexOf('id="limits"'));
  assert.ok(!/<circle|<svg/.test(s), 'the map is drawn by the script, by municipio only');
});
