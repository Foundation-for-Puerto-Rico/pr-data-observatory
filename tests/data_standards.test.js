// Tests for the data standards check (tests/data_standards.js; decision 135, step 2) and the Data management page's section that shows it
// (site/js/datastandards.js). The first test is the check itself: every file that breaks a required standard has its reason stated, no stated
// reason is left over, and site/data/data_standards.json is what the check gives. Run: node --test tests/data_standards.test.js
const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const fs = require('node:fs');

const DS = require(path.join(__dirname, 'data_standards.js'));
const VIEW = require(path.join(__dirname, '..', 'site', 'js', 'datastandards.js'));
const ROOT = path.join(__dirname, '..');

const TOWNS = ['Adjuntas', 'Aguada', 'Añasco', 'Bayamón', 'Cabo Rojo', 'Caguas', 'Mayagüez', 'Ponce', 'San Juan', 'Río Grande', 'Vieques', 'Yauco'];
const CODES = ['72001', '72003', '72011', '72021', '72023', '72025', '72097', '72113', '72127', '72119', '72147', '72153'];
const GEO = { names: new Set(TOWNS.map(DS.norm)), ids: new Set(CODES) };
const parts = (faults) => faults.map(f => f.part);

test('the published data: every exception has its reason, no reason is left over, data_standards.json current', () => {
  const { m, rev, res } = DS.build();
  assert.ok(res.files > 200 && res.series > 500, `only ${res.files} files and ${res.series} series read`);
  assert.deepStrictEqual(rev.unexplained.map(f => `${f.rule} ${f.item}: ${f.detail}`), [], 'a file breaks a required standard: fix the file, or add the item with its reason to dictionary_src/standards_exceptions.json (node tests/data_standards.js --list)');
  assert.deepStrictEqual(rev.stale, [], 'a stated reason matches nothing: remove the item from dictionary_src/standards_exceptions.json');
  assert.ok(DS.same(DS.current(), res), 'site/data/data_standards.json is not current: run node tests/data_standards.js and commit what it writes');
  assert.strictEqual(res.rules.length, 12);
  for (const r of res.rules) assert.ok(r.met <= r.of && r.met >= 0, `${r.id}: ${r.met} of ${r.of}`);
  assert.strictEqual(m.R.value_type.units.length, 0, 'a series has no value type');
});

test('every standard and every reason on the page is in English and Spanish', () => {
  const doc = DS.current();
  for (const r of doc.rules) {
    for (const k of ['name', 'what']) assert.ok(r[k].en && r[k].es && r[k].en !== r[k].es, `${r.id}: ${k} needs English and Spanish`);
    if (!r.checked && r.met < r.of) assert.ok(r.open && r.open.en && r.open.es && r.open.en !== r.open.es, `${r.id}: what is missing needs English and Spanish`);
    for (const g of r.exceptions || []) { assert.ok(g.reason && g.reason.en && g.reason.es && g.reason.en !== g.reason.es, `${r.id}: a reason needs English and Spanish`); assert.ok(g.items.length); }
  }
  const stated = JSON.parse(fs.readFileSync(path.join(ROOT, 'dictionary_src', 'standards_exceptions.json'), 'utf8'));
  for (const g of stated.groups) {
    assert.ok(DS.RULES.some(r => r.id === g.rule && r.checked), `${g.rule} is not a required standard`);
    if (g.ok) assert.ok(g.note && g.note.length > 20, `a reviewed group of ${g.rule} needs a note`);
    else assert.ok(g.reason && g.reason.en && g.reason.es, `a group of ${g.rule} needs its reason`);
    assert.strictEqual(new Set(g.items).size, g.items.length, `${g.rule}: an item is listed twice`);
  }
});

