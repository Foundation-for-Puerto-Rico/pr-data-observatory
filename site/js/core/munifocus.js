/* PR Data Observatory core: one municipality in focus, and a set of municipalities to compare (docs/municipality-focus.md).

   Geometry and state only: no map library and no page. The 2D map (app.js) and the comparison page (compare.js) draw with it, and the Node tests run it
   (tests/munifocus.test.js).

     Core.munifocus.parts(geometry)            the polygons of a Polygon or MultiPolygon: [[outer, hole, ...], ...], rings as [lng, lat]
     Core.munifocus.mask(geometry)             what hides everything outside: { veil, islands }, rings as [lat, lng] for Leaflet. `veil` is one polygon, the
                                               whole world with a hole for each part of the municipality; `islands` are the holes inside a part (land that is
                                               not the municipality's), each a polygon to cover as well
     Core.munifocus.contains(geometry, lng, lat)   true when the point is inside the municipality: every part counts and a hole does not
     Core.munifocus.bounds(geometry)           [[south, west], [north, east]] of every part
     Core.munifocus.index(features)            { ids, names, byId, byName, find(text) } of municipios.geojson: GEOID is the key, the name is for people and old links
     Core.munifocus.modeOf(text), modeText(mode)   the address's mf=: '1' the municipality alone ('hide'), 's' with its surroundings ('show'), absent: no focus
     Core.munifocus.set(ids, valid)            a comparison's municipalities: known GEOIDs, each once, at most MAX
     Core.munifocus.add / remove / move / replace   the same list after one change (a new array; the list given is not changed)
     Core.munifocus.readCompare(hash, opts)    the comparison page's address as a state; writeCompare(state) the address of a state */
