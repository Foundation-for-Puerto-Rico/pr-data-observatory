// One year and one set of municipios across the pages (docs/workspace.md, "One year, one filter"): the area profile takes the map's year (?y=) and never shows
// another year's figure under it; the ranking follows the timeline; the Insights' filters are kept in the address (wf=) and, when the visitor asks, veil the map
// and cut the workbench table. These tests read the published data, so a figure they name is a figure the site shows.
// Run: node --test tests/analysis_context.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

globalThis.fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
const root = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(root, f), 'utf8').replace(/\r\n/g, '\n');
const core = (n) => require(path.join(root, 'site', 'js', 'core', n + '.js'));
const readData = (f) => JSON.parse(fs.readFileSync(path.join(root, 'site', 'data', f), 'utf8'));
const Core = Object.fromEntries(['text', 'palettes', 'stats', 'classify', 'time', 'format', 'normalize', 'reliability', 'engine', 'adapters', 'datasets'].map(n => [n, core(n)]));
const T = Core.text.T;

const src = read('site/js/profile.js');
const page = new Function('P', 'Core', 'T', src.slice(src.indexOf('const E = () => P.E;'), src.indexOf('function spark(')) + '\nreturn { rowOf };');
function profile(year) {
  const muni = readData('municipalities.json'), meta = readData('meta.json'), docs = {};
  for (const f of Core.datasets.FILES) { try { docs[f.name] = readData(f.file); } catch (e) { /* a file not built here */ } }
  const P = { E: Core.engine.create(), y: year, domainOf: new Map(), parent: new Map(), domains: [] };
  Core.datasets.apply(P.E, docs, muni, +((meta.generated_at || '').slice(0, 4)) || 2026);
  return { P, ...page(P, Core, T) };
}

test('the area profile with a year: every figure is of that year, and a dataset without it is counted, not shown', () => {
  const p = profile(2012), X = p.P.E, i = X.geo.names.indexOf('San Juan');
  assert.ok(i >= 0);
  const rows = X.list().map(v => p.rowOf(v, i)).filter(Boolean), on = rows.filter(r => !r.off), off = rows.filter(r => r.off);
  assert.ok(on.length > 20, 'some datasets have 2012');
  assert.ok(off.length > 100, 'most datasets have no 2012 figure and are counted');
  for (const r of on) assert.strictEqual(r.year, 2012, `${r.v.key} is shown with ${r.year} under 2012`);
  for (const r of off) assert.ok(!(r.v.ys || []).includes(2012) || X.values(r.v.key, { year: 2012 }).year !== 2012, `${r.v.key} has 2012 and was left out`);
  // a figure checked against its source: Census of Agriculture, farms in San Juan, 81 in 2022 and 67 in 2012 (docs/agriculture.md)
  const farms = on.find(r => r.v.key === 'ag_farms'); assert.ok(farms); assert.strictEqual(farms.val, 67);
  assert.ok(off.some(r => r.v.key === 'ag_coffee_farms'), 'coffee farms are published for 2022 only: left out of 2012, never shown as zero');
});

test('the area profile without a year is unchanged: each dataset at its own latest year, none left out', () => {
  const p = profile(null), X = p.P.E, i = X.geo.names.indexOf('San Juan');
  const rows = X.list().map(v => p.rowOf(v, i)).filter(Boolean);
  assert.strictEqual(rows.filter(r => r.off).length, 0);
  assert.strictEqual(rows.find(r => r.v.key === 'ag_farms').val, 81);
});

test('a five-year estimate keeps its window under a chosen year', () => {
  const p = profile(2022), X = p.P.E, i = X.geo.names.indexOf('San Juan');
  const r = p.rowOf(X.list().find(v => v.key === 'median_hh_income'), i);
  assert.ok(r && !r.off); assert.match(r.chip, /2018.2022/, 'ACS 2022 is said as the 2018–2022 window, not as one year');
});

test('the regional profile takes the same year', () => {
  const s = read('site/js/profile_region.js');
  assert.match(s, /function rowOf\(X, v, M, rest, popOf, wIn, wOut, year\)/);
  assert.match(s, /if \(year != null && raw\.year !== year\) return \{ off: true, v \};/);
});