test('places: a list of records that names municipios needs their code beside the name', () => {
  const named = TOWNS.map(t => ({ municipio: t, value: 3 }));
  assert.deepStrictEqual(parts(DS.placeFaults(DS.inspect({ rows: named }, GEO))), ['rows[].municipio']);
  const both = TOWNS.map((t, i) => ({ municipio: t, geoid: CODES[i] }));
  const x = DS.inspect({ rows: both }, GEO);
  assert.deepStrictEqual(DS.placeFaults(x), []); assert.ok(x.coded > 0);
  // capital letters, missing accents and "Municipio" after the name are the same town
  assert.deepStrictEqual(parts(DS.placeFaults(DS.inspect(['MAYAGUEZ', 'Anasco', 'San Juan Municipio', 'rio grande', 'Ponce', 'Yauco'].map(n => ({ town: n })), GEO))), ['[].town']);
  // a field where fewer than nine in ten values are a municipio is not a field of municipios
  const mixed = ['San Juan', 'Ponce', 'Statewide', 'Multiple', 'Caguas', 'Yauco'].map(n => ({ where: n }));
  assert.deepStrictEqual(DS.placeFaults(DS.inspect(mixed, GEO)), []);
  // fewer than five rows are not judged
  assert.deepStrictEqual(DS.placeFaults(DS.inspect([{ m: 'Ponce' }, { m: 'Yauco' }], GEO)), []);
});

test('places: the code is text, of one length, and the features of a map file count as records', () => {
  const numeric = CODES.map(c => ({ geoid: +c, v: 1 }));
  assert.deepStrictEqual(parts(DS.placeFaults(DS.inspect(numeric, GEO))), ['[].geoid (number)']);
  const lengths = CODES.map((c, i) => ({ geoid: i % 2 ? c : c + '00100' }));
  assert.deepStrictEqual(parts(DS.placeFaults(DS.inspect(lengths, GEO))), ['[].geoid (lengths)']);
  const fc = { type: 'FeatureCollection', features: TOWNS.map(t => ({ type: 'Feature', geometry: { type: 'Point', coordinates: [-66.1, 18.4] }, properties: { municipio: t } })) };
  const x = DS.inspect(fc, GEO);
  assert.deepStrictEqual(parts(DS.placeFaults(x)), ['features[].municipio']); assert.ok(x.geojson);
});

test('places: lists side by side, objects keyed by name, rows as lists, and text for readers', () => {
  const ten = TOWNS.slice(0, 10), ids = CODES.slice(0, 10);
  assert.deepStrictEqual(DS.placeFaults(DS.inspect({ geo: { names: ten, ids } }, GEO)), [], 'a list of names beside a list of codes is joined by code');
  assert.deepStrictEqual(parts(DS.placeFaults(DS.inspect({ geo: { names: ten } }, GEO))), ['geo.names']);
  const keyed = {}; ten.forEach(t => { keyed[t] = { pop: 1 }; });
  assert.deepStrictEqual(parts(DS.placeFaults(DS.inspect({ by: keyed }, GEO))), ['by (keys)']);
  const keyedWithCode = {}; ten.forEach((t, i) => { keyedWithCode[t] = { geoid: ids[i] }; });
  assert.deepStrictEqual(DS.placeFaults(DS.inspect({ by: keyedWithCode }, GEO)), []);
  assert.deepStrictEqual(parts(DS.placeFaults(DS.inspect({ plants: TOWNS.map(t => ['Plant', t, 12.5]) }, GEO))), ['plants[] column 1']);
  assert.deepStrictEqual(DS.placeFaults(DS.inspect({ notes: { towns_left_out: ten }, rows: [] }, GEO)), [], 'a list of names in the notes is for reading');
});

test('missing values: a survey code counts once, a number made of nines when it repeats, never a coordinate', () => {
  const codes = (doc) => DS.codesFound(DS.inspect(doc, GEO).codes);
  assert.deepStrictEqual(codes({ v: [1, 2, -666666666] }), [-666666666]);
  assert.deepStrictEqual(codes({ v: Array(9).fill(9999) }), [], 'nine repeats can be a real value');
  assert.deepStrictEqual(codes({ v: Array(10).fill(9999) }), [9999]);
  assert.deepStrictEqual(codes({ v: Array(30).fill(99999).concat([5, 7]) }), [99999]);
  assert.deepStrictEqual(codes({ v: [0, null, 12, -99, 999] }), [], 'zero, blank and ordinary numbers are not codes');
  const fc = { type: 'FeatureCollection', features: Array.from({ length: 12 }, () => ({ type: 'Feature', geometry: { type: 'Point', coordinates: [-9999, 9999] }, properties: { a: 1 } })) };
  assert.deepStrictEqual(codes(fc), [], 'the numbers of a geometry are positions');
});

