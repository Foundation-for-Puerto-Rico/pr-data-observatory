// "Walk out of a tsunami zone" of the Simulations page (site/js/tsunami_page.js; docs/simulations.md): its minutes, colors, order and address.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
require(path.join(SITE, 'js', 'tsunami_page.js'));
const { STEPS, DELAYS, left, color, share, ranked, readHash, writeHash } = globalThis.TsunamiPage;
const D = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'tsunami_walk.json'), 'utf8'));

test('a walk starts after the wait and ends at the edge of the zone', () => {
  assert.deepStrictEqual([left(8, 0, 5), left(8, 5, 5), left(8, 10, 5), left(8, 15, 5)], [8, 8, 3, 0]);
});

test('green is safe, and the color darkens with the minutes left', () => {
  assert.strictEqual(color(-1), color(0));
  assert.strictEqual(new Set([0, 1, 6, 11, 21].map(color)).size, 5);
  assert.deepStrictEqual([color(5), color(10), color(20)], [color(1), color(6), color(11)]);
});

test('the share of streets grows from the moment people leave', () => {
  const c = D.coasts.north;
  assert.strictEqual(share(c, 4, 5), 0);
  assert.strictEqual(share(c, 15, 5), c.safe[10]);
  assert.strictEqual(share(c, 999, 0), 100);
});

test('the page offers the waits of the file, and lists the municipios with the most residents without time first', () => {
  assert.deepStrictEqual(DELAYS, D.delays);
  for (const c of Object.values(D.coasts)) for (const [k, w] of DELAYS.entries()) {
    const R = ranked(c, w);
    assert.strictEqual(R.length, c.municipios.length);
    assert.ok(R.every((r, i) => r.n === r.late[k] && (!i || R[i - 1].n >= r.n)));
  }
});

test('the address keeps the coast, the wait and the minute beside the other sections, and ignores anything else', () => {
  const h = writeHash('#c=3&x=-66.7,18.3&f=1&fm=2&tc=n&td=0&tm=2', { coast: 'south', wait: 10, minute: 15 });
  assert.strictEqual(h, 'c=3&x=-66.7,18.3&f=1&fm=2&tc=s&td=10&tm=15');
  assert.deepStrictEqual(readHash('#' + h), { coast: 'south', wait: 10, minute: 15 });
  assert.deepStrictEqual(readHash('#tc=z&td=7&tm=3'), { coast: 'north', wait: 0, minute: STEPS[0] });
  assert.deepStrictEqual(readHash(''), { coast: 'north', wait: 0, minute: 0 });
});
