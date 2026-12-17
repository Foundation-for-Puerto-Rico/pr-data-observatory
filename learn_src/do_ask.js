// The lessons of "Ask a question" that the visitor does (HANDOFF decision 137, step 4; docs/learn.md, "Lessons you do"): for each of B1 to B6,
// the values its figure needs and the right answer of every question it asks, computed from the published data files with the map's own code
// where the map has code for it. learn_src/figures.js calls this and learn.py writes each lesson's part to site/js/learn_do_<id>_data.js.
// Nothing here is a typed answer: a number in this file is a size of a drawing, a tolerance, or a wrong choice offered beside the right one.
// B5 is the one lesson whose answers are not here: its rain gauges are in a file an automated rebuild writes, so its script reads that file in
// the browser and works its answers out there, by the rules the registry gives it (figures.ask.between).
'use strict';
const fs = require('fs'), path = require('path');
const { M_LAT, mLng, rings, clip } = require('./draw.js');

module.exports = function (site, spec, X) {
  const J = (f) => JSON.parse(fs.readFileSync(path.join(site, 'data', f), 'utf8'));
  const { Study, Classify, Palettes, Hexbin, names, muni, barrios, places, blocks, walk, plaza } = X;
  const distinct = (a, what) => { if (new Set(a).size !== a.length) throw new Error(`${what}: the choices are not all different (${a.join(', ')})`); return a; };
  const need = (ok, what) => { if (!ok) throw new Error(what); };
  const up = (p, q) => p - q, sum = (a) => a.reduce((t, v) => t + v, 0);
  const counted = places.filter(p => (p.confidence || 0) >= 0.5 && p.type !== 'Places of Worship');   // the map's own basis for tourism places
  const drawn = counted.filter(p => isFinite(p.lat) && isFinite(p.lng));
  const listed = places.filter(p => !p.withheld && isFinite(p.lat) && isFinite(p.lng));   // what the Area around a point tool counts (learn.py: listed)
  const centre = listed.filter(p => p.name === plaza.place && p.municipality === plaza.municipality);
  need(centre.length === 1, `the plaza of lessons B3 and B4: ${centre.length} places named ${plaza.place} in ${plaza.municipality}`);
  // the point as the lessons' links give it to the map's tools (five decimals), so a tool measures from the same place
  // the census the blocks are from: the newest count of residents the municipios carry (population_<year>)
  const census = Math.max(...Object.keys(muni[names[0]]).map(k => (/^population_(\d{4})$/.exec(k) || [])[1]).filter(Boolean).map(Number));
  need(census > 0, 'the municipios carry no census count');
  // where a barrio is, for a link that opens the map on it: the middle of the box around its outline, as [lat, lng]
  const middle = (name, m) => { const f = barrios.features.filter(x => x.properties.barrio === name && x.properties.municipality === m); need(f.length === 1, `${f.length} barrios named ${name} in ${m}`); const b = Study.bbox(f[0].geometry); return [+((b[1] + b[3]) / 2).toFixed(4), +((b[0] + b[2]) / 2).toFixed(4)]; };
  const here = { place: centre[0].name, municipality: centre[0].municipality, lat: +centre[0].lat.toFixed(5), lng: +centre[0].lng.toFixed(5) };
  const C = here, kLng = mLng(C.lat), away = (lng, lat) => Math.hypot((lng - C.lng) * kLng, (lat - C.lat) * M_LAT);   // learn.py: metres()

  // ---- B1 How many, how much: the tourism places of the barrios, and what one number says of them when the largest are left out ----
  const count = (() => {
    const R = spec.count, P = barrios.features.map(f => f.properties), v = P.map(p => p.assets).sort(up), N = v.length, total = sum(v);
    const mean = (a) => sum(a) / a.length, med = (a) => (a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2);
    need(R.max_drop > 1 && R.max_drop * 2 < N, 'lesson B1: the barrios to leave out must be more than one and fewer than half of the barrios');
    // the two numbers with the k largest barrios left out, for every k the figure offers
    const means = [], medians = [];
    for (let k = 0; k <= R.max_drop; k++) { const a = v.slice(0, N - k); means.push(+mean(a).toFixed(1)); medians.push(med(a)); }
    const moves = medians.findIndex(m => m !== medians[0]);
    need(means[1] < means[0] && medians[1] === medians[0], 'lesson B1: without the largest barrio the mean does not fall, or the median moves: the first goal and its text must change');
    need(moves > 1, 'lesson B1: the median never moves, or moves with the first barrio left out: the second goal cannot be asked');
    const hist = R.bins.map((lo, i) => v.filter(x => x >= lo && x < (i + 1 < R.bins.length ? R.bins[i + 1] : Infinity)).length);
    need(R.bins[0] === 0 && sum(hist) === N, 'lesson B1: the classes of the chart do not hold every barrio');
    const top = P.slice().sort((p, q) => q.assets - p.assets || (p.barrio < q.barrio ? -1 : 1));
    need(top[0].assets > top[1].assets && top[1].assets > top[2].assets, 'lesson B1: two of the largest barrios hold the same number of places');
    const below = v.filter(x => x < mean(v)).length;
    need(below * 2 > N && means[0] > medians[0], 'lesson B1: most barrios are no longer below the mean: the lesson\'s text must change');
    // a short real list to find the middle of: of the municipios with so many barrios, the one whose mean is furthest above its median
    const byM = {}; for (const p of P) (byM[p.municipality] = byM[p.municipality] || []).push(p.assets);
    const small = Object.entries(byM).filter(([, a]) => a.length === R.small).map(([name, a]) => { a.sort(up); return { name, values: a, median: med(a), mean: +mean(a).toFixed(1) }; })
      .filter(s => s.median > 0 && new Set(s.values).size === s.values.length).sort((p, q) => q.mean / q.median - p.mean / p.median || (p.name < q.name ? -1 : 1))[0];
    need(R.small % 2 === 0, 'lesson B1: the practice list must have an even number of barrios, as its reason says');
    need(small && small.mean > small.median, `lesson B1: no municipio of ${R.small} barrios has a mean above its median`);
    need(total <= counted.length, 'lesson B1: the barrios add up to more places than the observatory counts');
    return {
      n: N, total, none: hist[0], below, bins: R.bins, hist, means, medians, largest: v.slice(N - R.max_drop).reverse(),
      top: { barrio: top[0].barrio, municipality: top[0].municipality, count: top[0].assets },
      guess: { answer: medians[0], options: distinct([Math.round(medians[0] / 2), medians[0], Math.round(means[0]), Math.round(means[0] * 2)], 'lesson B1: Guess first') },
      goals: { one: 1, moves },
      back: { barrio: top[1].barrio, municipality: top[1].municipality, at: middle(top[1].barrio, top[1].municipality), answer: top[1].assets, third: top[2].assets, options: distinct([top[2].assets, top[1].assets, top[0].assets - top[1].assets, top[0].assets].sort(up), 'lesson B1: On the real map') },
      practice: {
        list: { name: small.name, values: small.values, mid: small.values.slice(R.small / 2 - 1, R.small / 2 + 1), answer: small.median, mean: small.mean, reach: small.values.filter(x => x >= small.mean).length },
        border: { answer: 'one', in_barrios: total, counted: counted.length },
      },
    };
  })();

  // ---- B2 What overlaps: a real piece of the map where the places meet two other layers, tested with the map's own point-in-polygon code ----
  const overlay = (() => {
    const R = spec.overlay, W = R.w * R.mpp, H = R.h * R.mpp;
    const area = (f) => ({ g: f.geometry, box: Study.bbox(f.geometry) });
    const L = {
      flood: J('flood.geojson').features.filter(f => f.properties.SFHA_TF === 'T').map(area),   // FEMA's Special Flood Hazard Area: the zones the map draws in blue and red
      prot: J('protected.geojson').features.filter(f => f.properties.Des_Tp !== 'PROC' && !f.properties.Buffer).map(area),   // the areas the build counts a place in (protected_areas.counts)
    };
    const inside = (list, x, y) => list.some(a => x >= a.box[0] && x <= a.box[2] && y >= a.box[1] && y <= a.box[3] && Study.inside(a.g, x, y));
    const pts = drawn.map(p => ({ p, x: p.lng, y: p.lat, f: inside(L.flood, p.lng, p.lat), t: inside(L.prot, p.lng, p.lat) }));
    // the build overlays the places with FEMA's full outlines (the flag each place carries); the map draws the outlines simplified: the places that change sides
    const moved = pts.filter(q => !!q.p.sfha !== q.f).length;
    need(moved > 0 && moved * 20 < pts.length, 'lesson B2: no place changes sides between the full and the drawn outline, or too many do: the lesson\'s sentence about it must change');
    // the piece: of the pieces of this size centered on a place inside one of the layers, the one where the layer with fewer places inside has the most
    const tally = (c) => { const k = mLng(c.y); let n = 0, a = 0, b = 0; for (const q of pts) if (Math.abs((q.x - c.x) * k) <= W / 2 && Math.abs((q.y - c.y) * M_LAT) <= H / 2) { n++; if (q.f) a++; if (q.t) b++; } return [Math.min(a, b), n]; };
    const best = pts.filter(q => q.f || q.t).map(q => [tally(q), q]).sort((p, q) => q[0][0] - p[0][0] || q[0][1] - p[0][1] || (p[1].p.oid < q[1].p.oid ? -1 : 1))[0][1];
    const k = mLng(best.y), Xp = (x) => R.w / 2 + (x - best.x) * k / R.mpp, Yp = (y) => R.h / 2 - (y - best.y) * M_LAT / R.mpp;
    const inPiece = pts.filter(q => Math.abs((q.x - best.x) * k) <= W / 2 && Math.abs((q.y - best.y) * M_LAT) <= H / 2);
    const box = [best.x - W / 2 / k, best.y - H / 2 / M_LAT, best.x + W / 2 / k, best.y + H / 2 / M_LAT];
    const outline = (list) => list.filter(a => a.box[0] <= box[2] && a.box[2] >= box[0] && a.box[1] <= box[3] && a.box[3] >= box[1])
      .map(a => rings(a.g).map(r => clip(r.map(([x, y]) => [Xp(x), Yp(y)]), -4, -4, R.w + 4, R.h + 4)).filter(r => r.length > 2).map(r => whole(r)).join('')).join('');
    const whole = (pts) => { let s = '', px = null, py = null; for (const [x, y] of pts) { const a = Math.round(x), b = Math.round(y); if (px != null && Math.abs(a - px) < R.near && Math.abs(b - py) < R.near) continue; s += (s ? 'L' : 'M') + a + ' ' + b; px = a; py = b; } return s + 'Z'; };
    const xy = (keep) => inPiece.filter(keep).flatMap(q => [Math.round(Xp(q.x)), Math.round(Yp(q.y))]);
    const n = inPiece.length, nf = inPiece.filter(q => q.f).length, nt = inPiece.filter(q => q.t).length, both = inPiece.filter(q => q.f && q.t).length;
    need(both > 0 && both < Math.min(nf, nt), 'lesson B2: in the piece no place is inside both layers, or one layer\'s places are all inside the other');
    // the barrio of the piece with the most places: its pop-up on the map gives its places in the flood hazard area, as the build counted them
    const inB = {}; for (const q of inPiece) if (q.p.barrio) { const id = q.p.barrio + '|' + q.p.municipality; inB[id] = (inB[id] || 0) + 1; }
    const [bn, bm] = Object.entries(inB).sort((p, q) => q[1] - p[1] || (p[0] < q[0] ? -1 : 1))[0][0].split('|');
    const bp = barrios.features.map(f => f.properties).filter(p => p.barrio === bn && p.municipality === bm);
    need(bp.length === 1 && bp[0].sfha > 0 && bp[0].sfha < bp[0].assets, `lesson B2: ${bn}, ${bm}: no single barrio of that name, or none or all of its places are in the flood hazard area`);
    // the whole island, as the build overlays it: the municipio with the largest share inside, and the one with the most places inside
    const rows = names.filter(m => muni[m].assets > 0).map(m => ({ name: m, inside: muni[m].in_sfha, places: muni[m].assets, pct: +(muni[m].in_sfha / muni[m].assets * 100).toFixed(1) }));
    const share = rows.slice().sort((p, q) => q.pct - p.pct || (p.name < q.name ? -1 : 1))[0], most = rows.slice().sort((p, q) => q.inside - p.inside || (p.name < q.name ? -1 : 1))[0];
    need(share.name !== most.name && share.pct > most.pct && most.inside > share.inside, 'lesson B2: one municipio has both the largest share and the most places inside: the second practice question cannot be asked');
    const total = sum(names.map(m => muni[m].assets)), sfha = sum(names.map(m => muni[m].in_sfha));
    return {
      at: { municipality: best.p.municipality, lat: +best.y.toFixed(5), lng: +best.x.toFixed(5), km: +(W / 1000).toFixed(1) }, w: R.w, h: R.h,
      d: { flood: outline(L.flood), prot: outline(L.prot) },
      pts: { none: xy(q => !q.f && !q.t), flood: xy(q => q.f && !q.t), prot: xy(q => !q.f && q.t), both: xy(q => q.f && q.t) },
      n, inside: { flood: nf, prot: nt, both, either: nf + nt - both },
      island: { places: total, inside: sfha, pct: +(sfha / total * 100).toFixed(1), drawn: pts.length, moved },
      guess: { answer: nf, options: distinct([Math.round(nf / 3), nf, Math.round(n / 3), Math.round(n * 2 / 3)].sort(up), 'lesson B2: Guess first') },
      back: { barrio: bn, municipality: bm, at: middle(bn, bm), places: bp[0].assets, inside: bp[0].sfha, answer: bp[0].assets - bp[0].sfha, options: distinct([nf, bp[0].sfha, bp[0].assets - bp[0].sfha, bp[0].assets].sort(up), 'lesson B2: On the real map') },
      practice: { share: { name: share.name, inside: share.inside, places: share.places, answer: Math.round(share.pct), within: R.close }, two: { answer: 'each', a: share, b: most } },
    };
  })();

  // ---- B3 What is near: what a ring of each distance around the plaza holds, counted as the Area around a point tool counts ----
  const near = (() => {
    const R = spec.near, dp = listed.map(p => [away(p.lng, p.lat), p]).sort((p, q) => p[0] - q[0]), db = blocks.map(b => [away(b[0], b[1]), b[2]]);
    const rings = [];
    for (let r = R.min; r <= R.max; r += R.step) rings.push({ m: r, places: dp.filter(d => d[0] <= r).length, residents: sum(db.filter(d => d[0] <= r).map(d => d[1])), km2: +(Math.PI * r * r / 1e6).toFixed(2) });
    const at = (m) => { const i = rings.findIndex(x => x.m === m); need(i >= 0, `lesson B3: the slider has no step at ${m} m`); return i; };
    const tool = plaza.metres.filter(m => m <= R.max).map(at);   // the distances the tool offers in one click, as far as the slider goes
    need(tool.length > 2, 'lesson B3: the slider reaches fewer than three of the tool\'s distances');
    const start = at(R.start), twice = at(R.start * 2), thrice = at(R.start * 3), last = rings[rings.length - 1];
    const times = 2, grows = Math.round(rings[twice].km2 / rings[start].km2);
    need(grows === times * times, 'lesson B3: twice the distance does not give four times the area');
    // the shortest ring that holds more than half of what the widest ring holds: of the places, and of the residents
    const halfP = rings.findIndex(x => x.places * 2 > last.places), halfR = rings.findIndex(x => x.residents * 2 > last.residents);
    need(halfP >= 0 && halfR > halfP && halfP !== start && halfR !== start, 'lesson B3: half of the places and half of the residents are reached at the same distance, or at the distance the figure starts with');
    const u = (R.w / 2 - 8) / R.max;   // units of the drawing to a meter
    const pts = dp.filter(d => d[0] <= R.max).flatMap(([, p]) => [Math.round(R.w / 2 + (p.lng - C.lng) * kLng * u), Math.round(R.w / 2 - (p.lat - C.lat) * M_LAT * u)]);
    const w10 = walk.find(w => w.m === rings[twice].m);
    need(w10 && w10.residents < rings[twice].residents, 'lesson B3: no walk of the same distance as the ring, or the walk reaches as many residents as the ring');
    const back = tool[tool.length - 2];
    return {
      ...here, census, w: R.w, u: +u.toFixed(5), rings, pts, start, tool,
      guess: { a: start, b: twice, answer: grows, options: distinct([times, times * times, times * times * times], 'lesson B3: Guess first') },
      goals: { places: halfP, residents: halfR },
      back: { i: back, answer: rings[back].residents, options: distinct(tool.map(i => rings[i].residents).sort(up), 'lesson B3: On the real map') },
      practice: { triple: { a: start, b: thrice, answer: rings[thrice].km2, within: R.close }, bridge: { answer: 'line', i: twice, ring: rings[twice].residents, walk: w10.residents, minutes: w10.min } },
    };
  })();

  // ---- B4 How to get there: the area a walk reaches along the mapped roads, as the Walking time tool traces it, beside the ring of the same distance ----
  const network = (() => {
    const R = spec.network, cell = R.cell_m;
    // the tool traces a walk as rectangles of whole cells: here in cells, counted from the west and north edges of the widest walk
    const all = walk.flatMap(w => rings(w.g)), x0 = Math.min(...all.flat().map(p => p[0])), y1 = Math.max(...all.flat().map(p => p[1]));
    const cx = (x) => (x - x0) * kLng / cell, cy = (y) => (y1 - y) * M_LAT / cell;
    const whole = (v) => { const r = Math.round(v); need(Math.abs(v - r) < .2, 'lesson B4: a walk is no longer traced in whole cells of ' + cell + ' m'); return r; };
    const steps = walk.map(w => {
      const rects = rings(w.g).flatMap(r => { need(r.length === 5, 'lesson B4: a walk is no longer traced as rectangles'); const xs = r.map(p => cx(p[0])), ys = r.map(p => cy(p[1])); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)].map(whole); });
      const ring = sum(blocks.filter(b => away(b[0], b[1]) <= w.m).map(b => b[2]));
      return { min: w.min, m: w.m, km2: w.km2, residents: w.residents, ring_residents: ring, ring_km2: +(Math.PI * w.m * w.m / 1e6).toFixed(2), rects };
    });
    need(steps.length > 2 && steps.every(s => s.km2 < s.ring_km2 && s.residents <= s.ring_residents), 'lesson B4: a walk reaches as much as the ring of the same distance, or more');
    // the challenge: the walk that reaches the smallest share of its ring's residents, and the shortest walk that reaches as many residents as the
    // ring of the walk the figure starts with holds
    const g = R.start, pct = steps.map(s => s.residents / s.ring_residents), low = pct.indexOf(Math.min(...pct));
    need(pct.filter(x => x === pct[low]).length === 1, 'lesson B4: two walks tie for the smallest share of their ring');
    const promise = steps.findIndex(s => s.residents >= steps[g].ring_residents);
    need(g >= 0 && g < steps.length && promise > g && low !== g && low !== promise, 'lesson B4: a goal of the challenge is reached at the start, no walk reaches the residents of the ring, or one walk reaches both goals');
    const s = steps[g], share = steps.length - 2;
    return {
      ...here, census, cell, at: [+cx(C.lng).toFixed(1), +cy(C.lat).toFixed(1)], steps, mpm: steps[0].m / steps[0].min,
      guess: { i: g, answer: s.residents, options: distinct([Math.round(s.ring_residents / 5), s.residents, s.ring_residents].sort(up), 'lesson B4: Guess first') },
      start: g, goals: { low, promise },
      back: { i: g, answer: s.residents, options: distinct([steps[0].residents, s.residents, s.ring_residents, steps[steps.length - 1].residents].sort(up), 'lesson B4: On the real map') },
      practice: { share: { i: share, answer: Math.round(steps[share].residents / steps[share].ring_residents * 100), within: R.close }, larger: { answer: 'no' } },
    };
  })();

  // ---- B5 Between measurements: what the build can know. The rain gauges are read in the browser (see the head of this file) ----
  const between = (() => {
    const R = spec.between, fc = J('municipios.geojson'), heat = J('heat_surface.json'), slope = J('slope_surface.json');
    const mid = names.map(n => { const f = fc.features.find(x => x.properties.municipality === n); need(f, `lesson B5: ${n} has no outline`); const b = Study.bbox(f.geometry); return [+((b[0] + b[2]) / 2).toFixed(4), +((b[1] + b[3]) / 2).toFixed(4)]; });
    const m = Math.round(heat.pixel_m), land = Math.round(sum(names.map(n => muni[n].land_km2)));
    need(heat.cells_drawn > land, 'lesson B5: Surface heat no longer has more cells than Puerto Rico has km²');
    need(R.far > 1 && R.far * 2 < names.length && R.nearest > 1, 'lesson B5: the rules of the challenge do not fit the municipios');
    need(slope.cells_drawn > land && slope.image, 'lesson B5: Slope is no longer a layer with a value in every cell: the question on the real map must change');
    return {
      names, mid, proj: { x0: X.mm.x0, y1: X.mm.y1, s: +X.mm.s.toFixed(4) }, land_km2: land, cell_m: m, nearest: R.nearest, far: R.far,
      back: { answer: 'slope', cells: slope.cells_drawn },
      practice: { cells: { answer: Math.round(1e6 / (m * m)), side: +(1000 / m).toFixed(1), within: R.close }, trust: { answer: 'every', cells: heat.cells_drawn } },
    };
  })();

  // ---- B6 Where things concentrate: the places the map draws, counted in hexagons of the three sizes the map offers, by the map's own code ----
  const concentrate = (() => {
    const R = spec.concentrate, pp = drawn.map(p => ({ lat: p.lat, lng: p.lng })), bb = blocks.map(b => ({ lat: b[1], lng: b[0], w: b[2] }));
    const fullest = (cells, f) => cells.slice().sort((p, q) => f(q) - f(p) || (p.id < q.id ? -1 : 1));
    const sizes = R.sizes.map(km2 => {
      const bins = Hexbin.bin(pp, { area: km2 }), cells = fullest(bins.cells, c => c.n), counts = cells.map(c => c.n).sort(up), total = sum(counts);
      const br = Classify.make(counts, { method: 'quantile', k: 5 });   // the five classes of the map's own legend (drawHexes in site/js/app.js)
      let run = 0, half = 0; for (const c of cells) { run += c.n; half++; if (run * 2 >= total) break; }
      const mark = new Set(cells.slice(0, half).map(c => c.id));
      // rows of the lattice from the north, each a string from the westmost column: "." where no place fell, else the class (0 to 4), plus 5 in a hexagon of the fullest half
      const col = (c) => c.q + (c.r - (c.r & 1)) / 2, c0 = Math.min(...cells.map(col)), c1 = Math.max(...cells.map(col)), r0 = Math.min(...cells.map(c => c.r)), r1 = Math.max(...cells.map(c => c.r));
      const grid = Array.from({ length: r1 - r0 + 1 }, () => new Array(c1 - c0 + 1).fill('.'));
      for (const c of cells) grid[r1 - c.r][col(c) - c0] = String(Classify.classOf(br, c.n, 5) + (mark.has(c.id) ? 5 : 0));
      const res = fullest(Hexbin.bin(bb, { area: km2 }).cells, c => c.w), topP = new Set(cells.slice(0, R.top).map(c => c.id));
      return { km2, s: +bins.size.toFixed(4), r1, c0, rows: grid.map(r => r.join('').replace(/\.+$/, '')), cells: cells.length, places: total, max: cells[0].n, second: cells[1].n, half, one: counts.filter(x => x === 1).length,
        people: res.slice(0, R.top).filter(c => topP.has(c.id)).length };
    });
    need(sizes.every(s => s.places === drawn.length), 'lesson B6: the hexagons do not hold every place the map draws');
    // the challenge: the size where half of the places sit in the smallest share of the hexagons, and the one size where the fullest hexagon
    // holds at least `alone` times the places of the next
    const start = R.sizes.indexOf(R.start), share = sizes.map(s => s.half / s.cells), tight = share.indexOf(Math.min(...share)), far = sizes.map((s, i) => (s.max >= R.alone * s.second ? i : -1)).filter(i => i >= 0);
    need(share.filter(x => x === share[tight]).length === 1 && far.length === 1, 'lesson B6: two sizes tie for a goal of the challenge, or the fullest hexagon stands alone at none or at several');
    const alone = far[0];
    need(start >= 0 && tight !== start && alone !== start && tight !== alone, 'lesson B6: a goal of the challenge is reached at the size the figure starts with, or one size reaches both');
    const s0 = sizes[start], big = sizes.length - 1, lo = sizes.findIndex(s => s.people === Math.min(...sizes.map(x => x.people)));
    need(sizes[big].people > sizes[lo].people, 'lesson B6: the fullest hexagons for places are as often the fullest for residents at every size');
    return {
      sizes, start, census, top: R.top, ramp: Palettes.RAMPS.blue,
      guess: { answer: s0.half, options: distinct([Math.round(s0.cells / 50), s0.half, Math.round(s0.cells / 4), Math.round(s0.cells / 2)].sort(up), 'lesson B6: Guess first') },
      goals: { tight, alone }, times: R.alone,
      back: { i: big, answer: sizes[big].cells, options: distinct(sizes.map(s => s.cells).concat([sizes[big].half]).sort(up), 'lesson B6: On the real map') },
      practice: { density: { answer: +(s0.max / s0.km2).toFixed(1), within: R.close }, people: { i: big, low: lo, answer: sizes[big].people, options: distinct([...new Set(sizes.map(s => s.people).concat([0, R.top]))].sort(up), 'lesson B6: Practice 2') } },
    };
  })();

  return { count, overlay, near, network, between, concentrate };
};
