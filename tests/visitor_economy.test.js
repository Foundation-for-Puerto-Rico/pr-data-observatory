// The Visitor economy page (visitor-economy.html, js/visitor_economy.js): its arithmetic, and that the page and the data agree.
//   node --test tests/visitor_economy.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const SITE = path.join(__dirname, '..', 'site');
require(path.join(SITE, 'js', 'visitor_economy.js'));
require(path.join(SITE, 'js', 'visitor_places.js'));
require(path.join(SITE, 'js', 'visitor_regions.js'));
const V = globalThis.VisitorEconomy, P = globalThis.VisitorPlaces, G = globalThis.VisitorRegions;
const D = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'visitor_economy.json'), 'utf8'));
const html = fs.readFileSync(path.join(SITE, 'visitor-economy.html'), 'utf8');

test('compact figures', () => {
  assert.strictEqual(V.compact(7816819723, true), '$7.82 B');
  assert.strictEqual(V.compact(410543631, true), '$411 M');
  assert.strictEqual(V.compact(5655095), '5.66 M');
  assert.strictEqual(V.compact(27951231), '28.0 M');
  assert.strictEqual(V.compact(312292), '312 K');
  assert.strictEqual(V.compact(499.17, true), '$499.17');
  assert.strictEqual(V.compact(null), '—');
  globalThis.I18N = { lang: 'es' };   // in Spanish, "B" would be read as "billones" (a million millions)
  try {
    assert.strictEqual(V.compact(7816819723, true), '$7,817 millones');
    assert.strictEqual(V.compact(69200000, true), '$69.2 millones');
    assert.strictEqual(V.compact(312292, true), '$312 mil');
    assert.strictEqual(V.compact(5655095), '5.66 M', 'counts keep M: "5.66 M visitantes"');
  } finally { delete globalThis.I18N; }
});

test('change, shares and the projection', () => {
  assert.ok(Math.abs(V.change(100, 103) - 0.03) < 1e-12);
  assert.strictEqual(V.change(0, 5), null);
  assert.strictEqual(V.change(null, 5), null);
  assert.strictEqual(V.signed(0.032), '+3.2%');
  assert.strictEqual(V.signed(-0.015), '−1.5%');
  const p = V.project(2026, 100, 0.1, 2028);
  assert.deepStrictEqual(p.map(r => r[0]), [2027, 2028]);
  assert.ok(Math.abs(p[1][1] - 121) < 1e-9);
  const cube = { categories: ['A', 'B', 'CRUISE', 'TOTAL'], values: { 2026: { m: { A: 60, B: 20, CRUISE: 20, TOTAL: 80 }, visitor_spend_total: { A: 900, CRUISE: 100, TOTAL: 1000 }, total_unique_visitor_nights: { TOTAL: 9 } } } };
  assert.deepStrictEqual(V.shares(cube, '2026', 'm').map(r => [r[0], r[2]]), [['A', 0.6], ['B', 0.2], ['CRUISE', 0.2]], 'shares are of the groups shown, which add to 1');
  assert.deepStrictEqual(V.shares(cube, '2026', 'm', { CRUISE: 1 }).map(r => [r[0], r[2]]), [['A', 0.75], ['B', 0.25]]);
  assert.strictEqual(V.daily(cube, '2026'), 100, 'spending without cruise passengers, over visitor nights');
  assert.deepStrictEqual(V.niceTop(6.6e6), { top: 8e6, step: 2e6 });
  assert.deepStrictEqual(V.axis(13.4e6), { top: 14e6, step: 2e6 }, 'the scales of the report: 0M to 14M');
  assert.deepStrictEqual(V.axis(11.45e9), { top: 12e9, step: 2e9 }, 'and $0B to $12B');
  const c = V.curve([[0, 0], [10, 10], [20, 5], [30, 5]]);
  assert.strictEqual(c.length, 3, 'one piece for each pair of neighbours');
  assert.strictEqual(c[1].m, 'M10.0,10.0');
  assert.match(c[1].c, /^C13\.3,10\.0 16\.7,5\.0 20\.0,5\.0$/, 'flat at a peak and into a flat stretch: the line never overshoots a point');
});

