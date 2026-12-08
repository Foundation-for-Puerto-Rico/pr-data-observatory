// Tests for the facts from the source (tests/facts.js; decision 122, step 2). The first test is the check itself: every fact in
// dictionary_src/facts.json agrees with the published file it points at. Run: node --test tests/facts.test.js
const test = require('node:test');
const assert = require('node:assert');
const path = require('node:path');

const F = require(path.join(__dirname, 'facts.js'));
const DC = require(path.join(__dirname, 'data_checks.js'));
const doc = require(F.FACTS), facts = doc.facts;

test('every fact from the source agrees with the published file', () => {
  const { E } = DC.load();
  const bad = F.check(E, undefined, facts).filter(x => !x.ok).map(({ f, v }) => `${f.id}: source ${JSON.stringify(f.tol || f.value)}, published ${v} (${f.source.url})`);
  assert.deepStrictEqual(bad, [], 'decide whether the file or the fact is wrong (docs/data-management.md, "Facts from the source")');
});

test('each fact has a source with a link, the date it was read and both languages; at least two facts for each dataset', () => {
  assert.deepStrictEqual(F.lintDoc(doc), []);
  const per = {};
  for (const f of facts) { const k = f.at.series || `${f.at.file}:${f.at.field}`; per[k] = (per[k] || 0) + 1; }
  for (const [k, n] of Object.entries(per)) if (!k.startsWith('hurricanes.json:')) assert.ok(n >= 2, `${k}: ${n} fact; the audit asks for at least two, from different places or years`);
  assert.ok(new Set(facts.filter(f => f.at.file === 'hurricanes.json').map(f => f.at.find.id)).size >= 2, 'storm facts from at least two storms');
});

test('a finished topic has two facts or more for every series the map loads, or the reason no publisher states it (step 4)', () => {
  const { E } = DC.load(), cov = F.coverage(E, doc);
  assert.ok(Object.keys(doc.topics_done || {}).length >= 1, 'at least one topic is finished');
  for (const id of Object.keys(doc.topics_done)) assert.ok(cov.some(t => t.id === id), `topics_done: ${id} is not a topic of dictionary_src/domains.json`);
  for (const t of cov.filter(t => t.done)) assert.deepStrictEqual(t.missing, [], `${t.id}: series without two facts or a reason`);
  for (const k of (doc.no_figure || []).flatMap(x => x.series)) assert.ok(E.V[k], `no_figure: ${k} is not a series the map loads`);
  const topics = new Set(cov.map(t => t.id)), tp = F.topicOf(E), every = Object.keys(E.V).filter(k => !topics.has(tp.bySeries(k)));
  assert.deepStrictEqual(every, [], 'every series belongs to one topic');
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
  // a dataset published only by barrio: at.level reads the engine's series at that level, by the barrio's GEOID
  E.series = (layer, y, level) => layer.key === 'pop' && level === 'barrio' && y === 2020 ? { ids: ['7200100401', '7200113645'], values: [82.73, 85.89] } : null;
  assert.strictEqual(F.published({ series: 'pop', level: 'barrio', place: '7200113645', year: 2020 }, E), 85.89);
  assert.strictEqual(F.published({ series: 'pop', level: 'barrio', place: '7299999999', year: 2020 }, E), undefined);
  assert.strictEqual(F.published({ series: 'pop', level: 'barrio', place: '7200100401', year: 2019 }, E), undefined);
  assert.ok(F.lint([{ id: 'x', at: { series: 'pop', level: 'barrio', place: '7200100401', year: 2020 }, value: 1, source: { name: 'n', url: 'https://x' }, read: '2026-12-08', says: { en: 'a', es: 'b' } }]).some(m => /at.name/.test(m)), 'a barrio fact names its barrio');
  const files = { 'a.json': { columns: [{ year: 2025, stage: 'approved', total: 3 }, { year: 2025, stage: 'actual', total: 2 }] }, 'b.json': [{ id: 'X', w: { kt: 4 } }, { id: 'X', w: { kt: 5 } }] };
  assert.strictEqual(F.published({ file: 'a.json', list: 'columns', find: { year: 2025, stage: 'approved' }, field: 'total' }, E, undefined, files), 3);
  assert.strictEqual(F.published({ file: 'b.json', find: { id: 'X' }, field: 'w.kt' }, E, undefined, files), undefined, 'two items match: no value, never the first');
});

test('the facts on the page are the facts the check reads, with what was published', () => {
  const page = DC.current(), list = (DC.currentFacts() || {}).list || [];
  assert.ok(page.facts && page.facts.facts === facts.length && list.length === facts.length, 'data_checks.json counts every fact and data_facts.json lists it');
  assert.strictEqual(page.facts.agree, facts.length);
  assert.ok(!('list' in page.facts), 'the list of facts is in data_facts.json, read when it is opened');
  for (const x of list) { assert.ok(x.label.en && x.label.es && x.says.en && x.says.es, x.id); assert.ok(x.published !== null, x.id); assert.ok(x.topic, `${x.id}: no topic`); }
  assert.ok(page.facts.topics.length >= 10 && page.facts.topics.every(t => t.name.en && t.name.es && !('missing' in t)), 'the topics, named in both languages');
});
