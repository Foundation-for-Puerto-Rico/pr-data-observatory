// The lists of the Tourism supply page (site/js/tourism_supply_list.js; HANDOFF decision 131, step 4; docs/tourism-supply.md), checked on made-up
// places and on the published files. Run: node --test tests/tourism_supply_list.test.js
//  - what a selection asks for: the element, those around it and the column of its table
//  - the places of a list are the pins of the same filter; a sign of digital presence narrows them; search and order
//  - the file a reader saves: one row a place, with its contributor and the license of the row; no withheld place, no contact detail
//  - the page marks what opens a list, and every table the list reads its columns from still has them where it expects
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const L = require(path.join(ROOT, 'site', 'js', 'tourism_supply_list.js'));
const CATS = ['ATTRACTIONS', 'GASTRONOMY', 'ACCOMMODATIONS', 'VISITOR_SERVICES'];
const TYPES = [{ type: 'Beaches', category: 'ATTRACTIONS' }, { type: 'Bars', category: 'GASTRONOMY' }, { type: 'Hotels', category: 'ACCOMMODATIONS' }];
// the page's pickPins (site/js/tourism_supply_page.js keeps it to itself): the same lines, so the list is tested on the filter the page uses
function pickPins(P, regions, f) {
  const cats = new Set(f.cats || CATS), mi = f.muni ? P.municipios.indexOf(f.muni) : -1, ti = f.type ? P.types.indexOf(f.type) : -1, out = [];
  for (let i = 0; i < P.places; i++) {
    const m = P.municipio[i], t = P.type[i];
    if ((f.muni && m !== mi) || (f.region && regions[m] !== f.region) || !cats.has(P.categories[t]) || (f.type && t !== ti)) continue;
    out.push(i);
  }
  return out;
}
const P = { types: ['Beaches', 'Bars', 'Hotels'], categories: ['ATTRACTIONS', 'GASTRONOMY', 'ACCOMMODATIONS'], municipios: ['72001', '72003'], places: 6,
  names: ['Playa Águila', 'bar el Ñame', '', 'Hotel Zeta', 'Álamo Bar', '=cmd'], type: [0, 1, 1, 2, 1, 2], municipio: [0, 0, 1, 1, 1, 0],
  lat5: [1820000, 1820001, 1820002, 1820003, 1820004, 1820005], lng5: [-6670000, -6670001, -6670002, -6670003, -6670004, -6670005], signs: [0, 1, 6, 7, 4, 2],
  contributors: [['meta', 'CDLA-Permissive-2.0'], ['Foursquare', 'Apache-2.0']], source: [0, 0, 1, 0, 0, 1] };
const M = { names: ['Adjuntas', 'Aguada'], ids: ['72001', '72003'], region: ['Porta Cordillera', 'Porta del Sol Norte'] };

test('the page script keeps the filter of the pins this test copies', () => {
  const src = read('site/js/tourism_supply_page.js'), fn = /function pickPins\(P, regions, f\) \{[\s\S]*?\n  \}/.exec(src)[0];
  assert.strictEqual(fn.replace(/\s+/g, ' '), pickPins.toString().replace(/\s+/g, ' '));
});

test('a selection is the element, those around it and the column of its table; the nearest wins', () => {
  assert.deepStrictEqual(L.ask(['c=GASTRONOMY', 'r=Porta Caribe']), { c: 'GASTRONOMY', r: 'Porta Caribe' });
  assert.deepStrictEqual(L.ask(['r=Porta Caribe&c=ATTRACTIONS']), { r: 'Porta Caribe', c: 'ATTRACTIONS' });
  assert.deepStrictEqual(L.ask(['t=Bars', 't=Hotels']), { t: 'Bars' }, 'the nearest element is first');
  assert.deepStrictEqual(L.ask(['', undefined]), {}, 'a row of Puerto Rico asks for everything');
  assert.deepStrictEqual(L.column('tsTable', 2, CATS), {}, 'the column of all places');
  assert.deepStrictEqual(L.column('tsTable', 3, CATS), { c: 'ATTRACTIONS' });
  assert.deepStrictEqual(L.column('tsTable', 6, CATS), { c: 'VISITOR_SERVICES' });
  assert.deepStrictEqual(L.column('tsTable', 7, CATS), {});
  assert.deepStrictEqual(L.column('tsRegionTable', 4, CATS), { c: 'ATTRACTIONS' });
  assert.deepStrictEqual(L.column('tsTypePresence', 2, CATS), { s: 'with_website' });
  assert.deepStrictEqual(L.column('tsTypePresence', 4, CATS), { s: 'with_social' });
  assert.deepStrictEqual(L.column('tsStay', 3, CATS), { c: 'ACCOMMODATIONS' }, 'every cell of the places to stay');
  assert.deepStrictEqual(L.column('tsShapeTable', 5, CATS), {});
});