test('section 1 is the chart of the report of the model, word for word', () => {
  // Report "1. VE Output", page "Visitors & Spend Trend" (vep-fabric-model). The words were reviewed there: change them here only when the report changes.
  const words = ['PR Visitor Economy - Overnight Visitor Arrivals & Spend',
    'Non-Resident Overnight Visitors & Non-Resident Visitor Spending from 2014-2025 with Projections through 2030',
    'Dashed line and light bars are projections. 2024 and 2025 are from the VEP lodging model. 2026 combines actual demand months with projected months and the observed 2026 spend prices. From 2027 the projection grows the 2026 value by the growth rates selected above (visitors and spend). 2014 to 2023 are from the Excel model (spend from Tourism Economics).'];
  for (const w of words) assert.ok(html.includes('>' + w.replace(/&/g, '&amp;') + '<'), w);
  const js = fs.readFileSync(path.join(SITE, 'js', 'visitor_economy.js'), 'utf8');
  // the report's one chart with two axes is drawn as two charts over the same years (Francis, 23 Dec 2026): the series keep the report's names,
  // and the shared charts name the projection in their own key
  for (const w of ['Overnight Visitor Arrivals (Millions)', 'Non-Resident Visitor Spend ($Billions)', 'Non-Resident Overnight Visitors', 'Non-Resident Visitor Spending', 'Visitor spend growth a year, {a} to {b}', 'Overnight visitor growth a year, {a} to {b}'])
    assert.ok(js.includes(`T('${w}'`), w);
  assert.ok(html.indexOf('id="veGs"') < html.indexOf('id="veGv"'), 'spend growth first, as in the report');
  assert.ok(html.indexOf('id="veGv"') < html.indexOf('class="ve-foot"'), 'the note says "the growth rates selected above"');
});

test('no figure of the model is compared with the year before, and the page says how to cite it', () => {
  // In 2026 the model began to use observed hotel prices, so a change from 2025 can look like a fall in spending that did not happen (docs/visitor-economy.md).
  for (const f of ['visitor_economy.js', 'visitor_regions.js']) {
    const js = fs.readFileSync(path.join(SITE, 'js', f), 'utf8');
    assert.doesNotMatch(js, /signed\((?!v, d = 1\))|\bchange\(|from \{y\}|\+y - 1/, f + ' shows no change between years');
  }
  assert.match(fs.readFileSync(path.join(SITE, 'js', 'visitor_economy.js'), 'utf8'), /https:\/\/observatory\.foundationpr\.org\/visitor-economy\.html/);
  for (const id of ['veCite', 'vrCite', 'veRegCite']) assert.match(html, new RegExp(`id="${id}"`), id + ': the island, the region selected and the East study each have a citation');
  assert.match(D.read, /^\d{4}-\d{2}-\d{2}$/, 'the citation gives the day the model was read');
  assert.ok(html.includes('https://observatory.foundationpr.org/visitor-economy.html'), 'the Sources note gives the public address');
});

test('the data file: lodging types add to the total, and every group and figure has a name', () => {
  const known = new Set(V.METRIC.flatMap(g => g[1].map(m => m[0])));
  for (const cube of [D.annual, D.region]) {
    for (const y of cube.years) {
      const s = cube.values[y].visitor_spend_total, parts = Object.keys(s).filter(k => k !== 'TOTAL').reduce((a, k) => a + s[k], 0);
      assert.ok(Math.abs(parts - s.TOTAL) <= 0.005 * s.TOTAL, `${y}: ${parts} vs ${s.TOTAL}`);
      const sh = V.shares(cube, String(y), 'visitor_spend_total').reduce((a, r) => a + r[2], 0);
      assert.ok(Math.abs(sh - 1) < 1e-9);
      for (const m of Object.keys(cube.values[y])) assert.ok(known.has(m), m);
    }
    for (const c of cube.categories) assert.ok(V.CAT[c], c);
  }
  assert.ok(D.trend.growth_visitors.length && D.trend.growth_spend.length);
  assert.strictEqual(D.trend.base[0], D.annual.years[D.annual.years.length - 1], 'the projection starts at the latest year of the model');
});

test('air arrivals: one airport, all airports, and twelve months', () => {
  const A = { months: Array.from({ length: 14 }, (_, i) => 'm' + i), airports: ['SJU', 'VQS'],
    arrivals: { SJU: { MCO: [[0, 10], [13, 30]], OTHER: [[13, 5]] }, VQS: { PR: [[13, 7]], STX: [[13, 2]] } }, seats: { SJU: new Array(14).fill(1), VQS: new Array(14).fill(1) } };
  assert.deepStrictEqual(P.arrivals(A, 'SJU').total[13], 35);
  assert.deepStrictEqual(Object.keys(P.arrivals(A, 'VQS').by), ['PR', 'STX']);
  const all = P.arrivals(A, 'ALL');
  assert.strictEqual(all.total[13], 37, 'flights within Puerto Rico are not arrivals to the island');
  assert.ok(!('PR' in all.by));
  assert.strictEqual(P.year12([1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 5], 12), 16);
  assert.strictEqual(P.year12([1, 2, 3], 2), null);
  const air = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'visitor_air.json'), 'utf8'));
  for (const a of air.airports) assert.ok(P.AIRPORT[a], a);
  for (const o of new Set(air.airports.flatMap(a => Object.keys(air.arrivals[a])))) assert.ok(o === 'OTHER' || o === 'PR' || P.CITY[o], 'no name for the origin ' + o);
  const n = air.months.length - 1, t = P.arrivals(air, 'ALL').total;
  assert.ok(P.year12(t, n) > 3e6, 'more than three million passengers land in a year');
});