(function (name, root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('munifocus', typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';
  const MAX = 4, MIN = 2;   // municipalities side by side in the first release
  const WORLD = [[-89.9, -360], [-89.9, 360], [89.9, 360], [89.9, -360]];   // [lat, lng]: more than the map can show, so the veil has no edge in sight

  const parts = (g) => !g ? [] : g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : [];
  const flip = (ring) => ring.map(p => [p[1], p[0]]);

  function mask(g) {
    const ps = parts(g);
    return { veil: [WORLD, ...ps.map(p => flip(p[0]))], islands: ps.flatMap(p => p.slice(1).map(flip)), outline: ps.map(p => p.map(flip)) };
  }

  /** Ray casting on one ring ([lng, lat]); a point exactly on an edge may fall either side, which a click never notices. */
  function inRing(ring, x, y) {
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1];
      if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
    }
    return inside;
  }
  const contains = (g, lng, lat) => parts(g).some(p => inRing(p[0], lng, lat) && !p.slice(1).some(h => inRing(h, lng, lat)));

  function bounds(g) {
    let s = 90, w = 180, n = -90, e = -180;
    parts(g).forEach(p => p[0].forEach(([x, y]) => { if (y < s) s = y; if (y > n) n = y; if (x < w) w = x; if (x > e) e = x; }));
    return s > n ? null : [[s, w], [n, e]];
  }

  const plain = (s) => String(s == null ? '' : s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
  /** The municipalities of municipios.geojson by their GEOID (five digits). `find` takes a GEOID or a name, with or without accents. */
  function index(features) {
    const byId = Object.create(null), byName = Object.create(null), ids = [], names = [];
    (features || []).forEach(f => {
      const id = String(f.properties.GEOID || '').slice(0, 5), nm = f.properties.municipality; if (!/^\d{5}$/.test(id) || !nm) return;
      byId[id] = f; byName[plain(nm)] = id; ids.push(id); names.push(nm);
    });
    const find = (t) => { const s = String(t == null ? '' : t).trim(); return /^\d{5}$/.test(s) && byId[s] ? s : byName[plain(s)] || null; };
    return { ids, names, byId, byName, find, nameOf: (id) => (byId[id] ? byId[id].properties.municipality : '') };
  }

  const modeOf = (t) => (t === '1' ? 'hide' : t === 's' ? 'show' : null);
  const modeText = (m) => (m === 'hide' ? '1' : m === 'show' ? 's' : null);

  // ── The municipalities of a comparison ─────────────────────────────────────
  const known = (valid) => (id) => (Array.isArray(valid) ? valid.includes(id) : !valid || !!valid[id]);
  function set(ids, valid) {
    const ok = known(valid), out = [];
    (ids || []).forEach(id => { id = String(id); if (/^\d{5}$/.test(id) && ok(id) && !out.includes(id) && out.length < MAX) out.push(id); });
    return out;
  }
  const add = (ids, id, valid) => set([...ids, id], valid);
  const remove = (ids, id) => ids.filter(x => x !== id);
  function move(ids, id, by) {
    const i = ids.indexOf(id), j = i + by, out = ids.slice(); if (i < 0 || j < 0 || j >= ids.length) return out;
    out.splice(i, 1); out.splice(j, 0, id); return out;
  }
  /** `id` takes the place of `old`. When `id` is already in the list the two change places, so no municipality comes twice and none is lost. */
  function replace(ids, old, id) {
    const i = ids.indexOf(old), j = ids.indexOf(id), out = ids.slice(); if (i < 0 || old === id) return out;
    out[i] = id; if (j >= 0) out[j] = old; return out;
  }

  // ── The comparison page's address ──────────────────────────────────────────
  // #m=72013,72113&i=population~perkm2,poverty_pct&mi=poverty_pct&y=2022&t=overview&bm=dark&ss=1&d=1&pp=0,1
  //   m   the municipalities, in order          i   the table's indicators, each key or key~rescaling        mi  the indicator the maps are shaded by
  //   y   the reference year (absent: latest)   t   the topic the rows came from                             bm  the base map
  //   ss  1: every map at the same scale        d   1: differences from the first municipality               pp  the two shown on a phone (positions)
  const KEY = /^[A-Za-z0-9_]{1,80}$/, NORM = /^[A-Za-z0-9]{1,20}$/;
  function pairs(hash) {
    const o = Object.create(null);
    String(hash || '').replace(/^#/, '').split('&').forEach(p => { const i = p.indexOf('='); if (i < 1) return; const k = p.slice(0, i); if (!(k in o)) { try { o[k] = decodeURIComponent(p.slice(i + 1)); } catch { /* a broken % : the part is ignored */ } } });
    return o;
  }
  const indicator = (t) => { const [k, n] = String(t).split('~'); return KEY.test(k) && (n == null || NORM.test(n)) ? { key: k, norm: n || null } : null; };
  /** opts: { valid: the GEOIDs that exist, has(key): whether a dataset exists, offers(key, norm): whether it offers a rescaling }. What does not read is left out;
      the indicators left out are named in `unknown`, so the page can say so. `given`: the address has an i= part, even an empty one (every row removed). */
  function readCompare(hash, opts = {}) {
    const o = pairs(hash), has = opts.has || (() => true), offers = opts.offers || (() => true), rows = [], unknown = [];
    (o.i ? o.i.split(',') : []).forEach(t => { const r = indicator(t); if (!r || !has(r.key)) { if (t) unknown.push(String(t).slice(0, 80)); return; } if (rows.length >= 40) return; if (r.norm && !offers(r.key, r.norm)) r.norm = null; if (!rows.some(x => x.key === r.key && x.norm === r.norm)) rows.push(r); });
    const mi = o.mi ? indicator(o.mi) : null, y = /^\d{4}$/.test(o.y || '') ? +o.y : null, m = set((o.m || '').split(','), opts.valid);
    const pp = /^\d,\d$/.test(o.pp || '') ? o.pp.split(',').map(Number) : null;
    return {
      m, rows, given: 'i' in o, unknown, map: mi && has(mi.key) ? { key: mi.key, norm: mi.norm && offers(mi.key, mi.norm) ? mi.norm : null } : null, year: y,
      topic: o.t && /^[a-z0-9_-]{1,60}$/i.test(o.t) ? o.t : null, bm: o.bm && /^[a-z]{1,20}$/.test(o.bm) ? o.bm : null, same: o.ss === '1', diff: o.d === '1',
      pair: pp && pp[0] !== pp[1] && pp.every(p => p < m.length) ? pp : null,
    };
  }
  const token = (r) => r.key + (r.norm && r.norm !== 'value' ? '~' + r.norm : '');
  function writeCompare(s) {
    const out = [];
    if (s.m && s.m.length) out.push('m=' + s.m.join(','));
    if (s.rows && s.rows.length) out.push('i=' + s.rows.map(token).join(','));
    else if (s.given) out.push('i=');   // the person removed every row; an address with no i= at all is an older link, which opens with the overview
    if (s.map) out.push('mi=' + token(s.map));
    if (s.year != null) out.push('y=' + s.year);
    if (s.topic) out.push('t=' + s.topic);
    if (s.bm) out.push('bm=' + s.bm);
    if (s.same) out.push('ss=1');
    if (s.diff) out.push('d=1');
    if (s.pair) out.push('pp=' + s.pair.join(','));
    return out.length ? '#' + out.join('&') : '';
  }

  return { MAX, MIN, WORLD, parts, mask, contains, bounds, index, plain, modeOf, modeText, set, add, remove, move, replace, readCompare, writeCompare };
});
