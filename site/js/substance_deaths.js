/* Section 5 of the Substance use page (substance-use.html; HANDOFF decision 125, step 2; docs/substance-deaths.md):
   the residents of each municipio who died of a drug overdose or of an alcohol-induced cause in 2017 to 2021. Reads
   data/substance_deaths_series.json (substance_deaths.py: counts from the Registro Demográfico's death records and age-adjusted
   rates; no count under 10, no rate from fewer than 20 deaths) and data/municipios.geojson, after the page's first figures are drawn.
   Shows the island's two causes, a map of one, the island's deaths by year and a table of the municipios.
   Uses the helpers of js/health_deaths.js. It changes no figure. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc && doc.querySelector(s), HD = root.HealthDeaths;
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 1) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])));
  const CAUSES = [['overdose', 'Drug overdose'], ['alcohol', 'Alcohol-induced']];
  const OF = { overdose: 'a drug overdose', alcohol: 'an alcohol-induced cause' };   // inside a sentence
  const OD_COLS = [['overdose', 'Overdose deaths'], ['cdc', 'CDC\'s provisional count'], ['od_synthetic', 'Fentanyl and other synthetic opioids'], ['od_cocaine', 'Cocaine'], ['od_any_opioid', 'Any opioid']];
  const ALC_COLS = [['alcohol', 'Alcohol-induced deaths'], ['alc_liver', 'Alcoholic liver disease'], ['alc_mental', 'Mental and behavioural disorders due to alcohol'], ['alc_poisoning', 'Alcohol poisoning']];
  let D, PROJ, S = { cause: 'overdose', sort: ['rate', -1] };

  /** The island's two causes: [{ key, deaths, rate, withCount, withRate }]. */
  function island(d) {
    return CAUSES.map(([k]) => { const c = d.notes.island[k]; return { key: k, deaths: c.deaths, rate: c.rate, withCount: c.municipios_with_count, withRate: c.municipios_with_rate }; });
  }
  /** The municipios for one cause, in the order asked: [{ id, name, deaths, rate }] (null where the figure is withheld or under the floor). */
  function rows(d, cause, sort) {
    const y = d.notes.label, n = d.geo.ids.length - 1, V = Object.fromEntries(d.vars.map(v => [v.key, v.years[y]]));
    const out = d.geo.ids.slice(0, n).map((id, i) => ({ id, name: d.geo.names[i], deaths: V['deaths_' + cause][i], rate: V['deaths_' + cause + '_rate'][i] }));
    const [k, dir] = sort;
    return out.sort((p, q) => (k === 'name' ? p.name.localeCompare(q.name, 'es') : ((p[k] ?? -Infinity) - (q[k] ?? -Infinity))) * dir || p.name.localeCompare(q.name, 'es'));
  }
  /** One value of the island's deaths by year: the count, CDC's provisional count for 'cdc', null under the floor. */
  function yearValue(d, col, y) {
    if (col === 'cdc') return ((d.notes.check.years || {})[y] || {}).cdc ?? null;
    return ((d.notes.by_year[col] || {})[y]) ?? null;
  }
  root.SubstanceDeaths = { island, rows, yearValue, CAUSES };
  if (!doc || !$('#sdMap') || !HD) return;

  function start() {
    Promise.all([fetchJson('data/substance_deaths_series.json'), fetchJson('data/municipios.geojson')]).then(([d, g]) => {
      D = d; PROJ = HD.projectGeo(g); controls(); render(); years();
    }, (e) => { $('#sdMap').innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);
  const span = () => D.notes.years[0] + '–' + D.notes.years[D.notes.years.length - 1];
  const name = (k) => tr(CAUSES.find(c => c[0] === k)[1]);
  const few = (v, f) => v == null ? `<span class="hc-few">${esc_(tr('fewer than {n}', { n: f }))}</span>` : null;

  function controls() {
    $('#sdControls').innerHTML = `<label>${esc_(tr('Cause of death'))} <select id="sdCause">${CAUSES.map(([k, l]) => `<option value="${k}"${k === S.cause ? ' selected' : ''}>${esc_(tr(l))}</option>`).join('')}</select></label>`;
    $('#sdCause').onchange = (e) => { S.cause = e.target.value; render(); };
  }

  function render() {
    $('#sdIsland').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Puerto Rico, {w}: overdose and alcohol-induced deaths', { w: span() }))}</caption>
      <thead><tr><th scope="col">${esc_(tr('Cause of death'))}</th><th scope="col" class="num">${esc_(tr('Deaths in five years'))}</th><th scope="col" class="num">${esc_(tr('Per 100,000 a year, age-adjusted'))}</th><th scope="col" class="num">${esc_(tr('Municipios with a count'))}</th></tr></thead>
      <tbody>${island(D).map(r => `<tr class="${r.key === S.cause ? 'sel' : ''}"><th scope="row"><button type="button" class="hc-pick" data-k="${r.key}">${esc_(name(r.key))}</button></th><td class="num">${fmt(r.deaths, 0)}</td><td class="num">${fmt(r.rate)}</td><td class="num">${fmt(r.withCount, 0)}</td></tr>`).join('')}</tbody></table>`;
    $('#sdIsland').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { S.cause = b.dataset.k; $('#sdCause').value = S.cause; render(); }; });

    const R = rows(D, S.cause, ['rate', -1]), byId = new Map(R.map(r => [r.id, r])), cuts = HD.quintiles(R.map(r => r.rate)), cause = tr(OF[S.cause]);
    const title = tr('Map of the 78 municipios shaded by deaths from {cause} per 100,000 residents a year, age-adjusted, {w}', { cause, w: span() });
    $('#sdMap').innerHTML = `<svg viewBox="0 0 ${PROJ.W} ${PROJ.H}" width="100%" role="img" aria-label="${esc_(title)}"><g>${PROJ.paths.map(p => {
      const r = byId.get(p.id) || {}, k = HD.classOf(r.rate, cuts);
      const tip = k >= 0 ? tr('{name}: {v} per 100,000 ({d} deaths)', { name: r.name, v: fmt(r.rate), d: fmt(r.deaths, 0) })
        : r.deaths != null ? tr('{name}: {d} deaths, fewer than {n}: no rate', { name: r.name, d: fmt(r.deaths, 0), n: D.notes.rate_floor })
        : tr('{name}: fewer than {n} deaths, or not published', { name: r.name || p.id, n: D.notes.floor });
      return `<path d="${p.d}" class="${k < 0 ? 'hd-na' : 'hd-c' + k}"><title>${esc_(tip)}</title></path>`;
    }).join('')}</g></svg>`;
    HD.tapTip($('#sdMap'));
    const lab = cuts.length ? [tr('under {a}', { a: fmt(cuts[0]) }), ...cuts.slice(0, -1).map((c, i) => tr('{a} to under {b}', { a: fmt(c), b: fmt(cuts[i + 1]) })), tr('{a} or more', { a: fmt(cuts[cuts.length - 1]) })] : [];
    $('#sdLegend').innerHTML = `<span>${esc_(tr('Deaths per 100,000 a year'))}:</span>` + lab.map((l, i) => `<span><i class="hd-c${i}"></i>${esc_(l)}</span>`).join('')
      + `<span><i class="hd-na"></i>${esc_(tr('fewer than {n} deaths: no rate', { n: D.notes.rate_floor }))}</span>`;
    const ok = R.filter(r => r.rate != null), hi = ok[0], lo = ok[ok.length - 1], c = D.notes.island[S.cause];
    $('#sdRead').textContent = tr('In {w}, {d} residents of Puerto Rico died of {cause}: {v} a year for every 100,000, with the effect of age taken out.', { w: span(), d: fmt(c.deaths, 0), cause, v: fmt(c.rate) })
      + ' ' + (ok.length > 1 ? tr('{k} municipios had {n} deaths or more; among them the rate goes from {lo} ({lon}) to {hi} ({hin}).', { k: ok.length, n: D.notes.rate_floor, lo: fmt(lo.rate), lon: lo.name, hi: fmt(hi.rate), hin: hi.name }) : '');
    $('#sdOpen').href = 'index.html#e=deaths_' + S.cause + '_rate.f';
    table();
  }

  function yearTable(cols, cap) {
    const ys = D.notes.years.map(String);
    return `<table class="pm-table hc-table"><caption>${esc_(cap)}</caption><thead><tr><th scope="col">${esc_(tr('Year'))}</th>${cols.map(([, l]) => `<th scope="col" class="num">${esc_(tr(l))}</th>`).join('')}</tr></thead>
      <tbody>${ys.map(y => `<tr><th scope="row">${y}</th>${cols.map(([k]) => `<td class="num">${few(yearValue(D, k, y), D.notes.floor) || fmt(yearValue(D, k, y), 0)}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  }
  function years() {
    $('#sdYears').innerHTML = yearTable(OD_COLS, tr('Overdose deaths of residents by year, and the drugs named')) + yearTable(ALC_COLS, tr('Alcohol-induced deaths of residents by year, and their main causes'));
  }

  function table() {
    const th = (k, l, num) => { const on = S.sort[0] === k; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${S.sort[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${k}">${esc_(l)}${on ? (S.sort[1] > 0 ? ' ▲' : ' ▼') : ''}</button></th>`; };
    const c = D.notes.island[S.cause];
    const row = (nm, d, r, pr) => `<tr${pr ? ' class="hd-pr"' : ''}><th scope="row">${esc_(nm)}</th><td class="num">${few(d, D.notes.floor) || fmt(d, 0)}</td><td class="num">${r == null ? '—' : fmt(r)}</td></tr>`;
    $('#sdTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('{cause}, {w}: select a heading to sort', { cause: name(S.cause), w: span() }))}</caption>
      <thead><tr>${th('name', tr('Municipio'))}${th('deaths', tr('Deaths in five years'), 1)}${th('rate', tr('Per 100,000 a year, age-adjusted'), 1)}</tr></thead>
      <tbody>${row(tr('Puerto Rico'), c.deaths, c.rate, 1)}${rows(D, S.cause, S.sort).map(r => row(r.name, r.deaths, r.rate)).join('')}</tbody></table>`;
    $('#sdTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const k = b.dataset.k; S.sort = [k, S.sort[0] === k ? -S.sort[1] : (k === 'name' ? 1 : -1)]; table(); }; });
  }
})(typeof window !== 'undefined' ? window : globalThis);
