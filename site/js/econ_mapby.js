/* PR Data Observatory: the 2D map shaded by region or district (decision 133, step 3b; docs/map-by.md). Settings > Area of a shaded layer offers, besides the
   municipios and the barrios, three sets of larger areas: the 7 tourism regions (data/geo/regions.json), the 8 senatorial districts and the 40 representative
   districts of the plan of 2022 (data/geo/districts.json: each district's municipios, whole or in part, with the share of each one's 2020 residents in it).
   The choice is the map's: the one or two datasets the map shades are both drawn on those areas, one value for each, made by core/mapby.js with the rules of
   the regional and district profiles. Circles stay at the municipios. Loaded the first time an area is picked (economy.js ecMapByDraw), with
   profile_region.js and core/mapby.js; the outlines are data/geo/mapby.geojson (mapby_geo.py: tourism regions and senatorial districts) and
   data/legislative_districts.geojson (the representative districts). */
const MapBy = (() => {
  const TK = (t) => t;   // translated where it is shown
  const KINDS = {
    tourism: { menu: TK('Tourism regions'), by: TK('by tourism region'), count: (n) => Tn(n, '{n} tourism region', '{n} tourism regions', { n }), word: TK('tourism regions'), the: TK('the tourism regions') },
    senate: { menu: TK('Senatorial districts'), by: TK('by senatorial district'), count: (n) => Tn(n, '{n} senatorial district', '{n} senatorial districts', { n }), word: TK('senatorial districts'), the: TK('the senatorial districts') },
    house: { menu: TK('Representative districts'), by: TK('by representative district'), count: (n) => Tn(n, '{n} representative district', '{n} representative districts', { n }), word: TK('representative districts'), the: TK('the representative districts') },
  };
  const st = { data: null, ready: null, layer: null, kind: '', lang: '', units: null, U: null, uev: null, fills: [], none: [], lit: null };
  const nm = (o) => (o && (I18N.lang === 'es' ? o.es : o.en)) || (o && o.en) || '';

  function ensure() {
    return st.ready || (st.ready = Promise.all(['data/geo/mapby.geojson', 'data/legislative_districts.geojson', 'data/geo/regions.json', 'data/geo/districts.json'].map(u => fetchJson(u)))
      .then(([geo, house, regions, districts]) => { st.data = { geo, house, regions, districts }; }, e => { st.ready = null; throw e; }));
  }
  /** The areas of `kind`, in order: { id, name, ids (indexes of the engine's municipios), w (the part of each that counts), feature, where } */
  function units(kind) {
    const D = st.data, idx = (g) => EC.ids.indexOf(g), byId = new Map(D.geo.features.map(f => [f.properties.id, f]));
    if (kind === 'tourism') return D.regions.regions.filter(r => r.kind === 'tourism').map(r => ({ id: r.id, name: nm(r.name), ids: r.ids.map(idx), w: r.ids.map(() => 1), feature: byId.get(r.id) }));
    const hs = new Map(D.house.features.map(f => [f.properties.n, f]));
    return D.districts.districts.filter(d => d.kind === kind).map(d => ({
      id: d.id, name: nm(d.name) + (d.place ? ' · ' + nm(d.place) : ''), ids: d.ids.map(idx), w: d.w, where: d.where ? nm(d.where) : '',
      feature: kind === 'house' ? hs.get(+d.n) : byId.get(d.id) }));
  }
  const noun = (k) => ({ count: k.count, word: T(k.word), the: T(k.the) });
  const field = (i, f) => { const m = S.muni && S.muni[EC.NM[i]]; return m && m[f] != null ? m[f] : null; };

  /** Draws the shaded layers `fills` (the first two) on the areas of EC.mapBy; null takes them off. True when the areas are drawn: the municipal shading is then left off. */
  function draw(fills) {
    const kind = EC.mapBy;
    if (!fills || !fills.length || !KINDS[kind]) { off(); st.none = []; return false; }
    if (!st.data) { ensure().then(() => ecRender(), () => { toast(T('The outlines of the regions and districts could not be loaded. Check your connection and try again.')); EC.mapBy = ''; ecRender(); }); return false; }
    if (st.kind !== kind || st.lang !== I18N.lang) { st.units = units(kind); st.kind = kind; st.lang = I18N.lang; if (st.layer) { map.removeLayer(st.layer); st.layer = null; } }
    st.U = Core.mapby.engine(E, st.units, { noun: noun(KINDS[kind]), agg: ProfRegion.agg, field });
    const Ls = fills.slice(0, 2).map(L => ({ ...L, fixed: false })), ev = st.U.evaluateFrom(Ls, EC.eval);   // by area, the classes are cut from the year shown
    st.fills = Ls.filter(L => ev[L.id].a); st.none = Ls.filter(L => !ev[L.id].a); st.uev = ev;
    if (!st.fills.length) { off(); return false; }
    const U = st.U, colors = U.fillColors(st.fills, ev), sel = st.fills.length === 2 ? ecBivSel() : null;
    st.lit = sel ? new Set(Core.stack.bivCells(U, st.fills[0], st.fills[1], ev[st.fills[0].id], ev[st.fills[1].id]).map((x, i) => x && x.join() === sel ? i : -1).filter(i => i >= 0)) : null;   // a color chosen in the legend: its areas stay, the others fade
    if (!st.layer) {
      const fc = { type: 'FeatureCollection', features: st.units.map((u, i) => u.feature && { ...u.feature, properties: { ...u.feature.properties, _i: i } }).filter(Boolean) };
      st.layer = window.L.geoJSON(fc, { pane: 'econfill', style: () => ({}), onEachFeature: (f, lyr) => lyr.bindTooltip(() => tip(f.properties._i), { sticky: true }) });
    }
    map.getPane('econfill').style.pointerEvents = 'auto';   // the areas answer hover with their own values; a click still reaches the map
    const op = st.fills[0].opacity, lit = st.lit;
    st.layer.setStyle(f => { const i = f.properties._i, on = !lit || lit.has(i); return { color: lit && on ? '#2A2E2E' : '#fff', weight: lit && on ? 2 : 1.2, fillColor: colors[i] || Core.palettes.NOVAL, fillOpacity: on ? op : .12 }; });
    if (lit) st.layer.eachLayer(l => { if (lit.has(l.feature.properties._i)) l.bringToFront(); });
    if (!map.hasLayer(st.layer)) st.layer.addTo(map);
    return true;
  }
  function off() { if (st.layer && map.hasLayer(st.layer)) { map.removeLayer(st.layer); map.getPane('econfill').style.pointerEvents = 'none'; } st.fills = []; }

  // what an area's value is: Σ, ⊕, ≈ and the estimates of a split municipio (Σ*, ⊕*), in the words of the profiles
  const HOW = () => ({ sum: T('the sum of its municipios (exact)'), pool: T('pooled: the sum of the parts over the sum of the base (exact)'), avg: T('the average of its municipios weighted by residents (estimate)'), 'avg-land': T('the average of its municipios weighted by land area (estimate)'), 'avg-base': T('the average of its municipios weighted by what the figure is about: households, renters, workers, students, buildings… (estimate)'), 'sum-split': T('the sum of its municipios, a split municipio counted by its share of residents in the district (estimate)'), 'pool-split': T('pooled, a split municipio counted by its share of residents in the district (estimate)') });
  function tip(i) {
    const u = st.units[i], U = st.U; if (!u || !U) return '';
    const rows = st.fills.map(L => { const r = U.byArea(L, st.uev[L.id].y), v = r.a[i], how = r.how[i]; return `${esc(E.title(L, st.uev[L.id].y))}: <b>${esc(v == null ? Core.text.blank(EC.V[L.key]) : E.fmt(L, v))}</b>${how ? ` <span title="${esc(HOW()[how])}">${esc(Core.mapby.MARK[how])}</span>` : ''}`; });
    const parts = u.ids.map((m, k) => u.w[k] < 1 ? T('{name} (part)', { name: EC.NM[m] }) : EC.NM[m]);
    return `<b>${esc(u.name)}</b><br>${rows.join('<br>')}<br><small>${esc(u.where || parts.join(', '))}</small>`;
  }

  /** The legend's shading block for the areas: the municipal legend's block (one dataset, or the two-dataset grid) read from the areas' engine, then how the values
      are made, what a map by area cannot say, and for seven or eight areas their values in order. */
  function legend(small) {
    const U = st.U, K = KINDS[st.kind]; if (!U || !st.fills.length || !K) return '';
    const b = Core.stack.blocks(U, st.fills, st.uev, small, { biv: st.fills.length === 2 ? ecBivSel() : null })[0] || '';
    const hows = new Set(st.fills.flatMap(L => U.byArea(L, st.uev[L.id].y).how).filter(Boolean)), H = HOW();
    const marks = ['sum', 'pool', 'avg', 'avg-land', 'avg-base', 'sum-split', 'pool-split'].filter(h => hows.has(h)).map(h => `${Core.mapby.MARK[h]} ${H[h]}`);
    const none = st.none.length ? ' ' + T('Not shown by area, because its view has no meaning for an area, or because no sum or average of municipios gives its value: {list}.', { list: st.none.map(L => E.title(L, EC.eval[L.id].y)).join(', ') }) : '';
    let list = '';
    if (st.units.length <= 8) {   // with seven or eight areas, thirds and fifths say little: their values are listed in order
      const L = st.fills[0], a = U.byArea(L, st.uev[L.id].y).a, B = st.fills[1], bA = B ? U.byArea(B, st.uev[B.id].y).a : null;
      const ord = st.units.map((u, i) => i).sort((p, q) => (a[q] ?? -Infinity) - (a[p] ?? -Infinity));
      // each column is headed by its dataset's square, the color that names it in the legend above (the pink and the teal of the grid, or the ramp's darkest), with its whole name for a screen reader: whole names do not fit a phone's legend
      const BV = Core.palettes.BIVARIATE, col = (M, hue) => { const nm = E.title(M, st.uev[M.id].y); return `<th scope="col" title="${esc(nm)}"><span class="sw" style="background:${hue}" aria-hidden="true"></span><span class="sr-only">${esc(nm)}</span></th>`; };
      list = `<table class="mb-list"><thead><tr><th scope="col">${esc(T(K.menu))}</th>${col(L, B ? BV[0][2] : E.ramp(L)[4])}${B ? col(B, BV[2][0]) : ''}</tr></thead><tbody>${ord.map(i => `<tr><th scope="row">${esc(st.units[i].name)}</th><td>${esc(E.fmt(L, a[i], true))}</td>${B ? `<td>${esc(E.fmt(B, bA[i], true))}</td>` : ''}</tr>`).join('')}</tbody></table>`;
    }
    const head = `<div class="mb-head">${esc(T('Shaded {by}', { by: T(K.by) }))} <button type="button" class="linklike" data-ecmapby="">${esc(T('Back to municipalities'))}</button></div>`;
    const note = `<div class="el-note mb-note">${esc(T('Each area gets one value made from its municipios:'))} ${esc(marks.join('; '))}.${esc(none)} ${esc(T('The pattern a map shows depends on the areas it is drawn on: the same data can look different by municipio and by district. An area\'s value says nothing of each person or barrio in it. Circles stay at the municipios.'))}</div>`;
    return b.replace(/^(<div class="el-block[^"]*">)/, `$1${head}`).replace(/<\/div>$/, `${list}${note}</div>`);
  }
  /** While no shaded layer can be drawn by area (a percentile), the map stays by municipio and the legend says why, with the way back. */
  function notice() {
    const K = KINDS[EC.mapBy]; if (!K || st.fills.length || !st.none.length) return '';
    return `<div class="el-block"><div class="mb-head">${esc(T('Shaded {by}', { by: T(K.by) }))} <button type="button" class="linklike" data-ecmapby="">${esc(T('Back to municipalities'))}</button></div><div class="el-note mb-note">${esc(T('Not shown by area, because its view has no meaning for an area, or because no sum or average of municipios gives its value: {list}.', { list: st.none.map(L => E.title(L, EC.eval[L.id].y)).join(', ') }))} ${esc(T('The map shows the municipios.'))}</div></div>`;
  }
  return { draw, legend, notice, ensure, active: () => !!(st.layer && map.hasLayer(st.layer)), KINDS };
})();
