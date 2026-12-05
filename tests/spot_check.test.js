// Tests for the monthly spot check (tests/spot_check.js; decision 122, step 3). Run: node --test tests/spot_check.test.js
const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');
const fs = require('node:fs');
const os = require('node:os');

const S = require(path.join(__dirname, 'spot_check.js'));
const DC = require(path.join(__dirname, 'data_checks.js'));
const stats = require(path.join(__dirname, '..', 'site', 'js', 'core', 'stats.js'));

test('every month drawn is valid: results from the list, a wrong value links its issue, a review has a date and a role, never a name', () => {
  for (const m of S.months()) {
    const doc = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'dictionary_src', 'spot_checks', `${m}.json`), 'utf8'));
    assert.deepStrictEqual(S.lint(doc, m), [], m);
    assert.strictEqual(doc.values.length, S.SIZE, `${m}: ${S.SIZE} values a month`);
  }
  assert.ok(S.months().length >= 1, 'the first month is drawn');
});

test('the draw is repeatable, features weigh more, a source drawn in the last 12 months waits, and no series is drawn twice', () => {
  const { E } = DC.load();
  const none = new Set();
  const a = S.draw(E, '2027-01', stats, undefined, none), b = S.draw(E, '2027-01', stats, undefined, none), c = S.draw(E, '2027-02', stats, undefined, none);
  assert.deepStrictEqual(a, b, 'the same month gives the same draw');
  assert.notDeepStrictEqual(a.map(v => v.key), c.map(v => v.key), 'another month gives another draw');
  assert.strictEqual(a.length, S.SIZE);
  assert.strictEqual(new Set(a.map(v => v.key)).size, a.length, 'no series twice');
  const sources = new Set(a.slice(0, S.ROTATE).map(v => v.source));
  assert.strictEqual(sources.size, S.ROTATE, 'the first values come from different sources that are due');
  const recent = new Set(sources), d = S.draw(E, '2027-01', stats, undefined, recent);
  for (const v of d.slice(0, S.ROTATE)) assert.ok(!recent.has(v.source), `${v.source} was drawn in the last 12 months: it waits`);
  for (const v of a) { const s = E.V[v.key]; const i = v.place === '72' ? E.geo.pr : E.geo.ids.indexOf(v.place); assert.strictEqual(s.years[v.year][i], v.value, `${v.key} ${v.place} ${v.year} is a published value`); }
});

test('over a year the rotation reaches every source', () => {
  const { E } = DC.load(), U = S.universe(E), all = new Set(U.map(u => u.source));
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'spot-')), root = dir;
  fs.mkdirSync(path.join(root, 'dictionary_src', 'spot_checks'), { recursive: true });
  const seen = new Set();
  // months of a year, each drawn knowing the months before it, as the files would hold them
  let recent = new Set();
  const months = Array.from({ length: 12 }, (_, i) => `2027-${String(i + 1).padStart(2, "0")}`);
  for (const m of months) { const d = S.draw(E, m, stats, undefined, recent); d.forEach(v => { seen.add(v.source); recent.add(v.source); }); }
  fs.rmSync(dir, { recursive: true, force: true });
  if (all.size <= 12 * S.ROTATE) assert.strictEqual(seen.size, all.size, `${all.size} sources, ${seen.size} reached in ${months.length} months`);
  else assert.ok(seen.size >= 12 * S.ROTATE, 'as many sources as the rotation allows');
});

test('a month file: results, issue links and the reviewer role', () => {
  const v = (r, issue) => ({ n: 1, key: 'k', source: 's', place: '72', year: 2020, value: 1, result: r, issue });
  const ok = { month: '2026-12', seed: 202612, reviewed: '2026-12-20', reviewer_role: { en: 'Program officer, data', es: 'Oficial de programa, datos' }, values: [v('right'), v('cannot_tell'), v('wrong', 'https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/issues/90')] };
  assert.deepStrictEqual(S.lint(ok, '2026-12'), []);
  assert.ok(S.lint({ ...ok, values: [v('wrong')] }, '2026-12').some(p => /issue/.test(p)));
  assert.ok(S.lint({ ...ok, values: [v('maybe')] }, '2026-12').some(p => /result is one of/.test(p)));
  assert.ok(S.lint({ ...ok, reviewer_role: null }, '2026-12').some(p => /role/.test(p)));
  assert.ok(S.lint({ ...ok, reviewer_role: { en: 'Program officer, data' } }, '2026-12').some(p => /Spanish/.test(p)), 'the role in both languages');
  assert.ok(S.lint({ ...ok, reviewer_role: { en: 'Maria Lopez', es: 'María López' } }, '2026-12').some(p => /name/.test(p)));
  assert.ok(S.lint({ ...ok, values: [v(null)] }, '2026-12').some(p => /no result/.test(p)));
  assert.ok(S.lint({ ...ok, reviewed: null }, '2026-12').some(p => /date reviewed/.test(p)));
  assert.strictEqual(S.seedOf('2026-12'), 202612);
});

test('the page shows the latest month with labels and sources', () => {
  const doc = DC.current();
  assert.ok(doc.spot && doc.spot.month === S.months().slice(-1)[0], 'data_checks.json has the latest month');
  assert.strictEqual(doc.spot.list.length, S.SIZE);
  for (const x of doc.spot.list) { assert.ok(x.label.en && x.label.es && x.source.name, x.key); assert.ok(x.place, x.key); }
});

test('a published value keeps its own decimals, with its unit', () => {
  const VIEW = require(path.join(__dirname, '..', 'site', 'js', 'datachecks.js'));
  const f = (v, d) => v.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  assert.strictEqual(VIEW.valueText(96.1, '', f), '96.1');
  assert.strictEqual(VIEW.valueText(8.57, '%', f), '8.57%');
  assert.strictEqual(VIEW.valueText(385087, '$', f), '$385,087');
  assert.strictEqual(VIEW.valueText(135, 'kt', f), '135 kt');
  assert.strictEqual(VIEW.valueText(null, '', f), '—');
});
