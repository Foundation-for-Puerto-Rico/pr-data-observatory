// One municipality in focus, and the address of a comparison (site/js/core/munifocus.js, docs/municipality-focus.md):
//  - the cover outside a municipality is one polygon with a hole for each of its parts, so islands and separate parts stay in sight (Vieques, Culebra, Ponce's
//    Caja de Muertos) and a hole inside a part is covered again;
//  - a point is inside only when it is inside a part and not in one of its holes: the test for "outside takes no click";
//  - a municipality is known by its GEOID; an old link's name, with or without accents, finds the same one;
//  - a comparison holds known municipalities, each once, at most four; adding, removing, moving and replacing never duplicate or lose one;
//  - the comparison's address reads back to the state that wrote it, and what does not read (an unknown id, a made-up dataset, a prototype name) is left out;
//  - the map page writes mf= and keeps old name links as they were; the 3D view keeps mf= as a key it does not use.
// Run: node --test tests/munifocus.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8').replace(/\r\n/g, '\n');
const MF = require(path.join(ROOT, 'site', 'js', 'core', 'munifocus.js'));
const VS = require(path.join(ROOT, 'site', 'js', 'core', 'viewstate.js'));
const munis = JSON.parse(read('site/data/municipios.geojson')).features;
const IX = MF.index(munis);
const geom = (name) => IX.byId[IX.find(name)].geometry;

test('the 78 municipios are indexed by GEOID, and a name finds its GEOID with or without accents', () => {
  assert.strictEqual(IX.ids.length, 78);
  assert.strictEqual(new Set(IX.ids).size, 78);
  assert.strictEqual(IX.find('Arecibo'), '72013');
  assert.strictEqual(IX.find('72013'), '72013');
  assert.strictEqual(IX.find('mayaguez'), IX.find('Mayagüez'));
  assert.strictEqual(IX.find(' PONCE '), '72113');
  assert.strictEqual(IX.find('Atlantis'), null);
  assert.strictEqual(IX.find('99999'), null);
  assert.strictEqual(IX.find('constructor'), null, 'a name of Object.prototype is no municipality');
  assert.strictEqual(IX.nameOf('72013'), 'Arecibo');
});

test('the cover has one hole for each part of the municipality: islands and separate parts stay in sight', () => {
  for (const f of munis) {
    const parts = MF.parts(f.geometry), m = MF.mask(f.geometry);
    assert.strictEqual(m.veil.length, parts.length + 1, f.properties.municipality + ': the world, then one hole for each part');
    assert.deepStrictEqual(m.veil[0], MF.WORLD);
    assert.strictEqual(m.outline.length, parts.length);
    parts.forEach((p, k) => { assert.strictEqual(m.veil[k + 1].length, p[0].length); assert.deepStrictEqual(m.veil[k + 1][0], [p[0][0][1], p[0][0][0]], 'latitude first, for Leaflet'); });
    assert.strictEqual(m.islands.length, parts.reduce((t, p) => t + p.length - 1, 0), 'one cover for each hole inside a part');
  }
  assert.ok(MF.parts(geom('Culebra')).length > 1, 'Culebra has more than one part');
  assert.ok(MF.parts(geom('Ponce')).length > 1, 'Ponce has Caja de Muertos');
  assert.ok(MF.parts(geom('Vieques')).length >= 1);
});

test('a hole inside a part is not the municipality: it is covered and a point in it is outside', () => {
  const g = { type: 'MultiPolygon', coordinates: [[[[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]], [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]], [[[20, 0], [22, 0], [22, 2], [20, 2], [20, 0]]]] };
  assert.strictEqual(MF.contains(g, 1, 1), true);
  assert.strictEqual(MF.contains(g, 5, 5), false, 'in the hole');
  assert.strictEqual(MF.contains(g, 21, 1), true, 'in the second part');
  assert.strictEqual(MF.contains(g, 15, 1), false, 'between the parts');
  const m = MF.mask(g);
  assert.strictEqual(m.veil.length, 3); assert.strictEqual(m.islands.length, 1);
  assert.deepStrictEqual(MF.bounds(g), [[0, 0], [10, 22]]);
  assert.strictEqual(MF.bounds({ type: 'Point', coordinates: [0, 0] }), null);
});

