// Tests for the data checks (tests/data_checks.js; decision 122, step 1) and the Data management page's section that shows them (site/js/datachecks.js).
// The first test is the check itself: every flag the rules raise on the published data is explained, no explanation is left over, and
// site/data/data_checks.json is what the rules give. Run: node --test tests/data_checks.test.js
const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');

const DC = require(path.join(__dirname, 'data_checks.js'));
const VIEW = require(path.join(__dirname, '..', 'site', 'js', 'datachecks.js'));

test('the published data: every flag explained, no explanation left over, data_checks.json current', () => {
  const { found, rev, res } = DC.build();
  assert.ok(res.series > 500, `only ${res.series} series loaded: the engine did not load the data files`);
  assert.deepStrictEqual(rev.unexplained.map(f => `${f.rule} ${f.key} ${f.period}: ${f.detail}`), [], 'a new flag: fix the data, or explain it in dictionary_src/audit_exceptions.json (node tests/data_checks.js --list)');
  assert.deepStrictEqual(rev.stale, [], 'an explanation matches no flag: remove or correct it in dictionary_src/audit_exceptions.json');
  assert.ok(DC.same(DC.current(), res), 'site/data/data_checks.json is not current: run node tests/data_checks.js and commit what it writes');
  assert.ok(found.length > 0);
});

test('every flag on the page has its reason and what was checked in both languages, and a Spanish label', () => {
  const doc = DC.current();
  for (const f of doc.flags) {
    for (const k of ['reason', 'checked']) assert.ok(f[k] && f[k].en && f[k].es && f[k].en !== f[k].es, `${f.rule} ${f.key}: ${k} needs English and Spanish`);
    assert.ok(['explained', 'to_fix'].includes(f.status), `${f.key}: status ${f.status}`);
    assert.ok(f.label.es, f.key);
  }
  for (const r of doc.rules) assert.ok(r.name.es && r.what.es && r.name.es !== r.name.en, r.id);
});

// A small engine: 20 municipios and Puerto Rico last, as the map's engine has them.
const N = 20;
const fakeEngine = (sets) => {
  const V = {};
  for (const s of sets) V[s.key] = { label: s.key, type: 'count', unit: '', ...s, ys: Object.keys(s.years).map(Number) };
  return { geo: { pr: N, names: Array.from({ length: N }, (_, i) => `M${i}`) }, V, list: () => Object.values(V) };
};
const row = (v, island) => [...Array(N).fill(v), island === undefined ? v * N : island];
const summed = (a) => { a[N] = a.slice(0, N).reduce((t, v) => t + (typeof v === 'number' ? v : 0), 0); return a; };   // Puerto Rico = the municipios
const keys = (found, rule) => found.filter(f => f.rule === rule).map(f => `${f.key} ${f.period}`);

test('the rules catch what they are for, and leave alone what they are not for', () => {
  globalThis.fmt = globalThis.fmt || ((n) => String(n));
  const off = row(10, 250), jump = row(10); jump[3] = 600; summed(jump); const jumpPrev = row(10); jumpPrev[3] = 100; summed(jumpPrev);
  const E = fakeEngine([
    { key: 'sum_off', years: { 2020: off } },                                     // 200 against 250
    { key: 'sum_ok', years: { 2020: row(10, 200.5) } },                             // within 0.5%
    { key: 'sum_withheld', withheld: true, years: { 2020: off } },                  // the source hides small figures: not added up
    { key: 'neg', years: { 2020: summed([...Array(N).fill(1).map((v, i) => i ? v : -3), 0]) } },
    { key: 'share', unit: '%', type: 'rate', years: { 2020: [...Array(N).fill(50), 120] } },
    { key: 'share_change_pct', unit: '%', type: 'rate', years: { 2020: [...Array(N).fill(-40), 130] } },   // a change: may be below 0 or over 100
    { key: 'old', years: { 1700: row(1) } },
    { key: 'no_island', type: 'rate', years: { 2020: [...Array(N).fill(3), null] } },
    { key: 'no_island_by_design', type: 'rate', noIsland: true, years: { 2020: [...Array(N).fill(3), null] } },
    { key: 'copied', years: { 2019: row(7), 2020: row(7) } },
    { key: 'copied_static', static: true, years: { 2019: row(7), 2020: row(7) } },
    { key: 'jumpy', years: { 2019: jumpPrev, 2020: jump } },
    { key: 'small_jump', years: { 2019: row(100), 2020: row(490) } },                 // 4.9 times: under the threshold
    { key: 'busiest', label: 'Busiest road, vehicles a day', years: { 2020: row(5) } },
    { key: 'erate', label: 'Public libraries (USAC E-Rate)', years: { 2020: row(5) } },   // a program's name, not a rate
    { key: 'text', years: { 2020: [...Array(N).fill(1).map((v, i) => i ? v : 'n/a'), 19] } },
  ]);
  const found = DC.flags(E, 2026);
  assert.deepStrictEqual(keys(found, 'adds_up'), ['sum_off 2020']);
  assert.deepStrictEqual(keys(found, 'not_negative'), ['neg 2020']);
  assert.deepStrictEqual(keys(found, 'share_range'), ['share 2020']);
  assert.deepStrictEqual(keys(found, 'years'), ['old 1700']);
  assert.deepStrictEqual(keys(found, 'island_value'), ['no_island 2020']);
  assert.deepStrictEqual(keys(found, 'copied_year'), ['copied 2019-2020']);
  assert.deepStrictEqual(keys(found, 'jumps'), ['jumpy 2019-2020']);
  assert.deepStrictEqual(keys(found, 'type_words'), ['busiest all']);
  assert.deepStrictEqual(keys(found, 'numbers'), ['text 2020']);
});