test('formats: field names, the reference system, decimals and the order of a position', () => {
  const fc = (coords, props = { name: 'a' }, extra = {}) => ({ type: 'FeatureCollection', ...extra, features: Array.from({ length: 6 }, () => ({ type: 'Feature', geometry: { type: 'LineString', coordinates: coords }, properties: props })) });
  assert.deepStrictEqual(DS.formatFaults(DS.inspect(fc([[-66.123456, 18.2], [-66.1, 18.25]]), GEO)), []);
  assert.deepStrictEqual(parts(DS.formatFaults(DS.inspect(fc([[-66.1234567, 18.2]]), GEO))), ['(decimals)']);
  assert.deepStrictEqual(parts(DS.formatFaults(DS.inspect(fc([[18.2, -66.1]]), GEO))), ['(latitude first)']);
  assert.deepStrictEqual(parts(DS.formatFaults(DS.inspect(fc([[-66.1, 18.2]], { FLD_ZONE: 'AE', zoneType: 1, zone_type: 2, 2020: 5 }), GEO))), ['FLD_ZONE', 'zoneType'], 'a key made of digits is a year or a code, not a field name');
  assert.deepStrictEqual(parts(DS.formatFaults(DS.inspect(fc([[-66.1, 18.2]], { a: 1 }, { crs: { type: 'name', properties: { name: 'EPSG:32161' } } }), GEO))), ['(reference system)']);
  assert.deepStrictEqual(DS.formatFaults(DS.inspect(fc([[-66.1, 18.2]], { a: 1 }, { crs: { type: 'name', properties: { name: 'urn:ogc:def:crs:OGC:1.3:CRS84' } } }), GEO)), [], 'naming the standard system is not another system');
  assert.strictEqual(DS.decimals(18.123456), 6); assert.strictEqual(DS.decimals(-66), 0); assert.strictEqual(DS.decimals(1e-7), 7); assert.strictEqual(DS.decimals(1.5e-7), 8);
  for (const k of ['geoid', 'pop_2020', 'a1', 'x']) assert.ok(DS.FIELD_NAME.test(k), k);
  for (const k of ['GEOID', 'noPerHU', '_en', 'pop-2020', 'Pop', 'a__b', '2020_pop']) assert.ok(!DS.FIELD_NAME.test(k), k);
});

test('dates: year, month, day at the top of a file, in ISO 8601', () => {
  const ok = { built: '2026-12-11', as_of: '2026-12', vintage: '2024', generated_at: '2026-12-11T14:01:00Z', updated: '2026-10-02T02:31:31+00:00', title: 'Built 12/11/2026', sources: ['x'] };
  assert.deepStrictEqual(DS.badDates(ok), []);
  assert.deepStrictEqual(DS.badDates({ built: '12/11/2026', vintage: '2016-2020', as_of: 2024, release: 'December 2026', updated: '20261211' }).map(d => d.key), ['built', 'vintage', 'as_of', 'release', 'updated']);
  assert.deepStrictEqual(DS.badDates({ built: null, vintage: { a: 1 }, as_of: '' }).map(d => d.key), ['as_of'], 'a blank date and a table of dates are not judged; an empty text is not a date');
  assert.deepStrictEqual(DS.badDates([{ built: 'x' }]), [], 'a file that is a list has no dates at its top');
  assert.deepStrictEqual(DS.badDates({ vintage: '2024-25', as_of: '2026-13', built: '2026-02-32', updated: '2026-12-31' }).map(d => d.key), ['vintage', 'as_of', 'built'], 'a school year is not a year and a month; month 13 and day 32 are not dates');
  assert.strictEqual(DS.vintageOnly({ vintage: '2025' }), true, 'the date of the data belongs in as_of');
  assert.strictEqual(DS.vintageOnly({ vintage: '2016-2020', as_of: '2020' }), false, 'the old field may stay beside the new one');
  assert.strictEqual(DS.vintageOnly({ vintage: { designations: '2026' } }), false, 'a table of dates is not judged');
  assert.strictEqual(DS.vintageOnly({ as_of: '2025' }), false);
});

