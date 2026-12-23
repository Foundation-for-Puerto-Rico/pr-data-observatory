// The road closure simulation (site/js/closures.js, closures_page.js; docs/simulations.md): on a small made-up network, and against road_closures.py on the published files.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
const { Roads } = require(path.join(SITE, 'js', 'roads.js'));
require(path.join(SITE, 'js', 'closures.js'));
require(path.join(SITE, 'js', 'closures_page.js'));
const { readClosed, writeClosed, color, bridgeName } = globalThis.ClosuresPage;
const D = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'road_closures.json'), 'utf8'));
const bin = fs.readFileSync(path.join(SITE, 'data', 'roads.bin'));
const net = globalThis.Closures.create(new Roads(bin.buffer.slice(bin.byteOffset, bin.byteOffset + bin.length)), D);
const near = (a, b, tol) => Math.abs(a - b) <= tol;

test('with nothing closed no one is cut off or delayed, and every block reaches a hospital', () => {
  const r = net.run([]);
  assert.deepStrictEqual([r.cut, r.late, r.most, r.blocks.length], [0, 0, 0, 0]);
  assert.ok(net.base.every(isFinite));
  assert.strictEqual(net.residents.reduce((a, b) => a + b, 0), D.residents);
});

test('the browser gives the result of road_closures.py for every bridge listed', () => {
  for (const b of D.bridges) {
    const r = net.run([net.at(b.at[0], b.at[1], 60)]);
    assert.strictEqual(r.cut, b.cut, `${b.id}: cut off`);
    assert.ok(near(r.late, b.late, Math.max(1, b.late * 0.03)), `${b.id}: ${r.late} delayed, ${b.late} in the file`);   // a block a few seconds from the 5-minute line can fall on either side
    assert.ok(near(r.most, b.most_min, 0.1), `${b.id}: longest added drive`);
    assert.strictEqual(r.barrios.reduce((a, q) => a + q.cut + q.late, 0), r.cut + r.late, `${b.id}: the barrios add up`);
  }
});

test('the four real closures give what the page says about them', () => {
  const [rioAbajo, sanLorenzo, saltoArriba, antigua] = D.events.map(id => D.bridges.find(b => b.id === id));
  assert.ok(rioAbajo.cut > 0);
  assert.ok(sanLorenzo.cut === 0 && sanLorenzo.late > 0);
  assert.ok(saltoArriba.cut === 0 && saltoArriba.late === 0 && saltoArriba.most_min < 1);
  assert.ok(antigua.cut === 0 && antigua.late > 0, 'the miss: the news said it was the only way out');
});

test('closing more roads never helps anyone, and opening them again gives the start', () => {
  const c = D.listed.late.slice(0, 3).map(id => D.bridges.find(b => b.id === id)).map(b => net.at(b.at[0], b.at[1], 60));
  let last = 0;
  for (let n = 1; n <= c.length; n++) { const r = net.run(c.slice(0, n)); assert.ok(r.cut + r.late >= last); last = r.cut + r.late; }
  assert.strictEqual(net.run([]).late, 0);
});

test('both roadways of a divided road close together', () => {
  const b = D.bridges.find(x => x.road === 'PR-52');
  assert.strictEqual(net.at(b.at[0], b.at[1], 60).edges.length, 2);
});

test('a point far from any road closes nothing', () => assert.strictEqual(net.at(-66.5, 18.9, 100), null));

test('the address keeps the closed roads beside the other simulation, and ignores anything else', () => {
  const h = writeClosed('#c=3&m=72061', [[-66.7, 18.3], [-66.1, 18.25]]);
  assert.strictEqual(h, 'c=3&m=72061&x=-66.70000,18.30000;-66.10000,18.25000');
  assert.deepStrictEqual(readClosed('#' + h), [[-66.7, 18.3], [-66.1, 18.25]]);
  assert.deepStrictEqual(readClosed('#x=1,2;<b>;-66.1'), []);
  assert.strictEqual(writeClosed('#' + h, []), 'c=3&m=72061');
});

test('colors follow the added minutes, and a bridge is named in both languages', () => {
  assert.strictEqual(new Set([color(Infinity), color(20), color(6)]).size, 3);
  const tr = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k]), b = { road: 'PR-111', km: 64.2, off: false, over: ['creek', 'Salto Arriba'] };
  assert.strictEqual(bridgeName(b, tr, false), 'Bridge on PR-111, km 64.2, over Salto Arriba Creek');
  assert.strictEqual(bridgeName(b, tr, true), 'Bridge on PR-111, km 64.2, over la Quebrada Salto Arriba');
  assert.strictEqual(bridgeName({ road: null, km: null, off: false, over: null }, tr, false), 'Bridge on a local road');
});
