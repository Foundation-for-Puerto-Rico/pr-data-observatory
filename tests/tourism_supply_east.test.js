// The Eastern Region baseline of the Tourism supply page (site/js/tourism_supply_east.js; HANDOFF decision 131, step 5), checked on made-up figures
// and on the published files. Run: node --test tests/tourism_supply_east.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const E = require(path.join(ROOT, 'site', 'js', 'tourism_supply_east.js'));
const CATS = ['ATTRACTIONS', 'GASTRONOMY', 'ACCOMMODATIONS', 'VISITOR_SERVICES'];

const D = { types: [{ type: 'Beaches', category: 'ATTRACTIONS' }, { type: 'Museums', category: 'ATTRACTIONS' }, { type: 'Bars', category: 'GASTRONOMY' }, { type: 'Hotels', category: 'ACCOMMODATIONS' }],
  municipios: { ids: ['1', '2', '3'], names: ['Yabucoa', 'Ceiba', 'Ponce'], region: ['East', 'East', 'South'], places: [6, 3, 50], ATTRACTIONS: [1, 2, 9], GASTRONOMY: [5, 0, 30], ACCOMMODATIONS: [0, 1, 11], VISITOR_SERVICES: [0, 0, 0],
    endorsed: [1, 0, 4], rooms: [20, 0, 300], type_counts: [[1, 0, 5, 0], [0, 2, 0, 1], [4, 5, 30, 11]] } };

test('the table: the municipios of the region by name, each category with its types by size, the total, and the endorsed lodging last', () => {
  const X = E.matrix(D, ['1', '2'], CATS);
  assert.deepStrictEqual(X.names, ['Ceiba', 'Yabucoa']);
  assert.deepStrictEqual(X.rows.map(r => [r.kind, r.key, r.cells, r.total]), [
    ['category', 'ATTRACTIONS', [2, 1], 3], ['type', 'Museums', [2, 0], 2], ['type', 'Beaches', [0, 1], 1],
    ['category', 'GASTRONOMY', [0, 5], 5], ['type', 'Bars', [0, 5], 5],
    ['category', 'ACCOMMODATIONS', [1, 0], 1], ['type', 'Hotels', [1, 0], 1],
    ['category', 'VISITOR_SERVICES', [0, 0], 0],
    ['all', 'places', [3, 6], 9], ['lodging', 'endorsed', [0, 1], 1], ['lodging', 'rooms', [0, 20], 20]]);
  assert.strictEqual(X.tourism, 'East', 'the tourism region made of the same municipios');
  assert.strictEqual(E.matrix(D, ['1'], CATS).tourism, '', 'none when the municipios differ');
  assert.deepStrictEqual(E.matrix(D, ['1', 'x'], CATS).names, ['Yabucoa'], 'a code the file does not know is left out');
});

test('the saved table has the category and the name of every row, a column a municipio and the region last', () => {
  const X = E.matrix(D, ['1', '2'], CATS), rows = E.table(X, { head: ['Category', 'Type'], region: 'Eastern Region', label: (r) => r.key, category: (r) => r.category || '' });
  assert.deepStrictEqual(rows[0], ['Category', 'Type', 'Ceiba', 'Yabucoa', 'Eastern Region']);
  assert.deepStrictEqual(rows[2], ['ATTRACTIONS', 'Museums', 2, 0, 2]);
  assert.deepStrictEqual(rows[rows.length - 1], ['', 'rooms', 0, 20, 20]);
  assert.ok(rows.every(r => r.length === 5));
});

test('on the published files, the table of the Eastern Region adds up and agrees with the page', () => {
  const S = JSON.parse(read('site/data/tourism_supply.json')), reg = JSON.parse(read('site/data/geo/regions.json')).regions.find(g => g.id === E.REGION);
  assert.strictEqual(reg.ids.length, 15);
  const X = E.matrix(S, reg.ids, CATS), M = S.municipios, by = (k) => X.rows.find(r => r.key === k);
  assert.strictEqual(X.cols.length, 15);
  assert.deepStrictEqual(by('places').cells, X.cols.map(i => M.places[i]));
  X.cols.forEach((_, c) => {
    const cats = X.rows.filter(r => r.kind === 'category'), types = X.rows.filter(r => r.kind === 'type');
    assert.strictEqual(cats.reduce((s, r) => s + r.cells[c], 0), by('places').cells[c], `${X.names[c]}: the categories add up to its places`);
    for (const k of cats) assert.strictEqual(types.filter(t => t.category === k.key).reduce((s, r) => s + r.cells[c], 0), k.cells[c], `${X.names[c]}, ${k.key}: the types add up to the category`);
  });
  assert.ok(X.rows.filter(r => r.kind === 'type').every(r => r.total > 0), 'a type with no place in the region has no row');
  assert.strictEqual(by('endorsed').total, X.cols.reduce((s, i) => s + M.endorsed[i], 0));
  if (X.tourism) { const g = S.regions.names.indexOf(X.tourism); assert.strictEqual(by('places').total, S.regions.places[g]); assert.strictEqual(by('rooms').total, S.regions.rooms[g]); }
});

test('the page loads the table after its figures, the route counts it, and its file names no place', () => {
  const page = read('site/js/tourism_supply_page.js'), html = read('site/tourism-supply.html'), route = JSON.parse(read('dictionary_src/routes.json')).routes.tourismsupply, src = read('site/js/tourism_supply_east.js');
  assert.match(page, /lib\(\{ src: 'js\/tourism_supply_east\.js\?v=\d+' \}\)\.then\(\(\) => root\.TourismSupplyEast\.start\(/);
  assert.ok(route.deferred.includes('js/tourism_supply_east.js') && route.later.includes('geo/regions.json'));
  assert.ok(!/<script[^>]+tourism_supply_east/.test(html));
  assert.match(html, /<div id="tsEast" data-t="skip"><\/div>/);
  assert.ok(!/tourism_places\.json|P\.names/.test(src.replace(/^\/\*[\s\S]*?\*\//, '')), 'the table reads counts only');
  assert.match(src, /saveFile\(\{ name: 'tourism_supply_eastern_region\.csv', rows: [^\n]*from: \['tourism_supply\.json'\] \}\)/);
  assert.ok(require(path.join(ROOT, 'site', 'js', 'tourism_supply_list.js')).BOXES.includes('tsEast'), 'the lists mark the rows of the table');
});
