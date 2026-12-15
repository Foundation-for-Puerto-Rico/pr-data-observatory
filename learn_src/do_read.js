// The lessons of "Read a map" that the visitor does (HANDOFF decision 137, step 3; docs/learn.md, "Lessons you do"): for each of A1, A2, A3, A5, A6
// and A7, the values its figure needs and the right answer of every question it asks, computed from the published data files with the map's own
// code where the map has code for it. learn_src/figures.js calls this and learn.py writes each lesson's part to site/js/learn_do_<id>_data.js.
// Nothing here is a typed answer: a number in this file is a size of a drawing, a tolerance, or a wrong choice offered beside the right one.
'use strict';
const fs = require('fs'), path = require('path'), zlib = require('zlib');

module.exports = function (site, spec, X) {
  const J = (f) => JSON.parse(fs.readFileSync(path.join(site, 'data', f), 'utf8'));
  const { Study, Classify, Palettes, MiniMap, Reliability, names, hs, yr, muni, barrios, places, ab, lng, lat } = X;
  const distinct = (a, what) => { if (new Set(a).size !== a.length) throw new Error(`${what}: the choices are not all different (${a.join(', ')})`); return a; };
  const need = (ok, what) => { if (!ok) throw new Error(what); };
  const by = (f) => (p, q) => f(p) - f(q);
  const M_LAT = 110574, mLng = (la) => 111320 * Math.cos(la * Math.PI / 180);   // the flat projection of the map's own tools (Core.study.ring)
  const rings = (g) => (g.type === 'Polygon' ? g.coordinates : g.coordinates.flat());
  const counted = places.filter(p => (p.confidence || 0) >= 0.5 && p.type !== 'Places of Worship');   // the map's own basis for tourism places
  const drawn = counted.filter(p => isFinite(p.lat) && isFinite(p.lng));
  const B = barrios.features.map(f => ({ p: f.properties, g: f.geometry, box: Study.bbox(f.geometry) }));
  const inBarrio = (x, y, list) => (list || B).find(b => x >= b.box[0] && x <= b.box[2] && y >= b.box[1] && y <= b.box[3] && Study.inside(b.g, x, y));

  // a polygon ring cut to a box (Sutherland-Hodgman), so a small drawing carries only what it shows
  function clip(ring, x0, y0, x1, y1) {
    const edges = [[(p) => p[0] >= x0, (a, b) => [x0, a[1] + (b[1] - a[1]) * (x0 - a[0]) / (b[0] - a[0])]], [(p) => p[0] <= x1, (a, b) => [x1, a[1] + (b[1] - a[1]) * (x1 - a[0]) / (b[0] - a[0])]],
      [(p) => p[1] >= y0, (a, b) => [a[0] + (b[0] - a[0]) * (y0 - a[1]) / (b[1] - a[1]), y0]], [(p) => p[1] <= y1, (a, b) => [a[0] + (b[0] - a[0]) * (y1 - a[1]) / (b[1] - a[1]), y1]]];
    let out = ring;
    for (const [inside, cut] of edges) {
      const src = out; out = [];
      for (let i = 0; i < src.length; i++) {
        const a = src[(i + src.length - 1) % src.length], b = src[i];
        if (inside(b)) { if (!inside(a)) out.push(cut(a, b)); out.push(b); } else if (inside(a)) out.push(cut(a, b));
      }
      if (!out.length) break;
    }
    return out;
  }
  const d1 = (v) => String(+v.toFixed(1));
  const toPath = (pts, close) => { let s = '', px = null, py = null; pts.forEach(([x, y], k) => { if (k && Math.abs(x - px) < .5 && Math.abs(y - py) < .5) return; s += (s ? 'L' : 'M') + d1(x) + ' ' + d1(y); px = x; py = y; }); return s + (close ? 'Z' : ''); };
  /** The outlines of some barrios on a flat drawing of w by h, with the point (lng0, lat0) at its center and `mpp` meters to a unit: one path each, cut to the drawing. */
  function sketch(list, lng0, lat0, w, h, mpp) {
    const k = mLng(lat0), Xp = (x) => w / 2 + (x - lng0) * k / mpp, Yp = (y) => h / 2 - (y - lat0) * M_LAT / mpp, pad = 6;
    const d = list.map(b => rings(b.g).map(r => clip(r.map(([x, y]) => [Xp(x), Yp(y)]), -pad, -pad, w + pad, h + pad)).filter(r => r.length > 2).map(r => toPath(r, true)).join(''));
    return { Xp, Yp, d };
  }

  // ---- A1 Layers and shapes: how each of four real layers draws its things, a real piece of the four around the plaza, and the map's drawing order ----
  const heat = J('heat_surface.json');
  /** The way a layer draws its things, read from its published file: 'point', 'line', 'area' or 'grid'. */
  const kindOf = (file) => {
    const g = J(file);
    if (Array.isArray(g.size) && g.pixel_m) return 'grid';   // an image of equal cells
    const types = new Set((g.features ? g.features.map(f => f.geometry && f.geometry.type) : g.map(p => (isFinite(p.lat) ? 'Point' : null))).filter(Boolean).map(t => t.replace('Multi', '')));
    need(types.size === 1, `${file}: a layer of more than one kind of shape (${[...types].join(', ')})`);
    return { Point: 'point', LineString: 'line', Polygon: 'area' }[[...types][0]];
  };
  /** The pixels of an 8-bit indexed PNG (surface_image.py writes the heat image so: index 0 has no value, 1..N are the steps of the stored range). */
  function png8(file) {
    const b = fs.readFileSync(path.join(site, 'data', file)), idat = []; let i = 8, w = 0, h = 0;
    while (i < b.length) {
      const n = b.readUInt32BE(i), t = b.toString('latin1', i + 4, i + 8);
      if (t === 'IHDR') { w = b.readUInt32BE(i + 8); h = b.readUInt32BE(i + 12); need(b[i + 16] === 8 && b[i + 17] === 3 && b[i + 20] === 0, `${file}: not an 8-bit indexed image`); }
      else if (t === 'IDAT') idat.push(b.subarray(i + 8, i + 8 + n));
      i += 12 + n;
    }
    const raw = zlib.inflateSync(Buffer.concat(idat)), px = new Uint8Array(w * h);
    for (let y = 0; y < h; y++) {
      const f = raw[y * (w + 1)], o = y * (w + 1) + 1;
      for (let x = 0; x < w; x++) {
        const a = x ? px[y * w + x - 1] : 0, u = y ? px[(y - 1) * w + x] : 0, c = x && y ? px[(y - 1) * w + x - 1] : 0;
        let p = 0;
        if (f === 1) p = a; else if (f === 2) p = u; else if (f === 3) p = (a + u) >> 1;
        else if (f === 4) { const q = a + u - c, pa = Math.abs(q - a), pb = Math.abs(q - u), pc = Math.abs(q - c); p = pa <= pb && pa <= pc ? a : pb <= pc ? u : c; }
        px[y * w + x] = (raw[o + x] + p) & 255;
      }
    }
    return { w, h, px };
  }
  const shapes = (() => {
    const S = spec.shapes, streams = J('streams.geojson');
    const files = { places: 'places.json', streams: 'streams.geojson', barrios: 'barrios.geojson', surfheat: 'heat_surface.json' };
    const n = { places: drawn.length, streams: streams.features.length, barrios: B.length, surfheat: heat.cells_drawn };
    const layers = Object.keys(files).map(k => ({ key: k, kind: kindOf(files[k]), n: n[k] }));
    distinct(layers.map(l => l.kind), 'lesson A1: the four layers');
    distinct(layers.map(l => l.n), 'lesson A1: the sizes of the four layers');
    const most = layers.slice().sort((p, q) => q.n - p.n)[0];
    // the order the map draws them in, bottom first: the panes of site/js/app.js; a layer that names no pane is drawn in Leaflet's own (lines and
    // areas in its overlay pane, markers in its marker pane, which Leaflet puts above every pane the map adds here)
    const app = fs.readFileSync(path.join(site, 'js', 'app.js'), 'utf8'), pm = /const panes = \{([^}]*)\}/.exec(app);
    need(pm, 'lesson A1: site/js/app.js no longer lists its panes');
    const pane = Object.fromEntries(pm[1].split(',').map(s => s.split(':').map(t => t.trim())).map(([k, z]) => [k, +z]));
    const LEAFLET = { overlay: 400, marker: 600 };   // Leaflet's own panes (its reference, "Map panes")
    need(pane.surfheat < pane.barrios && pane.barrios < LEAFLET.overlay, 'lesson A1: the map no longer draws Surface heat under the barrios, or the barrios under its lines');
    const z = { surfheat: pane.surfheat, barrios: pane.barrios, streams: LEAFLET.overlay, places: LEAFLET.marker };
    const order = Object.keys(z).sort(by(k => z[k]));
    // a real piece of the four layers, around the plaza the lesson's map link opens on
    const w = S.w, h = S.h, mpp = S.mpp, k = mLng(lat), box = [lng - w / 2 * mpp / k, lat - h / 2 * mpp / M_LAT, lng + w / 2 * mpp / k, lat + h / 2 * mpp / M_LAT];
    const hit = (b) => b[0] <= box[2] && b[2] >= box[0] && b[1] <= box[3] && b[3] >= box[1];
    const near = B.filter(b => hit(b.box)), sk = sketch(near, lng, lat, w, h, mpp);
    const areas = sk.d.map((d, i) => [d, near[i].p.barrio]).filter(a => a[0]);
    const lines = [];
    for (const f of streams.features) {
      let run = [];
      const c = f.geometry.coordinates, flush = () => { if (run.length > 1) lines.push(toPath(run, false)); run = []; };
      for (let i = 0; i < c.length; i++) {
        const seg = i ? hit([Math.min(c[i - 1][0], c[i][0]), Math.min(c[i - 1][1], c[i][1]), Math.max(c[i - 1][0], c[i][0]), Math.max(c[i - 1][1], c[i][1])]) : false;
        if (seg) { if (!run.length) run.push([sk.Xp(c[i - 1][0]), sk.Yp(c[i - 1][1])]); run.push([sk.Xp(c[i][0]), sk.Yp(c[i][1])]); } else flush();
      }
      flush();
    }
    const points = drawn.filter(p => p.lng >= box[0] && p.lng <= box[2] && p.lat >= box[1] && p.lat <= box[3]).map(p => [Math.round(sk.Xp(p.lng)), Math.round(sk.Yp(p.lat))]);
    // the cells of Surface heat in the piece: each cell's own value, from the image the map draws (the steps of its stored range)
    const img = png8(heat.image), [bw, bs, be, bn] = heat.bounds, st = heat.stored, mercY = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360));
    need(img.w === heat.size[0] && img.h === heat.size[1], 'lesson A1: the heat image is not the size its file says');
    const invY = (my) => (2 * Math.atan(Math.exp(my)) - Math.PI / 2) * 180 / Math.PI, my0 = mercY(bs), my1 = mercY(bn);
    const colLng = (c) => bw + c / img.w * (be - bw), rowLat = (r) => invY(my1 - r / img.h * (my1 - my0));
    const c0 = Math.floor((box[0] - bw) / (be - bw) * img.w), c1 = Math.ceil((box[2] - bw) / (be - bw) * img.w);
    const r0 = Math.floor((my1 - mercY(box[3])) / (my1 - my0) * img.h), r1 = Math.ceil((my1 - mercY(box[1])) / (my1 - my0) * img.h);
    const value = (s) => st.low + (s - 1) / (st.steps - 1) * (st.high - st.low);
    const vals = [];
    for (let r = r0; r < r1; r++) for (let c = c0; c < c1; c++) { const s = img.px[r * img.w + c]; vals.push(s ? value(s) : null); }
    const have = vals.filter(v => v != null), lo = Math.min(...have), hi = Math.max(...have), K = heat.scale.stops.length;
    need(have.length > vals.length / 2 && hi > lo, 'lesson A1: the piece of Surface heat around the plaza has too few cells with a value');
    const cls = vals.map(v => (v == null ? '.' : String(Math.min(K - 1, Math.floor((v - lo) / (hi - lo) * K))))).join('');
    const grid = { x: +sk.Xp(colLng(c0)).toFixed(1), y: +sk.Yp(rowLat(r0)).toFixed(1), cw: +((sk.Xp(colLng(c1)) - sk.Xp(colLng(c0))) / (c1 - c0)).toFixed(2), ch: +((sk.Yp(rowLat(r1)) - sk.Yp(rowLat(r0))) / (r1 - r0)).toFixed(2),
      cols: c1 - c0, rows: r1 - r0, cls, colors: heat.scale.stops, lo: +lo.toFixed(1), hi: +hi.toFixed(1), cell_m: Math.round(heat.pixel_m) };
    need(areas.length > 1 && lines.length && points.length > 5, `lesson A1: the piece around the plaza holds ${areas.length} barrios, ${lines.length} streams and ${points.length} places`);
    // six other layers to sort, each kind read from the layer's own file
    const sort = S.sort.map(([key, file]) => ({ key, kind: kindOf(file) }));
    need(new Set(sort.map(s => s.kind)).size === 4, 'lesson A1: the layers to sort do not cover the four kinds');
    return {
      layers, order, cells: { across: heat.size[0], down: heat.size[1], m: Math.round(heat.pixel_m) },
      guess: { answer: most.key, times: Math.floor(most.n / layers.find(l => l.key === 'places').n) },
      map: { w, h, km: +(w * mpp / 1000).toFixed(1), areas, lines, points, grid },
      back: { answer: order[0] },
      practice: { sort: { items: sort.map(s => s.key), answer: Object.fromEntries(sort.map(s => [s.key, s.kind])) }, river: { answer: layers.find(l => l.key === 'streams').kind } },
    };
  })();

  // ---- A2 What a shape knows: the rows of one municipio's barrios, and a join by name beside a join by GEOID ----
  const AB = Object.fromEntries(ab.vars.map(v => [v.key, v]));
  const attributes = (() => {
    const top = B.slice().sort((p, q) => q.p.assets - p.p.assets || (p.p.barrio < q.p.barrio ? -1 : 1))[0].p;   // the barrio with the most tourism places, as the lesson's text
    const mine = B.filter(b => b.p.municipality === top.municipality).sort((p, q) => (p.p.barrio < q.p.barrio ? -1 : 1));
    const same = {};
    for (const b of B) (same[b.p.barrio] = same[b.p.barrio] || []).push(b.p.municipality);
    const pop = AB.acs_population.years[yr], at = Object.fromEntries(ab.geo.ids.map((id, i) => [id, i]));
    const rows = mine.map(b => ({ name: b.p.barrio, geoid: b.p.geoid, km2: b.p.km2, assets: b.p.assets, sfha: b.p.sfha, lodging: b.p.lodging, residents: pop[at[b.p.geoid]],
      same: same[b.p.barrio].length, where: same[b.p.barrio].filter(m => m !== top.municipality).sort() }));
    need(rows.every(r => r.residents != null), 'lesson A2: a barrio of the municipio has no row in the survey file');
    const shared = rows.filter(r => r.same > 1);
    need(shared.length && shared.length < rows.length, `lesson A2: ${shared.length} of the ${rows.length} barrios of ${top.municipality} share their name; the challenge needs some and not all`);
    const mm = MiniMap.project({ features: mine.map(b => ({ geometry: b.g, properties: { municipality: b.p.geoid } })) }, mine.map(b => b.p.geoid), spec.attributes.w);
    const nNames = Object.values(same).filter(l => l.length > 1).length, nShared = B.filter(b => same[b.p.barrio].length > 1).length;
    const topName = Object.entries(same).sort((p, q) => q[1].length - p[1].length || (p[0] < q[0] ? -1 : 1))[0];
    // which column names one barrio only: the one with as many different values as there are barrios
    const cols = { barrio: 'barrio', municipality: 'municipality', geoid: 'geoid', km2: 'km2' };
    const diff = Object.fromEntries(Object.entries(cols).map(([k, f]) => [k, new Set(B.map(b => b.p[f])).size]));
    const keys = Object.keys(diff).filter(k => diff[k] === B.length);
    need(keys.length === 1, `lesson A2: ${keys.length} columns of the barrios layer name one barrio only (one expected)`);
    const joined = new Set(ab.geo.ids.filter(id => B.some(b => b.p.geoid === id))).size, fields = Object.keys(top).length, acs = ab.vars.length;
    need(joined === B.length && ab.geo.ids.length === B.length, 'lesson A2: the survey file and the barrios layer do not hold the same barrios');
    const topBox = B.find(b => b.p.geoid === top.geoid).box;
    return {
      municipality: top.municipality, top: top.barrio, window: ab.notes.windows[ab.notes.windows.length - 1], map: { w: mm.w, h: mm.h, d: mm.d }, rows,
      barrios: B.length, names: { shared: nNames, barrios: nShared, top: topName[0], top_n: topName[1].length, municipios: names.length },
      guess: { answer: nNames, options: distinct([topName[1].length, names.length, nNames, nShared].sort((p, q) => p - q), 'lesson A2: Guess first') },
      // what the box of that barrio on the real map says ("157 in flood hazard area"), beside three other figures of its row
      back: { answer: top.sfha, options: distinct([Math.round(top.assets_per_km2), top.lodging, top.sfha, top.assets].sort((p, q) => p - q), 'lesson A2: On the real map'), per_km2: Math.round(top.assets_per_km2), lodging: top.lodging, assets: top.assets,
        lat: +((topBox[1] + topBox[3]) / 2).toFixed(4), lng: +((topBox[0] + topBox[2]) / 2).toFixed(4) },
      practice: {
        key: { answer: keys[0], different: diff },
        rows: { answer: joined, options: distinct([fields + acs, joined, joined + ab.geo.ids.length].sort((p, q) => p - q), 'lesson A2: Practice 2'), columns: fields + acs, fields, acs, stacked: joined + ab.geo.ids.length },
      },
    };
  })();

  // ---- A3 How shapes relate: a point moved along a real line, across the edge two barrios share and past the drawn coast ----
  const segM = (px, py, a, b2) => {   // meters from a point to a segment, on the flat projection at the point's latitude
    const k = mLng(py), ax = (a[0] - px) * k, ay = (a[1] - py) * M_LAT, bx = (b2[0] - px) * k, by2 = (b2[1] - py) * M_LAT, dx = bx - ax, dy = by2 - ay, L = dx * dx + dy * dy;
    const t = L ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / L)) : 0;
    return Math.hypot(ax + t * dx, ay + t * dy);
  };
  const toOutline = (x, y, list) => { let best = Infinity; for (const b of list) for (const r of rings(b.g)) for (let i = 1; i < r.length; i++) { const d = segM(x, y, r[i - 1], r[i]); if (d < best) best = d; } return best; };
  const relations = (() => {
    const R = spec.relations, top = B.slice().sort((p, q) => q.p.assets - p.p.assets)[0];
    // the line: the meridian through the middle of the barrio with the most tourism places, from inside its neighbor, across the edge the two
    // share, to past the drawn coast. Found by walking the meridian in steps and then halving each step where what holds the point changes.
    const x = (top.box[0] + top.box[2]) / 2, step = R.step_m / M_LAT, around = B.filter(b => b.box[0] <= x && b.box[2] >= x);
    const who = (y) => { const b = inBarrio(x, y, around); return b ? b.p.geoid : ''; };
    const refine = (ya, yb) => { const a = who(ya); for (let i = 0; i < 40; i++) { const m = (ya + yb) / 2; if (who(m) === a) ya = m; else yb = m; } return (ya + yb) / 2; };
    const dir = R.toward === 'north' ? 1 : -1, y0 = (top.box[1] + top.box[3]) / 2;
    need(who(y0) === top.p.geoid, 'lesson A3: the middle of the barrio is not inside its outline');
    let y = y0, coast = null, edge = null;
    for (let i = 0; i < 2000 && coast == null; i++) { const n = y + dir * step; if (who(n) === '') coast = refine(y, n); else if (who(n) !== top.p.geoid) throw new Error('lesson A3: the line meets another barrio before the coast'); y = n; }
    y = y0;
    for (let i = 0; i < 2000 && edge == null; i++) { const n = y - dir * step; if (who(n) !== top.p.geoid) { need(who(n) !== '', 'lesson A3: behind the barrio the line meets no other barrio'); edge = refine(y, n); } y = n; }
    need(coast != null && edge != null, 'lesson A3: the line finds no coast or no shared edge');
    const other = B.find(b => b.p.geoid === who(edge - dir * 2 / M_LAT));
    need(other && other.p.geoid !== top.p.geoid, 'lesson A3: no second barrio behind the shared edge');
    const span = Math.abs(coast - edge) * M_LAT, lead = span * R.lead, past = R.past_m;
    const from = edge - dir * lead / M_LAT, to = coast + dir * past / M_LAT, N = R.stops;
    const ys = Array.from({ length: N + 1 }, (_, i) => from + (to - from) * i / N).filter(v => Math.abs(v - edge) * M_LAT > 1 && Math.abs(v - coast) * M_LAT > 1).concat([edge, coast]).sort((p, q) => dir * (p - q));
    // the drawing: north up, the line down its middle
    const total = Math.abs(to - from) * M_LAT, h = R.h, w = R.w, mpp = total / (h - 2 * R.pad), midY = (from + to) / 2;
    const shown = B.filter(b => b.box[0] <= x + w / 2 * mpp / mLng(midY) && b.box[2] >= x - w / 2 * mpp / mLng(midY) && b.box[1] <= Math.max(from, to) + R.pad * mpp / M_LAT && b.box[3] >= Math.min(from, to) - R.pad * mpp / M_LAT);
    const sk = sketch(shown, x, midY, w, h, mpp), keep = shown.map((b, i) => i).filter(i => sk.d[i]);
    const idx = (geoid) => keep.findIndex(i => shown[i].p.geoid === geoid);
    const stops = ys.map(v => {
      const base = { y: +sk.Yp(v).toFixed(1) };
      if (v === edge) return { ...base, s: 'edge', a: idx(top.p.geoid), b: idx(other.p.geoid) };
      if (v === coast) return { ...base, s: 'coast', a: idx(top.p.geoid) };
      const g = who(v);
      return g ? { ...base, s: 'in', a: idx(g) } : { ...base, s: 'out', m: Math.round(Math.abs(v - coast) * M_LAT), near: Math.round(toOutline(x, v, shown)) };
    });
    need(stops.every(s => s.a !== -1 && s.b !== -1), 'lesson A3: a barrio on the line is not in the drawing');
    need(stops[0].s === 'in' && stops[0].a === idx(other.p.geoid) && stops[stops.length - 1].s === 'out', 'lesson A3: the line does not start inside the second barrio and end past the coast');
    // the counted places, as the build placed them
    const loose = drawn.filter(p => !p.barrio), noPoint = counted.filter(p => !isFinite(p.lat) && !p.barrio).length, inB = counted.filter(p => p.barrio).length;
    need(inB + loose.length + noPoint === counted.length, 'lesson A3: the counted places do not add up');
    const gaps = loose.map(p => toOutline(p.lng, p.lat, B.filter(b => Math.abs(b.box[1] - p.lat) < .05 || Math.abs(b.box[3] - p.lat) < .05 || (b.box[1] <= p.lat && b.box[3] >= p.lat)).filter(b => b.box[0] - .05 <= p.lng && b.box[2] + .05 >= p.lng))).sort((p, q) => p - q);
    // which municipios touch the one with the most barrios: outlines closer than a few meters at several of their corners
    const MU = J('municipios.geojson').features.map(f => ({ n: f.properties.municipality, g: f.geometry, box: Study.bbox(f.geometry) }));
    const per = {}; for (const b of B) per[b.p.municipality] = (per[b.p.municipality] || 0) + 1;
    const most = Object.entries(per).sort((p, q) => q[1] - p[1] || (p[0] > q[0] ? -1 : 1))[0][0], me = MU.find(m => m.n === most), pad = .002;
    const touches = MU.filter(m => m !== me && m.box[0] <= me.box[2] + pad && m.box[2] >= me.box[0] - pad && m.box[1] <= me.box[3] + pad && m.box[3] >= me.box[1] - pad).filter(m => {
      let close = 0;
      for (const r of rings(m.g)) for (const pt of r) { if (pt[0] < me.box[0] - pad || pt[0] > me.box[2] + pad || pt[1] < me.box[1] - pad || pt[1] > me.box[3] + pad) continue; if (toOutline(pt[0], pt[1], [me]) <= R.touch_m && ++close >= R.touch_corners) return true; }
      return false;
    }).map(m => m.n).sort();
    need(touches.length > 2, `lesson A3: ${most} touches ${touches.length} municipios`);
    // a region of three municipios: the one with the most barrios and its two neighbors with the fewest residents; its rate weighted by residents, as
    // Build my region estimates a rate, beside the plain average of the three
    const pov = hs.vars.find(v => v.key === 'poverty_pct').years[yr], rate = (n) => pov[names.indexOf(n)], res = (n) => muni[n].population_2020;
    const three = [most].concat(touches.slice().sort((p, q) => res(p) - res(q)).slice(0, 2));
    const weighted = +(three.reduce((t, n) => t + rate(n) * res(n), 0) / three.reduce((t, n) => t + res(n), 0)).toFixed(1), plain = +(three.reduce((t, n) => t + rate(n), 0) / 3).toFixed(1);
    const highest = +Math.max(...three.map(rate)).toFixed(1);
    // the municipio whose barrios leave the most of its places out
    const sumB = {}; for (const b of B) sumB[b.p.municipality] = (sumB[b.p.municipality] || 0) + b.p.assets;
    const gap = names.map(n => [n, muni[n].assets - sumB[n]]).sort((p, q) => q[1] - p[1] || (p[0] < q[0] ? -1 : 1))[0];
    need(gap[1] > 0 && gap[1] === counted.filter(p => p.municipality === gap[0] && !p.barrio).length, `lesson A3: ${gap[0]} and its barrios differ by something other than its places in no barrio`);
    return {
      names: keep.map(i => shown[i].p.barrio), municipality: top.p.municipality, map: { w, h, d: keep.map(i => sk.d[i]), x: +sk.Xp(x).toFixed(1) }, stops,
      first: top.p.barrio, second: other.p.barrio, span_m: Math.round(span),
      places: { counted: counted.length, in_barrio: inB, loose: loose.length, no_point: noPoint, median_m: Math.round(gaps[Math.floor((gaps.length - 1) / 2)]) },
      guess: { answer: loose.length, options: distinct([0, noPoint, loose.length, Math.round(counted.length / 10)].sort((p, q) => p - q), 'lesson A3: Guess first'), share: +(loose.length / counted.length * 100).toFixed(1) },
      back: { name: most, answer: touches.length, list: touches, options: distinct([touches.length - 2, touches.length - 1, touches.length, touches.length + 1], 'lesson A3: On the real map') },
      practice: {
        region: { names: three, rates: three.map(rate), residents: three.map(res), answer: weighted, plain, highest, options: distinct([weighted, plain, highest].sort((p, q) => p - q), 'lesson A3: Practice 1') },
        left: { name: gap[0], count: muni[gap[0]].assets, in_barrios: sumB[gap[0]], answer: gap[1] },
      },
    };
  })();

  // ---- A5 Counts and rates: the tourism places of the municipios as a count, per 1,000 residents and per km² of land ----
  const cut5 = (vals) => { const pool = vals.filter(v => v != null).sort((p, q) => p - q), br = Classify.make(pool, { method: 'quantile', k: 5 }); return vals.map(v => (v == null ? '.' : String(Classify.classOf(br, v, 5)))).join(''); };
  const rates = (() => {
    const R = spec.rates;
    // per 1,000 residents and per km² as the map's own layer works them out (Core.normalize: the count over the residents of the newest year of the
    // population dataset, kept to three decimals; the count over the land of municipalities.json), so the lesson and the map it opens agree
    const popVar = hs.vars.find(v => v.key === 'population'), py = String(Math.max(...Object.keys(popVar.years).map(Number))), pop = popVar.years[py].slice(0, names.length);
    need(+py === hs.latest.pop && pop.every(v => v > 0), 'lesson A5: the newest year of the population dataset is not the one its file names, or a municipio has no residents');
    const PER = 1000;   // the map's rate: for each 1,000 residents
    const rows = names.map((n, i) => { const m = muni[n]; return [m.assets, pop[i], +(m.assets / pop[i] * PER).toFixed(3), m.land_km2, +(m.assets / m.land_km2).toFixed(3)]; });
    const rank = (c) => { const o = names.map((_, i) => i).sort((p, q) => rows[q][c] - rows[p][c] || (names[p] < names[q] ? -1 : 1)); const r = []; o.forEach((i, k) => { r[i] = k + 1; }); return { o, r }; };
    const C = rank(0), P = rank(2), K = rank(4), TOP = R.top;
    const down = names.map((_, i) => i).filter(i => C.r[i] <= TOP && P.r[i] > TOP), up = names.map((_, i) => i).filter(i => P.r[i] <= TOP && C.r[i] > TOP);
    need(down.length && up.length, 'lesson A5: no municipio leaves the top by count or enters it per 1,000 residents: the challenge cannot be done');
    const guess = distinct([C.o[0], C.o[1], P.o[0], P.o[1]], 'lesson A5: Guess first');
    // one municipio to work a rate out by hand: the one in the middle by residents
    const mid = names.map((_, i) => i).sort((p, q) => rows[p][1] - rows[q][1])[Math.floor(names.length / 2)];
    // what a map of a count of people mostly shows: the residents aged 65 and over (the survey's share times the residents), beside all residents and beside the share
    const old = hs.vars.find(v => v.key === 'age65_pct'), share = (old.years[py] || []).slice(0, names.length);
    need(share.length === names.length && share.every(v => v != null), 'lesson A5: a municipio has no share of older residents in the year of its residents');
    const older = names.map((_, i) => share[i] / 100 * rows[i][1]);
    const top = (a) => new Set(names.map((_, i) => i).sort((p, q) => a[q] - a[p]).slice(0, TOP)), both = (s, t) => [...s].filter(i => t.has(i)).length;
    const tOlder = top(older), withPeople = both(tOlder, top(rows.map(r => r[1]))), withShare = both(tOlder, top(share)), withLand = both(tOlder, top(rows.map(r => r[3])));
    const like = [['people', withPeople], ['share', withShare], ['land', withLand]].sort((p, q) => q[1] - p[1]);
    need(like[0][1] > like[1][1], 'lesson A5: the count of older residents follows two of the three maps equally');
    const cls = { count: cut5(rows.map(r => r[0])), per1000: cut5(rows.map(r => r[2])), perkm2: cut5(rows.map(r => r[4])) };
    const fall = down.slice().sort((p, q) => P.r[q] - P.r[p])[0];
    need(cls.count[fall] !== cls.per1000[fall], 'lesson A5: the municipio that falls furthest keeps its class');
    return {
      names, rows, per: PER, residents_year: +py, top: TOP, cls, ramp: Palettes.RAMPS.blue,
      guess: { answer: P.o[0], options: guess.slice().sort((p, q) => (names[p] < names[q] ? -1 : 1)) },
      // on the real map: of the municipios in the top by count, the one that falls furthest per 1,000 residents, and the class it is in there
      back: { i: fall, answer: +cls.per1000[fall], classes: Palettes.RAMPS.blue.length },
      practice: {
        work: { i: mid, answer: +rows[mid][2].toFixed(1), within: R.close },
        older: { answer: like[0][0], with_people: withPeople, with_share: withShare, with_land: withLand, age: +/\d+/.exec(old.label)[0] },
      },
    };
  })();

  // ---- A6 How old, how sure: how many areas stay at each limit on the margin of error, and whether one estimate is really above another ----
  const sure = (() => {
    const R = spec.sure, pov = hs.vars.find(v => v.key === 'poverty_pct'), mv = pov.years[yr].slice(0, names.length), mm = pov.moe[yr].slice(0, names.length);
    const bv = AB.poverty_pct.years[yr], bm = AB.poverty_pct.moe[yr], iv = AB.median_hh_income.years[yr], im = AB.median_hh_income.moe[yr], bp = AB.acs_population.years[yr];
    const over = (v, m, share) => v != null && m != null && m > 0 && (v === 0 || m / Math.abs(v) > share);   // Core.reliability.isUnreliable, at any share
    const rule = Reliability.MOE_SHARE;
    need([[10, 3.1], [10, 3], [0, 1], [10, 0]].every(([v, m]) => over(v, m, rule) === Reliability.isUnreliable(v, m)), 'lesson A6: the rule here is not the map\'s own');
    const have = (a) => a.filter(v => v != null).length, flagged = (v, m, s) => v.filter((x, i) => over(x, m[i], s)).length;
    const nb = have(bv), nm = have(mv), limits = [];
    for (let p = R.min; p <= R.max; p += R.step) limits.push({ pct: p, muni: nm - flagged(mv, mm, p / 100), barrio: nb - flagged(bv, bm, p / 100) });
    const at = limits.find(l => l.pct === Math.round(rule * 100));
    need(at, 'lesson A6: the limits offered do not include the map\'s own');
    const half = limits.find(l => l.barrio > nb / 2);
    need(half && at.barrio <= nb / 2, 'lesson A6: the goal of the challenge cannot be reached, or is reached before the visitor does anything');
    // two municipios: is the first really above the second? The Census Bureau's test for two estimates, at the 90% confidence of its margins
    const apart = (i, j) => Math.abs(mv[i] - mv[j]) > Math.hypot(mm[i], mm[j]);
    const order = names.map((_, i) => i).sort((p, q) => mv[q] - mv[p]);
    let close = 0, far = 0;
    for (let i = 0; i < names.length; i++) for (let j = i + 1; j < names.length; j++) { if (apart(i, j)) far++; else close++; }
    need(close && far && apart(order[0], order[order.length - 1]), 'lesson A6: every pair of municipios is apart, or none is, or the highest and the lowest are not');
    const fb = flagged(bv, bm, rule), fm = flagged(mv, mm, rule), fi = flagged(iv, im, rule), none = bv.length - nb;
    // a barrio with few residents, to read a margin: the one at the tenth of the barrios with the fewest residents (as the lesson's figure had)
    const small = bv.map((v, i) => [bp[i], i]).filter(t => bv[t[1]] != null && t[0]).sort((p, q) => p[0] - q[0] || p[1] - q[1]);
    const s = small[Math.floor(small.length / 10)][1], sb = B.find(b => b.p.geoid === ab.geo.ids[s]);
    const med = (a) => { const o = a.filter(v => v != null).sort((p, q) => p - q); return o[Math.floor((o.length - 1) / 2)]; };
    const mr = med(names.map(n => muni[n].population_2020)), br = med(bp);
    need(mr > br, 'lesson A6: the municipios do not have more residents than the barrios');
    return {
      window: ab.notes.windows[ab.notes.windows.length - 1], year: +yr, rule: Math.round(rule * 100), limits, n: { muni: nm, barrio: nb }, names, rate: mv, moe: mm, first: order[0], last: order[order.length - 1],
      guess: { answer: fb, options: distinct([Math.round(nb * fm / nm), Math.round(nb / 4), fb, nb].sort((p, q) => p - q), 'lesson A6: Guess first'), muni: fm, as_muni: Math.round(nb * fm / nm), quarter: Math.round(nb / 4) },
      goal: { more_than: Math.floor(nb / 2), at: half.pct },
      back: { answer: fm, options: distinct([fm, none, fi, fb].sort((p, q) => p - q), 'lesson A6: On the real map'), barrio: fb, none, income: fi },
      practice: {
        low: { barrio: sb.p.barrio, municipality: sb.p.municipality, residents: bp[s], rate: bv[s], moe: bm[s], answer: +(bv[s] - bm[s]).toFixed(1), high: +Math.min(100, bv[s] + bm[s]).toFixed(1), within: R.close },
        why: { answer: 'answers', muni: mr, barrio: br },
      },
    };
  })();

  // ---- A7 Several layers at once: a color, a second color (the grid of nine) and circles, on the municipios ----
  const stack = (() => {
    const R = spec.stack, G = Palettes.BIVARIATE, k = G.length;
    const pov = hs.vars.find(v => v.key === 'poverty_pct').years[yr].slice(0, names.length), deg = hs.vars.find(v => v.key === 'bachelors_pct').years[yr].slice(0, names.length);
    const CENSUS = 'population_2020', res = names.map(n => muni[n][CENSUS]), adults = /\d+/.exec(hs.vars.find(v => v.key === 'bachelors_pct').label);
    need(pov.every(v => v != null) && deg.every(v => v != null) && adults, 'lesson A7: a municipio has no poverty rate or no share with a degree, or the dataset no longer says the age of its adults');
    // three groups of each, as the map cuts a grid (E.gridBreaks: quantiles of three)
    const third = (vals) => { const pool = vals.slice().sort((p, q) => p - q), br = Classify.make(pool, { method: 'quantile', k }); return { cls: vals.map(v => Classify.classOf(br, v, k)), edges: br.edges.map(e => +e.toFixed(1)) }; };
    const a = third(pov), b = third(deg), counts = Array.from({ length: k }, () => new Array(k).fill(0));
    names.forEach((_, i) => { counts[b.cls[i]][a.cls[i]]++; });
    const flat = counts.flat(), max = Math.max(...flat), min = Math.min(...flat);
    need(max > min, 'lesson A7: every box of the grid holds the same number of municipios');
    // the lesson says that two corners are full and two almost empty: the corners where one dataset is high and the other low hold more than the other two
    need(Math.min(counts[0][k - 1], counts[k - 1][0]) > 2 * Math.max(counts[0][0], counts[k - 1][k - 1]), 'lesson A7: poverty and degrees no longer fill two opposite corners of the grid: the lesson\'s text about the corners must change');
    // how much of a municipio a filled circle would hide: the circle's area beside the municipio's own, both on the small map
    const P = MiniMap.project(J('municipios.geojson'), names, R.w), perKm = P.s / (M_LAT / 1000), biggest = Math.max(...res);
    const r = res.map(v => Math.max(R.r_min, R.r_max * Math.sqrt(v / biggest)));
    const at = names.map((n, i) => { const m = muni[n]; return [Math.PI * r[i] * r[i] / (m.land_km2 * perKm * perKm), i]; });
    const hidden = at.filter(t => t[0] > R.hidden).length, worst = at.slice().sort((p, q) => q[0] - p[0])[0][1];
    // where each circle sits: the middle of the municipio's box
    const MU = J('municipios.geojson').features, xy = names.map(n => { const f = MU.find(x => x.properties.municipality === n), bx = Study.bbox(f.geometry); return MiniMap.point(P, (bx[1] + bx[3]) / 2, (bx[0] + bx[2]) / 2).map(v => +v.toFixed(1)); });
    const five = Palettes.RAMPS.blue.length;
    return {
      year: +yr, census: +/\d+/.exec(CENSUS)[0], adults: +adults[0], names, poverty: pov, degrees: deg, residents: res, cls5: cut5(pov), cls5b: cut5(deg), ramp_b: Palettes.RAMPS.green, a: a.cls.join(''), b: b.cls.join(''), edges: { poverty: a.edges, degrees: b.edges }, ramp: Palettes.RAMPS.blue, grid: G, circle: Palettes.SYMBOLS[0],
      r: r.map(v => +v.toFixed(1)), xy, counts, max, min,
      guess: { answer: k * k, options: distinct([k, k + k, k * k, five * five], 'lesson A7: Guess first'), groups: k, classes: five },
      back: { answer: counts[0][k - 1], options: distinct([...new Set([counts[0][k - 1], counts[k - 1][0], counts[k - 1][k - 1], counts[0][0]])].sort((p, q) => p - q), 'lesson A7: On the real map'), counts: { poor_few: counts[0][k - 1], rich_many: counts[k - 1][0], poor_many: counts[k - 1][k - 1], rich_few: counts[0][0] } },
      practice: { ninth: { answer: Math.round(names.length / (k * k)), within: R.close }, hollow: { answer: hidden > 0 ? 'cover' : 'none', hidden, worst } },
    };
  })();

  return { shapes, attributes, relations, rates, sure, stack };
};
