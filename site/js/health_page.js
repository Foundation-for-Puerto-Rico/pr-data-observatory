/* Health conditions page of the Knowledge Area (health-conditions.html; HANDOFF decision 114, step 1; docs/health-conditions.md).
   Reads data/health_conditions.json (health_conditions.py: CDC's BRFSS, Puerto Rico and the median US state) and draws
     1 every condition side by side for its latest year, as surveyed or age-adjusted,
     2 one condition: out of every 100 adults in its latest year (js/core/units.js), and over time with the survey's 95% interval,
     3 the same condition by sex, age, income and education.
   Puerto Rico as a whole only: the survey's public data has no municipio. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 1) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const sgn = (v) => v == null || !isFinite(v) ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '±') + fmt(Math.abs(v));
  const NAME = {
    hypertension: 'High blood pressure', cholesterol: 'High cholesterol', diabetes: 'Diabetes', arthritis: 'Arthritis', depression: 'Depression',
    asthma: 'Asthma (current)', copd: 'COPD (chronic lung disease)', chd: 'Coronary heart disease or angina', heart_attack: 'Heart attack (ever)',
    stroke: 'Stroke (ever)', kidney: 'Kidney disease', fair_poor: 'Fair or poor health (self-rated)', obesity: 'Obesity',
    no_exercise: 'No exercise in the past month', smoking: 'Smokes now',
  };
  const WHAT = {
    hypertension: 'Adults who say a health professional has told them they have high blood pressure. Asked in odd years only.',
    cholesterol: 'Adults who have had their cholesterol checked and were told it was high. Asked in odd years only.',
    diabetes: 'Adults who say a doctor has told them they have diabetes. Diabetes only during pregnancy and prediabetes are not counted.',
    arthritis: 'Adults who say a health professional has told them they have some form of arthritis, rheumatoid arthritis, gout, lupus or fibromyalgia.',
    depression: 'Adults who say a health professional has ever told them they have a form of depression.',
    asthma: 'Adults who were told they have asthma and say they still have it.',
    copd: 'Adults who say a health professional has told them they have COPD (chronic obstructive pulmonary disease), emphysema or chronic bronchitis.',
    chd: 'Adults who say a health professional has told them they had angina or coronary heart disease.',
    heart_attack: 'Adults who say a health professional has told them they had a heart attack.',
    stroke: 'Adults who say a health professional has told them they had a stroke.',
    kidney: 'Adults who say a health professional has told them they have kidney disease, not counting kidney stones, bladder infection or incontinence.',
    fair_poor: 'Adults who rate their own general health as fair or poor, the two lowest of five answers.',
    obesity: 'Adults whose body mass index, from the height and weight they report, is 30 or more.',
    no_exercise: 'Adults who say they did no physical activity or exercise outside their job in the past month.',
    smoking: 'Adults who have smoked at least 100 cigarettes in their life and smoke now, every day or some days.',
  };
  const KINDS = [['condition', 'Chronic conditions'], ['status', 'General health'], ['risk', 'Risk factors']];
  const GROUPS = [['sex', 'By sex'], ['age', 'By age'], ['income', 'By household income a year'], ['education', 'By education']];
  const LABEL = { 'Less than H.S.': 'Less than high school', 'H.S. or G.E.D.': 'High school or equivalent', 'Some post-H.S.': 'Some college or technical school', 'College graduate': 'College graduate', Female: 'Women', Male: 'Men', '65+': '65 or older', 'Less than $15,000': 'Less than $15,000' };
  let D, S = { key: 'diabetes', basis: 'crude' };

  /** The latest year of an indicator and its values there: Puerto Rico, its interval (as surveyed only) and the median US state. */
  function latest(d, ind, basis) {
    const k = d.years.indexOf(ind.last), adj = basis === 'adj';
    return { year: ind.last, pr: adj ? ind.pr_adj[k] : ind.pr[k], lo: adj ? null : ind.lo[k], hi: adj ? null : ind.hi[k], us: adj ? ind.us_adj[k] : ind.us[k], n: ind.n[k] };
  }
  /** Puerto Rico minus the median state, in percentage points (null when either is missing). */
  const gap = (x) => x.pr == null || x.us == null ? null : Math.round((x.pr - x.us) * 10) / 10;
  /** The top of a chart's axis: the next multiple of 5 (10 above 30) over the largest value. */
  function axisMax(values) {
    const m = Math.max(1, ...values.filter(v => v != null && isFinite(v))), step = m > 30 ? 10 : 5;
    return Math.ceil(m * 1.05 / step) * step;
  }
  /** The axis's marks, on round numbers from 0 to the top: every 1 up to 5, every 2 up to 10, every 5 up to 35, every 10 above. */
  function axisTicks(top) {
    const step = top <= 5 ? 1 : top <= 10 ? 2 : top <= 35 ? 5 : 10, out = [];
    for (let v = 0; v <= top + 1e-9; v += step) out.push(v);
    return out;
  }
  root.HealthPage = { latest, gap, axisMax, axisTicks, NAME, WHAT };
  if (!doc || !$('#hcAll')) return;
  // Sections 4 to 6 load once the page is ready (routes.json "deferred"; made room for decision 124, step 1). Each starts on its own,
  // in this order (health_causes.js needs health_deaths.js); raise a ?v= here when its file changes.
  root.addEventListener('load', () => ['health_deaths.js?v=3', 'health_causes.js?v=2', 'health_cancer.js?v=2'].forEach((f) => { const s = doc.createElement('script'); s.src = 'js/' + f; s.async = false; doc.body.appendChild(s); }));

  fetchJson('data/health_conditions.json').then((d) => { D = d; controls(); render(); }, (e) => {
    $('#hcAll').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`;
  });
  const ind = () => D.indicators.find(i => i.key === S.key);
  const range = (lo, hi) => lo == null || hi == null ? '' : T('{a} to {b}', { a: fmt(lo), b: fmt(hi) });

  function controls() {
    const m = /^#c=([a-z_]+)$/.exec(root.location.hash);
    if (m && NAME[m[1]]) S.key = m[1];
    $('#hcSel').innerHTML = KINDS.map(([k, l]) => `<optgroup label="${esc(T(l))}">${D.indicators.filter(i => i.kind === k).map(i => `<option value="${i.key}">${esc(T(NAME[i.key]))}</option>`).join('')}</optgroup>`).join('');
    $('#hcSel').value = S.key;
    $('#hcSel').onchange = (e) => select(e.target.value, false);
    $('#hcBasis').onchange = (e) => { S.basis = e.target.value; render(); };
    root.addEventListener('hashchange', () => { const h = /^#c=([a-z_]+)$/.exec(root.location.hash); if (h && NAME[h[1]] && h[1] !== S.key) { S.key = h[1]; $('#hcSel').value = S.key; render(); } });   // a link to another condition of this page
  }
  function select(key, scroll) {
    S.key = key; $('#hcSel').value = key; root.history.replaceState(null, '', '#c=' + key); render();
    if (scroll) $('#trend').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function render() { renderNow(); renderAll(); renderUnits(); renderTrend(); renderWho(); }

  /** The chosen condition as surveyed, out of 100 adults: Puerto Rico and the median US state (js/core/units.js; decision 124, step 1). */
  function renderUnits() {
    const U = root.Core && root.Core.units, i = ind(), x = latest(D, i, 'crude'), name = T(NAME[i.key]);
    if (!U || x.pr == null) { $('#hcUnits').innerHTML = ''; return; }
    const one = (v, cls, who) => { const [n] = U.count([v]); return `<figure class="hc-u ${cls}"><figcaption><span>${esc(who)}</span><b>${n}</b> ${esc(T('of 100'))}</figcaption>${U.svg([n], 'person', T('{who}: {n} of every 100 adults', { who, n }))}</figure>`; };
    const d = gap(x), p = { y: x.year, v: fmt(x.pr), u: fmt(x.us), p: fmt(Math.abs(d)) };
    $('#hcUnits').innerHTML = `<h3 class="hc-h3">${esc(T('{name}, {y}: out of every 100 adults', { name, y: x.year }))}</h3>
      <div class="hc-two">${one(x.pr, 'pr', T('Puerto Rico'))}${x.us == null ? '' : one(x.us, 'us', T('Median US state'))}</div>
      <p class="hc-key"><span><i class="hc-k-f"></i>${esc(name)}</span><span>${esc(T('Each figure stands for 1 in 100 adults (rounded to whole numbers).'))}</span></p>
      <p class="pm-p">${esc(T(d == null ? 'As surveyed in {y}: {v} of every 100 adults in Puerto Rico.' : d > 0 ? 'As surveyed in {y}: {v} of every 100 adults in Puerto Rico and {u} in the median US state. A difference of {p} percentage points: {p} more adults of every 100 in Puerto Rico.'
        : d < 0 ? 'As surveyed in {y}: {v} of every 100 adults in Puerto Rico and {u} in the median US state. A difference of {p} percentage points: {p} fewer adults of every 100 in Puerto Rico.' : 'As surveyed in {y}: {v} of every 100 adults in Puerto Rico and {u} in the median US state, the same share.', p))}</p>`;
  }

  function renderNow() {
    const one = (k) => latest(D, D.indicators.find(i => i.key === k), 'crude'), a = one('hypertension'), b = one('diabetes'), c = one('fair_poor');
    $('#hcNow').textContent = T('In {y}, {a}% of adults in Puerto Rico said they have high blood pressure and {b}% diabetes. {c}% rate their own health as fair or poor; in the median US state, {d}% do.',
      { y: b.year, a: fmt(a.pr), b: fmt(b.pr), c: fmt(c.pr), d: fmt(c.us) });
  }

  function renderAll() {
    const adj = S.basis === 'adj', rows = D.indicators.map(i => ({ i, x: latest(D, i, S.basis) })), top = axisMax(rows.flatMap(r => [r.x.pr, r.x.hi, r.x.us]));
    const w = (v) => (Math.max(0, Math.min(v, top)) / top * 100).toFixed(1);
    const bar = (x) => x.pr == null ? '' : `<span class="hc-bar" aria-hidden="true"><i style="width:${w(x.pr)}%"></i>${x.lo != null ? `<em style="left:${w(x.lo)}%;width:${(w(x.hi) - w(x.lo)).toFixed(1)}%"></em>` : ''}${x.us != null ? `<b style="left:${w(x.us)}%"></b>` : ''}</span>`;
    const body = KINDS.map(([k, l]) => `<tr class="hc-kind"><th scope="rowgroup" colspan="6">${esc(T(l))}</th></tr>` + rows.filter(r => r.i.kind === k).sort((p, q) => (q.x.pr ?? -1) - (p.x.pr ?? -1)).map(({ i, x }) =>
      `<tr class="${i.key === S.key ? 'sel' : ''}"><th scope="row"><button type="button" class="hc-pick" data-k="${i.key}">${esc(T(NAME[i.key]))}</button></th>
        <td class="num"><b>${fmt(x.pr)}%</b>${x.lo != null ? `<small>${esc(range(x.lo, x.hi))}</small>` : ''}</td><td class="hc-barcell">${bar(x)}</td>
        <td class="num">${x.us == null ? '—' : fmt(x.us) + '%'}</td><td class="num">${sgn(gap(x))}</td><td class="num">${x.year}</td></tr>`).join('')).join('');
    $('#hcAll').innerHTML = `<table class="pm-table hc-table"><caption class="sr-only">${esc(T('Share of adults with each condition, Puerto Rico and the median US state, latest year'))}</caption>
      <thead><tr><th scope="col">${esc(T('Condition or risk factor'))}</th><th scope="col" class="num">${esc(adj ? T('Puerto Rico, age-adjusted') : T('Puerto Rico (and its range)'))}</th><th scope="col" class="hc-barcell"><span class="sr-only">${esc(T('Chart'))}</span></th>
      <th scope="col" class="num">${esc(T('Median US state'))}</th><th scope="col" class="num">${esc(T('Difference (points)'))}</th><th scope="col" class="num">${esc(T('Year'))}</th></tr></thead><tbody>${body}</tbody></table>`;
    $('#hcAll').querySelectorAll('button[data-k]').forEach(b => b.onclick = () => select(b.dataset.k, true));
    $('#hcAllKey').innerHTML = `<span><i class="hc-k-pr"></i>${esc(T('Puerto Rico'))}</span>${adj ? '' : `<span><i class="hc-k-ci"></i>${esc(T('Range the true share is likely in (95% confidence interval)'))}</span>`}<span><i class="hc-k-us"></i>${esc(T('Median US state'))}</span>`;
  }

  function renderTrend() {
    const i = ind(), adj = S.basis === 'adj', pr = adj ? i.pr_adj : i.pr, us = adj ? i.us_adj : i.us, ys = D.years, name = T(NAME[i.key]);
    const W = 720, H = 300, L = 46, R = 14, Tp = 14, B = 30, top = axisMax([...pr, ...us, ...(adj ? [] : i.hi)]);
    const x = (k) => L + (W - L - R) * k / (ys.length - 1), y = (v) => Tp + (H - Tp - B) * (1 - v / top);
    const pts = (a) => a.map((v, k) => v == null ? null : [x(k), y(v), k]).filter(Boolean), line = (p) => p.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' ');
    const P = pts(pr), U = pts(us), ticks = axisTicks(top);
    const band = adj ? '' : (() => { const up = pts(i.hi), dn = pts(i.lo).reverse(); return up.length > 1 ? `<polygon class="hc-band" points="${line(up)} ${line(dn)}"/>` : ''; })();
    $('#hcTrend').innerHTML = `<h3 class="hc-h3">${esc(T('{name}: share of adults, {a} to {b}', { name, a: i.first, b: i.last }))}</h3>
      <svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('{name}: share of adults in Puerto Rico and in the median US state by year', { name }))}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${fmt(t, 0)}%</text>`).join('')}
      ${ys.map((yr, k) => k % 2 ? '' : `<text class="tick" x="${x(k)}" y="${H - 8}" text-anchor="middle">${yr}</text>`).join('')}
      ${band}<polyline class="hc-us" points="${line(U)}"/><polyline class="hc-pr" points="${line(P)}"/>
      ${U.map(q => `<circle class="hc-usdot" cx="${q[0]}" cy="${q[1]}" r="3"><title>${esc(T('Median US state, {y}: {v}%', { y: ys[q[2]], v: fmt(us[q[2]]) }))}</title></circle>`).join('')}
      ${P.map(q => `<circle class="hc-prdot" cx="${q[0]}" cy="${q[1]}" r="4"><title>${esc(T('Puerto Rico, {y}: {v}%', { y: ys[q[2]], v: fmt(pr[q[2]]) }) + (adj || i.lo[q[2]] == null ? '' : ' (' + range(i.lo[q[2]], i.hi[q[2]]) + ')'))}</title></circle>`).join('')}
      </svg>
      <p class="hc-key"><span><i class="hc-k-pr"></i>${esc(T('Puerto Rico'))}</span>${adj ? '' : `<span><i class="hc-k-ci"></i>${esc(T('Range the true share is likely in (95% confidence interval)'))}</span>`}<span><i class="hc-k-ul"></i>${esc(T('Median US state'))}</span></p>`;
    const k0 = ys.indexOf(i.first), k1 = ys.indexOf(i.last);
    $('#hcRead').textContent = T(WHAT[i.key]) + ' ' + (adj
      ? T('Age-adjusted, {y1}: Puerto Rico {v}%, the median US state {u}%. In {y0}, Puerto Rico had {v0}%.', { y1: i.last, v: fmt(pr[k1]), u: fmt(us[k1]), y0: i.first, v0: fmt(pr[k0]) })
      : T('In {y1}: {v}% of adults in Puerto Rico (likely between {lo}% and {hi}%), against {u}% in the median US state. In {y0}, Puerto Rico had {v0}%.', { y1: i.last, v: fmt(pr[k1]), lo: fmt(i.lo[k1]), hi: fmt(i.hi[k1]), u: fmt(us[k1]), y0: i.first, v0: fmt(pr[k0]) }));
    $('#hcTrendTable').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc(T('{name}: the figures of the chart', { name }))}</caption><thead><tr><th scope="col">${esc(T('Year'))}</th><th scope="col" class="num">${esc(T('Puerto Rico'))}</th><th scope="col" class="num">${esc(T('Range (95%)'))}</th><th scope="col" class="num">${esc(T('Puerto Rico, age-adjusted'))}</th><th scope="col" class="num">${esc(T('Median US state'))}</th><th scope="col" class="num">${esc(T('Median US state, age-adjusted'))}</th><th scope="col" class="num">${esc(T('People who gave this answer'))}</th></tr></thead><tbody>${
      ys.map((yr, k) => i.pr[k] == null ? '' : `<tr><th scope="row">${yr}</th><td class="num">${fmt(i.pr[k])}%</td><td class="num">${esc(range(i.lo[k], i.hi[k]))}</td><td class="num">${i.pr_adj[k] == null ? '—' : fmt(i.pr_adj[k]) + '%'}</td><td class="num">${i.us[k] == null ? '—' : fmt(i.us[k]) + '%'}</td><td class="num">${i.us_adj[k] == null ? '—' : fmt(i.us_adj[k]) + '%'}</td><td class="num">${i.n[k] == null ? '—' : fmt(i.n[k], 0)}</td></tr>`).join('')}</tbody></table>`;
  }

  function renderWho() {
    const i = ind(), name = T(NAME[i.key]), top = axisMax(GROUPS.flatMap(([g]) => i.by[g].flatMap(r => [r[1], r[3]])));
    const w = (v) => (Math.max(0, Math.min(v, top)) / top * 100).toFixed(1);
    $('#hcWhoTitle').textContent = T('{name}: share of adults in each group, {y}', { name, y: i.by_year });
    $('#hcWho').innerHTML = GROUPS.map(([g, l]) => `<div class="card hc-who"><table class="pm-table hc-table"><caption>${esc(T(l))}</caption><tbody>${i.by[g].map(([lab, v, lo, hi]) =>
      `<tr><th scope="row">${esc(T(LABEL[lab] || lab))}</th>${v == null ? `<td colspan="2" class="hc-few">${esc(T('Too few answers to report'))}</td>` :
        `<td class="num"><b>${fmt(v)}%</b><small>${esc(range(lo, hi))}</small></td><td class="hc-barcell"><span class="hc-bar" aria-hidden="true"><i style="width:${w(v)}%"></i>${lo == null ? '' : `<em style="left:${w(lo)}%;width:${(w(hi) - w(lo)).toFixed(1)}%"></em>`}</span></td>`}</tr>`).join('')}</tbody></table></div>`).join('');
  }
})(typeof window !== 'undefined' ? window : globalThis);
