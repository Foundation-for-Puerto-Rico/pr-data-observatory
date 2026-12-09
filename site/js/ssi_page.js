/* Section 3 of the page SSI and Puerto Rico (ssi.html; HANDOFF decision 128; docs/ssi.md): the Social Security actuary's estimate of what SSI would pay in
   Puerto Rico, split by the Observatory among the 78 municipios by the people below poverty whom SSI could cover (ACS C18130). Reads data/ssi_gap.json
   (ssi_gap.py) and data/municipios.geojson, and shows a map, a sentence and a sortable table. Uses the map helpers of js/health_deaths.js. It changes no
   figure: every amount is the file's. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc && doc.querySelector(s), HD = root.HealthDeaths;
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d) => v == null ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 });
  const usd = (v) => '$' + fmt(v);
  const mil = (v) => tr('{v} million', { v: '$' + fmt(v / 1e6, 1) });
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])));
  // [key, name of the measure]: the map shows one of them
  const MEASURES = [['per_res', 'SSI amount per resident, {y}'], ['usd', 'SSI amount, {y}'], ['kids', 'Children under 18 with a disability, below poverty']];
  let D, PROJ, S = { m: 'per_res', sort: ['usd', -1] };

  /** The Observatory's mark (measures.less_reliable_values): less reliable when the 90% margin of error is more than 30% of the estimate, or the estimate is 0. */
  const reliability = (lr) => lr == null ? 'no margin published' : lr ? 'less reliable' : 'reliable';
  /** The rows of the file as objects, in the order asked; ties by name. */
  function rows(d, sort) {
    const out = d.rows.map(r => Object.fromEntries(d.columns.map((c, i) => [c, r[i]])));
    const [k, dir] = sort || ['usd', -1], byName = (p, q) => p.name.localeCompare(q.name, 'es');
    return out.sort(k === 'name' ? (p, q) => byName(p, q) * dir : (p, q) => ((p[k] ?? -Infinity) - (q[k] ?? -Infinity)) * dir || byName(p, q));
  }
  root.SSIPage = { rows, reliability, MEASURES };
  if (!doc || !$('#ssiMap') || !HD) return;

  function start() {
    Promise.all([fetchJson('data/ssi_gap.json'), fetchJson('data/municipios.geojson')]).then(([d, g]) => {
      D = d; PROJ = HD.projectGeo(g); controls(); render();
    }, (e) => { $('#ssiMap').innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);

  const label = (m) => tr(MEASURES.find(x => x[0] === m)[1], { y: D.year });
  function controls() {
    $('#ssiControls').innerHTML = `<label>${esc_(tr('Show'))} <select id="ssiMeasure">${MEASURES.map(([k]) => `<option value="${k}"${k === S.m ? ' selected' : ''}>${esc_(label(k))}</option>`).join('')}</select></label>`;
    $('#ssiMeasure').onchange = (e) => { S.m = e.target.value; render(); };
  }

  /** Five classes of about the same size; the money classes are cut at whole dollars (per resident) or at $0.1 million. */
  function cuts(R, m) {
    const k = m === 'usd' ? 1e5 : 1;
    return HD.quintiles(R.map(r => r[m] / k)).map(c => Math.round(c) * k);
  }
  const show = (m, v) => (m === 'per_res' ? usd(v) : m === 'usd' ? mil(v) : fmt(v));

  function render() {
    const R = rows(D), m = S.m, byId = new Map(R.map(r => [r.id, r])), C = cuts(R, m);
    $('#ssiMap').innerHTML = `<svg viewBox="0 0 ${PROJ.W} ${PROJ.H}" width="100%" role="img" aria-label="${esc_(tr('Map of the 78 municipios shaded by {what}', { what: label(m).toLowerCase() }))}"><g>${PROJ.paths.map(p => {
      const r = byId.get(p.id);
      if (!r) return `<path d="${p.d}"></path>`;
      const tip = m === 'per_res' ? tr('{name}: {v} per resident ({m})', { name: r.name, v: usd(r.per_res), m: mil(r.usd) })
        : m === 'usd' ? tr('{name}: {m}', { name: r.name, m: mil(r.usd) })
        : tr('{name}: {v} children (margin ±{e}; {rel})', { name: r.name, v: fmt(r.kids), e: fmt(r.kids_moe), rel: tr(reliability(r.kids_lr)) });
      return `<path d="${p.d}" class="hd-c${HD.classOf(r[m], C)}"><title>${esc_(tip)}</title></path>`;
    }).join('')}</g>${m === 'kids' ? `<defs><pattern id="ssiH" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" class="ssi-hl"/></pattern></defs><g class="ssi-hatch" aria-hidden="true">${PROJ.paths.filter(p => (byId.get(p.id) || {}).kids_lr).map(p => `<path d="${p.d}"></path>`).join('')}</g>` : ''}</svg>`;
    HD.tapTip($('#ssiMap'));
    const bands = [tr('under {a}', { a: show(m, C[0]) })].concat(C.slice(0, -1).map((c, i) => tr('{a} to {b}', { a: show(m, c), b: show(m, C[i + 1]) })), [tr('{a} or more', { a: show(m, C[C.length - 1]) })]);
    $('#ssiLegend').innerHTML = `<span>${esc_(label(m))}:</span>` + bands.map((l, i) => `<span><i class="hd-c${i}"></i>${esc_(l)}</span>`).join('') +
      (m === 'kids' ? `<span><i class="ssi-hatch-k"></i>${esc_(tr('Hatched: less reliable'))}</span>` : '');
    const I = D.island;
    let txt;
    if (m === 'per_res') {
      const s = R.slice().sort((p, q) => p.per_res - q.per_res), lo = s[0], hi = s[s.length - 1];
      txt = tr('Split by the Observatory: {m} per resident in Puerto Rico as a whole; among the municipios, from {lo} ({lon}) to {hi} ({hin}).', { m: usd(I.per_res), lo: usd(lo.per_res), lon: lo.name, hi: usd(hi.per_res), hin: hi.name });
    } else if (m === 'usd') {
      txt = tr('Split by the Observatory: the largest amounts are in {list}.', { list: R.slice(0, 3).map(r => `${r.name} (${mil(r.usd)})`).join(', ') });
    } else {
      txt = tr('{n} children under 18 with a disability live below poverty in Puerto Rico (margin ±{e}). In {k} of the 78 municipios the estimate is less reliable: its margin of error is more than 30% of the estimate.', { n: fmt(I.kids[0]), e: fmt(I.kids[1]), k: R.filter(r => r.kids_lr).length });
    }
    $('#ssiRead').textContent = txt;
    table();
  }

  function table() {
    const y = D.year, L = D.letter;
    const th = (c, l, num) => { const on = S.sort[0] === c; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${S.sort[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${c}">${esc_(l)}${on ? (S.sort[1] > 0 ? ' ▲' : ' ▼') : ''}</button></th>`; };
    const R = rows(D, S.sort), I = D.island, m1 = (v) => fmt(v / 1e6, 1);
    const row = (nm, r, pr) => `<tr${pr ? ' class="hd-pr"' : ''}><th scope="row">${esc_(nm)}</th><td class="num">${m1(r.usd)}</td><td class="num">${usd(r.per_res)}</td><td class="num">${m1(r.usd10)}</td><td class="num">${m1(r.usd_b)}</td>` +
      `<td class="num">${fmt(r.kids)}</td><td class="num">±${fmt(r.kids_moe)}</td><td>${esc_(tr(reliability(r.kids_lr)))}</td></tr>`;
    const pr = { usd: I.usd, per_res: I.per_res, usd10: I.usd10, usd_b: I.usd, kids: I.kids[0], kids_moe: I.kids[1], kids_lr: I.kids_lr };
    $('#ssiTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('The estimate of the actuary split by municipio: select a heading to sort'))}</caption>
      <thead><tr>${th('name', tr('Municipio'))}${th('usd', tr('{y}, millions', { y }), 1)}${th('per_res', tr('Per resident, {y}', { y }), 1)}${th('usd10', tr('{a} to {b}, millions', { a: L.years[0], b: L.years[L.years.length - 1] }), 1)}` +
      `${th('usd_b', tr('{y}, second reading, millions', { y }), 1)}${th('kids', tr('Children with a disability below poverty'), 1)}<th scope="col" class="num">${esc_(tr('Margin'))}</th><th scope="col">${esc_(tr('Reliability'))}</th></tr></thead>
      <tbody>${row(tr('Puerto Rico'), pr, 1)}${R.map(r => row(r.name, r)).join('')}</tbody></table>`;
    $('#ssiTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const c = b.dataset.k; S.sort = [c, S.sort[0] === c ? -S.sort[1] : (c === 'name' ? 1 : -1)]; table(); }; });
  }
})(typeof window !== 'undefined' ? window : globalThis);
