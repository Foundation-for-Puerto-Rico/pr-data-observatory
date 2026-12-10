// The Tourism supply page's arithmetic (site/js/tourism_supply_page.js), checked on made-up figures and on the published file (tourism_supply.py; decision 131).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'tourism_supply_page.js'));
const { quintiles, classOf, share, rows, arcs, ringPath, projectGeo, CATS, CAT_LABEL } = globalThis.TourismSupplyPage;
const file = path.join(__dirname, '..', 'site', 'data', 'tourism_supply.json');

test('classes of about the same size; equal cuts are one cut', () => {
  const cuts = quintiles([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  assert.deepStrictEqual(cuts, [3, 5, 6, 8]);
  assert.deepStrictEqual([1, 3, 5.5, 8, 10, null].map(v => classOf(v, cuts)), [0, 1, 2, 4, 4, -1]);
  assert.deepStrictEqual(quintiles([]), []);
  assert.deepStrictEqual(quintiles([0, 0, 0, 0, 0, 0, 1, 1, 2, 9]), [0, 1], 'many municipios with none: two cuts, three classes');
});

test('a share of a whole, and none of nothing', () => {
  assert.strictEqual(share(1, 4), 25);
  assert.strictEqual(share(0, 4), 0);
  assert.strictEqual(share(3, 0), null);
});

test('areas sort by any column, names in Spanish order, ties by name', () => {
  const sec = { ids: ['a', 'b', 'c'], names: ['Ponce', 'Añasco', 'Cayey'], region: ['Porta Caribe', 'Porta del Sol Norte', 'Porta Cordillera'], places: [5, 9, 5] };
  assert.deepStrictEqual(rows(sec, ['places', -1]).map(r => r.name), ['Añasco', 'Cayey', 'Ponce']);
  assert.deepStrictEqual(rows(sec, ['name', 1]).map(r => r.name), ['Añasco', 'Cayey', 'Ponce']);
  assert.deepStrictEqual(rows(sec, ['region', 1]).map(r => r.region), ['Porta Caribe', 'Porta Cordillera', 'Porta del Sol Norte']);
  assert.strictEqual(rows(sec, ['places', -1])[0].id, 'b');
  assert.strictEqual(rows({ names: ['R1'], places: [2] }, ['places', -1])[0].id, 'R1', 'a region has no code: its name is its id');
});

test('the ring: parts in order, in turns, zero parts left out', () => {
  const A = arcs([{ key: 'a', value: 1 }, { key: 'b', value: 0 }, { key: 'c', value: 3 }]);
  assert.deepStrictEqual(A.map(a => [a.key, a.a0, a.a1]), [['a', 0, 0.25], ['c', 0.25, 1]]);
  assert.deepStrictEqual(arcs([{ key: 'a', value: 0 }]), []);
  assert.match(ringPath(0, 0.25, 110, 104, 62), /^M110\.00 6\.00A104 104 0 0 1 214\.00 110\.00L172\.00 110\.00A62 62 0 0 0 110\.00 48\.00Z$/);
  assert.ok(ringPath(0, 0.75, 110, 104, 62).includes(' 0 1 1 '), 'more than half a turn takes the long way round');
  assert.ok(!/NaN/.test(ringPath(0, 1, 110, 104, 62)), 'a whole ring still draws');
});

test('the outlines project to a drawing 900 units wide', () => {
  const geo = { features: [{ properties: { GEOID: '72001' }, geometry: { type: 'Polygon', coordinates: [[[-67, 18], [-66, 18], [-66, 18.5], [-67, 18.5], [-67, 18]]] } }] };
  const P = projectGeo(geo);
  assert.strictEqual(P.W, 900);
  assert.strictEqual(P.paths[0].id, '72001');
  assert.match(P.paths[0].d, /^M0\.0,\d+\.\d.*Z$/);
});

test('the published file: four categories, 78 municipios, seven regions, and the sums the page shows', () => {
  const d = JSON.parse(fs.readFileSync(file, 'utf8'));
  assert.deepStrictEqual(d.categories, CATS);
  assert.deepStrictEqual(Object.keys(CAT_LABEL), CATS);
  assert.strictEqual(d.municipios.ids.length, 78);
  assert.strictEqual(d.regions.names.length, 7);
  assert.strictEqual(CATS.reduce((s, c) => s + d.pr[c], 0), d.pr.places);
  assert.strictEqual(d.types.reduce((s, t) => s + t.places, 0), d.pr.places);
  for (const k of ['places', ...CATS, 'endorsed', 'rooms']) {
    assert.strictEqual(d.municipios[k].reduce((s, v) => s + v, 0), d.pr[k], k + ' by municipio');
    assert.strictEqual(d.regions[k].reduce((s, v) => s + v, 0), d.pr[k], k + ' by region');
  }
  assert.ok(d.types.every(t => CATS.includes(t.category)));
  assert.strictEqual(rows(d.municipios, ['places', -1]).length, 78);
  const txt = fs.readFileSync(file, 'utf8');
  assert.ok(!/"(lat|lng|oid|phone|email|address)"/.test(txt), 'counts only');
});
