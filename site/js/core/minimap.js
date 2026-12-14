/* PR Data Observatory core: small maps of the 78 municipios drawn as SVG, with no base map and no tiles: the workbench's small multiples and swipe view, and the area profiles.

     MiniMap.project(fc, names, width)   the outlines of a GeoJSON of municipios (feature property `municipality`) as SVG paths, in the order of `names`: { w, h, d: [path per place] }.
                                         A plain projection with the longitude scaled by the cosine of 18.2°N; points closer than half a unit are dropped.
     MiniMap.point(P, lat, lon)          a point on that map: [x, y]
     MiniMap.svg(P, fills, o)            one map: fills[i] is the color of place i; o = { label, titles: [text per place], strong: Set of places drawn with a dark outline, cls,
                                         hatch: Set of places hatched over their color (a less reliable value), id: a name for the hatch pattern, unique in the page,
                                         circles: [{ i, x, y, r, fill, dash }] drawn over the map (a layer of symbols) }. Each place and circle carries data-i, its index. */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);   // the other core modules, in Node or in a page
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('minimap', typeof window !== 'undefined' ? window : globalThis, function (root, dep) {
  'use strict';
  const { esc } = dep('text');
  const K = Math.cos(18.2 * Math.PI / 180);

  function project(fc, names, width = 600) {
    const rings = (g) => g.type === 'Polygon' ? g.coordinates : g.type === 'MultiPolygon' ? g.coordinates.flat() : [];
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const f of fc.features) for (const r of rings(f.geometry)) for (const [x, y] of r) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    const s = width / ((x1 - x0) * K), h = Math.ceil((y1 - y0) * s), at = new Map(names.map((n, i) => [n, i])), d = new Array(names.length).fill('');
    for (const f of fc.features) {
      const i = at.get(f.properties.municipality); if (i == null) continue;
      d[i] = rings(f.geometry).map(r => {
        let out = '', px = null, py = null;
        r.forEach(([x, y], k) => { const X = (x - x0) * K * s, Y = (y1 - y) * s; if (k && k < r.length - 1 && Math.abs(X - px) < .5 && Math.abs(Y - py) < .5) return; out += (out ? 'L' : 'M') + X.toFixed(1) + ' ' + Y.toFixed(1); px = X; py = Y; });
        return out + 'Z';
      }).join('');
    }
    return { w: width, h, d, x0, y1, s };
  }
  const point = (P, lat, lon) => [(lon - P.x0) * K * P.s, (P.y1 - lat) * P.s];

  function svg(P, fills, o = {}) {
    const strong = o.strong || new Set(), t = o.titles || [];
    const path = (i, extra) => P.d[i] ? `<path d="${P.d[i]}" fill="${fills[i] || '#EDEDED'}" data-i="${i}"${extra}>${t[i] ? `<title>${esc(t[i])}</title>` : ''}</path>` : '';
    const hid = 'mmh-' + (o.id || 'x'), hatch = [...(o.hatch || [])].filter(i => P.d[i]);
    return `<svg class="${o.cls || 'mm'}" viewBox="0 0 ${P.w} ${P.h}" role="img" aria-label="${esc(o.label || '')}" preserveAspectRatio="xMidYMid meet">`
      + (hatch.length ? `<defs><pattern id="${hid}" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="#2A2E2E" stroke-width="1.2" stroke-opacity=".6"/></pattern></defs>` : '')
      + `<g stroke="#fff" stroke-width="${o.thin ? .6 : 1}" stroke-linejoin="round">${P.d.map((_, i) => path(i, '')).join('')}</g>`
      + (hatch.length ? `<g fill="url(#${hid})" stroke="none" pointer-events="none">${hatch.map(i => `<path d="${P.d[i]}"/>`).join('')}</g>` : '')
      + (o.circles || []).map(c => `<circle cx="${c.x.toFixed(1)}" cy="${c.y.toFixed(1)}" r="${c.r.toFixed(1)}" fill="${c.fill}" fill-opacity="${c.opacity ?? .75}" stroke="${c.dash ? '#2A2E2E' : '#fff'}" stroke-width="1.2"${c.dash ? ' stroke-dasharray="3 3"' : ''} data-i="${c.i}">${t[c.i] ? `<title>${esc(t[c.i])}</title>` : ''}</circle>`).join('')
      + `<g stroke="#2A2E2E" stroke-width="2.2" stroke-linejoin="round" fill="none" pointer-events="none">${[...strong].filter(i => P.d[i]).map(i => `<path d="${P.d[i]}"/>`).join('')}</g></svg>`;   // the outline of a place picked out, over everything
  }

  return { project, point, svg };
});
