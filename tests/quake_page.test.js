// "Earthquake shaking" of the Simulations page (site/js/quake_page.js; docs/simulations.md): its sums, order, colors and address.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
require(path.join(SITE, 'js', 'quake_page.js'));
const { COLORS, from, ranked, readHash, writeHash } = globalThis.QuakePage;
const D = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'quake_shaking.json'), 'utf8'));

test('the residents from an intensity up add its class and the stronger ones', () => {
  assert.deepStrictEqual([4, 7, 9].map(c => from([1, 2, 4, 8, 16, 32], c)), [63, 56, 32]);
});

test('every zone has a color, the same as on the map layer', () => {
  const layer = fs.readFileSync(path.join(SITE, 'js', 'core', 'facilities.js'), 'utf8');
  for (const f of D.zones.features) assert.ok(COLORS[f.properties.c]);
  assert.ok(layer.includes(`colors: ['${Object.values(COLORS).join("', '")}']`));
});

test('the municipios go from the most shaken, all of them, for each earthquake', () => {
  D.events.forEach((e, i) => {
    const R = ranked(D, i), strong = (r) => { for (let c = 9; c > 4; c--) if (from(r.n, c)) return c; return 4; };
    assert.strictEqual(R.length, 78);
    assert.ok(R.every((r, k) => !k || strong(R[k - 1]) >= strong(r)));
  });
  assert.strictEqual(ranked(D, 2)[0].n[5] > 0, true);
});

test('the address keeps the earthquake beside the other sections, and ignores anything else', () => {
  assert.strictEqual(writeHash('#c=3&tc=n&eq=1', 4), 'c=3&tc=n&eq=4');
  assert.deepStrictEqual(['#eq=4', '#eq=5', '#eq=x', '#eq=', ''].map(h => readHash(h, 5)), [4, 0, 0, 0, 0]);
});
