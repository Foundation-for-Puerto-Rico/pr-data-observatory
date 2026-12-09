// The Birds of Puerto Rico page's arithmetic (site/js/birds_page.js), checked on made-up figures and on the published file (birds.py; decision 130).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'birds_page.js'));
const { quintiles, classOf, rows, perYear, niceTop, projectGeo, NAMES, STATUS } = globalThis.BirdsPage;
const file = path.join(__dirname, '..', 'site', 'data', 'birds.json');

test('five classes of about the same size, and a class for each value', () => {
  const cuts = quintiles([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  assert.deepStrictEqual(cuts, [3, 5, 6, 8]);
  assert.deepStrictEqual([1, 3, 5.5, 8, 10, null].map(v => classOf(v, cuts)), [0, 1, 2, 4, 4, -1]);
  assert.deepStrictEqual(quintiles([]), []);
});

test('municipios sort by any column, names in Spanish order', () => {
  const d = { municipios: { ids: ['a', 'b', 'c'], names: ['Ponce', 'Añasco', 'Cayey'], records: [5, 9, 1], species: [3, 3, 2], checklists: [2, 4, 1] } };
  assert.deepStrictEqual(rows(d, ['records', -1]).map(r => r.name), ['Añasco', 'Ponce', 'Cayey']);
  assert.deepStrictEqual(rows(d, ['name', 1]).map(r => r.name), ['Añasco', 'Cayey', 'Ponce']);
  assert.deepStrictEqual(rows(d, ['species', -1]).map(r => r.name), ['Añasco', 'Ponce', 'Cayey'], 'ties by name');
});

test('a five-year count as a count a year, and the round tops', () => {
  assert.strictEqual(perYear(50, 5), 10);
  assert.strictEqual(perYear(null, 5), null);
  assert.deepStrictEqual([0.7, 3, 12, 180, 13101].map(niceTop), [1, 5, 20, 200, 20000]);
});

test('the outlines are projected 900 units wide, north up', () => {
  const g = { features: [{ properties: { GEOID: '72001' }, geometry: { type: 'Polygon', coordinates: [[[-67, 18], [-66, 18], [-66, 18.5], [-67, 18]]] } }] };
  const P = projectGeo(g);
  assert.strictEqual(P.W, 900);
  assert.ok(P.H > 0 && P.H < 900);
  assert.match(P.paths[0].d, /^M0\.0,\d/);
});

test('every listed bird of the file has a name the page translates and a status', { skip: !fs.existsSync(file) }, () => {
  const d = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const r of d.listed) { assert.ok(NAMES[r.en], r.en); assert.ok(STATUS[r.status], r.status); }
  assert.strictEqual(d.municipios.ids.length, 78);
});
