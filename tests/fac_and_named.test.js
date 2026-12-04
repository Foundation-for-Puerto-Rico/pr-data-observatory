// Two fixes of 2026-12-04 (Francis: Ask answered "Federal awards, all types" when asked where "Federal money spent by the municipio government" comes from).
//  1. Ask: a dataset named in full is that dataset, not the topics its words also name; words inside the name switch on no layer.
//  2. The FAC series: the Puerto Rico value adds up only the municipio governments that filed, so its per-resident value divides by their residents.
'use strict';
const test = require('node:test'), assert = require('node:assert');
const path = require('path'), fs = require('fs');
const N = require(path.join(__dirname, '..', 'site', 'js', 'core', 'normalize.js'));
const R = require('./ask_runtime');

test('normalize: a dataset whose island value adds up only the places that report divides the island by their residents, land and homes', () => {
  // three places and the island last; the second place did not report
  const a = { 2025: [100, null, 300, 400] }, pop = [10, 50, 30, 90], area = [1, 5, 3, 9];
  const ctx = { arr: (k, y) => a[y], pr: 3, pop: () => pop, area, hu: () => pop, cpi: () => 1, base: 2025 };
  const v = { key: 'x', type: 'total$', unit: '$', ys: [2025] };
  const per = (vv, norm) => N.compute(vv, { key: 'x', norm }, 2025, ctx);
  assert.deepStrictEqual(per(v, 'perCapita'), [10, null, 10, 400 / 90], 'without the flag: the whole island');
  const p = { ...v, prPartial: true };
  assert.deepStrictEqual(per(p, 'perCapita'), [10, null, 10, 10], 'with it: 400 over the 40 residents of the places that reported');
  assert.deepStrictEqual(per(p, 'perkm2'), [100, null, 100, 100]);
  assert.deepStrictEqual(per(p, 'per1000'), [10000, null, 10000, 10000]);
  assert.strictEqual(pop[3], 90, 'the population array is not changed');
});

test('the FAC series carry the flag when the map loads them; others do not', () => {
  const src = fs.readFileSync(path.join(__dirname, '..', 'site', 'js', 'core', 'adapters.js'), 'utf8');
  assert.match(src, /prPartial: m\.prPartial \|\| m\.family === 'fac'/);
  const d = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', 'economy_series.json'), 'utf8'));
  const fac = d.vars.filter(v => v.family === 'fac').map(v => v.key);
  assert.ok(fac.includes('fac_expended') && fac.includes('fac_direct') && fac.length >= 8, fac.join());
  assert.ok(!fac.includes('fed_awards_total'), 'USAspending counts the whole island: no flag');
  // the island value is the sum of the municipios that filed, so dividing it by all residents mixed two populations
  for (const y of Object.keys(d.vars.find(v => v.key === 'fac_expended').years)) {
    const row = d.vars.find(v => v.key === 'fac_expended').years[y];
    const sum = row.slice(0, -1).reduce((s, x) => s + (x || 0), 0);
    assert.ok(Math.abs(sum - row[row.length - 1]) <= 1, `FY${y}: the island is the sum of the filers`);
  }
});

test('Ask: a dataset named in full answers with that dataset, in English and Spanish, and its words switch on no layer', async () => {
  for (const [q, lang] of [['Where does Federal money spent by the municipio government data come from?', 'en'],
    ['where does federal money spent by the municipio government come from', 'en'],
    ['¿De dónde vienen los datos de Fondos federales gastados por el gobierno municipal?', 'es']]) {
    const a = await R.env({ lang, view: '2d' }).answer(q);
    assert.deepStrictEqual(a.keys, ['fac_expended'], q);
    assert.deepStrictEqual(a.layers, [], `${q}: "gobierno municipal" inside the name is not the city halls`);
    assert.strictEqual(a.intent, 'sources', q);
  }
  // the words alone still name their topics
  const b = await R.env({ lang: 'en', view: '2d' }).answer('federal awards in Ponce');
  assert.ok(b.keys.includes('fed_awards_total'), JSON.stringify(b.keys));
});
