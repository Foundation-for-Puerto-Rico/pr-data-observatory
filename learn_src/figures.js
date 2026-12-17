// The figures of the Learn page that the map's own code must compute, so a lesson and the tool it opens give the same numbers (docs/learn.md).
// learn.py runs this with Node and reads the JSON it prints:
//   node learn_src/figures.js <site dir> <lng> <lat> <minutes,comma separated> <the registry's figures.classes, as JSON> <its figures.read, as JSON>
//                             <its figures.ask, as JSON> <its figures.near, as JSON> <its figures.judge, as JSON> <the tools' limits, as JSON (learn.py: fig_owndata)>
//                             <its figures.more, as JSON>
// walk: the area within a walk of so many minutes along mapped roads from the point, exactly as the Walking time tool traces it
//       (Core.study.walkArea on js/roads.js's graph, 80 m a minute), with its residents (2020 Census blocks whose point is inside).
// hex:  the tourism places the map draws, counted in hexagons of 10 km² exactly as "Places in hexagons" counts them (Core.hexbin).
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const [site, lng, lat, mins] = [path.resolve(process.argv[2]), +process.argv[3], +process.argv[4], process.argv[5].split(',').map(Number)];
const Study = require(path.join(site, 'js', 'core', 'study.js'));
const Hexbin = require(path.join(site, 'js', 'core', 'hexbin.js'));
const ctx = { console, Math, Map, Set, Float64Array, Float32Array, Int32Array, Uint32Array, Uint16Array, Uint8Array, DataView, ArrayBuffer, TextDecoder };
vm.runInNewContext(fs.readFileSync(path.join(site, 'js', 'roads.js'), 'utf8') + '\nthis.Roads = Roads;', ctx);
const b = fs.readFileSync(path.join(site, 'data', 'roads.bin'));
const R = new ctx.Roads(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength));
const blocks = JSON.parse(fs.readFileSync(path.join(site, 'data', 'population_blocks.json'), 'utf8'));   // [lon, lat, residents, ...]
const WALK_MPM = 80;   // site/js/studyareas.js: 4.8 km/h

const walked = [];   // the same walks with their outlines, for the lesson that draws them (learn_src/do_ask.js)
const walk = mins.map((min) => {
  const w = Study.walkArea(R, lng, lat, min * WALK_MPM);
  if (!w) throw new Error('no walkable road near the point');
  const box = Study.bbox(w.geometry);
  let residents = 0;
  for (const k of blocks) if (k[0] >= box[0] && k[0] <= box[2] && k[1] >= box[1] && k[1] <= box[3] && Study.inside(w.geometry, k[0], k[1])) residents += k[2];
  const one = { min, m: min * WALK_MPM, km2: +Study.areaKm2(w.geometry).toFixed(2), residents };
  walked.push({ ...one, g: w.geometry });
  return one;
});

const places = JSON.parse(fs.readFileSync(path.join(site, 'data', 'places.json'), 'utf8'))
  .filter(p => (p.confidence || 0) >= 0.5 && p.type !== 'Places of Worship' && isFinite(p.lat) && isFinite(p.lng));
const bins = Hexbin.bin(places.map(p => ({ lat: p.lat, lng: p.lng })), { area: 10 });
const counts = bins.cells.map(c => c.n).sort((x, y) => y - x);
const total = counts.reduce((t, n) => t + n, 0);
let run = 0, half = 0;
for (const n of counts) { run += n; half++; if (run * 2 >= total) break; }
const top10 = counts.slice(0, 10).reduce((t, n) => t + n, 0);
const hex = { km2: bins.km2, cells: counts.length, places: total, max: counts[0], half_cells: half, top10, one: counts.filter(n => n === 1).length };

