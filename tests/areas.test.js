// The layers by tract, hexagon, ZIP code and subbarrio in the Insights (site/js/areas.js; docs/workspace.md, "Tracts and hexagons"), and the colors a person
// picks for a layer in its legend (site/js/core/facilities.js rampOf; docs/palettes.md, docs/view-state.md fc=).
// Run: node --test tests/areas.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.join(__dirname, '..'), read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8').replace(/\r\n/g, '\n');
const data = (f) => JSON.parse(read('site/data/' + f)), core = (n) => require(path.join(ROOT, 'site/js/core', n + '.js'));
const F = core('facilities'), P = core('palettes'), plain = (x) => JSON.parse(JSON.stringify(x));
const T = (s, o = {}) => s.replace(/\{(\w+)\}/g, (m, k) => (k in o ? o[k] : m));
const fmt = (v, d = 0) => Number(v).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const ctx = { window: {}, document: { getElementById: () => null }, T, Tn: (n, a, b, o = {}) => T(n === 1 ? a : b, { n, ...o }), esc: String, fmt, Core: { facilities: F, area: core('area') }, Facilities: { LAYERS: F.LAYERS } };
vm.runInNewContext(read('site/js/areas.js'), ctx);
const A = ctx.window.AreasView._test, MUNIS = data('municipios.geojson').features;
const files = {}, LAYERS = Object.entries(F.LAYERS).filter(([k, L]) => A.isArea(k, L)).map(([k, L]) => [k, L, files[L.file] = files[L.file] || data(L.file)]);
const reset = () => F.rampsRead('');

test('the classes of every area layer add up to its file, and every measure writes its values', () => {
  assert.ok(LAYERS.length >= 14);
  for (const [k, L, d] of LAYERS) {
    const ms = L.area.measures || [null];
    ms.forEach((m, i) => {
      if (m) L.area.pick = i;
      assert.strictEqual(plain(A.classes(k, d.features)).reduce((s, r) => s + r.n, 0), d.features.length, `${k} ${i}`);
      const M = A.measure(k), v = A.sorted(d.features, M.prop); assert.ok(v.length, `${k}: ${M.prop} is in the file`);
      if (M.num) assert.ok(!/NaN|undefined/.test(M.write(A.quantile(v, .5))), k);
    });
    if (L.area.measures) L.area.pick = 0;
    assert.match(A.count(k, 2), /^2 (hexagons|ZIP codes|subbarrios|municipios|census tracts)$/);
  }
});

test('the median and quartiles; ties at an end are counted, not listed', () => {
  assert.strictEqual(A.quantile([1, 2, 3, 10], .5), 2.5); assert.strictEqual(A.quantile([], .5), null);
  const f = (v) => ({ properties: { x: v } }), e = A.ends([...Array(8).fill(3), 4, 5, 6, 7, 8, 9, null].map(f), 'x');
  assert.deepStrictEqual(plain(e.high.rows.map(q => q.properties.x)), [9, 8, 7, 6, 5]);
  assert.deepStrictEqual(plain(e.low), { v: 3, n: 8 });
  assert.strictEqual(A.ends([1, 2, 3].map(f), 'x').low, null, 'few areas: one list');
});

test('every tract has a municipio the map knows, and nearly every hexagon falls in one', () => {
  const names = new Set(MUNIS.map(m => m.properties.municipality));
  for (const [k, , d] of LAYERS) {
    const none = d.features.filter(f => !names.has(A.homeOf(f, MUNIS))).length;
    if (/tract/.test(k) || k === 'crece') assert.strictEqual(none, 0, k); else assert.ok(none / d.features.length < .02, `${k}: ${none}`);
  }
});

test('the ramp picked for a layer: map and legend agree, a reversed measure stays reversed, kinds have no list', () => {
  reset(); assert.deepStrictEqual(F.areaSpec('businesses').colors, P.RAMPS.sunset);
  F.rampOf('businesses', 'blue'); assert.deepStrictEqual(F.areaSpec('businesses').colors, P.RAMPS.blue); assert.deepStrictEqual(F.areaSpec('tractincome').colors, P.RAMPS.sunset, 'one layer only');
  const html = F.legendHtml('businesses', data('businesses_hex.geojson')); for (const c of P.RAMPS.blue) assert.ok(html.includes(c)); assert.match(html, /value="blue" selected/);
  F.LAYERS.tracthome.area.pick = 2; F.rampOf('tracthome', 'green'); assert.deepStrictEqual(F.areaSpec('tracthome').colors, P.RAMPS.green.slice().reverse()); F.LAYERS.tracthome.area.pick = 0;
  for (const k of ['oz', 'districts', 'shaking']) { assert.ok(!F.canTint(k), k); assert.ok(!F.legendHtml(k, data(F.LAYERS[k].file)).includes('data-fac-ramp'), k); }
  for (const k of ['businesses', 'tractincome', 'hexgrid', 'broadband', 'subbarrios']) assert.ok(F.canTint(k), k);
  reset();
});

test('fc= in the address: written, read back, ignored when it does not read, and kept by both views', () => {
  reset(); F.rampOf('businesses', 'blue'); F.rampOf('tractincome', 'green');
  const h = F.rampsWrite('#c=18.2000,-66.3000,10&l=muni'); assert.strictEqual(h, '#c=18.2000,-66.3000,10&l=muni&fc=tractincome:green,businesses:blue');
  const V = core('viewstate'); assert.ok(V.write('3d', h, { b: '10' }).includes('fc=tractincome:green,businesses:blue')); assert.ok(V.write('2d', h, { bm: 'dark' }).includes('fc='));
  reset(); assert.deepStrictEqual(F.rampsRead(h).sort(), ['businesses', 'tractincome']); assert.strictEqual(F.rampOf('businesses'), 'blue');
  assert.deepStrictEqual(F.rampsRead(h), [], 'the same address changes nothing');
  F.rampsRead('#fc=constructor:blue,businesses:toString,__proto__:red,,x'); assert.strictEqual(F.rampOf('businesses'), 'sunset');
  F.rampOf('businesses', 'blue'); F.rampOf('businesses', 'sunset'); assert.ok(!F.rampsWrite(h).includes('fc='), 'the default takes it out');
  reset();
});

test('both views draw the pick, and the Insights load the script', () => {
  for (const f of ['facilities', 'facilities3d']) { const s = read(`site/js/${f}.js`); assert.match(s, /F\.rampsRead\(location\.hash\)/); assert.match(s, /dataset\.facRamp/); }
  assert.match(read('site/js/ws_map.js'), /js\/areas\.js\?v=\d+/);
});
