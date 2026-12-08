// Tests for the storms the 3D view shows for the time picked (site/js/core/stormtime.js, twin3d.js; docs/view-state.md, "The time bar and the storms").
// The fault they guard against: the time bar said 2019 while the map drew Hurricane Maria of 2017, because the bar drew the ten years up to its year.
// Run: node --test tests/stormtime.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const SITE = path.join(__dirname, '..', 'site');
const ST = require(path.join(SITE, 'js', 'core', 'stormtime.js'));
const V = require(path.join(SITE, 'js', 'core', 'viewstate.js'));
const read = (f) => fs.readFileSync(path.join(SITE, f), 'utf8');
const STORMS = JSON.parse(read('data/hurricanes.json'));
const SP = ST.span(STORMS);
const names = (list) => list.map(s => `${s.name} ${s.year}`).sort();
const year = (y) => ({ range: false, year: y, y0: SP.first, y1: SP.last });

test('the selected year alone: Maria is in 2017 and not in 2019', () => {
  assert.deepStrictEqual(names(ST.shown(STORMS, year(2017))), ['Irma 2017', 'Jose 2017', 'Maria 2017']);
  const y19 = ST.shown(STORMS, year(2019));
  assert.deepStrictEqual(names(y19), ['Dorian 2019', 'Karen 2019']);
  assert.ok(!y19.some(s => s.name === 'Maria'), 'no storm of another year under 2019');
});

test('no year shows a storm of another year, across the whole record', () => {
  let total = 0;
  for (let y = SP.first; y <= SP.last; y++) {
    const d = ST.shown(STORMS, year(y));
    assert.ok(d.every(s => s.year === y), `only ${y}`);
    total += d.length;
  }
  assert.strictEqual(total, STORMS.length, 'every storm is shown in exactly its own year');
});

test('a year with no storm shows none: no nearby year stands in', () => {
  assert.ok(!STORMS.some(s => s.year === 2016), 'the dataset has no storm in 2016');
  assert.deepStrictEqual(ST.shown(STORMS, year(2016)), []);
  assert.strictEqual(ST.hidden(STORMS, year(2016), 3), 0);
});

test('the minimum category filters within the year, and says how many it leaves out', () => {
  assert.deepStrictEqual(ST.shown(STORMS, year(2019), 3), []);
  assert.strictEqual(ST.hidden(STORMS, year(2019), 3), 2);
  assert.deepStrictEqual(names(ST.shown(STORMS, year(2017), 3)), ['Irma 2017', 'Jose 2017', 'Maria 2017']);
  assert.strictEqual(ST.hidden(STORMS, year(2017), 3), 0);
});

test('a view opens on one year, the last of the record, and never on a period nobody chose', () => {
  const st = ST.start({}, SP);
  assert.deepStrictEqual(st, { range: false, year: SP.last, y0: SP.first, y1: SP.last });
  assert.deepStrictEqual(ST.start(null, SP), st);
  assert.deepStrictEqual(ST.start(V.parse('#c=18.2,-66.4,9&l=storms'), SP), st, 'an old link with the storm layer and no year');
});

test('the address sets the year or a range; what does not read is ignored, not moved to a nearby year', () => {
  assert.strictEqual(ST.start({ sy: 2017 }, SP).year, 2017);
  assert.strictEqual(ST.start({ sy: 2017 }, SP).range, false);
  assert.deepStrictEqual(ST.start({ sy: 2017, sr: [2010, 2019] }, SP), { range: true, year: 2017, y0: 2010, y1: 2019 });
  for (const bad of [{ sy: 1700 }, { sy: SP.last + 5 }, { sy: 'x' }, { sy: 2017.5 }, { sr: [2019, 2010] }, { sr: [1700, 2019] }, { sr: [2010] }, { sr: 'all' }]) {
    const st = ST.start(bad, SP);
    assert.strictEqual(st.range, false, JSON.stringify(bad));
    assert.strictEqual(st.year, SP.last, JSON.stringify(bad));
  }
});

test('a range is an explicit choice and names its whole period', () => {
  const st = ST.toRange(year(2019), 2019, 2010, SP);
  assert.deepStrictEqual(st, { range: true, year: 2019, y0: 2010, y1: 2019 });
  assert.strictEqual(ST.period(st), '2010–2019');
  assert.strictEqual(ST.period(year(2019)), '2019');
  assert.strictEqual(ST.period(ST.toRange(st, 2017, 2017, SP)), '2017');
  const d = ST.shown(STORMS, st);
  assert.ok(d.some(s => s.name === 'Maria' && s.year === 2017));
  assert.ok(d.every(s => s.year >= 2010 && s.year <= 2019));
  assert.deepStrictEqual(ST.toRange(st, 1700, 2100, SP), { range: true, year: 2019, y0: SP.first, y1: SP.last }, 'kept within the record');
  assert.deepStrictEqual(ST.toYear(st, 2019), year(2019) && { range: false, year: 2019, y0: 2010, y1: 2019 }, 'back to one year, the range kept for a return');
});

test('picking a storm by name goes to its own year', () => {
  const maria = STORMS.find(s => s.name === 'Maria' && s.year === 2017);
  assert.deepStrictEqual(ST.pick(year(2019), maria), year(2017));
  assert.strictEqual(maria.year, 2017, 'the storm keeps its year: the bar moves, the data does not');
  const kept = ST.pick({ range: true, year: 2019, y0: 2010, y1: 2019 }, maria);
  assert.deepStrictEqual(kept, { range: true, year: 2017, y0: 2010, y1: 2019 }, 'a chosen range that holds the year stays');
  const left = ST.pick({ range: true, year: 1990, y0: 1980, y1: 1999 }, maria);
  assert.strictEqual(left.range, false); assert.strictEqual(left.year, 2017);
});

