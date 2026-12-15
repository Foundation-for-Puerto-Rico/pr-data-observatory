// Tests for the one way a page saves a file (site/js/download.js, saveFile in site/js/common.js; docs/governance.md, rule 4.1) and for
// data/credits.json, the sources each published file names. Run: node --test tests/download.test.js
//  - the block a saved file carries: its sources, the license or terms and the credit line of each, the date and the address
//  - every script of the site saves its files through saveFile, and every call says where its data come from
//  - every id a series file or a script uses for a source is one credits.json can name
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const D = require(path.join(ROOT, 'site', 'js', 'download.js'));
const C = JSON.parse(read('site/data/credits.json'));
const DAY = '2026-12-12', HREF = 'https://observatory.foundationpr.org/inflation.html?m=72127#chart';
const walk = (dir) => fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true }).flatMap(e => (e.isDirectory() ? walk(dir + '/' + e.name) : e.name.endsWith('.js') ? [dir + '/' + e.name] : []));
const SCRIPTS = walk('site/js'), PAGES = fs.readdirSync(path.join(ROOT, 'site')).filter(f => f.endsWith('.html')).map(f => 'site/' + f);
const known = (id) => !!(C.files[id] || C.sources[id] || C.alias[id] || C.groups[id]);

// ── the cells of a CSV ───────────────────────────────────────────────────────
test('a CSV cell is quoted when it must be, and a text a spreadsheet would run as a formula is not run', () => {
  assert.strictEqual(D.cell('a,b'), '"a,b"');
  assert.strictEqual(D.cell('say "x"'), '"say ""x"""');
  assert.strictEqual(D.cell('two\nlines'), '"two\nlines"');
  assert.strictEqual(D.cell(null), ''); assert.strictEqual(D.cell(undefined), ''); assert.strictEqual(D.cell(0), '0'); assert.strictEqual(D.cell(false), 'false');
  for (const bad of ['=1+1', '+SUM(A1)', '-A1', '@cmd', '\tx', '--5', '=5', '-5 and more', '+1 787 555 0100']) assert.strictEqual(D.cell(bad)[0] === '"' ? D.cell(bad)[1] : D.cell(bad)[0], "'", `${JSON.stringify(bad)} starts with an apostrophe`);
  assert.strictEqual(D.cell(-5), '-5', 'a number is not a formula');
  for (const n of ['-5', '+5', '-12.5', '-12.5%', '-.5', '-1e5', '+3.2E-4']) assert.strictEqual(D.cell(n), n, `${n} is only a number: it stays as it is`);
  assert.strictEqual(D.cell('-1,234.5'), '"-1,234.5"', 'a number with a comma is quoted, not marked');
  assert.strictEqual(D.csv([['a', 'b'], [1, 'x,y'], [null, '=2']]), 'a,b\n1,"x,y"\n,\'=2');
});

// ── the sources behind `from` ────────────────────────────────────────────────
test('a file name, an id of the register, an id a series file uses and an id that stands for several sources all give their sources, each once', () => {
  const inf = D.sources(C, ['inflation.json']);
  assert.ok(inf.length >= 2, 'the inflation file has more than one source');
  for (const s of inf) { assert.ok(s.n && s.l, `${s.id} has a name and a license`); }
  assert.deepStrictEqual(D.sources(C, ['acs5']).map(s => s.id), ['acs5']);
  assert.deepStrictEqual(D.sources(C, ['acs']).map(s => s.id), ['acs5'], 'the id the series files use');
  assert.deepStrictEqual(D.sources(C, ['acs', 'acs5', 'housing_acs', 'acs']).map(s => s.id), ['acs5'], 'a source is named once');
  assert.deepStrictEqual(D.sources(C, ['exp_protected']).map(s => s.id), ['drna_anp', 'padus'], 'an id that stands for two sources');
  assert.ok(D.sources(C, ['fx_layers']).length >= 5);
  assert.deepStrictEqual(D.sources(C, ['not_a_source', 'no_file.json']), [], 'what credits.json does not know gives nothing');
  assert.deepStrictEqual(D.sources(C, undefined), []);
  const order = D.sources(C, ['osm', 'acs5']).map(s => s.id); assert.deepStrictEqual(order, ['osm', 'acs5'], 'in the order given');
});

