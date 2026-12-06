// Scatters with the four corners named in words (decision 124, step 2; docs/visual-inspiration.md, "Do two things go together?"):
// Public money (in order from lowest to highest), Urban heat, Route analysis (drawn by its make_page.py) and Opportunity Zones (the two areas named).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..'), SITE = path.join(ROOT, 'site');
const read = (f) => fs.readFileSync(path.join(SITE, f), 'utf8');
const es = (f) => JSON.parse(fs.readFileSync(path.join(ROOT, 'i18n_src', 'es', f), 'utf8'));
const median = (a) => { const s = a.slice().sort((p, q) => p - q), h = s.length >> 1; return s.length % 2 ? s[h] : (s[h - 1] + s[h]) / 2; };

test('Public money: places in order, equal values sharing the middle of their places; no log scale is left', () => {
  require(path.join(SITE, 'js', 'public_money.js'));
  const { rank } = globalThis.PublicMoney;
  assert.deepStrictEqual(rank([5, 1, 5, 3]), [2.5, 0, 2.5, 1]);
  assert.deepStrictEqual(rank([0, 0, 0]), [1, 1, 1], 'all equal: one shared place, the middle');
  assert.deepStrictEqual(rank([9, 2, 7]), [2, 0, 1]);
  const src = read('js/public_money.js');
  assert.ok(!/Math\.log10/.test(src), 'the money axis is no longer a log scale');
  const ES = es('public_money.json');
  for (const k of ['More money, less need: {n}', 'More money, more need: {n}', 'Less money, less need: {n}', 'Less money, more need: {n}', 'in order from lowest to highest']) {
    assert.ok(src.includes(`'${k}'`), `public_money.js draws "${k}"`);
    assert.ok(ES[k] && ES[k].includes('{n}') === k.includes('{n}'), `Spanish for "${k}"`);
  }
});

test('Urban heat: every measure has the words of a higher and a lower value, each with its Spanish, and the page has a key for the dots', () => {
  const src = read('js/urban_heat.js'), ES = es('urban_heat.json');
  const rows = [...src.matchAll(/\['(\w+)', '([^']+)', '(\w)', (\d), '([^']+)', '([^']+)'\]/g)];
  assert.strictEqual(rows.length, 8, '3 land measures and 5 people measures');
  for (const m of rows) for (const w of [m[5], m[6]]) assert.ok(ES[w], `Spanish for "${w}"`);
  const html = read('urban-heat.html');
  assert.ok(/class="pm-legend uh-key"/.test(html) && (html.match(/class="uh-k /g) || []).length === 3, 'a key of the three kinds of dot');
  assert.ok(/css\/public_money\.css\?v=([3-9]|\d\d)/.test(html), 'the page loads the stylesheet with the corners\' style');
});

test('Route analysis: one dot per pair of values, every route once, the dot\'s area as many times larger, and corners that count all the routes', () => {
  const R = JSON.parse(read('data/route_compare.json')).routes, html = read('route-analysis.html');
  const svg = html.slice(html.indexOf('<div id="rcScatter">'), html.indexOf('</svg>', html.indexOf('<div id="rcScatter">')));
  const dots = [...svg.matchAll(/<circle [^>]*r="([\d.]+)"[^>]*data-id="([^"]+)"/g)].map(m => ({ r: +m[1], ids: m[2].replace(/&amp;/g, '&').split(';') }));
  const ids = dots.flatMap(d => d.ids).sort(), want = R.map(r => r.operator + '|' + r.route).sort();
  assert.deepStrictEqual(ids, want, 'every route in exactly one dot');
  assert.strictEqual(dots.length, new Set(R.map(r => r.weekday_trips + '|' + r.busy_junctions)).size, 'one dot per pair of values');
  for (const d of dots) assert.ok(Math.abs(d.r - 5 * Math.sqrt(d.ids.length)) < 0.06, `radius ${d.r} for ${d.ids.length} routes`);
  const counts = [...svg.matchAll(/class="corner">[^<]*: (\d+)</g)].map(m => +m[1]);
  assert.strictEqual(counts.length, 4);
  assert.strictEqual(counts.reduce((a, b) => a + b, 0), R.length, 'the corners count every route once');
  const mt = median(R.map(r => r.weekday_trips)), mj = median(R.map(r => r.busy_junctions));
  const q = [[0, 0], [0, 0]]; R.forEach(r => { q[r.busy_junctions > mj ? 1 : 0][r.weekday_trips > mt ? 1 : 0]++; });
  assert.deepStrictEqual(counts, [q[1][0], q[1][1], q[0][0], q[0][1]], 'in the order: fewer trips and more intersections, both more, both fewer, more trips and fewer intersections');
  const ES = es('routes.json');
  for (const m of svg.matchAll(/class="(?:corner|axis)">([^<]+)</g)) assert.ok(ES[m[1].replace(/&amp;/g, '&')], `Spanish for "${m[1]}"`);
  assert.ok(read('js/route_analysis.js').includes("#rcScatter circle"), 'route_analysis.js adds the hover text');
});

test('Opportunity Zones: the scatter names the eligible area and the rest in words the page already translates', () => {
  const src = read('js/oz_page.js'), ES = es('oppzones.json');
  assert.ok(src.includes('class="corner e">${escH(T(\'Eligible by the law\\\'s test\'))}'), 'the eligible area named');
  assert.ok(src.includes('class="corner">${escH(T(\'Not eligible\'))}'), 'the rest named');
  assert.ok(ES["Eligible by the law's test"] && ES['Not eligible']);
  assert.ok(/\.oz-sc \.corner\.e \{[^}]*fill:#5c4a14/.test(read('css/oz.css')), 'a dark name on the light eligible area, in both themes');
});

test('the corners\' names stay readable over the dots and never take a click', () => {
  for (const [f, sel] of [['css/public_money.css', '.pm-chart .corner'], ['css/route_analysis.css', '.ra-chart .corner'], ['css/oz.css', '.oz-sc .corner']]) {
    const rule = read(f).split('\n').find(l => l.startsWith(sel + ' {'));
    assert.ok(rule && /paint-order:stroke/.test(rule) && /pointer-events:none/.test(rule), `${f}: ${sel}`);
  }
  const dark = read('css/route_analysis.css').split('\n').find(l => l.startsWith('html[data-theme=dark] .ra-chart {'));
  assert.ok(dark && /--surface:var\(--color-surface\)/.test(dark) && /--muted:var\(/.test(dark), 'on the dark background the route charts\' halos and words follow the theme');
});
