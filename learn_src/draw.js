// Small helpers the Learn build's Node scripts share (learn_src/do_read.js, learn_src/do_ask.js): the flat projection of the map's own tools,
// and how a real outline becomes a small drawing. Nothing here reads a file.
'use strict';
const M_LAT = 110574, mLng = (la) => 111320 * Math.cos(la * Math.PI / 180);   // meters to a degree, as Core.study.ring measures
const rings = (g) => (g.type === 'Polygon' ? g.coordinates : g.coordinates.flat());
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
/** An SVG path through the points; a point closer than `near` units to the one before it is left out (half a unit unless given). */
const toPath = (pts, close, near = .5) => { let s = '', px = null, py = null; pts.forEach(([x, y], k) => { if (k && Math.abs(x - px) < near && Math.abs(y - py) < near) return; s += (s ? 'L' : 'M') + d1(x) + ' ' + d1(y); px = x; py = y; }); return s + (close ? 'Z' : ''); };
module.exports = { M_LAT, mLng, rings, clip, d1, toPath };