// ── the block of a table ─────────────────────────────────────────────────────
test('a saved table keeps its rows and then names each source with its license and credit line, the date and the address', () => {
  const rows = [['GEOID', 'Municipality', '2025'], ['72127', 'San Juan', 3.1], ['72097', 'Mayagüez', null]];
  const f = D.build({ name: 'x.csv', rows, from: ['inflation.json'], note: 'Values before 2010 use the older basket.' }, C, 'en', DAY, HREF);
  assert.strictEqual(f.mime, 'text/csv;charset=utf-8');
  assert.strictEqual(f.text.charCodeAt(0), 0xFEFF, 'the byte order mark comes first, so a spreadsheet reads the accents');
  const lines = f.text.slice(1).split('\n'), src = D.sources(C, ['inflation.json']);
  assert.deepStrictEqual(lines.slice(0, 3), ['GEOID,Municipality,2025', '72127,San Juan,3.1', '72097,Mayagüez,'], 'the table is not changed');
  assert.strictEqual(lines[3], '', 'an empty row parts the table from the block');
  assert.strictEqual(lines[4], 'Sources of the data,License or terms,Credit line,License address');
  assert.strictEqual(lines.length, 5 + src.length + 2, 'one row for each source, the note and the download');
  src.forEach((s, i) => { assert.ok(lines[5 + i].includes(s.n.split(',')[0].split('"')[0]), `row ${i} names ${s.id}`); });
  assert.strictEqual(lines[5 + src.length], 'Note,Values before 2010 use the older basket.');
  assert.strictEqual(lines[lines.length - 1], `Downloaded from the PR Data Observatory,${DAY},${HREF}`);
  assert.strictEqual(rows.length, 3, 'the rows given are not changed');
  const es = D.build({ name: 'x.csv', rows, from: ['inflation.json'] }, C, 'es', DAY, HREF).text.split('\n');
  assert.strictEqual(es[4], 'Fuentes de los datos,Licencia o términos,Crédito,Dirección de la licencia');
  assert.strictEqual(es[es.length - 1], `Descargado del Observatorio de Datos de PR,${DAY},${HREF}`);
});

test('every source of every published file gives a full row: a name, a license or terms, and a credit line', () => {
  for (const [file, ids] of Object.entries(C.files)) for (const id of ids) {
    const s = C.sources[id]; assert.ok(s, `${file}: ${id} is in credits.json`);
    assert.ok(typeof s.n === 'string' && s.n.trim() && typeof s.l === 'string' && s.l.trim(), `${id} has a name and a license`);
  }
  for (const [a, k] of Object.entries(C.alias)) assert.ok(C.sources[k], `${a} stands for a source that is there`);
  for (const [g, ids] of Object.entries(C.groups)) { assert.ok(ids.length, `${g} stands for at least one source`); ids.forEach(k => assert.ok(C.sources[k], `${g}: ${k}`)); assert.ok(!C.sources[g] && !C.alias[g] && !C.files[g], `${g} is not also another id`); }
  for (const lang of ['en', 'es']) for (const k of ['sources', 'licence', 'credit', 'url', 'from', 'none', 'note']) assert.ok(C.labels[lang][k], `${lang}.${k}`);
});

test('when the sources cannot be read, or none is known, the file is still written and points to the data dictionary', () => {
  for (const [c, from] of [[null, ['inflation.json']], [C, ['not_a_source']], [C, undefined]]) {
    const lines = D.build({ name: 'x.csv', rows: [['a'], [1]], from }, c, 'en', DAY, HREF).text.slice(1).split('\n');
    assert.deepStrictEqual(lines, ['a', '1', '', 'The sources of these data and their licenses are listed in the data dictionary,https://observatory.foundationpr.org/dictionary.html', `Downloaded from the PR Data Observatory,${DAY},${HREF}`]);
  }
  assert.match(D.build({ name: 'x.csv', rows: [['a']], from: [] }, C, 'es', DAY, HREF).text, /Las fuentes de estos datos y sus licencias aparecen en el diccionario de datos,https:\/\/observatory\.foundationpr\.org\/dictionary\.html/);
});