test('the filter of a list: a type names its category, a municipio stands without its region, an unknown word is dropped', () => {
  assert.deepStrictEqual(L.filterOf({}, TYPES, CATS), { cats: CATS, type: '', region: '', muni: '', sign: '' });
  assert.deepStrictEqual(L.filterOf({ t: 'Bars', c: 'ATTRACTIONS' }, TYPES, CATS), { cats: ['GASTRONOMY'], type: 'Bars', region: '', muni: '', sign: '' });
  assert.deepStrictEqual(L.filterOf({ m: '72001', r: 'Porta Caribe', c: 'GASTRONOMY' }, TYPES, CATS), { cats: ['GASTRONOMY'], type: '', region: '', muni: '72001', sign: '' });
  assert.deepStrictEqual(L.filterOf({ r: 'Porta Caribe', s: 'with_phone' }, TYPES, CATS), { cats: CATS, type: '', region: 'Porta Caribe', muni: '', sign: 'with_phone' });
  assert.deepStrictEqual(L.filterOf({ c: 'HOMES', t: 'Nothing', s: 'address' }, TYPES, CATS), { cats: CATS, type: '', region: '', muni: '', sign: '' });
});

test('the places of a list are the pins of its filter, narrowed by a sign of digital presence', () => {
  const all = { cats: CATS, type: '', region: '', muni: '', sign: '' };
  assert.deepStrictEqual(L.pick(P, M.region, all, pickPins), [0, 1, 2, 3, 4, 5]);
  assert.deepStrictEqual(L.pick(P, M.region, { ...all, muni: '72003' }, pickPins), [2, 3, 4]);
  assert.deepStrictEqual(L.pick(P, M.region, { ...all, sign: 'with_website' }, pickPins), [1, 3]);
  assert.deepStrictEqual(L.pick(P, M.region, { ...all, sign: 'with_phone' }, pickPins), [2, 3, 5]);
  assert.deepStrictEqual(L.pick(P, M.region, { ...all, sign: 'with_social', type: 'Bars', cats: ['GASTRONOMY'] }, pickPins), [2, 4]);
});

test('a search looks for every word in the name, the type and the municipio, whatever the accents and capitals', () => {
  const text = (i) => L.norm(P.names[i] + ' ' + P.types[P.type[i]] + ' ' + M.names[P.municipio[i]]), all = [0, 1, 2, 3, 4, 5];
  assert.deepStrictEqual(L.search(all, '', text), all);
  assert.deepStrictEqual(L.search(all, '   ', text), all);
  assert.deepStrictEqual(L.search(all, 'aguila', text), [0]);
  assert.deepStrictEqual(L.search(all, 'ÑAME', text), [1]);
  assert.deepStrictEqual(L.search(all, 'bar aguada', text), [2, 4], 'a word of the type and one of the municipio');
  assert.deepStrictEqual(L.search(all, 'hotel adjuntas', text), [5]);
  assert.deepStrictEqual(L.search(all, 'nothing here', text), []);
});

test('the order: by name with accents in their place and the unnamed last, by a number, and always the same for the same places', () => {
  const cell = (i, k) => (k === 'name' ? P.names[i] : k === 'municipio' ? M.names[P.municipio[i]] : L.SIGNS.filter(([b]) => P.signs[i] & b).length), all = [0, 1, 2, 3, 4, 5];
  assert.deepStrictEqual(L.order(all, ['name', 1], cell).map(i => P.names[i]), ['=cmd', 'Álamo Bar', 'bar el Ñame', 'Hotel Zeta', 'Playa Águila', '']);
  assert.strictEqual(L.order(all, ['name', -1], cell).pop(), 2, 'a place with no name is last in both directions');
  assert.deepStrictEqual(['¿Te dio hambre?', ' "El Spot"', '.Municipio', '¡¡', '787 Bar', 'Álamo'].map(L.sortName), ['Te dio hambre?', 'El Spot"', 'Municipio', '', '787 Bar', 'Álamo'], 'a name is ordered by its first letter or digit');
  assert.deepStrictEqual(L.order(all, ['signs', -1], cell), [3, 2, 5, 4, 1, 0], 'most signs first; places with the same number, by name');
  assert.deepStrictEqual(L.order(all, ['municipio', 1], cell).map(i => P.municipio[i]), [0, 0, 0, 1, 1, 1]);
  assert.deepStrictEqual(L.order([5, 4, 3, 2, 1, 0], ['municipio', 1], cell), L.order(all, ['municipio', 1], cell));
  assert.deepStrictEqual(all, [0, 1, 2, 3, 4, 5], 'the list given is left as it was');
});

