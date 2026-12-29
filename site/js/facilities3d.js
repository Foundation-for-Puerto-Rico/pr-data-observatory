/* PR Data Observatory: the public facility layers on the 3D view (MapLibre): public housing developments, fire and EMS stations, police stations, city halls,
   public libraries, historic places, reservoir levels, river flow, groundwater levels, rainfall and FPR's Eastern Region baseline (illegal dumping sites, and the municipal routes FPR traced, drawn as lines). The layers, their pop-ups, notes and help texts are core/facilities.js, shared with the 2D map, so both views draw the same
   points, say the same about what is counted and not drawn, and show the same pop-up (name, type, municipio, listing date, source; no contact fields).
   This script, the core file and their Spanish load the first time one of these layers or help buttons is used (twin3d.js facLoad); each file loads the first time
   its layer is switched on. The points go above the areas and under the base map's labels (twin3d.js slotBefore); an area layer (the FCC's broadband
   hexagons, `area` in core/facilities.js) is filled by class under the 3D buildings, with its legend under the layer's note. A sized layer (EIA's power plants,
   `sized`) draws each circle with the radius and color core/facilities.js gives it, largest underneath; a planned plant is hollow (MapLibre has no dashed circles). */
const Facilities3D = (() => {
  const F = Core.facilities, docs = {};
  const sw = (k) => $('#' + F.LAYERS[k].id);
  let hz = null;   // facility_hazards.json, loaded with the first tested layer
  F.quakeMin(Core.viewstate.parse(location.hash).qm || 2.5);   // the earthquakes' minimum magnitude of the address (qm=), before the layer is drawn
  F.picksRead(location.hash);   // the colors and the measures picked for these layers (fc=, fm=), before they are drawn
  /** The colors and measures picked, in the address (fc=, fm=). */
  const savePicks = () => history.replaceState(null, '', F.picksWrite(location.hash) || location.pathname + location.search);
  const areasOn = () => F.KEYS.filter(q => F.LAYERS[q].area && sw(q) && sw(q).checked).map(q => ({ k: q, drawn: !!map.getLayer('fac-' + q) && map.getLayoutProperty('fac-' + q, 'visibility') !== 'none' }));
  // The Earthquakes layer's minimum magnitude (the legend's picker, as on the 2D map): a MapLibre filter, the note and legend follow; the address keeps it (qm=)
  function quakeMin(v) {
    const was = F.quakeMin(); if (F.quakeMin(v) === was) return null;
    if (map.getLayer('fac-quakes')) map.setFilter('fac-quakes', F.pointFilter('quakes'));
    if (typeof writeState === 'function') writeState();
    if (!docs.quakes) return null;
    const el = F.noteEl('quakes', document); el.innerHTML = esc(F.noteText('quakes', docs.quakes, T('Columns by municipality → Any dataset'))) + F.legendHtml('quakes', docs.quakes);
    return el;
  }
  document.addEventListener('change', (e) => { const t = e.target; if (!t || !t.matches || !t.matches('[data-quake-min]')) return; const el = quakeMin(+t.value), p = el && el.querySelector('[data-quake-min]'); if (p) p.focus(); });   // focus stays on the picker, drawn anew
  const stepOf = (k) => { const a = F.areaSpec(k); return ['step', ['to-number', ['get', a.prop], -1], '#e0e0e0', 0, a.colors[0], ...a.breaks.flatMap((b, i) => [b, a.colors[i + 1]])]; };
  document.addEventListener('change', (e) => {   // an area layer's measure picker (the hexagon grid): new fill colors and legend
    const k = e.target && e.target.dataset && e.target.dataset.facMeasure; if (!k || !F.LAYERS[k] || !(F.LAYERS[k].area || F.sizedSpec(k))) return;
    (F.LAYERS[k].area || F.LAYERS[k].sized).pick = +e.target.value;
    restyle(k); savePicks(); if (typeof writeState === 'function') writeState();
  });
  /** The drawn layer and its legend, after another measure or other colors. */
  function restyle(k) {
    if (F.sizedSpec(k)) { if (docs[k] && map.getSource('fac-' + k)) { docs[k].features.forEach(f => { f.properties._c = F.sizedStyle(k, f.properties).color; }); map.getSource('fac-' + k).setData(docs[k]); } }   // points: the color of each circle
    else if (map.getLayer('fac-' + k)) { map.setPaintProperty('fac-' + k, 'fill-color', stepOf(k)); if (F.LAYERS[k].area.events) map.setFilter('fac-' + k, F.areaFilter(k, docs[k])); }   // the shaking: another earthquake
    if (docs[k]) F.noteEl(k, document).innerHTML = esc(F.noteText(k, docs[k], T('Columns by municipality → Any dataset'))) + F.legendHtml(k, docs[k]);
  }
  document.addEventListener('change', (e) => {   // the colors of a layer (the legend's "Colors" list, as on the 2D map; fc= in the address)
    const k = e.target && e.target.dataset && e.target.dataset.facRamp; if (!k || !F.LAYERS[k]) return;
    F.rampOf(k, e.target.value); restyle(k);
    savePicks();
    if (typeof writeState === 'function') writeState();
    const s = document.querySelector(`[data-fac-ramp="${k}"]`); if (s) s.focus();   // the list is drawn anew
  });
  window.addEventListener('hashchange', () => { F.picksRead(location.hash).filter(k => docs[k]).forEach(restyle); areasOn().filter(o => o.drawn).forEach(({ k }, i, all) => { if (F.vary(k, all.slice(0, i))) { restyle(k); savePicks(); } }); });   // a pasted address
  async function show(k) {
    const L0 = F.LAYERS[k], id = 'fac-' + k;
    const d = docs[k] || (docs[k] = await Data.json('data/' + L0.file));
    if (F.GAUGE[k] && F.GAUGE[k].first && !map.getSource(id)) await F.live(k, d);   // a layer whose live part adds points (the earthquakes of the last 30 days): read before its source is made
    if (L0.hazards && k !== 'schools') { hz = hz || await Data.json('data/' + F.HZ_FILE).catch(() => null); F.attachHazards(k, d, hz); }   // each point's hazard flags, before the source is made, so a click carries them
    if (!map.getSource(id)) {
      if (L0.sized) for (const f of d.features) { const z = F.sizedStyle(k, f.properties); Object.assign(f.properties, { _r: z.r, _c: z.color, _p: z.planned ? 1 : 0 }); }   // drawing values, added once to the loaded copy
      map.addSource(id, { type: 'geojson', data: d, attribution: T(L0.attribution) });
      if (L0.area) {   // the FCC's broadband hexagons: filled by class under the 3D buildings, with a thin outline
        const step = stepOf(k);
        const flt = F.areaFilter(k, d);   // the shaking: one earthquake's bands
        map.addLayer({ id, type: 'fill', source: id, ...(flt ? { filter: flt } : {}), paint: { 'fill-color': step, 'fill-opacity': L0.area.fill || .72, 'fill-outline-color': L0.area.outline || 'rgba(255,255,255,.6)' } }, map.getLayer('buildings-3d') ? 'buildings-3d' : slotBefore('fac-'));
      } else if (L0.sized) map.addLayer({ id, type: 'circle', source: id, ...(F.pointFilter(k) ? { filter: F.pointFilter(k) } : {}), layout: { 'circle-sort-key': ['-', 0, ['get', '_r']] }, paint: { 'circle-color': ['get', '_c'], 'circle-radius': ['get', '_r'],
        'circle-opacity': ['case', ['==', ['get', '_p'], 1], .25, .85], 'circle-stroke-color': ['case', ['==', ['get', '_p'], 1], ['get', '_c'], '#424242'], 'circle-stroke-width': ['case', ['==', ['get', '_p'], 1], 2, 1] } }, slotBefore('fac-'));
      else if (L0.line) {   // FPR's traced routes; the público routes; the simulated connections, colored by class, wider where more workers travel, dashed
        const l = L0.line === true ? {} : L0.line, w = l.width;
        const color = l.colors ? ['match', ['to-string', ['get', l.prop]], ...Object.entries(l.colors).flat(), L0.color] : L0.color;
        const byClass = l.widths && ['match', ['to-string', ['get', l.prop]], ...Object.entries(l.widths).flat(), 1.5];   // the transmission lines: a width for each voltage
        const width = w ? ['+', w.lo, ['*', w.hi - w.lo, ['sqrt', ['min', 1, ['/', ['max', 0, ['to-number', ['get', w.prop], 0]], w.max]]]]] : byClass ? ['interpolate', ['linear'], ['zoom'], 8, ['*', .7, byClass], 14, ['*', 1.6, byClass]] : l.weight ? ['interpolate', ['linear'], ['zoom'], 8, l.weight * .6, 14, l.weight * 1.5] : ['interpolate', ['linear'], ['zoom'], 8, 2, 14, 5];
        map.addLayer({ id, type: 'line', source: id, layout: { 'line-cap': l.dash ? 'butt' : 'round', 'line-join': 'round' }, paint: { 'line-color': color, 'line-width': width, 'line-opacity': l.opacity || .9, ...(l.dash ? { 'line-dasharray': [2, 1.6] } : {}) } }, l.under && map.getLayer(l.under) ? l.under : slotBefore('fac-'));   // line.under: drawn under that layer (cables are not dashed here: MapLibre's dash cannot vary by feature)
      }
      else map.addLayer({ id, type: 'circle', source: id, paint: { 'circle-color': L0.color, 'circle-radius': ['interpolate', ['linear'], ['zoom'], 8, 3.5, 12, 5, 16, 7.5], 'circle-opacity': .95, 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 1.2 } }, slotBefore('fac-'));
      clickable(id, L0.area ? 'area' : L0.line ? 'line' : 'point', f => F.popup(k, f.properties, d));   // twin3d.js's click dispatcher shows it when the point is on top
      hoverCursor(id);
      F.noteEl(k, document).innerHTML = esc(F.noteText(k, d, T('Columns by municipality → Any dataset'))) + F.legendHtml(k, d);   // where this view shows the counts by municipio; an area layer's legend
    }
    const on = sw(k).checked; if (on && F.vary(k, areasOn())) { restyle(k); savePicks(); }
    map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
    F.noteEl(k, document).hidden = !on;
    if (k === 'districts') distShow(F.DIST.pick, false);
    if (on && F.GAUGE[k] && !F.GAUGE[k].first) F.live(k, d).then(() => { F.noteEl(k, document).innerHTML = esc(F.noteText(k, d, T('Columns by municipality → Any dataset'))) + F.legendHtml(k, d); });   // the latest USGS readings, as on the 2D map; the legend stays
  }
  function hide(k) { if (map.getLayer('fac-' + k)) map.setLayoutProperty('fac-' + k, 'visibility', 'none'); const el = document.getElementById('facNote-' + k); if (el) el.hidden = true; if (k === 'districts') distShow(F.DIST.pick, false); }
  // ── Legislative districts (decision 127): the district picked under the layer alone, a light veil over the rest of the island and the camera framed on it,
  // draped with the districts under the 3D buildings; the veil and the line are not clickable, so every district still opens its pop-up
  function distShow(v, fit) {
    F.DIST.pick = v || ''; const d = docs.districts, SRC = 'dist-pick';
    const card = document.querySelector('[data-district-card]'); if (card && d) card.innerHTML = F.distCard(d, F.DIST.pick);
    const parts = d && sw('districts').checked ? F.distParts(d, F.DIST.pick) : null;
    ['dist-veil', 'dist-line'].forEach(id => map.getLayer(id) && map.setLayoutProperty(id, 'visibility', parts ? 'visible' : 'none'));
    if (!parts) return;
    const data = { type: 'FeatureCollection', features: [...parts.outside.map(f => ({ type: 'Feature', geometry: f.geometry, properties: { in: 0 } })), ...parts.inside.map(f => ({ type: 'Feature', geometry: f.geometry, properties: { in: 1 } }))] };
    if (map.getSource(SRC)) map.getSource(SRC).setData(data);
    else {
      map.addSource(SRC, { type: 'geojson', data });
      const before = map.getLayer('buildings-3d') ? 'buildings-3d' : slotBefore('fac-');
      map.addLayer({ id: 'dist-veil', type: 'fill', source: SRC, filter: ['==', ['get', 'in'], 0], paint: { 'fill-color': '#ffffff', 'fill-opacity': .6 } }, before);
      map.addLayer({ id: 'dist-line', type: 'line', source: SRC, filter: ['==', ['get', 'in'], 1], paint: { 'line-color': '#1d2433', 'line-width': 3, 'line-opacity': .95 } }, before);
    }
    if (fit !== false) { let w = 180, s = 90, e = -180, n = -90; const walk = (a) => { if (typeof a[0] === 'number') { w = Math.min(w, a[0]); e = Math.max(e, a[0]); s = Math.min(s, a[1]); n = Math.max(n, a[1]); } else a.forEach(walk); };
      parts.inside.forEach(f => walk(f.geometry.coordinates)); fitTo([[w, s], [e, n]]); }
  }
  document.addEventListener('change', (e) => { const t = e.target; if (t && t.matches && t.matches('[data-district-pick]')) distShow(t.value); });
  F.addHelp(HELP);   // the help buttons of these layers (twin3d.js loads this script on the first click of one)
  return { show, hide, quakeMin };
})();
