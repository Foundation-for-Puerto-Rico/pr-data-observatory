// The "out of 100" unit chart (site/js/core/units.js; decision 124, step 1) and the two pages that draw it first.
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const SITE = path.join(__dirname, '..', 'site');
const U = require(path.join(SITE, 'js', 'core', 'units.js'));
const read = (f) => fs.readFileSync(path.join(SITE, f), 'utf8');
const json = (f) => JSON.parse(read('data/' + f));

test('whole figures: each share rounded down, the figures left go to the largest remainders, a tie to the share given first', () => {
  assert.deepStrictEqual(U.count([18.1]), [18]);
  assert.deepStrictEqual(U.count([46.0]), [46]);
  assert.deepStrictEqual(U.count([6.2, 2.7]), [6, 3], 'June 2023: the rest is 91.1, the figure left goes to 2.7');
  assert.deepStrictEqual(U.count([3.4, 1.2]), [4, 1], 'June 2026: 3.4 and the rest 95.4 tie on .4 (as floats they differ by 1e-14); the share given first takes it, so the 4.6 below 100/20 Mbps are 5 houses');
  assert.deepStrictEqual(U.count([6.5]), [7], 'one share alone: half up, as a reader rounds');
  assert.deepStrictEqual(U.count([33.3, 33.3, 33.4]), [33, 33, 34], 'no rest: the parts alone make 100');
  assert.deepStrictEqual(U.count([0]), [0]);
  assert.deepStrictEqual(U.count([100]), [100]);
  assert.deepStrictEqual(U.count([null, 5]), [0, 5], 'a missing share counts as none');
});

test('on every published figure the parts and the rest add up to 100, each within one figure of its share', () => {
  const H = json('health_conditions.json');
  for (const i of H.indicators) {
    const k = H.years.indexOf(i.last);
    for (const v of [i.pr[k], i.us[k]]) {
      if (v == null) continue;
      const [n] = U.count([v]);
      assert.strictEqual(n, Math.round(v), `${i.key} ${v}: one share alone is ordinary rounding`);
    }
  }
  const S = json('broadband_series.json'), V = Object.fromEntries(S.vars.map(v => [v.key, v.years])), pr = S.geo.ids.length - 1;
  for (const y of S.years.map(String)) {
    const sh = [V.bb_unserved_pct[y][pr], V.bb_underserved_pct[y][pr]], c = U.count(sh), rest = 100 - c[0] - c[1];
    sh.forEach((v, j) => assert.ok(Math.abs(c[j] - v) < 1, `${y} part ${j}: ${c[j]} for ${v}`));
    assert.ok(Math.abs(rest - V.bb_served_pct[y][pr]) < 1, `${y} served: ${rest} for ${V.bb_served_pct[y][pr]}`);
  }
});

test('the grid: 100 figures, the parts first in order, the rest hollow, a name for screen readers, one id per chart', () => {
  const a = U.svg([3, 1], 'home', 'June 2026: 3 "unserved" & 1 <underserved>'), b = U.svg([18], 'person', 'x');
  assert.strictEqual((a.match(/<use /g) || []).length, 100);
  assert.strictEqual((a.match(/class="u-1"/g) || []).length, 3);
  assert.strictEqual((a.match(/class="u-2"/g) || []).length, 1);
  assert.strictEqual((a.match(/class="u-r"/g) || []).length, 96);
  assert.ok(a.indexOf('class="u-2"') > a.lastIndexOf('class="u-1"') && a.indexOf('class="u-r"') > a.lastIndexOf('class="u-2"'), 'filled in reading order');
  assert.ok(a.includes('role="img"') && a.includes('aria-label="June 2026: 3 &quot;unserved&quot; &amp; 1 &lt;underserved>"'));
  assert.ok(a.includes(`d="${U.GLYPH.home}"`) && b.includes(`d="${U.GLYPH.person}"`));
  const id = (s) => /<path id="([^"]+)"/.exec(s)[1];
  assert.notStrictEqual(id(a), id(b));
  assert.ok([...a.matchAll(/href="#([^"]+)"/g)].every(m => m[1] === id(a)), 'every figure uses its own chart\'s glyph');
  const xs = [...b.matchAll(/x="(\d+)" y="(\d+)"/g)].map(m => [+m[1], +m[2]]);
  assert.deepStrictEqual(xs.slice(0, 11), [[0, 0], [12, 0], [24, 0], [36, 0], [48, 0], [64, 0], [76, 0], [88, 0], [100, 0], [112, 0], [0, 12]], 'rows of ten, a gap after the fifth');
  assert.deepStrictEqual(xs[99], [112, 112]);
});

test('Health conditions and Broadband gaps load the helper before the page script, and every new sentence has its Spanish', () => {
  for (const [page, js, es] of [['health-conditions.html', 'js/health_page.js', 'health_conditions.json'], ['broadband.html', 'js/broadband_page.js', 'broadband.json']]) {
    const h = read(page), u = h.indexOf('src="js/core/units.js'), p = h.indexOf(`src="${js}`);
    assert.ok(u > 0 && u < p, `${page}: units.js before ${js}`);
    const src = read(js), ES = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', es), 'utf8'));
    const body = src.slice(src.indexOf(js.includes('health') ? 'function renderUnits' : 'function units'));
    const keys = [...body.slice(0, body.indexOf('\n  }\n')).matchAll(/'([^'<>;$`\n\\]+)'/g)].map(m => m[1]).filter(k => /^[A-Za-z{]/.test(k) && /[ {]/.test(k));   // the sentences: literals with a space or a placeholder
    assert.ok(keys.length >= 5, `${js}: the chart's sentences go through T()`);
    for (const k of keys) assert.ok(ES[k], `${es} has Spanish for "${k}"`);
  }
});
