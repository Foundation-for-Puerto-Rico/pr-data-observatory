/* The Earthquakes layer of core/facilities.js (decision 121): the last 30 days read live from USGS before it is drawn, the colors by when, the radius by magnitude,
   the pop-up and the note.   node --test tests/facilities_quakes.test.js */
const test = require('node:test');
const assert = require('node:assert');

const F = require('../site/js/core/facilities.js');
const day = 864e5, iso = (t) => new Date(t).toISOString().slice(0, 16) + 'Z';
const doc = () => ({ vintage: '2026-12-04', notes: { events: 3 }, features: [
  { type: 'Feature', geometry: { type: 'Point', coordinates: [-66.85, 17.87] }, properties: { id: 'pr2020007007', m: 6.4, mt: 'mw', d: 8.1, t: '2020-01-07T08:24Z', mu: 'Guánica', w: 'seq' } },
  { type: 'Feature', geometry: { type: 'Point', coordinates: [-66.6, 17.9] }, properties: { id: 'old1', m: 3.0, mt: 'md', d: 12, t: '2010-05-01T00:00Z', mu: 'Ponce' } },
  { type: 'Feature', geometry: { type: 'Point', coordinates: [-66.6, 17.8] }, properties: { id: 'recent', m: 2.7, mt: 'md', d: 9, t: iso(Date.now() - 3 * day), mu: 'Ponce' } }] });

test('the layer: a live part read before it is drawn, colors by when, a radius by magnitude', () => {
  assert.deepStrictEqual(F.GAUGE.quakes, { quakes: true, first: true });
  assert.strictEqual(F.LAYERS.quakes.file, 'earthquakes.geojson');
  assert.strictEqual(F.sizedStyle('quakes', { m: 2.5 }).r, 1.5);
  assert.ok(Math.abs(F.sizedStyle('quakes', { m: 6.4 }).r - 13.56) < 0.01);
  assert.strictEqual(F.sizedStyle('quakes', { m: 3 }).color, '#4575b4', 'an event without w is one of the other years');
  assert.strictEqual(F.sizedStyle('quakes', { m: 3, w: 'seq' }).color, '#fdae61');
  assert.strictEqual(F.sizedStyle('quakes', { m: 3, w: 'new' }).color, '#d7191c');
  assert.ok(F.HELP_TEXT.fac_quakes && /not a warning/.test(F.HELP_TEXT.fac_quakes[1]));
});

test('live: a new event is added, one in the file takes the catalog\'s magnitude, the last 30 days are new, largest first', async () => {
  const d = doc(), asked = [];
  global.fetch = async (url) => { asked.push(url); return { ok: true, json: async () => ({ features: [
    { id: 'recent', properties: { mag: 2.9, magType: 'ml', time: Date.now() - 3 * day }, geometry: { coordinates: [-66.6, 17.8, 10.04] } },
    { id: 'brandnew', properties: { mag: 4.1, magType: 'md', time: Date.now() - day }, geometry: { coordinates: [-67.12345, 18.01234, 15.55] } },
    { id: 'nomag', properties: { mag: null, time: Date.now() }, geometry: { coordinates: [-66, 18, 1] } }] }) }; };
  await F.live('quakes', d);
  assert.strictEqual(asked.length, 1);
  assert.match(asked[0], /^https:\/\/earthquake\.usgs\.gov\/fdsnws\/event\/1\/query\?format=geojson&eventtype=earthquake&minmagnitude=2\.5&minlatitude=17\.4/);
  assert.match(asked[0], /&starttime=\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$/);
  const by = Object.fromEntries(d.features.map(f => [f.properties.id, f.properties]));
  assert.deepStrictEqual(Object.keys(by), ['pr2020007007', 'brandnew', 'old1', 'recent'], 'largest first; an event without a magnitude is left out');
  assert.deepStrictEqual([by.recent.m, by.recent.mt, by.recent.d, by.recent.mu, by.recent.w, by.recent.live], [2.9, 'ml', 10, 'Ponce', 'new', 1]);
  assert.deepStrictEqual([by.brandnew.m, by.brandnew.d, by.brandnew.mu, by.brandnew.w], [4.1, 15.6, null, 'new']);
  assert.deepStrictEqual(d.features.find(f => f.properties.id === 'brandnew').geometry.coordinates, [-67.123, 18.012]);
  assert.strictEqual(by.pr2020007007.w, 'seq');
  assert.ok(!by.old1.w);
  assert.ok(d.liveAt && !d.liveFailed && d.liveAdded === 1);
  assert.match(F.noteText('quakes', d, ''), /^4 earthquakes of magnitude 2\.5 or more since 2000; 2 in the last 30 days, read live from USGS /);
  await F.live('quakes', d);
  assert.strictEqual(asked.length, 1, 'at most once every ten minutes');
});

