/* PR Data Observatory: the page "15 minutes from here" (reach-15.html, Knowledge Area).
   Loads data/reach15.json (reach15.py: the 5:00 to 5:15 p.m. weekday timetable of ATI and the municipal systems with a current feed, and the outline of the
   San Juan metro area) and data/roads.bin (roads.py: the road graph, read by js/roads.js). A visitor selects a point inside the metro area; js/reach15.js
   computes the street area reached in 15 minutes by six ways of moving, which this file draws on a Leaflet map (a canvas over it, growing from 0 to 15
   minutes one mode at a time) and as a bar chart. Every visible string goes through T(); its Spanish is in i18n_src/es/reach15.json, written by
   docs/analysis/reach15-2026-12/make_page.py. The point and the rush-hour factor are kept in the address (#p=<lat>,<lng>&r=<factor>). */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  const lang = () => (root.I18N && I18N.lang === 'es' ? 'es' : 'en');
  const loc = () => (lang() === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 1) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const day = (iso) => !iso ? '—' : new Date(iso + 'T12:00:00Z').toLocaleDateString(loc(), { year: 'numeric', month: 'long', day: 'numeric', timeZone: 'UTC' });
  const escH = (s) => (typeof esc === 'function' ? esc(s) : String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'));
  const START = [-66.0505, 18.399];   // Río Piedras, the first point shown
  const MINUTES = 15, BUDGET = MINUTES * 60, GROW_MS = 2200, HOLD_MS = 500, END_MS = 2500;

  // the line under each mode's name in the chart
  function note(m, r) {
    const Rch = root.Reach, sp = Rch.SPEED;
    if (m.id === 'walk') return T('{v} km/h', { v: fmt(Rch.P.WALK_MS * 3.6, 1) });
    if (m.id === 'transit') return Tn(m.stops, 'timetable · {n} stop reached', 'timetable · {n} stops reached');
    if (m.id === 'car_rush') return T('free-flow speed × {f} · estimate from Vienna', { f: fmt(r, 2) });
    if (m.id === 'scooter') return T('{v} km/h · estimate from Vienna', { v: fmt(sp.scooter, 1) });
    if (m.id === 'bike') return T('{v} km/h · estimate from Vienna', { v: fmt(sp.bike, 1) });
    return T('free-flow speed, in theory');
  }

  /** The sentences about the timetables in use, written from the data (reach15.json changes at night; text written by hand would go stale).
      leftOut: the stops with no street near them, which the engine does not use. */
  function transitText(TT, leftOut) {
    const of = (f) => TT.systems.filter(f).map((s) => s[0]), list = (a) => (root.I18N && I18N.list ? I18N.list(a) : a.join(', '));
    const ati = (TT.operators.find((o) => o[0] === 'ati') || [0, 0, 0])[2];
    const runs = of((s) => s[1] === 'current' && s[2] > 0), idle = of((s) => s[1] === 'current' && !s[2]), ended = of((s) => s[1] === 'ended'), none = of((s) => s[1] === 'none');
    const out = [Tn(ati, 'With the timetables current on {d}, ATI has {n} trip that leaves between 5:00 and 5:15 p.m.', 'With the timetables current on {d}, ATI has {n} trips that leave between 5:00 and 5:15 p.m.', { n: fmt(ati, 0), d: day(TT.as_of) })];
    if (runs.length) out.push(Tn(runs.length, 'The municipal system of {m} also has trips at that time.', 'The municipal systems of {m} also have trips at that time.', { m: list(runs) }));
    if (idle.length) out.push(Tn(idle.length, 'The timetable of {m} is current but adds no trip at that time (it gives times only at a few stops, or its service ends by 5:00).', 'The timetables of {m} are current but add no trip at that time (they give times only at a few stops, or their service ends by 5:00).', { m: list(idle) }));
    if (ended.length) out.push(Tn(ended.length, 'The timetable of {m} has ended, so its buses are left out.', 'The timetables of {m} have ended, so their buses are left out.', { m: list(ended) }));
    if (none.length) out.push(Tn(none.length, '{m} reports a bus system to the National Transit Database but publishes no timetable.', '{m} report a bus system to the National Transit Database but publish no timetable.', { m: list(none) }));
    if (leftOut) out.push(Tn(leftOut, '{n} stop has no street within 300 m and is left out.', '{n} stops have no street within 300 m and are left out.', { n: fmt(leftOut, 0) }));
    return out;
  }

  // ── The page ──
  if (doc && $('#rcMap')) start();

  function start() {
    const status = $('#rcStatus');
    const S = { at: START.slice(), rush: root.Reach.SPEED.rush };
    readHash(S);
    $('#rcRush').value = S.rush; $('#rcRushOut').textContent = fmt(S.rush, 2);
    const map = L.map('rcMap', { maxZoom: 17, minZoom: 10, zoomControl: true }).setView([S.at[1], S.at[0]], 13);
    const pin = L.circleMarker([S.at[1], S.at[0]], { radius: 7, color: '#d7301f', weight: 3, fillOpacity: 0.9 }).addTo(map);
    // the reached cells on a canvas over the map, redrawn on every frame and every pan or zoom
    const cv = L.DomUtil.create('canvas', 'rc-canvas'), ctx = cv.getContext('2d');
    map.getPanes().overlayPane.appendChild(cv); cv.style.pointerEvents = 'none';
    const A = { modes: [], k: 0, t: 0, playing: !root.matchMedia('(prefers-reduced-motion: reduce)').matches, last: 0, running: false };
    let R = null, TT = null, SN = null;

    function draw() {
      const sz = map.getSize(), dpr = root.devicePixelRatio || 1;
      if (cv.width !== sz.x * dpr || cv.height !== sz.y * dpr) { cv.width = sz.x * dpr; cv.height = sz.y * dpr; cv.style.width = sz.x + 'px'; cv.style.height = sz.y + 'px'; }
      L.DomUtil.setPosition(cv, map.containerPointToLayerPoint([0, 0]));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, sz.x, sz.y);
      if (!A.modes.length) return;
      const at = S.at, p0 = map.latLngToContainerPoint([at[1], at[0]]);
      const sx = (map.latLngToContainerPoint([at[1], at[0] + 0.01]).x - p0.x) / 0.01, sy = (map.latLngToContainerPoint([at[1] + 0.01, at[0]]).y - p0.y) / 0.01;   // linear lng/lat to pixels around the point: fine at metro scale
      const shown = A.modes.slice(0, A.k + 1).map((m, i) => [m, i < A.k ? BUDGET : A.t]).reverse();   // larger first, so smaller ones sit on top
      for (const [m, until] of shown) {
        const { x, y, t, cellM } = m.cells, w = Math.abs(cellM / (111320 * Math.cos(at[1] * Math.PI / 180)) * sx) + 0.6, h = Math.abs(cellM / 110574 * sy) + 0.6;
        ctx.globalAlpha = 0.82; ctx.fillStyle = m.color;
        for (let i = 0; i < t.length; i++) if (t[i] <= until) ctx.fillRect(p0.x + (x[i] - at[0]) * sx - w / 2, p0.y + (y[i] - at[1]) * sy - h / 2, w, h);
      }
      ctx.globalAlpha = 1;
      const m = A.modes[A.k];
      $('#rcNow').innerHTML = `<b><i class="rc-key" style="background:${m.color}"></i>${escH(T(m.label))}</b><span>${escH(T('{n} min', { n: fmt(Math.min(A.t, BUDGET) / 60, 1) }))}</span>`;
    }
    function tick(now) {
      if (!A.playing || !A.modes.length) { A.running = false; return; }
      const dt = A.last ? now - A.last : 0; A.last = now;
      A.t += dt / GROW_MS * BUDGET;
      const last = A.k === A.modes.length - 1, hold = (last ? END_MS : HOLD_MS) / GROW_MS * BUDGET;
      if (A.t > BUDGET + hold) { A.k = last ? 0 : A.k + 1; A.t = 0; }
      draw(); root.requestAnimationFrame(tick);
    }
    function play(on) { A.playing = on; $('#rcPlay').textContent = on ? T('Pause') : T('Play'); if (on) go(); }
    function go() { if (!A.running) { A.running = true; A.last = 0; root.requestAnimationFrame(tick); } }
    map.on('move zoom viewreset resize', draw);
    $('#rcPlay').textContent = A.playing ? T('Pause') : T('Play');
    $('#rcPlay').addEventListener('click', () => play(!A.playing));
    $('#rcReplay').addEventListener('click', () => { A.k = 0; A.t = 0; draw(); if (!A.playing) play(true); });

    function warn(msg) { status.textContent = msg; status.className = 'pm-small rc-warn'; }
    function run(fit) {
      S.rush = +$('#rcRush').value; $('#rcRushOut').textContent = fmt(S.rush, 2);
      if (!root.Reach.inArea(TT.area, S.at[0], S.at[1])) { warn(T('That point is outside the San Juan metro area of this page. Select a point inside the outline.')); return; }
      const t0 = performance.now(), r = root.Reach.reachAll(R, S.at[0], S.at[1], MINUTES, { rush: S.rush }, TT, SN);
      if (!r) { warn(T('There is no street within 300 m of that point, apart from expressways. Select another.')); return; }
      writeHash(S);
      status.className = 'pm-small';
      status.textContent = T('Point {lat}, {lng} · {m} m from the nearest street · computed in {ms} ms', { lat: S.at[1].toFixed(4), lng: S.at[0].toFixed(4), m: Math.round(r.snapM), ms: Math.round(performance.now() - t0) });
      const walk = r.modes[0].km2, max = Math.max(...r.modes.map(m => m.km2)), rows = [...r.modes].sort((a, b) => a.km2 - b.km2);
      $('#rcChart').innerHTML = `<div class="rc-rows" role="list" aria-label="${escH(T('Square kilometers of streets reached in {n} minutes, by way of moving', { n: MINUTES }))}">${rows.map(m => {
        const bar = m.theory ? 'rc-bar rc-theory' : m.borrowed ? 'rc-bar rc-borrowed' : 'rc-bar';
        return `<div class="rc-row" role="listitem"><div><b><i class="rc-key" style="background:${m.color}"></i>${escH(T(m.label))}${m.borrowed ? '*' : ''}</b><small>${escH(note(m, S.rush))}</small></div>`
          + `<div class="rc-track"><div class="${bar}" style="--c:${m.color};width:calc((100% - 150px) * ${(m.km2 / max).toFixed(4)})"></div><span class="rc-val">${escH(T('{a} km² · ×{x}', { a: fmt(m.km2), x: fmt(m.km2 / walk) }))}</span></div></div>`;
      }).join('')}</div>`;
      $('#rcChart').dataset.done = '1';
      const big = rows[rows.length - 1].cells; let w = Infinity, e = -Infinity, s = Infinity, n = -Infinity;
      for (let i = 0; i < big.x.length; i++) { const x = big.x[i], y = big.y[i]; if (x < w) w = x; if (x > e) e = x; if (y < s) s = y; if (y > n) n = y; }
      if (fit && big.x.length) map.fitBounds([[s, w], [n, e]], { padding: [10, 10], animate: false });
      A.modes = rows; A.k = A.playing ? 0 : rows.length - 1; A.t = A.playing ? 0 : BUDGET; draw();
      if (A.playing) go();
    }

    Promise.all([
      fetchRetry('data/roads.bin', (r) => r.arrayBuffer()),
      fetchJson('data/reach15.json'),
    ]).then(([buf, tt]) => {
      R = new Roads(buf); TT = tt; SN = root.Reach.stopNodes(R, TT);
      L.geoJSON({ type: 'MultiPolygon', coordinates: TT.area.outline }, { interactive: false, style: { color: '#1d2433', weight: 1.5, dashArray: '4 4', fill: false } }).addTo(map);
      $('#rcWindow').textContent = T('Timetable of a typical weekday, 5:00 to 5:15 p.m., from the feeds current on {d}: {n} trips.', { d: day(TT.as_of), n: fmt(TT.trips, 0) });
      $('#rcSystems').textContent = transitText(TT, SN.filter((s) => !s).length).join(' '); $('#rcSystems').hidden = false;
      map.on('click', (e) => { S.at = [e.latlng.lng, e.latlng.lat]; pin.setLatLng(e.latlng); status.className = 'pm-small'; status.textContent = T('Computing…'); root.setTimeout(() => run(true), 10); });
      $('#rcRush').addEventListener('change', () => run(false));
      $('#rcRush').addEventListener('input', () => { $('#rcRushOut').textContent = fmt(+$('#rcRush').value, 2); });
      run(true);
      $('#rcMap').dataset.done = '1';
      basemap(map);
    }, (e) => warn(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message })));
  }

  // the base map (js/core/basemap.js: OpenFreeMap vector tiles under the map's layers), after the page is ready, as on the WCRP maps (docs/basemap.md)
  function basemap(map) {
    const s = doc.createElement('script'); s.src = 'js/core/basemap.js?v=8';
    s.onload = () => {
      let h = null;
      try { h = Core.basemap.leaflet(map); } catch (e) { map.getContainer().dataset.basemap = 'off'; return; }
      // the base map follows the light and dark theme (js/i18n.js fires "themechange"), as in ws_map.js; this page offers no style of its own to keep
      doc.addEventListener('themechange', () => { try { if (h && h.set) h.set(Core.basemap.defaultOf('2d')); } catch (e) { /* the map keeps its style */ } });
    };
    s.onerror = () => { map.getContainer().dataset.basemap = 'off'; };
    doc.body.appendChild(s);
  }

  function readHash(S) {
    const q = new URLSearchParams((root.location.hash || '').slice(1)), p = (q.get('p') || '').split(',').map(Number), r = +q.get('r');
    if (p.length === 2 && p.every(isFinite)) S.at = [p[1], p[0]];
    if (r >= 0.3 && r <= 1) S.rush = r;
  }
  function writeHash(S) {
    const h = `p=${S.at[1].toFixed(5)},${S.at[0].toFixed(5)}` + (Math.abs(S.rush - root.Reach.SPEED.rush) > 1e-9 ? `&r=${S.rush.toFixed(2)}` : '');
    if ((root.location.hash || '').slice(1) !== h) root.history.replaceState(null, '', '#' + h);
  }

  root.Reach15Page = { note, transitText };
  if (typeof module !== 'undefined') module.exports = root.Reach15Page;
})(typeof window !== 'undefined' ? window : globalThis);