test('places to stay by municipio', () => {
  const L = { endorsed: [{ n: 'a', g: '1', m: 'Uno', rooms: 10 }, { n: 'b', g: '1', m: 'Uno', rooms: 5 }, { n: 'c', g: '2', m: 'Dos', rooms: 40 }], non_endorsed: [{ n: 'd', g: '1', m: 'Uno' }, { n: 'e', g: '3', m: 'Tres' }, { n: 'f', g: null, m: '' }] };
  assert.deepStrictEqual(P.byMunicipio(L), [{ g: '2', m: 'Dos', e: 1, rooms: 40, n: 0 }, { g: '1', m: 'Uno', e: 2, rooms: 15, n: 1 }, { g: '3', m: 'Tres', e: 0, rooms: 0, n: 1 }]);
  const lod = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'visitor_lodging.json'), 'utf8'));
  const M = P.byMunicipio(lod);
  assert.strictEqual(M.reduce((s, r) => s + r.rooms, 0), lod.endorsed.reduce((s, r) => s + r.rooms, 0));
  assert.strictEqual(M.reduce((s, r) => s + r.n, 0), lod.non_endorsed.filter(r => r.g).length);
  assert.ok(M.every(r => /^72\d{3}$/.test(r.g)));
});

test('daily spending by category adds to its total', () => {
  const sp = D.spend, k = sp.years.length - 1;
  assert.ok(Math.abs(sp.categories.reduce((s, c) => s + c.daily[k], 0) - sp.total[k]) < 0.01 * sp.total[k]);
  assert.ok(Math.abs(sp.total[k] - V.daily(D.annual, String(sp.years[k]))) < 1, 'the same figure as the headline tile');
});

test('regions: statistics, order, shades and the island they add up to', () => {
  const mk = (sp, cruise, vis, n) => ({ 2026: { visitor_spend_total: { HOTEL_END: sp - cruise, CRUISE: cruise, TOTAL: sp }, unique_visitors: { TOTAL: vis }, total_unique_visitor_nights: { TOTAL: n } } });
  const R = { categories: ['HOTEL_END', 'CRUISE', 'TOTAL'], kind: { 2026: 'projected' }, regions: [{ id: 'a' }, { id: 'b' }, { id: 'c' }], values: { a: mk(700, 100, 60, 300), b: mk(200, 0, 30, 100), c: mk(100, 0, 10, 100) } };
  assert.strictEqual(G.stat(R, 'a', '2026', 'spend'), 700);
  assert.strictEqual(G.stat(R, 'a', '2026', 'stay'), 5, 'visitor nights over visitors');
  assert.strictEqual(G.stat(R, 'a', '2026', 'day'), 2, 'spending without cruise passengers, over visitor nights');
  assert.strictEqual(G.stat(R, 'a', '2025', 'spend'), null);
  assert.strictEqual(G.island(R, '2026', 'spend'), 1000);
  assert.strictEqual(G.island(R, '2026', 'stay'), 5, 'the ratio of the sums, not the average of the regions');
  assert.strictEqual(G.island(R, '2026', 'day'), 900 / 500);
  const rk = G.ranked(R, '2026', 'spend');
  assert.deepStrictEqual(rk.map(r => [r.id, r.share, r.cls]), [['a', 0.7, 5], ['b', 0.2, 1], ['c', 0.1, 0]], 'an amount: shares of the island, and a scale that starts at zero');
  const rs = G.ranked(R, '2026', 'stay');
  assert.deepStrictEqual(rs.map(r => [r.id, r.share, r.cls]), [['c', null, 5], ['a', null, 1], ['b', null, 0]], 'a ratio: no share, and a scale from the lowest region');
  assert.deepStrictEqual(G.parts(R, 'a', '2026'), [['HOTEL_END', 600 / 900, 600], ['CRUISE', 1, 100]]);
});

