/* PR Data Observatory: "Sea level rise by year", the fifth section of simulations.html (docs/simulations.md). NOAA's heights and maps (sea_level_rise.py) with the 2020
   residents of each map (exposure.py). A height falls between two maps, so the page gives both, never a number in between. Address: #ls=<0 to 4>&ly=<year>&lb=1. */
(function (root) {
  'use strict';
  const FT = 30.48, YEARS = [2030, 2040, 2050, 2060, 2070, 2080, 2090, 2100], SCENARIOS = ['Low', 'Intermediate-Low', 'Intermediate', 'Intermediate-High', 'High'], TOP = 10;
  const SEA = '#205D7B', NEXT = '#5FAFDA', LOW = '#FFA600', TODAY = '#8C8E8E';   // the FPR palette of css/twin.css (light theme). Fixed: in the dark theme its two blues are one and the same

  /** The cm between the level of 2005 and that of the maps (1992), by NOAA. */
  const offset = (st) => Object.values(st.offset_cm).reduce((a, b) => a + b, 0);
  /** [central, low, high] in cm above the level of the maps, for a scenario and a year. */
  function height(D, scenario, year, station = 'san_juan') {
    const st = D.stations[station], add = offset(st);
    return st.cm[scenario][D.years.indexOf(year)].map(v => v + add);
  }
  /** The two maps a height lies between, in whole feet (below 0: under the first one; above null: past 10 ft). */
  function maps(cm) { const f = Math.floor(cm / FT + 1e-9); return { below: Math.min(f, TOP), above: f >= TOP ? null : f + 1 }; }
  const at = (ex, kind, ft, i) => (ft >= 1 ? ex.vars[`${kind}_${ft}ft`].pop[i] : null);
  const sum = (a) => a.reduce((p, q) => p + (q || 0), 0);
  /** Puerto Rico's residents in the two maps, and in their low areas; null where there is no map. */
  function island(ex, m) {
    const s = (kind, ft) => (ft ? sum(ex.vars[`${kind}_${ft}ft`].pop) : null);
    return { a: s('slr', m.below), b: s('slr', m.above), lowA: s('low', m.below), lowB: s('low', m.above) };
  }
  /** The places with residents in the higher map or its low areas, most residents first. */
  function rows(places, ex, m) {
    const pos = new Map(ex.geo.ids.map((g, i) => [g, i])), hi = m.above || m.below;
    return places.map(p => { const i = pos.get(p.geoid), b = at(ex, 'slr', hi, i), all = ex.total.pop[i]; return { ...p, a: at(ex, 'slr', m.below, i), b, low: at(ex, 'low', hi, i), pct: all ? 100 * b / all : null }; })
      .filter(r => r.b > 0 || r.low > 0).sort((p, q) => q.b - p.b || q.low - p.low || p.name.localeCompare(q.name, 'es'));
  }
  /** 1 under the sea in the lower map, 2 only in the higher one, 3 low and not connected, 4 wet at today's high tide, 0 dry. */
  function cell(low, sea, today, m) {
    if (today) return 4;
    if (sea && sea <= m.below) return 1;
    if (sea && sea <= (m.above || m.below)) return 2;
    return low && low <= (m.above || m.below) ? 3 : 0;
  }
  function readHash(h) {
    const q = new URLSearchParams(String(h || '').replace(/^#/, '')), s = q.get('ls'), y = +q.get('ly');
    return { s: /^[0-4]$/.test(s || '') ? +s : 2, y: YEARS.includes(y) ? y : 2050, barrio: q.get('lb') === '1' };
  }
  const writeHash = (h, S) => [...String(h || '').replace(/^#/, '').split('&').filter(p => p && !/^l[syb]=/.test(p)), `ls=${S.s}`, `ly=${S.y}`, ...(S.barrio ? ['lb=1'] : [])].join('&');
  root.SeaLevelPage = { YEARS, SCENARIOS, offset, height, maps, island, rows, cell, readHash, writeHash };

  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  if (!doc || !$('#slMap')) return;
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 0) => (v == null ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d }));
  const ft1 = (cm) => fmt(cm / FT, 1), sc = () => SCENARIOS[S.s];
  const NAME = () => [T('Low'), T('Intermediate-Low'), T('Intermediate'), T('Intermediate-High'), T('High')];
  const abgr = (h) => (0xE0 << 24 | parseInt(h.slice(5, 7), 16) << 16 | parseInt(h.slice(3, 5), 16) << 8 | parseInt(h.slice(1, 3), 16)) >>> 0;   // little-endian, 88% opaque
  const range = (r) => (r.a == null ? T('fewer than {n}', { n: fmt(r.b) }) : r.b == null ? T('{n} or more', { n: fmt(r.a) }) : T('{a} to {b}', { a: fmt(r.a), b: fmt(r.b) }));
  const ftHead = (n) => (n === 1 ? T('At 1 ft') : T('At {n} ft', { n }));
  let D, X, B, G, S, map, cv, ctx, touched = false;

  const io = new IntersectionObserver((e) => { if (e.some(x => x.isIntersecting)) { io.disconnect(); open(); } }, { rootMargin: '500px' });
  io.observe($('#sealevel'));

  async function open() {
    try {
      [D, X] = await Promise.all([fetchJson('data/sea_level_rise.json'), fetchJson('data/exposure_municipio.json')]);
      S = readHash(root.location.hash); start(); chart(); show(); await table();
      G = await grid('data/' + D.image); draw(); $('#slMap').dataset.done = '1';
    } catch (e) { fail(e); }
  }
  function fail(e) { const s = $('#slStatus'); s.hidden = false; s.textContent = T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }); }

  /** One byte a cell and a table of the codes in use: 7 MB in memory, not 28. */
  async function grid(url) {
    const img = new Image();
    await new Promise((ok, no) => { img.onload = ok; img.onerror = () => no(new Error(url)); img.src = url; });
    const [w, h] = D.size, k = doc.createElement('canvas'), H = 256, v = new Uint8Array(w * h), codes = [0], seen = new Map([[0, 0]]);
    k.width = w; k.height = H;   // in strips: some phones limit a canvas
    const x = k.getContext('2d', { willReadFrequently: true });
    for (let y0 = 0; y0 < h; y0 += H) {
      const n = Math.min(H, h - y0); x.clearRect(0, 0, w, H); x.drawImage(img, 0, y0, w, n, 0, 0, w, n);
      const p = x.getImageData(0, 0, w, n).data;
      for (let i = 0, q = 0, o = y0 * w; i < w * n; i++, q += 4) if (p[q + 3]) {
        const c = p[q] << 16 | p[q + 1] << 8 | p[q + 2]; let t = seen.get(c);
        if (t == null) { t = codes.push(c) - 1; seen.set(c, t); }
        v[o + i] = t;
      }
    }
    k.width = k.height = 0;
    return { v, codes };
  }

  const box = ([w, s, e, n]) => map.fitBounds([[s, w], [n, e]], { animate: false });
  const home = () => box([-67.3, 17.88, -65.22, 18.52]);
  function start() {
    map = L.map('slMap', { minZoom: 7, maxZoom: 14, zoomSnap: 0.5 });   // a cell of 55 m says nothing about one house
    home();
    cv = L.DomUtil.create('canvas', 'su-canvas'); ctx = cv.getContext('2d'); cv.style.pointerEvents = 'none';
    map.getPanes().overlayPane.appendChild(cv);
    map.on('move zoom viewreset resize', draw);
    root.SimulationsPage.basemap(map);
    const s = $('#slScenario'), l = $('#slLevel'); s.value = String(S.s); l.value = S.barrio ? 'barrio' : 'municipio';
    s.addEventListener('change', () => { S.s = +s.value; change(); });
    l.addEventListener('change', () => { S.barrio = l.value === 'barrio'; change(); });
    $('#slHome').addEventListener('click', home);
    root.SimPlayer.create($('#slPlayer'), { steps: YEARS.map(String), names: YEARS.map(String), group: T('Year'), ms: 1800, start: YEARS.indexOf(S.y), on: (i) => { S.y = YEARS[i]; change(); } });
  }
  function change() { touched = true; show(); table().catch(fail); }

  function draw() {
    if (!G) return;
    const z = map.getSize(), W = z.x, H = z.y, [w, s, e, n] = D.bounds, [gw, gh] = D.size, look = root.SimulationsPage.lookup, m = maps(height(D, sc(), S.y)[0]);
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; cv.style.width = W + 'px'; cv.style.height = H + 'px'; }
    L.DomUtil.setPosition(cv, map.containerPointToLayerPoint([0, 0]));
    const im = ctx.createImageData(W, H), px = new Uint32Array(im.data.buffer), col = look(W, (i) => map.containerPointToLatLng([i + 0.5, 0]).lng, w, e, gw), row = look(H, (i) => map.containerPointToLatLng([0, i + 0.5]).lat, n, s, gh);
    const ink = [0, ...[SEA, NEXT, LOW, TODAY].map(abgr)], paint = G.codes.map(c => ink[cell(c >> 16, c >> 8 & 255, c & 255, m)]);
    for (let y = 0; y < H; y++) { if (row[y] < 0) continue; const o = row[y] * gw, q = y * W; for (let x = 0; x < W; x++) if (col[x] >= 0) px[q + x] = paint[G.v[o + col[x]]]; }
    ctx.putImageData(im, 0, 0);
  }

  function show() {
    const h = height(D, sc(), S.y), m = maps(h[0]), r = island(X, m), name = NAME()[S.s];
    const card = (v, l) => `<div class="su-fig"><b>${esc(v)}</b><span>${esc(l)}</span></div>`;
    $('#slNow').innerHTML = `<b>${esc(S.y)} · ${esc(name)}</b> <span>${esc(T('{ft} ft above the level of the maps', { ft: ft1(h[0]) }))}</span>`;
    $('#slFigures').innerHTML = card(range(r), m.below ? T('residents live where the sea would be: the first number at {a} ft, the second at {b} ft', { a: m.below, b: m.above }) : T('residents live where the sea would be: the count at 1 ft is the lowest one we have'))
      + card(m.below ? T('{a} at {x} ft, {b} at {y} ft', { a: fmt(r.lowA), b: fmt(r.lowB), x: m.below, y: m.above }) : fmt(r.lowB), T('residents in low areas not connected to the sea, counted apart'))
      + card(T('{a} to {b} ft', { a: ft1(h[1]), b: ft1(h[2]) }), T("NOAA's low and high values for this scenario and year"));
    const key = (c, l) => `<span><i style="background:${c}"></i>${esc(l)}</span>`;
    $('#slLegend').innerHTML = (m.below ? key(SEA, m.below === 1 ? T('under the sea at 1 ft') : T('under the sea at {n} ft', { n: m.below })) + key(NEXT, T('also at {n} ft', { n: m.above })) : key(NEXT, T('under the sea at 1 ft; not all yet')))
      + key(LOW, T('low area not connected to the sea')) + key(TODAY, T('already wet at high tide today'));
    $('#slMap').setAttribute('aria-label', T('Map of the land under the sea in {year}, {scenario} scenario', { year: S.y, scenario: name }));
    const all = SCENARIOS.map((k, i) => { const cm = height(D, k, S.y), q = maps(cm[0]); return `<tr${i === S.s ? ' class="su-on"' : ''}><th scope="row">${esc(NAME()[i])}</th><td class="num">${esc(ft1(cm[0]))}</td><td class="num">${esc(range(island(X, q)))}</td></tr>`; }).join('');
    $('#slAll').innerHTML = `<table class="pm-table"><caption>${esc(T('The five scenarios in {year}. This page does not say which one will happen.', { year: S.y }))}</caption>
      <thead><tr><th scope="col">${esc(T('Scenario'))}</th><th scope="col" class="num">${esc(T('Height (ft)'))}</th><th scope="col" class="num">${esc(T('Residents where the sea would be'))}</th></tr></thead><tbody>${all}</tbody></table>`;
    draw();
    if (touched) root.history.replaceState(null, '', '#' + writeHash(root.location.hash, S));
  }

  function chart() {
    const title = T('Height of the sea in San Juan by scenario (ft)'), color = ['var(--ch-5)', 'var(--ch-2)', 'var(--ch-pr)', 'var(--ch-3)', 'var(--ch-4)'];
    root.Core.charts.line($('#slChart'), { title, aria: title, labels: YEARS.map(String), head: T('Year'), format: (v) => fmt(v, 1), height: 260,
      series: SCENARIOS.map((k, i) => ({ name: NAME()[i], color: color[i], values: YEARS.map(y => +(height(D, k, y)[0] / FT).toFixed(2)) })), csv: { name: 'sea_level_san_juan.csv', from: ['sea_level_rise.json'] } });
  }

  async function table() {
    if (S.barrio && !B) B = await fetchJson('data/exposure_barrio.json');
    const m = maps(height(D, sc(), S.y)[0]), names = new Map(D.municipios.map(p => [p.geoid, p.name])), R = rows(S.barrio ? D.barrios : D.municipios, S.barrio ? B : X, m), num = (l) => `<th scope="col" class="num">${esc(l)}</th>`;
    
    $('#slTable').innerHTML = `<table class="pm-table"><caption>${esc(`${NAME()[S.s]}, ${S.y}.`)} ${esc(T('Select a place to see it on the map.'))} ${S.barrio ? esc(T('The figures of a barrio are approximate.')) + ' ' : ''}${esc(m.below ? T('The number is between the two columns.') : T('The height is under 1 ft, so each number is a maximum.'))}</caption>
      <thead><tr><th scope="col">${esc(S.barrio ? T('Barrio') : T('Municipio'))}</th>${m.below ? num(ftHead(m.below)) : ''}${num(ftHead(m.above))}${num(T('% of its residents, at most'))}${num(T('Low area, apart'))}</tr></thead>
      <tbody>${R.map(r => `<tr><th scope="row"><button type="button" class="su-go" data-g="${r.geoid}">${esc(r.name)}${S.barrio ? ', ' + esc(names.get(r.geoid.slice(0, 5)) || '') : ''}</button></th>${m.below ? `<td class="num">${fmt(r.a)}</td>` : ''}<td class="num">${fmt(r.b)}</td><td class="num">${fmt(r.pct, 1)}</td><td class="num">${fmt(r.low)}</td></tr>`).join('')}</tbody></table>`;
  }
  $('#slTable').addEventListener('click', (e) => {
    const b = e.target.closest('.su-go'); if (!b) return;
    box((S.barrio ? D.barrios : D.municipios).find(p => p.geoid === b.dataset.g).box);
    $('#slMap').scrollIntoView({ block: 'nearest' });
  });
})(typeof window !== 'undefined' ? window : globalThis);