test('the address carries the year, the range only while one is chosen, and the time bar\'s clock', () => {
  assert.deepStrictEqual(ST.keys(year(2017)), { sy: '2017', sr: null });
  assert.deepStrictEqual(ST.keys({ range: true, year: 2017, y0: 2010, y1: 2019 }), { sy: '2017', sr: '2010-2019' });
  assert.deepStrictEqual(ST.keys(year(2017), false), { sy: null, sr: null });
  const h = V.write('3d', '#c=18.2,-66.4,9&l=storms', { tm: 'storms', ...ST.keys({ range: true, year: 2017, y0: 2010, y1: 2019 }) });
  assert.strictEqual(h, '#c=18.2,-66.4,9&l=storms&tm=storms&sy=2017&sr=2010-2019');
  const P = V.parse(h);
  assert.strictEqual(P.tm, 'storms'); assert.strictEqual(P.sy, 2017); assert.deepStrictEqual(P.sr, [2010, 2019]);
  assert.deepStrictEqual(ST.start(P, SP), { range: true, year: 2017, y0: 2010, y1: 2019 }, 'a reload opens on what was shared');
  const back = V.write('3d', h, ST.keys(year(2019)));
  assert.strictEqual(back, '#c=18.2,-66.4,9&l=storms&tm=storms&sy=2019', 'leaving the range takes sr= out: it cannot come back by itself');
});

test('the time keys read strictly and survive the 2D map', () => {
  const P = V.parse('#tm=storms&sy=2017&sr=2010-2019&fy=2050');
  assert.deepStrictEqual([P.tm, P.sy, P.sr, P.fy], ['storms', 2017, [2010, 2019], 2050]);
  for (const bad of ['#tm=week', '#tm=day', '#sy=17', '#sy=20170', '#sr=2019-2010', '#sr=2010', '#sr=2010-2019-2020', '#fy=2051', '#fy=1990', '#fy=x']) {
    const B = V.parse(bad);
    assert.deepStrictEqual([B.tm, B.sy, B.sr, B.fy], [null, null, null, null], bad);
  }
  const h = '#Ponce&c=18.0111,-66.6141,12&l=flood,storms&tm=storms&sy=2017&sr=2010-2019&fy=2050&bm=liberty';
  assert.strictEqual(V.write('2d', h, { c: '18.0111,-66.6141,12' }), h, 'the 2D map writes its own keys and keeps the 3D view\'s time');
});

test('the page is wired to the one state, with no ten-year window left', () => {
  const t = read('js/twin3d.js'), page = read('3d.html');
  assert.doesNotMatch(t, /trailing/i);
  assert.doesNotMatch(t, /stormYear\s*-\s*10|S\.stormYear\b/, 'no window behind the year, no second year variable');
  assert.match(t, /const ST = Core\.stormtime;/);
  assert.match(t, /S\.st = ST\.start\(IN, S\.stormSpan\);/, 'the opening state comes from the address or the record\'s last year');
  // every change of the storms' time goes through the one writer or the pick
  const code = t.split(/\r?\n/).filter(l => !/^\s*(\/\/|\*|\/\*)/.test(l)).join('\n');
  assert.ok((code.match(/S\.st = /g) || []).length >= 3);
  for (const m of code.matchAll(/S\.st = ([^;]+);/g)) assert.match(m[1], /^(next|ST\.start\(IN, S\.stormSpan\)|ST\.pick\(S\.st, s\))$/, m[0]);
  assert.match(t, /onHover: \(\{ object, x, y \}\) => tip\(object \? stormText\(object\) : null, x, y\)/, 'pointing at a track shows its text and changes no year');
  assert.match(t, /data-storm="\$\{esc\(i\.object\.id\)\}"/, 'a storm\'s card names its storm, so it closes when its storm leaves the map');
  assert.match(t, /if \(open && !\(on && d\.some\(s => s\.id === open\.dataset\.storm\)\)\) pop\.remove\(\);/);
  assert.match(page, /<script src="js\/core\/stormtime\.js\?v=\d+"><\/script>[\s\S]*<script src="js\/twin3d\.js\?v=\d+"><\/script>/, 'loaded before the view');
  assert.match(page, /data-st="year" aria-pressed="true">Selected year only<\/button><button type="button" data-st="range" aria-pressed="false">A range of years<\/button>/, 'one year is the default; a range is a choice');
  assert.match(page, /id="stormRangeCtl" hidden/);
  assert.match(page, /id="stormBadge" hidden/);
});

test('the new texts are in Spanish', () => {
  const es = JSON.parse(/I18N\.add\((\{.*\})\)/s.exec(read('i18n/es.threed.js'))[1]);
  for (const k of ['Storms: {period}', 'Storms: {period} · none recorded', 'Storm tracks shown: {period}', 'No storms recorded for {period} within 250 km of Puerto Rico.',
    'No storms of the chosen strength recorded for {period} within 250 km of Puerto Rico.', 'Recorded in {year}', 'Strongest in {period}', 'Strongest on record',
    'Pick a storm to go to its year.', 'Selected year only', 'A range of years', 'Sea level in {year} · {scenario} projection']) {
    assert.ok(typeof es[k] === 'string' && es[k] && es[k] !== k, k);
  }
  assert.ok(!Object.keys(es).some(k => /trailing 10 years/.test(k)), 'the old label is gone');
});
