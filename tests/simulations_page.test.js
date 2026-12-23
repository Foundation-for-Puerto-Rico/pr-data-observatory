// The Simulations page's arithmetic (site/js/simulations_page.js, site/js/sim_player.js) on made-up figures and on the published files (surge_surface.py, exposure.py).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
require(path.join(SITE, 'js', 'simulations_page.js'));
require(path.join(SITE, 'js', 'sim_player.js'));
const { unpack, classIn, lookup, rows, island, readHash } = globalThis.SimulationsPage;
const json = (f) => JSON.parse(fs.readFileSync(path.join(SITE, 'data', f), 'utf8'));

test('a pixel gives back the depth class of each of the five categories', () => {
  const cls = [0, 1, 2, 3, 4], v = unpack(cls[0] + 8 * cls[1], cls[2] + 8 * cls[3], cls[4]);
  assert.deepStrictEqual([1, 2, 3, 4, 5].map(c => classIn(v, c)), cls);
  assert.strictEqual(unpack(0, 0, 0), 0);
});

test('screen pixels find their column or row, and -1 outside the picture, also when the axis runs down (north to south)', () => {
  assert.deepStrictEqual([...lookup(5, (i) => i, 1, 4, 3)], [-1, 0, 1, 2, -1]);
  assert.deepStrictEqual([...lookup(4, (i) => 18.5 - i * 0.25, 18.4, 17.9, 2)], [-1, 0, 1, -1]);
});

test('play goes to the end and stops there', () => {
  assert.strictEqual(globalThis.SimPlayer.next(0, 5), 1);
  assert.strictEqual(globalThis.SimPlayer.next(4, 5), null);
});

test('the address keeps the category and the municipio, and ignores anything else', () => {
  assert.deepStrictEqual(readHash('#c=4&m=72061'), { c: 4, m: '72061' });
  assert.deepStrictEqual(readHash('#c=9&m=<b>'), { c: 1, m: '' });
});

test('the page adds up to the figures of the exposure series, category by category', () => {
  const M = json('surge_surface.json'), X = json('exposure_municipio.json');
  let last = 0;
  for (const c of [1, 2, 3, 4, 5]) {
    const r = island(M, X, c), R = rows(M, X, c);
    assert.strictEqual(R.reduce((a, q) => a + q.pop, 0), r.pop, `category ${c}: every municipio with residents is in the table`);
    assert.ok(r.pop > last && r.deep <= r.pop, `category ${c}`); last = r.pop;
    assert.ok(R.every((q, i) => !i || R[i - 1].pop >= q.pop));
  }
});
