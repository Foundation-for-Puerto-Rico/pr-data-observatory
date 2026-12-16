/* PR Data Observatory: the figures of the Learn page's lessons (learn.html; docs/learn.md, HANDOFF decisions 106 and 137). In each lesson, the part
   called "In the observatory": the same idea on real data. Every figure comes from window.LEARN, which learn.py computes from the published data
   files (js/learn_items.js); nothing here is a typed number. Interface words are T() keys of the learn scope.
   This file is not part of the page's first load: js/learn_page.js adds it when a lesson is opened, or with the whole page (learn.html?view=all).
   A lesson the visitor does (decision 137: all of "Read a map" and of "Ask a question") draws itself from its own file and has nothing here.
   Nothing is stored and nothing is sent. */
(function () {
  'use strict';
  const L = window.LEARN;
  if (!L || !document.getElementById('lnCards')) return;
  const F = L.figures;
  const gloss = (el) => { if (window.Core && Core.glossary && Core.glossary.mark) Core.glossary.mark(el); };

  // ---- C1 The size of the area changes the answer: one survey figure by municipio and by barrio; the fullest area at three sizes ----
  function drawAreasize() {
    const el = document.getElementById('lnAreasizeFig'), a = F.areasize;
    if (!el) return;
    const P = (v) => 10 + v * 5.8, row = (y, lo, hi, label, col) =>
      `<text x="10" y="${y}" font-size="12" font-weight="700" fill="#2A2E2E">${esc(label)}</text>` +
      `<line x1="${P(lo).toFixed(1)}" y1="${y + 14}" x2="${P(hi).toFixed(1)}" y2="${y + 14}" stroke="${col}" stroke-width="10" stroke-linecap="round"/>` +
      `<text x="${P(lo).toFixed(1)}" y="${y + 34}" font-size="11" text-anchor="middle" fill="#2A2E2E">${esc(T('{n}%', { n: fmt(lo, 1) }))}</text>` +
      `<text x="${P(hi).toFixed(1)}" y="${y + 34}" font-size="11" text-anchor="middle" fill="#2A2E2E">${esc(T('{n}%', { n: fmt(hi, 1) }))}</text>`;
    const svg = `<svg viewBox="0 0 600 112" role="img" aria-label="${esc(T('The range of the poverty rate by municipio and by barrio, on a scale of 0 to 100%'))}">` +
      row(12, a.muni.lo, a.muni.hi, T('{n} municipios', { n: fmt(a.muni.n) }), '#5FAFDA') + row(62, a.barrio.lo, a.barrio.hi, T('{n} barrios', { n: fmt(a.barrio.n) }), '#205D7B') + `</svg>`;
    const s = a.spread;
    el.innerHTML =
      `<p>${Th('The poverty rate in {w}. By municipio it runs from <b>{a}%</b> to <b>{b}%</b>. By barrio it runs from <b>{c}%</b> to <b>{d}%</b>.', { w: a.window, a: fmt(a.muni.lo, 1), b: fmt(a.muni.hi, 1), c: fmt(a.barrio.lo, 1), d: fmt(a.barrio.hi, 1) })}</p>` +
      `<figure class="ln-fig">${svg}</figure>` +
      `<p>${Th('{n} barrios are above the highest municipio, and {m} below the lowest. In <b>{muni}</b> ({r}%), the barrios run from {lo}% to {hi}%.', { n: fmt(a.barrio.above), m: fmt(a.barrio.below), muni: s.municipality, r: fmt(s.rate, 1), lo: fmt(s.low.rate, 1), hi: fmt(s.high.rate, 1) })}</p>` +
      `<p>${Th('The fullest area for tourism places changes with the size too: <b>{m}</b> by municipio ({mn}), <b>{b}</b> by barrio ({bn}), and a hexagon of {k} km² with {h}.', { m: F.rates.top_count.name, mn: fmt(F.rates.top_count.count), b: F.count.max_barrio, bn: fmt(F.count.max), k: fmt(F.hex.km2), h: fmt(F.hex.max) })}</p>` +
      `<p class="ln-small">${esc(T('Barrios count here only where the margin of error is within 30% of the estimate, so a gap is not the noise of a small sample.'))}</p>`;
    gloss(el);
  }

  // ---- C2 Two patterns that match are not a cause: degrees against poverty, by municipio and by barrio ----
  function drawCause() {
    const el = document.getElementById('lnCauseFig'), c = F.cause;
    if (!el) return;
    const pts = c.muni.points.filter(p => p[0] != null && p[1] != null), X = (v) => 50 + v * 8.5, Y = (v) => 210 - v * 3;
    const xmax = Math.ceil(Math.max(...pts.map(p => p[0])) / 10) * 10;
    const ax = [0, 20, 40, 60].filter(v => v <= xmax).map(v => `<text x="${X(v)}" y="228" font-size="11" text-anchor="middle" fill="#5C5E5E">${esc(T('{n}%', { n: fmt(v) }))}</text>`).join('') +
      [0, 20, 40, 60].map(v => `<text x="44" y="${Y(v) + 4}" font-size="11" text-anchor="end" fill="#5C5E5E">${esc(T('{n}%', { n: fmt(v) }))}</text>`).join('');
    const svg = `<svg viewBox="0 0 ${X(xmax) + 20} 250" role="img" aria-label="${esc(T('The {n} municipios by their share of adults with a degree and their poverty rate', { n: fmt(pts.length) }))}">` +
      `<line x1="50" y1="210" x2="${X(xmax)}" y2="210" stroke="#8C8E8E"/><line x1="50" y1="210" x2="50" y2="20" stroke="#8C8E8E"/>` +
      pts.map(p => `<circle cx="${X(p[0]).toFixed(1)}" cy="${Y(p[1]).toFixed(1)}" r="4" fill="#338CB3" fill-opacity=".75"/>`).join('') + ax +
      `<text x="${(X(xmax) + 50) / 2}" y="246" font-size="11" text-anchor="middle" fill="#2A2E2E">${esc(T('Adults with a bachelor\'s degree'))}</text>` +
      `<text x="56" y="14" font-size="11" fill="#2A2E2E">${esc(T('Poverty rate'))}</text></svg>`;
    el.innerHTML =
      `<p>${Th('Across the {n} municipios, the share of adults with a bachelor\'s degree and the poverty rate move in opposite directions: <b>r = {r}</b>.', { n: fmt(c.muni.n), r: fmt(c.muni.r, 2) })}</p>` +
      `<figure class="ln-fig ln-strip">${svg}</figure>` +
      `<p>${Th('Across {n} barrios the same two measures give <b>r = {r}</b>: the same direction, but weaker. A correlation depends on the areas it is measured in.', { n: fmt(c.barrio.n), r: fmt(c.barrio.r, 2) })}</p>` +
      `<p>${esc(T('Neither number says that a degree lowers poverty, or that poverty keeps people from a degree. Both can come from something else, such as where jobs are.'))}</p>` +
      `<p class="ln-small">${esc(T('Correlation computed by the map\'s own code, as the Analysis tab\'s workbench computes it, on the survey that ends in {y}.', { y: c.year }))}</p>`;
    gloss(el);
  }

  // ---- C3 What a map leaves out: counted and not drawn, and estimates not published ----
  function drawLeftout() {
    const el = document.getElementById('lnLeftoutFig'), o = F.leftout;
    if (!el) return;
    const stat = (v, label) => `<div class="ln-stat"><b>${v}</b><span>${esc(label)}</span></div>`;
    el.innerHTML =
      `<div class="ln-stats">${stat(fmt(o.withheld), T('tourism listings counted, never drawn'))}${stat(fmt(o.no_income), T('barrios with no published income'))}</div>` +
      `<p>${Th('<b>{n}</b> tourism listings have no point and no name in the published file: {h} holiday rentals, and {a} rented units whose name is a street address. They still count in their barrio and municipio.', { n: fmt(o.withheld), h: fmt(o.reasons.holiday_rental || 0), a: fmt(o.reasons.address || 0) })}</p>` +
      `<p>${Th('{c} of them are among the {t} tourism places the map counts (confidence 0.50 or more, no places of worship).', { t: fmt(o.counted), c: fmt(o.counted_not_drawn) })}</p>` +
      `<p>${Th('For median household income in {w}, <b>{n}</b> of the {b} barrios have no published estimate.', { w: o.window, n: fmt(o.no_income), b: fmt(o.barrios) })}</p>`;
    gloss(el);
  }

  // ---- D1 Bring your own data: what the tools accept, read from their own code ----
  function drawOwndata() {
    const el = document.getElementById('lnOwndataFig'), o = F.owndata;
    if (!el) return;
    el.innerHTML = '<ul class="ln-list">' + [
      Th('<b>Count my points</b> reads up to {n} points, in a file of up to {mb} MB. A count under {min} is shown as "fewer than {min}".', { n: fmt(o.max_points), mb: fmt(o.max_mb), min: fmt(o.min_shown) }),
      Th('<b>Study areas</b> holds up to {n} areas in a set, from a file of up to {mb} MB.', { n: fmt(o.max_areas), mb: fmt(o.areas_mb) }),
      esc(T('Nothing you load leaves your browser: the page sends no request with it.')),
    ].map(h => `<li>${h}</li>`).join('') + '</ul>';
    gloss(el);
  }

  // ---- D2 From the observatory to QGIS: the files, and the parts of a GEOID ----
  function drawQgis() {
    const el = document.getElementById('lnQgisFig'), q = F.qgis, g = q.geoid;
    if (!el) return;
    const part = (code, label) => `<span class="ln-geoid"><b>${esc(code)}</b><small>${esc(label)}</small></span>`;
    el.innerHTML =
      `<p>${Th('<b>{f}</b> has {n} barrios in {kb} KB. <b>{m}</b> has {mn} municipios in {mkb} KB. Both store longitude and latitude in degrees (GeoJSON, RFC 7946).', { f: q.barrios.file, n: fmt(q.barrios.features), kb: fmt(q.barrios.kb), m: q.municipios.file, mn: fmt(q.municipios.features), mkb: fmt(q.municipios.kb) })}</p>` +
      `<p>${Th('The GEOID of {b}, in {m}, read in three parts:', { b: g.barrio, m: g.municipality })}</p>` +
      `<p class="ln-geoids">${part(g.state, T('Puerto Rico'))}${part(g.county, T('municipio'))}${part(g.subdivision, T('barrio'))}</p>` +
      `<p>${Th('To measure in meters, reproject to <b>NAD83 / Puerto Rico &amp; Virgin Is.</b> (EPSG:32161).')}</p>`;
    gloss(el);
  }

  drawAreasize(); drawCause(); drawLeftout(); drawOwndata(); drawQgis();
})();
