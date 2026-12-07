/* Section 7 of the Substance use page (substance-use.html; HANDOFF decision 125, step 4; docs/treatment-places.md): places that offer substance use
   treatment, counted by municipio. Reads the counts already published in data/community_series.json (community_assets.py: SAMHSA's National
   Directories, facilities that answered the National Substance Use and Mental Health Services Survey; bh_su = substance use treatment only,
   bh_both = substance use and mental health treatment) and data/municipios.geojson, after the page's first figures are drawn. Counts only:
   no place is drawn or named. Uses the map helpers of js/health_deaths.js. It changes no figure. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc && doc.querySelector(s), HD = root.HealthDeaths;
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v) => Number(v).toLocaleString(loc());
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])));
  // [key, name]: 'su' is the sum of the two published series
  const MEASURES = [['su', 'All places that offer substance use treatment'], ['bh_su', 'Substance use treatment only'], ['bh_both', 'Substance use and mental health treatment']];
  const CLASSES = [[0, 0, 'No places'], [1, 1, '1'], [2, 2, '2'], [3, 4, '3 to 4'], [5, Infinity, '5 or more']];
  let D, PROJ, S = { m: 'su', sort: ['su', -1] };

  /** The municipios with their counts: [{ id, name, su, only, both }], in the order asked; ties by name. */
  function rows(d, sort) {
    const n = d.geo.ids.length - 1, get = (k) => { const v = d.vars.find(x => x.key === k); return v.years[Object.keys(v.years)[0]]; };
    const A = get('bh_su'), B = get('bh_both');
    const out = d.geo.ids.slice(0, n).map((id, i) => ({ id, name: d.geo.names[i], only: A[i] || 0, both: B[i] || 0, su: (A[i] || 0) + (B[i] || 0) }));
    const [k, dir] = sort || ['su', -1], byName = (p, q) => p.name.localeCompare(q.name, 'es');
    return out.sort(k === 'name' ? (p, q) => byName(p, q) * dir : (p, q) => (p[k] - q[k]) * dir || byName(p, q));
  }
  /** Puerto Rico's totals: { su, only, both, with, without } (with / without: municipios with at least one place, and with none, for the measure). */
  function island(R, k) {
    const f = k === 'bh_su' ? 'only' : k === 'bh_both' ? 'both' : 'su';
    return { su: R.reduce((s, r) => s + r.su, 0), only: R.reduce((s, r) => s + r.only, 0), both: R.reduce((s, r) => s + r.both, 0),
             with: R.filter(r => r[f] > 0).length, without: R.filter(r => r[f] === 0).length };
  }
  const classOf = (v) => CLASSES.findIndex(([a, b]) => v >= a && v <= b);
  const cls = (i) => (i === 0 ? 'tp-0' : 'hd-c' + i);   // none is a neutral fill, not the first step of the ramp
  root.TreatmentPlaces = { rows, island, classOf, MEASURES, CLASSES };
  if (!doc || !$('#tpMap') || !HD) return;

  function start() {
    Promise.all([fetchJson('data/community_series.json'), fetchJson('data/municipios.geojson')]).then(([d, g]) => {
      D = d; PROJ = HD.projectGeo(g); controls(); render();
    }, (e) => { $('#tpMap').innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);

  function controls() {
    $('#tpControls').innerHTML = `<label>${esc_(tr('Places'))} <select id="tpMeasure">${MEASURES.map(([k, l]) => `<option value="${k}"${k === S.m ? ' selected' : ''}>${esc_(tr(l))}</option>`).join('')}</select></label>`;
    $('#tpMeasure').onchange = (e) => { S.m = e.target.value; render(); };
  }

  function render() {
    const R = rows(D), f = S.m === 'bh_su' ? 'only' : S.m === 'bh_both' ? 'both' : 'su', byId = new Map(R.map(r => [r.id, r])), I = island(R, S.m);
    const label = tr(MEASURES.find(m => m[0] === S.m)[1]);
    $('#tpMap').innerHTML = `<svg viewBox="0 0 ${PROJ.W} ${PROJ.H}" width="100%" role="img" aria-label="${esc_(tr('Map of the 78 municipios shaded by the number of places: {what}', { what: label.toLowerCase() }))}"><g>${PROJ.paths.map(p => {
      const r = byId.get(p.id) || { name: p.id, [f]: 0 }, v = r[f];
      return `<path d="${p.d}" class="${cls(classOf(v))}"><title>${esc_(v === 1 ? tr('{name}: 1 place', { name: r.name }) : tr('{name}: {n} places', { name: r.name, n: fmt(v) }))}</title></path>`;
    }).join('')}</g></svg>`;
    HD.tapTip($('#tpMap'));
    $('#tpLegend').innerHTML = `<span>${esc_(tr('Places'))}:</span>` + CLASSES.map(([, , l], i) => `<span><i class="${cls(i)}"></i>${esc_(tr(l))}</span>`).join('');
    const top = R.slice().sort((p, q) => q[f] - p[f] || p.name.localeCompare(q.name, 'es')).filter(r => r[f] > 0).slice(0, 3);
    let txt = tr('{n} places, in {k} of the 78 municipios; {z} municipios have none.', { n: fmt(I[f]), k: I.with, z: I.without });
    if (top.length) txt += ' ' + tr('The most are in {list}.', { list: top.map(r => `${r.name} (${fmt(r[f])})`).join(', ') });
    $('#tpRead').textContent = label + ': ' + txt;
    table();
  }

  function table() {
    const th = (c, l, num) => { const on = S.sort[0] === c; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${S.sort[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${c}">${esc_(l)}${on ? (S.sort[1] > 0 ? ' ▲' : ' ▼') : ''}</button></th>`; };
    const R = rows(D, S.sort), I = island(R, 'su');
    const row = (nm, r, pr) => `<tr${pr ? ' class="hd-pr"' : ''}><th scope="row">${esc_(nm)}</th><td class="num">${fmt(r.su)}</td><td class="num">${fmt(r.only)}</td><td class="num">${fmt(r.both)}</td></tr>`;
    $('#tpTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Places that offer substance use treatment: select a heading to sort'))}</caption>
      <thead><tr>${th('name', tr('Municipio'))}${th('su', tr('All'), 1)}${th('only', tr('Substance use only'), 1)}${th('both', tr('Also mental health'), 1)}</tr></thead>
      <tbody>${row(tr('Puerto Rico'), I, 1)}${R.map(r => row(r.name, r)).join('')}</tbody></table>`;
    $('#tpTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const c = b.dataset.k; S.sort = [c, S.sort[0] === c ? -S.sort[1] : (c === 'name' ? 1 : -1)]; table(); }; });
  }
})(typeof window !== 'undefined' ? window : globalThis);
