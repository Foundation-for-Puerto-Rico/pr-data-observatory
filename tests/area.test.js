// "Count only this area" (site/js/core/area.js, points.js, app.js MapArea; docs/regions.md): the layers of places counted inside the area of the Region menu.
//  - each place is in one representative and one senatorial district, so the districts add up to the whole layer;
//  - a municipio that is whole in a district gives it all its places; a divided one gives each place to the district that holds it, or to its nearest one;
//  - a region and a municipio count by the municipio each place carries; an area is off until a person turns it on.
// Run: node --test tests/area.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..'), read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8').replace(/\r\n/g, '\n');
const data = (f) => JSON.parse(read('site/data/' + f));
const A = require(path.join(ROOT, 'site/js/core/area.js')), RF = require(path.join(ROOT, 'site/js/core/regionfilter.js')), F = require(path.join(ROOT, 'site/js/core/facilities.js'));
const files = { features: data('legislative_districts.geojson').features, districts: data('geo/districts.json').districts };
const regions = data('geo/regions.json').regions, munis = data('municipios.geojson').features;
const isPoints = (d) => d.features && d.features.length && d.features.every(f => f.geometry && f.geometry.type === 'Point' && f.properties.municipio);
const LAYERS = Object.entries(F.LAYERS).filter(([, L]) => !L.area && !L.line && L.file && fs.existsSync(path.join(ROOT, 'site/data', L.file))).map(([k, L]) => [k, data(L.file)]).filter(x => isPoints(x[1]));
const count = (r, d) => { const a = A.make(r, files); return d.features.filter(f => a.has(f)).length; };

test('every layer of places: the senatorial, the representative districts and the municipios each add up to the file', () => {
  assert.ok(LAYERS.length > 15, String(LAYERS.length));
  const sets = { senate: RF.DISTRICTS.filter(d => d.kind === 'senate'), house: RF.DISTRICTS.filter(d => d.kind === 'house'), muni: RF.munisOf(munis), tourism: regions.filter(r => r.kind === 'tourism') };
  for (const [name, rs] of Object.entries(sets)) {
    const areas = rs.map(r => A.make(r, files));
    for (const [k, d] of LAYERS) for (const f of d.features) assert.strictEqual(areas.filter(a => a.has(f)).length, 1, `${k}, ${name}: ${f.properties.name || f.properties.id} is in one`);
  }
});

test('II Bayamón: its municipios, and a count that its five representative districts add up to', () => {
  const sd2 = RF.DISTRICTS.find(d => d.id === 'sd-2'), a = A.make(sd2, files), name = (c) => munis.find(m => m.properties.GEOID.startsWith(c)).properties.municipality;
  assert.deepStrictEqual([...a.ids].map(name).sort(), ['Bayamón', 'Cataño', 'Guaynabo', 'Toa Alta', 'Toa Baja']);
  assert.deepStrictEqual([...a.split].map(name), ['Guaynabo'], 'Guaynabo is divided with another district');
  const s = data('public_schools.geojson'), n = count(sd2, s);
  assert.ok(n > 0 && n < s.features.length);
  assert.strictEqual([6, 7, 8, 9, 10].reduce((t, k) => t + count(RF.DISTRICTS.find(d => d.id === 'rd-' + k), s), 0), n);
  assert.ok(count(sd2, { features: s.features.filter(f => f.properties.municipio === 'Guaynabo') }) < s.features.filter(f => f.properties.municipio === 'Guaynabo').length, 'a divided municipio gives only its part');
});

test('a divided municipio: the district that holds the place; with none, the nearest; never one of another municipio', () => {
  const box = (n, w, e) => ({ properties: { n }, geometry: { type: 'Polygon', coordinates: [[[w, 18], [e, 18], [e, 18.1], [w, 18.1], [w, 18]]] } });
  const fs2 = { features: [box(1, -66.3, -66.2), box(2, -66.2, -66.1), box(6, -66.1, -66)], districts: [{ kind: 'house', n: 1, ids: ['72001'] }, { kind: 'house', n: 2, ids: ['72001'] }, { kind: 'house', n: 6, ids: ['72003'] }, { kind: 'senate', n: 1, ids: ['72001'] }] };
  const pt = (x, y, geoid) => ({ properties: { geoid }, geometry: { coordinates: [x, y] } }), at = (d, f) => A.make({ id: 'x', district: d }, fs2).has(f);
  assert.ok(at({ n: 1 }, pt(-66.25, 18.05, '72001')) && !at({ n: 2 }, pt(-66.25, 18.05, '72001')));
  assert.ok(at({ n: 2 }, pt(-66.12, 17.99, '72001')), 'on the coast: the nearest');
  assert.ok(at({ n: 2 }, pt(-66.05, 18.05, '72001')) && !at({ n: 6 }, pt(-66.05, 18.05, '72001')), 'the districts of its own municipio only');
  assert.ok(at({ s: 2 }, pt(-66.5, 18.5, '7200312345')), 'whole in one district: no outline is asked, and a longer code is read by its first five digits');
  assert.ok(!at({ n: 1 }, pt(-66.25, 18.05, '')), 'no municipio, no district');
});

test('the menu lists the 78 municipios last, with ids an address can carry', () => {
  const ms = RF.munisOf(munis), VS = require(path.join(ROOT, 'site/js/core/viewstate.js'));
  assert.strictEqual(ms.length, 78); assert.strictEqual(new Set(ms.map(m => m.id)).size, 78);
  for (const m of ms) { assert.match(m.id, /^m-72\d{3}$/); assert.strictEqual(VS.parse('#rg=' + m.id).rg, m.id); }
  const html = RF.options([...regions, ...RF.DISTRICTS, ...ms], 'en');
  assert.ok(html.indexOf('label="Municipalities"') > html.indexOf('label="Representative districts"'));
  assert.match(html, /<option value="m-72021">Bayamón<\/option>/);
});

test('off until it is turned on, kept in the address, and named in the download', () => {
  const html = read('site/index.html'), app = read('site/js/app.js'), pts = read('site/js/points.js');
  assert.match(html, /<label class="ws-switch" id="regionCountRow" hidden><input type="checkbox" id="regionCount"><span><\/span>/);
  assert.match(app, /ra: MapArea\.on\(\) \? '1' : null/);
  assert.match(app, /if \(!rgLink\) areaOn = false;/, 'no area, nothing to count in');
  assert.match(pts, /note: ar \? areaText\(sc\) : undefined/);
  assert.ok(JSON.parse(read('i18n_src/pages.json')).pages.map.modules.points.scripts.includes('core/area.js'));
});

test('one area at a time: the area takes the place of the tourism regions of the Insights', () => {
  const ws = read('site/js/ws_map.js'), pts = read('site/js/points.js');
  assert.match(ws, /function area\(\) \{ if \(MapArea\.on\(\)\) W\.regions\.clear\(\); onChange\(\);/, 'the filter leaves the address, the map and the table too');
  assert.match(ws, /widgets, area, bench/);
  assert.match(pts, /const R = sc \? new Set\(\) : W\.regions;/);
});
