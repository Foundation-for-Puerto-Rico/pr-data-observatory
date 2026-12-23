// The East in section 4 of the Visitor economy page: the East study (official) and the estimate by region are two sets of figures, and never one in place of the
// other (docs/visitor-economy.md, "The East has two sets of figures"). No figure of the model is written here: they change every month.
//   node --test tests/visitor_east.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site'), read = (f) => fs.readFileSync(path.join(SITE, f), 'utf8');
require(path.join(SITE, 'js', 'visitor_economy.js'));
require(path.join(SITE, 'js', 'visitor_regions.js'));
const G = globalThis.VisitorRegions;
const D = JSON.parse(read('data/visitor_economy.json')), R = JSON.parse(read('data/visitor_regions.json')), html = read('visitor-economy.html');
const S = 'visitor_spend_total', U = 'unique_visitors', N = 'total_unique_visitor_nights', YEARS = D.region.years.map(String);
const near = (a, b, m) => assert.ok(Math.abs(a - b) <= 10, `${m}: ${a} vs ${b}`);

test('the East study: its groups, day visitors among them, add to its totals', () => {
  for (const y of YEARS) for (const m of [S, U, N]) {
    const v = D.region.values[y][m];
    assert.ok(v.DAY > 0, `${y} ${m}: day visitors are counted`);   // in nights, one day each, which the model leaves out of the total
    near(Object.keys(v).filter(c => c !== 'TOTAL' && !(m === N && c === 'DAY')).reduce((s, c) => s + (v[c] || 0), 0), v.TOTAL, `${y} ${m}`);
  }
});

test('each side of the comparison is read from its own table', () => {
  for (const y of YEARS) {
    const two = G.twoSets(R, D, y), of = (k) => two.find(q => q.key === k), st = D.region.values[y], es = R.values['reg-mar'][y], all = D.annual.values[y][S].TOTAL;
    assert.strictEqual(of('spend').study, st[S].TOTAL); assert.strictEqual(of('spend').est, es[S].TOTAL);
    assert.notStrictEqual(of('spend').study, of('spend').est, 'two methods: equal totals would mean one table was copied over the other');
    assert.strictEqual(of('share').study, st[S].TOTAL / all); assert.strictEqual(of('share').est, es[S].TOTAL / all);
    assert.strictEqual(of('nights').study, st[N].TOTAL); assert.strictEqual(of('nights').est, es[N].TOTAL);
  }
});

test('the groups explain the whole difference in spending', () => {
  for (const y of YEARS) {
    const two = G.twoSets(R, D, y), t = two.find(q => q.key === 'spend'), groups = two.filter(q => D.region.categories.includes(q.key));
    assert.strictEqual(groups.length, D.region.categories.length - 1, 'every group but the total');
    near(groups.reduce((s, q) => s + q.study - (q.est || 0), 0), t.study - t.est, y);
  }
});

test('day visitors: only in the study, and overnight visitors are compared with overnight visitors', () => {
  for (const y of YEARS) {
    const two = G.twoSets(R, D, y), of = (k) => two.find(q => q.key === k), u = D.region.values[y][U];
    assert.strictEqual(of('DAY').est, null); assert.strictEqual(of('day').est, null);
    assert.ok(!('DAY' in R.values['reg-mar'][y][U]) && !('DAY' in D.annual.values[y][S]), 'neither the estimate nor the island has a line for them');
    assert.strictEqual(of('overnight').study + of('day').study, u.TOTAL);
    assert.strictEqual(of('overnight').est, R.values['reg-mar'][y][U].TOTAL);
    assert.ok(of('shareNight').study < of('share').study); assert.strictEqual(of('shareNight').est, of('share').est);
  }
});

test('a region or year the files do not have gives no comparison', () => {
  assert.strictEqual(G.twoSets(R, D, '1999'), null);
  assert.strictEqual(G.twoSets(R, D, YEARS[0], 'nowhere'), null);
});

test('jobs rest on the same island spending as the headline, and the page gives none for a region', () => {
  const y = String(D.annual.years.at(-1)), j = D.jobs.summary;
  assert.ok(Math.abs(j.spend.at(-1) / D.annual.values[y][S].TOTAL - 1) < 2e-6, 'spending behind the jobs');
  assert.ok(Math.abs(j.visitor.at(-1) - j.per_billion.at(-1) * j.spend.at(-1) / 1e9) <= 0.5 * j.spend.at(-1) / 1e9 + 1, 'jobs from visitor spending: spending times the published ratio, which is rounded');
  assert.ok(!/jobs/i.test(Object.keys(D.region).join()) && !/jobs/i.test(Object.keys(R).join()));
  assert.match(html, /It has no jobs figure for the East or for any other region/);
});

test('the page tells the two apart: the study is in view, and each set is named', () => {
  const at = (s) => { const i = html.indexOf(s); assert.ok(i > 0, s); return i; };
  assert.ok(at('The seven regions compared: estimates') < at('id="vrStat"') && at('id="vrOfficial"') < at('id="vrTiles"'), 'the way to the study comes before the tiles of the estimate');
  assert.match(html, /<div class="vr-east" id="east"><h3[^>]*>The East study: the official figures for the East<\/h3>/, 'a heading, never a closed fold');
  assert.ok(at('id="veRegTiles"') < at('id="vrTwo"') && at('id="vrTwo"') < at('id="veJobs"'));
  assert.match(html, /<a href="#east">/);
  for (const [f, words] of [['js/visitor_economy.js', ['Official figures', '{v} without day visitors']], ['js/visitor_regions.js', ['Estimate for comparing regions', 'East study (official)', 'Estimate by region']]])
    for (const w of words) assert.ok(read(f).includes(`T('${w}'`), w);
});

test('no figure of the East is typed into the page or its scripts', () => {
  for (const f of ['visitor-economy.html', 'js/visitor_economy.js', 'js/visitor_regions.js']) assert.doesNotMatch(read(f), /1[5-8]\.\d ?%|1,3\d\d\.\d ?M|12,[0-6]\d\d/, f);
});
