/* PR Data Observatory: "Walk out of a tsunami zone", the fourth section of the Simulations page (simulations.html; docs/simulations.md). The model is the USGS's:
   data/tsunami_walk.json and tsunami_walk_<coast>.png (tsunami_walk.py) hold the minutes of walking from each cell of street to the edge of the zone that one simulated
   tsunami floods, and the residents who would not have enough time if they leave right away, after 5 minutes or after 10. The page plays the minutes after the
   earthquake: a cell turns green when a person who was there has reached the edge. Nothing loads until the section comes near, and each coast's picture only when it is
   chosen. The coast, the wait and the minute are kept in the address (#tc=<n|s>&td=<0|5|10>&tm=<minute>), beside the other sections' parts. */
(function (root) {
  'use strict';
  const STEPS = [0, 2, 4, 6, 8, 10, 12, 15, 20, 25, 30], DELAYS = [0, 5, 10], COASTS = { n: 'north', s: 'south' };
  const SAFE = '#2E8B7A', CLASSES = [[20, '#9C1458'], [10, '#C8361D'], [5, '#F08A24'], [0, '#FFD166']];   // minutes still to walk: more than 20, 10 to 20, 5 to 10, up to 5

  /** The minutes still to walk at a minute after the earthquake, for a walk of t minutes that starts after a wait. 0 is out of the zone. */
  const left = (t, minute, wait) => Math.max(0, t - Math.max(0, minute - wait));
  const color = (n) => (n <= 0 ? SAFE : CLASSES.find(([m]) => n > m)[1]);
  /** The share of the zone's streets from which a person is out of the zone (percent). */
  const share = (coast, minute, wait) => (minute < wait ? 0 : coast.safe[Math.min(coast.safe.length - 1, minute - wait)]);
  /** The municipios of a coast, from the most residents without enough time after a wait: [{ …, n }]. */
  const ranked = (coast, wait) => { const k = DELAYS.indexOf(wait); return coast.municipios.map(m => ({ ...m, n: m.late[k] })).sort((a, b) => b.n - a.n || b.zone - a.zone || a.name.localeCompare(b.name, 'es')); };
  function readHash(h) {
    const q = new URLSearchParams(String(h || '').replace(/^#/, '')), d = q.has('td') ? +q.get('td') : 0, m = q.has('tm') ? +q.get('tm') : 0;
    return { coast: COASTS[q.get('tc')] || 'north', wait: DELAYS.includes(d) ? d : 0, minute: STEPS.includes(m) ? m : 0 };
  }
  function writeHash(h, s) {
    const rest = String(h || '').replace(/^#/, '').split('&').filter(p => p && !/^t[cdm]=/.test(p));
    return [...rest, `tc=${s.coast[0]}`, `td=${s.wait}`, `tm=${s.minute}`].join('&');
  }
  root.TsunamiPage = { STEPS, DELAYS, left, color, share, ranked, readHash, writeHash };

  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  if (!doc || !$('#tsMap')) return;
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v) => Number(v).toLocaleString(loc(), { maximumFractionDigits: 0 });
  const abgr = (h) => (0xF2 << 24 | parseInt(h.slice(5, 7), 16) << 16 | parseInt(h.slice(3, 5), 16) << 8 | parseInt(h.slice(1, 3), 16)) >>> 0;   // little-endian, 95% opaque
  const waitText = (w) => (w ? T('After waiting {n} minutes', { n: w }) : T('Right away'));
  const brief = (w) => (w ? T('After {n} min', { n: w }) : T('Right away'));
  const G = {};
  let D, S, map, cv, ctx, touched = false;

  const io = new IntersectionObserver((e) => { if (e.some(x => x.isIntersecting)) { io.disconnect(); open(); } }, { rootMargin: '500px' });
  io.observe($('#tsunami'));

  async function open() {
    try { D = await fetchJson('data/tsunami_walk.json'); S = readHash(root.SimulationsPage.address()); start(); await pick(); }
    catch (e) { fail(e); }
  }
  function fail(e) { const s = $('#tsStatus'); s.hidden = false; s.textContent = T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }); }

  /** The cells of a coast's picture with their minutes, the shortest walks first so the longest ones are drawn on top. */
  async function grid(c) {
    const img = new Image();
    await new Promise((ok, no) => { img.onload = ok; img.onerror = () => no(new Error(c.image)); img.src = 'data/' + c.image; });
    const [w, h] = c.size, k = doc.createElement('canvas'); k.width = w; k.height = h;
    const x = k.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0);
    const p = x.getImageData(0, 0, w, h).data, by = [];
    for (let i = 0, q = 0; i < w * h; i++, q += 4) if (p[q + 3]) (by[p[q] - 1] = by[p[q] - 1] || []).push(i);
    k.width = k.height = 0;
    return by;
  }

  function start() {
    map = L.map('tsMap', { minZoom: 8, maxZoom: 14, zoomSnap: 0.5 });   // zoom stops at 14: a cell of about 27 m says nothing about one house
    home();
    cv = L.DomUtil.create('canvas', 'su-canvas'); ctx = cv.getContext('2d'); cv.style.pointerEvents = 'none';
    map.getPanes().overlayPane.appendChild(cv);
    map.on('move zoom viewreset resize', draw);
    root.SimulationsPage.basemap(map);
    for (const [id, key] of [['#tsCoast', 'coast'], ['#tsWait', 'wait']]) {
      const s = $(id); s.value = String(S[key]);
      s.addEventListener('change', () => { touched = true; S[key] = key === 'wait' ? +s.value : s.value; if (key === 'coast') { home(); pick(); } else { table(); show(); } });
    }
    $('#tsHome').addEventListener('click', home);
    root.SimPlayer.create($('#tsPlayer'), { steps: STEPS.map(String), names: STEPS.map(m => T('Minute {n}', { n: m })), group: T('Minutes after the earthquake'), ms: 1100, start: STEPS.indexOf(S.minute),
      on: (i) => { touched = true; S.minute = STEPS[i]; show(); } });
    const lab = [T('up to 5 minutes'), T('5 to 10 minutes'), T('10 to 20 minutes'), T('more than 20 minutes')];
    $('#tsLegend').innerHTML = `<b>${esc(T('Still to walk'))}</b><span><i style="background:${SAFE}"></i>${esc(T('out of the zone'))}</span>` + [...CLASSES].reverse().map(([, c], i) => `<span><i style="background:${c}"></i>${esc(lab[i])}</span>`).join('');
  }
  const box = ([w, s, e, n]) => map.fitBounds([[s, w], [n, e]], { animate: false });
  function home() { box(D.coasts[S.coast].bounds); }

  async function pick() {
    const k = S.coast; table(); chart(); show();
    try { G[k] = G[k] || await grid(D.coasts[k]); } catch (e) { fail(e); return; }
    if (k === S.coast) { draw(); $('#tsMap').dataset.done = k; }
  }

  function draw() {
    const by = G[S.coast], c = D.coasts[S.coast], z = map.getSize(), W = z.x, H = z.y;
    if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; cv.style.width = W + 'px'; cv.style.height = H + 'px'; }
    L.DomUtil.setPosition(cv, map.containerPointToLayerPoint([0, 0]));
    ctx.clearRect(0, 0, W, H);
    if (!by) return;
    const [w, s, e, n] = c.bounds, [gw, gh] = c.size, im = ctx.createImageData(W, H), px = new Uint32Array(im.data.buffer);
    const a = map.latLngToContainerPoint([n, w]), b = map.latLngToContainerPoint([s, e]), dx = (b.x - a.x) / gw;
    const Y = Float64Array.from({ length: gh }, (_, r) => map.latLngToContainerPoint([n - (n - s) * r / gh, w]).y), size = Math.max(2, Math.ceil(dx));
    by.forEach((list, t) => {
      const v = abgr(color(left(t, S.minute, S.wait)));
      for (const i of list) {
        const x0 = Math.round(a.x + (i % gw) * dx), y0 = Math.round(Y[(i / gw) | 0]);
        if (x0 <= -size || y0 <= -size || x0 >= W || y0 >= H) continue;
        for (let y = Math.max(0, y0); y < Math.min(H, y0 + size); y++) for (let x = Math.max(0, x0); x < Math.min(W, x0 + size); x++) px[y * W + x] = v;
      }
    });
    ctx.putImageData(im, 0, 0);
  }

  function show() {
    const c = D.coasts[S.coast], late = c.late[DELAYS.indexOf(S.wait)], p = share(c, S.minute, S.wait);
    const card = (v, l) => `<div class="su-fig"><b>${esc(v)}</b><span>${esc(l)}</span></div>`;
    $('#tsNow').innerHTML = `<b>${esc(T('Minute {n}', { n: S.minute }))}</b> <span>${esc(S.minute < S.wait ? T('no one has left yet') : T('people have walked for {n} min', { n: S.minute - S.wait }))}</span>`;
    $('#tsFigures').innerHTML = card(fmt(p) + '%', T('of the streets in the zone: a person who was there is already out of it')) + card(fmt(late), T('residents would not have enough time before the wave'))
      + card(fmt(c.zone), T('residents in the zone that floods'));
    $('#tsMap').setAttribute('aria-label', T('Map of the streets in the tsunami zone, by the minutes still to walk to safety, at minute {n}', { n: S.minute }));
    draw();
    if (touched) root.history.replaceState(null, '', '#' + writeHash(root.location.hash, S));   // the address changes only when the visitor does
  }

  function chart() {
    const V = D.coasts[S.coast].late, title = T('Residents without enough time, by when they start to walk');
    root.Core.charts.bar($('#tsChart'), { title, aria: title, labels: DELAYS.map(waitText), short: (l, i) => brief(DELAYS[i]), head: T('They start to walk'), values: true, stacked: false,
      series: [{ name: T('Residents without enough time'), role: 'pr', values: V }], format: (v) => fmt(v), csv: { name: 'tsunami_walk_residents.csv', from: ['tsunami_walk.json'] } });
    $('#tsRead').textContent = T('Leaving right away, {a} residents would not have enough time. After waiting 5 minutes, {b}. After waiting 10, {c}.', { a: fmt(V[0]), b: fmt(V[1]), c: fmt(V[2]) });
  }

  function table() {
    const R = ranked(D.coasts[S.coast], S.wait), on = (w) => (w === S.wait ? ' su-on' : '');
    $('#tsTable').innerHTML = `<table class="pm-table"><caption>${esc(T('Residents without enough time, by when they start to walk. Select a municipio to see it on the map.'))}</caption>
      <thead><tr><th scope="col">${esc(T('Municipio'))}</th><th scope="col" class="num">${esc(T('In the zone'))}</th>${DELAYS.map(w => `<th scope="col" class="num${on(w)}">${esc(brief(w))}</th>`).join('')}</tr></thead>
      <tbody>${R.map(r => `<tr><th scope="row"><button type="button" class="su-go" data-m="${r.geoid}">${esc(r.name)}</button></th><td class="num">${fmt(r.zone)}</td>${r.late.map(v => `<td class="num">${fmt(v)}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  }
  $('#tsTable').addEventListener('click', (e) => {
    const b = e.target.closest('.su-go'); if (!b) return;
    box(D.coasts[S.coast].municipios.find(m => m.geoid === b.dataset.m).box);
    $('#tsMap').scrollIntoView({ block: 'nearest' });
  });
})(typeof window !== 'undefined' ? window : globalThis);
