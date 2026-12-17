// The public schools by a measure (decision 136, D4): the color of a point follows the measure chosen, a missing value is gray and said, the legend has every class.
const test = require('node:test'), assert = require('node:assert'), fs = require('fs'), path = require('path');
const ROOT = path.join(__dirname, '..');
const F = require(path.join(ROOT, 'site/js/core/facilities.js'));
const d = JSON.parse(fs.readFileSync(path.join(ROOT, 'site/data/school_measures.geojson'), 'utf8')), S = F.LAYERS.schoolmeasures.sized;
const pick = (i, fn) => { const was = S.pick; S.pick = i; try { return fn(); } finally { S.pick = was; } };

test('every measure has one color and one label more than its breaks, and its field is in the file', () => {
  assert.deepStrictEqual(S.measures.map(m => m.prop), ['students', 'ratio', 'change']);
  for (const m of S.measures) { assert.strictEqual(m.colors.length, m.breaks.length + 1); assert.strictEqual(m.labels.length, m.colors.length); assert.ok(d.features.some(f => f.properties[m.prop] != null)); }
});
test('the class of a value: a break belongs to the class above it', () => {
  const [st, , ch] = S.measures;
  assert.deepStrictEqual([149, 150, 499, 500].map(v => F.sizedClass(st, v)), [0, 1, 3, 4]);
  assert.deepStrictEqual([-30.1, -10, -0.1, 0, 12].map(v => F.sizedClass(ch, v)), [0, 3, 3, 4, 4]);
  assert.strictEqual(F.sizedClass(ch, null), -1); assert.strictEqual(F.sizedClass(ch, undefined), -1);
});
test('the color follows the measure chosen; a school with no value is gray, never the lowest class', () => {
  const p = d.features.find(f => f.properties.why === 'g').properties;
  assert.notStrictEqual(pick(0, () => F.sizedStyle('schoolmeasures', p).color), '#9e9e9e');
  assert.strictEqual(pick(2, () => F.sizedStyle('schoolmeasures', p).color), '#9e9e9e');
  assert.match(pick(2, () => F.tip('schoolmeasures', p)), /Other grades, or no earlier count/);
});
test('the legend shows the picker, the classes and the gray points', () => {
  const h = pick(2, () => F.legendHtml('schoolmeasures', d));
  assert.match(h, /data-fac-measure="schoolmeasures"/); assert.match(h, /<option value="2" selected>/); assert.match(h, /#9e9e9e/);
  assert.strictEqual((h.match(/border-radius:50%/g) || []).length, 6);
});
test('the pop-up gives the reason when there is no change', () => {
  for (const [why, re] of [['g', /taught other grades in 2019-20/], ['u', /gives no grades/], ['n', /was not open in 2019-20/], ['s', /no student count in one/]]) assert.match(F.popup('schoolmeasures', d.features.find(f => f.properties.why === why).properties, d), re);
  assert.match(F.popup('schoolmeasures', d.features.find(f => f.properties.change < 0).properties, d), /a change of [-−]/);
});
