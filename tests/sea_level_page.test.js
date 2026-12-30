// "Sea level rise by year" of the Simulations page (site/js/sea_level_page.js; docs/simulations.md): its heights, ranges, colors and address, and the same heights in the 3D view.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
require(path.join(SITE, 'js', 'sea_level_page.js'));
const { YEARS, SCENARIOS, height, maps, island, rows, cell, readHash, writeHash } = globalThis.SeaLevelPage;
const json = (f) => JSON.parse(fs.readFileSync(path.join(SITE, 'data', f), 'utf8'));
const D = json('sea_level_rise.json'), X = json('exposure_municipio.json'), B = json('exposure_barrio.json');
const range = (s, y) => { const r = island(X, maps(height(D, s, y)[0])); return [r.a, r.b]; };

test('a height is NOAA’s number plus its 3 cm, between two whole feet', () => {
  assert.deepStrictEqual(height(D, 'Intermediate', 2100), [106, 85, 120]);
  assert.deepStrictEqual([maps(30), maps(30.48), maps(106), maps(400)], [{ below: 0, above: 1 }, { below: 1, above: 2 }, { below: 3, above: 4 }, { below: 10, above: null }]);
});

test('the residents are a range between two published counts, and never zero below 1 ft', () => {
  assert.deepStrictEqual(SCENARIOS.map(s => range(s, 2050)), [[null, 11005], [null, 11005], [null, 11005], [11005, 16777], [11005, 16777]]);
  assert.deepStrictEqual(SCENARIOS.map(s => range(s, 2070)), [[null, 11005], [11005, 16777], [11005, 16777], [16777, 25302], [25302, 42393]]);
  assert.deepStrictEqual(SCENARIOS.map(s => range(s, 2100)), [[11005, 16777], [11005, 16777], [25302, 42393], [63851, 87127], [87127, 111795]]);
});

test('every municipio and barrio shows the published count of each foot, and they add up to Puerto Rico', () => {
  for (let ft = 1; ft < 10; ft++) for (const [places, ex] of [[D.municipios, X], [D.barrios, B]]) {
    const m = { below: ft, above: ft + 1 }, R = rows(places, ex, m), at = new Map(ex.geo.ids.map((g, i) => [g, i])), all = island(ex, m);
    for (const r of R) assert.deepStrictEqual([r.a, r.b, r.low], [`slr_${ft}ft`, `slr_${ft + 1}ft`, `low_${ft + 1}ft`].map(k => ex.vars[k].pop[at.get(r.geoid)]), r.name);
    assert.deepStrictEqual([R.reduce((s, r) => s + r.a, 0), R.reduce((s, r) => s + r.b, 0), R.reduce((s, r) => s + r.low, 0)], [all.a, all.b, all.lowB]);
    assert.ok(R.every((r, i) => r.a <= r.b && (!i || R[i - 1].b >= r.b)));
  }
});

test('a cell shows the sea in the lower map, in the higher one, a low area apart, or water of today', () => {
  const m = { below: 3, above: 4 };
  assert.deepStrictEqual([cell(0, 3, 0, m), cell(0, 4, 0, m), cell(2, 5, 0, m), cell(5, 0, 0, m), cell(1, 1, 1, m), cell(0, 0, 0, m), cell(2, 3, 0, m)], [1, 2, 3, 0, 4, 0, 1]);
  assert.deepStrictEqual([cell(0, 1, 0, { below: 0, above: 1 }), cell(0, 10, 0, { below: 10, above: null })], [2, 1]);
});

test('the address keeps the scenario, the year and the level beside the other sections, and ignores anything else', () => {
  const h = writeHash('#c=3&tm=2&eq=1&ls=0&ly=2030&lb=1', { s: 4, y: 2090, barrio: false });
  assert.strictEqual(h, 'c=3&tm=2&eq=1&ls=4&ly=2090');
  assert.deepStrictEqual(readHash('#' + h), { s: 4, y: 2090, barrio: false });
  assert.deepStrictEqual(readHash('#ls=9&ly=2055&lb=x'), { s: 2, y: 2050, barrio: false });
  assert.deepStrictEqual(readHash('#lb=1'), { s: 2, y: 2050, barrio: true });
});

test('the 3D view uses the same heights, to 2150, and says where they are from', () => {
  const js = fs.readFileSync(path.join(SITE, 'js', 'twin3d.js'), 'utf8'), src = /const slrPts[\s\S]*?\n};/.exec(js)[0];
  const S3 = new Function('T', `${src}; return SCENARIOS;`)(s => s), st = D.stations.san_juan;
  assert.strictEqual(Object.values(st.offset_cm).reduce((a, b) => a + b, 0), 3);
  for (const s of Object.values(S3)) assert.deepStrictEqual(s.pts, D.years.slice(1).map((y, i) => [y, (st.cm[s.label][i + 1][0] + 3) / 100]), s.label);
  assert.ok(!js.includes('above the 2000 baseline') && js.includes('in San Juan, above the level of NOAA’s maps'));
  assert.strictEqual(YEARS.length, 8);
});
