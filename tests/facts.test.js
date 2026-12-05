// Tests for the facts from the source (tests/facts.js; decision 122, step 2). The first test is the check itself: every fact in
// dictionary_src/facts.json agrees with the published file it points at. Run: node --test tests/facts.test.js
const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');

const F = require(path.join(__dirname, 'facts.js'));
const DC = require(path.join(__dirname, 'data_checks.js'));
const facts = require(F.FACTS).facts;

test('every fact from the source agrees with the published file', () => {
  const { E } = DC.load();
  const bad = F.check(E, undefined, facts).filter(x => !x.ok).map(({ f, v }) => `${f.id}: source ${JSON.stringify(f.tol || f.value)}, published ${v} (${f.source.url})`);
  assert.deepStrictEqual(bad, [], 'decide whether the file or the fact is wrong (docs/data-management.md, "Facts from the source")');
});

test('each fact has a source with a link, the date it was read and both languages; at least two facts for each dataset', () => {
  assert.deepStrictEqual(F.lint(facts), []);
  const per = {};
  for (const f of facts) { const k = f.at.series || `${f.at.file}:${f.at.field}`; per[k] = (per[k] || 0) + 1; }
  for (const [k, n] of Object.entries(per)) if (!k.startsWith('hurricanes.json:')) assert.ok(n >= 2, `${k}: ${n} fact; the audit asks for at least two, from different places or years`);
  assert.ok(new Set(facts.filter(f => f.at.file === 'hurricanes.json').map(f => f.at.find.id)).size >= 2, 'storm facts from at least two storms');
});

test('agreement: exact by default, a difference, a share or a range', () => {
  assert.ok(F.agrees({ value: 10 }, 10));
  assert.ok(!F.agrees({ value: 10 }, 10.5));
  assert.ok(F.agrees({ value: 10, tol: { abs: 1 } }, 10.5));
  assert.ok(F.agrees({ value: 1000, tol: { rel: 0.001 } }, 1000.9));
  assert.ok(!F.agrees({ value: 1000, tol: { rel: 0.001 } }, 1002));
  assert.ok(F.agrees({ tol: { min: 1, max: 93 } }, 49));
  assert.ok(!F.agrees({ tol: { min: 1, max: 93 } }, 0), 'a storm that did not cross land is not at 0 km');
  assert.ok(!F.agrees({ value: 0 }, undefined), 'nothing published where the fact points is a disagreement');
  assert.ok(!F.agrees({ value: 0 }, null));
});

test('a fact points at one place: a series by place and year, or one item of a file', () => {
  const E = { V: { pop: { years: { 2020: [5, 7, 12] } } }, geo: { pr: 2, ids: ['72001', '72003'] } };
  assert.strictEqual(F.published({ series: 'pop', place: '72003', year: 2020 }, E), 7);
  assert.strictEqual(F.published({ series: 'pop', place: '72', year: 2020 }, E), 12);
  assert.strictEqual(F.published({ series: 'pop', place: '72999', year: 2020 }, E), undefined);
  assert.strictEqual(F.published({ series: 'pop', place: '72001', year: 2019 }, E), undefined);
  const files = { 'a.json': { columns: [{ year: 2025, stage: 'approved', total: 3 }, { year: 2025, stage: 'actual', total: 2 }] }, 'b.json': [{ id: 'X', w: { kt: 4 } }, { id: 'X', w: { kt: 5 } }] };
  assert.strictEqual(F.published({ file: 'a.json', list: 'columns', find: { year: 2025, stage: 'approved' }, field: 'total' }, E, undefined, files), 3);
  assert.strictEqual(F.published({ file: 'b.json', find: { id: 'X' }, field: 'w.kt' }, E, undefined, files), undefined, 'two items match: no value, never the first');
});

test('the facts on the page are the facts the check reads, with what was published', () => {
  const doc = DC.current();
  assert.ok(doc.facts && doc.facts.facts === facts.length, 'data_checks.json lists every fact');
  assert.strictEqual(doc.facts.agree, facts.length);
  for (const x of doc.facts.list) { assert.ok(x.label.en && x.label.es && x.says.en && x.says.es, x.id); assert.ok(x.published !== null, x.id); }
});
