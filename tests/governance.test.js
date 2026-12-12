// The Data governance page's script (site/js/governance_page.js; docs/governance.md, section 8): the rows of "Where the rules stand" are worked out
// from the published files as they are, a check counts as recent by its month, and a count of zero is left out.
// Run: node --test tests/governance.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const fill = (s, v) => (v ? s.replace(/\{(\w+)\}/g, (m, k) => (k in v ? v[k] : m)) : s);

/** The script in a bare context, with the helpers common.js and i18n.js give a page. No document: nothing is drawn. */
function load(lang) {
  const ctx = {
    T: fill, Tn: (n, one, other, v) => fill(n === 1 ? one : other, { n, ...(v || {}) }), Th: fill,
    esc: (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;'), fmt: (n) => String(n),
    I18N: { lang: lang || 'en', date: (d, o) => (d instanceof Date ? `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}` : String(d)), raw: (h) => h },
    LICENCE_LABEL: () => ({ open: 'Open license', 'open-with-conditions': 'Open license, with conditions', own: "FPR's own", unstated: 'License not stated', 'licensed-not-open': 'Licensed, not open' }),
    REPORT_URL: 'https://example.org/report', fetchJson: async () => ({}), console,
  };
  vm.createContext(ctx);
  vm.runInContext(read('site/js/governance_page.js') + '\n;this.Governance = Governance;', ctx, { filename: 'governance_page.js' });
  return ctx.Governance;
}
const G = load();
const text = (html) => html.replace(/<[^>]+>/g, '');
// rows come from the script's own context: [...rows] makes them arrays of this one, so deepStrictEqual compares them

test('a check is recent when its month is one of the 12 that end with this month', () => {
  const by = { '2025-11': 9, '2025-12': 5, '2026-01': 3, '2026-12': 2, '2027-01': 7 };
  assert.strictEqual(G.recent(by, new Date(2026, 11, 11)), 5, 'January to December 2026');
  assert.strictEqual(G.recent(by, new Date(2026, 10, 30)), 8, 'December 2025 to November 2026');
  assert.strictEqual(G.recent(by, new Date(2028, 0, 1)), 0, 'February 2027 to January 2028: January 2027 is one month too old');
  assert.strictEqual(G.recent(by, new Date(2027, 11, 31)), 7, 'January to December 2027');
  assert.strictEqual(G.recent({}, new Date()), 0);
  assert.strictEqual(G.recent(undefined, new Date()), 0);
});

test('parts: the order given, then any other key, and no zero', () => {
  assert.strictEqual(text(G.parts({ b: 2, a: 1, z: 0, new_kind: 4 }, { a: 'A', b: 'B', z: 'Z' }, ['a', 'b', 'z'])), 'A: 1 · B: 2 · new_kind: 4');
  assert.strictEqual(G.parts({}, { a: 'A' }), '');
  assert.strictEqual(G.parts(undefined, { a: 'A' }), '');
});

test('the rows of the registers say what the published summary holds', () => {
  const g = JSON.parse(read('site/data/dictionary_summary.json')).governance;
  assert.ok(g, 'dictionary.py writes the governance summary into dictionary_summary.json');
  const rows = G.registerRows(g, new Date(2026, 11, 11)), by = Object.fromEntries(rows.map(r => [r.id, r]));
  assert.deepStrictEqual([...rows].map(r => r.id).slice(0, 4), ['sources', 'checks', 'files', 'reviews']);
  assert.ok(text(by.sources.html).startsWith(`${g.sources.data} data sources. `));
  for (const n of Object.values(g.sources.by_class)) assert.ok(by.sources.html.includes(`<b>${n}</b>`), 'every class of the sources is shown');
  for (const n of Object.values(g.sources.checks)) assert.ok(by.checks.html.includes(`<b>${n}</b>`), 'every kind of check is shown');
  assert.ok(!/: <b>\d+<\/b> · [a-z-]+: <b>/.test(by.checks.html), 'every kind of check has a label, not its id');
  assert.match(text(by.checks.html), new RegExp(`${G.recent(g.sources.checked_by_month, new Date(2026, 11, 11))} of ${g.sources.data} were checked in the last 12 months\\.`));
  assert.ok(text(by.files.html).startsWith(`${g.files.records} files. `));
  const open = Object.values(g.files.reviews.open).reduce((a, b) => a + b, 0);
  assert.ok(open > 0 ? /Open reviews<\/b>\. \S/.test(by.reviews.html) : by.reviews.html.includes('No review'));
  for (const r of rows) assert.ok(r.label && r.html, r.id);
});

test('a register with nothing open says so, and one with no flags has no flags row', () => {
  const g = { sources: { data: 1, by_class: { open: 1 }, checks: { verified: 1 }, checked_by_month: { '2026-12': 1 }, oldest_check: '2026-12-01', latest_check: '2026-12-01' },
    files: { records: 1, by_class: { open: 1 }, reviews: { open: {}, cleared: {} }, flags: {} } };
  const rows = G.registerRows(g, new Date(2026, 11, 11));
  assert.deepStrictEqual([...rows].map(r => r.id), ['sources', 'checks', 'files', 'reviews']);
  assert.strictEqual(text(rows[0].html).split('.')[0], '1 data source');
  assert.strictEqual((rows[3].html.match(/No review/g) || []).length, 2);
});

test('the rows of the data checks say what data_checks.json holds', () => {
  const d = JSON.parse(read('site/data/data_checks.json'));
  const rows = G.checkRows(d), by = Object.fromEntries(rows.map(r => [r.id, r]));
  assert.deepStrictEqual([...rows].map(r => r.id), ['rules', 'facts', 'spot', 'corrections']);
  const explained = d.flags.filter(f => f.status === 'explained').length;
  assert.ok(text(by.rules.html).startsWith(`${d.rules.length} rules on ${d.series} series. ${d.flags.length} datasets flagged: ${explained} explained`), text(by.rules.html));
  const open = G.checkRows({ ...d, flags: [{ status: 'explained' }, { status: 'to_fix' }, { status: 'new' }, { status: 'new' }] })[0];
  assert.ok(text(open.html).includes('4 datasets flagged: 1 explained · 1 to fix · 2 not yet reviewed.'), 'a flag to fix or not yet reviewed is said, not hidden');
  assert.ok(text(G.checkRows({ ...d, flags: [] })[0].html).includes('0 datasets flagged. '));
  assert.strictEqual(text(by.facts.html), `${d.facts.agree} of ${d.facts.facts} figures agree with what their publishers state.`);
  assert.ok(text(by.spot.html).includes(`${d.spot.size} figures drawn on ${d.spot.drawn}.`));
  assert.ok(text(by.spot.html).endsWith(d.spot.reviewed ? `Reviewed on ${d.spot.reviewed}.` : 'Not reviewed yet.'));
  const last = d.corrections.map(c => c.date).sort().pop();
  assert.strictEqual(text(by.corrections.html), `${d.corrections.length} corrections published. The latest is of ${last}.`);
});

test('the page loads its script after common.js and shows the policy without it', () => {
  const html = read('site/governance.html');
  assert.match(html, /<script src="js\/common\.js\?v=\d+"><\/script>\r?\n<script src="js\/governance_page\.js\?v=\d+"><\/script>/);
  assert.match(html, /<table class="pt gv-tbl" id="govState" hidden>/, 'the table of figures stays hidden until it is filled');
  for (const id of ['what', 'principles', 'roles', 'rules', 'state', 'gaps', 'related']) assert.match(html, new RegExp(`<section class="ws-sec ws-prose" id="${id}"`), id);
});

// "Licenses and reuse" (data governance plan, step 2): one block for each license or set of terms, with the sources under it.
const LIST = { sources: 2, licences: [
  { id: 'a', name: 'License <A>', url: 'https://example.org/a', text: 'licenses/A.txt', read: '2026-12-11', asks: { en: 'Ask EN', es: 'Pide ES' }, reuse: { en: 'Reuse EN', es: 'Reusar ES' },
    sources: [{ id: 's1', name: 'Source one', credit: 'Source: One & co', met: { en: 'Met EN', es: 'Cumple ES' }, also: { en: 'Also EN', es: 'Además ES' }, open: { en: 'Open EN', es: 'Abierto ES' } }] },
  { id: 'b', name: 'Terms B', name_es: 'Términos B', url: 'https://example.org/b', read: '2026-12-11', asks: { en: 'Ask B' }, reuse: { en: 'Reuse B' }, sources: [{ id: 's2', name: 'Source two', met: { en: 'Met B' } }, { id: 's3', name: 'Source three', met: { en: 'Met C' } }] },
] };

test('the list of licenses shows what each one asks, how to reuse the data and where each source meets it', () => {
  const html = G.licenceBlocks(LIST), a = html.slice(0, html.indexOf('data-lic="b"')), b = html.slice(html.indexOf('data-lic="b"'));
  assert.strictEqual((html.match(/<details/g) || []).length, 2);
  assert.ok(a.includes('License &lt;A>') && !a.includes('License <A>'), 'the name is escaped');
  assert.ok(a.includes('href="https://example.org/a"') && a.includes('href="licenses/A.txt"'));
  assert.ok(a.includes('href="dictionary.html#src-s1"'));
  for (const t of ['1 source', 'Read on 2026-12-11.', 'What it asks. Ask EN', 'To reuse the data. Reuse EN', 'Met EN', 'Its publisher also asks. Also EN', 'Not settled. Open EN', 'Credit line. Source: One &amp; co']) assert.ok(text(a).includes(t), t);
  assert.ok(a.includes('class="gv-open"'), 'a license with an open point is marked in its summary');
  assert.ok(text(b).includes('2 sources') && !b.includes('gv-open') && !b.includes('Copy kept with the Observatory') && !b.includes('Credit line'));
});

test('the list is in Spanish on the Spanish page, and in English where a record has no Spanish', () => {
  const html = text(load('es').licenceBlocks(LIST));
  for (const t of ['Pide ES', 'Reusar ES', 'Cumple ES', 'Además ES', 'Abierto ES', 'Ask B', 'Met B', 'Términos B', 'License &lt;A>']) assert.ok(html.includes(t), t);
  assert.ok(!html.includes('Ask EN') && !html.includes('Met EN') && !html.includes('Terms B'));
  assert.ok(text(G.licenceBlocks(LIST)).includes('Terms B'), 'the English page keeps the English name');
});

test('the published list draws every source that is open with conditions once', () => {
  const t = JSON.parse(read('site/data/licences.json')), html = G.licenceBlocks(t);
  const ids = [...html.matchAll(/data-source="([^"]+)"/g)].map(m => m[1]);
  assert.strictEqual(ids.length, t.sources);
  assert.strictEqual(new Set(ids).size, ids.length);
  assert.strictEqual((html.match(/<details/g) || []).length, t.licences.length);
  for (const l of t.licences) for (const k of ['asks', 'reuse']) for (const lang of ['en', 'es']) assert.ok(l[k][lang], `${l.id}.${k}.${lang}`);
  for (const l of t.licences) if (l.text) assert.ok(fs.existsSync(path.join(ROOT, 'site', l.text)), l.text);
});
