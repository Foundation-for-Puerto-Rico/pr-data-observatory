// "Sea level rise by year" of the Simulations page (site/js/sea_level_page.js; docs/simulations.md): its heights, ranges, colors and address, and the same heights in the 3D view.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
require(path.join(SITE, 'js', 'sea_level_page.js'));
const { YEARS, SCENARIOS, height, maps, digits, island, rows, cell, readHash, writeHash } = globalThis.SeaLevelPage;
const json = (f) => JSON.parse(fs.readFileSync(path.join(SITE, 'data', f), 'utf8'));
const D = json('sea_level_rise.json'), X = json('exposure_municipio.json'), B = json('exposure_barrio.json');
require(path.join(SITE, 'js', 'tsunami_page.js'));
const tsStep = (m) => globalThis.TsunamiPage.STEPS.indexOf(m);
const range = (s, y) => { const r = island(D, X, maps(height(D, s, y)[0])); return [r.a, r.b]; };
// NOAA's low and high values: the count of the map at or below the low one, and of the map at or above the high one
const wide = (s, y) => { const [, lo, hi] = height(D, s, y); return [island(D, X, maps(lo)).a, island(D, X, maps(hi)).b]; };

test('a height is NOAA’s number plus its 3 cm, between two whole feet', () => {
  assert.deepStrictEqual(height(D, 'Intermediate', 2100), [106, 85, 120]);
  assert.deepStrictEqual([maps(30), maps(30.48), maps(106)], [{ below: 0, above: 1 }, { below: 1, above: 2 }, { below: 3, above: 4 }]);
  for (const s of SCENARIOS) for (const y of YEARS) assert.ok(maps(Math.max(...height(D, s, y))).above <= 10, `${s} ${y} has a map above it`);
});

test('a height just under a foot is not printed as that foot', () => {
  const print = (cm) => (cm / 30.48).toFixed(digits(cm / 30.48));
  assert.deepStrictEqual([30, 29, 26, 31, 106, 182].map(print), ['0.98', '0.95', '0.9', '1.0', '3.5', '5.97']);
  for (let cm = 1; cm < 300; cm++) assert.ok(+print(cm) % 1 !== 0 || +print(cm) <= cm / 30.48, `${cm} cm`);
});

test('the residents are the counts of the maps just below and above, from the 0 ft map under 1 ft', () => {
  assert.deepStrictEqual(SCENARIOS.map(s => range(s, 2050)), [[3392, 11005], [3392, 11005], [3392, 11005], [11005, 16777], [11005, 16777]]);
  assert.deepStrictEqual(SCENARIOS.map(s => range(s, 2070)), [[3392, 11005], [11005, 16777], [11005, 16777], [16777, 25302], [25302, 42393]]);
  assert.deepStrictEqual(SCENARIOS.map(s => range(s, 2100)), [[11005, 16777], [11005, 16777], [25302, 42393], [63851, 87127], [87127, 111795]]);
  assert.deepStrictEqual([wide('Intermediate', 2050), wide('Low', 2030), wide('Intermediate', 2100), wide('High', 2100)], [[3392, 16777], [3392, 11005], [16777, 42393], [87127, 150858]]);
});

test('every municipio and barrio shows the published count of each foot, and they add up to Puerto Rico', () => {
  for (let ft = 0; ft < 10; ft++) for (const [places, ex] of [[D.municipios, X], [D.barrios, B]]) {
    const m = { below: ft, above: ft + 1 }, R = rows(places, ex, m), at = new Map(ex.geo.ids.map((g, i) => [g, i])), all = island(D, ex, m), zero = new Map(places.map(p => [p.geoid, p.pop_0ft]));
    for (const r of R) assert.deepStrictEqual([r.a, r.b, r.low], [`slr_${ft}ft`, `slr_${ft + 1}ft`, `low_${ft + 1}ft`].map(k => (k === 'slr_0ft' ? zero.get(r.geoid) : ex.vars[k].pop[at.get(r.geoid)])), r.name);
    assert.deepStrictEqual([R.reduce((s, r) => s + r.a, 0), R.reduce((s, r) => s + r.b, 0), R.reduce((s, r) => s + r.low, 0)], [all.a, all.b, all.lowB]);
    assert.ok(R.every((r, i) => r.a <= r.b && (!i || R[i - 1].b >= r.b)));
  }
});

test('a cell shows the sea in the lower map, in the higher one, a low area apart, or water of the 0 ft map', () => {
  const m = { below: 3, above: 4 };
  assert.deepStrictEqual([cell(0, 3, 0, m), cell(0, 4, 0, m), cell(2, 5, 0, m), cell(5, 0, 0, m), cell(1, 1, 1, m), cell(0, 0, 0, m), cell(2, 3, 0, m)], [1, 2, 3, 0, 4, 0, 1]);
  assert.deepStrictEqual([cell(0, 1, 0, { below: 0, above: 1 }), cell(0, 2, 0, { below: 0, above: 1 })], [2, 0]);
});

