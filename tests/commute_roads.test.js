// Workers on the roads (commute_roads.py, decision 123): the island layer is in the shared list with a style both maps can draw, its legend, pop-up, hover
// text and note read the file, and the municipio file a pick loads holds every municipio, with lines that land on Puerto Rico and flows that add up.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

globalThis.T = (s, o) => o ? String(s).replace(/\{(\w+)\}/g, (m, k) => o[k] != null ? o[k] : m) : s;
const site = path.join(__dirname, '..', 'site');
const read = (f) => JSON.parse(fs.readFileSync(path.join(site, 'data', f), 'utf8'));
const have = (f) => fs.existsSync(path.join(site, 'data', f));

test('the commuters layer: classes by workers, wider and darker with more, a solid legend, a pop-up with the range', { skip: !have('commute_roads.geojson') }, () => {
  globalThis.Core = { text: require(path.join(site, 'js', 'core', 'text.js')) };
  const F = require(path.join(site, 'js', 'core', 'facilities.js'));
  const D = read('commute_roads.geojson'), L = F.LAYERS.commute;
  assert.strictEqual(L.file, 'commute_roads.geojson');
  assert.strictEqual(L.id, 'lyCommute');
  const busy = F.lineStyle('commute', { c: 6, v: 50000 }), quiet = F.lineStyle('commute', { c: 1, v: 150 });
  assert.strictEqual(busy.color, L.line.colors[6]);
  assert.ok(busy.weight > quiet.weight && busy.dash === null);
  const leg = F.legendHtml('commute', D);
  assert.doesNotMatch(leg, /dashed/);
  assert.strictEqual((leg.match(/border-top:/g) || []).length, 6, 'six classes in the legend');
  assert.deepStrictEqual(Object.keys(L.line.colors).map(Number), [1, 2, 3, 4, 5, 6]);
  const cs = new Set(D.features.map(f => f.properties.c));
  cs.forEach(c => assert.ok(L.line.colors[c], `class ${c} has a color`));
  const f = D.features.find(x => x.properties.lo < x.properties.hi), p = f.properties, pop = F.popup('commute', p, D);
  assert.match(pop, /About \d[\d,]* workers/);
  assert.match(pop, /Range: \d[\d,]* to \d[\d,]*/);
  assert.match(pop, /People, not cars/);
  assert.match(F.tip('commute', p), /workers on their way to work/);
  assert.match(F.noteText('commute', D, ''), /stretches with 100 workers or more/);
  assert.match(F.noteText('commute', D, ''), /rank correlation 0\.51/);
  assert.ok(F.HELP_TEXT.fac_commute, 'the help button has a text');
});

test('the municipio file: every municipio, lines on Puerto Rico, its largest flows within its totals', { skip: !have('commute_roads_municipios.json') }, () => {
  const M = read('commute_roads_municipios.json');
  assert.strictEqual(M.ids.length, 78);
  assert.strictEqual(M.names.length, 78);
  const geo = read('municipios.geojson'), gids = new Set(geo.features.map(f => f.properties.GEOID));
  M.ids.forEach(id => assert.ok(gids.has(id), `${id} is a municipio of the map`));
  const Q = 1e4;
  for (const side of ['home', 'work']) {
    for (const id of M.ids) {
      const L = M[side][id];
      assert.strictEqual(L.v.length, L.g.length, `${side} ${id}`);
      L.v.forEach(v => assert.ok(v >= M.floor, `${side} ${id}: ${v} below the floor`));
    }
  }
  const sj = M.home['72127'];   // decode as js/facilities.js does
  for (const g of sj.g.slice(0, 40)) {
    let x = g[0], y = g[1];
    for (let i = 0; i <= g.length - 2; i += 2) {
      if (i) { x += g[i]; y += g[i + 1]; }
      const lon = -68 + x / Q, lat = 17 + y / Q;
      assert.ok(lon > -67.95 && lon < -65.2 && lat > 17.85 && lat < 18.55, `${lon}, ${lat}`);
    }
  }
  M.ids.forEach((id, i) => {
    const to = M.to[id].reduce((s, r) => s + r[1], 0), from = M.from[id].reduce((s, r) => s + r[1], 0);
    assert.ok(to <= M.work_elsewhere[i] && from <= M.come_from_elsewhere[i], id);
    assert.ok(M.work_elsewhere[i] <= M.lives_here[i] && M.come_from_elsewhere[i] <= M.works_here[i], id);
  });
});

test('the Analysis tab: Home and work replaces Job centers and commuting, with the commuters layer', () => {
  const ec = fs.readFileSync(path.join(site, 'js', 'economy.js'), 'utf8');
  assert.doesNotMatch(ec, /T\('Job centers and commuting'\)/);
  assert.match(ec, /\[T\('Home and work'\), \[\['daytime_change_pct', 'fill', \{ ramp: 'purple' \}\], \['qcew_jobs', 'symbol', \{ color: Core\.palettes\.SYMBOLS\[1\] \}\]\], \['lyCommute'\]\]/, 'purple to orange and blue circles, so the red road lines read over them');
  const P = require(path.join(site, 'js', 'core', 'palettes.js'));
  assert.deepStrictEqual(P.diverging('purple'), P.DIVERGING_PUOR); assert.deepStrictEqual(P.diverging('blue'), P.DIVERGING); assert.deepStrictEqual(P.diverging(undefined), P.DIVERGING);
  const N = require(path.join(site, 'js', 'core', 'normalize.js'));
  assert.deepStrictEqual([N.describe({ unit: '%', d: 1, diverging: true }, 'value').div, N.describe({ unit: '%', d: 1 }, 'value').div], [true, false], 'a series marked diverging is shaded around 0');
  assert.match(ec, /'lyCommute'\]\.forEach\(id =>/, 'a view without it turns it off');
  assert.match(ec, /<div id="ecCommute"><\/div>/, 'the municipio picker has a place in the tab');
});

test('Layer by layer: a link copied while stepping keeps the line layers a step hides', () => {
  const js = (f) => fs.readFileSync(path.join(site, 'js', f), 'utf8');
  const econ = js('economy.js'), app = js('app.js');
  // the Analysis tab names the line layers it has hidden for the moment: every line group of the steps, nothing when not stepping
  assert.match(econ, /held: \(\) => \(EC\.step \? EC\.step\.groups\.flatMap\(g => g\.lines \|\| \[\]\) : \[\]\)/);
  // the 2D address counts a held layer as on
  assert.match(app, /const held = new Set\(typeof ECON !== 'undefined' && ECON\.held \? ECON\.held\(\) : \[\]\)/);
  assert.match(app, /layerTokens\('2d', id => !!\(el\(id\) && \(el\(id\)\.checked \|\| held\.has\(id\)\)\)/);
  // the stand-in of js/econ_shell.js has no held(): the address works before the module loads
  assert.doesNotMatch(js('econ_shell.js'), /held:/);
});
