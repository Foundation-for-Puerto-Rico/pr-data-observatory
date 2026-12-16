// The Land cover layer of the 2D map (site/js/landcover.js; docs/land-cover.md): reading each pixel's class back from the picture's colors.
// Run: node --test tests/landcover.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const SITE = path.join(__dirname, '..', 'site');
const read = (f) => fs.readFileSync(path.join(SITE, f), 'utf8');

/** landcover.js in a sandbox with just enough of Leaflet and the page for its top level to run; the canvas returns the given pixels. */
function load(pixels) {
  const pane = { style: {} };
  const ctx = { drawImage() {}, getImageData: () => ({ data: pixels }) };
  const sandbox = { window: {}, module: { exports: {} }, console, Math, Uint8Array, Set,
    map: { createPane() {}, getPane: () => pane }, document: { createElement: () => ({ getContext: () => ctx }) } };
  sandbox.window = sandbox;
  vm.runInNewContext(read('js/landcover.js'), sandbox);
  return sandbox.module.exports;
}

test('land cover: each pixel takes the class of the nearest color; transparent pixels have none', () => {
  const meta = JSON.parse(read('data/landcover_surface.json'));
  const hex = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  const px = [];
  meta.classes.forEach(c => px.push(...hex(c.color), 255));
  px.push(0, 0, 0, 0);                                                  // the sea
  const [r, g, b] = hex(meta.classes[3].color); px.push(r + 2, g - 1, b + 1, 255);   // a color smoothed by the browser still reads as its class
  const { lcIndex } = load(new Uint8ClampedArray(px));
  const out = lcIndex({ naturalWidth: px.length / 4, naturalHeight: 1 }, meta.classes);
  assert.deepStrictEqual([...out.idx], [...meta.classes.map(c => c.index), 0, 4]);
});

test('land cover: the published classes, their colors and the switch on the map', () => {
  const meta = JSON.parse(read('data/landcover_surface.json'));
  assert.deepStrictEqual(meta.classes.map(c => c.key), ['trees', 'range', 'crops', 'built', 'bare', 'flooded', 'water']);
  assert.strictEqual(new Set(meta.classes.map(c => c.color)).size, 7, 'one color per class');
  const html = read('index.html'), app = read('js/app.js');
  assert.ok(html.includes('id="lyLandcover"') && html.includes('id="landcoverLegend"'));
  assert.match(app, /addJs\('js\/landcover\.js\?v=\d+'\)/);
  assert.match(app, /landcover: 'lyLandcover'/);
});

test('land cover change: every pair of classes reads back from its color, and its two classes are in the legend', () => {
  const meta = JSON.parse(read('data/landcover_surface_change.json')), hex = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  assert.ok(meta.pairs.length > 20 && meta.pairs.every(p => p.from !== p.to));
  const keys = new Set(meta.classes.map(c => c.key));
  assert.ok(meta.pairs.every(p => keys.has(p.from) && keys.has(p.to)));
  for (const off of [0, 1, -1]) {                                       // one step of blue either way, as a browser may round it
    const px = new Uint8ClampedArray(meta.pairs.flatMap(p => { const [r, g, b] = hex(p.color); return [r, g, Math.max(0, Math.min(255, b + off)), 255]; }));
    const { lcIndex } = load(px);
    assert.deepStrictEqual([...lcIndex({ naturalWidth: meta.pairs.length, naturalHeight: 1 }, meta.pairs).idx], meta.pairs.map(p => p.index));
  }
  const sum = (k) => meta.classes.reduce((t, c) => t + c[k], 0);
  assert.ok(Math.abs(sum('became_ha') - meta.changed_ha) <= 4 && Math.abs(sum('was_ha') - meta.changed_ha) <= 4, 'what was gained and what was lost are the same land');
});

