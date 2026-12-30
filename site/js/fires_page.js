/* PR Data Observatory: "Satellite fire detections, month by month", the third section of the Simulations page (simulations.html; docs/simulations.md). Real records,
   not a model: data/fires_monthly.json (fires.py: NASA FIRMS, NOAA-20) says how many detections each municipio had in each month of 2019 to 2025. The map colors
   whole municipios (data/municipios.geojson), never a point: a detection is a 375 m pixel that can hold a house. It plays January to December, for all the years
   together or for one. Both files load when the section comes near. The month and the year are kept in the address (#fm=<1-12>&fy=<year>), beside the other
   sections' parts. Strings go through T(), as in simulations_page.js. */
(function (root) {
  'use strict';
  const CLASSES = [[15, '#9C1458'], [6, '#C8361D'], [3, '#F08A24'], [1, '#FFD166']];   // the page's colors, from the most detections to the fewest
  const color = (n) => { const c = CLASSES.find(([m]) => n >= m); return c ? c[1] : null; };

  /** Detections by month and municipio for a year, or for all of them with year 0: counts[month - 1][i]. */
  function counts(d, year) {
    const out = Array.from({ length: 12 }, () => new Array(d.geo.ids.length).fill(0));
    for (const [y, m, i, n] of d.rows) if (!year || y === year) out[m - 1][i] += n;
    return out;
  }
  const sum = (a) => a.reduce((p, q) => p + q, 0);
  /** The municipios with detections, most first: [{ i, geoid, name, n }]. */
  const ranked = (d, row) => row.map((n, i) => ({ i, geoid: d.geo.ids[i], name: d.geo.names[i], n })).filter(r => r.n).sort((a, b) => b.n - a.n || a.name.localeCompare(b.name, 'es'));
  function readHash(h, years) {
    const q = new URLSearchParams(String(h || '').replace(/^#/, '')), m = +q.get('fm'), y = +q.get('fy');
    return { month: Number.isInteger(m) && m >= 1 && m <= 12 ? m : 1, year: years.includes(y) ? y : 0 };
  }
  function writeHash(h, s) {
    const rest = String(h || '').replace(/^#/, '').split('&').filter(p => p && !/^f[my]=/.test(p));
    return [...rest, `fm=${s.month}`, ...(s.year ? [`fy=${s.year}`] : [])].join('&');
  }
  root.FiresPage = { CLASSES, color, counts, ranked, readHash, writeHash };

  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  if (!doc || !$('#fiMap')) return;
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 0) => Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const monthName = (m, w) => new Intl.DateTimeFormat(loc(), { month: w, timeZone: 'UTC' }).format(new Date(Date.UTC(2024, m - 1, 15))).replace('.', '');
  const MONTHS = Array.from({ length: 12 }, (_, i) => i + 1);
  let D, C, S, map, shapes, touched = false;

  const io = new IntersectionObserver((e) => { if (e.some(x => x.isIntersecting)) { io.disconnect(); open(); } }, { rootMargin: '500px' });
  io.observe($('#fires'));

  async function open() {
    try {
      const [d, g] = await Promise.all([fetchJson('data/fires_monthly.json'), fetchJson('data/municipios.geojson')]);
      D = d; S = readHash(root.SimulationsPage.address(), D.years); C = counts(D, S.year); start(g);
    } catch (e) { const s = $('#fiStatus'); s.hidden = false; s.textContent = T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }); return; }
    $('#fiMap').dataset.done = '1';
  }

  function start(g) {
    const at = new Map(D.geo.ids.map((id, i) => [id, i]));
    map = L.map('fiMap', { minZoom: 7, maxZoom: 12, zoomSnap: 0.5 }).fitBounds([[17.88, -67.28], [18.53, -65.22]], { animate: false });
    root.SimulationsPage.basemap(map);
    shapes = L.geoJSON(g, { style: { weight: 1, color: '#7C8A90', fillOpacity: 0 }, onEachFeature: (f, l) => { l.i = at.get(f.properties.GEOID); l.bindTooltip(() => tip(l.i), { sticky: true }); } }).addTo(map);
    const sel = $('#fiYear');
    sel.innerHTML = `<option value="0">${esc(T('All years, {a} to {b}', { a: D.years[0], b: D.years[D.years.length - 1] }))}</option>` + D.years.map(y => `<option value="${y}">${y}</option>`).join('');
    sel.value = String(S.year);
    sel.addEventListener('change', () => { touched = true; S.year = +sel.value; C = counts(D, S.year); chart(); show(); });
    root.SimPlayer.create($('#fiPlayer'), { steps: MONTHS.map(m => monthName(m, 'short')), names: MONTHS.map(m => monthName(m, 'long')), group: T('Month'), ms: 1500, start: S.month - 1, on: (i) => { touched = true; S.month = i + 1; show(); } });
    $('#fiLegend').innerHTML = `<b>${esc(T('Detections in the month'))}</b>` + [...CLASSES].reverse().map(([m, c], k, a) => `<span><i style="background:${c}"></i>${a[k + 1] ? `${m}–${a[k + 1][0] - 1}` : `${m}+`}</span>`).join('') + `<span><i class="fi-none"></i>${esc(T('no detections'))}</span>`;
    chart(); show();
  }
  const tip = (i) => esc(Tn(C[S.month - 1][i], '{place}: {n} detection', '{place}: {n} detections', { place: D.geo.names[i] }));
  const period = () => (S.year ? T('{month} {year}', { month: monthName(S.month, 'long'), year: S.year }) : T('{month}, {a} to {b} together', { month: monthName(S.month, 'long'), a: D.years[0], b: D.years[D.years.length - 1] }));

  function show() {
    const row = C[S.month - 1], n = sum(row), all = sum(C.map(sum)), R = ranked(D, row);
    shapes.eachLayer(l => { const c = color(row[l.i]); l.setStyle({ fillColor: c || '#000', fillOpacity: c ? 0.85 : 0 }); });
    const card = (v, l) => `<div class="su-fig"><b>${esc(v)}</b><span>${esc(l)}</span></div>`, when = period();
    $('#fiNow').innerHTML = `<b>${esc(when.charAt(0).toUpperCase() + when.slice(1))}</b>`;
    $('#fiFigures').innerHTML = card(fmt(n), T('detections in Puerto Rico')) + card(fmt(all ? 100 * n / all : 0) + '%', S.year ? T('of the detections of {year}', { year: S.year }) : T('of the detections of all the years')) + card(fmt(R.length), T('of 78 municipios had at least one'));
    $('#fiMap').setAttribute('aria-label', T('Map of satellite fire detections by municipio: {period}', { period: when }));
    const top = R.slice(0, 10);
    $('#fiTable').innerHTML = !R.length ? `<p class="pm-small">${esc(T('No detections in this month.'))}</p>` : `<table class="pm-table"><caption>${esc(R.length > top.length ? T('The {n} municipios with the most detections: {period}', { n: top.length, period: when }) : T('Municipios with detections: {period}', { period: when }))}</caption>
      <thead><tr><th scope="col">${esc(T('Municipio'))}</th><th scope="col" class="num">${esc(T('Detections'))}</th></tr></thead><tbody>${top.map(r => `<tr><th scope="row">${esc(r.name)}</th><td class="num">${fmt(r.n)}</td></tr>`).join('')}</tbody></table>`;
    if (touched) root.history.replaceState(null, '', '#' + writeHash(root.location.hash, S));   // the address changes only when the visitor does
  }

  function chart() {
    const V = C.map(sum), title = S.year ? T('Satellite fire detections in Puerto Rico by month, {year}', { year: S.year }) : T('Satellite fire detections in Puerto Rico by month, {a} to {b} together', { a: D.years[0], b: D.years[D.years.length - 1] });
    root.Core.charts.bar($('#fiChart'), { title, aria: title, labels: MONTHS.map(m => monthName(m, 'long')), short: (l) => l.slice(0, 3), head: T('Month'), values: true, stacked: false,
      series: [{ name: T('Detections'), role: 'pr', values: V }], format: (v) => fmt(v), csv: { name: 'fire_detections_by_month.csv', from: ['fires_monthly.json'] } });
    const dry = sum(V.slice(0, 4)), all = sum(V);
    $('#fiRead').textContent = T('January to April had {p}% of the detections ({a} of {b}).', { p: fmt(all ? 100 * dry / all : 0), a: fmt(dry), b: fmt(all) });
  }
})(typeof window !== 'undefined' ? window : globalThis);
