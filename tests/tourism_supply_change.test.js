// Change over time on the Tourism supply page (site/js/tourism_supply_change.js; HANDOFF decision 131, step 7), checked on made-up figures and on the
// published files. Run: node --test tests/tourism_supply_change.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const C = require(path.join(ROOT, 'site', 'js', 'tourism_supply_change.js'));
const CATS = ['ATTRACTIONS', 'GASTRONOMY', 'ACCOMMODATIONS', 'VISITOR_SERVICES'];

const H = { types: [['ATTRACTIONS', 'Beaches'], ['GASTRONOMY', 'Bars'], ['ACCOMMODATIONS', 'Hotels']], municipios: { ids: ['1', '2'], names: ['Yabucoa', 'Ceiba'] },
  releases: [{ release: '2026-09-23.1', accessed: '2026-10-01', listings: 50, counts: [[1, 2, 0], [0, 0, 0]] }, { release: '2026-10-21.0', accessed: '2026-12-13', listings: 60, counts: [[1, 1, 1], [0, 0, 4]] }] };

test('the series: the island by category in each release, and each municipio from the first release to the newest', () => {
  const X = C.series(H, CATS);
  assert.deepStrictEqual(X.rel, ['2026-09-23.1', '2026-10-21.0']);
  assert.deepStrictEqual(X.pr.all, [3, 7]);
  assert.deepStrictEqual([X.pr.ATTRACTIONS, X.pr.GASTRONOMY, X.pr.ACCOMMODATIONS, X.pr.VISITOR_SERVICES], [[1, 1], [2, 1], [0, 5], [0, 0]]);
  assert.deepStrictEqual(X.munis.map(m => [m.name, m.first, m.last, m.change, m.pct]), [['Yabucoa', 3, 3, 0, 0], ['Ceiba', 0, 4, 4, null]]);
  assert.deepStrictEqual(C.order(X.munis, 'change', -1).map(m => m.name), ['Ceiba', 'Yabucoa']);
  assert.deepStrictEqual(C.order(X.munis, 'pct', -1).map(m => m.name), ['Yabucoa', 'Ceiba'], 'a municipio with no place in the first release has no percentage and sorts last');
  assert.deepStrictEqual(C.order(X.munis, 'name', 1).map(m => m.name), ['Ceiba', 'Yabucoa']);
});

test('the saved file: one row for each release, municipio and type that has places in some release', () => {
  const rows = C.table(H, (s) => s);
  assert.deepStrictEqual(rows[0], ['Overture release', 'Downloaded', 'Municipio code', 'Municipio', 'Category', 'Type', 'Places']);
  assert.strictEqual(rows.length, 1 + 2 * 4, 'Yabucoa: 3 types; Ceiba: Hotels only');
  assert.deepStrictEqual(rows[rows.length - 1], ['2026-10-21.0', '2026-12-13', '2', 'Ceiba', 'ACCOMMODATIONS', 'Hotels', 4]);
});

test('on the published files: every release adds up, and the newest equals the page', () => {
  const D = JSON.parse(read('site/data/tourism_change.json')), S = JSON.parse(read('site/data/tourism_supply.json'));
  assert.ok(D.releases.length >= 3 && D.releases[0].release === '2026-09-23.1');
  const X = C.series(D, CATS), n = X.rel.length;
  X.pr.all.forEach((v, r) => assert.strictEqual(CATS.reduce((s, c) => s + X.pr[c][r], 0), v));
  if (X.rel[n - 1] === S.sources.overture.release) {
    assert.strictEqual(X.pr.all[n - 1], S.pr.places);
    CATS.forEach(c => assert.strictEqual(X.pr[c][n - 1], S.pr[c], c));
    X.munis.forEach((m, i) => assert.strictEqual(m.last, S.municipios.places[i], m.name));
  }
  assert.strictEqual(sum(X.munis.map(m => m.change)), X.pr.all[n - 1] - X.pr.all[0]);
  function sum(a) { return a.reduce((s, v) => s + v, 0); }
});

test('the page loads the section after its figures, the route counts it, and it reads counts only', () => {
  const page = read('site/js/tourism_supply_page.js'), html = read('site/tourism-supply.html'), route = JSON.parse(read('dictionary_src/routes.json')).routes.tourismsupply, src = read('site/js/tourism_supply_change.js');
  assert.match(page, /lib\(\{ src: 'js\/tourism_supply_change\.js\?v=\d+' \}\)\.then\(\(\) => root\.TourismSupplyChange\.start\(/);
  assert.ok(route.deferred.includes('js/tourism_supply_change.js') && route.later.includes('tourism_change.json'));
  assert.match(html, /<section class="block" id="change">/);
  assert.match(html, /<div id="tsChange" data-t="skip"><\/div>/);
  assert.match(src, /fetchJson\('data\/tourism_change\.json'\)/);
  assert.match(src, /saveFile\(\{ name: 'tourism_supply_by_release\.csv', rows: [^\n]*from: \['tourism_change\.json'\] \}\)/);
});