// relations (lesson A3): the counted places with a point that the build placed in no barrio, tested against the municipios' outlines with the
// map's own point-in-polygon test (Core.study.inside), and how far each lies from the nearest barrio outline (flat projection, as Core.study.ring).
const counted = JSON.parse(fs.readFileSync(path.join(site, 'data', 'places.json'), 'utf8')).filter(p => (p.confidence || 0) >= 0.5 && p.type !== 'Places of Worship');
const munis = JSON.parse(fs.readFileSync(path.join(site, 'data', 'municipios.geojson'), 'utf8')).features.map(f => ({ g: f.geometry, box: Study.bbox(f.geometry) }));
const barrioGeo = JSON.parse(fs.readFileSync(path.join(site, 'data', 'barrios.geojson'), 'utf8')).features.map(f => f.geometry);
const rings = (g) => (g.type === 'Polygon' ? g.coordinates : g.coordinates.flat());
const segM = (px, py, a, b2, k) => {   // meters from a point to a segment, on the flat projection at the point's latitude
  const ax = (a[0] - px) * k, ay = (a[1] - py) * 110574, bx = (b2[0] - px) * k, by = (b2[1] - py) * 110574, dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy;
  const t = L ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0;
  return Math.hypot(ax + t * dx, ay + t * dy);
};
const loose = counted.filter(p => isFinite(p.lat) && isFinite(p.lng) && !p.barrio);
let offIsland = 0; const gaps = [];
for (const p of loose) {
  if (!munis.some(m => p.lng >= m.box[0] && p.lng <= m.box[2] && p.lat >= m.box[1] && p.lat <= m.box[3] && Study.inside(m.g, p.lng, p.lat))) offIsland++;
  const k = 111320 * Math.cos(p.lat * Math.PI / 180);
  let best = Infinity;
  for (const g of barrioGeo) for (const r of rings(g)) for (let i = 1; i < r.length; i++) { const d = segM(p.lng, p.lat, r[i - 1], r[i], k); if (d < best) best = d; }
  gaps.push(best);
}
gaps.sort((x, y) => x - y);
const relations = { loose: loose.length, off_island: offIsland, median_m: Math.round(gaps[Math.floor((gaps.length - 1) / 2)] || 0), within100: gaps.filter(d => d <= 100).length };

// classes (lesson A4, a lesson the visitor does: docs/learn.md "Lessons you do"): the newest poverty rate of the municipios, and the right answer of
// every question the lesson asks, each from the map's own code (Core.classify, as the Analysis tab shades a layer). The page classifies the
// same values with the same code as the visitor changes the method, the number of classes or a limit; nothing here is a typed number.
const Classify = require(path.join(site, 'js', 'core', 'classify.js'));
const spec = JSON.parse(process.argv[6] || '{}');   // the registry's figures.classes: the classes offered and the two goals of the challenge
const hs = JSON.parse(fs.readFileSync(path.join(site, 'data', 'housing_series.json'), 'utf8'));
const pov = hs.vars.find(v => v.key === 'poverty_pct'), yr = String(hs.latest.acs), names = hs.geo.names.slice(0, -1);   // the last place is Puerto Rico as a whole
const vals = pov.years[yr].slice(0, names.length), pool = vals.filter(v => v != null).sort((x, y) => x - y);
const cut = (values, sorted, method, k) => {
  const br = Classify.make(sorted, { method, k }), cls = values.map(v => (v == null ? -1 : Classify.classOf(br, v, k)));
  return { edges: br.edges, counts: Array.from({ length: k }, (_, c) => cls.filter(x => x === c).length), cls };
};
const METHODS = ['quantile', 'equal', 'jenks'];
const five = Object.fromEntries(METHODS.map(m => [m, cut(vals, pool, m, 5)]));
const dark = (o) => o.counts[o.counts.length - 1], starts = (o) => +o.edges[o.edges.length - 2].toFixed(1);   // a limit rounded as the map's legend rounds it
const distinct = (a, what) => { if (new Set(a).size !== a.length) throw new Error(`lesson A4: the choices of "${what}" are not all different (${a.join(', ')})`); return a; };
// every setting the lesson offers, to make sure each goal of the challenge can be reached and none is reached at the start
const reach = { few: [], many: [] };
for (let k = spec.k_min; k <= spec.k_max; k++) for (const m of METHODS) {
  const n = dark(cut(vals, pool, m, k));
  if (n < spec.few) reach.few.push(m + k); if (n > spec.many) reach.many.push(m + k);
}
const start = dark(five.quantile);
if (!reach.few.length || !reach.many.length || start < spec.few || start > spec.many) throw new Error('lesson A4: a goal of the challenge cannot be reached, or is reached before the visitor does anything');
// the practice questions: the barrios in five classes of equal count, and the tourism places by municipio, where one value is far above the rest
const muni = JSON.parse(fs.readFileSync(path.join(site, 'data', 'municipalities.json'), 'utf8'));
const assets = names.map(n => muni[n].assets), apool = assets.slice().sort((x, y) => x - y);
const light = Object.fromEntries(METHODS.map(m => [m, cut(assets, apool, m, 5).counts[0]]));
distinct(METHODS.map(m => light[m]), 'Practice 2');
const lightest = METHODS.slice().sort((p, q) => light[q] - light[p])[0];   // the method that leaves the most municipios in the lightest class
const top = names.map((n, i) => [n, assets[i]]).sort((x, y) => y[1] - x[1]);
const barrios = JSON.parse(fs.readFileSync(path.join(site, 'data', 'barrios.geojson'), 'utf8')).features.length, tens = (x) => Math.round(x / 10) * 10;
const Palettes = require(path.join(site, 'js', 'core', 'palettes.js'));
const classes = {
  year: +yr, n: pool.length, values: vals, names, k_min: spec.k_min, k_max: spec.k_max, ramp: Palettes.RAMPS.blue,   // the color of the layer the lesson's links open (e=poverty_pct.f.value.blue)
  guess: { answer: start, per: [Math.min(...five.quantile.counts), Math.max(...five.quantile.counts)], equal: dark(five.equal),
    options: distinct([dark(five.equal), Math.round(pool.length / 10), start, Math.round(pool.length / 2)].sort((x, y) => x - y), 'Guess first') },
  goals: { few: spec.few, many: spec.many },
  back: { answer: starts(five.equal), options: distinct(METHODS.map(m => starts(five[m])).sort((x, y) => x - y), 'On the real map'), by: Object.fromEntries(METHODS.map(m => [m, starts(five[m])])) },
  practice: {
    fifth: { n: barrios, answer: tens(barrios / 5), within: spec.close },   // "about how many": a number within this share of the answer is close enough
    skew: { n: assets.length, name: top[0][0], max: top[0][1], next_name: top[1][0], next: top[1][1], step: Math.round((apool[apool.length - 1] - apool[0]) / 5),
      answer: lightest, by: light },
  },
};
// the outlines of the municipios for the lessons' small map, drawn by the map's own code (Core.minimap, as the area profiles and the workbench draw theirs)
const MiniMap = require(path.join(site, 'js', 'core', 'minimap.js'));
const mm = MiniMap.project(JSON.parse(fs.readFileSync(path.join(site, 'data', 'municipios.geojson'), 'utf8')), names, 200);
if (mm.d.some(d => !d)) throw new Error('the small map: a municipio has no outline');
const map = { w: mm.w, h: mm.h, names, d: mm.d };