test('the profile page offers "Latest available" and keeps the year in its links and its file name', () => {
  const html = read('site/profile.html');
  assert.match(html, /<select id="pYear"/);
  assert.match(src, /<option value="">\$\{esc\(T\('Latest available'\)\)\}<\/option>/);
  assert.match(src, /'#m=' \+ geoidOf\(P\.area\) \+ yq\(\)/, 'the comparison opens in the same year');
  assert.match(src, /pr_profile_\$\{geoidOf\(i\)\}_[^`]*\$\{P\.y == null \? '' : '_' \+ P\.y\}\.csv/, 'the CSV is named with the year');
});

test('the ranking follows the map\'s year and never ranks another year under it', () => {
  const s = read('site/js/app.js');
  assert.match(s, /ask = rankLatest \? null : mapYear/);
  assert.match(s, /if \(ask != null && \(!r \|\| r\.year !== ask\)\) \{/);
  assert.match(s, /No figures for \{year\}, the year of the map\. This dataset has: \{years\}\./);
  assert.match(s, /Show the latest available/); assert.match(s, /Follow the map/);
});

// ── The Insights' filters in the address ──
function ws(hash) {   // the part of ws_map.js that reads and writes wf=, with a location of its own
  const s = read('site/js/ws_map.js'), a = s.indexOf('  const WF = '), b = s.indexOf('  if (wfRaw()) wfRead();');
  assert.ok(a > 0 && b > a, 'the wf= code is where this test reads it');
  const location = { hash, pathname: '/index.html', search: '' }, history = { replaceState(_, __, u) { location.hash = u.includes('#') ? u.slice(u.indexOf('#')) : ''; } };
  const W = { key: null, regions: new Set(), range: null, view: false, apply: false };
  return { W, location, ...new Function('W', 'location', 'history', s.slice(a, b) + '\nreturn { wfRead, wfWrite };')(W, location, history) };
}

test('wf= gives the filters back, and writing them leaves the rest of the address as it was', () => {
  const m = ws('#Ponce&c=18.02,-66.6,11&e=ag_farms.f&ey=2012&wf=' + encodeURIComponent('k:ag_farms;r:Porta del Mar|Porta Caribe;v:10~250.5;m;a'));
  m.wfRead();
  assert.deepStrictEqual([...m.W.regions], ['Porta del Mar', 'Porta Caribe']);
  assert.deepStrictEqual(m.W.range, [10, 250.5]); assert.strictEqual(m.W.key, 'ag_farms'); assert.ok(m.W.view && m.W.apply);
  m.W.regions.delete('Porta Caribe'); m.W.apply = false; m.wfWrite();
  assert.strictEqual(m.location.hash, '#Ponce&c=18.02,-66.6,11&e=ag_farms.f&ey=2012&wf=' + encodeURIComponent('k:ag_farms;r:Porta del Mar;v:10~250.5;m'));
  m.W.regions.clear(); m.W.range = null; m.W.view = false; m.wfWrite();
  assert.strictEqual(m.location.hash, '#Ponce&c=18.02,-66.6,11&e=ag_farms.f&ey=2012', 'no filter: no key');
});

test('wf= takes nothing it does not understand', () => {
  for (const bad of ['k:<script>;r:;v:9~1;x', 'v:a~b', '%E0%A4%A', 'a']) {   // "a" alone: the switch without a filter does nothing
    const m = ws('#wf=' + bad); m.wfRead();
    assert.strictEqual(m.W.key, null); assert.strictEqual(m.W.range, null); assert.strictEqual(m.W.regions.size, 0, bad);
  }
  const m = ws('#e=x'); m.W.apply = true; m.wfWrite(); assert.strictEqual(m.location.hash, '#e=x', 'the switch alone writes nothing');
});

test('an address changed from outside wins over the filters in the page', () => {
  const m = ws('#e=x&wf=' + encodeURIComponent('r:Este')); m.wfRead();
  m.location.hash = '#e=x&wf=' + encodeURIComponent('r:Oeste;a');   // a pasted link, Undo, a saved map opened in this tab
  assert.strictEqual(m.wfWrite(), true); assert.deepStrictEqual([...m.W.regions], ['Oeste']); assert.ok(m.W.apply);
  assert.match(m.location.hash, /Oeste/, 'the address is not written over with the old filters');
});

test('the filters reach the map and the table only when asked, and each place says what it covers', () => {
  const s = read('site/js/ws_map.js'), e = read('site/js/economy.js');
  assert.match(s, /if \(!W\.apply \|\| !filterCount\(\) \|\| !engine\(\)\) return null;/, 'off by default: the map and the table cover all of Puerto Rico');
  assert.match(s, /The legend, the classes and the rankings still cover all of Puerto Rico\./);
  assert.match(s, /The map and the workbench still show all of them\./);
  assert.match(e, /if \(sc\) rows = rows\.filter\(r => sc\.names\.has\(r\.n\)\);/);
  assert.match(e, /Puerto Rico\\'s row is its own published figure, not a figure for these municipios\./);
  assert.match(e, /\.filter\(\(r, i\) => !sc \|\| i === EC\.PR \|\| sc\.names\.has\(EC\.NM\[i\]\)\)/, 'the CSV holds the same rows as the table');
  assert.match(e, /note: \[E\.periodNote\(vis\.map\(L => L\.key\)\), sc \? sc\.text : ''\]/, 'and says in its notes that it was filtered');
});

test('links from the map carry its year to the profile and the comparison', () => {
  const s = read('site/js/ws_map.js'), a = s.indexOf('  function carryYear(e) {'), b = s.indexOf('  /** What does not follow the timeline says so');
  const run = (href, year) => { const el = { href, getAttribute() { return this.href; }, setAttribute(_, v) { this.href = v; }, closest() { return this; } };
    new Function('engine', 'state', s.slice(a, b) + '\nreturn carryYear;')(() => ({}), () => ({ year }))({ target: el }); return el.href; };
  assert.strictEqual(run('profile.html?area=72113', 2012), 'profile.html?area=72113&y=2012');
  assert.strictEqual(run('profile.html?area=72113&y=2012', 2022), 'profile.html?area=72113&y=2022', 'a link drawn before the year moved');
  assert.strictEqual(run('profile.html?area=72113&y=2012', null), 'profile.html?area=72113', '"Latest" carries no year');
  assert.strictEqual(run('compare.html#m=72113,72127&i=ag_farms', 2012), 'compare.html#m=72113,72127&i=ag_farms&y=2012');
  assert.strictEqual(run('compare.html#m=72113&y=2007', 2012), 'compare.html#m=72113&y=2012');
  assert.strictEqual(run('datos.html', 2012), 'datos.html', 'other links are left alone');
});
