// The lessons of "Judge a map" and "Take it further" that the visitor does (HANDOFF decision 137, step 5; docs/learn.md, "Lessons you do"): for
// each of C1 to C3, D1 and D2, the values its figure needs and the right answer of every question it asks, computed from the published data files
// with the map's own code where the map has code for it. learn_src/figures.js calls this and learn.py writes each lesson's part to
// site/js/learn_do_<id>_data.js. Nothing here is a typed answer: a number in this file is a size of a drawing or a wrong choice offered beside the
// right one; the registry (figures.judge) gives the tolerances and the limits of the challenges. An answer that is a word and not a number stands
// behind a need() where the data or the tool's own code can show it.
'use strict';

module.exports = function (spec, X) {
  const { Study, Classify, Palettes, Hexbin, Stats, Reliability, names, hs, yr, muni, barrios, places, ab } = X;
  const need = (ok, what) => { if (!ok) throw new Error(what); };
  const distinct = (a, what) => { if (new Set(a).size !== a.length) throw new Error(`${what}: the choices are not all different (${a.join(', ')})`); return a; };
  const up = (p, q) => p - q, r1 = (v) => +v.toFixed(1), r2 = (v) => +v.toFixed(2), N = names.length;
  const series = (k) => hs.vars.find(v => v.key === k).years[yr].slice(0, N), AB = Object.fromEntries(ab.vars.map(v => [v.key, v]));
  const P = barrios.features.map(f => f.properties), at = new Map(ab.geo.ids.map((g, i) => [g, i])), M = new Map(names.map((n, i) => [n, i]));
  const counted = places.filter(p => (p.confidence || 0) >= 0.5 && p.type !== 'Places of Worship'), drawn = counted.filter(p => isFinite(p.lat) && isFinite(p.lng));
  const pov = series('poverty_pct'), deg = series('bachelors_pct');
  need(pov.every(v => v != null) && deg.every(v => v != null), 'lessons C1 and C2: a municipio has no poverty rate or no share with a degree');
  need(AB.poverty_pct.years[yr] && AB.median_hh_income.years[yr], 'lessons C1 to C3: the barrios\' survey file has another newest year than the municipios\'');

  // ---- C1 The size of the area: one survey figure by municipio and by barrio, and the fullest area at three sizes ----
  const areasize = (() => {
    const R = spec.areasize, v = AB.poverty_pct.years[yr], m = AB.poverty_pct.moe[yr];
    // each municipio's barrios whose rate the map does not mark as less reliable (Core.reliability), so a gap is not the noise of a small sample.
    // A rate published with no margin is left out too: the map has nothing to judge it by, and the 13 barrios at 100% are the case (2020-2024).
    // The page gets the rates alone, in order: no barrio is named
    const by = names.map(() => []); let kept = 0;
    for (const p of P) { const i = at.get(p.geoid); if (i == null || v[i] == null || m[i] == null || Reliability.isUnreliable(v[i], m[i])) continue; by[M.get(p.municipality)].push(v[i]); kept++; }
    by.forEach(a => a.sort(up));
    const hi = Math.max(...pov), lo = Math.min(...pov), all = by.flat(), above = all.filter(x => x > hi).length, below = all.filter(x => x < lo).length;
    need(above > 0 && below > 0, 'lesson C1: the barrios no longer run past the municipios at both ends');
    const s = pov.slice().sort(up), middle = N % 2 ? s[(N - 1) / 2] : (s[N / 2 - 1] + s[N / 2]) / 2;
    // the challenge: municipios below the middle one with a barrio above the highest municipio; municipios whose barrios are close to each other
    const idx = names.map((_, i) => i), hides = idx.filter(i => pov[i] < middle && by[i].length && by[i][by[i].length - 1] > hi);
    const even = idx.filter(i => by[i].length >= R.even_n && by[i][by[i].length - 1] - by[i][0] <= R.even);
    need(hides.length > 1 && even.length > 1 && hides.length + even.length < N / 2 && !hides.some(i => even.includes(i)), 'lesson C1: a goal of the challenge cannot be reached, or nearly any municipio reaches it');
    // the fullest areas for tourism places on each km², at the three sizes the map has
    const top = (rows) => rows.sort((p, q) => q.v - p.v || (p.name < q.name ? -1 : 1)).slice(0, R.top);
    const bins = Hexbin.bin(drawn.map(p => ({ lat: p.lat, lng: p.lng })), { area: R.hex });
    // a hexagon has no name: it is given by the municipio most of its places are in
    const inCell = (m, id) => { const c = Hexbin.bin(drawn.filter(p => p.municipality === m).map(p => ({ lat: p.lat, lng: p.lng })), { area: R.hex }).cells.find(x => x.id === id); return c ? c.n : 0; };
    const hexMuni = (id) => names.map(m => [inCell(m, id), m]).sort((p, q) => q[0] - p[0] || (p[1] < q[1] ? -1 : 1))[0][1];
    const tops = {
      muni: top(names.map(n => ({ name: n, n: muni[n].assets, v: muni[n].assets_per_km2 }))),
      barrio: top(P.map(p => ({ name: p.barrio, of: p.municipality, n: p.assets, v: p.assets_per_km2 }))),
      hex: top(bins.cells.map(c => ({ name: c.id, n: c.n, v: r1(c.n / bins.km2) }))).map(h => ({ of: hexMuni(h.name), n: h.n, v: h.v })),
    };
    need(new Set([tops.muni[0].name, tops.barrio[0].of, tops.hex[0].of]).size > 1, 'lesson C1: the fullest area is in the same municipio at every size: the lesson\'s text must change');
    const br = Classify.make(s, { method: 'quantile', k: Palettes.RAMPS.blue.length }), k = Palettes.RAMPS.blue.length, cls = pov.map(x => Classify.classOf(br, x, k));   // the link's map: five classes by quantiles, for the year shown
    const b = hides.slice().sort((p, q) => cls[p] - cls[q] || by[q][by[q].length - 1] - by[p][by[p].length - 1] || p - q)[0];
    const a = R.example.people, e = R.example.rates, mean = r1(a.reduce((t, n, i) => t + n * e[i], 0) / a.reduce((t, n) => t + n, 0));
    need(a[0] !== a[1] && mean !== (e[0] + e[1]) / 2, 'lesson C1: the worked example gives the plain average of the two rates');
    return {
      year: +yr, window: ab.notes.windows[ab.notes.windows.length - 1], names, rates: pov, by, kept, lo, hi, low: Math.min(...all), high: Math.max(...all), above, below, middle: r1(middle),
      blank: P.length - kept, tops, hex: R.hex, even_n: R.even_n, even: R.even,
      goals: { hides, even },
      guess: { answer: above, options: distinct([0, Math.round(above / 5), above, above * 3].sort(up), 'lesson C1: Guess first') },
      back: { i: b, classes: k, answer: cls[b] },
      practice: { mean: { people: a, rates: e, plain: (e[0] + e[1]) / 2, answer: mean, within: R.close }, fit: { answer: 'barrio' } },
    };
  })();

  // ---- C2 Two patterns that match: degrees against poverty, with the correlation the map's workbench computes ----
  const cause = (() => {
    const R = spec.cause, c = Stats.correlation(deg, pov, N), bd = AB.bachelors_pct.years[yr], bp = AB.poverty_pct.years[yr], cb = Stats.correlation(bd, bp, bd.length);
    const without = names.map((_, i) => r2(Stats.correlation(deg.map((x, j) => (j === i ? null : x)), pov, N).r)), r = r2(c.r);
    need(c.r < 0 && cb.r < 0 && Math.abs(cb.r) < Math.abs(c.r), 'lesson C2: the two measures no longer move in opposite directions, or the barrios no longer agree less than the municipios');
    // the challenge, on the correlation as the page writes it: one municipio whose absence makes it stronger, one that makes it weaker
    const step = (i) => Math.round((Math.abs(without[i]) - Math.abs(r)) * 100), idx = names.map((_, i) => i);
    const stronger = idx.filter(i => step(i) >= R.moves), weaker = idx.filter(i => step(i) <= -R.moves);
    need(stronger.length && weaker.length && stronger.length + weaker.length < N / 4, 'lesson C2: a goal of the challenge cannot be reached, or too many municipios reach it');
    const pts = []; bd.forEach((x, i) => { if (x != null && bp[i] != null) pts.push(Math.round(x), Math.round(bp[i])); });
    need(pts.length === 2 * cb.n, 'lesson C2: the barrios drawn are not the barrios counted');
    // the two-color map: three groups of each dataset, cut as the map cuts them (E.gridBreaks: quantiles of three)
    const k = Palettes.BIVARIATE.length, third = (a) => { const br = Classify.make(a.slice().sort(up), { method: 'quantile', k }); return a.map(x => Classify.classOf(br, x, k)); };
    const a = third(pov), d = third(deg), box = (p, q) => idx.filter(i => a[i] === p && d[i] === q).length, both = box(k - 1, k - 1), mid = box(1, 1), many = box(k - 1, 0), few = box(0, k - 1);
    need(both > 0 && both < Math.min(many, few), 'lesson C2: the box high in both is empty, or no longer the exception: the question on the real map must change');
    const poor = idx.slice().sort((p, q) => pov[q] - pov[p])[0];
    return {
      year: +yr, names, deg, pov, r, without, n: c.n, barrio: { r: r2(cb.r), n: cb.n, pts }, moves: r2(R.moves / 100), goals: { stronger, weaker },
      guess: { answer: r, options: distinct([r, 0, -r], 'lesson C2: Guess first') },
      back: { answer: both, corner: many, options: distinct([...new Set([both, mid, few, many])].sort(up), 'lesson C2: On the real map') },
      practice: { third: { answer: 'heat' }, people: { i: poor, rate: pov[poor], answer: Math.round(100 - pov[poor]), within: R.close } },
    };
  })();

  // ---- C3 What a map leaves out: the tourism places counted and not drawn, and the barrios with no published income, by municipio ----
  const leftout = (() => {
    const R = spec.leftout, inc = AB.median_hh_income.years[yr], held = places.filter(p => p.withheld), n = names.map(() => 0), off = names.map(() => 0), bar = names.map(() => 0), none = names.map(() => 0);
    need(held.length && held.every(p => !('lat' in p) && !('name' in p)), 'lesson C3: a withheld listing has a point or a name');
    for (const p of counted) { const i = M.get(p.municipality); need(i != null, 'lesson C3: a counted place has no municipio'); n[i]++; if (!isFinite(p.lat)) off[i]++; }
    need(names.every((m, i) => n[i] === muni[m].assets), 'lesson C3: places.json and municipalities.json count different places');
    for (const p of P) { const i = M.get(p.municipality), j = at.get(p.geoid); bar[i]++; if (j == null || inc[j] == null) none[i]++; }
    const idx = names.map((_, i) => i), privacy = idx.filter(i => off[i] * R.one_in_places >= n[i]), blank = idx.filter(i => none[i] * R.one_in_barrios >= bar[i]), whole = idx.filter(i => !off[i]);
    need(privacy.length > 1 && blank.length > 1 && whole.length > 1 && privacy.length < N / 4 && blank.length < N / 4, 'lesson C3: a goal of the challenge cannot be reached, or too many municipios reach it');
    need(privacy.every(i => off[i] >= X.limits.min_shown), 'lesson C3: a municipio reaches the first goal with a count too small to give');
    // a small count is never given as a number, as in the map's own Count my points (MIN_SHOWN): the page gets -1 for it
    const least = X.limits.min_shown, shown = off.map(x => (x > 0 && x < least ? -1 : x)), cls = (v) => { const s = v.filter(x => x > 0).sort(up), br = Classify.make(s, { method: 'quantile', k: 4 }); return v.map(x => (x === 0 ? 0 : 1 + Classify.classOf(br, x, 4))).join(''); };
    const b = idx.filter(i => off[i] >= least && n[i] < 1000).sort((p, q) => off[q] / n[q] - off[p] / n[p] || p - q)[0], sum = off.reduce((t, x) => t + x, 0), w = held.length;
    const reasons = {}; for (const p of held) reasons[p.withheld] = (reasons[p.withheld] || 0) + 1;
    return {
      window: ab.notes.windows[ab.notes.windows.length - 1], names, ramp: Palettes.RAMPS.blue, least, total: n, off: shown, barrios: bar, none,
      cls: { places: cls(off.map((x, i) => x / n[i])), income: cls(none.map((x, i) => x / bar[i])) },
      all: { counted: counted.length, off: sum, barrios: P.length, none: none.reduce((t, x) => t + x, 0), withheld: w, rentals: reasons.holiday_rental || 0, address: reasons.address || 0, whole: whole.length },
      goals: { privacy, blank, one_in_places: R.one_in_places, one_in_barrios: R.one_in_barrios },
      guess: { answer: w, options: distinct([0, Math.round(w / 20), w, w * 10], 'lesson C3: Guess first') },
      back: { i: b, points: n[b] - off[b], answer: off[b], options: distinct([0, off[b], n[b] - off[b], n[b]].sort(up), 'lesson C3: On the real map') },
      practice: { why: { answer: { rental: 'privacy', income: 'suppression', parcels: 'license' } }, blank: { answer: 'blank' } },
    };
  })();

  // ---- D1 Bring your own data: small files of points, read by the tool's own reader (Core.study.points) ----
  const owndata = (() => {
    const R = spec.owndata, big = P.slice().sort((p, q) => q.assets - p.assets || (p.barrio < q.barrio ? -1 : 1)).slice(0, R.rows);
    // the rows: the middle of the box around the outline of each of the barrios with the most tourism places
    const rows = big.map(p => { const b = Study.bbox(barrios.features.find(f => f.properties === p).geometry); return [p.barrio, ((b[1] + b[3]) / 2).toFixed(3), ((b[0] + b[2]) / 2).toFixed(3)]; });
    const read = (text, name) => { const r = Study.points(text, name); return r.error ? { error: r.error } : { rows: r.rows, points: r.pts.length, outside: r.outside, bad: r.bad }; };
    const csv = (head, body, sep) => [head, ...body].map(r => r.join(sep || ',')).join('\n');
    // the file of the figure: the names of its columns, the minus sign of its longitudes and the order of its numbers, each right or wrong
    const states = {};
    for (const cols of ['named', 'other']) for (const sign of ['minus', 'none']) for (const order of ['right', 'swapped']) {
      const body = rows.map(([n, y, x]) => { const lon = sign === 'minus' ? x : x.replace('-', ''); return order === 'right' ? [n, y, lon] : [n, lon, y]; });
      const text = csv(cols === 'named' ? ['name', 'lat', 'lon'] : ['name', 'north', 'east'], body);
      states[[cols, sign, order].join(' ')] = { text, ...read(text, 'points.csv') };
    }
    const good = states['named minus right'];
    for (const s of Object.values(states)) need(s.error ? s.error === 'columns' : !s.bad, 'lesson D1: the tool gives another answer than the lesson has words for');
    need(good.points === rows.length && Object.entries(states).every(([k, s]) => k === 'named minus right' || !s.points) && states['other minus right'].error === 'columns', 'lesson D1: the tool no longer reads the right file, or it reads one with a fault');
    // four more files, to sort by whether the tool counts their points
    const pt = (r) => ({ type: 'Feature', properties: { name: r[0] }, geometry: { type: 'Point', coordinates: [+r[2], +r[1]] } }), [y0, x0] = [+rows[0][1], +rows[0][2]], d = .01;
    const ring = [[x0, y0], [+(x0 + d).toFixed(3), y0], [+(x0 + d).toFixed(3), +(y0 + d).toFixed(3)], [x0, y0]];
    const fc = (f) => `{ "type": "FeatureCollection", "features": [\n${f.map(x => '  ' + JSON.stringify(x)).join(',\n')} ] }`;
    const files = [
      { key: 'comma', name: 'lugares.csv', text: csv(['nombre', 'latitud', 'longitud'], rows.map(([n, y, x]) => [n, y.replace('.', ','), x.replace('.', ',')]), ';') },
      { key: 'address', name: 'offices.csv', text: csv(['name', 'municipio'], big.map(p => [p.barrio, p.municipality])) },
      { key: 'points', name: 'stops.geojson', text: fc([pt(rows[0]), pt(rows[1])]) },
      { key: 'area', name: 'project.geojson', text: fc([{ type: 'Feature', properties: { name: rows[0][0] }, geometry: { type: 'Polygon', coordinates: [ring] } }]) },
    ].map(f => ({ ...f, ...read(f.text, f.name) }));
    const answer = Object.fromEntries(files.map(f => [f.key, f.points > 0 ? 'yes' : 'no']));
    need(new Set(Object.values(answer)).size === 2, 'lesson D1: the tool counts the points of every sample file, or of none');
    const area = Study.parse(files[3].text); need(area.areas.length === 1, 'lesson D1: Study areas does not read the sample file with an area');
    const L = X.limits;   // the tools' own limits, read by learn.py from their code (fig_owndata)
    return {
      states, start: ['named', 'minus', 'right'], broken: ['other', 'none', 'swapped'], files: files.map(f => ({ key: f.key, name: f.name })), limits: L,
      guess: { answer: 'browser' },
      back: { answer: L.max_points, options: distinct([L.max_areas, L.max_points / 100, L.max_points, L.max_points * 10].sort(up), 'lesson D1: On the real map') },
      practice: { files: { answer }, few: { n: L.min_shown - 2, answer: 'fewer' } },
    };
  })();

  // ---- D2 From the observatory to QGIS: the parts of a barrio's code, and a layer taken to another program ----
  const qgis = (() => {
    const R = spec.qgis, fc = barrios, first = {}, n = {};
    need(!('crs' in fc) && fc.features.every(f => { const b = Study.bbox(f.geometry); return b[0] > -180 && b[2] < 0 && b[1] > 0 && b[3] < 90; }), 'lesson D2: the barrios file is no longer in degrees of longitude and latitude');
    for (const p of P) { n[p.municipality] = (n[p.municipality] || 0) + 1; const t = first[p.municipality]; if (!t || p.assets > t.assets || (p.assets === t.assets && p.geoid < t.geoid)) first[p.municipality] = p; }
    const [S, C, F] = R.digits, ids = P.map(p => p.geoid);   // the digits of a state, of a municipio and of a barrio
    need(ids.every(g => g.length === F) && new Set(ids).size === ids.length && new Set(ids.map(g => g.slice(0, S))).size === 1, 'lesson D2: a barrio\'s code is no longer its own, or has another length');
    for (const m of names) need(ids.filter(g => g.slice(0, C) === first[m].geoid.slice(0, C)).length === n[m], `lesson D2: the first digits of the code do not name ${m} alone`);
    const start = names.indexOf(P.slice().sort((p, q) => q.assets - p.assets)[0].municipality);
    const far = P.filter(p => p.municipality !== names[start]).sort((p, q) => q.assets - p.assets || (p.geoid < q.geoid ? -1 : 1)), b = far[0];
    const lat = (fc.features.reduce((t, f) => { const x = Study.bbox(f.geometry); return [Math.min(t[0], x[1]), Math.max(t[1], x[3])]; }, [90, 0])).reduce((t, v) => t + v, 0) / 2;
    const ky = R.lat_m / 1000, kx = R.lng_m / 1000 * Math.cos(lat * Math.PI / 180);
    return {
      names, barrios: names.map(m => [first[m].barrio, first[m].geoid, n[m]]), all: P.length, digits: R.digits, start, epsg: R.epsg, crs: R.crs,
      guess: { answer: 'degrees' },
      steps: { answer: ['download', 'open', 'project', 'area', 'divide'], start: ['area', 'download', 'divide', 'open', 'project'] },   // each needs the one before it; none starts in its place
      back: { barrio: b.barrio, municipality: b.municipality, answer: b.assets, options: distinct([b.sfha, b.assets, far[1].assets, first[names[start]].assets].sort(up), 'lesson D2: On the real map') },
      practice: { degree: { answer: kx < ky ? 'shorter' : 'longer', lat: r1(ky), lng: r1(kx) }, join: { digits: C, answer: ids.filter(g => names.some(m => first[m].geoid.slice(0, C) === g)).length, options: distinct([0, N, P.length], 'lesson D2: Practice 2') } },
    };
  })();

  return { areasize, cause, leftout, owndata, qgis };
};