// cause (lesson C2): adults with a bachelor's degree against the poverty rate, by municipio and by barrio, in the same newest window, with the
// correlation the map's workbench computes (Core.stats.correlation, Pearson, over the places where both have a value)
const Stats = require(path.join(site, 'js', 'core', 'stats.js'));
const ab = JSON.parse(fs.readFileSync(path.join(site, 'data', 'acs_barrio.json'), 'utf8')), AB = Object.fromEntries(ab.vars.map(v => [v.key, v]));
const deg = hs.vars.find(v => v.key === 'bachelors_pct').years[yr].slice(0, names.length);
const cm = Stats.correlation(deg, vals, names.length), bd = AB.bachelors_pct.years[yr], bp = AB.poverty_pct.years[yr], cb = Stats.correlation(bd, bp, bd.length);
const cause = { year: +yr, x: 'bachelors_pct', y: 'poverty_pct', muni: { r: +cm.r.toFixed(2), n: cm.n, points: deg.map((d, i) => [d, vals[i]]) }, barrio: { r: +cb.r.toFixed(2), n: cb.n } };

// the other lessons of "Read a map" that the visitor does (decision 137, step 3): learn_src/do_read.js, with the same files and the same code of the map
const barrioFc = JSON.parse(fs.readFileSync(path.join(site, 'data', 'barrios.geojson'), 'utf8')), allPlaces = JSON.parse(fs.readFileSync(path.join(site, 'data', 'places.json'), 'utf8'));
const read = require('./do_read.js')(site, JSON.parse(process.argv[7] || '{}'), { Study, Classify, Palettes, MiniMap, Reliability: require(path.join(site, 'js', 'core', 'reliability.js')), names, hs, yr, muni, lng, lat,
  barrios: barrioFc, places: allPlaces, ab });
// the lessons of "Ask a question" that the visitor does (decision 137, step 4): learn_src/do_ask.js
const ask = require('./do_ask.js')(site, JSON.parse(process.argv[8] || '{}'), { Study, Classify, Palettes, Hexbin, names, muni, barrios: barrioFc, places: allPlaces, blocks, walk: walked, mm, plaza: JSON.parse(process.argv[9] || '{}') });

// the lessons of "Judge a map" and "Take it further" that the visitor does (decision 137, step 5): learn_src/do_judge.js
const judge = require('./do_judge.js')(JSON.parse(process.argv[10] || '{}'), { Study, Classify, Palettes, Hexbin, Stats, Reliability: require(path.join(site, 'js', 'core', 'reliability.js')), names, hs, yr, muni,
  barrios: barrioFc, places: allPlaces, ab, limits: JSON.parse(process.argv[11] || '{}') });

// the six lessons added in step 6: learn_src/do_more.js
const more = require('./do_more.js')(site, JSON.parse(process.argv[12] || '{}'), { Classify, Palettes, Stats, names, hs, yr });

process.stdout.write(JSON.stringify({ walk, hex, relations, classes, cause, map, read, ask, judge, more }));
