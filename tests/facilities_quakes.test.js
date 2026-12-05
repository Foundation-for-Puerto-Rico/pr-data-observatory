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
