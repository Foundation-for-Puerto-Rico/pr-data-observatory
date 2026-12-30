// The arithmetic of the Crops by agricultural region page's charts (site/js/crops_page.js), checked on made-up figures and on the published file (ag_regions.py).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'crops_page.js'));
const { figure, changes, measureOf, missing } = globalThis.CropsPage;
const site = path.join(__dirname, '..', 'site');
const D = JSON.parse(fs.readFileSync(path.join(site, 'data', 'ag_regions.json'), 'utf8'));

const made = {
  years: [2022, 2018], ids: ['PR', 'R1', 'R2'],
  crops: [{ key: 'a', name: 'A', group: 'crops', measures: ['farms', 'cuerdas', 'quantity'] }, { key: 'b', name: 'B', group: 'crops', measures: ['cuerdas'] },
    { key: 'c', name: 'C', group: 'crops', measures: ['cuerdas'] }, { key: 'n', name: 'N', group: 'nursery', measures: ['farms', 'cuerdas', 'sales'] }, { key: 'new', name: 'New', group: 'crops', measures: ['cuerdas'] }],
  values: { a: { cuerdas: { 2018: [10, 4, 6], 2022: [7, null, 0] } }, b: { cuerdas: { 2018: [1, 1, 0], 2022: [5, 5, 0] } }, c: { cuerdas: { 2018: [null, null, 3], 2022: [9, 6, 3] } },
    n: { cuerdas: { 2018: [1, 1, 0], 2022: [90, 90, 0] } }, new: { cuerdas: { 2022: [3, 3, 0] } } },
  flags: { a: { cuerdas: { 2022: { R1: 'D' } } }, c: { cuerdas: { 2018: { PR: 'D', R1: 'NA' } } } },
};

test('the change of each crop, largest rise first; a crop without both figures and the items of other groups are left out', () => {
  assert.deepStrictEqual(changes(made, 'cuerdas').map(r => [r.key, r.change]), [['b', 4], ['a', -3]]);
});

test('a withheld figure is never a zero, and a zero is not a missing figure', () => {
  assert.deepStrictEqual(figure(made, 'a', 'cuerdas', 2022, 1), { v: null, flag: 'D', none: false });
  assert.deepStrictEqual(figure(made, 'a', 'cuerdas', 2022, 2), { v: 0, flag: null, none: false });
  assert.deepStrictEqual(missing(made, 'a', 'cuerdas'), [{ year: 2022, flag: 'D', regions: [1] }]);
  assert.deepStrictEqual(missing(made, 'c', 'cuerdas'), [{ year: 2018, flag: 'NA', regions: [1] }]);
  assert.deepStrictEqual(missing(made, 'new', 'cuerdas'), [{ year: 2018, flag: 'none', regions: [1, 2] }]);
});

test('the third measure is the harvest, or the sales, or nothing', () => {
  assert.deepStrictEqual(made.crops.map(c => measureOf(c, 'third')), ['quantity', null, null, 'sales', null]);
  assert.strictEqual(measureOf(made.crops[0], 'farms'), 'farms');
});

test('the published file: every region without a value has a reason, and the page has a place for the chart of every item', () => {
  const page = fs.readFileSync(path.join(site, 'crops-by-region.html'), 'utf8');
  D.crops.forEach(c => {
    assert.ok(page.includes(`<div class="cr-chart" data-crop="${c.key}"></div>`), c.key);
    c.measures.forEach(m => D.years.forEach(y => { for (let i = 0; i < D.ids.length; i++) { const f = figure(D, c.key, m, y, i); assert.ok(f.v != null || f.none || f.flag === 'D' || f.flag === 'NA', `${c.key} ${m} ${y} ${i}`); } }));
  });
});

test("the page's sentence on what changed is the chart's", () => {
  const page = fs.readFileSync(path.join(site, 'crops-by-region.html'), 'utf8'), R = changes(D, 'cuerdas');
  const n = R.length, up = R.filter(r => r.change > 0).length, down = R.filter(r => r.change < 0).length, all = D.crops.filter(c => c.group === 'crops').length;
  assert.ok(page.includes(`${n} of the ${all} crops have a figure for Puerto Rico in both censuses. ${up} of them had more cuerdas in 2022 than in 2018, ${down} had fewer`));
  assert.ok(page.includes(`${R[0].name.toLowerCase()} (${R[0].change.toLocaleString('en-US')} cuerdas more)`) && page.includes(`${R[n - 1].name.toLowerCase()} (${(-R[n - 1].change).toLocaleString('en-US')} fewer)`));
});

test("a region's items with the most cuerdas: totals left out, a withheld item named and never drawn as zero, and every municipio in one region", () => {
  const { regionTop } = globalThis.CropsPage;
  assert.deepStrictEqual(regionTop(made, 1, 2), { top: [{ key: 'n', name: 'N', from: 1, to: 90 }, { key: 'c', name: 'C', from: null, to: 6 }], withheld: ['A'] });
  assert.deepStrictEqual(D.regions.flatMap(r => r.municipios).filter((x, i, all) => all.indexOf(x) === i).length, 78);
  D.regions.forEach((r, i) => {
    const { top, withheld } = regionTop(D, i + 1, 10);
    assert.strictEqual(top.length, 10, r.name);
    top.forEach(x => { assert.ok(!D.crops.find(c => c.key === x.key).total); assert.ok(!withheld.includes(x.name)); });
  });
  assert.strictEqual(regionTop(D, 1, 10).top[0].key, 'coffee');
});
