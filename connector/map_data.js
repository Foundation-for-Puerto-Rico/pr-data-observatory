// What the connector's show_map tool draws (README.md, "show_map"): every dataset the map can shade by municipio, exactly as the 2D map shades it when a link names it.
// The values, the denominators, the classes, the colors and the flags all come from the site's own engine (site/js/core), so nothing is decided twice.
// bundle_data.sh writes it beside the connector's data at each publish: node connector/map_data.js > connector/data/map_data.json
'use strict';
const fs = require('fs'), path = require('path'), R = require('../tests/ask_runtime');
const core = (n) => require(path.join(R.ROOT, 'site', 'js', 'core', n + '.js'));
const reliability = core('reliability'), palettes = core('palettes'), classify = core('classify');
const E = R.engine(), PR = E.geo.pr;

const bundle = (f) => R.spanish(fs.readFileSync(path.join(R.ROOT, 'site', 'i18n', f), 'utf8'));
const ES = { ...bundle('es.map.js'), ...bundle('es.map.economy.js') };
const put = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => v && k in v ? v[k] : m);
/** fn() in both languages: the engine asks the page for T, Tn and the language. */
function both(fn) {
  const out = {};
  for (const lang of ['en', 'es']) {
    globalThis.I18N = { lang }; globalThis.T = R.makeT(lang, ES);
    globalThis.Tn = (n, one, other, v) => { const s = lang === 'es' && ES[one], w = Array.isArray(s) ? s : s ? [s, s] : [one, other]; return put(n === 1 ? w[0] : w[1], { n, ...v }); };
    out[lang] = fn();
  }
  return out;
}

/** One dataset under the view a new shaded layer starts with, or under `norm` when a dataset of the catalog is that view of it. */
function layer(key, norm) {
  const v = E.V[key], L = E.makeLayer(key, 'fill', norm ? { norm } : {}), o = E.out(L), raw = L.norm !== 'value' && { ...L, norm: 'value' };
  if (L.level === 'barrio') return null;   // a dataset with barrio values only (WCRP) has nothing to shade by municipio
  const years = {};
  for (const y of v.ys) {
    const a = E.calc(L, y); if (!a || !a.slice(0, PR).some(x => x != null && isFinite(x))) continue;
    const ev = { y, a }, rel = reliability.assess(E, L, ev), b = E.breaks(L, y), round = (x) => x == null || !isFinite(x) ? null : +x.toPrecision(7);
    years[y] = {
      period: both(() => E.period(v, y)), values: a.map(round), ...(raw ? { published: v.years[y] } : {}),
      classes: a.slice(0, PR).map(x => classify.classOf(b, x)), flagged: rel.flagged.flatMap((f, i) => f ? [i] : []),
      notes: both(() => reliability.notes(E, L, ev).map(n => n.label)),
    };
  }
  const ys = Object.keys(years); if (!ys.length) return null;
  const y = +ys[ys.length - 1], b = E.breaks(L, y), cols = b.div ? palettes.diverging(L.ramp) : E.ramp(L);   // one set of classes for every year (L.fixed), or a dataset with one year only
  const f = (x) => E.fmt(L, x, true), at = (k) => b.center + k * b.span;
  const labels = both(() => b.div
    ? [T('below {v}', { v: f(at(-.5)) }), T('{from} to {to}', { from: f(at(-.5)), to: f(at(-.1)) }), T('near {v}', { v: f(at(0)) }), T('{from} to {to}', { from: f(at(.1)), to: f(at(.5)) }), T('above {v}', { v: f(at(.5)) })]
    : cols.map((_, i) => classify.single(b, i) ? f(b.edges[i]) : T('{from} to {to}', { from: f(b.edges[i]), to: f(b.edges[i + 1]) })));
  return {
    link: `${key}.f${norm ? '.' + norm : ''}`, dated: !v.static, plain: !!v.plain, title: both(() => E.title(L, y)),
    format: { unit: o.unit || '', decimals: o.d ?? 0, suffix: both(() => E.out(L).suffix || '') }, ...(raw ? { published_format: { unit: v.unit || '', decimals: v.d ?? 0 } } : {}),
    legend: cols.map((color, i) => ({ class: i, color, en: labels.en[i], es: labels.es[i] })).filter(c => !classify.hidden(b, c.class)),
    no_value: both(() => T(v.noValue || 'No data')), cautions: both(() => reliability.cautions(v).map(c => c.text)), years,
  };
}

/** The municipios as outlines on a 900-unit wide drawing, small enough to travel with the view. Mona lies outside the frame, as on the site's small maps. */
function shapes() {
  const W = 900, X0 = -67.3, X1 = -65.2, Y0 = 18.54, Y1 = 17.87, k = Math.cos(18.2 * Math.PI / 180), s = W / ((X1 - X0) * k), by = {};
  for (const f of JSON.parse(fs.readFileSync(path.join(R.ROOT, 'site', 'data', 'municipios.geojson'), 'utf8')).features) {
    const polys = f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates, rings = [];
    for (const ring of polys.flat()) {
      const pts = ring.map(([x, y]) => [+((x - X0) * k * s).toFixed(1), +((Y0 - y) * s).toFixed(1)]);
      if (Math.max(...pts.map(p => p[0])) < 0) continue;
      const out = [pts[0]]; for (const p of pts) { const q = out[out.length - 1]; if (Math.abs(p[0] - q[0]) + Math.abs(p[1] - q[1]) >= 1.2) out.push(p); }
      if (out.length > 3) rings.push(out);
    }
    by[f.properties.GEOID] = rings;
  }
  return { width: W, height: Math.ceil((Y0 - Y1) * s), rings: E.geo.ids.slice(0, PR).map(id => by[id]) };
}

const layers = {};
for (const v of E.list()) { const l = layer(v.key); if (l) layers[v.key] = l; }
layers.assets_per_1000_residents = layer('tourism_places', 'per1000');   // two catalog datasets that the map shows as views of tourism_places
layers.assets_per_km2 = layer('tourism_places', 'perkm2');
process.stdout.write(JSON.stringify({ names: E.geo.names.slice(0, PR), ids: E.geo.ids.slice(0, PR), no_value_color: palettes.NOVAL, shapes: shapes(), layers }));