const LABELS = { types: P.types, cats: { ATTRACTIONS: 'Attractions', GASTRONOMY: 'Gastronomy', ACCOMMODATIONS: 'Accommodations' }, yes: 'yes', no: 'no',
  head: ['Name', 'Type', 'Category', 'Municipio', 'Tourism region', 'With a website', 'With a telephone', 'With a social account', 'Latitude', 'Longitude', 'Contributor of the listing', 'License of the row', 'Credit', 'Terms of reuse'],
  credit: 'Overture Maps Foundation, overturemaps.org, release 2026-11-18.0', terms: 'https://example.org/licenses/OVERTURE-PLACES-NOTICE.txt' };

test('the saved file has a heading and one row a place: what it is, where, its signs as yes or no, its contributor and the license of the row', () => {
  const rows = L.table(P, M, [3, 2], LABELS);
  assert.strictEqual(rows.length, 3); assert.deepStrictEqual(rows[0], LABELS.head);
  assert.ok(rows.every(r => r.length === 14));
  assert.deepStrictEqual(rows[1], ['Hotel Zeta', 'Hotels', 'Accommodations', 'Aguada', 'Porta del Sol Norte', 'yes', 'yes', 'yes', 18.20003, -66.70003, 'meta', 'CDLA-Permissive-2.0', LABELS.credit, LABELS.terms]);
  assert.deepStrictEqual(rows[2].slice(0, 12), ['', 'Bars', 'Gastronomy', 'Aguada', 'Porta del Sol Norte', 'no', 'yes', 'yes', 18.20002, -66.70002, 'Foursquare', 'Apache-2.0']);
  const old = { ...P }; delete old.contributors; delete old.source;
  assert.deepStrictEqual(L.table(old, M, [0], LABELS)[1].slice(10, 12), ['', ''], 'a file from before the contributors still gives its rows');
  // the file goes through js/download.js: a name a spreadsheet would run as a formula is not run
  const D = require(path.join(ROOT, 'site', 'js', 'download.js'));
  assert.strictEqual(D.csv(L.table(P, M, [5], LABELS)).split('\n')[1].split(',')[0], "'=cmd");
});

test('the name of the saved file: letters and digits of its title, without accents', () => {
  assert.strictEqual(L.fileName(['', '', 'Puerto Rico']), 'tourism_places_puerto_rico.csv');
  assert.strictEqual(L.fileName(['Guest Houses', 'with_website', 'Mayagüez']), 'tourism_places_guest_houses_with_website_mayaguez.csv');
  assert.strictEqual(L.fileName(['', '', '']), 'tourism_places_puerto_rico.csv');
  assert.match(L.fileName(['a/b', '', '../x']), /^tourism_places_[a-z0-9_]+\.csv$/);
});

// ── on the published files ───────────────────────────────────────────────────
const PUB = JSON.parse(read('site/data/tourism_places.json')), SUP = JSON.parse(read('site/data/tourism_supply.json'));

test('on the published files, every place of a list has a contributor with one of the licenses the site carries the text of', () => {
  const texts = { 'CDLA-Permissive-2.0': 'CDLA-Permissive-2.0.txt', 'Apache-2.0': 'Apache-2.0.txt', 'CC0-1.0': 'CC0-1.0.txt' };
  assert.ok(PUB.contributors.length >= 3);
  for (const [name, lic] of PUB.contributors) { assert.ok(name && texts[lic], `${name}: ${lic}`); assert.ok(fs.existsSync(path.join(ROOT, 'site', 'licenses', texts[lic])), texts[lic]); }
  assert.strictEqual(PUB.source.length, PUB.places);
  assert.ok(PUB.source.every(v => Number.isInteger(v) && v >= 0 && v < PUB.contributors.length));
  const meta = JSON.parse(read('site/data/meta.json')).places;
  assert.deepStrictEqual(PUB.contributors, meta.by_source.map(r => [r[0], r[1]]), 'the contributors and licenses of meta.json, which places_refresh.py checks');
  assert.ok(fs.existsSync(path.join(ROOT, 'site', PUB.sources.overture.notice)), 'the notice a saved row points to is on the site');
  const all = L.table(PUB, SUP.municipios, PUB.source.map((_, i) => i), { ...LABELS, types: PUB.types, cats: Object.fromEntries(CATS.map(c => [c, c])) });
  assert.strictEqual(all.length, PUB.places + 1);
  assert.ok(all.slice(1).every(r => r[10] && r[11] && r[12] && r[13]), 'every saved row names its contributor, its license, the credit and the terms');
});

