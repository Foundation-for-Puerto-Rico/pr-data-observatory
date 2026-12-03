/* Section 6 of the Health conditions page (health-conditions.html; HANDOFF decision 114, step 4; docs/cancer-by-type.md): cancer by type in
   Puerto Rico. Reads data/cancer_types.json (cancer_types.py: the National Cancer Institute's State Cancer Profiles; new cases and deaths a
   year per 100,000, age-adjusted, five-year averages, Puerto Rico and the United States) after the page's first figures are drawn, and
   shows one table with a bar for each type. Puerto Rico as a whole only. It changes no figure. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 1) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const TREND = { rising: 'rising', falling: 'falling', stable: 'stable' };
  let D, S = { kind: 'incidence', sex: 'all' };

  /** The rows of the table for a measure ('incidence' or 'deaths') and a sex ('all', 'men', 'women'): all cancers first, then the types that have
      figures for that sex, by Puerto Rico's rate, highest first. A type of one sex only (prostate, breast) shows under 'all' with its own sex's figures. */
  function rows(d, kind, sex) {
    const out = [];
    for (const t of d.types) {
      const s = t.only ? (sex === 'all' || sex === t.only ? t.only : null) : sex;
      if (!s) continue;
      const c = t.by[s][kind], pr = c.pr || {}, us = c.us || {};
      out.push({ key: t.key, name: t.name, only: t.only, rate: pr.rate ?? null, lo: pr.lo ?? null, hi: pr.hi ?? null, count: pr.count ?? null, trend: pr.trend || null, us: us.rate ?? null });
    }
    return out.sort((p, q) => (q.key === 'all') - (p.key === 'all') || (q.rate ?? -1) - (p.rate ?? -1) || p.name.localeCompare(q.name));
  }
  /** The width of the bar's axis: over the largest rate of the types (all cancers has no bar), Puerto Rico or the United States. */
  const axis = (R) => Math.max(1, ...R.filter(r => r.key !== 'all').flatMap(r => [r.rate, r.us]).filter(v => v != null)) * 1.05;
  root.HealthCancer = { rows, axis };
  if (!doc || !$('#caTable')) return;

  function start() {
    fetchJson('data/cancer_types.json').then((d) => { D = d; controls(); render(); },
      (e) => { $('#caTable').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);
  const period = (k) => D.notes.periods[k].replace('-', '–');

  function controls() {
    const opt = (k, sel, lab) => `<option value="${k}"${k === sel ? ' selected' : ''}>${esc(lab)}</option>`;
    $('#caControls').innerHTML = `<label>${esc(T('Show'))} <select id="caKind">${opt('incidence', S.kind, T('New cases, {w}', { w: period('incidence') }))}${opt('deaths', S.kind, T('Deaths, {w}', { w: period('deaths') }))}</select></label>
      <label>${esc(T('Who'))} <select id="caSex">${opt('all', S.sex, T('Everyone'))}${opt('men', S.sex, T('Men'))}${opt('women', S.sex, T('Women'))}</select></label>`;
    $('#caKind').onchange = (e) => { S.kind = e.target.value; render(); };
    $('#caSex').onchange = (e) => { S.sex = e.target.value; render(); };
  }

  function render() {
    const R = rows(D, S.kind, S.sex), top = axis(R), inc = S.kind === 'incidence', all = R.find(r => r.key === 'all');
    const w = (v) => (Math.max(0, Math.min(v, top)) / top * 100).toFixed(1);
    const who = (r) => r.only && S.sex === 'all' ? ' ' + T(r.only === 'men' ? '(men)' : '(women)') : '';
    $('#caRead').textContent = T(inc ? 'In {w}, {n} new cases of cancer a year were found in Puerto Rico: {v} for every 100,000 residents, with the effect of age taken out. In the United States, {u}.'
      : 'In {w}, {n} residents of Puerto Rico a year died of cancer: {v} for every 100,000, with the effect of age taken out. In the United States, {u}.',
    { w: period(S.kind), n: fmt(all.count, 0), v: fmt(all.rate), u: fmt(all.us) });
    $('#caTable').innerHTML = `<table class="pm-table hc-table"><caption class="sr-only">${esc(T(inc ? 'New cases of cancer by type, Puerto Rico and the United States' : 'Deaths from cancer by type, Puerto Rico and the United States'))}</caption>
      <thead><tr><th scope="col">${esc(T('Type of cancer'))}</th><th scope="col" class="num">${esc(T('Puerto Rico, per 100,000 (and its range)'))}</th><th scope="col" class="hc-barcell"><span class="sr-only">${esc(T('Chart'))}</span></th>
      <th scope="col" class="num">${esc(T('United States'))}</th><th scope="col" class="num">${esc(T(inc ? 'Cases a year' : 'Deaths a year'))}</th><th scope="col">${esc(T('Recent trend'))}</th></tr></thead>
      <tbody>${R.map(r => `<tr${r.key === 'all' ? ' class="hd-pr"' : ''}><th scope="row">${esc(T(r.name.replace(' (women)', '')) + who(r))}</th>
        ${r.rate == null ? `<td colspan="2" class="hc-few">${esc(T('Too few to report'))}</td>` : `<td class="num"><b>${fmt(r.rate)}</b><small>${esc(T('{a} to {b}', { a: fmt(r.lo), b: fmt(r.hi) }))}</small></td>
        <td class="hc-barcell">${r.key === 'all' ? '' : `<span class="hc-bar" aria-hidden="true"><i style="width:${w(r.rate)}%"></i>${r.us == null ? '' : `<b style="left:${w(r.us)}%"></b>`}</span>`}</td>`}
        <td class="num">${fmt(r.us)}</td><td class="num">${fmt(r.count, 0)}</td><td>${r.trend && TREND[r.trend] ? esc(T(TREND[r.trend])) : '—'}</td></tr>`).join('')}</tbody></table>`;
    $('#caKey').innerHTML = `<span><i class="hc-k-pr"></i>${esc(T('Puerto Rico'))}</span><span><i class="hc-k-us"></i>${esc(T('United States'))}</span>`;
  }
})(typeof window !== 'undefined' ? window : globalThis);