test('review: a stated reason explains, a star stands for any file, a reviewed item does not break the rule', () => {
  const R = {}; for (const r of DS.RULES) R[r.id] = { of: 0, met: 0, units: [] };
  R.formats = { of: 10, met: 0, units: [{ unit: 'a_series.json', faults: [{ part: 'noPerHU', detail: 'x' }] }, { unit: 'b.geojson', faults: [{ part: 'GEOID', detail: 'x' }, { part: 'noPerHU', detail: 'x' }] }, { unit: 'c.json', faults: [{ part: 'BadName', detail: 'x' }] }] };
  R.places = { of: 5, met: 0, units: [{ unit: 'energy.json', faults: [{ part: 'districts (keys)', detail: 'x' }], only: true }, { unit: 'towns.json', faults: [{ part: '[].town', detail: 'x' }], only: true }] };
  const en = (s) => ({ en: s, es: s + ' (es)' });
  const stated = { groups: [
    { rule: 'formats', reason: en('settings of the map'), items: ['*: noPerHU'] },
    { rule: 'formats', reason: en('publisher names'), items: ['b.geojson: GEOID', 'gone.json: NAME'] },
    { rule: 'places', ok: true, note: 'districts that carry the name of a town', items: ['energy.json: districts (keys)'] },
  ] };
  const rev = DS.review(R, stated);
  assert.deepStrictEqual(rev.unexplained.map(f => `${f.rule} ${f.item}`), ['places towns.json: [].town', 'formats c.json: BadName'], 'in the order of the standards');
  assert.deepStrictEqual(rev.stale, ['formats gone.json: NAME']);
  assert.deepStrictEqual(rev.rules.formats.groups.map(g => g.items), [['a_series.json', 'b.geojson'], ['b.geojson']]);
  assert.strictEqual(rev.rules.formats.met, 7, 'three files break the rule, whatever the number of reasons');
  assert.deepStrictEqual([rev.rules.places.of, rev.rules.places.met], [4, 3], 'the reviewed file carries no code: the rule does not apply to it');
  const res = DS.results({ R, files: 10, series: 0 }, rev);
  const f = res.rules.find(r => r.id === 'formats');
  assert.deepStrictEqual(f.exceptions[f.exceptions.length - 1], { reason: null, items: ['c.json'] }, 'a file with no stated reason is listed last, without a reason');
  assert.ok(DS.RULES.every(r => r.checked || r.open), 'a standard that is only counted says what is missing');
});

test('the page section: the state of each standard and the summary', () => {
  const met = { checked: true, met: 5, of: 5, exceptions: [] }, exc = { checked: true, met: 3, of: 5, exceptions: [{ reason: { en: 'a', es: 'b' }, items: ['x', 'y'] }] };
  const fresh = { checked: true, met: 4, of: 5, exceptions: [{ reason: null, items: ['z'] }] }, counted = { checked: false, met: 0, of: 9 };
  assert.deepStrictEqual([met, exc, fresh, counted].map(VIEW.state), ['met', 'exceptions', 'new', 'counted']);
  assert.strictEqual(VIEW.broken(exc), 2);
  assert.deepStrictEqual(VIEW.summary([met, exc, fresh, counted]), { required: 3, met: 1, exceptions: 2 });
  assert.deepStrictEqual(VIEW.summary(DS.current().rules).required, DS.RULES.filter(r => r.checked).length);
});

