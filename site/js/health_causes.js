/* Section 5 of the Health conditions page (health-conditions.html; HANDOFF decision 114, step 3; docs/deaths-by-cause.md):
   what the residents of each municipio died of in 2017 to 2021. Reads data/deaths_cause_series.json (deaths_cause.py: counts from the
   Registro Demográfico's death records and age-adjusted rates; no count under 10, no rate from fewer than 20 deaths) and
   data/municipios.geojson, after the page's first figures are drawn. Shows the island's causes, a map of one cause and a table.
   Uses the helpers of js/health_deaths.js. It changes no figure. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s), HD = root.HealthDeaths;
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 1) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const CAUSES = [['all', 'All causes'], ['heart', 'Heart disease'], ['cancer', 'Cancer'], ['diabetes', 'Diabetes'], ['alzheimer', 'Alzheimer\'s disease'], ['stroke', 'Stroke'],
    ['lung', 'Chronic lower respiratory diseases'], ['kidney', 'Kidney disease']];
  const OF = { heart: 'heart disease', cancer: 'cancer', diabetes: 'diabetes', alzheimer: 'Alzheimer\'s', stroke: 'stroke', lung: 'chronic lower respiratory diseases', kidney: 'kidney disease', all: 'all causes' };   // inside a sentence
  let D, PROJ, S = { cause: 'diabetes', sort: ['rate', -1] };

  /** The island's causes, largest first, without "all causes": [{ key, deaths, share, rate }]. */
  function island(d) {
    return CAUSES.filter(([k]) => k !== 'all').map(([k]) => ({ key: k, deaths: d.notes.island[k].deaths, share: d.notes.island[k].share_pct, rate: d.notes.island[k].rate })).sort((p, q) => q.deaths - p.deaths);
  }
  /** The municipios for one cause, in the order asked: [{ id, name, deaths, rate }] (null where the figure is withheld). */
  function rows(d, cause, sort) {
    const y = d.notes.label, n = d.geo.ids.length - 1, V = Object.fromEntries(d.vars.map(v => [v.key, v.years[y]]));
    const out = d.geo.ids.slice(0, n).map((id, i) => ({ id, name: d.geo.names[i], deaths: V['deaths_' + cause][i], rate: V['deaths_' + cause + '_rate'][i] }));
    const [k, dir] = sort;
    return out.sort((p, q) => (k === 'name' ? p.name.localeCompare(q.name, 'es') : ((p[k] ?? -Infinity) - (q[k] ?? -Infinity))) * dir || p.name.localeCompare(q.name, 'es'));
  }
  root.HealthCauses = { island, rows, CAUSES };
  if (!doc || !$('#dcMap') || !HD) return;

  function start() {
    Promise.all([fetchJson('data/deaths_cause_series.json'), fetchJson('data/municipios.geojson')]).then(([d, g]) => {
      D = d; PROJ = HD.projectGeo(g); controls(); render();
    }, (e) => { $('#dcMap').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);
  const span = () => D.notes.years[0] + '–' + D.notes.years[D.notes.years.length - 1];
  const name = (k) => T(CAUSES.find(c => c[0] === k)[1]);

  function controls() {
    $('#dcControls').innerHTML = `<label>${esc(T('Cause of death'))} <select id="dcCause">${CAUSES.map(([k, l]) => `<option value="${k}"${k === S.cause ? ' selected' : ''}>${esc(T(l))}</option>`).join('')}</select></label>`;
    $('#dcCause').onchange = (e) => { S.cause = e.target.value; render(); };
  }

  function render() {
    const n = D.geo.ids.length - 1, I = D.notes.island, all = I.all, top = island(D), max = top[0].deaths;
    $('#dcIsland').innerHTML = `<table class="pm-table hc-table"><caption>${esc(T('Puerto Rico, {w}: deaths by cause', { w: span() }))}</caption>
      <thead><tr><th scope="col">${esc(T('Cause of death'))}</th><th scope="col" class="num">${esc(T('Deaths in five years'))}</th><th scope="col" class="hc-barcell"><span class="sr-only">${esc(T('Chart'))}</span></th><th scope="col" class="num">${esc(T('Of every 100 deaths'))}</th><th scope="col" class="num">${esc(T('Per 100,000 a year, age-adjusted'))}</th></tr></thead>
      <tbody>${top.map(r => `<tr class="${r.key === S.cause ? 'sel' : ''}"><th scope="row"><button type="button" class="hc-pick" data-k="${r.key}">${esc(name(r.key))}</button></th><td class="num">${fmt(r.deaths, 0)}</td>
        <td class="hc-barcell"><span class="hc-bar" aria-hidden="true"><i style="width:${(r.deaths / max * 100).toFixed(1)}%"></i></span></td><td class="num">${fmt(r.share)}</td><td class="num">${fmt(r.rate)}</td></tr>`).join('')}
      <tr class="hd-pr${S.cause === 'all' ? ' sel' : ''}"><th scope="row"><button type="button" class="hc-pick" data-k="all">${esc(T('All causes'))}</button></th><td class="num">${fmt(all.deaths, 0)}</td><td class="hc-barcell"></td><td class="num">${fmt(100, 0)}</td><td class="num">${fmt(all.rate)}</td></tr></tbody></table>`;
    $('#dcIsland').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { S.cause = b.dataset.k; $('#dcCause').value = S.cause; render(); }; });

    const R = rows(D, S.cause, ['rate', -1]), rate = new Map(R.map(r => [r.id, r])), cuts = HD.quintiles(R.map(r => r.rate)), cause = T(OF[S.cause]);
    const title = T('Map of the 78 municipios shaded by deaths from {cause} per 100,000 residents a year, age-adjusted, {w}', { cause, w: span() });
    $('#dcMap').innerHTML = `<svg viewBox="0 0 ${PROJ.W} ${PROJ.H}" width="100%" role="img" aria-label="${esc(title)}"><g>${PROJ.paths.map(p => {
      const r = rate.get(p.id) || {}, k = HD.classOf(r.rate, cuts);
      return `<path d="${p.d}" class="${k < 0 ? 'hd-na' : 'hd-c' + k}"><title>${esc(k < 0 ? T('{name}: fewer than {n} deaths, no rate', { name: r.name || p.id, n: D.notes.rate_floor }) : T('{name}: {v} per 100,000 ({d} deaths)', { name: r.name, v: fmt(r.rate), d: fmt(r.deaths, 0) }))}</title></path>`;
    }).join('')}</g></svg>`;
    HD.tapTip($('#dcMap'));
    const lab = cuts.length ? [T('under {a}', { a: fmt(cuts[0]) }), ...cuts.slice(0, -1).map((c, i) => T('{a} to under {b}', { a: fmt(c), b: fmt(cuts[i + 1]) })), T('{a} or more', { a: fmt(cuts[3]) })] : [];
    const none = R.filter(r => r.rate == null).length;
    $('#dcLegend').innerHTML = `<span>${esc(T('Deaths per 100,000 a year'))}:</span>` + lab.map((l, i) => `<span><i class="hd-c${i}"></i>${esc(l)}</span>`).join('')
      + (none ? `<span><i class="hd-na"></i>${esc(T('fewer than {n} deaths: no rate', { n: D.notes.rate_floor }))}</span>` : '');
    const ok = R.filter(r => r.rate != null), hi = ok[0], lo = ok[ok.length - 1], c = I[S.cause];
    $('#dcRead').textContent = (S.cause === 'all'
      ? T('In {w}, {d} residents of Puerto Rico died: {v} a year for every 100,000, with the effect of age taken out.', { w: span(), d: fmt(c.deaths, 0), v: fmt(c.rate) })
      : T('In {w}, {d} residents of Puerto Rico died of {cause}, {s} of every 100 deaths: {v} a year for every 100,000, with the effect of age taken out.', { w: span(), d: fmt(c.deaths, 0), cause, s: fmt(c.share_pct), v: fmt(c.rate) }))
      + ' ' + T('Among the municipios with a rate, it goes from {lo} ({lon}) to {hi} ({hin}).', { lo: fmt(lo.rate), lon: lo.name, hi: fmt(hi.rate), hin: hi.name });
    $('#dcOpen').href = 'index.html#e=deaths_' + S.cause + '_rate.f';
    table(n);
  }

  function table() {
    const th = (k, l, num) => { const on = S.sort[0] === k; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${S.sort[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${k}">${esc(l)}${on ? (S.sort[1] > 0 ? ' ▲' : ' ▼') : ''}</button></th>`; };
    const c = D.notes.island[S.cause], few = (v, f) => v == null ? `<span class="hc-few">${esc(T('fewer than {n}', { n: f }))}</span>` : null;
    const row = (nm, d, r, cls) => `<tr${cls ? ' class="hd-pr"' : ''}><th scope="row">${esc(nm)}</th><td class="num">${few(d, D.notes.floor) || fmt(d, 0)}</td><td class="num">${r == null ? '—' : fmt(r)}</td></tr>`;
    $('#dcTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc(T('{cause}, {w}: select a heading to sort', { cause: name(S.cause), w: span() }))}</caption>
      <thead><tr>${th('name', T('Municipio'))}${th('deaths', T('Deaths in five years'), 1)}${th('rate', T('Per 100,000 a year, age-adjusted'), 1)}</tr></thead>
      <tbody>${row(T('Puerto Rico'), c.deaths, c.rate, 1)}${rows(D, S.cause, S.sort).map(r => row(r.name, r.deaths, r.rate)).join('')}</tbody></table>`;
    $('#dcTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const k = b.dataset.k; S.sort = [k, S.sort[0] === k ? -S.sort[1] : (k === 'name' ? 1 : -1)]; table(); }; });
  }
})(typeof window !== 'undefined' ? window : globalThis);
