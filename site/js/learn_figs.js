/* PR Data Observatory: the figures of the Learn page's lessons (learn.html; docs/learn.md, HANDOFF decisions 106 and 137). In each lesson, the part
   called "In the observatory": the same idea on real data. Every figure comes from window.LEARN, which learn.py computes from the published data
   files (js/learn_items.js); nothing here is a typed number. Interface words are T() keys of the learn scope.
   This file is not part of the page's first load: js/learn_page.js adds it when a lesson is opened, or with the whole page (learn.html?view=all).
   A lesson the visitor does (decision 137: all of "Read a map") draws itself from its own file and has nothing here. Nothing is stored and nothing is sent: the one
   file read is the rain gauges' own layer, when its lesson is opened. */
(function () {
  'use strict';
  const L = window.LEARN;
  if (!L || !document.getElementById('lnCards')) return;
  const F = L.figures;
  const gloss = (el) => { if (window.Core && Core.glossary && Core.glossary.mark) Core.glossary.mark(el); };
  const dist = (m) => (m >= 1000 ? T('{n} km', { n: fmt(m / 1000, m % 1000 ? 1 : 0) }) : T('{n} m', { n: fmt(m) }));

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

  // ---- B3 What is near: what each distance around a public plaza holds ----
  let nearI = 1;   // 800 m, the distance the Area around a point tool opens with
  function drawNear() {
    const el = document.getElementById('lnNearFig'), n = F.near;
    if (!el) return;
    const ring = n.rings[nearI], base = n.rings[0], R = 92, C = 104;
    const chips = n.rings.map((r, i) => `<button type="button" class="ln-chip" data-ring="${i}" aria-pressed="${i === nearI}">${esc(dist(r.m))}</button>`).join('');
    // the chosen ring fills the drawing; the shorter distances are drawn inside it at the same scale
    const inner = n.rings.slice(0, nearI).map(r => `<circle cx="${C}" cy="${C}" r="${(R * r.m / ring.m).toFixed(1)}" fill="none" stroke="#338CB3" stroke-width="1" stroke-dasharray="3 3"/>`).join('');
    const svg = `<svg viewBox="0 0 208 208" role="img" aria-label="${esc(T('A ring of {d} around the plaza, with the shorter distances inside it', { d: dist(ring.m) }))}">` +
      `<circle cx="${C}" cy="${C}" r="${R}" fill="#BDE0F2" stroke="#338CB3" stroke-width="2"/>${inner}` +
      `<line x1="${C}" y1="${C}" x2="${C + R}" y2="${C}" stroke="#205D7B" stroke-width="1.5"/>` +
      `<text x="${C + R / 2}" y="${C - 6}" font-size="13" font-weight="700" fill="#205D7B" text-anchor="middle">${esc(dist(ring.m))}</text>` +
      `<circle cx="${C}" cy="${C}" r="6" fill="#FF4D38" stroke="#FFFFFF" stroke-width="2"/></svg>`;
    const times = ring.m / base.m, x = times * times;
    const stat = (v, label) => `<div class="ln-stat"><b>${v}</b><span>${esc(label)}</span></div>`;
    const tr = (r, i) => `<tr${i === nearI ? ' class="ln-on"' : ''}><th scope="row">${esc(dist(r.m))}</th><td>${fmt(r.places)}</td><td>${fmt(r.residents)}</td><td>${fmt(r.km2, 1)}</td></tr>`;
    el.innerHTML =
      `<p>${Th('Around <b>{place}</b>, in {muni}. Choose a distance:', { place: n.place, muni: n.municipality })}</p>` +
      `<div class="ln-switch" role="group" aria-label="${esc(T('Distance of the ring'))}">${chips}</div>` +
      `<div class="ln-near">${svg}<div>` +
      `<div class="ln-stats">${stat(fmt(ring.places), T('tourism places'))}${stat(fmt(ring.residents), T('residents, about'))}${stat(fmt(ring.km2, 1), T('km² of land and sea'))}</div>` +
      `<p>${nearI ? Th('This ring holds <b>{x} times</b> the area of the {d} ring, for a distance {t} times as long.', { x: fmt(x, x % 1 ? 1 : 0), d: dist(base.m), t: fmt(times, times % 1 ? 1 : 0) })
        : esc(T('This is the shortest distance. Choose a longer one and watch how fast the area grows.'))}</p>` +
      `</div></div>` +
      `<table class="ln-table"><caption>${esc(T('Every distance, in a straight line from the plaza'))}</caption>` +
      `<thead><tr><th scope="col">${esc(T('Distance'))}</th><th scope="col">${esc(T('Tourism places'))}</th><th scope="col">${esc(T('Residents'))}</th><th scope="col">${esc(T('Area, km²'))}</th></tr></thead>` +
      `<tbody>${n.rings.map(tr).join('')}</tbody></table>` +
      `<p class="ln-small">${esc(T('Counted as the Area around a point tool counts them: every listed tourism place that has a point, and the residents of the 2020 Census blocks whose point falls inside the ring.'))}</p>`;
    const at = `c=${n.lat},${n.lng},16`;
    const a = document.getElementById('lnNearTry'), b = document.getElementById('lnNearRings');
    if (a) a.href = `index.html#${at}&l=places&mt=b:study:saAroundH`;
    if (b) b.href = `index.html#${at}&l=stops,rings`;
    gloss(el);
  }

  // ---- B1 How many, how much: tourism places counted by barrio ----
  function drawCount() {
    const el = document.getElementById('lnCountFig'), c = F.count;
    if (!el) return;
    const label = (i) => (i === 0 ? T('none') : i === c.bins.length - 1 ? T('{n} or more', { n: fmt(c.bins[i]) }) : T('{a} to {b}', { a: fmt(c.bins[i]), b: fmt(c.bins[i + 1] - 1) }));
    const max = Math.max(...c.hist);
    const bars = c.hist.map((n, i) => `<li class="ln-row"><span class="ln-name">${esc(label(i))}</span>` +
      `<span class="ln-track"><span class="ln-bar" style="width:${Math.max(1, Math.round(n / max * 100))}%"></span></span><span class="ln-num">${fmt(n)}</span></li>`).join('');
    el.innerHTML =
      `<p>${Th('Tourism places are counted in <b>{b}</b> barrios: {t} in all.', { b: fmt(c.barrios), t: fmt(c.total) })}</p>` +
      `<p>${Th('The mean is <b>{mean}</b> places a barrio. The median barrio has <b>{median}</b>. {below} of the {b} barrios are below the mean.', { mean: fmt(c.mean, 1), median: fmt(c.median), below: fmt(c.below_mean), b: fmt(c.barrios) })}</p>` +
      `<p>${Th('{barrio}, in {muni}, has {max}. {none} barrios have none. The tenth of the barrios with the most hold {share}% of all the places.', { barrio: c.max_barrio, muni: c.max_municipio, max: fmt(c.max), none: fmt(c.none), share: fmt(c.top_decile_share, 1) })}</p>` +
      `<p class="ln-cap">${esc(T('Barrios by the number of tourism places they hold'))}</p><ol class="ln-bars ln-hist">${bars}</ol>` +
      `<p class="ln-small">${esc(T('Tourism places as the observatory counts them, by the barrio each one falls in.'))}</p>`;
    gloss(el);
  }

  // ---- B2 What overlaps: tourism places inside another layer ----
  let overlayKey = 'flood';
  function drawOverlay() {
    const el = document.getElementById('lnOverlayFig'), o = F.overlay;
    if (!el) return;
    const L2 = o[overlayKey];
    const chip = (k, label) => `<button type="button" class="ln-chip" data-overlay="${k}" aria-pressed="${overlayKey === k}">${esc(label)}</button>`;
    const rows = L2.top.map(r => `<tr><th scope="row">${esc(r[0])}</th><td>${fmt(r[1])}</td><td>${fmt(r[2])}</td><td>${fmt(r[3], 1)}%</td></tr>`).join('');
    el.innerHTML =
      `<div class="ln-switch" role="group" aria-label="${esc(T('Layer placed under the tourism places'))}">${chip('flood', T('Flood hazard area'))}${chip('protected', T('Protected areas'))}</div>` +
      `<p>${overlayKey === 'flood'
        ? Th('<b>{n}</b> of the {t} tourism places are inside FEMA\'s Special Flood Hazard Area: <b>{pct}%</b>.', { n: fmt(L2.inside), t: fmt(o.places), pct: fmt(L2.pct, 1) })
        : Th('<b>{n}</b> of the {t} tourism places are inside a protected area: <b>{pct}%</b>.', { n: fmt(L2.inside), t: fmt(o.places), pct: fmt(L2.pct, 1) })}</p>` +
      `<table class="ln-table"><caption>${esc(T('The five municipios with the largest share inside'))}</caption>` +
      `<thead><tr><th scope="col">${esc(T('Municipio'))}</th><th scope="col">${esc(T('Inside'))}</th><th scope="col">${esc(T('Tourism places'))}</th><th scope="col">${esc(T('Share'))}</th></tr></thead><tbody>${rows}</tbody></table>` +
      `<p>${esc(Tn(L2.none, '{n} municipio has no place inside.', '{n} municipios have no place inside.'))}</p>` +
      `<p class="ln-small">${esc(T('Each place is a point; the build checks which outline it falls in.'))}</p>`;
    gloss(el);
  }

  // ---- B4 How to get there: a walk along the roads beside the ring of the same distance ----
  let walkI = 1;   // 10 minutes
  function drawWalk() {
    const el = document.getElementById('lnNetworkFig'), w = F.walk;
    if (!el) return;
    const s = w.steps[walkI];
    const chips = w.steps.map((x, i) => `<button type="button" class="ln-chip" data-walk="${i}" aria-pressed="${i === walkI}">${esc(T('{n} minutes', { n: fmt(x.min) }))}</button>`).join('');
    const pair = (label, a, b2, d) => `<li class="ln-row ln-b"><span class="ln-name">${esc(T('Ring'))}</span><span class="ln-track"><span class="ln-bar" style="width:100%"></span></span><span class="ln-num">${fmt(a, d)}</span></li>` +
      `<li class="ln-row ln-a"><span class="ln-name">${esc(T('Walk'))}</span><span class="ln-track"><span class="ln-bar" style="width:${Math.max(1, Math.round(b2 / a * 100))}%"></span></span><span class="ln-num">${fmt(b2, d)}</span></li>`;
    const tr = (x, i) => `<tr${i === walkI ? ' class="ln-on"' : ''}><th scope="row">${esc(T('{n} minutes', { n: fmt(x.min) }))}</th><td>${esc(dist(x.m))}</td><td>${fmt(x.residents)}</td><td>${fmt(x.ring_residents)}</td><td>${fmt(x.km2, 1)}</td><td>${fmt(x.ring_km2, 1)}</td></tr>`;
    el.innerHTML =
      `<p>${Th('A walk from <b>{place}</b>, in {muni}, at 4.8 km an hour. Choose the minutes:', { place: w.place, muni: w.municipality })}</p>` +
      `<div class="ln-switch" role="group" aria-label="${esc(T('Minutes of the walk'))}">${chips}</div>` +
      `<p>${Th('In <b>{min} minutes</b> ({d}) the walk along mapped roads reaches about <b>{r}</b> residents. The ring of {d} holds {rr}. The walk reaches <b>{pct}%</b> of them.',
        { min: fmt(s.min), d: dist(s.m), r: fmt(s.residents), rr: fmt(s.ring_residents), pct: fmt(s.residents / s.ring_residents * 100) })}</p>` +
      `<p class="ln-cap">${esc(T('Residents'))}</p><ol class="ln-bars ln-pair">${pair('', s.ring_residents, s.residents, 0)}</ol>` +
      `<p class="ln-cap">${esc(T('Area, km²'))}</p><ol class="ln-bars ln-pair">${pair('', s.ring_km2, s.km2, 1)}</ol>` +
      `<table class="ln-table"><caption>${esc(T('Every walk, beside the ring of the same distance'))}</caption>` +
      `<thead><tr><th scope="col">${esc(T('Walk'))}</th><th scope="col">${esc(T('Distance'))}</th><th scope="col">${esc(T('Residents, walk'))}</th><th scope="col">${esc(T('Residents, ring'))}</th><th scope="col">${esc(T('km², walk'))}</th><th scope="col">${esc(T('km², ring'))}</th></tr></thead>` +
      `<tbody>${w.steps.map(tr).join('')}</tbody></table>` +
      `<p class="ln-small">${esc(T('Traced as the Walking time tool traces it, on the mapped roads; residents of the 2020 Census blocks whose point falls inside.'))}</p>`;
    const a = document.getElementById('lnWalkTry');
    if (a) a.href = `index.html#c=${w.lat},${w.lng},15&mt=b:study:saWalkH`;
    gloss(el);
  }

  // ---- B5 Between measurements: how far apart the rain gauges are (read from the layer's own file when the lesson comes into view) ----
  let rainP = null;
  function drawBetween() {
    const el = document.getElementById('lnBetweenFig');
    if (!el || rainP) return;
    el.innerHTML = `<p class="ln-small">${esc(T('Reading the rain gauges…'))}</p>`;
    rainP = fetchJson('data/rain_gauges.geojson').then((g) => {   // common.js: tried again once when a download fails
      const pts = g.features.map(f => f.geometry.coordinates).filter(c => Array.isArray(c) && isFinite(c[0]) && isFinite(c[1]));
      const km = (a, b2) => Math.hypot((a[0] - b2[0]) * 111.32 * Math.cos(a[1] * Math.PI / 180), (a[1] - b2[1]) * 110.574);
      const near = pts.map((a, i) => Math.min(...pts.filter((_, j) => j !== i).map(b2 => km(a, b2)))).sort((x, y) => x - y);
      const median = near.length % 2 ? near[(near.length - 1) / 2] : (near[near.length / 2 - 1] + near[near.length / 2]) / 2;
      el.innerHTML =
        `<p>${Th('<b>Rainfall</b> draws <b>{n}</b> rain gauges for {km2} km² of land: one gauge for every <b>{per}</b> km².', { n: fmt(pts.length), km2: fmt(F.land_km2), per: fmt(F.land_km2 / pts.length) })}</p>` +
        `<p>${Th('From a gauge, the nearest other gauge is {med} km away (the median). The most isolated gauge is <b>{max} km</b> from any other.', { med: fmt(median, 1), max: fmt(near[near.length - 1], 1) })}</p>` +
        `<p>${Th('<b>Surface heat</b> has a measured value in every cell of {m} m.', { m: fmt(F.shapes.cell_m) })}</p>` +
        `<p class="ln-small">${esc(T('The gauges are read from the layer\'s own file as you open this lesson, so the count is today\'s.'))}</p>`;
      gloss(el);
    }, () => { rainP = null; el.innerHTML = `<p class="ln-small">${esc(T('The rain gauges could not be read. Check your connection and open the lesson again.'))}</p>`; });
  }

  // ---- B6 Where things concentrate: tourism places counted in hexagons of equal area ----
  function drawHex() {
    const el = document.getElementById('lnConcentrateFig'), h = F.hex;
    if (!el) return;
    el.innerHTML =
      `<p>${Th('The <b>{p}</b> tourism places on the map fall in <b>{c}</b> hexagons of {a} km².', { p: fmt(h.places), c: fmt(h.cells), a: fmt(h.km2) })}</p>` +
      `<p>${Th('Half of the places are in only <b>{h}</b> of those hexagons ({pct}%). The ten fullest hold {t}% of all the places.', { h: fmt(h.half_cells), pct: fmt(h.half_pct_of_cells, 1), t: fmt(h.top10_pct, 1) })}</p>` +
      `<p>${Th('The fullest hexagon has {max} places. {one} hexagons have a single place.', { max: fmt(h.max), one: fmt(h.one) })}</p>` +
      `<p class="ln-small">${esc(T('Counted as "Places in hexagons" counts them, with the map\'s own filters.'))}</p>`;
    gloss(el);
  }

  // a pressed chip redraws its lesson and keeps the keyboard focus on the same choice
  document.addEventListener('click', (e) => {
    const b = e.target.closest('.ln-chip');
    if (!b) return;
    if (b.dataset.ring) { nearI = +b.dataset.ring; drawNear(); const f = document.querySelector(`.ln-chip[data-ring="${nearI}"]`); if (f) f.focus(); }
    else if (b.dataset.overlay) { overlayKey = b.dataset.overlay; drawOverlay(); const f = document.querySelector(`.ln-chip[data-overlay="${overlayKey}"]`); if (f) f.focus(); }
    else if (b.dataset.walk) { walkI = +b.dataset.walk; drawWalk(); const f = document.querySelector(`.ln-chip[data-walk="${walkI}"]`); if (f) f.focus(); }
  });

  drawNear(); drawCount(); drawOverlay(); drawWalk(); drawHex(); drawAreasize(); drawCause(); drawLeftout(); drawOwndata(); drawQgis();
  // the rain gauges are a file of their own: it is read only when its lesson comes near the screen
  const between = document.getElementById('lesson-between');
  if (between && typeof IntersectionObserver === 'function') { const io = new IntersectionObserver((es) => { if (es.some(e => e.isIntersecting)) { io.disconnect(); drawBetween(); } }, { rootMargin: '600px' }); io.observe(between); }
  else if (between) drawBetween();
  const toBetween = () => { if (location.hash === '#lesson-between') drawBetween(); };   // a link straight to the lesson
  window.addEventListener('hashchange', toBetween); toBetween();
})();