test('a point is inside its own municipality and outside every other one', () => {
  const center = (g) => { const b = MF.bounds(g); return [(b[0][1] + b[1][1]) / 2, (b[0][0] + b[1][0]) / 2]; };
  // the town of each: a point known to be on its land
  const at = { Arecibo: [-66.7180, 18.4720], Ponce: [-66.6140, 18.0110], Vieques: [-65.4430, 18.1260], Culebra: [-65.3010, 18.3030], 'San Juan': [-66.1057, 18.4655] };
  for (const [name, [x, y]] of Object.entries(at)) {
    assert.strictEqual(MF.contains(geom(name), x, y), true, name + ' holds its own town');
    const others = munis.filter(f => f.properties.municipality !== name && MF.contains(f.geometry, x, y)).map(f => f.properties.municipality);
    assert.deepStrictEqual(others, [], 'no other municipality holds the town of ' + name);
  }
  const [ax, ay] = center(geom('Arecibo'));
  assert.strictEqual(MF.contains(geom('Ponce'), ax, ay), false);
  const b = MF.bounds(geom('Vieques'));
  assert.ok(b[0][0] > 18 && b[1][0] < 18.3 && b[0][1] > -65.7 && b[1][1] < -65.2, 'the frame of Vieques is Vieques');
  const c = MF.bounds(geom('Culebra'));
  assert.ok(c[1][1] > -65.25, 'the frame of Culebra reaches its eastern islets');
});

test('a comparison holds known municipalities, each once, at most four', () => {
  assert.deepStrictEqual(MF.set(['72013', '72113', '72013', '99999', 'x', '72127', '72049', '72147'], IX.byId), ['72013', '72113', '72127', '72049']);
  assert.deepStrictEqual(MF.add(['72013'], '72113', IX.byId), ['72013', '72113']);
  assert.deepStrictEqual(MF.add(['72013', '72113'], '72013', IX.byId), ['72013', '72113'], 'no duplicate');
  assert.deepStrictEqual(MF.add(['72013', '72113', '72127', '72049'], '72147', IX.byId), ['72013', '72113', '72127', '72049'], 'a fifth is not taken');
  assert.deepStrictEqual(MF.remove(['72013', '72113', '72127'], '72113'), ['72013', '72127']);
  assert.deepStrictEqual(MF.move(['a', 'b', 'c'], 'c', -1), ['a', 'c', 'b']);
  assert.deepStrictEqual(MF.move(['a', 'b', 'c'], 'a', -1), ['a', 'b', 'c'], 'the first cannot move earlier');
  assert.deepStrictEqual(MF.move(['a', 'b', 'c'], 'c', 1), ['a', 'b', 'c']);
  assert.deepStrictEqual(MF.replace(['a', 'b', 'c'], 'b', 'x'), ['a', 'x', 'c']);
  assert.deepStrictEqual(MF.replace(['a', 'b', 'c'], 'a', 'c'), ['c', 'b', 'a'], 'replacing with one already there swaps them: none twice, none lost');
  const ids = ['a', 'b']; MF.move(ids, 'b', -1); MF.replace(ids, 'a', 'z'); assert.deepStrictEqual(ids, ['a', 'b'], 'the list given is not changed');
  assert.strictEqual(MF.MAX, 4);
});

test('the address of a comparison reads back to the state that wrote it', () => {
  const s = { m: ['72013', '72113', '72127', '72049'], rows: [{ key: 'population', norm: 'value' }, { key: 'population', norm: 'perkm2' }, { key: 'vital_enrolled', norm: 'value' }], map: { key: 'vital_enrolled', norm: 'value' }, year: 2022, topic: 'health', bm: 'dark', same: true, diff: true, pair: [0, 3] };
  const h = MF.writeCompare(s);
  assert.strictEqual(h, '#m=72013,72113,72127,72049&i=population,population~perkm2,vital_enrolled&mi=vital_enrolled&y=2022&t=health&bm=dark&ss=1&d=1&pp=0,3');
  const r = MF.readCompare(h, { valid: IX.byId });
  assert.deepStrictEqual(r.m, s.m); assert.strictEqual(r.year, 2022); assert.strictEqual(r.topic, 'health'); assert.strictEqual(r.bm, 'dark');
  assert.strictEqual(r.same, true); assert.strictEqual(r.diff, true); assert.deepStrictEqual(r.pair, [0, 3]);
  assert.deepStrictEqual(r.rows.map(x => [x.key, x.norm]), [['population', null], ['population', 'perkm2'], ['vital_enrolled', null]]);
  assert.strictEqual(MF.writeCompare({ ...r, rows: r.rows, map: r.map }), h, 'written again unchanged');
  assert.strictEqual(MF.writeCompare({ m: [], rows: [] }), '');
});