test('live: a failure keeps the file, and its last 30 days are still marked', async () => {
  const d = doc();
  global.fetch = async () => ({ ok: false, status: 503 });
  await F.live('quakes', d);
  assert.ok(d.liveFailed);
  assert.strictEqual(d.features.length, 3);
  assert.strictEqual(d.features.find(f => f.properties.id === 'recent').properties.w, 'new');
  assert.match(F.noteText('quakes', d, ''), /could not be loaded from USGS/);
});

test('the pop-up: magnitude, Puerto Rico time, depth, municipio, the sequence and the USGS page; the legend', () => {
  const d = doc(), html = F.popup('quakes', d.features[0].properties, d);
  assert.match(html, /Magnitude 6\.4 earthquake/);
  assert.match(html, /Jan 7, 2020, 4:24\s?AM, Puerto Rico time/);
  assert.match(html, /8\.1 km deep/);
  assert.match(html, /Municipio: Guánica/);
  assert.match(html, /Part of the 2019-2020 southwest sequence/);
  assert.match(html, /href="https:\/\/earthquake\.usgs\.gov\/earthquakes\/eventpage\/pr2020007007"/);
  assert.match(F.popup('quakes', { id: 'x', m: 3, d: 30, t: '2026-12-01T00:00Z', mu: null, live: 1 }, d), /Read live from USGS: not placed in a municipio/);
  assert.match(F.popup('quakes', { id: 'x', m: 3, d: 30, t: '2026-12-01T00:00Z', mu: null }, d), /More than 25 km from the coast/);
  const leg = F.legendHtml('quakes', d);
  assert.match(leg, /The 2019-2020 southwest sequence/);
  assert.match(leg, /Other years since 2000/, 'the events without w count as other years');
  assert.strictEqual((leg.match(/<circle /g) || []).length, 4, 'circles for magnitudes 3, 4, 5 and 6');
});

test('the minimum magnitude: the counts by threshold match the file, and the note, the legend and the 3D filter follow', () => {
  const fs = require('node:fs'), path = require('node:path');
  const d = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', 'earthquakes.geojson'), 'utf8'));
  const ms = d.features.map(f => +f.properties.m);
  try {
    assert.strictEqual(F.quakeMin(), 2.5, 'all magnitudes by default');
    assert.strictEqual(F.quakeCounts(d).n, d.features.length, 'all: every event of the file');
    assert.ok(ms.every(m => m >= 2.5), 'the file\'s floor is 2.5');
    let last = Infinity;
    for (const min of [2.5, 3, 4, 5, 6]) {
      const want = ms.filter(m => m >= min).length;
      assert.strictEqual(F.quakeCounts(d, min).n, want, `${min}+`);
      assert.ok(want <= last, 'fewer at a higher threshold'); last = want;
      F.quakeMin(min);
      assert.strictEqual(d.features.filter(f => F.areaKeep('quakes', f.properties, d)).length, want, `the 2D filter at ${min}+`);
      assert.match(F.noteText('quakes', { ...d, liveAt: Date.now() }, ''), new RegExp('^' + want.toLocaleString('en-US') + (want === 1 ? ' earthquake' : ' earthquakes') + ' of magnitude ' + String(min).replace('.', '\\.') + ' or more since 2000; '));
      const leg = F.legendHtml('quakes', d);
      assert.match(leg, /<select data-quake-min>/);
      assert.match(leg, new RegExp(`<option value="${min}" selected>`));
      assert.strictEqual((leg.match(/<circle /g) || []).length, [3, 4, 5, 6].filter(v => v >= min).length, 'size circles from the minimum up');
    }
    assert.ok(F.quakeCounts(d, 6).n >= 1, 'the magnitude 6.4 of January 7, 2020 is in the file');
    F.quakeMin(6);
    assert.deepStrictEqual(F.pointFilter('quakes'), ['>=', ['to-number', ['get', 'm'], 0], 6]);
    assert.strictEqual(F.pointFilter('plants'), null);
    const leg6 = F.legendHtml('quakes', d), seq6 = d.features.some(f => f.properties.m >= 6 && f.properties.w === 'seq'), old6 = d.features.some(f => f.properties.m >= 6 && (f.properties.w || 'old') === 'old');
    assert.strictEqual(/The 2019-2020 southwest sequence/.test(leg6), seq6, 'the periods of the earthquakes drawn only');
    assert.strictEqual(/Other years since 2000/.test(leg6), old6);
    assert.strictEqual(F.quakeMin(4.5), 2.5, 'a value not offered is all');
    assert.strictEqual(F.quakeMin('5'), 5, 'the address\'s or the picker\'s text');
    assert.strictEqual(F.quakeMin(undefined), 5, 'no value: unchanged');
    F.quakeMin(2.5);
    assert.strictEqual(F.pointFilter('quakes'), null, 'all: no filter');
    assert.match(F.legendHtml('quakes', d), /<option value="2.5" selected>All \(2\.5 and above\)<\/option><option value="3">Magnitude 3 and above<\/option>/);
  } finally { F.quakeMin(2.5); }
});
