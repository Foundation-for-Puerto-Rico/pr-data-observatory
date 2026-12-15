// The views of the map in section 1 of the Tourism supply page (site/js/tourism_supply_map.js; docs/tourism-supply.md): every pin by default, near pins
// in groups, a heat map and hexagons. Run: node --test tests/tourism_supply_map.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const M = require(path.join(ROOT, 'site', 'js', 'tourism_supply_map.js'));
const total = (H) => H.v.reduce((s, v) => s + v, 0) * H.cellKm2;

test('the heat map: the density adds up to the places, peaks at a lone place and is 0 past the distance', () => {
  assert.strictEqual(M.density([]), null);
  const one = M.density([[18.2, -66.4]]);
  assert.ok(Math.abs(total(one) - 1) < 0.02, String(total(one)));
  assert.ok(Math.abs(one.max - 3 / (Math.PI * 4)) < 0.005, 'the top of the kernel at 2 km');
  assert.strictEqual(one.v[0], 0);
  const [[s, w], [n, e]] = one.bounds;
  assert.ok(s < 18.2 && n > 18.2 && w < -66.4 && e > -66.4);
  assert.ok((n - s) * 110.6 > 4 && (n - s) * 110.6 < 5.2, 'the picture spans the 2 km on each side');
  const two = M.density([[18.2, -66.4], [18.2, -66.4], [18.4, -66.0]]);
  assert.ok(Math.abs(total(two) - 3) < 0.05);
  assert.ok(Math.abs(two.max - 2 * one.max) < 0.02, 'two places at one point count twice');
});

test('the heat map lies where the places are: the fullest cell is at the point', () => {
  const H = M.density([[18.0, -67.0], [18.45, -66.1], [18.45, -66.1]]), k = H.v.indexOf(H.max), j = Math.floor(k / H.w), i = k % H.w, [[s, w], [n, e]] = H.bounds;
  assert.ok(Math.abs(w + (i + 0.5) / H.w * (e - w) + 66.1) < 0.004);
  assert.ok(Math.abs(n - (j + 0.5) / H.h * (n - s) - 18.45) < 0.004);
});

test('the colours: the ramp is the site\'s, low values fade out', () => {
  assert.deepStrictEqual(M.HEAT, require(path.join(ROOT, 'site', 'js', 'core', 'palettes.js')).RAMPS.sunset);
  assert.deepStrictEqual(M.heatColor(0), [243, 231, 155, 0]);
  assert.deepStrictEqual(M.heatColor(1).slice(0, 3), [92, 83, 165]);
  assert.ok(M.heatColor(0.1)[3] < M.heatColor(0.5)[3]);
});

test('the pins: a fixed mixed order keeps every place, and the size grows with the zoom', () => {
  const P = JSON.parse(read('site/data/tourism_places.json')), idx = P.names.map((_, i) => i), m = M.mixed(idx);
  assert.deepStrictEqual(m.slice().sort((a, b) => a - b), idx);
  assert.deepStrictEqual(M.mixed(idx), m);
  const part = (a) => a.filter(i => P.categories[P.type[i]] === 'GASTRONOMY').length / a.length;
  assert.ok(Math.abs(part(m.slice(-3000)) - part(idx)) < 0.03, 'the pins drawn last, on top, hold the share of each category');
  for (let z = 7; z < 18; z++) assert.ok(M.pinSize(z + 1) >= M.pinSize(z));
});

test('the page opens on every pin, offers the five views, and loads the grouping library only for the groups', () => {
  const page = read('site/js/tourism_supply_page.js'), html = read('site/tourism-supply.html'), es = JSON.parse(read('i18n_src/es/tourism_supply.json')), all = JSON.stringify(es);
  assert.match(page, /view: 'pins'/);
  const views = [...read('site/js/tourism_supply_map.js').match(/const VIEWS = \[(.*)\];/)[1].matchAll(/\['(\w+)', '([^']+)'\]/g)];
  assert.deepStrictEqual(views.map(v => v[1]), ['pins', 'groups', 'heat', 'hex2', 'hex10']);
  views.forEach(v => assert.ok(all.includes(JSON.stringify(v[2])), v[2]));
  assert.match(html, /id="tsViews" role="group"/);
  assert.doesNotMatch(page.match(/const LIBS = \[[\s\S]*?\];/)[0], /markercluster/);
  assert.match(page.match(/const GROUPS = \[[\s\S]*?\];/)[0], /markercluster/);
});
