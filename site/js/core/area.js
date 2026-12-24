/* PR Data Observatory core: which places are inside a chosen area (docs/regions.md, "Count only this area"). The area is the one picked in the Region menu
   (core/regionfilter.js): a planning or tourism region, one municipio, or a legislative district of the plan of 2022.

     region, municipio   by the municipio each place carries (geoid): the same municipio every other count of the place uses
     district            a municipio that is whole in one representative district gives its places to it. In a municipio divided between districts a place goes to
                         the district whose polygon holds it; a place that no district of its municipio holds (on the coast, or at a line) goes to the nearest
                         of them. So each place is in one district, and the districts add up to the island

   Pure functions: no page, no download. js/points.js lends the files.

     Core.area.make(region, files)   { id, ids, split, has(feature) }: region from regionfilter's region(); files { features (legislative_districts.geojson),
                                     districts (the list of data/geo/districts.json) }, needed for a district only. split: the codes of its divided municipios */
(function (name, root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('area', typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';
  const codeOf = (f) => String((f.properties || {}).geoid || '').slice(0, 5);
  const polygons = (g) => (g.type === 'MultiPolygon' ? g.coordinates : [g.coordinates]);
  function inRing(x, y, r) { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const [a, b] = r[i], [p, q] = r[j]; if ((b > y) !== (q > y) && x < (p - a) * (y - b) / (q - b) + a) c = !c; } return c; }
  const inside = (x, y, g) => polygons(g).some(p => inRing(x, y, p[0]) && !p.slice(1).some(h => inRing(x, y, h)));
  /** The squared distance from a point to the nearest edge, with longitudes shortened as they are at that latitude. */
  function edge2(x, y, g) {
    const k = Math.cos(y * Math.PI / 180); let best = Infinity;
    for (const p of polygons(g)) for (const r of p) for (let i = 1; i < r.length; i++) {
      const ax = (r[i - 1][0] - x) * k, ay = r[i - 1][1] - y, dx = (r[i][0] - r[i - 1][0]) * k, dy = r[i][1] - r[i - 1][1], n = dx * dx + dy * dy;
      const t = n ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / n)) : 0, ex = ax + t * dx, ey = ay + t * dy; best = Math.min(best, ex * ex + ey * ey);
    }
    return best;
  }
  /** The representative districts of each municipio: code → [n]. */
  function housesOf(districts) { const m = new Map(); for (const d of districts || []) if (d.kind === 'house') for (const i of d.ids) m.set(i, [...(m.get(i) || []), d.n]); return m; }
  /** The representative district of a place, or null when its municipio is unknown. */
  function houseOf(f, houses, shapes) {
    const c = houses.get(codeOf(f)); if (!c) return null; if (c.length === 1) return c[0];
    const [x, y] = f.geometry.coordinates, hit = c.find(n => shapes.get(n) && inside(x, y, shapes.get(n)));
    return hit != null ? hit : c.filter(n => shapes.get(n)).map(n => [n, edge2(x, y, shapes.get(n))]).sort((a, b) => a[1] - b[1])[0][0];
  }
  function make(region, files) {
    if (!region.district) { const ids = new Set(region.ids); return { id: region.id, ids, split: new Set(), has: (f) => ids.has(codeOf(f)) }; }
    const houses = housesOf(files.districts), shapes = new Map(files.features.map(f => [f.properties.n, f.geometry])), d = region.district, seen = new WeakMap();
    const mine = (n) => (d.n ? n === d.n : Math.ceil(n / 5) === d.s);   // senatorial district k holds representative districts 5k-4 to 5k
    const ids = new Set(), split = new Set();
    for (const [c, ns] of houses) if (ns.some(mine)) { ids.add(c); if (!ns.every(mine)) split.add(c); }
    return { id: region.id, ids, split, has(f) { if (!seen.has(f)) { const n = ids.has(codeOf(f)) ? houseOf(f, houses, shapes) : null; seen.set(f, n != null && mine(n)); } return seen.get(f); } };
  }
  return { make, inside };
});
