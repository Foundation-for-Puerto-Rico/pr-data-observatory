/* PR Data Observatory: "Earthquake shaking by magnitude", the fifth section of the Simulations page (simulations.html; docs/simulations.md). The maps are the USGS's ShakeMaps:
   data/quake_shaking.json (quake_shaking.py) holds, for four earthquakes that happened and one scenario, the zones of equal intensity and the 2020 residents in each one by
   municipio. The page goes from the smallest magnitude to the largest. Nothing loads until the section comes near. The earthquake is kept in the address (#eq=<0 to 4>), beside
   the other sections' parts. */
(function (root) {
  'use strict';
  const COLORS = { 4: '#80ffff', 5: '#7cff90', 6: '#ffff00', 7: '#ffc600', 8: '#ff9100', 9: '#fd0000' };   // the USGS's own colors, as on the map's shaking layer (js/core/facilities.js)
  const VERY = 7;   // VII, very strong: from here on ordinary buildings are damaged

  /** The residents with an intensity of c or more, from their counts by class (IV or less, V ... IX or more). */
  const from = (pop, c) => pop.slice(c - 4).reduce((a, b) => a + b, 0);
  /** The municipios from the most shaken: by their residents at VIII or more, then VII, and so on down. [{ geoid, name, n: their counts for the earthquake }]. */
  const ranked = (D, i) => D.geo.ids.map((geoid, k) => ({ geoid, name: D.geo.names[k], n: D.pop[k][i] })).sort((a, b) => { for (let c = 9; c > 4; c--) { const d = from(b.n, c) - from(a.n, c); if (d) return d; } return a.name.localeCompare(b.name, 'es'); });
  function readHash(h, n) { const v = new URLSearchParams(String(h || '').replace(/^#/, '')).get('eq'); return /^\d$/.test(v || '') && +v < n ? +v : 0; }
  const writeHash = (h, i) => [...String(h || '').replace(/^#/, '').split('&').filter(p => p && !/^eq=/.test(p)), `eq=${i}`].join('&');
  root.QuakePage = { COLORS, from, ranked, readHash, writeHash };

  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  if (!doc || !$('#eqMap')) return;
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v) => Number(v).toLocaleString(loc(), { maximumFractionDigits: 0 });
  const pct = (v) => Number(v).toLocaleString(loc(), { maximumFractionDigits: v < 1 ? 1 : 0 });
  const mag = (v) => Number(v).toLocaleString(loc(), { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const day = (t) => new Date(t + 'T12:00:00Z').toLocaleDateString(loc(), { month: 'long', year: 'numeric', timeZone: 'UTC' });   // the month and the year: the file's day is in UTC, one more than Puerto Rico's in 1943
  const NAMES = () => [T('IV or less, light'), T('V, moderate'), T('VI, strong'), T('VII, very strong'), T('VIII, severe'), T('IX or more, violent')];
  let D, at = 0, map, zones, start0, touched = false;

  const io = new IntersectionObserver((e) => { if (e.some(x => x.isIntersecting)) { io.disconnect(); open(); } }, { rootMargin: '500px' });
  io.observe($('#quakes'));

  async function open() {
    try { let G; [D, G] = await Promise.all([fetchJson('data/quake_shaking.json'), fetchJson('data/municipios.geojson')]); at = readHash(root.location.hash, D.events.length); begin(G); show(); chart(); }
    catch (e) { const s = $('#eqStatus'); s.hidden = false; s.textContent = T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }); }
  }
  const label = (e) => (e.t ? T('Magnitude {m}, {date}', { m: mag(e.m), date: day(e.t) }) : T('Magnitude {m}, USGS scenario', { m: mag(e.m) }));

  function begin(G) {
    map = L.map('eqMap', { minZoom: 7, maxZoom: 12, zoomSnap: 0.5, maxBounds: [[16.4, -68.85], [19.9, -64.0]] });   // the USGS's grid is of about 1.8 km: closer says nothing more
    home();
    root.SimulationsPage.basemap(map);
    map.createPane('eqLand').style.zIndex = 450;   // the municipios over the zones, in both themes
    L.geoJSON(G, { pane: 'eqLand', interactive: false, style: { color: '#1F1F1F', weight: 1, fill: false } }).addTo(map);
    $('#eqHome').addEventListener('click', home);
    root.SimPlayer.create($('#eqPlayer'), { steps: D.events.map(e => mag(e.m)), names: D.events.map(label), group: T('Earthquake magnitude'), ms: 2600, start: at, on: (i) => { touched = true; at = i; show(); } });
    $('#eqLegend').innerHTML = `<b>${esc(T('Shaking intensity (Modified Mercalli)'))}</b>` + NAMES().map((l, i) => `<span><i style="background:${COLORS[i + 4]}"></i>${esc(l)}</span>`).join('') + `<span><i class="eq-k"></i>${esc(T('where the earthquake starts'))}</span>`;
  }
  function home() { map.fitBounds([[17.7, -67.35], [19.3, -65.2]], { animate: false }); }

  function show() {
    const e = D.events[at], very = from(e.pop, VERY), names = NAMES();
    if (zones) zones.remove();
    if (start0) start0.remove();
    zones = L.geoJSON({ type: 'FeatureCollection', features: D.zones.features.filter(f => f.properties.e === e.id) }, { style: (f) => ({ color: '#4A4A4A', weight: 0.8, fillColor: COLORS[f.properties.c], fillOpacity: 0.65 }),
      onEachFeature: (f, l) => l.bindTooltip(() => esc(names[f.properties.c - 4]), { sticky: true }) }).addTo(map);
    start0 = L.marker([e.lat, e.lon], { icon: L.divIcon({ className: 'eq-start', html: '★', iconSize: [28, 28] }), keyboard: false }).bindTooltip(() => esc(T('where the earthquake starts'))).addTo(map);
    const card = (v, l) => `<div class="su-fig"><b>${esc(v)}</b><span>${esc(l)}</span></div>`;
    $('#eqNow').innerHTML = `<b>${esc(label(e))}</b> <span>${esc(e.t ? T('it happened; the residents are those of 2020') : T('it has not happened'))}</span>`;
    $('#eqFigures').innerHTML = card(fmt(very), T('residents with very strong shaking or more (VII and up)')) + card(pct(100 * very / D.residents) + '%', T('of the residents of Puerto Rico'))
      + card(fmt(from(e.pop, 8)), T('of them, with severe shaking or more (VIII and up)'));
    $('#eqBasis').textContent = !e.t ? T('A scenario of the USGS, calculated with a model. It does not say when or whether it will happen.')
      : e.stations ? T('The USGS estimated this map from {s} seismic stations, {r} reports of what people felt and a model.', { s: fmt(e.stations), r: fmt(e.reports) })
        : e.reports ? T('The USGS rebuilt this map from {r} historical reports and a model.', { r: fmt(e.reports) }) : T('The USGS rebuilt this map with a model alone, without reports from the time. It is the least certain of the four that happened.');
    $('#eqMap').setAttribute('aria-label', T('Map of the intensity of the shaking: {quake}', { quake: label(e) }));
    $('#eqMap').dataset.done = e.id;
    table();
    if (touched) root.history.replaceState(null, '', '#' + writeHash(root.location.hash, at));   // the address changes only when the visitor does
  }

  function chart() {
    const V = D.events.map(e => from(e.pop, VERY)), title = T('Residents with very strong shaking or more, by earthquake');
    root.Core.charts.bar($('#eqChart'), { title, aria: title, labels: D.events.map(label), short: (l, i) => mag(D.events[i].m), head: T('Earthquake'), values: true, stacked: false,
      series: [{ name: T('Residents with very strong shaking or more'), role: 'pr', values: V }], format: (v) => fmt(v), csv: { name: 'quake_shaking_residents.csv', from: ['quake_shaking.json'] } });
  }

  function table() {
    const e = D.events[at], R = ranked(D, at), cols = [7, 8, 9].reduce((a, c) => (c < 9 || from(e.pop, 9) ? [...a, c] : a), [4, 5, 6]), short = { 4: T('IV or less'), 9: T('IX or more') }, roman = { 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII' };
    $('#eqTable').innerHTML = `<table class="pm-table"><caption>${esc(T('Residents of each municipio by the intensity of the shaking, from the most shaken. {quake}. Select a municipio to see it on the map.', { quake: label(e) }))}</caption>
      <thead><tr><th scope="col">${esc(T('Municipio'))}</th>${cols.map(c => `<th scope="col" class="num">${esc(short[c] || roman[c])}</th>`).join('')}</tr></thead>
      <tbody>${R.map(r => `<tr><th scope="row"><button type="button" class="su-go" data-m="${r.geoid}">${esc(r.name)}</button></th>${cols.map(c => `<td class="num">${fmt(r.n[c - 4])}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  }
  $('#eqTable').addEventListener('click', (ev) => {
    const b = ev.target.closest('.su-go'); if (!b) return;
    const [w, s, e, n] = D.geo.boxes[D.geo.ids.indexOf(b.dataset.m)];
    map.fitBounds([[s, w], [n, e]], { animate: false });
    $('#eqMap').scrollIntoView({ block: 'nearest' });
  });
})(typeof window !== 'undefined' ? window : globalThis);
