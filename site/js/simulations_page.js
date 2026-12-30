/* PR Data Observatory: the Simulations page (simulations.html, Knowledge Area; docs/simulations.md).
   Simulation 1, storm surge: NOAA's own model results for hurricanes of category 1 to 5 (surge_surface.py), drawn over the base map one category at a time.
   Reads data/surge_surface.json and .png (the depth class of each block of about 60 m in the five categories, packed in the color of a pixel) and
   data/exposure_municipio.json (exposure.py: residents and homes in the surge area). The picture is read once into one byte pair per block; each frame then
   samples only the pixels on screen, so changing category loads nothing. The category and the municipio are kept in the address (#c=<1-5>&m=<GEOID>).
   Every visible string goes through T(); its Spanish is in i18n_src/es/simulations.json, written by docs/analysis/simulations-2026-12/make_page.py. */
(function (root) {
  'use strict';
  const CATS = [1, 2, 3, 4, 5];
  const WIND = { 1: '74–95', 2: '96–110', 3: '111–129', 4: '130–156', 5: '157+' };   // sustained wind in mph, Saffir-Simpson scale (NHC)
  const COLORS = ['#FFD166', '#F08A24', '#C8361D', '#9C1458'];                         // up to 3 ft, 3 to 6, 6 to 9, more than 9

  /** The five depth classes (0 dry to 4) packed in a pixel's red, green and blue (surge_surface.py), as one number with 3 bits a category. */
  const unpack = (r, g, b) => (r & 7) | ((r >> 3) & 7) << 3 | (g & 7) << 6 | ((g >> 3) & 7) << 9 | (b & 7) << 12;
  /** The class of category c (1 to 5) in a packed number. */
  const classIn = (v, c) => (v >> (3 * (c - 1))) & 7;
  /** The grid column or row under each pixel of a run of `n` pixels: at(i) gives the coordinate of pixel i; -1 outside the grid. */
  function lookup(n, at, first, last, size) {
    const out = new Int32Array(n), k = size / (last - first);
    for (let i = 0; i < n; i++) { const c = Math.floor((at(i) - first) * k); out[i] = c >= 0 && c < size ? c : -1; }
    return out;
  }
  /** The municipios with residents in the surge area of category c, most residents first: [{ geoid, name, box, pop, pct, hu, deep }]. */
  function rows(meta, ex, c) {
    const at = new Map(ex.geo.ids.map((id, i) => [id, i])), v = ex.vars['surge_cat' + c], d = ex.vars['surge_deep_cat' + c];
    return meta.municipios.map(m => { const i = at.get(m.geoid); return { ...m, pop: v.pop[i], hu: v.hu[i], deep: d.pop[i], pct: ex.total.pop[i] ? 100 * v.pop[i] / ex.total.pop[i] : null }; })
      .filter(r => r.pop > 0).sort((p, q) => q.pop - p.pop || p.name.localeCompare(q.name, 'es'));
  }
  const sum = (a) => a.reduce((p, q) => p + (q || 0), 0);
  /** Puerto Rico's figures for category c. */
  function island(meta, ex, c) {
    const v = ex.vars['surge_cat' + c], d = ex.vars['surge_deep_cat' + c], pop = sum(v.pop);
    return { pop, hu: sum(v.hu), deep: sum(d.pop), pct: 100 * pop / sum(ex.total.pop), km2: meta.km2[c].total };
  }
  function readHash(h) {
    const q = new URLSearchParams(String(h || '').replace(/^#/, '')), c = +q.get('c'), m = q.get('m');
    return { c: CATS.includes(c) ? c : 1, m: /^72\d{3}$/.test(m || '') ? m : '' };
  }
  root.SimulationsPage = { unpack, classIn, lookup, rows, island, readHash, COLORS, WIND };

  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  if (!doc || !$('#suMap')) return;
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 0) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const RGB = COLORS.map(h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)));
  // each section reads its choices when it opens, and a link of the menu may have replaced the address by then: the one the page opened with is kept behind the one of now
  const first = root.location.hash;
  Object.assign(root.SimulationsPage, { first, address: () => root.location.hash + '&' + first.slice(1) });
  const S = readHash(first);
  let M, X, G, map, player;

  Promise.all([fetchJson('data/surge_surface.json'), fetchJson('data/exposure_municipio.json')]).then(([m, x]) => {
    M = m; X = x;
    start(); legend(); chart(); show();
    return grid('data/' + M.image);
  }).then((g) => { G = g; draw(); $('#suMap').dataset.done = '1'; }).catch((e) => {
    const s = $('#suStatus'); s.hidden = false;
    s.textContent = T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message });
  });

  async function grid(url) {
    const img = new Image();
    await new Promise((ok, no) => { img.onload = ok; img.onerror = () => no(new Error(url)); img.src = url; });
    const w = img.naturalWidth, h = img.naturalHeight, cv = doc.createElement('canvas'); cv.width = w; cv.height = h;
    const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0);
    const p = cx.getImageData(0, 0, w, h).data, out = new Uint16Array(w * h);
    for (let i = 0, k = 0; i < out.length; i++, k += 4) if (p[k + 3]) out[i] = unpack(p[k], p[k + 1], p[k + 2]);
    cv.width = cv.height = 0;
    return { w, h, v: out };
  }

  let cv, ctx;
  function start() {
    const [w, s, e, n] = M.bounds;
    map = L.map('suMap', { minZoom: 7, maxZoom: 14, zoomSnap: 0.5 }).fitBounds([[s, w], [n, e]], { animate: false });   // zoom stops at 14: a block of 60 m says nothing about one house
    cv = L.DomUtil.create('canvas', 'su-canvas'); ctx = cv.getContext('2d'); cv.style.pointerEvents = 'none';
    map.getPanes().overlayPane.appendChild(cv);
    map.on('move zoom viewreset resize', draw);
    $('#suHome').addEventListener('click', () => { S.m = ''; write(); table(); map.fitBounds([[s, w], [n, e]]); });
    player = root.SimPlayer.create($('#suPlayer'), { steps: CATS.map(String), names: CATS.map(c => T('Category {c}', { c })), group: T('Hurricane category'), ms: 1800, start: S.c - 1,
      on: (i) => { S.c = i + 1; show(); draw(); } });
    basemap(map);
    if (S.m) focus(S.m);
  }

  function draw() {
    if (!G) return;
    const sz = map.getSize(), W = sz.x, H = sz.y;
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; cv.style.width = W + 'px'; cv.style.height = H + 'px'; }
    L.DomUtil.setPosition(cv, map.containerPointToLayerPoint([0, 0]));
    const [w, s, e, n] = M.bounds, im = ctx.createImageData(W, H), px = new Uint32Array(im.data.buffer);
    const col = lookup(W, (i) => map.containerPointToLatLng([i + 0.5, 0]).lng, w, e, G.w), row = lookup(H, (i) => map.containerPointToLatLng([0, i + 0.5]).lat, n, s, G.h);
    const paint = [0, ...RGB.map(([r, g, b]) => (0xD9 << 24 | b << 16 | g << 8 | r) >>> 0)];   // little-endian ABGR, 85% opaque
    const shift = 3 * (S.c - 1);
    for (let y = 0; y < H; y++) { if (row[y] < 0) continue; const o = row[y] * G.w, q = y * W; for (let x = 0; x < W; x++) if (col[x] >= 0) px[q + x] = paint[(G.v[o + col[x]] >> shift) & 7]; }
    ctx.putImageData(im, 0, 0);
  }

  function show() {
    const r = island(M, X, S.c);
    $('#suNow').innerHTML = `<b>${esc(T('Category {c}', { c: S.c }))}</b> <span>${esc(T('sustained winds of {w} mph', { w: WIND[S.c] }))}</span>`;
    const card = (v, l) => `<div class="su-fig"><b>${esc(v)}</b><span>${esc(l)}</span></div>`;
    $('#suFigures').innerHTML = card(fmt(r.pop), T('residents in the surge area ({p}% of Puerto Rico)', { p: fmt(r.pct, 1) })) + card(fmt(r.deep), T('of them, where the water may be deeper than 3 ft'))
      + card(fmt(r.hu), T('homes in the surge area')) + card(fmt(r.km2) + ' km²', T('of land may flood'));
    $('#suMap').setAttribute('aria-label', T('Map of the land that storm surge may flood in a category {c} hurricane, by depth of water', { c: S.c }));
    table(); write();
  }

  function legend() {
    const lab = [T('up to 3 ft'), T('3 to 6 ft'), T('6 to 9 ft'), T('more than 9 ft')];
    $('#suLegend').innerHTML = `<b>${esc(T('Depth of water above the ground'))}</b>` + lab.map((l, i) => `<span><i style="background:${COLORS[i]}"></i>${esc(l)}</span>`).join('');
  }

  function chart() {
    const V = CATS.map(c => island(M, X, c)), title = T('Residents in the surge area by hurricane category');
    root.Core.charts.bar($('#suChart'), { title, aria: title, labels: CATS.map(c => T('Category {c}', { c })), short: (l) => l.replace(/\D/g, ''), head: T('Hurricane category'), values: true, stacked: false,
      series: [{ name: T('Residents in the surge area'), role: 'pr', values: V.map(v => v.pop) }, { name: T('Where the water may be deeper than 3 ft'), color: 'var(--ch-3)', values: V.map(v => v.deep) }],
      format: (v) => fmt(v), csv: { name: 'storm_surge_residents.csv', from: ['exposure_municipio.json'] } });
    $('#suRead').textContent = T('From category 1 to category 5, the residents in the surge area go from {a} to {b}.', { a: fmt(V[0].pop), b: fmt(V[4].pop) });
  }

  function table() {
    const R = rows(M, X, S.c);
    $('#suTable').innerHTML = `<table class="pm-table"><caption>${esc(Tn(R.length, 'Category {c}: {n} municipio with residents in the surge area. Select it to see it on the map.', 'Category {c}: {n} municipios with residents in the surge area. Select one to see it on the map.', { c: S.c }))}</caption>
      <thead><tr><th scope="col">${esc(T('Municipio'))}</th><th scope="col" class="num">${esc(T('Residents'))}</th><th scope="col" class="num">${esc(T('% of its residents'))}</th><th scope="col" class="num">${esc(T('Deeper than 3 ft'))}</th><th scope="col" class="num">${esc(T('Homes'))}</th></tr></thead>
      <tbody>${R.map(r => `<tr${r.geoid === S.m ? ' class="su-on"' : ''}><th scope="row"><button type="button" class="su-go" data-m="${r.geoid}"${r.geoid === S.m ? ' aria-current="true"' : ''}>${esc(r.name)}</button></th><td class="num">${fmt(r.pop)}</td><td class="num">${fmt(r.pct, 1)}</td><td class="num">${fmt(r.deep)}</td><td class="num">${fmt(r.hu)}</td></tr>`).join('')}</tbody></table>`;
  }
  $('#suTable').addEventListener('click', (e) => {
    const b = e.target.closest('.su-go'); if (!b) return;
    S.m = b.dataset.m; write(); table(); focus(S.m);
    const again = $(`#suTable [data-m="${S.m}"]`); if (again) again.focus({ preventScroll: true });
    $('#suMap').scrollIntoView({ block: 'nearest' });
  });
  function focus(id) { const m = M.municipios.find(x => x.geoid === id); if (m) { const [w, s, e, n] = m.box; map.fitBounds([[s, w], [n, e]], { animate: false }); } }
  // the address holds every section of the page: each one changes only its own part (js/closures_page.js x and f, js/fires_page.js fm and fy, js/tsunami_page.js tc, td and tm, js/sea_level_page.js ls, ly and lb)
  function write() {
    const rest = root.location.hash.slice(1).split('&').filter(p => /^(x|f|fm|fy|tc|td|tm|ls|ly|lb)=/.test(p)), h = [`c=${S.c}`, ...(S.m ? [`m=${S.m}`] : []), ...rest].join('&');
    if (root.location.hash.slice(1) !== h) root.history.replaceState(null, '', '#' + h);
  }

  // the base map (js/core/basemap.js), after the page is ready, as on the "15 minutes from here" page; its script loads once for the maps of the page
  let script = null;
  function basemap(m) {
    script = script || new Promise((ok, no) => { const s = doc.createElement('script'); s.src = 'js/core/basemap.js?v=8'; s.onload = ok; s.onerror = no; doc.body.appendChild(s); });
    script.then(() => {
      const h = Core.basemap.leaflet(m);
      doc.addEventListener('themechange', () => { try { if (h && h.set) h.set(Core.basemap.defaultOf('2d')); } catch (e) { /* the map keeps its style */ } });
    }).catch(() => { m.getContainer().dataset.basemap = 'off'; });
  }
  root.SimulationsPage.basemap = basemap;

  // the script of the fifth section loads when the section comes near, so the page starts as light as before
  const near = new IntersectionObserver((e) => { if (e.some(x => x.isIntersecting)) { near.disconnect(); const s = doc.createElement('script'); s.src = 'js/sea_level_page.js?v=1'; doc.body.appendChild(s); } }, { rootMargin: '900px' });
  near.observe($('#sealevel'));
  if (/[#&]l[sy]=/.test(first)) $('#sealevel').scrollIntoView();
})(typeof window !== 'undefined' ? window : globalThis);
