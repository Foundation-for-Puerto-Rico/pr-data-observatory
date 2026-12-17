// The Data governance page's script (site/js/governance_page.js; docs/governance.md, section 8): the rows of "Where the rules stand" are worked out
// from the published files as they are, the clock on source terms is counted on the reader's day, and a count of zero is left out.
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
    I18N: { lang: lang || 'en', date: (d, o) => (typeof d === 'string' ? d : `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`), raw: (h) => h },   // a Date made by the script is not this context's Date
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

const ymd = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

test('a check runs out the same day 12 months later, as source_terms.py counts it', () => {
  assert.strictEqual(ymd(G.runsOut('2026-10-03', 12)), '2027-10-03');
  assert.strictEqual(ymd(G.runsOut('2028-02-29', 12)), '2029-02-28', 'a day the month does not have becomes the 28th');
  assert.strictEqual(ymd(G.runsOut('2026-12-31', 2)), '2027-02-28');
  assert.strictEqual(ymd(G.runsOut('2026-11-30', 1)), '2026-12-30');
});

test('the clock counts, on the reader\'s day, the checks in date, those that run out soon and those that have run out', () => {
  const c = { months: 12, warn_days: 60, by_day: { '2026-10-03': 70, '2026-11-10': 34, '2026-12-12': 50 }, none: 0 };
  const on = (y, m, d) => { const k = G.clock(c, new Date(y, m - 1, d, 15, 30)); return [k.ok, k.soon, k.out, k.first && ymd(k.first)]; };
  assert.deepStrictEqual(on(2026, 12, 12), [154, 0, 0, '2027-10-03']);
  assert.deepStrictEqual(on(2027, 8, 3), [154, 0, 0, '2027-10-03'], '61 days before the first runs out');
  assert.deepStrictEqual(on(2027, 8, 4), [154, 70, 0, '2027-10-03'], '60 days before');
  assert.deepStrictEqual(on(2027, 10, 3), [154, 104, 0, '2027-10-03'], 'the last day the oldest checks count');
  assert.deepStrictEqual(on(2027, 10, 4), [84, 34, 70, '2027-11-10'], 'the day after, they have run out');
  assert.deepStrictEqual(on(2028, 1, 1), [0, 0, 154, null]);
  const mixed = G.clock({ months: 12, warn_days: 60, by_day: { '2026-12-12': 1, '2026-10-03': 1, '2026-11-10': 1 } }, new Date(2026, 11, 12));
  assert.strictEqual(ymd(mixed.first), '2027-10-03', 'the first day is the earliest, whatever the order of the days');
  const empty = G.clock({ months: 12, warn_days: 60, by_day: {} }, new Date());
  assert.deepStrictEqual([empty.ok, empty.soon, empty.out, empty.first], [0, 0, 0, null]);
  assert.strictEqual(G.clock(undefined, new Date()).ok, 0);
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
  assert.deepStrictEqual([...rows].map(r => r.id).slice(0, 6), ['sources', 'checks', 'clock', 'watch', 'files', 'reviews']);
  assert.ok(text(by.sources.html).startsWith(`${g.sources.data} data sources. `));
  for (const n of Object.values(g.sources.by_class)) assert.ok(by.sources.html.includes(`<b>${n}</b>`), 'every class of the sources is shown');
  for (const n of Object.values(g.sources.checks)) assert.ok(by.checks.html.includes(`<b>${n}</b>`), 'every kind of check is shown');
  assert.ok(!/: <b>\d+<\/b> · [a-z-]+: <b>/.test(by.checks.html), 'every kind of check has a label, not its id');
  const checks = Object.values(g.sources.clock.by_day).reduce((a, b) => a + b, 0);
  assert.strictEqual(checks + g.sources.clock.none, g.sources.data, 'every data source is on the clock');
  const day = new Date(+g.sources.latest_check.slice(0, 4), +g.sources.latest_check.slice(5, 7) - 1, +g.sources.latest_check.slice(8, 10));
  const now = Object.fromEntries(G.registerRows(g, day).map(r => [r.id, r]));
  assert.ok(text(now.clock.html).startsWith(`A check counts for ${g.sources.clock.months} months. ${checks} of ${g.sources.data} checks are in date. The first runs out on `), text(now.clock.html));
  assert.ok(!/run out in the next|run out\.|no check on record/.test(text(now.clock.html)), 'on the day of the latest check nothing has run out or runs out soon');
  const w = g.sources.watch;
  assert.ok(text(by.watch.html).startsWith(`${w.compared} of ${w.pages} pages of licenses and terms are compared each day with what they said when last recorded.`), text(by.watch.html));
  if (w.not_compared) assert.ok(text(by.watch.html).includes(`A program cannot compare ${w.not_compared} pages: a person reads them.`));
  if (w.no_page) assert.ok(text(by.watch.html).includes(`${w.no_page} sources name no such page.`));
  assert.ok(text(by.files.html).startsWith(`${g.files.records} files. `));
  const open = Object.values(g.files.reviews.open).reduce((a, b) => a + b, 0);
  assert.ok(open > 0 ? /Open reviews<\/b>\. \S/.test(by.reviews.html) : by.reviews.html.includes('No review'));
  for (const r of rows) assert.ok(r.label && r.html, r.id);
});

