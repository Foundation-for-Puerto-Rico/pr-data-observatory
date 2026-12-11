// The colors of the surface heat image (site/js/core/surfscale.js, decision 88): the page reads each pixel's step from its color, so the palette it rebuilds from
// heat_surface.json must be the PNG's own palette, color for color (surface_image.py writes it with Python's rounding; a mismatch would drop those pixels).
// Run: node --test tests/surfscale.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const SITE = path.join(__dirname, '..', 'site');
const SS = require(path.join(SITE, 'js', 'core', 'surfscale.js'));

function plte(file) {
  const b = fs.readFileSync(file);
  for (let i = 8; i < b.length;) {
    const n = b.readUInt32BE(i), type = b.toString('latin1', i + 4, i + 8);
    if (type === 'PLTE') return [...Array(n / 3).keys()].map(k => [b[i + 8 + 3 * k], b[i + 9 + 3 * k], b[i + 10 + 3 * k]]);
    i += 12 + n;
  }
  throw new Error('no PLTE');
}

for (const name of ['heat_surface.json', 'night_heat_surface.json']) test(`${name}: the palette rebuilt from the scale is the image's own, step for step (index 0 transparent)`, () => {
  const meta = JSON.parse(fs.readFileSync(path.join(SITE, 'data', name), 'utf8'));
  const pal = plte(path.join(SITE, 'data', meta.image));
  const st = meta.stored || { steps: SS.STEPS, stops: meta.scale.stops };   // an image that stores more than its scale says so (surface_image.py, reach)
  assert.strictEqual(pal.length, st.steps + 1);
  for (let k = 0; k < st.steps; k++) assert.deepStrictEqual(SS.at(st.stops, k / (st.steps - 1)).map(SS.roundEven), pal[k + 1], `step ${k + 1}`);
  assert.strictEqual(new Set(pal.slice(1).map(c => c.join())).size, st.steps, 'every step has its own color');
});

test('heat_surface.json: the stored range reaches beyond the scale, and a stored step on the scale has the scale\'s color', () => {
  const meta = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'heat_surface.json'), 'utf8')), sc = meta.scale, st = meta.stored;
  assert.ok(st && st.low < sc.low && st.high > sc.high && st.steps <= 255);
  let on = 0;
  for (let k = 1; k <= st.steps; k++) {
    const v = st.low + (k - 1) / (st.steps - 1) * (st.high - st.low), t = (v - sc.low) / (sc.high - sc.low);
    if (t < 0 || t > 1) continue;
    on++;
    const a = SS.at(st.stops, (k - 1) / (st.steps - 1)), b = SS.at(sc.stops, t);
    for (let j = 0; j < 3; j++) assert.ok(Math.abs(a[j] - b[j]) < 1e-6, `step ${k}`);
  }
  assert.ok(on >= SS.STEPS - 1);
});

test('roundEven is Python\'s round(): halves go to the even neighbor', () => {
  assert.deepStrictEqual([0.5, 1.5, 2.5, 3.5, 2.4, 2.6, 7].map(SS.roundEven), [0, 2, 2, 4, 2, 3, 7]);
});