test('the regional file: seven regions that add up to Puerto Rico, each with what its estimate rests on', () => {
  const R = JSON.parse(fs.readFileSync(path.join(SITE, 'data', 'visitor_regions.json'), 'utf8'));
  assert.strictEqual(R.regions.length, 7);
  for (const y of R.years) {
    for (const [key, metric] of [['spend', 'visitor_spend_total'], ['visitors', 'unique_visitors'], ['nights', 'total_unique_visitor_nights']])
      assert.ok(Math.abs(G.island(R, String(y), key) - D.annual.values[y][metric].TOTAL) <= 10, `${y} ${key}: the regions add up to the island`);
    assert.ok(Math.abs(G.island(R, String(y), 'day') - V.daily(D.annual, String(y))) < 0.01, 'the same spending per day as the headline tile');
    assert.strictEqual(G.ranked(R, String(y), 'spend').reduce((s, r) => s + r.share, 0).toFixed(6), '1.000000');
  }
  for (const c of R.categories) if (c !== 'TOTAL') assert.ok(G.BASIS[c] && V.CAT[c], c + ': a group on the page says what its split rests on');
  assert.strictEqual(G.BASIS.HOTEL_NEND[1], 'a', 'the room counts of non-endorsed places are placeholders (docs/visitor-economy.md), so their split is an assumption, not model data');
  const cruise = G.parts(R, 'reg-capital', String(R.years[0])).find(p => p[0] === 'CRUISE');
  assert.strictEqual(cruise[1], 1, 'cruise passengers are all placed in the Metro region');
  for (const r of R.regions) assert.ok(r.d && r.at.length === 2 && r.municipios.length && r.plain && r.name, r.id);
});

test('the page: its containers, and GDP and GNI shown from the data', () => {
  for (const id of ['regions', 'vrStat', 'vrMapTitle', 'vrMap', 'vrLegend', 'vrRank', 'vrTitle', 'vrMunis', 'vrTiles', 'vrSplit', 'vrBasis', 'vrMatrix', 'vrAll', 'east'])
    assert.match(html, new RegExp(`id="${id}"`), id);
  assert.match(html, /<script src="js\/visitor_regions\.js\?v=\d+"><\/script>/);
  for (const id of ['veYear', 'veTiles', 'veNow', 'veGv', 'veGs', 'veTrend', 'veTrendRead', 'veTrendTable', 'veSplit', 'veSplitV', 'veDaily', 'veMatrix', 'veRegTiles', 'veRegSplit', 'veRegShare', 'veRegMatrix', 'veJobTiles', 'veJobs', 'veMult', 'veMultTable', 'veGdpTiles', 'veGdp', 'veSpend', 'veSpendRead', 'veCite', 'vaAirport', 'vaTiles', 'vaChart', 'vaOrigins', 'vlTiles', 'vlTop', 'vlMuni', 'vlQ', 'vlWhich', 'vlList'])
    assert.match(html, new RegExp(`id="${id}"`), id);
  assert.match(html, /<section class="block" id="gdp" hidden>/, 'GDP and GNI: the script shows the section when the data file carries it');
  assert.match(html, /<a href="#gdp" hidden>/);
  assert.deepStrictEqual(D.held, [], 'the model team cleared GDP and GNI on 2026-12-02');
  assert.ok(D.gdp_gni.summary.gdp[1] > 1e9 && D.gdp_gni.summary.gni[1][0] <= D.gdp_gni.summary.gni[1][1]);
  for (const r of D.gdp_gni.by_type) assert.ok(r.gdp <= r.spend && r.gni[1] <= r.gdp + 1, r.name);
  assert.match(html, /<meta name="robots" content="noindex, nofollow">/);
  assert.doesNotMatch(html, /Xotelo|RapidAPI/i, 'the page names no collection service');
});