test('what does not read in a comparison address is left out', () => {
  const has = (k) => ['population', 'poverty_pct'].includes(k), offers = (k, n) => k === 'population' && n === 'perkm2';
  const r = MF.readCompare('#m=72013,nope,72013,99999,72113&i=population~perkm2,constructor,poverty_pct~perkm2,__proto__,population~perkm2,a%20b&mi=toString&y=20x2&bm=DARK&ss=yes&pp=0,7&t=<b>', { valid: IX.byId, has, offers });
  assert.deepStrictEqual(r.m, ['72013', '72113']);
  assert.deepStrictEqual(r.rows.map(x => [x.key, x.norm]), [['population', 'perkm2'], ['poverty_pct', null]], 'unknown datasets out, a rescaling a dataset does not offer becomes as published, a row once');
  assert.strictEqual(r.map, null); assert.strictEqual(r.year, null); assert.strictEqual(r.bm, null); assert.strictEqual(r.same, false); assert.strictEqual(r.pair, null); assert.strictEqual(r.topic, null);
  assert.deepStrictEqual(MF.readCompare('#m=72013&m=72113', { valid: IX.byId }).m, ['72013'], 'a key twice: the first counts');
  assert.deepStrictEqual(MF.readCompare('', {}).m, []);
  assert.deepStrictEqual(MF.readCompare('#m=%E0%A4%A', { valid: IX.byId }).m, [], 'a broken % does not throw');
});

test('the focus mode in the address: 1 alone, s with surroundings, anything else none', () => {
  assert.strictEqual(MF.modeOf('1'), 'hide'); assert.strictEqual(MF.modeOf('s'), 'show');
  for (const t of [null, undefined, '', '0', 'hide', 'constructor']) assert.strictEqual(MF.modeOf(t), null);
  assert.strictEqual(MF.modeText('hide'), '1'); assert.strictEqual(MF.modeText('show'), 's'); assert.strictEqual(MF.modeText(null), null);
});