test('a register with nothing open says so, and one with no flags has no flags row', () => {
  const g = { sources: { data: 1, by_class: { open: 1 }, checks: { verified: 1 }, oldest_check: '2026-12-01', latest_check: '2026-12-01' },
    files: { records: 1, by_class: { open: 1 }, reviews: { open: {}, cleared: {} }, flags: {} } };
  const rows = G.registerRows(g, new Date(2026, 11, 11));
  assert.deepStrictEqual([...rows].map(r => r.id), ['sources', 'checks', 'files', 'reviews'], 'a summary with no clock or watch draws neither row');
  assert.strictEqual(text(rows[0].html).split('.')[0], '1 data source');
  assert.strictEqual((rows[3].html.match(/No review/g) || []).length, 2);
});

test('the clock row says what runs out soon, what has run out and which sources have no check', () => {
  const g = { sources: { data: 6, by_class: { open: 6 }, checks: { verified: 5, none: 1 }, oldest_check: '2026-01-10', latest_check: '2026-12-01',
    clock: { months: 12, warn_days: 60, by_day: { '2026-01-10': 2, '2026-02-20': 1, '2026-12-01': 2 }, none: 1 }, watch: { pages: 4, compared: 3, not_compared: 1, no_page: 1 } },
    files: { records: 1, by_class: { open: 1 }, reviews: { open: {}, cleared: {} }, flags: {} } };
  const by = Object.fromEntries(G.registerRows(g, new Date(2027, 0, 15)).map(r => [r.id, r]));
  assert.strictEqual(text(by.clock.html), 'A check counts for 12 months. 3 of 6 checks are in date. The first runs out on 2027-02. 1 runs out in the next 60 days. 2 checks have run out. 1 source has no check on record.');
  assert.ok(by.clock.html.includes('<b>2 checks have run out.</b>') && by.clock.html.includes('<b>1 source has no check on record.</b>'), 'what has run out stands out');
  assert.strictEqual(text(by.watch.html), '3 of 4 pages of licenses and terms are compared each day with what they said when last recorded. A program cannot compare 1 page: a person reads it. 1 source names no such page.');
  const calm = Object.fromEntries(G.registerRows(g, new Date(2026, 0, 20)).map(r => [r.id, r]));
  assert.ok(!calm.clock.html.includes('have run out') && !calm.clock.html.includes('in the next'));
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
  for (const id of ['what', 'principles', 'roles', 'rules', 'state', 'licenses', 'no-license', 'gaps', 'related']) assert.match(html, new RegExp(`<section class="ws-sec ws-prose" id="${id}"`), id);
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


// "Sources that state no license" (data governance plan, step 4): one block for each kind of publisher. A position is FPR's: it shows only when
// the published list holds one.
const NONE = { sources: 3, files: 4, kinds: [
  { id: 'k1', name: { en: 'Kind <one>', es: 'Tipo uno' }, files: 4, sources: [
    { id: 'u1', name: 'Source & one', says: { en: 'Says EN', es: 'Dice ES' }, read: '2026-10-03', files: 4 },
    { id: 'u2', name: 'Source two', says: { en: 'Says two' }, read: null, files: 0 }] },
  { id: 'k2', name: { en: 'Kind two', es: 'Tipo dos' }, files: 1, position: { date: '2027-01-15', basis: { en: 'Basis <EN>', es: 'Base ES' } }, sources: [
    { id: 'u3', name: 'Source three', says: { en: 'Says three', es: 'Dice tres' }, read: '2026-12-09', files: 1 }] },
] };
const noPosition = (u) => ({ ...u, kinds: u.kinds.map(({ position, ...k }) => k) });
const allAdopted = (u) => ({ ...u, kinds: u.kinds.map(k => ({ ...k, position: NONE.kinds[1].position })) });

test('the lead counts the sources and the files, and says whether FPR has adopted a position', () => {
  assert.strictEqual(G.unstatedLead(noPosition(NONE)),
    '3 data sources state no license. 4 published files hold data from at least one of them. Foundation for Puerto Rico has not adopted a position on the use of these sources.');
  assert.ok(G.unstatedLead(NONE).endsWith('Foundation for Puerto Rico has adopted a position for 1 of 2 kinds of publisher.'));
  assert.ok(G.unstatedLead(allAdopted(NONE)).endsWith('Foundation for Puerto Rico has adopted a position for each kind of publisher.'));
  assert.ok(G.unstatedLead({ sources: 1, files: 1, kinds: [] }).startsWith('1 data source states no license. 1 published file holds data from at least one of them.'));
});

test('each kind of publisher lists its sources with what each publisher states, the day of the check and the files', () => {
  const html = G.unstatedBlocks(NONE), a = html.slice(0, html.indexOf('data-kind="k2"')), b = html.slice(html.indexOf('data-kind="k2"'));
  assert.strictEqual((html.match(/<details/g) || []).length, 2);
  assert.deepStrictEqual([...html.matchAll(/data-source="([^"]+)"/g)].map(m => m[1]), ['u1', 'u2', 'u3']);
  assert.ok(a.includes('Kind &lt;one>') && !a.includes('Kind <one>'), 'the name is escaped');
  assert.ok(a.includes('href="dictionary.html#src-u1"') && a.includes('Source &amp; one'));
  for (const t of ['2 sources', 'No position adopted', 'What its publisher states', 'Says EN', 'Checked on 2026-10-03. In 4 published files.', 'Says two', 'In no published file.']) assert.ok(text(a).includes(t), t);
  assert.ok(a.includes('class="gv-open"'), 'a kind with no position is marked in its summary');
  assert.ok(!text(a).includes("FPR's position") && !text(a).includes('Checked on null'));
  for (const t of ['1 source', "FPR's position, adopted on 2027-01-15. Basis &lt;EN>", 'Says three', 'Checked on 2026-12-09. In 1 published file.']) assert.ok(text(b).includes(t), t);
  assert.ok(!b.includes('gv-open') && !text(b).includes('No position adopted'), 'a kind with a position is not marked as open');
  assert.strictEqual(G.unstatedBlocks({}), '');
  assert.strictEqual(G.unstatedBlocks(undefined), '');
});

test('the list of the sources that state no license is in Spanish on the Spanish page', () => {
  const html = text(load('es').unstatedBlocks(NONE));
  for (const t of ['Tipo uno', 'Dice ES', 'Says two', 'Tipo dos', 'Base ES', 'Dice tres']) assert.ok(html.includes(t), t);
  assert.ok(!html.includes('Says EN') && !html.includes('Kind two') && !html.includes('Basis'));
});

test('the published list draws every source that states no license once, and no position that FPR has not adopted', () => {
  const u = JSON.parse(read('site/data/licences.json')).unstated, html = G.unstatedBlocks(u);
  const ids = [...html.matchAll(/data-source="([^"]+)"/g)].map(m => m[1]);
  assert.strictEqual(ids.length, u.sources);
  assert.strictEqual(new Set(ids).size, ids.length);
  assert.strictEqual((html.match(/<details/g) || []).length, u.kinds.length);
  for (const k of u.kinds) {
    for (const lang of ['en', 'es']) assert.ok(k.name[lang], `${k.id}.name.${lang}`);
    for (const s of k.sources) for (const lang of ['en', 'es']) assert.ok(s.says[lang], `${s.id}.says.${lang}`);
    assert.ok(k.files <= u.files && k.sources.every(s => s.files <= k.files), k.id);
  }
  const reg = JSON.parse(read('dictionary_src/licences.json')).unstated.kinds;
  for (const k of u.kinds) assert.strictEqual(!!k.position, 'position' in reg[k.id], `${k.id}: the page shows a position only when the register holds it`);
  assert.strictEqual((html.match(/class="gv-open"/g) || []).length, u.kinds.filter(k => !k.position).length);
});

test('the page fills the list and its lead from the file of licenses, and says so when the file cannot be read', () => {
  const src = read('site/js/governance_page.js'), html = read('site/governance.html');
  for (const id of ['govNoLic', 'govNoLicLead', 'govNoLicWait']) { assert.ok(html.includes(`id="${id}"`), id); assert.ok(src.includes(`getElementById('${id}')`), id); }
  assert.match(src, /none\.innerHTML = unstatedBlocks\(t\.unstated\)/);
  assert.match(src, /getElementById\('govNoLicLead'\)\.textContent = unstatedLead\(t\.unstated\)/);
});

// ── Data standards (decision 134, step 5; docs/data-standards.md) ──
const rule = (o) => ({ checked: true, met: 10, of: 10, exceptions: [], ...o });

test('the lead of the standards counts the required ones and those that every file meets', () => {
  const rules = [rule(), rule({ met: 8, exceptions: [{ reason: { en: 'why' }, items: ['a', 'b'] }] }), rule({ checked: false, met: 3 }), rule({ checked: false, met: 0, of: 0 }), rule({ checked: false })];
  assert.strictEqual(G.standardsLead({ rules }),
    '5 standards are measured on every proposed change to the Observatory: 2 required and 3 counted. '
    + 'Every file and series meets 1 of the 2 required standards. In the other 1, some files differ, each for a stated reason.');
});

test('when every required standard is met the lead says so and names no other', () => {
  const lead = G.standardsLead({ rules: [rule(), rule(), rule({ checked: false, met: 1 })] });
  assert.ok(lead.endsWith('Every file and series meets the 2 required standards.'), lead);
  assert.ok(!lead.includes('In the other'), lead);
});

test('a required standard with an exception that has no reason yet is not counted as met, and the lead claims no reason for it', () => {
  const lead = G.standardsLead({ rules: [rule({ exceptions: [{ reason: null, items: ['a'] }] }), rule()] });
  assert.ok(lead.endsWith('Every file and series meets 1 of the 2 required standards. In the other 1, some files differ.'), lead);
  const mixed = G.standardsLead({ rules: [rule({ met: 9, exceptions: [{ reason: { en: 'why' }, items: ['a'] }] }), rule({ exceptions: [{ reason: null, items: ['b'] }] }), rule()] });
  assert.ok(mixed.endsWith('meets 1 of the 3 required standards. In the other 2, some files differ.'), mixed);
});

test('the lead counts the published standards as the Data management page does', () => {
  const ds = JSON.parse(read('site/data/data_standards.json'));
  const D = require(path.join(ROOT, 'site', 'js', 'datastandards.js')), sum = D.summary(ds.rules);
  const lead = G.standardsLead(ds), n = ds.rules.length;
  assert.ok(lead.startsWith(`${n} standards are measured on every proposed change to the Observatory: ${sum.required} required and ${n - sum.required} counted. `), lead);
  assert.ok(sum.exceptions ? lead.endsWith(`Every file and series meets ${sum.met} of the ${sum.required} required standards. In the other ${sum.exceptions}, some files differ, each for a stated reason.`)
    : lead.endsWith(`Every file and series meets the ${sum.required} required standards.`), lead);
});

test('the page has the section on data standards, fills it from the results and says so when they cannot be read', () => {
  const src = read('site/js/governance_page.js'), html = read('site/governance.html');
  assert.ok(html.includes('<section class="ws-sec ws-prose" id="standards"'));
  assert.ok(html.includes('<a href="#standards">Data standards</a>'), 'the menu of the page');
  assert.ok(html.includes('id="govStd"') && src.includes("getElementById('govStd')"));
  assert.match(src, /el\.textContent = standardsLead\(await fetchJson\('data\/data_standards\.json'\)\)/);
  assert.match(src, /catch \(e\) \{ el\.textContent = T\('The results could not be loaded\. Reload the page to try again\.'\); \}/);
  assert.match(src, /draw\(\)\.then\(drawLicences, drawLicences\)\.then\(drawStandards, drawStandards\)/, 'the standards are read last, also when an earlier file failed');
  assert.ok(html.indexOf('id="standards"') > html.indexOf('id="no-license"') && html.indexOf('id="standards"') < html.indexOf('id="gaps"'));
  assert.ok(html.includes('A required standard stops a proposed change when a file breaks it, until the file is fixed or its reason is stated.'), 'the page says what required and counted mean');
  assert.ok(JSON.parse(read('dictionary_src/routes.json')).routes.governance.later.includes('data_standards.json'), 'the route of the page lists the file it reads');
});

test('the section links to each standard, to the one guide and to the catalog in DCAT', () => {
  const html = read('site/governance.html'), sec = html.slice(html.indexOf('id="standards"'), html.indexOf('id="gaps"'));
  assert.ok(sec.includes('<a href="data-management.html#standards">Each standard and its result</a>'));
  assert.ok(sec.includes('href="https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/blob/main/docs/data-standards.md"'));
  assert.ok(sec.includes('<a href="data/dcat.jsonld">The catalog in DCAT</a>'));
  assert.ok(sec.includes('<a href="data/datapackage.json">The schemas of the files, as a Data Package</a>'));
  assert.ok(fs.existsSync(path.join(ROOT, 'docs', 'data-standards.md')) && fs.existsSync(path.join(ROOT, 'site', 'data', 'dcat.jsonld')));
  assert.ok(read('site/data-management.html').includes('id="standards"'), 'the link has a target');
});

test('the gaps say what is still missing of the standards and the catalog, and no longer what is done', () => {
  const html = read('site/governance.html'), gaps = html.slice(html.indexOf('id="gaps"'), html.indexOf('id="related"'));
  assert.ok(!html.includes('the catalog is not in a format that other catalogs read'));
  assert.ok(gaps.includes('No program checks a new file against one rule for small numbers.'));
  assert.ok(gaps.includes('gives a link for contact and no e-mail address, so it does not meet DCAT-US'));
  const ds = JSON.parse(read('site/data/data_standards.json'));
  assert.strictEqual(gaps.includes('Some data standards are counted and not yet required'), ds.rules.some(r => !r.checked), 'the gap is on the page only while a standard is counted');
});

test('every text of the standards section has its Spanish', () => {
  const es = JSON.parse(read('i18n_src/es/governance.json')), src = read('site/js/governance_page.js');
  const body = src.slice(src.indexOf('function standardsLead'), src.indexOf('/** The list of licenses is read after'));
  const keys = [...body.matchAll(/T\('((?:[^'\\]|\\.)*)'/g)].map(m => m[1]);
  assert.strictEqual(keys.length, 6);
  assert.ok(es['A required standard stops a proposed change when a file breaks it, until the file is fixed or its reason is stated. A counted standard is measured and stops nothing until every file has the field it needs.']);
  for (const k of keys) { assert.ok(es[k] && es[k] !== k, k); for (const v of k.match(/\{\w+\}/g) || []) assert.ok(es[k].includes(v), `${k}: ${v}`); }
});

test('the withdrawn files: none, or each one with its day, reason, files, note and change (rule 4.9)', () => {
  const g = JSON.parse(read('site/data/dictionary_summary.json')).governance;
  const none = Object.fromEntries(G.registerRows({ ...g, withdrawals: [] }, new Date(2026, 11, 14)).map(r => [r.id, r]));
  assert.strictEqual(text(none.withdrawals.html), 'No published file has been withdrawn.');
  const w = [{ date: '2027-02-01', files: ['a.json', 'b<x>.json'], reason: 'person-request', note: { en: 'Removed on request.', es: 'Retirado a solicitud.' },
    change: 'https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/pull/1' }];
  const row = Object.fromEntries(G.registerRows({ ...g, withdrawals: w }, new Date(2027, 1, 2)).map(r => [r.id, r])).withdrawals;
  assert.strictEqual(text(row.html), '1 withdrawal.2027-02-01 · Request of a person · a.json, b&lt;x>.json. Removed on request. The change');
  assert.ok(row.html.includes('href="https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/pull/1"'));
  const es = Object.fromEntries(load('es').registerRows({ ...g, withdrawals: w }, new Date(2027, 1, 2)).map(r => [r.id, r])).withdrawals;
  assert.ok(es.html.includes('Retirado a solicitud.'), 'the note in the reader\'s language');
  const before = G.registerRows({ ...g, withdrawals: undefined }, new Date(2026, 11, 14));
  assert.ok(![...before].some(r => r.id === 'withdrawals'), 'a summary without the list draws no row');
});
