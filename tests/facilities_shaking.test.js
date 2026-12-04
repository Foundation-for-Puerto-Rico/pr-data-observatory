/* The Shaking layer of core/facilities.js (decision 121, part 2): one earthquake at a time from the legend's picker, the intensity classes, the pop-up and the note.
   node --test tests/facilities_shaking.test.js */
const test = require('node:test');
const assert = require('node:assert');

const F = require('../site/js/core/facilities.js');
const doc = () => ({ vintage: '2020-07-03', notes: { events: 3, default: 'pr2020007007' },
  events: [{ id: 'pr2020185017', m: 5.3, t: '2020-07-03', mx: 6, a: 1 }, { id: 'pr2020007007', m: 6.4, t: '2020-01-07', mx: 8, a: 0 }, { id: 'iscgem913306', m: 7.1, t: '1918-10-11', mx: 9, a: 1 }],
  features: [{ properties: { e: 'pr2020007007', c: 4 } }, { properties: { e: 'pr2020007007', c: 8 } }, { properties: { e: 'iscgem913306', c: 9 } }] });

test('the first choice is the file\'s default; the picker chooses another; other layers keep every feature', () => {
  const d = doc(), a = F.LAYERS.shaking.area;
  a.pick = null;
  assert.ok(F.areaKeep('shaking', { e: 'pr2020007007' }, d));
  assert.ok(!F.areaKeep('shaking', { e: 'iscgem913306' }, d));
  assert.deepStrictEqual(F.areaFilter('shaking', d), ['==', ['get', 'e'], 'pr2020007007']);
  a.pick = 2;
  assert.ok(F.areaKeep('shaking', { e: 'iscgem913306' }, d));
  assert.deepStrictEqual(F.areaFilter('shaking', d), ['==', ['get', 'e'], 'iscgem913306']);
  a.pick = null;
  assert.ok(F.areaKeep('broadband', { e: 'x' }, d));
  assert.strictEqual(F.areaFilter('hexgrid', d), null);
});

test('intensity IV to IX or more: six classes, USGS\'s colors', () => {
  assert.deepStrictEqual([4, 5, 6, 7, 8, 9].map(c => F.areaClass('shaking', c)), [0, 1, 2, 3, 4, 5]);
  assert.strictEqual(F.LAYERS.shaking.area.colors.length, 6);
  assert.strictEqual(F.LAYERS.shaking.area.labels.length, 6);
  assert.strictEqual(F.LAYERS.shaking.area.felt.length, 6);
});

test('the legend: a picker of earthquakes, the default selected, the rebuilt ones marked; six classes', () => {
  const d = doc(), leg = F.legendHtml('shaking', d);
  assert.strictEqual((leg.match(/<option /g) || []).length, 3);
  assert.match(leg, /<option value="1" selected>Magnitude 6\.4, 2020-01-07<\/option>/);
  assert.match(leg, /Magnitude 7\.1, 1918-10-11 \(rebuilt from history\)/);
  assert.match(leg, />Magnitude 5\.3, 2020-07-03<\/option>/, 'a newer Atlas map is not rebuilt from history');
  assert.match(leg, /data-fac-measure="shaking"/);
  assert.strictEqual((leg.match(/<i style/g) || []).length, 6);
  assert.match(leg, /IX or more, violent/);
});

test('the pop-up, the tooltip and the note', () => {
  const d = doc();
  const h = F.popup('shaking', { e: 'pr2020007007', c: 8 }, d);
  assert.match(h, /Intensity VIII/);
  assert.match(h, /Severe shaking/);
  assert.match(h, /Earthquake of magnitude 6\.4 on 2020-01-07/);
  assert.match(h, /Estimated by USGS from recordings and a model/);
  assert.match(h, /href="https:\/\/earthquake\.usgs\.gov\/earthquakes\/eventpage\/pr2020007007\/shakemap\/intensity"/);
  const old = F.popup('shaking', { e: 'iscgem913306', c: 9 }, d);
  assert.match(old, /Intensity IX or more/);
  assert.match(old, /from historical reports and a model \(ShakeMap Atlas\)/);
  assert.match(F.popup('shaking', { e: 'pr2020185017', c: 6 }, d), /from recordings and a model \(ShakeMap Atlas\)/);
  assert.strictEqual(F.tip('shaking', { e: 'pr2020007007', c: 6 }), 'Intensity VI');
  assert.strictEqual(F.noteText('shaking', d, ''), '3 earthquakes of magnitude 5 or more with a ShakeMap, 1918 to 2020; intensity IV and above.');
  assert.ok(F.HELP_TEXT.fac_shaking && /not a forecast/.test(F.HELP_TEXT.fac_shaking[1]));
});