// ── the block of a file the map reads back, and of a JSON file ───────────────
test('a file in the "#" format gets its block as "#" lines, and the map reads it as before', () => {
  const S = require(path.join(ROOT, 'site', 'js', 'core', 'scenario.js')), ids = ['72001', '72003'];
  let got = null;
  const el = () => ({ innerHTML: '', textContent: '', hidden: false, style: {}, dataset: {}, classList: { add() {}, remove() {}, toggle() {}, contains: () => false }, setAttribute() {}, getAttribute: () => null, addEventListener() {}, querySelector: () => null, querySelectorAll: () => [], appendChild() {} });
  const window = { addEventListener() {} };
  const ctx = { window, document: { readyState: 'loading', addEventListener() {}, getElementById: () => null, body: el(), documentElement: el() }, localStorage: { getItem: () => null, setItem() {} }, T: (s) => s, Tn: (n, a, b) => (n === 1 ? a : b), Th: (s) => s, TK: (s) => s,
    esc: (s) => String(s), norm: (s) => String(s || '').toLowerCase().trim(), fmt: (n) => String(n), setTimeout, clearTimeout, console, saveFile: (o) => { got = o; } };
  vm.createContext(ctx); vm.runInContext(read('site/js/ws_flows.js'), ctx, { filename: 'ws_flows.js' });
  const W = window.Workflows._test, t = { by: { 72001: { n: 4, n_in: 1, sum: 0, sum_in: 0 }, 72003: { n: 2, n_in: 0, sum: 0, sum_in: 0 } }, fld: null, marked: true, lost: 0, from: ['fire_stations.geojson', 'flood.geojson', 'municipios.geojson'] };
  W.mapCsv(t, 'Fire stations in the flood area');
  assert.ok(got && got.text && /-for-the-map\.csv$/.test(got.name), 'the workflow saves its map file through saveFile');
  assert.deepStrictEqual(Array.from(got.from), t.from, 'and names the files its steps read');
  const plain = S.parseModel(got.text, ids);
  assert.deepStrictEqual(plain.errors, [], 'the file the workflow writes is one the map reads');
  const f = D.build(got, C, 'en', DAY, HREF), added = f.text.slice(got.text.length).split('\n').filter(Boolean);
  assert.ok(f.text.startsWith(got.text), 'the text is kept as it was');
  assert.ok(added.length >= 3 && added.every(l => l.startsWith('# ')), 'the block is only "#" lines');
  assert.strictEqual(added.filter(l => l.startsWith('# source: ')).length, D.sources(C, t.from).length);
  assert.strictEqual(added[added.length - 1], `# downloaded: ${DAY} ${HREF}`);
  const back = S.parseModel(f.text, ids);
  assert.deepStrictEqual(back.errors, []); assert.deepStrictEqual(JSON.parse(JSON.stringify(back)), JSON.parse(JSON.stringify(plain)), 'the map reads the same model with the block as without it');
  got = null; W.plainCsv(t, 'Fire stations in the flood area');
  assert.ok(got && Array.isArray(got.rows) && got.rows[0][0] === 'geoid' && got.rows.length === 3, 'the plain table goes through saveFile as rows');
  const n = D.build({ name: 'm.csv', text: 'a,b\n1,2', from: ['osm'], note: 'two\nlines' }, C, 'en', DAY, HREF).text.split('\n');
  assert.strictEqual(n[2].slice(0, 10), '# source: '); assert.strictEqual(n[3], '# note: two lines', 'a line end inside a note cannot start a row');
});

