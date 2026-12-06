// Section 6 of the Health conditions page (site/js/health_cancer.js), checked on the published file (cancer_types.py; decision 114, step 4).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'health_cancer.js'));
const { rows, axis } = globalThis.HealthCancer;
const read = (f) => fs.readFileSync(path.join(__dirname, '..', 'site', f), 'utf8');
const D = JSON.parse(read('data/cancer_types.json'));
const page = read('health-conditions.html'), src = read('js/health_cancer.js'), gen = read('../docs/analysis/health-conditions-2026-11/make_page.py');

test('everyone: all cancers first, then every type by Puerto Rico\'s rate, a type of one sex with that sex\'s figures', () => {
  const R = rows(D, 'incidence', 'all');
  assert.strictEqual(R.length, D.types.length);
  assert.strictEqual(R[0].key, 'all');
  for (let i = 2; i < R.length; i++) assert.ok((R[i - 1].rate ?? -1) >= (R[i].rate ?? -1));
  const p = R.find(r => r.key === 'prostate'), src0 = D.types.find(t => t.key === 'prostate').by.men.incidence;
  assert.deepStrictEqual([p.rate, p.us, p.count, p.only], [src0.pr.rate, src0.us.rate, src0.pr.count, 'men']);
});

test('men and women: only the types that have figures for that sex', () => {
  const men = rows(D, 'deaths', 'men').map(r => r.key), women = rows(D, 'deaths', 'women').map(r => r.key);
  assert.ok(men.includes('prostate') && !men.includes('breast') && !men.includes('cervix') && !men.includes('ovary') && !men.includes('uterus'));
  assert.ok(women.includes('breast') && women.includes('cervix') && !women.includes('prostate'));
  assert.ok(men.includes('lung') && women.includes('lung'));
  assert.strictEqual(men.length, D.types.length - 4);
  assert.strictEqual(women.length, D.types.length - 1);
});

test('the bar axis covers every type, Puerto Rico and the United States, and leaves all cancers out', () => {
  for (const kind of ['incidence', 'deaths']) for (const sex of ['all', 'men', 'women']) {
    const R = rows(D, kind, sex), top = axis(R);
    for (const r of R) if (r.key !== 'all') { assert.ok(r.rate == null || r.rate <= top, r.key); assert.ok(r.us == null || r.us <= top, r.key); }
    assert.ok(top < R[0].rate, 'all cancers would dwarf the types');
  }
});

test('every type and trend the file holds has its Spanish, and the page has the places the script fills', () => {
  for (const t of D.types) assert.ok(gen.includes(`("${t.name.replace(' (women)', '')}", "`), t.name);
  const trends = new Set(D.types.flatMap(t => Object.values(t.by).flatMap(c => [c.incidence.pr, c.deaths.pr].map(x => x && x.trend))).filter(Boolean));
  for (const k of trends) assert.ok(['rising', 'falling', 'stable'].includes(k), k);
  for (const id of ['caControls', 'caRead', 'caTable', 'caKey']) { assert.ok(page.includes(`id="${id}"`), id); assert.ok(src.includes(`'#${id}'`), id); }
  assert.ok(/'health_cancer\.js\?v=\d+'/.test(read('js/health_page.js')) && !page.includes('js/health_cancer.js'), 'health_page.js adds it once the page is ready');
  assert.ok(/the source gives none for a municipio/.test(page));
  assert.ok(/do not include Puerto Rico/.test(page));
});
