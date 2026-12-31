// Tests for the brief of two regions or districts (site/js/profile_brief.js; docs/regions.md). Run: node --test tests/profile_brief.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..'), read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8'), data = (f) => JSON.parse(read('site/data/' + f));
const core = (n) => require(path.join(ROOT, 'site', 'js', 'core', n + '.js'));
globalThis.fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
globalThis.Core = Object.fromEntries(['text', 'normalize', 'engine', 'adapters', 'datasets', 'mapby'].map(n => [n, core(n)]));
const AGG = require(path.join(ROOT, 'site', 'js', 'profile_region.js')).agg, C = require(path.join(ROOT, 'site', 'js', 'profile_compare.js')), B = require(path.join(ROOT, 'site', 'js', 'profile_brief.js'));

const X = Core.engine.create(), muni = data('municipalities.json'), docs = {};
const LEFT_OUT = JSON.parse(read('site/js/profile.js').match(/const LEFT_OUT = (\[[^\]]*\]);/)[1].replace(/'/g, '"'));
for (const f of Core.datasets.FILES) if (!LEFT_OUT.includes(f.name)) docs[f.name] = data(f.file);   // the files the profile fetches
Core.datasets.apply(X, docs, muni, +data('meta.json').generated_at.slice(0, 4));
const PLACES = [...data('geo/regions.json').regions, ...data('geo/districts.json').districts], place = (id) => PLACES.find(r => r.id === id);
const field = (i, f) => { const m = muni[X.geo.names[i]]; return m && m[f] != null ? m[f] : null; };
const popOf = (y) => ({ pop: X.calc({ key: 'population', norm: 'value' }, X.resolve('population', y).y), field });
function made(a, b, year = null) {
  const A = C.place(X, place(a)), P = C.place(X, place(b)), o = { agg: AGG, popOf, field, year, shared: C.shared(A, P) };
  return X.list().map(v => C.row(X, v, A, P, o)).filter(Boolean);
}

test('every key figure is a dataset of the profile, named once', () => {
  assert.strictEqual(new Set(B.KEYS).size, B.KEYS.length);
  for (const k of B.KEYS) assert.ok(X.V[k], k + ': not a dataset of the profile; replace it in KEYS');
});

test('the brief shows rows of the comparison as they are, in the order of KEYS, and accounts for every key figure', () => {
  for (const [a, b, y] of [['ersv', 'reg-capital', null], ['sd-1', 'reg-sol-sur', null], ['rd-5', 'rd-6', 2020]]) {
    const all = made(a, b, y), { rows, gaps } = B.pick(X, all);
    assert.ok(rows.length > 0); assert.ok(rows.every(r => all.includes(r) && !r.off));
    assert.deepStrictEqual(rows.map(r => r.v.key), B.KEYS.filter(k => rows.some(r => r.v.key === k)));
    for (const k of B.KEYS) {
      const r = rows.find(q => q.v.key === k), g = gaps.filter(q => q.v.key === k);
      if (!r) assert.ok(g.length === 1 && ['both', 'year'].includes(g[0].why), k); else assert.strictEqual(g.length, r.r.filter(x => !x).length, k);
      if (y != null && r) assert.strictEqual(r.y, y, k);
    }
  }
});

test('most key figures have a value for both places, in every pair of tourism regions', () => {
  const t = PLACES.filter(r => r.kind === 'tourism');
  for (let i = 1; i < t.length; i++) { const { rows } = B.pick(X, made(t[0].id, t[i].id)); assert.ok(rows.filter(r => r.d != null).length >= B.KEYS.length - 3, `${t[0].id} and ${t[i].id}`); }
});

test('a difference no larger than its margin is marked; one with no margin is not', () => {
  assert.strictEqual(B.unclear({ d: -0.4, m: 0.4 }), true); assert.strictEqual(B.unclear({ d: 0.5, m: 0.4 }), false);
  assert.strictEqual(B.unclear({ d: 0.1, m: null }), false); assert.strictEqual(B.unclear({ d: null, m: null }), false);
});

test('where they differ most: the brief shows the first rows of the list of the comparison, drawn by the same code, and names their sources', () => {
  const js = read('site/js/profile_brief.js'), rows = made('ersv', 'reg-capital').filter(r => !r.off); rows.forEach(r => { r.dom = String(r.v.group).split(' · ')[0]; });
  const few = C.top(X, rows, B.MOST); assert.strictEqual(few.length, B.MOST);
  assert.deepStrictEqual(few.map(t => t.r.v.key), C.top(X, rows).slice(0, B.MOST).map(t => t.r.v.key));
  assert.match(js, /ProfCompare\.topHtml\(X, most, names, ctx\.dname, 'pBriefTopH'\)/); assert.match(js, /id="pBriefSrc">\$\{sources\(used\)\}/);
});

test('the brief is loaded on first use, prints alone and has its Spanish', () => {
  const js = read('site/js/profile_brief.js'), css = read('site/css/profile.css');
  const page = JSON.parse(read('i18n_src/pages.json')).pages.profile, es = Object.assign({}, ...[...page.scopes, ...page.modules.regioncompare.scopes].filter(n => fs.existsSync(path.join(ROOT, 'i18n_src/es', n + '.json'))).map(n => JSON.parse(read(`i18n_src/es/${n}.json`))));
  assert.ok(!read('site/profile.html').includes('profile_brief.js')); assert.match(read('site/js/profile_compare.js'), /js\/profile_brief\.js\?v=\d+/);
  assert.match(css, /@media print \{[\s\S]*\.pf-briefing > :not\(#pBriefDoc\)[^{]*\{ display: none !important; \}/);
  for (const k of js.matchAll(/\bT\('((?:[^'\\]|\\.)+)'/g)) assert.ok(k[1].replace(/\\'/g, "'") in es, 'no Spanish for: ' + k[1]);
  assert.strictEqual(js.match(/js\/download\.js\?v=(\d+)/)[1], read('site/js/common.js').match(/js\/download\.js\?v=(\d+)/)[1], 'one version of js/download.js');
});
