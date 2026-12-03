// The 15-minute reach engine (site/js/reach15.js) on the published road network and timetable (site/data/roads.bin, site/data/reach15.json):
// the six modes from points across the San Juan metro area keep the order that must hold, the metro outline holds its town centres and not Ponce,
// and the page's notes label the Vienna estimates. Grew from the prototype's check.js (docs/analysis/sj-reach-2026-11, pull request 10).
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs'), path = require('path');
const { Roads } = require('../site/js/roads.js');
const Reach = require('../site/js/reach15.js');

const buf = fs.readFileSync(path.join(__dirname, '../site/data/roads.bin'));
const R = new Roads(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength));
const TT = JSON.parse(fs.readFileSync(path.join(__dirname, '../site/data/reach15.json'), 'utf8'));
const SN = Reach.stopNodes(R, TT);
const POINTS = { 'Río Piedras': [-66.0505, 18.3990], 'Santurce': [-66.0640, 18.4480], 'Bayamón': [-66.1557, 18.3989], 'Carolina': [-65.9574, 18.3808], 'Caguas': [-66.0350, 18.2341] };

test('the six modes keep their order from points across the metro area', () => {
  for (const [name, [x, y]] of Object.entries(POINTS)) {
    assert.ok(Reach.inArea(TT.area, x, y), `${name} is inside the metro outline`);
    const r = Reach.reachAll(R, x, y, 15, { rush: Reach.SPEED.rush }, TT, SN), k = Object.fromEntries(r.modes.map(m => [m.id, m.km2]));
    assert.deepStrictEqual(r.modes.map(m => m.id), ['walk', 'transit', 'car_rush', 'scooter', 'bike', 'car_free']);
    assert.ok(k.walk > 0.5 && k.walk < 6, `${name}: walk ${k.walk}`);
    assert.ok(k.transit >= k.walk - 1e-9, `${name}: transit below walking`);
    assert.ok(k.bike > k.scooter && k.scooter > k.walk, `${name}: bicycle > e-scooter > walking`);
    assert.ok(k.car_free > k.car_rush, `${name}: empty streets beat rush hour`);
  }
});

test('transit reaches farther than walking where the timetable runs (Río Piedras, Santurce)', () => {
  for (const name of ['Río Piedras', 'Santurce']) {
    const [x, y] = POINTS[name], r = Reach.reachAll(R, x, y, 15, { rush: 0.55 }, TT, SN), m = Object.fromEntries(r.modes.map(m => [m.id, m]));
    assert.ok(m.transit.km2 > m.walk.km2 * 1.05, `${name}: ${m.transit.km2} vs ${m.walk.km2}`);
    assert.ok(m.transit.stops > 10);
  }
});

test('a slower rush hour shrinks the car area', () => {
  const [x, y] = POINTS['Río Piedras'];
  const car = (rush) => Reach.reachAll(R, x, y, 15, { rush }, TT, SN).modes.find(m => m.id === 'car_rush').km2;
  assert.ok(car(0.4) < car(0.7));
});

test('the metro outline: the ten municipios, not the rest of the island', () => {
  assert.strictEqual(TT.area.municipios.length, 10);
  assert.ok(!Reach.inArea(TT.area, -66.6141, 18.0111), 'Ponce is outside');
  assert.ok(!Reach.inArea(TT.area, -66.1, 18.6), 'the sea north of San Juan is outside');
});

test('the Vienna estimates are marked as borrowed', () => {
  assert.deepStrictEqual(Reach.MODES.filter(m => m.borrowed).map(m => m.id).sort(), ['bike', 'car_rush', 'scooter']);
  assert.deepStrictEqual(Reach.SPEED, { bike: 14.5, scooter: 12, rush: 0.55 });
  const page = fs.readFileSync(path.join(__dirname, '../site/reach-15.html'), 'utf8');
  assert.match(page, /Estimates borrowed from Vienna\./);
  assert.match(page, /bicycle 14\.5 km\/h, e-scooter 12 km\/h, and a car at 0\.55/);
});