test('land cover change: zoomed out, a square takes the most common change of its cells, without the hidden classes', () => {
  const { lccBlock, lccBlocks } = load(new Uint8ClampedArray(0));
  assert.deepStrictEqual([8, 9, 10, 11, 14].map(lccBlock), [5, 5, 3, 1, 1]);
  const pix = { W: 4, H: 3, idx: Uint8Array.from([0, 1, 0, 0, 2, 2, 0, 3, 0, 0, 0, 0]) };
  const all = lccBlocks(pix, 2, 3, () => true);
  assert.deepStrictEqual([all.W, all.H, ...all.idx], [2, 2, 2, 3, 0, 0]);
  assert.deepStrictEqual([...lccBlocks(pix, 2, 3, v => v !== 2).idx], [1, 3, 0, 0]);
  assert.deepStrictEqual([...lccBlocks(pix, 1, 3, () => true).idx], [...pix.idx], 'at full detail every cell is its own square');
});

test('tree cover loss: each year reads back from its color and falls in one period of the legend', () => {
  const meta = JSON.parse(read('data/treeloss_surface.json')), hex = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
  for (const off of [0, 1, -1]) {
    const px = new Uint8ClampedArray(meta.years.flatMap(y => { const [r, g, b] = hex(y.color); return [r, g, Math.max(0, Math.min(255, b + off)), 255]; }));
    const { lcIndex } = load(px);
    assert.deepStrictEqual([...lcIndex({ naturalWidth: meta.years.length, naturalHeight: 1 }, meta.years).idx], meta.years.map(y => y.index));
  }
  assert.ok(meta.tree_cover_2000_pct > 45 && meta.tree_cover_2000_pct < 70, 'the legend states it');
  const { tlPeriod } = load(new Uint8ClampedArray(0));
  const per = meta.years.map((y, i) => tlPeriod(meta, i + 1));
  assert.deepStrictEqual([per[0], per[9], per[10], per[15], per[16], per[17], per[24]], [0, 0, 1, 1, 2, 3, 3]);
  assert.strictEqual(meta.periods[2].from, 2017); assert.strictEqual(meta.periods[2].to, 2017);
});

test('tree cover loss: the value under a point, at a cell and in a square', () => {
  const { lccValue } = load(new Uint8ClampedArray(0)), B = [0, 0, 4, 4], pix = { W: 4, H: 4 };
  const d = { k: 1, W: 4, H: 4, idx: Uint8Array.from({ length: 16 }, (_, i) => i + 1) };
  assert.strictEqual(lccValue(d, B, pix, { lng: 0.5, lat: 3.5 }), 1);
  assert.strictEqual(lccValue(d, B, pix, { lng: 3.5, lat: 0.5 }), 16);
  assert.strictEqual(lccValue(d, B, pix, { lng: 4.5, lat: 0.5 }), 0, 'outside the picture');
  assert.strictEqual(lccValue({ k: 2, W: 2, H: 2, idx: Uint8Array.from([1, 2, 3, 4]) }, B, pix, { lng: 3.5, lat: 3.5 }), 2);
});

test('tree cover loss: a square knows how much of it was lost, so that it can be drawn fainter', () => {
  const { lccBlocks } = load(new Uint8ClampedArray(0)), pix = { W: 4, H: 2, idx: Uint8Array.from([1, 0, 2, 2, 0, 0, 2, 1]) };
  const d = lccBlocks(pix, 2, 2, () => true);
  assert.deepStrictEqual([...d.idx], [1, 2]); assert.deepStrictEqual([...d.part], [0.25, 1]);
  assert.deepStrictEqual([...lccBlocks(pix, 2, 2, v => v !== 2).part], [0.25, 0.25], 'a hidden period does not count');
});

test('tree cover loss: the switch, its legend and what it must say', () => {
  const html = read('index.html'), app = read('js/app.js'), js = read('js/landcover.js');
  assert.ok(html.includes('id="lyTreeLoss"') && html.includes('id="treeLossLegend"'));
  assert.match(app, /treeloss: 'lyTreeLoss'/);
  assert.match(js, /it is not deforestation/); assert.match(js, /Years before 2011 were made with an older method/);
  assert.match(js, /Hansen\/UMD\/Google\/USGS\/NASA/, 'the credit the publisher asks for');
  assert.doesNotMatch(js, /may be regrowth after Hurricane/, 'measured on 2026-12-16: docs/tree-cover-loss.md');
});