test('a saved JSON or GeoJSON file gets a "credits" member and keeps everything else', () => {
  const gj = { type: 'FeatureCollection', name: 'route', features: [{ type: 'Feature', properties: { km: 2 }, geometry: { type: 'Point', coordinates: [-66, 18] } }] };
  const f = D.build({ name: 'planned_route.geojson', data: gj, indent: 1, from: ['roads.bin'], note: 'A planning aid.' }, C, 'en', DAY, HREF), out = JSON.parse(f.text);
  assert.strictEqual(f.mime, 'application/geo+json');
  assert.ok(f.text.includes('\n "type"'), 'the indent asked for is kept');
  assert.deepStrictEqual({ type: out.type, name: out.name, features: out.features }, gj);
  assert.ok(!('credits' in gj), 'the object given is not changed');
  assert.deepStrictEqual(Object.keys(out.credits), ['sources', 'note', 'downloaded', 'from']);
  assert.strictEqual(out.credits.sources.length, D.sources(C, ['roads.bin']).length);
  for (const s of out.credits.sources) assert.ok(s.source && s.license && s.credit && 'license_url' in s);
  assert.match(out.credits.sources[0].license, /ODbL|Open Database/i, 'the road network is OpenStreetMap');
  assert.strictEqual(out.credits.downloaded, DAY); assert.strictEqual(out.credits.from, HREF);
  const none = JSON.parse(D.build({ name: 'x.json', data: { a: 1 }, from: [] }, null, 'en', DAY, HREF).text);
  assert.strictEqual(none.credits.see, 'https://observatory.foundationpr.org/dictionary.html'); assert.deepStrictEqual(none.credits.sources, []);
  assert.strictEqual(D.build({ name: 'x.json', data: { a: 1 }, from: [] }, null, 'en', DAY, HREF).mime, 'application/json');
});

test("the visitor's own work is saved as it is: a saved map, a scenario or drawn areas open again unchanged", () => {
  const sc = { name: 'Mine', steps: [{ k: 'a', v: 1 }] };
  assert.strictEqual(D.build({ name: 'pr_scenario_mine.json', data: sc, indent: 1, own: true }, C, 'en', DAY, HREF).text, JSON.stringify(sc, null, 1));
  assert.strictEqual(D.build({ name: 'areas.geojson', data: { type: 'FeatureCollection', features: [] }, own: true }, null, 'es', DAY, HREF).text, '{"type":"FeatureCollection","features":[]}');
});

// ── every script saves through saveFile ──────────────────────────────────────
// The object a call of saveFile({ ... }) is given, as text: braces, brackets and quotes are followed, so a "}" inside a string does not end it.
function callsOf(src) {
  const out = []; let at = 0;
  for (;;) {
    const i = src.indexOf('saveFile(', at); if (i < 0) return out;
    at = i + 9;
    if (/[\w.$]/.test(src[i - 1] || '') || src.slice(i - 9, i) === 'function ') continue;
    let j = at, depth = 0, q = null;
    for (; j < src.length; j++) {
      const ch = src[j];
      if (q) { if (ch === '\\') j++; else if (ch === q) q = null; continue; }
      if (ch === "'" || ch === '"' || ch === '`') { q = ch; continue; }
      if ('([{'.includes(ch)) depth++; else if (')]}'.includes(ch)) { if (!depth) break; depth--; }
    }
    out.push(src.slice(at, j));
  }
}
// The names of the members at the top of an object written as text
function keysOf(obj) {
  const keys = []; let depth = 0, q = null, start = true;
  for (let j = 0; j < obj.length; j++) {
    const ch = obj[j];
    if (q) { if (ch === '\\') j++; else if (ch === q) q = null; continue; }
    if (ch === "'" || ch === '"' || ch === '`') { q = ch; start = false; continue; }
    if ('([{'.includes(ch)) { depth++; if (depth === 1 && ch === '{') start = true; continue; }
    if (')]}'.includes(ch)) { depth--; continue; }
    if (depth === 1 && ch === ',') { start = true; continue; }
    if (depth === 1 && start && /[A-Za-z_]/.test(ch)) { const m = /^[A-Za-z_]\w*/.exec(obj.slice(j)); keys.push(m[0]); j += m[0].length - 1; start = false; continue; }
    if (!/\s/.test(ch)) start = false;
  }
  return keys;
}
// The visitor's own work, and the one file that draws its own credit line: each with the reason it needs no `from`
const OWN = { 'site/js/scenarios.js': "a scenario the visitor wrote, opened again by Import", 'site/js/ws_map.js': "the visitor's saved maps, opened again by Import", 'site/js/studyareas.js': "the areas the visitor drew, opened again by Import" };
const DRAWN = { 'site/js/mapimage.js': "the image draws the map's sources, the date and the address itself (tests/mapimage.test.js)" };
// Links that save a published file itself, not a file the page makes: the file is the one the register and the dictionary describe
const LINKS = { 'site/js/datamgmt.js': 1, 'site/js/dictionary.js': 1, 'site/js/scenarios.js': 1, 'site/unused-funds.html': 3 };

