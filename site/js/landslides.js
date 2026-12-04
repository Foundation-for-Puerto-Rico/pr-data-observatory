/* PR Data Observatory: the Hurricane María landslides page (landslides-maria.html, Knowledge Area).
   Loads data/landslides_maria.json (docs/analysis/landslides-maria-2026-11/make_data.py: for each barrio, the landslides mapped after María per km²,
   mean slope, mean yearly rain, the USGS susceptibility share, its dominant soil order and the log model's fitted value and residual; the four measures
   the analyst kept, with their change in % and interval) and data/barrios.geojson. It draws: a map, side by side with the USGS susceptibility or alone
   with each barrio against what the model expects, in 2D or 3D, for the whole island or the Eastern Region; a card per kept measure (two barrios alike
   in everything but that measure); landslides per km² by dominant soil order; two scatter plots; and the model's residual charts. The text that
   interprets the numbers is the analyst's. Every visible string goes through T(): its Spanish is in i18n_src/es/landslides.json. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s);
  const lang = () => (root.I18N && I18N.lang === 'es' ? 'es' : 'en');
  const loc = () => (lang() === 'es' ? 'es-PR' : 'en-US');
  const f = (v, d = 1) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const share = (v, d = 1) => `${f(v, d)}${lang() === 'es' ? ' %' : '%'}`;
  const BLUE = '#205D7B', NONE = '#d0d4da', L2 = Math.log(2);
  const ORDER = () => ({ alfisols: T('Alfisols'), aridisols: T('Aridisols'), entisols: T('Entisols'), histosols: T('Histosols'), inceptisols: T('Inceptisols'),
    mollisols: T('Mollisols'), oxisols: T('Oxisols'), spodosols: T('Spodosols'), ultisols: T('Ultisols'), vertisols: T('Vertisols') });
  const CAT = { ultisols: '#FF4D38', inceptisols: '#FFA600', oxisols: '#B56D00', mollisols: '#A6BF33', alfisols: '#338CB3', entisols: '#8FCAE8',
    vertisols: '#47560F', aridisols: '#c9ced8', histosols: '#2A2E2E', spodosols: '#BDE0F2' };
  const RAMP = ['#BDE0F2', '#8FCAE8', '#5FAFDA', '#338CB3', '#205D7B'];
  let D;

  if (doc) Promise.all([fetchJson('data/landslides_maria.json'), fetchJson('data/barrios.geojson')]).then(([d, g]) => { D = d; D.geo = g; start(); }, (e) => {
    $('#lsCards').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`;
  });

  function start() {
    $('#lsN').textContent = f(D.n_model, 0);
    cards(); orders(); scatter('#lsSlope', 'slope', T('Mean slope (%)')); scatter('#lsRain', 'rain', T('Mean yearly rain (mm)')); residuals();
    if (root.maplibregl) maps(); else $('#lsMaps').innerHTML = `<p class="pm-p">${esc(T('The map could not be loaded. Check your connection and reload.'))}</p>`;
  }

  // ── Cards: two barrios alike in everything but one measure (A with an example value and 10 landslides per km², B with one standard
  //    deviation more). One line says the difference; B's bar shows the same 10 in grey and the extra (or what it has less) apart. ──
  function cards() {
    const W = {
      pendiente_promedio_pct: [T('Mean slope'), 20, (x, v) => T('{x} · {v} slope', { x, v }), ''],
      pct_permeabilidad_baja: [T('Soil of low permeability'), 1, (x, v) => T('{x} · {v} of the land', { x, v }), T('Compared with moderately high permeability.')],
      pct_orden_alfisols: [T('Soil: alfisols'), 10, (x, v) => T('{x} · {v} of the land', { x, v }), T('Compared with inceptisols.')],
      pct_orden_ultisols: [T('Soil: ultisols'), 10, (x, v) => T('{x} · {v} of the land', { x, v }), T('Compared with inceptisols.')],
    };
    const K = D.kept.slice().sort((a, b) => b.pct - a.pct), top = Math.max(10, ...K.map((c) => 10 * (1 + c.pct / 100)));
    const w = (v) => `${(100 * v / top).toFixed(1)}%`;
    const row = (label, inner, v) => `<div class="ls-row"><span class="ls-lab">${esc(label)}</span><span class="ls-track"><span class="ls-bar">${inner}</span></span><span class="ls-num">${esc(f(v, 0))}</span></div>`;
    const seg = (v, cls) => `<i class="${cls}" style="width:${w(v)}"></i>`;
    $('#lsCards').innerHTML = K.map((c) => {
      const [name, base, label, ref] = W[c.variable], b = 10 * (1 + c.pct / 100), diff = b - 10, n = Math.round(Math.abs(diff)), up = diff >= 0;
      const big = (up ? (n === 1 ? T('+{n} landslide per km²', { n }) : T('+{n} landslides per km²', { n }))
        : (n === 1 ? T('−{n} landslide per km²', { n }) : T('−{n} landslides per km²', { n })))
        + ' · ' + (up ? T('{p} more than A', { p: share(Math.abs(c.pct), 0) }) : T('{p} fewer than A', { p: share(Math.abs(c.pct), 0) }));
      const lo = 10 * (1 + c.low / 100), hi = 10 * (1 + c.high / 100);
      const barB = up ? seg(10, 'ls-same') + seg(diff, 'ls-extra') : seg(b, 'ls-same') + seg(-diff, 'ls-less');
      return `<div class="ls-card"><h3>${esc(name)}</h3>
        <p class="ls-head">${esc(big)}</p>
        ${row(label('A', share(base, 0)), seg(10, 'ls-same'), 10)}${row(label('B', share(base + c.sd)), barB, b)}
        <p class="ls-ic" style="margin-top:8px">${esc([ref, T('It could be between {low} and {high} per km².', { low: f(lo, 1), high: f(hi, 1) })].filter(Boolean).join(' '))}</p></div>`;
    }).join('');
  }

  // ── Landslides per km² by dominant soil order (no model) ──
  function orders() {
    const O = D.by_order, N = ORDER(), W = 860, row = 30, L = 130, R = 150, T0 = 6, H = T0 + O.length * row + 6, mx = Math.max(...O.map((o) => o[4]));
    let s = '';
    O.forEach(([o, nb, , , rate], i) => {
      const y = T0 + i * row, w = (W - L - R) * rate / mx;
      s += `<text class="lab" x="${L - 10}" y="${y + 18}" text-anchor="end">${esc(N[o])}</text><rect x="${L}" y="${y + 5}" width="${Math.max(w, 1)}" height="${row - 10}" rx="3" fill="${CAT[o]}"/>`;
      s += `<text class="val" x="${L + w + 6}" y="${y + 18}">${f(rate, 2)}</text><text class="tick" x="${W - 4}" y="${y + 18}" text-anchor="end">${esc(nb === 1 ? T('1 barrio') : T('{n} barrios', { n: f(nb, 0) }))}</text>`;
    });
    $('#lsOrders').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('Landslides per km² by the dominant soil order'))}">${s}</svg>`;
  }

  // ── Scatter plots (vertical axis on a log scale) ──
  function scatter(id, k, label) {
    const P = Object.values(D.barrios).filter((b) => b.fit != null), W = 420, H = 300, L = 58, R = 24, T0 = 8, B = 40;
    const xs = P.map((b) => b[k]), x0 = Math.min(...xs), x1 = Math.max(...xs), ly = (v) => Math.log10(1 + v), y1 = ly(Math.max(...P.map((b) => b.y)));
    const X = (v) => L + (v - x0) / (x1 - x0) * (W - L - R), Y = (v) => T0 + (1 - ly(v) / y1) * (H - T0 - B);
    let s = '';
    [0, 1, 10, 100].filter((v) => ly(v) <= y1).forEach((v) => { s += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e4e7ec"/><text class="tick" x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${v}</text>`; });
    for (let j = 0; j <= 4; j++) { const v = x0 + (x1 - x0) * j / 4; s += `<text class="tick" x="${X(v)}" y="${H - B + 16}" text-anchor="middle">${f(v, 0)}</text>`; }
    P.forEach((b) => { s += `<circle cx="${X(b[k]).toFixed(1)}" cy="${Y(b.y).toFixed(1)}" r="2.6" fill="${BLUE}" fill-opacity=".35"/>`; });
    s += `<text class="axis" x="${(L + W - R) / 2}" y="${H - 4}" text-anchor="middle">${esc(label)}</text><text class="axis" transform="translate(12 ${(T0 + H - B) / 2}) rotate(-90)" text-anchor="middle">${esc(T('Landslides per km²'))}</text>`;
    $(id).innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}">${s}</svg>`;
  }

  // ── The model's residuals: Q-Q and residuals against fitted values ──
  function residuals() {
    const P = Object.values(D.barrios).filter((b) => b.fit != null), r = P.map((b) => b.res).sort((a, b) => a - b), n = r.length;
    const m = r.reduce((a, b) => a + b, 0) / n, sd = Math.sqrt(r.reduce((a, b) => a + (b - m) ** 2, 0) / (n - 1));
    function qnorm(p) {   // Acklam's approximation of the normal quantile
      const a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239],
        b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572],
        c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783],
        e = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
      if (p < 0.02425) { const q = Math.sqrt(-2 * Math.log(p)); return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((e[0] * q + e[1]) * q + e[2]) * q + e[3]) * q + 1); }
      if (p > 0.97575) return -qnorm(1 - p);
      const q = p - 0.5, t = q * q; return (((((a[0] * t + a[1]) * t + a[2]) * t + a[3]) * t + a[4]) * t + a[5]) * q / (((((b[0] * t + b[1]) * t + b[2]) * t + b[3]) * t + b[4]) * t + 1);
    }
    function svg(pts, xl, yl, line) {
      const W = 420, H = 300, L = 44, R = 18, T0 = 8, B = 40, xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
      const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
      const X = (v) => L + (v - x0) / (x1 - x0) * (W - L - R), Y = (v) => T0 + (y1 - v) / (y1 - y0) * (H - T0 - B);
      let s = '';
      for (let j = 0; j <= 4; j++) { const v = y0 + (y1 - y0) * j / 4, u = x0 + (x1 - x0) * j / 4;
        s += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="#e4e7ec"/><text class="tick" x="${L - 6}" y="${Y(v) + 4}" text-anchor="end">${f(v, 1)}</text><text class="tick" x="${X(u)}" y="${H - B + 16}" text-anchor="middle">${f(u, 1)}</text>`; }
      s += `<line x1="${X(line[0][0])}" y1="${Y(line[0][1])}" x2="${X(line[1][0])}" y2="${Y(line[1][1])}" stroke="#FF4D38" stroke-width="1.6"/>`;
      pts.forEach((p) => { s += `<circle cx="${X(p[0]).toFixed(1)}" cy="${Y(p[1]).toFixed(1)}" r="2.4" fill="${BLUE}" fill-opacity=".4"/>`; });
      s += `<text class="axis" x="${(L + W - R) / 2}" y="${H - 4}" text-anchor="middle">${esc(xl)}</text><text class="axis" transform="translate(11 ${(T0 + H - B) / 2}) rotate(-90)" text-anchor="middle">${esc(yl)}</text>`;
      return `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('{y} against {x}', { y: yl, x: xl }))}">${s}</svg>`;
    }
    const qq = r.map((v, i) => [qnorm((i + 0.5) / n), v]), z = [qq[0][0], qq[n - 1][0]];
    $('#lsQQ').innerHTML = svg(qq, T('Theoretical (normal)'), T('Residual of the model'), [[z[0], m + sd * z[0]], [z[1], m + sd * z[1]]]);
    const rv = P.map((b) => [b.fit, b.res]), fx = rv.map((p) => p[0]);
    $('#lsRes').innerHTML = svg(rv, T('Fitted value'), T('Residual of the model'), [[Math.min(...fx), 0], [Math.max(...fx), 0]]);
  }

  // ── Map: side by side with the USGS susceptibility, or each barrio against what the model expects; 2D or 3D; island or Eastern Region ──
  function maps() {
    const GROUP = [['more', T('More than double what was expected'), '#B82415'], ['near', T('Close to what was expected'), '#FFE9A8'], ['less', T('Less than half of what was expected'), BLUE]];
    D.geo.features.forEach((ft) => {
      const b = D.barrios[ft.properties.geoid] || {};
      const g = b.res == null ? null : b.res > L2 ? 'more' : b.res < -L2 ? 'less' : 'near';
      ft.properties = { id: ft.properties.geoid, b: b.b || ft.properties.barrio, m: b.m || ft.properties.municipality, y: b.y ?? null, n: b.n ?? null, susc: b.susc ?? null,
        g, esp: b.fit == null ? null : Math.expm1(b.fit), h: b.y == null ? 0 : Math.min(b.y, 150) };
    });
    const colGroup = ['case', ['==', ['get', 'g'], null], NONE, ['match', ['get', 'g'], ...GROUP.flatMap(([k, , c]) => [k, c]), NONE]];
    const ramp = (k, cuts) => { const e = ['step', ['get', k], RAMP[0]]; cuts.forEach((v, i) => e.push(v, RAMP[i + 1])); return ['case', ['==', ['get', k], null], NONE, e]; };
    const colY = ramp('y', [0.01, 1, 5, 20]), colS = ramp('susc', [5, 15, 30, 50]);
    const legY = [T('none (0)'), T('less than 1'), T('1 to 5'), T('5 to 20'), T('20 or more')];
    const legS = [T('less than 5%'), T('5 to 15%'), T('15 to 30%'), T('30 to 50%'), T('50% or more')];
    const box = (c) => `<i style="background:${c}"></i>`;
    const style = { version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#dfe8ee' } }] };
    const PR = [[-67.3, 17.85], [-65.2, 18.55]];   // with Vieques and Culebra
    const EB = [[D.east.bounds[0], D.east.bounds[1]], [D.east.bounds[2], D.east.bounds[3]]];
    let three = location.hash === '#3d', side = true, east = false, map2 = null;
    const opacity = () => east ? ['case', ['in', ['get', 'm'], ['literal', D.east.municipios]], 1, 0.35] : 1;
    function camera(m, t, dur) {
      const cam = m.cameraForBounds(east ? EB : PR, { padding: 20 });
      m.easeTo({ center: t && !east ? [-66.45, 18.12] : cam.center, zoom: cam.zoom + (t ? 0.15 : 0), pitch: t ? 55 : 0, bearing: t ? -15 : 0, duration: dur });
    }
    function zoneOn(m) {
      if (!m || !m.getLayer('flat')) return;
      m.setPaintProperty('flat', 'fill-opacity', opacity());
      m.setLayoutProperty('east-line', 'visibility', east ? 'visible' : 'none');
    }
    function make(id, color, ready) {
      const m = new maplibregl.Map({ container: id, style, bounds: PR, fitBoundsOptions: { padding: 10 }, attributionControl: false, maxPitch: 70 });
      m.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');
      m.on('load', () => {
        m.addSource('b', { type: 'geojson', data: D.geo });
        m.addLayer({ id: 'flat', type: 'fill', source: 'b', layout: { visibility: three ? 'none' : 'visible' }, paint: { 'fill-color': color, 'fill-outline-color': '#ffffff' } });
        m.addLayer({ id: 'tall', type: 'fill-extrusion', source: 'b', layout: { visibility: three ? 'visible' : 'none' },
          paint: { 'fill-extrusion-color': color, 'fill-extrusion-height': ['*', ['get', 'h'], 120], 'fill-extrusion-opacity': 0.92 } });
        m.addSource('east', { type: 'geojson', data: D.east.outline });
        m.addLayer({ id: 'east-line', type: 'line', source: 'east', layout: { visibility: 'none', 'line-join': 'round' }, paint: { 'line-color': '#1A2B3C', 'line-width': 2.5 } });
        zoneOn(m);
        if (ready) ready(m);
      });
      ['flat', 'tall'].forEach((L) => {
        m.on('click', L, (e) => {
          const p = e.features[0].properties, grp = GROUP.find((x) => x[0] === p.g), esp = p.esp == null || p.esp === 'null' ? null : +p.esp;
          const y = p.y == null || p.y === 'null' ? null : +p.y, susc = p.susc == null || p.susc === 'null' ? null : +p.susc;
          let h = `<b>${esc(p.b)}</b>, ${esc(p.m)}<br>`;
          h += y == null ? esc(T('Landslides after María: no data')) : esc(T('Landslides after María: {n} ({y} per km²)', { n: f(+p.n, 0), y: f(y, 2) }));
          h += esp != null ? `<br>${esc(T('Expected by the model: {e} per km²', { e: f(esp, 2) }))}<br><b>${esc(grp ? grp[1] : '')}</b>` : `<br>${esc(T('Not in the model'))}`;
          if (susc != null) h += `<br>${esc(T('High susceptibility or more (USGS): {s} of the land', { s: share(susc) }))}`;
          new maplibregl.Popup().setLngLat(e.lngLat).setHTML(h).addTo(m);
        });
        m.on('mouseenter', L, () => { m.getCanvas().style.cursor = 'pointer'; }); m.on('mouseleave', L, () => { m.getCanvas().style.cursor = ''; });
      });
      return m;
    }
    const map = make('lsMap', colGroup, () => { paint(); if (three) camera(map, true, 0); });
    function paint() {
      $('#lsSide').setAttribute('aria-pressed', String(side)); $('#lsExp').setAttribute('aria-pressed', String(!side));
      $('#lsMaps').classList.toggle('side', side); $('#lsBox2').hidden = !side;
      const c1 = side ? colY : colGroup;
      if (map.getLayer('flat')) { map.setPaintProperty('flat', 'fill-color', c1); map.setPaintProperty('tall', 'fill-extrusion-color', c1); }
      $('#lsT1').textContent = side ? T('Landslides after María per km²: what happened (USGS inventory)') : '';
      $('#lsWhat').innerHTML = side ? esc(T('Both maps are from the USGS, but they do not measure the same thing. On the left is what happened: the landslides that María caused, counted one by one, per km². On the right is a prediction: the share of the barrio\'s land where the ground is very prone to slide (high susceptibility or more). The USGS made that prediction by learning from the same María landslides, so the two maps look alike and are not independent evidence. The two maps move together.'))
        : Th('This map compares, in each barrio, the landslides that María caused with those that would be expected from its slope, rain, river flow and soil type. <b>Red</b>: more than double what was expected. <b>Blue</b>: less than half. <b>Light yellow</b>: close to what was expected. When a barrio is far from what was expected, the reason may be something this analysis does not measure, such as roads, cuts in the land, land use or the rain that actually fell during María. <b>It is a first approximation:</b> the expected value comes from a simple calculation that can still be improved.');
      const none = `<span>${box(NONE)}${esc(T('No data'))}</span>`;
      $('#lsLeg').innerHTML = side ? `<b>${esc(T('Landslides per km²:'))}</b>` + RAMP.map((c, i) => `<span>${box(c)}${esc(legY[i])}</span>`).join('') + none
        : GROUP.map(([, l, c]) => `<span>${box(c)}${esc(l)}</span>`).join('') + none;
      $('#lsLeg2').innerHTML = `<b>${esc(T('Land in high susceptibility or more:'))}</b>` + RAMP.map((c, i) => `<span>${box(c)}${esc(legS[i])}</span>`).join('') + none;
      if (side && !map2) {
        map2 = make('lsMap2', colS, (m) => { m.jumpTo({ center: map.getCenter(), zoom: map.getZoom(), pitch: map.getPitch(), bearing: map.getBearing() }); });
        let moving = false;   // the two maps move together
        const sync = (a, b) => a.on('move', () => { if (moving) return; moving = true; b.jumpTo({ center: a.getCenter(), zoom: a.getZoom(), pitch: a.getPitch(), bearing: a.getBearing() }); moving = false; });
        sync(map, map2); sync(map2, map);
      }
      setTimeout(() => { map.resize(); if (map2) map2.resize(); camera(map, three, 0); }, 300);
    }
    function zone(e) {
      east = e; $('#lsIsland').setAttribute('aria-pressed', String(!e)); $('#lsEast').setAttribute('aria-pressed', String(e));
      $('#lsEastNote').hidden = !e; [map, map2].forEach(zoneOn); camera(map, three, 900);
    }
    function view(t) {
      three = t; $('#ls2d').setAttribute('aria-pressed', String(!t)); $('#ls3d').setAttribute('aria-pressed', String(t));
      [map, map2].filter(Boolean).forEach((m) => { if (!m.getLayer('flat')) return;
        m.setLayoutProperty('flat', 'visibility', t ? 'none' : 'visible'); m.setLayoutProperty('tall', 'visibility', t ? 'visible' : 'none'); });
      camera(map, t, 900);
    }
    if (three) { $('#ls2d').setAttribute('aria-pressed', 'false'); $('#ls3d').setAttribute('aria-pressed', 'true'); }
    $('#lsExp').onclick = () => { side = false; paint(); }; $('#lsSide').onclick = () => { side = true; paint(); };
    $('#ls2d').onclick = () => view(false); $('#ls3d').onclick = () => view(true);
    $('#lsIsland').onclick = () => zone(false); $('#lsEast').onclick = () => zone(true);
  }
})(typeof window !== 'undefined' ? window : globalThis);
