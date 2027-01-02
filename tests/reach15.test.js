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

// ── Known answers: a made-up street where the area can be worked out by hand ──
// One straight street 20 km long, running east-west at latitude 18.4, of one road class, with a node every 100 m. The area reached is a band 50 m on
// each side of the street, so km² = 100 m × the length reached. A 5 m grid keeps the error of the squares small.
const LAT = 18.4, KX = Math.cos(LAT * Math.PI / 180) * 111320, KY = 110574, X0 = -66.1;
function street(cls, oneway) {
  const n = 201, lon = (i) => X0 + (i - 100) * 100 / KX, e = [...Array(n - 1).keys()];
  return { nN: n, nE: n - 1, eu: e, ev: e.map(i => i + 1), len: e.map(() => 50), cls: e.map(() => cls), oneway: e.map(() => oneway ? 1 : 0),
    lonOf: lon, latOf: () => LAT, poly: (i) => [lon(i), LAT, lon(i + 1), LAT],
    snap: (x, y, maxM, ok) => { const m = (x - lon(0)) * KX, i = Math.min(n - 2, Math.floor(m / 100)), dist = Math.abs(y - LAT) * KY;
      return dist > maxM || (ok && !ok(cls)) ? null : { edge: i, dist, along: m - i * 100, total: 100 }; } };
}
const at = (m, off = 0) => [X0 + m / KX, LAT + off / KY];   // m meters east of the start, off meters north of the street
const metro = (kmh, secs = 900) => kmh / 3.6 * secs;         // meters covered
function onStreet(g, stops = [], connections = [], footpaths = []) {
  const keep = Reach.P.CELL_M, tt = { stops, connections, footpaths }; Reach.P.CELL_M = 5;
  try { const r = Reach.reachAll(g, X0 + 1e-7, LAT, 15, { rush: 0.55 }, tt, Reach.stopNodes(g, tt)); return r && Object.fromEntries(r.modes.map(m => [m.id, m.km2])); } finally { Reach.P.CELL_M = keep; }
}
const close = (km2, meters, what) => assert.ok(Math.abs(km2 / (meters * 1e-4) - 1) < 0.03, `${what}: ${km2.toFixed(3)} km², by hand ${(meters * 1e-4).toFixed(3)}`);

test('known answer: each mode on a straight residential street (25 km/h), two-way and one-way', () => {
  const two = onStreet(street(11, false)), one = onStreet(street(11, true));
  for (const [id, kmh] of [['walk', 4.8], ['scooter', 12], ['bike', 14.5], ['car_rush', 25 * 0.55], ['car_free', 25]]) {
    close(two[id], 2 * metro(kmh), `${id}, two-way`);
    close(one[id], (id === 'walk' ? 2 : 1) * metro(kmh), `${id}, one-way`);
  }
  close(two.transit, 2 * metro(4.8), 'transit with no timetable is walking');
});

test('known answer: public transit boards only what has not left, changes on foot and walks at both ends', () => {
  const g = street(11, false), walk = 2 * metro(4.8);
  const ride = (...a) => onStreet(g, ...a).transit;
  close(ride([at(300), at(5000)], [[0, 1, 400, 500, 0]]), walk + 2 * metro(4.8, 400), 'a bus reached in time');
  close(ride([at(300), at(5000)], [[0, 1, 100, 200, 0]]), walk, 'a bus that left before the walk to its stop ends');
  close(ride([at(300), at(5000, 266)], [[0, 1, 400, 500, 0]]), walk + 2 * metro(4.8, 400 - 266 / (4.8 / 3.6)), 'a stop 266 m off the street');
  // off the first bus at 400 s (500 s left to walk there), or on foot to a stop 200 m away (150 s × 1.25 = 188 s) for a second bus that arrives at 700 s
  close(ride([at(300), at(5000), at(5200), at(-5000)], [[0, 1, 300, 400, 0], [2, 3, 620, 700, 1]], [[1, 2, 188]]), walk + 2 * metro(4.8, 500) + 2 * metro(4.8, 200), 'a change on foot');
});

test('which roads each mode may use: no one on foot or on two wheels on an expressway, no car on a busway', () => {
  const allowed = (id, cls) => !!Reach.MODES.find(m => m.id === id).ms(cls, { rush: 0.55 });   // classes: roads.py CLASSES
  for (const id of ['walk', 'scooter', 'bike']) assert.deepStrictEqual([0, 1, 2, 11, 14].map(c => allowed(id, c)), [false, false, true, true, true], id);
  for (const id of ['car_rush', 'car_free']) assert.deepStrictEqual([0, 1, 2, 11, 14].map(c => allowed(id, c)), [true, true, true, true, false], id);
});

test('nobody starts, or leaves a stop, on an expressway', () => {
  assert.strictEqual(onStreet(street(0, false)), null, 'a place with only an expressway has no street');
  const walkable = new Uint8Array(R.nN), pts = [];
  for (let e = 0; e < R.nE; e++) if (R.cls[e] > 1) walkable[R.eu[e]] = walkable[R.ev[e]] = 1;
  for (let e = 0; e < R.nE; e++) if (R.cls[e] < 2) { const p = R.poly(e), i = (p.length >> 2) * 2; if (Reach.inArea(TT.area, p[i], p[i + 1])) pts.push([p[i], p[i + 1]]); }
  assert.ok(pts.length > 500, 'points on the metro expressways');
  const nodes = Reach.stopNodes(R, { stops: pts });
  for (let i = 0; i < pts.length; i++) assert.ok(!nodes[i] || walkable[nodes[i].node], `${pts[i]} starts where nobody can walk`);
  const m = Reach.reachAll(R, -66.07134, 18.37676, 15, { rush: 0.55 }, TT, SN).modes;   // 2 m from an expressway, a street 119 m away
  assert.ok(m[0].km2 > 0.5, `walking from beside an expressway: ${m[0].km2}`);
});