test('the Data management page has the section, loads its script after it is ready, and the route lists what it fetches', () => {
  const html = fs.readFileSync(path.join(ROOT, 'site', 'data-management.html'), 'utf8'), js = fs.readFileSync(path.join(ROOT, 'site', 'js', 'datamgmt.js'), 'utf8');
  for (const id of ['standards', 'dsLede', 'dsStatus', 'dsRules', 'dsMore']) assert.ok(html.includes(`id="${id}"`), `data-management.html: #${id}`);
  assert.ok(html.includes('href="#standards"'), 'the list of sections links to the standards');
  assert.ok(!/<script[^>]+datastandards\.js/.test(html), 'datastandards.js is not in the first load');
  assert.ok(/later\(I18N\.load\('standards'\), 'datastandards\.js\?v=\d+'/.test(js), 'datamgmt.js loads datastandards.js with its Spanish module');
  const route = JSON.parse(fs.readFileSync(path.join(ROOT, 'dictionary_src', 'routes.json'), 'utf8')).routes.datamgmt;
  for (const f of ['js/datastandards.js', 'i18n/es.datamgmt.standards.js']) assert.ok(route.deferred.includes(f), `routes.json: ${f}`);
  assert.ok(route.later.includes('data_standards.json'));
});

// Step 4 of the data standards plan: every series points to a unit of the one list, a count says what it counts, a dollar figure says which dollars.
test('units: what a series lacks for the standards on units and dollars', () => {
  assert.deepStrictEqual(DS.unitFaults({ key: 'a' }, undefined).map(f => f.part), ['dictionary entry']);
  assert.deepStrictEqual(DS.unitFaults({ key: 'a' }, { id: 'x.a', unit: 'widgets' }).map(f => f.part), ['unit'], 'a unit text that points to nothing in the list');
  assert.deepStrictEqual(DS.unitFaults({ key: 'a' }, { id: 'x.a', unit_id: 'count' }).map(f => f.part), ['counts'], 'a count says what it counts');
  assert.deepStrictEqual(DS.unitFaults({ key: 'a' }, { id: 'x.a', unit_id: 'count', counts: 'jobs' }), []);
  assert.deepStrictEqual(DS.unitFaults({ key: 'a' }, { id: 'x.a', unit_id: 'km' }), [], 'a length is its own unit');
  assert.deepStrictEqual(DS.dollarFaults({ id: 'x.a', unit_id: 'usd' }).map(f => f.part), ['dollars']);
  assert.deepStrictEqual(DS.dollarFaults({ id: 'x.a', unit_id: 'usd', dollars: 'nominal' }), []);
});

test('units: what each entry counts is a word of its own unit, name or definition, and every kind of dollars is in the list', () => {
  const dict = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', 'dictionary.json'), 'utf8'));
  const U = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'dictionary_src', 'units.json'), 'utf8'));
  const name = { ...Object.fromEntries(U.units.map(u => [u.id, u.name.en])), ...Object.fromEntries(Object.entries(U.counted).map(([k, v]) => [k, v.en])) };
  const vars = dict.entries.filter(e => e.kind === 'variable');
  assert.deepStrictEqual(vars.filter(e => !e.unit_id).map(e => e.id), [], 'every variable points to a unit of the list');
  const words = (s) => s.toLowerCase().replace(/[^a-záéíóúñ ]/g, ' ').split(/\s+/).filter(w => w.length >= 4).map(w => w.replace(/s$/, ''));
  const bad = vars.filter(e => e.counts && !words(name[e.counts]).some(w => `${e.unit} ${e.name} ${e.definition}`.toLowerCase().includes(w))).map(e => `${e.id}: ${name[e.counts]}`);
  assert.deepStrictEqual(bad, [], 'the thing counted is named by the entry itself');
  assert.deepStrictEqual(vars.filter(e => e.unit_id === 'usd' && !U.dollars[e.dollars]).map(e => e.id), [], 'a dollar figure says which dollars');
  assert.deepStrictEqual(vars.filter(e => e.unit_id !== 'usd' && e.dollars).map(e => e.id), []);
  for (const u of U.units) assert.ok(u.name.en && u.name.es && u.definition.en && u.definition.es, `${u.id}: a name and a definition in both languages`);
  for (const [k, v] of Object.entries(U.counted)) assert.ok(v.en && v.es, `${k}: in both languages`);
});

