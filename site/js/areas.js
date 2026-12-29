/* PR Data Observatory: the layers drawn by census tract, hexagon, ZIP code or subbarrio in the Insights of the 2D map (docs/workspace.md, "Tracts and hexagons").

   These layers have a value per area and none per municipio, so the engine (js/core/) does not know them. This script reads the file the layer already loaded
   (js/facilities.js) and the measure its legend shows: it downloads nothing and estimates nothing. It adds no areas up: a tract or a hexagon is one
   value, the figures are medians of the areas and counts of areas, and the panel says so.

     list()       the area layers that are on and loaded: [{ key: 'ar_businesses', k, label, area: true }]
     table(k)     the rows of one of them for the workbench's Places tab (js/points.js bench), with every measure of the layer, and those of its CSV
     insights(x)  the Insights of one of them, with the region and "only what the map shows" filters of js/ws_map.js

   js/ws_map.js loads it after js/points.js (whose bars and filter line it uses), with the same Spanish. */
(function () {
  'use strict';
  const TOP = 5, TIES = 5;   // areas ranked at each end; more areas than this with the same extreme value are counted, not listed
  const NONE = '#e0e0e0';    // an area with no value, as on the map (js/facilities.js)
  const icon = (n) => `<span class="ms-icon" aria-hidden="true">${n}</span>`;
  // What one area of a layer is. The rest are census tracts. Earthquake shaking, the legislative districts and the critical habitat are areas of another kind: not here.
  const HEX = 'hex', UNIT = { homes: HEX, hexgrid: HEX, businesses: HEX, birds: HEX, broadband: HEX, femahomes: 'zip', subbarrios: 'sub', crece: 'muni', munimoney: 'muni' }, OUT = ['shaking', 'districts', 'habitat'];
  const count = (k, n) => { const u = UNIT[k], o = { n: fmt(n) };
    return u === HEX ? Tn(n, '{n} hexagon', '{n} hexagons', o) : u === 'zip' ? Tn(n, '{n} ZIP code', '{n} ZIP codes', o) : u === 'sub' ? Tn(n, '{n} subbarrio', '{n} subbarrios', o) : u === 'muni' ? Tn(n, '{n} municipio', '{n} municipios', o) : Tn(n, '{n} census tract', '{n} census tracts', o); };
  const isArea = (k, L) => !!L.area && !OUT.includes(k);
  const list = () => (typeof Facilities === 'undefined' || !Facilities.doc ? [] : Object.entries(Facilities.LAYERS).filter(([k, L]) => { const e = isArea(k, L) && document.getElementById(L.id); return e && e.checked && Facilities.doc(k); }).map(([k, L]) => ({ key: 'ar_' + k, k, label: T(L.label), area: true })));

  // ── Where an area is: its middle, and the municipio its file gives or, for a hexagon or a ZIP code, the one its middle or most of its corners fall in ─────────────
  const mids = new WeakMap(), homes = new WeakMap();
  /** The middle (centroid) of the largest part of an area: [lng, lat]. */
  function middle(f) {
    if (mids.has(f)) return mids.get(f);
    let best = null;
    for (const p of f.geometry.type === 'MultiPolygon' ? f.geometry.coordinates : [f.geometry.coordinates]) {
      const r = p[0], [ox, oy] = r[0]; let a = 0, x = 0, y = 0;
      for (let i = 1; i < r.length; i++) { const px = r[i - 1][0] - ox, py = r[i - 1][1] - oy, qx = r[i][0] - ox, qy = r[i][1] - oy, c = px * qy - qx * py; a += c; x += (px + qx) * c; y += (py + qy) * c; }
      if (!best || Math.abs(a) > best.a) best = { a: Math.abs(a), at: a ? [ox + x / (3 * a), oy + y / (3 * a)] : [ox, oy] };
    }
    mids.set(f, best.at); return best.at;
  }
  let boxes = null;
  function homeOf(f, munis) {
    if (homes.has(f)) return homes.get(f);
    const p = f.properties; let m = p.m || '';
    if (!boxes || boxes.of !== munis) boxes = { of: munis, all: munis.map(g => { let w = 180, s = 90, e = -180, n = -90; for (const q of g.geometry.type === 'MultiPolygon' ? g.geometry.coordinates : [g.geometry.coordinates]) for (const [x, y] of q[0]) { w = Math.min(w, x); e = Math.max(e, x); s = Math.min(s, y); n = Math.max(n, y); } return { g, w, s, e, n }; }) };
    if (!m && p.mun) { const g = munis.find(q => String(q.properties.GEOID).slice(0, 5) === p.mun); m = g ? g.properties.municipality : ''; }
    const at = ([x, y]) => { const b = boxes.all.find(q => x >= q.w && x <= q.e && y >= q.s && y <= q.n && Core.area.inside(x, y, q.g.geometry)); return b ? b.g.properties.municipality : ''; };
    if (!m) m = at(middle(f));
    if (!m) {   // the middle is in the water (a hexagon on the coast): the municipio that holds the most of its corners
      const c = new Map(); (f.geometry.type === 'MultiPolygon' ? f.geometry.coordinates : [f.geometry.coordinates]).forEach(q => q[0].slice(1).forEach(v => { const n = at(v); if (n) c.set(n, (c.get(n) || 0) + 1); }));
      m = [...c].sort((p, q) => q[1] - p[1]).map(p => p[0])[0] || '';
    }
    homes.set(f, m); return m;
  }
  function nameOf(k, p, m) {
    const u = UNIT[k];
    if (u === HEX) return m ? T('Hexagon in {m}', { m }) : T('Hexagon on the coast');
    if (u === 'zip') return T('ZIP code {z}', { z: p.z }) + (p.city ? ', ' + p.city : '');
    if (u === 'sub') return `${p.n}, ${p.m}`;
    if (u === 'muni') return p.m;
    return T('Census tract {t}', { t: Core.facilities.tractName(p.g) }) + ', ' + p.m;
  }

  // ── The measure ──────────────────────────────────────────────────────────────
  /** The measure the layer is shaded by: { prop, title, colors, labels, num: whether its values are numbers and not kinds, write(v) }. */
  const measure = (k) => measureOf(k, Core.facilities.areaSpec(k));
  function measureOf(k, a) {
    const title = a.title || Facilities.LAYERS[k].label, one = a.labels ? a.labels[1] || '' : '%';
    if (k === 'subbarrios') return { prop: 'd', title: a.title, num: true, write: (v) => fmt(v) };   // its file holds the class (c) and the residents per km² (d)
    const unit = /%/.test(one) ? '%' : /°C/.test(one) ? ' °C' : '', kinds = ['oz', 'qct', 'nmtctracts'].includes(k);
    return { prop: a.prop, title, num: !kinds, write: (v) => (a.fmt === 'usd' ? '$' + fmt(v) : a.fmt === 'year' ? String(Math.round(v)) : fmt(v, a.d != null ? a.d : Number.isInteger(v) ? 0 : 1) + unit) };
  }
  /** The value at a share of the way through sorted values (0.5: the median), between two values when it falls there. */
  function quantile(so, q) { if (!so.length) return null; const i = (so.length - 1) * q, a = Math.floor(i), b = Math.ceil(i); return so[a] + (so[b] - so[a]) * (i - a); }
  const sorted = (feats, prop) => feats.map(f => f.properties[prop]).filter(v => typeof v === 'number' && isFinite(v)).sort((a, b) => a - b);
  /** The classes of the legend with how many areas each holds, then the areas with no value. */
  function classes(k, feats) {
    const a = Core.facilities.areaSpec(k), rows = a.colors.map((color, i) => ({ label: a.labels ? a.labels[i] : null, color, n: 0 })); let none = 0;
    feats.forEach(f => { const i = Core.facilities.areaClass(k, f.properties[a.prop]); if (i < 0) none++; else rows[i].n++; });
    if (!a.labels) rows.forEach((r, i) => { const b = a.breaks; r.label = !i ? T('below {a}%', { a: fmt(b[0]) }) : i === b.length ? T('{a}% or more', { a: fmt(b[i - 1]) }) : T('{a}–{b}%', { a: fmt(b[i - 1]), b: fmt(b[i]) }); });
    return none ? [...rows, { label: T('No value'), color: NONE, n: none }] : rows;
  }
  /** The areas at each end: { high, low }, each { rows } or, when many share the extreme value, { v, n }. */
  function ends(feats, prop) {
    const so = feats.filter(f => typeof f.properties[prop] === 'number').sort((a, b) => b.properties[prop] - a.properties[prop]);
    const end = (xs) => { const v = xs.length ? xs[0].properties[prop] : null, n = xs.filter(f => f.properties[prop] === v).length; return n > TIES ? { v, n } : { rows: xs.slice(0, TOP) }; };
    return so.length <= TOP * 2 ? { high: { rows: so }, low: null } : { high: end(so), low: end(so.slice().reverse()) };
  }

  // ── The table of the workbench ───────────────────────────────────────────────
  const every = (k) => { const a = Facilities.LAYERS[k].area; return a.measures ? a.measures.map(m => measureOf(k, m)) : [measure(k)]; };
  const oneMuni = (k) => UNIT[k] === 'muni';   // the area is the municipio: no second column for it
  /** The column of the measure the map shows now (0, the name, when the layer has kinds). */
  const shown = (k) => { const M = measure(k); return M.num ? (oneMuni(k) ? 1 : 2) + every(k).findIndex(m => m.prop === M.prop) : 0; };
  /** What a value needs beside it: a survey estimate with a wide margin (<measure>_u), or a value its source withholds (<measure>_s). */
  const caution = (p, prop) => (p[prop + '_u'] ? T('less reliable') : p[prop + '_s'] ? T('fewer than 10 homes; not shown') : '');
  /** { head, how, rows: [{ f, v, say }], csv: { head, row(r) } }: a row per area with its values as numbers, and in `say` the cautions of its cells. The CSV adds the code, the margins of error and the center. */
  function table(k) {
    const d = Facilities.doc(k), munis = S.muniFc.features, Ms = every(k), a = Core.facilities.areaSpec(k), one = oneMuni(k), n = one ? 1 : 2, has = (x) => d.features.some(f => f.properties[x] != null);
    const extra = Ms.map(M => ({ m: has(M.prop + '_m'), c: has(M.prop + '_u') || has(M.prop + '_s') }));
    const titles = Ms.map(M => T(M.title)), base = one ? [T('Municipality')] : [T('Name'), T('Municipality')];
    const rows = d.features.map(f => { const p = f.properties, m = homeOf(f, munis), say = [];
      return { f, say, v: [nameOf(k, p, m), ...(one ? [] : [m || null]), ...Ms.map((M, i) => { const x = p[M.prop]; say[n + i] = caution(p, M.prop); return x == null ? null : M.num ? x : T((a.labels || [])[Core.facilities.areaClass(k, x)] || ''); })] }; });
    return { head: [...base, ...titles], how: [...base.map(() => null), ...Ms.map(M => (M.num ? M.write : null))], rows, csv: {
      head: [T('Code'), ...base, ...titles.flatMap((t, i) => [t, ...(extra[i].m ? [T('{what}: margin of error', { what: t })] : []), ...(extra[i].c ? [T('{what}: caution', { what: t })] : [])]), T('Latitude'), T('Longitude')],
      row: ({ f, v, say }) => { const p = f.properties, [lng, lat] = middle(f); return [UNIT[k] === HEX ? p.id || p.h : UNIT[k] === 'zip' ? p.z : p.g, ...v.slice(0, n), ...Ms.flatMap((M, i) => [v[n + i], ...(extra[i].m ? [p[M.prop + '_m']] : []), ...(extra[i].c ? [say[n + i]] : [])]), +lat.toFixed(5), +lng.toFixed(5)]; } } };
  }

  /** x: what js/ws_map.js lends: { k, W, bar, body, card, regionOf, options, again, fold, areaNote } */
  function insights(x) {
    const { k, W, bar, body, card } = x, d = Facilities.doc(k), L = Facilities.LAYERS[k], M = measure(k), munis = S.muniFc.features, R = W.regions, b = W.view && typeof map !== 'undefined' ? map.getBounds() : null;
    const region = (f) => x.regionOf(homeOf(f, munis)), seen = d.features.filter(f => { if (!b) return true; const [lng, lat] = middle(f); return b.contains([lat, lng]); });
    const feats = seen.filter(f => !R.size || R.has(region(f))), on = R.size || W.view, vals = sorted(feats, M.prop);
    bar.innerHTML = `<div class="ws-scope">${icon('filter_alt')}<b>${esc(on ? T('{n} of {all}', { n: fmt(feats.length), all: count(k, d.features.length) }) : count(k, d.features.length))}</b>${on ? `<button type="button" class="linklike" id="wsClear">${icon('restart_alt')}${esc(T('Clear filters'))}</button>` : ''}</div>
      <p class="ws-how">${esc(on ? T('The figures below count only these areas. The map still shows all of them.') : T('Click a region to filter the figures below.'))}</p>
      <div class="ws-chips">${[...R].map(r => `<button type="button" class="ws-chip" data-unregion="${esc(r)}">${esc(r)} ${icon('close')}</button>`).join('')}</div>
      <label class="ws-switch"><input type="checkbox" id="wsView"${W.view ? ' checked' : ''}><span></span>${esc(T('Only what the map shows'))}</label>${x.areaNote ? x.areaNote() : ''}
      <label class="ws-for">${esc(T('Figures for'))} <select id="wsFor">${x.options}</select></label>`;
    const out = [], w = M.write;
    if (!M.num) out.push(card('figure', T('On the map'), `<div class="ws-big">${esc(fmt(feats.length))}</div><div class="ws-sub">${esc(count(k, feats.length))}</div>`, Facilities.note(k)));
    else if (!vals.length) out.push(`<p class="ws-none">${esc(T('None of these areas has a value for this measure.'))}</p>`);
    else out.push(card('figure', T('Key figure'), `<div class="ws-big">${esc(w(quantile(vals, .5)))}</div><div class="ws-sub">${esc(T('Median of {areas}: half are above it and half below', { areas: count(k, vals.length) }))}</div><div class="ws-sub">${esc(T('The middle half goes from {a} to {b}', { a: w(quantile(vals, .25)), b: w(quantile(vals, .75)) }))}</div>`,
      T('Each area counts the same, however many people live in it, so this is not the figure for all of Puerto Rico.') + ' ' + Facilities.note(k)));
    if (feats.length) out.push(card('kind', T('Areas in each class'), PointsView.bars(classes(k, feats)), T('The classes and colors of the legend. Each bar counts areas, not people.')));
    if (M.num && vals.length > 1) {
      const e = ends(feats, M.prop), flag = M.prop + '_u', at = [];
      const rows = (o, first) => o.rows.map((f, i) => { const p = f.properties; at.push(f); return `<li><button type="button" data-ar="${at.length - 1}"><span class="n">${first + i}</span><span class="nm" style="white-space:normal">${esc(nameOf(k, p, homeOf(f, munis)))}${p[flag] ? ` <i>(${esc(T('less reliable'))})</i>` : ''}</span><span class="v">${esc(w(p[M.prop]))}</span></button></li>`; }).join('');
      const list1 = (o, first, tie) => (o.rows ? `<ol class="ws-rank">${rows(o, first)}</ol>` : `<div class="ws-sub">${esc(tie(o))}</div>`);
      out.push(card('rank', T('Highest and lowest'), list1(e.high, 1, o => T('The highest: {v}, in {areas}', { v: w(o.v), areas: count(k, o.n) })) + (e.low ? '<ol class="ws-rank" aria-hidden="true"><li class="gap">…</li></ol>' + list1(e.low.rows ? { rows: e.low.rows.slice().reverse() } : e.low, vals.length - TOP + 1, o => T('The lowest: {v}, in {areas}', { v: w(o.v), areas: count(k, o.n) })) : ''),
        T('A rank says where an area stands, not whether that is good. Click an area to open it on the map.')));
      x.at = at;
    }
    const by = new Map(); seen.forEach(f => { const r = region(f); if (r) by.set(r, [...(by.get(r) || []), f]); });
    const regs = [...by].map(([r, fs]) => ({ r, v: M.num ? quantile(sorted(fs, M.prop), .5) : fs.length })).filter(o => o.v != null).sort((p, q) => p.r.localeCompare(q.r)), mx = Math.max(...regs.map(o => Math.abs(o.v))) || 1;
    if (regs.length) out.push(card('region', T('By tourism region'), `<div class="ws-bars">${regs.map(({ r, v }) => `<button type="button" class="ws-bar${R.size && !R.has(r) ? ' off' : ''}${R.has(r) ? ' on' : ''}" data-region="${esc(r)}" aria-pressed="${R.has(r)}"><span class="bl"><b>${esc(r)}</b><em>${esc(M.num ? w(v) : fmt(v))}</em></span><span class="tr"><i style="width:${Math.max(2, Math.abs(v) / mx * 100).toFixed(1)}%"></i></span></button>`).join('')}</div>`,
      (M.num ? T('The median of the areas of each region.') : T('How many areas each region has.')) + ' ' + T('Click a region to filter.')));
    body.innerHTML = `<div class="ws-about"><b>${esc(T(L.label))}</b><span>${esc(T(M.title))}</span><button type="button" class="linklike" data-help="fac_${esc(k)}">${icon('info')}${esc(T('What it means, source and cautions'))}</button><button type="button" class="linklike" id="arTable">${icon('table_view')}${esc(T('See the table of areas'))}</button></div>` + out.join('');
    PointsView.follow(k); PointsView.wireBar(x);
    document.getElementById('arTable').onclick = () => PointsView.show(k);
    body.querySelectorAll('[data-region]').forEach(e => { e.onclick = () => { const r = e.dataset.region; R.has(r) ? R.delete(r) : R.add(r); x.again(); }; });
    body.querySelectorAll('[data-wfold]').forEach(e => { e.onclick = () => x.fold(e.dataset.wfold); });
    body.querySelectorAll('[data-ar]').forEach(e => { e.onclick = () => Facilities.open(k, x.at[+e.dataset.ar]); });
  }

  window.AreasView = { list, insights, table, shown, count, _test: { isArea, middle, homeOf, nameOf, measure, quantile, sorted, classes, ends, count } };
})();
