/* PR Data Observatory core: the map by region or district (decision 133, step 3b; docs/map-by.md). A shaded layer can be drawn on larger areas than the
   municipios: the 7 tourism regions of the Puerto Rico Tourism Company, the 8 senatorial districts or the 40 representative districts of the plan of 2022.
   Each area gets one value, made from its municipios with the rules of the regional and district profiles (profile_region.js, ProfRegion.agg):

     Σ   a count or a dollar total: the sum of its municipios (exact)
     ⊕   a rate whose parts are published, or a count divided by residents, homes, jobs or land: the sum of the parts over the sum of the base (exact)
     ≈   any other rate, median or level: the average of its municipios weighted by residents, by land for a share of land, or by what the figure is about, such as
         households or renters (an estimate)
     Σ* ⊕*  the same with a municipio split between districts, counted by the share of its 2020 Census residents who live in the district (an estimate)

   An area has no value when one of its municipios has none, so a sum is never short of a municipio. A view that has no meaning for an area (a percentile among
   the municipios) gives no values by area, and neither does a dataset that no sum or average of municipios can give (ProfRegion.agg.NONE).

     Core.mapby.value(E, L, y, ids, w, o)   one area's value of layer L in year y: { v, how } or null. ids: indexes of the engine's municipios; w: the part of each
                                           that counts (1, or a district's share of its residents); o: { agg (ProfRegion.agg), field (a value of municipalities.json) }
     Core.mapby.engine(E, units, o)         an engine whose places are the areas, so the legend (stack.js), the colors and the grid read them as they read the
                                           municipios. units: [{ id, name, ids, w }]; o: { noun: { count(n), word, the }, agg, field } */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('mapby', typeof window !== 'undefined' ? window : globalThis, function (root, dep) {
  'use strict';
  const MARK = { sum: 'Σ', pool: '⊕', avg: '≈', 'avg-land': '≈', 'avg-base': '≈', 'sum-split': 'Σ*', 'pool-split': '⊕*' };
  const EST = new Set(['avg', 'avg-land', 'avg-base', 'sum-split', 'pool-split']);
  const COUNT = (v) => v.type === 'count' || v.type === 'total$';

  function value(E, M, y, ids, w, o = {}) {
    const v = E.V[M.key]; if (!v || !ids.length || (o.agg && o.agg.NONE && o.agg.NONE.has(v.key))) return null;
    const wt = w || ids.map(() => 1), split = wt.some(x => x < 1), PR = E.geo.pr, raw = (yy) => E.calc({ ...M, norm: 'value' }, yy);
    const sum = (a) => { if (!a) return null; let t = 0; for (let k = 0; k < ids.length; k++) { const x = a[ids[k]]; if (x == null || !isFinite(x)) return null; t += x * wt[k]; } return t; };
    const pool = (n, d, f = 1) => { const p = sum(n), q = sum(d); return p == null || !q ? null : { v: f * p / q, how: split ? 'pool-split' : 'pool' }; };
    const base = () => { const ys = v.ys.filter(k => k <= E.base); return ys.length && y > ys[ys.length - 1] ? ys[ys.length - 1] : null; };
    if (COUNT(v)) {
      switch (M.norm) {
        case 'value': { const s = sum(raw(y)); return s == null ? null : { v: s, how: split ? 'sum-split' : 'sum' }; }
        case 'sharePR': { const a = raw(y), s = sum(a); return s == null || !a[PR] ? null : { v: 100 * s / a[PR], how: split ? 'sum-split' : 'sum' }; }
        case 'per1000': return pool(raw(y), E.pop(y), 1000);
        case 'perCapita': return pool(raw(y), E.pop(y));
        case 'perHU': return pool(raw(y), E.hu(y), 1000);
        case 'perkm2': return pool(raw(y), E.geo.area);
        case 'shareJobs': return pool(raw(y), E.jobs(y), 100);
        case 'shareOf': { const k = dep('normalize').PART[v.key]; return k ? pool(raw(y), E.arr(k, y), 100) : null; }
        case 'shareArea': return v.denom && v.denom.total ? pool(raw(y), v.denom.total, 100) : null;
        case 'lq': { const a = raw(y), j = E.jobs(y), r = pool(a, j); return r && a[PR] && j && j[PR] ? { v: r.v / (a[PR] / j[PR]), how: r.how } : null; }
        case 'change': { const b = base(), now = sum(raw(y)), was = b == null ? null : sum(raw(b)); return now == null || !was ? null : { v: 100 * (now / was - 1), how: split ? 'pool-split' : 'pool' }; }
        default: return null;
      }
    }
    if (!o.agg) return null;
    const part = new Map(ids.map((i, k) => [i, wt[k]]));
    const agg = (yy) => {   // the area's own value in year yy, in the map's dollars when they are of one year
      const W = { pop: E.calc({ key: E.denominators.pop, norm: 'value' }, E.resolve(E.denominators.pop, yy).y), field: o.field || (() => null) };
      const r = o.agg(E, v, ids, yy, W, (i) => part.get(i)); if (!r) return null;
      return { v: r.value * (v.unit === '$' && M.real ? E.cpiFactor(yy) : 1), how: r.how };
    };
    const pr = () => { const a = raw(y); return a ? a[PR] : null; };
    switch (M.norm) {
      case 'value': return agg(y);
      case 'change': {
        const b = base(), r1 = agg(y), r0 = b == null ? null : agg(b); if (!r1 || !r0) return null;
        const d = v.type === 'rate' || v.type === 'ratio' ? r1.v - r0.v : r0.v ? 100 * (r1.v / r0.v - 1) : NaN;
        return isFinite(d) ? { v: d, how: EST.has(r1.how) ? r1.how : r0.how } : null;
      }
      case 'index': { const r = agg(y), p = pr(); return r && p ? { v: 100 * r.v / p, how: r.how } : null; }
      case 'diff': { const r = agg(y), p = pr(); return r && p != null ? { v: r.v - p, how: r.how } : null; }
      default: return null;
    }
  }

  /** An engine whose places are the areas `units`, with the island last. It shares the datasets of E (their names, units and formats) and replaces what
      reads values: calc gives the areas' values of a layer, and the island's own as the municipal map has it; moe gives none (an area's margin is not drawn). */
  function make(E, units, o = {}) {
    const U = dep('engine').create(), cache = new Map();
    Object.assign(U, { V: E.V, base: E.base, year: E.year, cpi: E.cpi, cpiRef: E.cpiRef, strictYears: E.strictYears, denominators: E.denominators });
    U.geo = { ids: units.map(u => u.id), names: units.map(u => u.name), pr: units.length, area: [] };
    U.units = o.noun || null;
    U.resolve = E.resolve; U.cpiFactor = E.cpiFactor; U.moe = () => null;
    U.fmt = (L, x) => E.fmt(L, x, false);   // whole figures: with 7 to 40 areas, close limits written short ("$22K to $22K") cannot be told apart
    /** The areas' values of layer L in year y and how each was made: { a: [value of each area…, island], how: [how of each area…] }. */
    U.byArea = (L, y) => {
      const key = [L.key, L.norm, L.real ? 1 : 0, E.base, y].join('|');
      if (!cache.has(key)) {
        const isl = E.calc(L, y), rs = units.map(u => { try { return value(E, L, y, u.ids, u.w, o); } catch { return null; } });
        cache.set(key, { a: [...rs.map(r => r && isFinite(r.v) ? r.v : null), isl ? isl[E.geo.pr] : null], how: rs.map(r => r ? r.how : null) });
      }
      return cache.get(key);
    };
    U.calc = (L, y) => { const r = U.byArea(L, y); return r.a.some((x, i) => i < units.length && x != null) ? r.a : null; };
    /** The evaluations of `layers` on the areas: the period the map shows for each (evals of E), with the areas' values. */
    U.evaluateFrom = (layers, evals) => Object.fromEntries(layers.map(L => { const e = evals[L.id] || {}; return [L.id, { ...e, a: e.y == null ? null : U.calc(L, e.y) }]; }));
    return U;
  }

  return { value, engine: make, MARK, EST };
});