// Step 5 of the data standards plan: the records of Census areas state the year of their boundaries, and every variable names its levels from one list.
test('boundaries: a record of Census areas states 2020, the year of the crosswalk\'s areas', () => {
  assert.deepStrictEqual(DS.boundaryFaults({ level: 'barrio', key: 'geo.ids', boundary_year: 2020 }), []);
  assert.deepStrictEqual(DS.boundaryFaults({ level: 'barrio', key: 'geo.ids' }).map(f => f.detail), ['no boundary year']);
  assert.deepStrictEqual(DS.boundaryFaults({ level: 'tract', key: 'geo.ids', boundary_year: 2010 }).map(f => f.detail), ['boundaries of 2010, not of 2020']);
  const records = JSON.parse(fs.readFileSync(path.join(ROOT, 'dictionary_src', 'datasets.json'), 'utf8')).datasets;
  const census = new Set(['municipio', 'barrio', 'tract', 'block-group', 'block']);
  const theirs = records.filter(r => census.has(r.geography.level) || census.has(r.geography.joins_to));
  assert.ok(theirs.length >= 130, 'the records of Census areas, and of shapes joined to them');
  assert.deepStrictEqual(theirs.filter(r => r.geography.boundary_year !== 2020).map(r => r.id), []);
});

test('levels: every variable names its levels from the one list, the Census levels first by size, in both languages', () => {
  const dict = JSON.parse(fs.readFileSync(path.join(ROOT, 'site', 'data', 'dictionary.json'), 'utf8'));
  const V = JSON.parse(fs.readFileSync(path.join(ROOT, 'dictionary_src', 'levels.json'), 'utf8'));
  const order = V.levels.map(l => l.id), vars = dict.entries.filter(e => e.kind === 'variable');
  assert.deepStrictEqual(vars.filter(e => !(e.levels || []).length).map(e => e.id), [], 'every variable names at least one level');
  for (const e of vars) assert.deepStrictEqual(e.levels, [...e.levels].sort((a, b) => order.indexOf(a) - order.indexOf(b)), `${e.id}: in the order of the list`);
  // a geography text that names the barrios, the tracts or the block groups names that level
  const named = { barrio: /\b\d[\d,]* barrios\b/i, tract: /\b\d[\d,]* census tracts\b/i, 'block-group': /\b\d[\d,]* block groups\b/i, municipio: /(^|, )78 municipi/i };
  for (const [t, ids] of Object.entries(V.texts)) for (const [lv, re] of Object.entries(named)) {
    if (re.test(t.replace(/\([^)]*\)/g, ''))) assert.ok(ids.includes(lv), `"${t.slice(0, 60)}" names ${lv}`);
  }
  for (const l of V.levels) assert.ok(l.name.en && l.name.es && l.definition.en && l.definition.es, `${l.id}: a name and a definition in both languages`);
  assert.deepStrictEqual(dict.entries.find(e => e.id === 'methods.std_places').values && Object.keys(dict.entries.find(e => e.id === 'methods.std_places').values), order, 'the entry on places lists the levels');
});

// Step 5, second part: a file keyed by municipio names counts as coded when each value carries its code (municipalities.json).
test('places: an object keyed by names with the code inside each value is coded, not a fault', () => {
  const keyed = Object.fromEntries(TOWNS.map((t, i) => [t, { pop: i, geoid: CODES[i] }]));
  const x = DS.inspect(keyed, GEO);
  assert.deepStrictEqual(DS.placeFaults(x), []);
  assert.ok(x.coded >= 1, 'it is counted as a file with codes');
  const bare = Object.fromEntries(TOWNS.map((t, i) => [t, { pop: i }]));
  assert.deepStrictEqual(parts(DS.placeFaults(DS.inspect(bare, GEO))), ['the file (keys)']);
});