// ── The published timetable ──
const meters = (a, b) => Math.hypot((a[0] - b[0]) * KX, (a[1] - b[1]) * KY);
const median = (a) => [...a].sort((x, y) => x - y)[a.length >> 1];

test('the stops lie on the streets and the buses move at the speed of a bus', () => {
  const snapped = TT.stops.map(([x, y]) => R.snap(x, y, 300)), out = snapped.filter(s => !s).length;
  assert.ok(out / TT.stops.length < 0.02, `${out} of ${TT.stops.length} stops have no street within 300 m`);
  assert.ok(median(snapped.filter(Boolean).map(s => s.dist)) < 15, 'half the stops within 15 m of a street');
  const kmh = TT.connections.filter(c => c[3] > c[2]).map(c => meters(TT.stops[c[0]], TT.stops[c[1]]) / (c[3] - c[2]) * 3.6);
  assert.ok(median(kmh) > 6 && median(kmh) < 30, `median speed between stops: ${median(kmh).toFixed(1)} km/h`);
  const impossible = TT.connections.filter(c => { const m = meters(TT.stops[c[0]], TT.stops[c[1]]); return m > 300 && m / Math.max(1, c[3] - c[2]) * 3.6 > 100; }).length;
  assert.ok(impossible / TT.connections.length < 0.03, `${impossible} of ${TT.connections.length} hops faster than 100 km/h`);
});

test('no trip is counted twice', () => {
  const trips = new Map(); for (const [a, b, dep, arr, k] of TT.connections) trips.set(k, (trips.get(k) || '') + [a, b, dep, arr].join() + ';');
  const twice = trips.size - new Set(trips.values()).size;
  assert.ok(twice / trips.size < 0.1, `${twice} of ${trips.size} trips are the same as another`);
});

test('the metro outline is where the metro area is', () => {
  const towns = { 'San Juan': [-66.1057, 18.4655], 'Cataño': [-66.1182, 18.4413], 'Toa Baja': [-66.2540, 18.4438], 'Canóvanas': [-65.9013, 18.3791], 'Loíza': [-65.8801, 18.4327] };
  for (const [name, [x, y]] of Object.entries(towns)) assert.ok(Reach.inArea(TT.area, x, y), `${name} is inside`);
  for (const [v, want] of TT.area.bbox.map((v, i) => [v, [-66.264, 18.113, -65.829, 18.476][i]])) assert.ok(Math.abs(v - want) < 0.005, `edge at ${v}, expected ${want}`);
});

// ── The page against the data ──
global.T = (s, v) => s.replace(/\{(\w+)\}/g, (_, k) => v[k]);
global.Tn = (n, one, other, v) => global.T(n === 1 ? one : other, { n, ...v });
const { transitText } = require('../site/js/reach15_page.js');

test('the sentences about the timetables come from the data', () => {
  const say = transitText({ as_of: '2026-12-28', operators: [['ati', 'ATI', 1]], systems: [['A', 'current', 2], ['B', 'current', 0], ['C', 'current', 0], ['D', 'ended', 0], ['E', 'none', 0], ['F', null, 0]] }, 3);
  assert.strictEqual(say.length, 6);
  assert.match(say[0], /December 28, 2026, ATI has 1 trip that/); assert.match(say[1], /system of A also has/); assert.match(say[2], /timetables of B, C are current/);
  assert.match(say[3], /timetable of D has ended/); assert.match(say[4], /^E reports/); assert.match(say[5], /^3 stops have no street/);
  assert.ok(!say.join(' ').includes('F'), 'a municipio with no system on file is not named');
  const now = transitText(TT, 0).join(' ');
  for (const [m, st] of TT.systems) assert.strictEqual(now.includes(m), st !== null, `${m} (${st})`);
});

test('the page itself has no figure that changes with the timetables, and says what the engine does', () => {
  const page = fs.readFileSync(path.join(__dirname, '../site/reach-15.html'), 'utf8').replace(/<script[\s\S]*?<\/script>/g, '');
  assert.match(page, /id="rcSystems"/);
  assert.doesNotMatch(page, /\d+ trips|have ended|has ended|are current but|publish no timetable\. P|timetables (as of|current on) [A-Z]/);
  assert.match(page, /OpenStreetMap contributors, ODbL/);
  assert.ok(page.includes(`Walking at ${+(Reach.P.WALK_MS * 3.6).toFixed(1)} km/h`), 'the walking speed');
  assert.ok(page.includes(`Squares of ${Reach.P.CELL_M} m within ${Reach.P.OFF_M} m`), 'the squares and the band');
  assert.ok(page.includes(`starting value, ${Reach.SPEED.rush},`), 'the rush-hour factor');
});