test('no script saves a file on its own: only js/download.js builds one', () => {
  for (const f of SCRIPTS) {
    if (f === 'site/js/download.js') continue;
    const s = read(f);
    assert.ok(!/\.download\s*=|setAttribute\(\s*['"]download|msSaveBlob|showSaveFilePicker/.test(s), `${f} saves a file without saveFile`);
    if (f !== 'site/js/core/surfscale.js' && f !== 'site/js/landcover.js') assert.ok(!/createObjectURL|new Blob\(/.test(s), `${f} makes a file without saveFile`);   // surfscale.js and landcover.js draw an image on the map: nothing is saved
    const links = (s.match(/<a\s[^>]*\bdownload\b/g) || []).length;
    assert.strictEqual(links, LINKS[f] || 0, `${f}: a link with "download" saves a file with no block; make the file with saveFile, or list the link in LINKS with its reason`);
  }
  for (const f of PAGES) {
    const s = read(f);
    assert.ok(!/createObjectURL|\.download\s*=|new Blob\(/.test(s), `${f} saves a file in the page itself`);
    assert.strictEqual((s.match(/<a\s[^>]*\bdownload\b/g) || []).length, LINKS[f] || 0, `${f}: a link with "download"`);
  }
  assert.match(read('site/js/common.js'), /function saveFile\(o\) \{[\s\S]{0,300}js\/download\.js\?v=\d+[\s\S]{0,500}Download\.save\(o\)/, 'saveFile loads js/download.js on the first save');
});

test('saveFile loads js/download.js once, tries again when the load fails, and then saves', async () => {
  const src = /\nfunction saveFile\(o\) \{[\s\S]*?\n\}\n/.exec(read('site/js/common.js'))[0];
  const made = [], saved = []; let fail = 0;
  const ctx = { Error, Promise, setTimeout: (f) => setTimeout(f, 0), document: { createElement: () => { const s = { remove() { s.gone = true; } }; made.push(s); return s; }, head: { appendChild: (s) => setTimeout(() => (fail-- > 0 ? s.onerror() : (ctx.Download = { save: (o) => { saved.push(o.name); return o.name; } }, s.onload())), 0) } } };
  vm.createContext(ctx); vm.runInContext(src + '\nthis.saveFile = saveFile;', ctx);
  fail = 3;   // every try fails: the save is refused, and nothing is kept for the next one
  await assert.rejects(ctx.saveFile({ name: 'a.csv' }), /js\/download\.js/);
  assert.strictEqual(made.length, 3, 'three tries'); assert.ok(made.every(s => s.gone), 'a script that failed is taken out of the page');
  fail = 1;   // the first try fails, the second loads
  assert.strictEqual(await ctx.saveFile({ name: 'b.csv' }), 'b.csv'); assert.strictEqual(made.length, 5);
  await Promise.all([ctx.saveFile({ name: 'c.csv' }), ctx.saveFile({ name: 'd.csv' })]);
  assert.strictEqual(made.length, 5, 'once loaded, the script is not asked for again'); assert.deepStrictEqual(saved, ['b.csv', 'c.csv', 'd.csv']);
  assert.match(made[0].src, /^js\/download\.js\?v=\d+$/);
});

test('every file a script saves says where its data come from', () => {
  let n = 0; const own = [], drawn = [];
  for (const f of SCRIPTS) {
    if (f === 'site/js/download.js' || f === 'site/js/common.js') continue;
    const src = read(f);
    assert.ok(!/\bDownload\.(save|build)\(/.test(src), `${f} calls Download directly: use saveFile`);
    for (const c of callsOf(src)) {
      n++;
      assert.ok(c.trim().startsWith('{'), `${f}: saveFile is given its object where it is called, so this test can read it: ${c.slice(0, 60)}`);
      const keys = keysOf(c), has = (k) => keys.includes(k), what = `${f}: saveFile(${c.slice(0, 70)}…)`;
      assert.ok(has('name'), `${what} has no name`);
      assert.strictEqual(['rows', 'text', 'data', 'blob'].filter(has).length, 1, `${what} gives one of rows, text, data or blob`);
      if (has('own')) { assert.match(c, /\bown: true\b/, what); assert.ok(!has('from'), `${what}: the visitor's own work has no source`); own.push(f); }
      else if (has('blob')) drawn.push(f);
      else {
        assert.ok(has('from'), `${what} does not say where its data come from (from: [...])`);
        const m = /\bfrom: \[([^\]]*)\]/.exec(c);   // a list written out: every name in quotes is a published file or a source
        if (m) for (const lit of m[1].match(/'[^']*'/g) || []) assert.ok(known(lit.slice(1, -1)), `${what}: ${lit} is not a published file or a source (data/credits.json)`);
      }
    }
  }
  assert.ok(n >= 34, `${n} files are saved through saveFile`);
  assert.deepStrictEqual([...new Set(own)].sort(), Object.keys(OWN).sort(), "the visitor's own work is saved without a block only where OWN says why");
  assert.deepStrictEqual([...new Set(drawn)].sort(), Object.keys(DRAWN).sort(), 'a file made elsewhere is saved only where DRAWN says why');
  assert.match(read('site/js/mapimage.js'), /creditLines/, 'the map image draws its credit lines');
});

test('a page whose script saves a file loads js/common.js, where saveFile is', () => {
  const users = new Set(SCRIPTS.filter(f => f !== 'site/js/common.js' && callsOf(read(f)).length).map(f => f.slice('site/'.length)));
  let n = 0;
  for (const p of PAGES) {
    const html = read(p), srcs = (html.match(/<script[^>]+src="([^"?]+)/g) || []).map(t => /src="([^"?]+)/.exec(t)[1]);
    if (srcs.some(s => users.has(s))) { n++; assert.ok(srcs.includes('js/common.js'), `${p} loads js/common.js`); assert.ok(srcs.indexOf('js/common.js') < srcs.findIndex(s => users.has(s)), `${p} loads js/common.js before the script that saves`); }
  }
  assert.ok(n >= 12, `${n} pages load a script that saves a file`);
});

// ── the ids the pages give as sources ────────────────────────────────────────
test('every id a series file gives as the source of a dataset is one a saved file can name', () => {
  const dir = path.join(ROOT, 'site', 'data'); let n = 0;
  for (const f of fs.readdirSync(dir).filter(x => /_series\.json$/.test(x))) {
    for (const v of JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')).vars || []) for (const id of v.sources || []) { n++; assert.ok(D.sources(C, [id]).length, `${f}: ${v.key} names the source "${id}", which data/credits.json cannot name (sources.json, or licences.json download.groups)`); }
  }
  assert.ok(n > 600, `${n} source ids checked`);
  const adapters = read('site/js/core/adapters.js'), ids = new Set();
  for (const m of adapters.matchAll(/sources: (\[[^\]]*\])|(?:HS_SRC|EXPOSURE_FROM) = (\{[^}]*\})/g)) for (const lit of (m[1] || m[2].replace(/\b\w+: \[/g, '[')).match(/'[a-z0-9_]+'/g) || []) ids.add(lit.slice(1, -1));
  for (const m of adapters.matchAll(/^\s*([a-z0-9_]+): \{ name: /gm)) ids.add(m[1]);
  assert.ok(ids.size >= 10, [...ids].join(' '));
  for (const id of ids) assert.ok(D.sources(C, [id]).length, `core/adapters.js names the source "${id}", which data/credits.json cannot name`);
  const hs = /const HS_FROM = (\{[^;]*\});/.exec(read('site/js/housing.js'));
  for (const lit of hs[1].match(/'[a-z0-9_]+'/g)) assert.ok(D.sources(C, [lit.slice(1, -1)]).length, `housing.js: ${lit}`);
});

test('the engine gives the sources of a list of datasets, and the comparison its table', () => {
  assert.match(read('site/js/core/engine.js'), /E\.from = \(keys\) => \[\]\.concat\(keys\)\.flatMap\(k => \(E\.V\[k\] \|\| \{\}\)\.sources \|\| \[\]\);/);
  const CP = require(path.join(ROOT, 'site', 'js', 'core', 'compare.js'));
  assert.strictEqual(typeof CP.table, 'function'); assert.strictEqual(CP.csv, undefined, 'the comparison writes no CSV text of its own');
});

test('a saved file says what its blank cells mean, in the words of value_status.json (data standards, rule 8; decision 135, step 6c)', () => {
  const path = require('node:path'), fs = require('node:fs');
  const C = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', 'credits.json'), 'utf8'));
  const vs = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'dictionary_src', 'value_status.json'), 'utf8'));
  const name = (id, lang) => vs.statuses.find(s => s.id === id).name[lang];
  // a reason a series gives for a blank
  const rows = [['GEOID', 'Deaths'], ['72001', null]];
  const lines = D.build({ name: 'x.csv', rows, from: [], blank: ['Fewer than 10 deaths', 'Fewer than 10 deaths', 'not a known reason'] }, C, 'en', DAY, HREF).text.split('\n');
  const bl = lines.filter(l => l.startsWith('Blank cells,'));
  assert.strictEqual(bl.length, 1, 'each reason once; an unknown reason is left out');
  assert.ok(bl[0].startsWith(`Blank cells,Fewer than 10 deaths,${name('withheld', 'en')},`), bl[0]);
  assert.strictEqual(lines[1], '72001,', 'the blank cell itself stays empty');
  // a published file whose record gives its fields a status, in Spanish
  const es = D.build({ name: 'x.csv', rows: [['a']], from: ['place_access.json'] }, C, 'es', DAY, HREF).text.split('\n').filter(l => l.startsWith('Celdas en blanco,'));
  assert.deepStrictEqual(es.map(l => l.split(',').slice(1, 3).join(',')), [`ts_m (límite 1000 m),${name('capped', 'es')}`, `tw_m (límite 1000 m),${name('capped', 'es')}`]);
  // JSON and "#" files say the same
  const j = JSON.parse(D.build({ name: 'x.json', data: { a: 1 }, from: ['population_blocks.json'] }, C, 'en', DAY, HREF).text);
  assert.deepStrictEqual(j.credits.blank.map(b => b.status), ['capped', 'capped']);
  assert.match(D.build({ name: 'x.csv', text: 'a\n1', from: [], blank: ['Withheld by USDA'] }, C, 'en', DAY, HREF).text, /^# blank: Withheld by USDA: Withheld by the source\. /m);
  // the visitor's own work and a file with no blanks to explain say nothing
  assert.doesNotMatch(D.build({ name: 'x.csv', rows: [['a']], from: ['inflation.json'] }, C, 'en', DAY, HREF).text, /Blank cells/);
  assert.doesNotMatch(D.build({ name: 'x.csv', rows: [['a']], own: true, blank: ['Withheld by USDA'] }, C, 'en', DAY, HREF).text, /Blank cells/);
});

test('a map says the same words for a blank as the download: the reason of the series, or "No data" (core/text.js)', () => {
  const Tx = require('../site/js/core/text.js');
  assert.strictEqual(Tx.blank({ noValue: 'Withheld by USDA' }), 'Withheld by USDA');
  assert.strictEqual(Tx.blank({}), 'No data');
  assert.strictEqual(Tx.blank(null), 'No data');
});