test('rule 8: one list of statuses matched to SDMX, and every reason for a blank tied to a status (decision 135, step 6)', () => {
  const fs = require('node:fs'), p = require('node:path');
  const vs = JSON.parse(fs.readFileSync(p.join(__dirname, '..', 'dictionary_src', 'value_status.json'), 'utf8'));
  const SDMX = new Set(['A', 'B', 'D', 'E', 'F', 'G', 'I', 'K', 'W', 'O', 'M', 'P', 'S', 'L', 'H', 'Q', 'J', 'N', 'U', 'V', '_U', 'X', 'R']);   // CL_OBS_STATUS 2.3
  const ids = new Set(vs.statuses.map(s => s.id));
  assert.strictEqual(ids.size, vs.statuses.length, 'ids are unique');
  for (const s of vs.statuses) {
    assert.ok(s.sdmx === null || SDMX.has(s.sdmx), `${s.id}: ${s.sdmx} is an SDMX code`);
    assert.ok(s.name.en && s.name.es && s.means.en && s.means.es, `${s.id}: named and explained in both languages`);
  }
  for (const [r, id] of Object.entries(vs.blank_reasons)) assert.ok(ids.has(id) && vs.statuses.find(s => s.id === id).blank, `${r} -> ${id}, a status for a blank`);
  for (const id of Object.values(vs.series_marks)) assert.ok(ids.has(id) && !vs.statuses.find(s => s.id === id).blank, `${id} marks a value, not a blank`);
  assert.ok(ids.has('missing'), 'a blank with no reason has a status');
  const DS = require('./data_standards.js');
  const list = [{ key: 'a', noValue: 'Withheld by USDA', years: { 2022: [1, null] } }, { key: 'b', years: { 2022: [null] } }, { key: 'c', tag: 'estimate', years: { 2022: [1] } }, { key: 'd', noValue: 'Something new', years: { 2022: [2] } }];
  const c = DS.statusCount(list, vs), n = (id) => c.statuses.find(s => s.id === id).series;
  assert.deepStrictEqual([c.of, c.said, n('withheld'), n('missing'), n('estimated')], [2, 1, 1, 1, 1]);
  assert.deepStrictEqual(c.unknown, ['Something new'], 'a reason with no status is found');
  const out = JSON.parse(fs.readFileSync(p.join(__dirname, '..', 'site', 'data', 'data_standards.json'), 'utf8'));
  const b = out.rules.find(r => r.id === 'missing').blanks;
  assert.ok(b && b.of >= b.said && b.statuses.length === vs.statuses.length, 'the page file carries the statuses');
});

test('rule 8, step 6b: a file says what its blanks mean, and no file holds the old distance codes', () => {
  const fs = require('node:fs'), p = require('node:path'), root = p.join(__dirname, '..');
  const vs = JSON.parse(fs.readFileSync(p.join(root, 'dictionary_src', 'value_status.json'), 'utf8'));
  const DS = require('./data_standards.js');
  const c = DS.statusCount([], vs, [{ file: 'a.json', value_status: { x: { blank: 'capped' }, y: { blank: 'capped' } } }, { file: 'b.json', value_status: { z: { blank: 'capped' } } }]);
  assert.strictEqual(c.statuses.find(s => s.id === 'capped').files, 2, 'files are counted once each');
  const acc = JSON.parse(fs.readFileSync(p.join(root, 'site', 'data', 'place_access.json'), 'utf8'));
  assert.ok(!('cap_m' in acc) && !acc.ts_m.concat(acc.tw_m).some(v => v != null && v >= 99999), 'place_access.json holds blanks, not 99,999');
  const blocks = JSON.parse(fs.readFileSync(p.join(root, 'site', 'data', 'population_blocks.json'), 'utf8'));
  assert.ok(!blocks.some(b => b.slice(3).some(v => v != null && v >= 9999)), 'population_blocks.json holds blanks, not 9,999');
  const recs = JSON.parse(fs.readFileSync(p.join(root, 'dictionary_src', 'datasets.json'), 'utf8')).datasets;
  for (const f of ['place_access.json', 'population_blocks.json']) assert.ok(Object.values(recs.find(r => r.file === f).value_status).every(v => v.blank === 'capped'), f);
});

