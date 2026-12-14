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
