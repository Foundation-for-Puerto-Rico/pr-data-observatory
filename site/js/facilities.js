/* PR Data Observatory: public facilities on the 2D map (Leaflet). The layers, their pop-ups, notes and help texts are in core/facilities.js, shared with the 3D view
   (js/facilities3d.js). This script, the core file and their Spanish load the first time one of these layers or help buttons is used (app.js facLoad), and each
   file loads the first time its layer is switched on. The counts by municipio are datasets of the Economy tab (facility_series.json, community_series.json), not drawn here. */
const Facilities = (() => {
  const F = Core.facilities, st = { docs: {}, layers: {}, renderer: null };
  if (!map.getPane('facilities')) { map.createPane('facilities'); map.getPane('facilities').style.zIndex = 395; }   // above the routes, under the markers
  if (!map.getPane('facLines')) { map.createPane('facLines'); map.getPane('facLines').style.zIndex = 394; }   // line layers with line.under (the transmission lines), under the facility points
  const sw = (k) => $('#' + F.LAYERS[k].id);
  F.quakeMin(Core.viewstate.parse(location.hash).qm || 2.5);   // the earthquakes' minimum magnitude of the address (qm=), before the layer is drawn
  F.picksRead(location.hash);   // the colors and the measures picked for these layers (fc=, fm=), before they are drawn
  /** The colors and measures picked, in the address (fc=, fm=). */
  const savePicks = () => history.replaceState(null, '', F.picksWrite(location.hash) || location.pathname + location.search);
  const areasOn = () => F.KEYS.filter(q => F.LAYERS[q].area && sw(q) && sw(q).checked).map(q => ({ k: q, drawn: !!st.layers[q] && map.hasLayer(st.layers[q]) }));

  async function show(k) {
    const L0 = F.LAYERS[k];
    if (!st.layers[k]) {
      const d = st.docs[k] || (st.docs[k] = await getJson('data/' + L0.file, T(L0.label)));
      if (F.GAUGE[k] && F.GAUGE[k].first && !st.layers[k]) await F.live(k, d);   // a layer whose live part adds points (the earthquakes of the last 30 days): read before it is drawn
      if (L0.hazards && k !== 'schools') { st.hz = st.hz || await getJson('data/' + F.HZ_FILE, T('Hazard areas of the facilities')).catch(() => null); F.attachHazards(k, d, st.hz); }   // each point's hazard flags, for its pop-up (facility_exposure.py)
      if (!st.layers[k]) {
        st.renderer = st.renderer || window.L.canvas({ pane: 'facilities' });
        st.lineRenderer = st.lineRenderer || window.L.canvas({ pane: 'facLines' });
        const low = L0.line && L0.line.under;
        st.layers[k] = window.L.geoJSON(d, { attribution: T(L0.attribution), filter: (f) => F.areaKeep(k, f.properties, d),   // one earthquake of the shaking layer (area.events); every feature of the others
          style: (f) => f.geometry.type === 'Point' ? {} : L0.area ? { renderer: st.renderer, pane: 'facilities', color: L0.area.outline || '#ffffff', weight: L0.area.outline ? 1.2 : .4, opacity: L0.area.outline ? .9 : .8, fillColor: F.areaSpec(k).colors[F.areaClass(k, f.properties[F.areaSpec(k).prop])] || '#e0e0e0', fillOpacity: L0.area.fill || .72, bubblingMouseEvents: false }   // areas (L0.area: the FCC's broadband hexagons), filled by class
            : (ls => ({ renderer: low ? st.lineRenderer : st.renderer, pane: low ? 'facLines' : 'facilities', color: ls.color, weight: ls.weight, opacity: ls.opacity, dashArray: ls.dash ? ls.dash.join(' ') : null, bubblingMouseEvents: false }))(F.lineStyle(k, f.properties)),   // lines only (L0.line: FPR's traced routes, público routes, simulated connections); GeoJSON restyles every layer with it, the points too
          pointToLayer: (f, ll) => { if (!L0.sized) return window.L.circleMarker(ll, { renderer: st.renderer, pane: 'facilities', radius: 5, weight: 1.2, color: '#fff', fillColor: L0.color, fillOpacity: .95, bubblingMouseEvents: false });
            const z = F.sizedStyle(k, f.properties);   // power plants: area by MW, color by technology, a planned plant hollow and dashed (the file is sorted largest first, so small circles are drawn on top)
            return window.L.circleMarker(ll, { renderer: st.renderer, pane: 'facilities', radius: z.r, weight: z.planned ? 1.8 : 1, color: '#424242', dashArray: z.planned ? '4 3' : null, fillColor: z.color, fillOpacity: z.planned ? .25 : .85, bubblingMouseEvents: false }); },
          onEachFeature: (f, lyr) => lyr.bindPopup(() => F.popup(k, f.properties, d), { maxWidth: 300 }).bindTooltip(() => { const t = F.tip(k, f.properties); return esc(t != null ? t : f.properties.name || T(f.properties.type)); }, { direction: 'top', sticky: !!low }) });
      }
      F.noteEl(k, document).innerHTML = esc(F.noteText(k, d, T('Home tab'))) + F.legendHtml(k, d);   // an area or sized layer's legend under its note
    }
    const on = sw(k).checked; if (on) { if (F.vary(k, areasOn())) { restyle(k); savePicks(); } st.layers[k].addTo(map); if (L0.area) raise(); }
    F.noteEl(k, document).hidden = !on;
    if (k === 'commute') cmRender();
    if (k === 'districts') distShow(F.DIST.pick, false);
    Core.activelayers.changed();   // the file is in: the Insights and the workbench can count its places (js/points.js)
    if (on && F.GAUGE[k] && !F.GAUGE[k].first) F.live(k, st.docs[k]).then(() => { F.noteEl(k, document).innerHTML = esc(F.noteText(k, st.docs[k], T('Home tab'))) + F.legendHtml(k, st.docs[k]); });   // the latest USGS readings, each time the layer is switched on (at most every 10 minutes); the legend stays
  }
  /** The file that arrives last is drawn on top: when a link switches several layers on, tracts could cover the hexagons that leave gaps, or the points. Put those back above, in that order. */
  function raise() {
    const up = (k) => { const l = st.layers[k]; if (l && map.hasLayer(l)) l.bringToFront(); };
    ['businesses', 'birds'].forEach(up); Object.keys(st.layers).filter(k => !F.LAYERS[k].area).forEach(up);
  }
  function hide(k) { if (st.layers[k]) map.removeLayer(st.layers[k]); const el = document.getElementById(`facNote-${k}`); if (el) el.hidden = true; if (k === 'commute') cmRender(); if (k === 'districts') distShow(F.DIST.pick, false); }

  // ── Legislative districts (decision 127): the district picked under the layer (core/facilities.js distPicker) alone, with a light veil over the rest of the
  // island and the map framed on it; the veil takes no click, so every district still opens its pop-up. Its card (figures, barrios, legislators) is under the picker.
  let dVeil = null;
  function distShow(v, fit) {
    F.DIST.pick = v || ''; const d = st.docs.districts;
    if (dVeil) { map.removeLayer(dVeil); dVeil = null; }
    if (!d) return;
    const card = document.querySelector('[data-district-card]'); if (card) card.innerHTML = F.distCard(d, F.DIST.pick);
    const parts = F.distParts(d, F.DIST.pick); if (!parts || !sw('districts').checked) return;
    if (!map.getPane('distveil')) { const p = map.createPane('distveil'); p.style.zIndex = 396; p.style.pointerEvents = 'none'; }
    const renderer = window.L.svg({ pane: 'distveil' }), fc = (features) => ({ type: 'FeatureCollection', features });
    const veil = window.L.geoJSON(fc(parts.outside), { pane: 'distveil', renderer, interactive: false, style: { stroke: false, fillColor: '#ffffff', fillOpacity: .6 } });
    const line = window.L.geoJSON(fc(parts.inside), { pane: 'distveil', renderer, interactive: false, style: { color: '#1d2433', weight: 3, opacity: .95, fill: false } });
    dVeil = window.L.layerGroup([veil, line]).addTo(map);
    if (fit !== false) map.fitBounds(line.getBounds().pad(.08));
  }
  document.addEventListener('change', (e) => { const t = e.target; if (t && t.matches && t.matches('[data-district-pick]')) distShow(t.value); });

  // ── Workers on the roads (commute_roads.py, decision 123): pick a municipio to see the roads its residents take to work (home) or its workers come in by
  // (work), drawn instead of the island's lines; its file loads on the first pick. The tool sits under the layer and in the Analysis tab (#ecCommute).
  const TK = (s) => s;
  const CM = { id: '', side: 'home', doc: null, lines: null, outline: null, busy: false };
  const cmOn = () => !!(sw('commute') && sw('commute').checked);
  const cmNames = () => ((S.muniFc || {}).features || []).map(f => [f.properties.GEOID, f.properties.municipality]).sort((a, b) => a[1].localeCompare(b[1], 'es'));
  function cmSummary() {
    const d = CM.doc; if (!CM.id || !d) return CM.busy ? `<div class="meta">${esc(T('Loading…'))}</div>` : '';
    const i = d.ids.indexOf(CM.id); if (i < 0) return '';
    const nm = d.names[i], home = CM.side === 'home', list = (d[home ? 'to' : 'from'] || {})[CM.id] || [], top = Math.max(1, ...list.map(r => r[1]));
    const head = home ? T('{n} of the {a} workers who live in {m} work in another municipio.', { n: fmt(d.work_elsewhere[i]), a: fmt(d.lives_here[i]), m: nm })
      : T('{n} of the {a} people who work in {m} come from another municipio.', { n: fmt(d.come_from_elsewhere[i]), a: fmt(d.works_here[i]), m: nm });
    const rows = list.map(([id, n]) => `<div style="display:grid;grid-template-columns:7.5em 1fr auto;gap:6px;align-items:center;font-size:12px"><span>${esc(d.names[d.ids.indexOf(id)] || id)}</span><span style="height:8px;border-radius:2px;background:#d7301f;width:${(100 * n / top).toFixed(1)}%"></span><span style="text-align:right">${esc(fmt(n))}</span></div>`).join('');
    const L = (d[CM.side] || {})[CM.id] || { v: [] }, mx = Math.max(0, ...L.v);
    return `<div style="margin-top:6px">${esc(head)}</div>` + (rows ? `<div class="meta" style="margin-top:4px">${esc(T(home ? TK('Where they work') : TK('Where they live')))}</div>${rows}` : '')
      + (mx ? `<div class="meta" style="margin-top:4px">${esc(T(home ? TK('Lines: the roads they take, {f} workers or more; the widest carries about {m}.') : TK('Lines: the roads they come in by, {f} workers or more; the widest carries about {m}.'), { f: fmt(d.floor || 50), m: fmt(mx) }))}</div>` : '');
  }
  function cmTool() {
    const sides = [['home', TK('Where its residents work')], ['work', TK('Where its workers live')]];
    return `<div class="cm-tool" style="margin-top:6px"><label style="display:block">${esc(T('Pick a municipio'))} <select data-commute-muni><option value="">${esc(T('All of Puerto Rico'))}</option>${cmNames().map(([id, n]) => `<option value="${id}"${id === CM.id ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>`
      + (CM.id ? `<div role="group" aria-label="${esc(T('Which trips'))}" style="display:flex;flex-wrap:wrap;gap:4px;margin-top:4px">${sides.map(([v, l]) => `<button type="button" class="chip" data-commute-side="${v}" aria-pressed="${CM.side === v}"${CM.side === v ? ' style="background:#1d2433;color:#fff"' : ''}>${esc(T(l))}</button>`).join('')}</div>` : '')
      + `<div aria-live="polite">${cmSummary()}</div></div>`;
  }
  function cmDraw() {
    if (CM.lines) { map.removeLayer(CM.lines); CM.lines = null; }
    if (CM.outline) { map.removeLayer(CM.outline); CM.outline = null; }
    const isl = st.layers.commute, on = cmOn();
    if (!on || !CM.id || !CM.doc) { if (on && isl && !map.hasLayer(isl)) isl.addTo(map); return false; }
    if (isl) map.removeLayer(isl);
    const L = (CM.doc[CM.side] || {})[CM.id] || { v: [], g: [] }, mx = Math.max(1, ...L.v), Q = 1e4;
    const order = L.v.map((v, j) => j).sort((a, b) => L.v[a] - L.v[b]);   // the widest last, on top
    const lines = order.map(j => {
      const g = L.g[j], pts = []; let x = g[0], y = g[1]; pts.push([17 + y / Q, -68 + x / Q]);
      for (let i = 2; i < g.length; i += 2) { x += g[i]; y += g[i + 1]; pts.push([17 + y / Q, -68 + x / Q]); }
      return window.L.polyline(pts, { renderer: st.renderer, pane: 'facilities', color: '#d7301f', weight: 1 + 7 * Math.sqrt(L.v[j] / mx), opacity: .85, bubblingMouseEvents: false })
        .bindTooltip(esc(T('About {n} workers on their way to work', { n: fmt(L.v[j]) })), { sticky: true });
    });
    CM.lines = window.L.featureGroup(lines).addTo(map);
    const f = ((S.muniFc || {}).features || []).find(x => x.properties.GEOID === CM.id);
    if (f) CM.outline = window.L.geoJSON(f, { pane: 'facilities', interactive: false, style: { color: '#1d2433', weight: 2.5, opacity: 1, fill: false } }).addTo(map);
    return true;
  }
  function cmRender(fit) {
    const drawn = cmDraw(), html = cmOn() ? cmTool() : '';
    const note = document.getElementById('facNote-commute');
    if (note && st.docs.commute) note.innerHTML = esc(F.noteText('commute', st.docs.commute, T('Home tab'))) + (CM.id ? '' : F.legendHtml('commute', st.docs.commute)) + html;
    const ec = document.getElementById('ecCommute'); if (ec) ec.innerHTML = html;
    if (fit && drawn && CM.lines.getLayers().length) map.fitBounds(CM.lines.getBounds(), { padding: [20, 20], maxZoom: 12 });
  }
  async function cmPick(id) {
    CM.id = id;
    if (id && !CM.doc) { CM.busy = true; cmRender(); try { CM.doc = await getJson('data/commute_roads_municipios.json', T('Workers on the roads by municipio')); } finally { CM.busy = false; } }
    cmRender(true);
  }
  document.addEventListener('change', (e) => { const t = e.target; if (t && t.matches && t.matches('[data-commute-muni]')) cmPick(t.value).catch(err => console.warn(err)); });
  document.addEventListener('click', (e) => { const b = e.target && e.target.closest && e.target.closest('[data-commute-side]'); if (!b || b.dataset.commuteSide === CM.side) return; CM.side = b.dataset.commuteSide; cmRender(true); });

  document.addEventListener('change', (e) => {   // an area layer's measure picker (the hexagon grid): restyle the drawn layer and its legend
    const k = e.target && e.target.dataset && e.target.dataset.facMeasure; if (!k || !F.LAYERS[k] || !(F.LAYERS[k].area || F.sizedSpec(k))) return;
    (F.LAYERS[k].area || F.LAYERS[k].sized).pick = +e.target.value;
    restyle(k); savePicks(); if (typeof writeHash === 'function') writeHash();   // the link and the Insights follow the measure
  });
  /** The drawn layer and its legend, after another measure or other colors. */
  function restyle(k) {
    if (F.sizedSpec(k)) { if (st.layers[k]) st.layers[k].eachLayer(l => { const z = F.sizedStyle(k, l.feature.properties); l.setStyle({ fillColor: z.color }); }); }   // points: the color of each circle
    else if (st.layers[k] && F.LAYERS[k].area.events) { st.layers[k].clearLayers(); st.layers[k].addData(st.docs[k]); }   // another earthquake: its bands, through the filter
    else if (st.layers[k]) st.layers[k].setStyle(st.layers[k].options.style);
    if (st.docs[k]) F.noteEl(k, document).innerHTML = esc(F.noteText(k, st.docs[k], T('Home tab'))) + F.legendHtml(k, st.docs[k]);
  }
  // The colors of a layer (the legend's "Colors" list, core/facilities.js rampOf; fc= in the address)
  document.addEventListener('change', (e) => {
    const k = e.target && e.target.dataset && e.target.dataset.facRamp; if (!k || !F.LAYERS[k]) return;
    F.rampOf(k, e.target.value); restyle(k);
    savePicks();
    if (typeof writeHash === 'function') writeHash();   // the link to the 3D view, the Insights
    const s = document.querySelector(`[data-fac-ramp="${k}"]`); if (s) s.focus();   // the list is drawn anew
  });
  window.addEventListener('hashchange', () => { const ks = F.picksRead(location.hash).filter(k => st.docs[k]); ks.forEach(restyle); areasOn().filter(o => o.drawn).forEach(({ k }, i, all) => { if (F.vary(k, all.slice(0, i))) { restyle(k); savePicks(); ks.push(k); } }); if (ks.length) Core.activelayers.changed(); });   // a pasted address
  // The Earthquakes layer's minimum magnitude (the legend's picker, core/facilities.js quakeMin): redraw through the filter, the note and legend follow; the address keeps it (qm=)
  function quakeMin(v) {
    const was = F.quakeMin(); if (F.quakeMin(v) === was) return null;
    const d = st.docs.quakes; if (!d) return null;
    if (st.layers.quakes) { st.layers.quakes.clearLayers(); st.layers.quakes.addData(d); }
    const el = F.noteEl('quakes', document); el.innerHTML = esc(F.noteText('quakes', d, T('Home tab'))) + F.legendHtml('quakes', d);
    if (typeof writeHash === 'function') writeHash();
    return el;
  }
  document.addEventListener('change', (e) => { const t = e.target; if (!t || !t.matches || !t.matches('[data-quake-min]')) return; const el = quakeMin(+t.value), p = el && el.querySelector('[data-quake-min]'); if (p) p.focus(); });   // focus stays on the picker, drawn anew
  F.addHelp(HELP);   // the help buttons of these layers (app.js loads this script on the first click)
  // For js/points.js: a layer's file once it is loaded, the words of its note, and one of its points or areas opened on the map
  const doc = (k) => st.docs[k] || null, note = (k) => (st.docs[k] ? F.noteText(k, st.docs[k], T('Home tab')) : '');
  function open(k, f) { const l = st.layers[k] && st.layers[k].getLayers().find(x => x.feature === f); if (!l) return false; if (l.getBounds) { map.fitBounds(l.getBounds(), { maxZoom: 14, animate: false }); l.openPopup(); return true; } map.setView(l.getLatLng(), Math.max(map.getZoom(), 14), { animate: false }); l.openPopup(); return true; }
  return { show, hide, quakeMin, doc, note, open, LAYERS: F.LAYERS, TYPES: F.TYPES, commute: { pick: cmPick, side: (v) => { CM.side = v; cmRender(true); }, state: () => ({ id: CM.id, side: CM.side }),
    tool: () => { const ec = document.getElementById('ecCommute'); if (ec) ec.innerHTML = cmOn() ? cmTool() : ''; } } };   // the Analysis tab draws its copy of the picker when its panel is built
})();