test('on the published files, a list never holds more places than the page counts, and the difference is the withheld places', () => {
  const none = { cats: CATS, type: '', region: '', muni: '', sign: '' }, Mu = SUP.municipios;
  assert.strictEqual(L.pick(PUB, Mu.region, none, pickPins).length, SUP.pr.places - SUP.pr.withheld);
  Mu.ids.forEach((id, i) => assert.strictEqual(L.pick(PUB, Mu.region, { ...none, muni: id }, pickPins).length, Mu.places[i] - Mu.withheld[i], Mu.names[i]));
  for (const [, key] of L.SIGNS) {
    const n = L.pick(PUB, Mu.region, { ...none, sign: key }, pickPins).length;
    assert.ok(n > 0 && n <= SUP.pr[key], `${key}: ${n} listed of ${SUP.pr[key]} counted`);
  }
  SUP.types.forEach(t => assert.ok(L.pick(PUB, Mu.region, L.filterOf({ t: t.type }, SUP.types, CATS), pickPins).length <= t.places, t.type));
});

test('a row of a list shows no contact detail: the file of the lists has only names, points, yes-or-no signs and contributors', () => {
  assert.deepStrictEqual(Object.keys(PUB).sort(), ['as_of', 'basis', 'built', 'categories', 'contributors', 'lat5', 'lng5', 'municipio', 'municipios', 'names', 'places', 'signs', 'source', 'sources', 'type', 'types']);
  const src = read('site/js/tourism_supply_list.js');
  assert.ok(!/\b(phone|website|social|email|address)s?\s*\[/.test(src.replace(/with_(website|phone|social)/g, '')), 'the script reads no column of contact details');
});

// ── the page ─────────────────────────────────────────────────────────────────
test('the page loads the list with the map, after its figures, and marks what opens a list', () => {
  const page = read('site/js/tourism_supply_page.js'), html = read('site/tourism-supply.html'), routes = JSON.parse(read('dictionary_src/routes.json')).routes.tourismsupply;
  assert.match(page, /\{ src: 'js\/tourism_supply_list\.js\?v=\d+' \}/);
  assert.ok(routes.deferred.includes('js/tourism_supply_list.js'), 'the route counts the script among those that load after the page is ready');
  assert.ok(!/<script[^>]+tourism_supply_list/.test(html), 'the page itself does not load it');
  assert.match(html, /<div class="ts-listline" id="tsListLine" hidden>/, 'the button of the list shows only once the list can open');
  assert.match(page, /TourismSupplyList\.start\(/);
  for (const go of ['data-go="c=${a.key}"', 'data-go="m=${r.id}"', 'data-go="r=${esc_(r.name)}"']) assert.ok(page.includes(go), go);
  // the types and the regions are shared charts (core/charts.js): spec.go writes the same data-go on each row and part
  for (const go of ['go: (k) => `t=${T0[k].type}`', 'go: (k, i) => `r=${R[k].name}` + (i == null ? \'\' : `&c=${CATS[i]}`)']) assert.ok(page.includes(go), go);
  assert.ok(L.BOXES.every(id => page.includes(`$('#${id}')`)), 'every box the list watches is one the page draws');
  assert.match(html, /js\/common\.js\?v=\d+"><\/script>\s*(<script src="js\/core\/[a-z]+\.js\?v=\d+"><\/script>\s*)*<script src="js\/tourism_supply_page\.js/, 'saveFile (js/common.js) is on the page before the script that loads the list (the shared charts may come between)');
});

test('the tables keep the columns the list reads a category or a sign from', () => {
  const page = read('site/js/tourism_supply_page.js');
  // the municipios: name, region, all places, then the four categories
  assert.match(page, /\$\{th\('name', tr\('Municipio'\)\)\}\$\{th\('region', tr\('Tourism region'\)\)\}\$\{th\('places', tr\('All places'\), 1\)\}\$\{CATS\.map/);
  assert.strictEqual(L.COLUMNS.tsTable.cats, 3);
  // the regions: name, municipios, residents, all places, then the four categories
  assert.match(page, /tr\('Tourism region'\)\)\}<\/th><th scope="col" class="num">\$\{esc_\(tr\('Municipios'\)\)\}<\/th><th scope="col" class="num">\$\{esc_\(tr\('Residents \(2020\)'\)\)\}<\/th><th scope="col" class="num">\$\{esc_\(tr\('All places'\)\)\}<\/th>\$\{CATS\.map/);
  assert.strictEqual(L.COLUMNS.tsRegionTable.cats, 4);
  // the types of digital presence: type, places, then the three signs in the order of the list
  assert.match(page, /\$\{th\('type', tr\('Type'\)\)\}\$\{th\('places', tr\('Places'\), 1\)\}\$\{SIGNS\.map/);
  assert.strictEqual(L.COLUMNS.tsTypePresence.signs, 2);
  const signs = /const SIGNS = \[([^\n]*)\];/.exec(page)[1];
  assert.deepStrictEqual(L.SIGNS.map(x => x[1]), ['with_website', 'with_phone', 'with_social']);
  assert.ok(signs.indexOf('with_website') < signs.indexOf('with_phone') && signs.indexOf('with_phone') < signs.indexOf('with_social'), 'the page lists the signs in the same order');
});