test('the address keeps the scenario, the year and the level beside the other sections, and ignores anything else', () => {
  const h = writeHash('#c=3&tm=2&eq=1&ls=0&ly=2030&lb=1', { s: 4, y: 2090, barrio: false });
  assert.strictEqual(h, 'c=3&tm=2&eq=1&ls=4&ly=2090');
  assert.deepStrictEqual(readHash('#' + h), { s: 4, y: 2090, barrio: false });
  assert.deepStrictEqual(readHash('#ls=9&ly=2055&lb=x'), { s: 2, y: 2050, barrio: false });
  assert.deepStrictEqual(readHash('#lb=1'), { s: 2, y: 2050, barrio: true });
});

// The page's scripts on a made-up document: only what they read at load and when a section comes near.
function openPage(hash, between, script, section, seen) {
  const vm = require('node:vm'), any = () => new Proxy(function () {}, { get: (t, k) => (k === Symbol.toPrimitive ? () => '' : k === 'then' ? undefined : any()), set: () => true, apply: () => any(), construct: () => any() });
  const els = {}, near = [], scrolled = [], location = { hash };
  const el = (s) => els[s] = els[s] || { s, dataset: {}, style: {}, addEventListener() {}, setAttribute() {}, querySelector: () => null, scrollIntoView: () => scrolled.push(s) };
  const w = { location, history: { replaceState: (a, b, h) => { location.hash = h; } }, addEventListener() {}, T: (s) => s, Tn: (n, s) => s, esc: String, L: any(), Core: any(), Image: function () {}, URLSearchParams, Intl, Promise,
    fetchJson: async (f) => JSON.parse(fs.readFileSync(path.join(SITE, f), 'utf8')), SimPlayer: { create: (e, o) => { seen[e.s] = o.start; } },
    IntersectionObserver: function (f) { this.observe = (e) => near.push([e.s, f]); this.disconnect = () => {}; },
    document: { querySelector: el, createElement: () => ({}), addEventListener() {}, body: { appendChild() {} } } };
  w.window = w; vm.createContext(w);
  const run = (f) => vm.runInContext(fs.readFileSync(path.join(SITE, 'js', f), 'utf8'), w);
  run('simulations_page.js'); if (script !== 'sea_level_page.js') run(script);
  location.hash = between;
  if (script === 'sea_level_page.js') run(script);
  near.filter(([s]) => s === section).forEach(([, f]) => f([{ isIntersecting: true }]));
  return { els, scrolled, location };
}
const settle = () => new Promise(ok => setTimeout(ok, 200));

test('a shared link keeps its choices when a menu link replaces the address before the section opens', async () => {
  const seen = {}, p = openPage('#ls=4&ly=2100&lb=1', '#sealevel', 'sea_level_page.js', '#sealevel', seen);
  assert.deepStrictEqual(p.scrolled, ['#sealevel'], 'the page goes to the section');
  await settle();
  assert.deepStrictEqual([p.els['#slScenario'].value, p.els['#slLevel'].value, seen['#slPlayer']], ['4', 'barrio', YEARS.indexOf(2100)]);
  assert.match(p.els['#slNow'].innerHTML, /2100 · High/);
  assert.match(p.location.hash, /ls=4&ly=2100&lb=1/, 'and the address has them again');
  const q = openPage('#c=2', '#sealevel', 'sea_level_page.js', '#sealevel', {}); await settle();
  assert.deepStrictEqual(q.scrolled, [], 'a link without a scenario or a year stays at the top');
});

test('the fires and tsunami sections keep the choices of a shared link too', async () => {
  const seen = {};
  openPage('#fm=7&fy=2020', '#fires', 'fires_page.js', '#fires', seen);
  openPage('#tc=s&td=10&tm=20', '#tsunami', 'tsunami_page.js', '#tsunami', seen); await settle();
  assert.strictEqual(seen['#fiPlayer'], 6);
  assert.strictEqual(seen['#tsPlayer'], tsStep(20));
});

test('the 3D view uses the same heights, to 2150, and says where they are from', () => {
  const js = fs.readFileSync(path.join(SITE, 'js', 'twin3d.js'), 'utf8'), src = /const slrPts[\s\S]*?\n};/.exec(js)[0];
  const S3 = new Function('T', `${src}; return SCENARIOS;`)(s => s), st = D.stations.san_juan;
  assert.strictEqual(Object.values(st.offset_cm).reduce((a, b) => a + b, 0), 3);
  for (const s of Object.values(S3)) assert.deepStrictEqual(s.pts, D.years.slice(1).map((y, i) => [y, (st.cm[s.label][i + 1][0] + 3) / 100]), s.label);
  assert.ok(!js.includes('above the 2000 baseline') && js.includes('in San Juan, above the level of NOAA’s maps'));
  assert.strictEqual(YEARS.length, 8);
});