test('rule 9, step 7: the register of lists of classes is checked against the repository', () => {
  const fs = require('node:fs'), p = require('node:path'), os = require('node:os'), root = p.join(__dirname, '..');
  const out = JSON.parse(fs.readFileSync(p.join(root, 'site', 'data', 'data_standards.json'), 'utf8'));
  const r = out.rules.find(x => x.id === 'classes');
  assert.ok(r.checked && r.of >= 90, 'every list is counted');
  assert.ok(r.exceptions.every(g => g.reason && g.reason.en && g.reason.es), 'a list with no revision has a stated reason in both languages');
  // a broken record shows each fault
  const tmp = fs.mkdtempSync(p.join(os.tmpdir(), 'cls-'));
  for (const d of ['dictionary_src', p.join('site', 'data')]) fs.mkdirSync(p.join(tmp, d), { recursive: true });
  fs.writeFileSync(p.join(tmp, 'dictionary_src', 'classifications.json'), JSON.stringify({ lists: [{ id: 'x', sources: ['no_such_source'], revision: 'R1', revision_from: { file: 'a.txt', text: 'R1' }, uses: [{ file: 'f.json', fields: ['here', 'gone'] }, { file: 'nofile.json', fields: [] }], crosswalk: 'none.csv', entry: 'no.entry' }] }));
  fs.writeFileSync(p.join(tmp, 'a.txt'), 'edition R2');
  fs.writeFileSync(p.join(tmp, 'site', 'data', 'f.json'), '{"here": 1}');
  const DS = require('./data_standards.js');
  const f = DS.classFaults(tmp, { ok: { id: 'ok' } }, new Map(), {})[0].faults.map(x => x.part);
  assert.deepStrictEqual(f.sort(), ['crosswalk', 'entry', 'field f.json gone', 'file nofile.json', 'revision_from', 'source no_such_source'].sort());
  fs.rmSync(tmp, { recursive: true, force: true });
});

test('rule 12: every subject that two or more sources measure says how they differ, and each fault is named', () => {
  const fs = require('node:fs'), p = require('node:path'), os = require('node:os'), root = p.join(__dirname, '..');
  const out = JSON.parse(fs.readFileSync(p.join(root, 'site', 'data', 'data_standards.json'), 'utf8'));
  const r = out.rules.find(x => x.id === 'comparability');
  assert.ok(r.checked && r.unit === 'subjects' && r.of >= 20 && r.met === r.of, 'every subject of the register meets the standard');
  const tmp = fs.mkdtempSync(p.join(os.tmpdir(), 'cmp-'));
  fs.mkdirSync(p.join(tmp, 'dictionary_src'), { recursive: true });
  fs.writeFileSync(p.join(tmp, 'dictionary_src', 'comparisons.json'), JSON.stringify({ subjects: [
    { id: 'x', sources: ['ok', 'no_lineage', 'gone'], differs: { en: '' }, entries: ['a.one', 'a.other', 'a.missing'] },
    { id: 'y', sources: ['ok'], differs: { en: 'Differs.' }, entries: [] }] }));
  const sources = { ok: { id: 'ok', lineage: 'From A.' }, no_lineage: { id: 'no_lineage' } };
  const byId = new Map([['a.one', { id: 'a.one', sources: ['ok'], see_also: [] }], ['a.other', { id: 'a.other', sources: ['elsewhere'] }], ['compare.x', { id: 'compare.x' }]]);
  const [x, y] = require('./data_standards.js').compareFaults(tmp, sources, byId, {});
  assert.deepStrictEqual(x.faults.map(f => f.part).sort(), ['differs', 'entry a.missing', 'entry a.other', 'lineage no_lineage', 'link a.one', 'link a.other', 'source gone'].sort());
  assert.deepStrictEqual(y.faults.map(f => f.part).sort(), ['entry', 'sources'], 'one source is not a comparison, and its entry is missing');
  fs.rmSync(tmp, { recursive: true, force: true });
});

test('standard 11: a file says when it was built and its sources, and source_ids are those of its contract record', () => {
  const rec = { sources: ['acs5', 'osm'] }, parts = (doc) => DS.headerFaults(doc, rec).map(f => f.part);
  assert.deepStrictEqual(parts({ built: '2026-12-15', source_ids: ['acs5', 'osm'] }), []);
  assert.deepStrictEqual(parts({ built: '2026-12-15', sources: { acs: {} } }), []);
  assert.deepStrictEqual(parts({ built: '2026-12-15', source: 'ACS' }), []);
  assert.deepStrictEqual(parts({ built: '2026-12-15', source: [0, 1] }), ['sources'], 'a list is a column of the table');
  assert.deepStrictEqual(parts({ built: '2026-12-15', source_ids: ['acs5'] }), ['source_ids'], 'a source the contract gained or lost');
  assert.deepStrictEqual(parts({ vars: [] }), ['built', 'sources']);
  assert.deepStrictEqual(parts([{ a: 1 }]), ['(list)']);
});
