// Section 5 of the Health conditions page (site/js/health_causes.js), checked on the published file (deaths_cause.py; decision 114, step 3).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'health_deaths.js'));
require(path.join(__dirname, '..', 'site', 'js', 'health_causes.js'));
const { island, rows, CAUSES } = globalThis.HealthCauses, { projectGeo } = globalThis.HealthDeaths;
const read = (f) => fs.readFileSync(path.join(__dirname, '..', 'site', f), 'utf8');
const D = JSON.parse(read('data/deaths_cause_series.json'));
const page = read('health-conditions.html'), src = read('js/health_causes.js');

test('the script names every cause of the file, and no other', () => {
  const keys = D.vars.filter(v => !v.key.endsWith('_rate')).map(v => v.key.replace('deaths_', ''));
  assert.deepStrictEqual(CAUSES.map(c => c[0]), keys);
});

test('the island\'s causes: largest first, without all causes, with the figures of the file', () => {
  const I = island(D);
  assert.strictEqual(I.length, 7);
  for (let i = 1; i < I.length; i++) assert.ok(I[i - 1].deaths >= I[i].deaths);
  assert.ok(!I.some(r => r.key === 'all'));
  for (const r of I) assert.deepStrictEqual([r.deaths, r.rate, r.share], [D.notes.island[r.key].deaths, D.notes.island[r.key].rate, D.notes.island[r.key].share_pct]);
});

test('the municipios of a cause: 78 rows, in the order asked, a withheld figure last', () => {
  const R = rows(D, 'kidney', ['rate', -1]);
  assert.strictEqual(R.length, 78);
  const k = R.findIndex(r => r.rate == null);
  assert.ok(k > 0 && R.slice(k).every(r => r.rate == null), 'the municipios with no rate come after the others');
  for (let i = 1; i < k; i++) assert.ok(R[i - 1].rate >= R[i].rate);
  assert.strictEqual(rows(D, 'all', ['name', 1])[0].name, 'Adjuntas');
  for (const r of rows(D, 'diabetes', ['deaths', -1])) assert.ok(r.deaths == null || r.deaths >= D.notes.floor);
});

test('the shared projection gives one path for each municipio, inside the frame', () => {
  const P = projectGeo(JSON.parse(read('data/municipios.geojson')));
  assert.strictEqual(P.paths.length, 78);
  assert.ok(P.W === 900 && P.H > 200 && P.H < 500);
  for (const p of P.paths) { assert.ok(/^M[\d.]+,[\d.]+L/.test(p.d), p.id); assert.ok(D.geo.ids.includes(p.id), p.id); }
});

test('the page has the places the script fills and says how small numbers are treated', () => {
  for (const id of ['dcIsland', 'dcControls', 'dcRead', 'dcMap', 'dcLegend', 'dcTable', 'dcOpen']) {
    assert.ok(page.includes(`id="${id}"`), id);
    assert.ok(src.includes(`'#${id}'`), id);
  }
  const hp = read('js/health_page.js');
  assert.ok(/'health_causes\.js\?v=\d+'/.test(hp) && !page.includes('js/health_causes.js'), 'health_page.js adds it once the page is ready');
  assert.ok(hp.indexOf("'health_deaths.js") < hp.indexOf("'health_causes.js") && /s\.async = false/.test(hp), 'the helpers load first, in order');
  assert.ok(/no count under 10, and no rate that rests on fewer than 20 deaths/.test(page));
  assert.strictEqual(D.notes.floor, 10);
  assert.strictEqual(D.notes.rate_floor, 20);
});

test('on a phone the chart column is hidden whole: its heading and every cell carry the class the stylesheet hides, so no figure slides under another heading', () => {
  const css = read('css/health_conditions.css');
  assert.ok(/@media \(max-width: 560px\) \{ \.hc-barcell \{ display:none; \} \}/.test(css));
  for (const f of ['js/health_page.js', 'js/health_causes.js', 'js/health_cancer.js']) {
    const js = read(f);
    assert.ok(/<th scope="col" class="hc-barcell"><span class="sr-only">/.test(js), f + ': the heading of the chart column');
    assert.ok(!/<th scope="col"><span class="sr-only">\$\{esc\(T\('Chart'\)\)\}/.test(js), f + ': no chart heading without the class');
    assert.ok(!/<td><\/td>/.test(js), f + ': no bare empty cell in place of a chart');
  }
});

test('the maps answer a tap and can be read on a phone; "no rate" has its own color', () => {
  const css = read('css/health_conditions.css'), deaths = read('js/health_deaths.js');
  assert.strictEqual(typeof globalThis.HealthDeaths.tapTip, 'function');
  assert.ok(/tapTip\(\$\('#hdMap'\)\)/.test(deaths) && /HD\.tapTip\(\$\('#dcMap'\)\)/.test(src), 'both maps');
  assert.ok(/\.hd-map svg \{ width:620px; max-width:none; \}/.test(css) && /\.hd-map \{ overflow-x:auto; \}/.test(css));
  assert.ok(/\.hd-tip \{/.test(css) && /path\.sel/.test(css));
  assert.ok(!/\.hd-na \{ fill:var\(--ws-n-line2\)/.test(css), 'not the card\'s own line color');
});
