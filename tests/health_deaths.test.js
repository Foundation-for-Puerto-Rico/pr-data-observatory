// Section 4 of the Health conditions page (site/js/health_deaths.js), checked on the published file (heart_stroke.py; decision 114, step 2).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'health_deaths.js'));
const { quintiles, classOf, pick, cutsOf, rows } = globalThis.HealthDeaths;
const read = (f) => fs.readFileSync(path.join(__dirname, '..', 'site', f), 'utf8');
const D = JSON.parse(read('data/heart_stroke_series.json'));
const page = read('health-conditions.html'), src = read('js/health_deaths.js'), css = read('css/health_conditions.css');

test('quintiles: four cuts, to one decimal, that leave out missing values', () => {
  assert.deepStrictEqual(quintiles([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]), [3, 5, 7, 9]);
  assert.deepStrictEqual(quintiles([10, null, 20, undefined, 30, NaN]), [14, 18, 22, 26]);
  assert.deepStrictEqual(quintiles([]), []);
  assert.deepStrictEqual(quintiles([5]), [5, 5, 5, 5]);
});

test('classOf: the lowest class is 0, the highest 4, a missing value has none', () => {
  const cuts = [3, 5, 7, 9];
  assert.deepStrictEqual([1, 3, 4.9, 5, 8.9, 9, 100].map(v => classOf(v, cuts)), [0, 1, 1, 2, 3, 4, 4]);
  assert.strictEqual(classOf(null, cuts), -1);
  assert.strictEqual(classOf(undefined, cuts), -1);
});

test('on the published file, the cuts of a series hold for every window and split the municipios into five classes', () => {
  const n = D.geo.ids.length - 1;
  assert.strictEqual(n, 78);
  for (const cause of ['hd', 'stroke']) for (const sex of ['', '_m', '_f']) {
    const v = pick(D, cause, sex), cuts = cutsOf(v, n);
    assert.ok(v, cause + sex);
    assert.strictEqual(cuts.length, 4);
    assert.ok(cuts[0] < cuts[1] && cuts[1] < cuts[2] && cuts[2] < cuts[3], v.key + ': the cuts rise');
    const all = Object.values(v.years).flatMap(a => a.slice(0, n)).filter(x => x != null), count = [0, 0, 0, 0, 0];
    all.forEach(x => count[classOf(x, cuts)]++);
    for (const c of count) assert.ok(c > all.length * 0.15 && c < all.length * 0.25, v.key + ': each class holds about a fifth (' + count + ')');
    assert.deepStrictEqual(cutsOf(v, n), cuts, 'the same cuts whatever the window shown');
  }
});

test('rows: the 78 municipios, without the island, in the order asked, with the change since the first window', () => {
  const v = pick(D, 'hd', ''), y = D.notes.latest, y0 = String(D.years[0]);
  const byRate = rows(D, v, y, y0, ['v', -1]);
  assert.strictEqual(byRate.length, 78);
  assert.ok(!byRate.some(r => r.id === '72'));
  for (let i = 1; i < byRate.length; i++) assert.ok(byRate[i - 1].v >= byRate[i].v);
  const byName = rows(D, v, y, y0, ['name', 1]);
  assert.strictEqual(byName[0].name, 'Adjuntas');
  const r = byName.find(x => x.name === 'Ponce'), i = D.geo.names.indexOf('Ponce');
  assert.strictEqual(r.v, v.years[y][i]);
  assert.strictEqual(r.change, Math.round((v.years[y][i] - v.years[y0][i]) * 10) / 10);
});

test('the page has the places the script fills, a class for each color, and the script and data it needs', () => {
  for (const id of ['hdControls', 'hdRead', 'hdMap', 'hdLegend', 'hdTable', 'hdOpen']) {
    assert.ok(page.includes(`id="${id}"`), id);
    assert.ok(src.includes(`'#${id}'`), id);
  }
  for (let k = 0; k < 5; k++) assert.ok(css.includes('.hd-c' + k + ' '), 'class ' + k);
  assert.ok(/'health_deaths\.js\?v=\d+'/.test(read('js/health_page.js')) && !page.includes('js/health_deaths.js'), 'health_page.js adds it once the page is ready, not the page itself');
  assert.ok(/href="#deaths"/.test(page) && /id="deaths"/.test(page));
  assert.ok(/spatially smoothed by CDC/.test(page), 'the page says the municipio rates are smoothed');
  assert.ok(/underlying cause of death/.test(page), 'and what is counted');
});

test('the windows are named by their three years, and none ends in 2022', () => {
  assert.deepStrictEqual(Object.keys(D.notes.windows), D.years.map(String));
  for (const y of D.years) assert.strictEqual(D.notes.windows[y], (y - 2) + '-' + y);
  assert.ok(!D.years.includes(2022));
});