test('explanations match by rule, dataset and period; one that matches nothing is reported', () => {
  const found = [{ rule: 'jumps', key: 'a', period: '2019-2020' }, { rule: 'jumps', key: 'a', period: '2020-2021' }, { rule: 'adds_up', key: 'b', period: '2020' }];
  const r = DC.review(found, [
    { rule: 'jumps', key: 'a', periods: ['2019-2020', '2010-2011'] },   // the second period has no flag
    { rule: 'adds_up', key: 'b', periods: 'all' },
    { rule: 'adds_up', key: 'c', periods: 'all' },                    // no flag at all
  ]);
  assert.deepStrictEqual(r.unexplained.map(f => f.period), ['2020-2021']);
  assert.deepStrictEqual(r.explained.length, 2);
  assert.deepStrictEqual(r.stale, ['jumps a 2010-2011: no flag in this period', 'adds_up c: no flag left to explain']);
});

test('the page writes years as runs and changes as arrows, and a rule passes when no dataset is flagged', () => {
  assert.strictEqual(VIEW.periodsText(['1999', '1997', '1998', '2001', '2018-2019']), '1997–1999, 2001, 2018 → 2019');
  assert.strictEqual(VIEW.periodsText([]), '');
  assert.deepStrictEqual(VIEW.result({ datasets: 0 }), { passed: true });
  assert.deepStrictEqual(VIEW.result({ datasets: 3, explained: 2, to_fix: 1, new: 0 }), { passed: false, explained: 2, to_fix: 1, new: 0 });
});

test('the fixes the checks led to stay fixed', () => {
  const { E } = DC.load();
  assert.strictEqual(E.V.traffic_max_aadt.type, 'level', 'the busiest road is a highest value: never added up across places');
  for (const k of ['gross_rent_change_pct', 'uber_listed']) assert.ok(E.V[k].noIsland, `${k} has no Puerto Rico value: no index or difference from it`);
  const s = E.V.en_sales_gwh, y = s.years[2022], pr = E.geo.pr;
  assert.ok(Math.abs(y[pr] - y.slice(0, pr).reduce((a, v) => a + (v || 0), 0)) < 0.2, 'Puerto Rico’s electricity sales add up the municipios (LUMA’s January 2022 total line is wrong)');
});

test('the public list of corrections: dated, in both languages, with the change that fixed it, oldest first', () => {
  const doc = DC.current();
  assert.ok(Array.isArray(doc.corrections) && doc.corrections.length >= 1, 'data_checks.json carries the corrections');
  assert.deepStrictEqual(DC.lintCorrections(doc.corrections), []);
  const c = { date: '2026-12-04', label: { en: 'a', es: 'a' }, was: { en: 'b', es: 'b' }, now: { en: 'c', es: 'c' }, found: { en: 'd', es: 'd' }, change: 'https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/pull/77' };
  assert.deepStrictEqual(DC.lintCorrections([c]), []);
  assert.ok(DC.lintCorrections([{ ...c, now: { en: 'c' } }]).some(p => /"now" in English and Spanish/.test(p)));
  assert.ok(DC.lintCorrections([{ ...c, change: 'https://example.org/77' }]).some(p => /change/.test(p)));
  assert.ok(DC.lintCorrections([c, { ...c, date: '2026-12-01' }]).some(p => /oldest first/.test(p)));
});
