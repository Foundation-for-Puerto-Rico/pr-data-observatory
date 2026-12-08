/* Section 6 of the Substance use page (substance-use.html; HANDOFF decision 125, step 3; docs/opioid-prescribing.md):
   opioid prescribing in Medicare Part D by municipio, every year since 2013. Reads data/opioid_prescribing_series.json (opioid_prescribing.py:
   CMS's opioid prescribing rate, long-acting opioid rate and opioid claims, placed by the prescriber's ZIP code; CMS leaves out counts of 1 to 10)
   and data/municipios.geojson, after the page's first figures are drawn. Shows Puerto Rico beside the United States by year, a map of one year
   and a table of the municipios. Uses the map helpers of js/health_deaths.js. It changes no figure. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc && doc.querySelector(s), HD = root.HealthDeaths;
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 2) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const pct = (v, d = 2) => v == null || !isFinite(v) ? '—' : fmt(v, d) + '%';
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])));
  // [key of the series, key in notes.island and notes.national, name, decimals]
  const MEASURES = [['opioid_rx_rate', 'rate', 'Opioids, % of all prescriptions', 2], ['opioid_rx_long_acting_pct', 'long_acting_pct', 'Long-acting, % of opioid prescriptions', 1]];
  let D, PROJ, S = { m: 'opioid_rx_rate', year: null, sort: ['v', -1] };

  const measure = (k) => MEASURES.find(m => m[0] === k);
  /** The island's figures and the nation's, by year: [{ year, pr, us }] for one measure ('rate' or 'long_acting_pct'). */
  function island(d, key) {
    return d.years.map(String).map(y => ({ year: y, pr: (d.notes.island[y] || {})[key] ?? null, us: (d.notes.national[y] || {})[key] ?? null }));
  }
  /** The municipios of one year, in the order asked: [{ id, name, v, v0, claims }]; v0 is the first year's value. null where CMS left the figure out;
      those rows come last either way. */
  function rows(d, key, year, sort) {
    const n = d.geo.ids.length - 1, V = d.vars.find(v => v.key === key).years, C = d.vars.find(v => v.key === 'opioid_rx_claims').years, y0 = String(d.years[0]);
    const out = d.geo.ids.slice(0, n).map((id, i) => ({ id, name: d.geo.names[i], v: V[year][i], v0: V[y0][i], claims: C[year][i] }));
    const [k, dir] = sort, byName = (p, q) => p.name.localeCompare(q.name, 'es');
    if (k === 'name') return out.sort((p, q) => byName(p, q) * dir);
    return out.sort((p, q) => (p[k] == null) - (q[k] == null) || (p[k] - q[k]) * dir || byName(p, q));
  }
  /** Four cuts that split the values into five classes of about the same size, kept to `d` decimals; repeated cuts are dropped. */
  function quintiles(values, d) {
    const a = values.filter(v => v != null && isFinite(v)).sort((p, q) => p - q), f = Math.pow(10, d);
    if (!a.length) return [];
    const at = (p) => { const x = (a.length - 1) * p, i = Math.floor(x), r = x - i; return Math.round((a[i] + (i + 1 < a.length ? (a[i + 1] - a[i]) * r : 0)) * f) / f; };
    return [...new Set([0.2, 0.4, 0.6, 0.8].map(at))];
  }
  root.OpioidPrescribing = { island, rows, quintiles, MEASURES };
  if (!doc || !$('#opMap') || !HD) return;

  function start() {
    Promise.all([fetchJson('data/opioid_prescribing_series.json'), fetchJson('data/municipios.geojson')]).then(([d, g]) => {
      D = d; PROJ = HD.projectGeo(g); S.year = String(d.years[d.years.length - 1]); controls(); render();
    }, (e) => { $('#opMap').innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);

  function controls() {
    $('#opControls').innerHTML = `<label>${esc_(tr('Measure'))} <select id="opMeasure">${MEASURES.map(([k, , l]) => `<option value="${k}"${k === S.m ? ' selected' : ''}>${esc_(tr(l))}</option>`).join('')}</select></label>
      <label>${esc_(tr('Year'))} <select id="opYear">${D.years.slice().reverse().map(y => `<option${String(y) === S.year ? ' selected' : ''}>${y}</option>`).join('')}</select></label>`;
    $('#opMeasure').onchange = (e) => { S.m = e.target.value; render(); };
    $('#opYear').onchange = (e) => { S.year = e.target.value; render(); };
  }

  function chart() {
    const [, key, label, dec] = measure(S.m), I = island(D, key), W = 720, H = 260, L = 48, Rm = 26, Tp = 14, B = 30;
    const top = Math.max(...I.flatMap(r => [r.pr, r.us]).filter(v => v != null)) * 1.05, p = Math.pow(10, Math.floor(Math.log10(top / 4)));
    const step = [1, 2, 2.5, 5, 10].map(f => f * p).find(s => s * 4 >= top), hi = step * 4;   // four round steps over the largest value
    const x = (k) => L + (W - L - Rm) * k / Math.max(1, I.length - 1), y = (v) => Tp + (H - Tp - B) * (1 - v / hi);
    const line = (f) => I.map((r, k) => r[f] == null ? '' : (k && I[k - 1][f] != null ? 'L' : 'M') + x(k).toFixed(1) + ',' + y(r[f]).toFixed(1)).join('');
    const ticks = [0, 1, 2, 3, 4].map(i => hi * i / 4), what = tr(label);
    $('#opIsland').innerHTML = `<h3 class="hc-h3">${esc_(tr('{what}: Puerto Rico and the United States, by year', { what }))}</h3>
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(tr('{what}, {a} to {b}', { what, a: I[0].year, b: I[I.length - 1].year }))}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${esc_(fmt(t, step % 1 ? 1 : 0))}%</text>`).join('')}
      ${I.map((r, k) => `<text class="tick" x="${x(k)}" y="${H - 8}" text-anchor="middle">${k % 2 === (I.length - 1) % 2 ? r.year : ''}</text>`).join('')}
      <path class="su-us" d="${line('us')}"/><path class="su-pr" d="${line('pr')}"/>
      ${I.map((r, k) => r.year === S.year && r.pr != null ? `<circle class="su-pr-dot" cx="${x(k)}" cy="${y(r.pr)}" r="4"/>` : '').join('')}</svg>
      <p class="hc-key"><span><i class="su-pr-k"></i>${esc_(tr('Puerto Rico'))}</span><span><i class="su-us-k"></i>${esc_(tr('United States (CMS national figure)'))}</span></p>
      <details class="hc-more"><summary>${esc_(tr('See the figures by year'))}</summary><table class="pm-table hc-table"><caption class="sr-only">${esc_(what)}</caption>
      <thead><tr><th scope="col">${esc_(tr('Year'))}</th><th scope="col" class="num">${esc_(tr('Puerto Rico'))}</th><th scope="col" class="num">${esc_(tr('United States'))}</th><th scope="col" class="num">${esc_(tr('Opioid prescriptions filled, Puerto Rico'))}</th></tr></thead>
      <tbody>${I.slice().reverse().map(r => `<tr><th scope="row">${r.year}</th><td class="num">${pct(r.pr, dec)}</td><td class="num">${pct(r.us, dec)}</td><td class="num">${fmt(D.notes.island[r.year].opioid_claims, 0)}</td></tr>`).join('')}</tbody></table></details>`;
  }

  function render() {
    chart();
    const [k, key, label, dec] = measure(S.m), R = rows(D, k, S.year, ['v', -1]), byId = new Map(R.map(r => [r.id, r])), cuts = quintiles(R.map(r => r.v), dec);
    const title = tr('Map of the 78 municipios shaded by {what}, {y}', { what: tr(label).toLowerCase(), y: S.year });
    $('#opMap').innerHTML = `<svg viewBox="0 0 ${PROJ.W} ${PROJ.H}" width="100%" role="img" aria-label="${esc_(title)}"><g>${PROJ.paths.map(p => {
      const r = byId.get(p.id) || {}, c = HD.classOf(r.v, cuts);
      const tip = c >= 0 ? tr('{name}: {v} ({n} opioid prescriptions filled)', { name: r.name, v: pct(r.v, dec), n: fmt(r.claims, 0) })
        : tr('{name}: left out by CMS (1 to 10 prescriptions)', { name: r.name || p.id });
      return `<path d="${p.d}" class="${c < 0 ? 'hd-na' : 'hd-c' + c}"><title>${esc_(tip)}</title></path>`;
    }).join('')}</g></svg>`;
    HD.tapTip($('#opMap'));
    const lab = cuts.length ? [tr('under {a}', { a: pct(cuts[0], dec) }), ...cuts.slice(0, -1).map((c, i) => tr('{a} to under {b}', { a: pct(c, dec), b: pct(cuts[i + 1], dec) })), tr('{a} or more', { a: pct(cuts[cuts.length - 1], dec) })] : [];
    $('#opLegend').innerHTML = `<span>${esc_(tr(label))}, ${S.year}:</span>` + lab.map((l, i) => `<span><i class="hd-c${i}"></i>${esc_(l)}</span>`).join('')
      + `<span><i class="hd-na"></i>${esc_(tr('left out by CMS'))}</span>`;
    const ok = R.filter(r => r.v != null), hi = ok[0], lo = ok[ok.length - 1], isl = D.notes.island[S.year], nat = D.notes.national[S.year], y0 = String(D.years[0]);
    let txt = k === 'opioid_rx_rate'
      ? tr('In {y}, {v} of the Medicare Part D prescriptions written in Puerto Rico were opioids ({n} of them), against {u} in the United States; in {y0}, {v0}.', { y: S.year, v: pct(isl.rate), n: fmt(isl.opioid_claims, 0), u: pct(nat.rate), y0, v0: pct(D.notes.island[y0].rate) })
      : tr('In {y}, {v} of the opioid prescriptions filled in Puerto Rico under Medicare Part D were long-acting, against {u} in the United States.', { y: S.year, v: pct(isl.long_acting_pct, 1), u: pct(nat.long_acting_pct, 1) });
    if (ok.length > 1) txt += ' ' + tr('Among the {k} municipios with a figure it goes from {lo} ({lon}) to {hi} ({hin}).', { k: ok.length, lo: pct(lo.v, dec), lon: lo.name, hi: pct(hi.v, dec), hin: hi.name });
    $('#opRead').textContent = txt;
    $('#opOpen').href = 'index.html#e=' + k + '.f';
    table();
  }

  function table() {
    const [k, , label, dec] = measure(S.m), y0 = String(D.years[0]), isl = D.notes.island[S.year], key = measure(S.m)[1];
    const th = (c, l, num) => { const on = S.sort[0] === c; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${S.sort[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${c}">${esc_(l)}${on ? (S.sort[1] > 0 ? ' ▲' : ' ▼') : ''}</button></th>`; };
    const cell = (v, d) => v == null ? `<span class="hc-few">${esc_(tr('left out'))}</span>` : (d == null ? fmt(v, 0) : pct(v, d));
    const row = (nm, v, v0, c, pr) => `<tr${pr ? ' class="hd-pr"' : ''}><th scope="row">${esc_(nm)}</th><td class="num">${cell(v, dec)}</td><td class="num">${cell(v0, dec)}</td><td class="num">${cell(c)}</td></tr>`;
    $('#opTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('{what}, {y}: select a heading to sort', { what: tr(label), y: S.year }))}</caption>
      <thead><tr>${th('name', tr('Municipio'))}${th('v', S.year, 1)}${th('v0', y0, 1)}${th('claims', tr('Opioid prescriptions filled, {y}', { y: S.year }), 1)}</tr></thead>
      <tbody>${row(tr('Puerto Rico'), isl[key], D.notes.island[y0][key], isl.opioid_claims, 1)}${rows(D, k, S.year, S.sort).map(r => row(r.name, r.v, r.v0, r.claims)).join('')}</tbody></table>`;
    $('#opTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const c = b.dataset.k; S.sort = [c, S.sort[0] === c ? -S.sort[1] : (c === 'name' ? 1 : -1)]; table(); }; });
  }
})(typeof window !== 'undefined' ? window : globalThis);