test('mf= travels with the address: the 2D map writes it, both views keep it, and an old name link is unchanged', () => {
  const h = VS.write('2d', '#Arecibo&c=18.4,-66.7,11', { muni: 'Arecibo', mf: '1' });
  assert.match(h, /^#Arecibo&c=18\.4,-66\.7,11&mf=1$/);
  assert.match(VS.write('3d', h, { c: '18.4,-66.7,11' }), /mf=1/, 'the 3D view keeps a key it does not use');
  assert.strictEqual(VS.write('2d', h, { mf: null }), '#Arecibo&c=18.4,-66.7,11', 'Back to Puerto Rico and the surroundings toggle take it out or change it');
  assert.strictEqual(VS.write('2d', '#Ponce', {}), '#Ponce', 'an old link by name is written back as it came');
});

test('the map page: focus is wired, loads its module on use, and old name links select without focus', () => {
  const app = read('site/js/app.js'), html = read('site/index.html'), css = read('site/css/ws.css');
  assert.doesNotMatch(html, /core\/munifocus\.js/, 'not in the page: loaded on first use');
  assert.match(app, /addJs\('js\/core\/munifocus\.js\?v=\d+'\)/);
  assert.match(app, /focus: h\.mf === '1' \? 'hide' : h\.mf === 's' \? 'show' : false/, 'a link without mf= selects the municipality and leaves the island as it was');
  assert.match(app, /mf: S\.focus === 'hide' \? '1' : S\.focus === 'show' \? 's' : null/);
  assert.match(app, /function selectMuni\(name, \{ fly = true, focus \} = \{\}\)/, 'picking a municipality does not open the focus: the old behavior stays the default');
  assert.match(app, /setFocus\(focus === undefined \? S\.focus :/, 'with no focus option the current mode is kept');
  assert.match(app, /\$\('#muniFocus'\)\.onclick = \(\) => selectMuni\(name, \{ focus: true \}\)/, 'the focus opens from its own button');
  assert.match(app, /if \(focusOut\(e\.latlng\)\) return;/, 'a click outside the municipality in focus opens nothing');
  const click = app.slice(app.indexOf("map.on('click', e => {"));
  assert.ok(click.indexOf('Plan.picking') < click.indexOf('focusOut(e.latlng)') && click.indexOf('ECON.claims()') < click.indexOf('focusOut(e.latlng)'), 'the route planner and the Economy tab answer their own clicks first');
  assert.match(read('site/js/economy.js'), /if \(typeof focusOut === 'function' && focusOut\(e\.latlng\)\) return;/, 'nor does the Economy tab open the figures of a neighbor');
  assert.match(app, /if \(rgLink\) \{ rgLink = rfCtl \? rfCtl\.set\(null\) : null;/, 'focus turns the region filter off');
  assert.match(app, /if \(id && S\.focus\) \{ setFocus\(null\);/, 'a region turns the focus off');
  assert.match(app, /zIndex = 645/, 'the cover is over the markers and the town names (640)');
  assert.match(app, /className: 'focus-veil', interactive: true/, 'the cover takes the clicks');
  for (const id of ['focusBar', 'focusSel', 'focusCtx', 'focusCmp', 'focusBack']) assert.match(html, new RegExp(`id="${id}"`));
  assert.match(html, /id="focusBar"[^>]*hidden/, 'hidden until a municipality is in focus');
  assert.match(css, /\.focus-veil \{ fill: var\(--ws-map-bg\)/, 'the cover takes the map ground of the theme');
  assert.doesNotMatch(css.slice(css.indexOf('.focus-veil')), /backdrop-filter/);
});

test('an emptied table is told apart from a link that names no rows, and unknown indicators are named', () => {
  const none = MF.readCompare('#m=72013,72113', { valid: IX.byId });
  assert.strictEqual(none.given, false, 'no i= part: an older link, which the page opens with the overview'); assert.deepStrictEqual(none.rows, []);
  const empty = MF.readCompare('#m=72013,72113&i=', { valid: IX.byId });
  assert.strictEqual(empty.given, true, 'i= with nothing after it: the person removed every row'); assert.deepStrictEqual(empty.rows, []); assert.deepStrictEqual(empty.unknown, []);
  assert.strictEqual(MF.writeCompare(empty), '#m=72013,72113&i=', 'and it is written back, so a reload and a copied link keep the empty table');
  assert.strictEqual(MF.writeCompare(none), '#m=72013,72113', 'a state that was given no rows writes no i=');
  assert.strictEqual(MF.writeCompare({ ...empty, map: null, same: true }), '#m=72013,72113&i=&ss=1', 'the other parts follow an empty i=');
  assert.deepStrictEqual(MF.readCompare('#m=72013,72113&i=&ss=1', { valid: IX.byId }).same, true);
  const has = (k) => ['population', 'poverty_pct'].includes(k);
  const r = MF.readCompare('#m=72013&i=population,nope,poverty_pct,a%20b,population', { valid: IX.byId, has });
  assert.deepStrictEqual(r.rows.map(x => x.key), ['population', 'poverty_pct'], 'the valid rows stay, in their order, each once');
  assert.deepStrictEqual(r.unknown, ['nope', 'a b'], 'what was left out is named, so the page can say so');
  assert.strictEqual(r.given, true);
  const all = MF.readCompare('#m=72013&i=nope', { valid: IX.byId, has });
  assert.ok(all.given && !all.rows.length && all.unknown.length === 1, 'a link whose only row is unknown is not an older link: the overview does not take its place unasked');
  assert.deepStrictEqual(MF.readCompare('#m=72013&i=population~perkm2,population', { valid: IX.byId }).rows.map(x => [x.key, x.norm]), [['population', 'perkm2'], ['population', null]], 'a dataset and a rescaling make a row: population and people per km² are two');
});
