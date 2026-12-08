/* Substance use page of the Knowledge Area (substance-use.html; HANDOFF decision 125, step 1; docs/substance-use.md).
   Reads data/substance_use.json (substance_use.py: CDC VSRR provisional overdose death counts, BRFSS, CDC Chronic Disease Indicators) and draws
     1 drug overdose deaths in the 12 months to each month, as counts or per 100,000 residents beside the United States,
     2 the drugs named on those deaths,
     3 the share of adults who drink, binge drink, drink heavily, vape and smoke, beside the median state,
     4 the share of high school students who drink, binge drink, vape and use tobacco, beside the United States.
   Section 5, the deaths by municipio from the death records, is js/substance_deaths.js, and section 6, opioid prescribing in Medicare Part D,
   is js/opioid_prescribing.js, and section 7's is js/treatment_places.js; they load after the page. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const fmt = (v, d = 0) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const pct = (v, d = 1) => v == null || !isFinite(v) ? '—' : fmt(v, d) + '%';
  const monthName = (ym) => new Date(+ym.slice(0, 4), +ym.slice(5) - 1, 15).toLocaleDateString(loc(), { month: 'long', year: 'numeric' });
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])));
  const DRUG = [['synthetic', 'Fentanyl and other synthetic opioids', 'su-syn'], ['cocaine', 'Cocaine', 'su-coc'], ['semisynthetic', 'Prescription-type opioids', 'su-rx'], ['heroin', 'Heroin', 'su-her']];
  const HABIT = { binge: ['Binge drinking', 'binge drinking in the last 30 days'], heavy: ['Heavy drinking', 'heavy drinking'], any_drink: ['At least one drink in the last 30 days', 'at least one drink in the last 30 days'],
    ecig: ['Uses e-cigarettes now', 'using e-cigarettes now'], smoking: ['Smokes cigarettes now', 'smoking cigarettes now'] };
  const YOUTH = { hs_alcohol: 'Drank alcohol', hs_binge: 'Binge drank', hs_vape: 'Vaped', hs_tobacco: 'Used any tobacco product' };

  /** CDC's estimate where it gives one, else the count reported so far. */
  const best = (pred, rep) => pred.map((p, k) => (p != null ? p : rep[k]));
  /** The index of the first value that is not null (-1 when none). */
  const firstIndex = (a) => a.findIndex(v => v != null);
  /** The index of the largest value (the first when tied). */
  const peakIndex = (a) => a.reduce((p, v, k) => (v != null && (p < 0 || v > a[p]) ? k : p), -1);
  /** A survey age group as words: '18-24' -> '18-24 years', '65+' -> '65 and over'. */
  const ageLabel = (g) => /^\d+\+$/.test(g) ? tr('65 and over').replace('65', g.slice(0, -1)) : /^\d+-\d+$/.test(g) ? tr('{a} years', { a: g }) : tr(g);
  /** A round top for an axis over the largest value: 1, 2 or 5 times a power of ten. */
  function niceTop(m) {
    if (!(m > 0)) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(m))), f = m / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
  }
  root.SubstanceUsePage = { best, firstIndex, peakIndex, ageLabel, niceTop };
  if (!doc || !$('#suTrend')) return;
  // Sections 5 and 6 load once the page is ready (routes.json "deferred"), in this order (both need health_deaths.js); raise a ?v= here when a file changes.
  root.addEventListener('load', () => ['health_deaths.js?v=3', 'substance_deaths.js?v=1', 'opioid_prescribing.js?v=1', 'treatment_places.js?v=1'].forEach((f) => { const s = doc.createElement('script'); s.src = 'js/' + f; s.async = false; doc.body.appendChild(s); }));

  let D, S = { view: 'n', habit: 'binge' };
  fetchJson('data/substance_use.json').then((d) => {
    D = d; renderNow(); renderTrend(); renderDrugs(); habitControls(); renderAdults(); renderHabit(); renderYouth();
    $('#suView').onchange = (e) => { S.view = e.target.value; renderTrend(); };
  }, (e) => { $('#suTrend').innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });

  /** A line chart: x labels (empty strings are not drawn), series [{cls, values, name}], values formatted by f. */
  function lineChart(el, title, labels, series, f, aria) {
    const W = 720, H = 300, L = 54, Rm = 14, Tp = 14, B = 30, all = series.flatMap(s => s.values).filter(v => v != null);
    const hi = niceTop(Math.max(1, ...all) * 1.02), x = (k) => L + (W - L - Rm) * k / Math.max(1, labels.length - 1), y = (v) => Tp + (H - Tp - B) * (1 - v / hi);
    const ticks = []; for (let i = 0; i <= 4; i++) ticks.push(hi * i / 4);
    const path = (vals) => { let d = '', pen = false; vals.forEach((v, k) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + x(k).toFixed(1) + ',' + y(v).toFixed(1); pen = true; }); return d; };
    const dots = (s) => s.values.map((v, k) => v == null || (s.values[k - 1] != null || s.values[k + 1] != null) ? '' : `<circle class="${s.cls}-dot" cx="${x(k).toFixed(1)}" cy="${y(v).toFixed(1)}" r="3"/>`).join('');
    el.innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(aria)}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${esc_(f(t))}</text>`).join('')}
      ${labels.map((l, k) => l ? `<text class="tick" x="${x(k)}" y="${H - 8}" text-anchor="middle">${esc_(l)}</text>` : '').join('')}
      ${series.map(s => `<path class="${s.cls}" d="${path(s.values)}"/>${dots(s)}`).join('')}</svg>
      <p class="hc-key">${series.map(s => `<span><i class="${s.cls}-k"></i>${esc_(s.name)}</span>`).join('')}</p>`;
  }
  const yearTicks = (months, step) => months.map((m, k) => (m.endsWith('-01') && +m.slice(0, 4) % step === 0 ? m.slice(0, 4) : ''));

  function renderNow() {
    const O = D.overdose, k = O.months.length - 1, all = best(O.drugs.all.predicted, O.drugs.all.reported), p = peakIndex(all);
    $('#suNow').textContent = tr("In the 12 months to {m}, {n} people died of a drug overdose in Puerto Rico, by CDC's estimate: {r} per 100,000 residents, against {u} in the United States. The highest 12-month count was {p}, in the 12 months to {pm}.",
      { m: monthName(O.months[k]), n: fmt(all[k]), r: fmt(O.rate.pr[k], 1), u: fmt(O.rate.us[k], 1), p: fmt(all[p]), pm: monthName(O.months[p]) });
  }

  function renderTrend() {
    const O = D.overdose, labels = yearTicks(O.months, 1), a = O.months[0], b = O.months[O.months.length - 1];
    if (S.view === 'r') {
      lineChart($('#suTrend'), tr('Overdose deaths per 100,000 residents in the 12 months to each month'), labels,
        [{ cls: 'su-pr', values: O.rate.pr, name: tr('Puerto Rico') }, { cls: 'su-us', values: O.rate.us, name: tr('United States') }], (v) => fmt(v, 0),
        tr('Drug overdose deaths, {a} to {b}', { a: monthName(a), b: monthName(b) }));
    } else {
      lineChart($('#suTrend'), tr('Overdose deaths in Puerto Rico in the 12 months to each month'), labels,
        [{ cls: 'su-pr', values: best(O.drugs.all.predicted, O.drugs.all.reported), name: tr("CDC's estimate") }, { cls: 'su-rep', values: O.drugs.all.reported, name: tr('Reported so far') }],
        (v) => fmt(v), tr('Drug overdose deaths, {a} to {b}', { a: monthName(a), b: monthName(b) }));
    }
    const all = best(O.drugs.all.predicted, O.drugs.all.reported), k0 = O.months.indexOf(O.months.find(m => m.endsWith('-12'))), p = peakIndex(all);
    let txt = tr('The 12-month count rose from {a} in the 12 months to {ma} to {b} in the 12 months to {mb}, more than {x} times as many.',
      { a: fmt(all[k0]), ma: monthName(O.months[k0]), b: fmt(all[p]), mb: monthName(O.months[p]), x: Math.floor(all[p] / all[k0]) });
    if (O.incomplete.length) txt += ' ' + tr('CDC marks the months of {y} as undercounted, because their records are not complete yet.', { y: [...new Set(O.incomplete.map(m => m.slice(0, 4)))].join(', ') });
    $('#suRead').textContent = txt;
    const rows = O.months.map((m, k) => [m, k]).filter(([m], j, arr) => m.endsWith('-12') || j === arr.length - 1).reverse();
    $('#suYears').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc_(tr('Overdose deaths by year'))}</caption><thead><tr><th scope="col">${esc_(tr('12 months to'))}</th><th scope="col" class="num">${esc_(tr('Reported'))}</th><th scope="col" class="num">${esc_(tr("CDC's estimate"))}</th><th scope="col" class="num">${esc_(tr('Per 100,000, Puerto Rico'))}</th><th scope="col" class="num">${esc_(tr('Per 100,000, United States'))}</th></tr></thead><tbody>${
      rows.map(([m, k]) => `<tr><th scope="row">${esc_(monthName(m))}</th><td class="num">${fmt(O.drugs.all.reported[k])}</td><td class="num">${fmt(all[k])}</td><td class="num">${fmt(O.rate.pr[k], 1)}</td><td class="num">${fmt(O.rate.us[k], 1)}</td></tr>`).join('')}</tbody></table>`;
  }

  function renderDrugs() {
    const O = D.overdose, k0 = firstIndex(O.drugs.synthetic.reported), months = O.months.slice(k0), cut = (a) => a.slice(k0);
    const series = [{ cls: 'su-all', values: cut(O.drugs.all.reported), name: tr('All overdose deaths') }]
      .concat(DRUG.filter(([key]) => O.drugs[key]).map(([key, name, cls]) => ({ cls, values: cut(O.drugs[key].reported), name: tr(name) })));
    lineChart($('#suDrugs'), tr('Overdose deaths by drug named, in the 12 months to each month'), yearTicks(months, 1), series, (v) => fmt(v),
      tr('Overdose deaths by drug, {a} to {b}', { a: monthName(months[0]), b: monthName(months[months.length - 1]) }));
    const k = O.months.length - 1, t = O.drugs.all.reported[k], s = O.drugs.synthetic.reported[k], c = O.drugs.cocaine.reported[k];
    $('#suDrugsRead').textContent = tr('In the 12 months to {m}, fentanyl and other synthetic opioids were named in {a} of the {t} overdose deaths ({p}), and cocaine in {c} ({q}).',
      { m: monthName(O.months[k]), a: fmt(s), t: fmt(t), p: pct(100 * s / t, 0), c: fmt(c), q: pct(100 * c / t, 0) });
    const rows = O.months.map((m, j) => [m, j]).filter(([m, j], i, arr) => j >= k0 && (m.endsWith('-12') || i === arr.length - 1)).reverse();
    const cols = [['all', 'All overdose deaths']].concat(DRUG.filter(([key]) => O.drugs[key])).concat(O.drugs.opioids ? [['opioids', 'Any opioid']] : []);
    $('#suDrugsTable').innerHTML = `<table class="pm-table hc-table su-drugtable"><caption class="sr-only">${esc_(tr('Overdose deaths by drug, 12 months to each date'))}</caption><thead><tr><th scope="col">${esc_(tr('12 months to'))}</th>${
      cols.map(([, name]) => `<th scope="col" class="num">${esc_(tr(name))}</th>`).join('')}</tr></thead><tbody>${
      rows.map(([m, j]) => `<tr><th scope="row">${esc_(monthName(m))}</th>${cols.map(([key]) => `<td class="num">${O.drugs[key].reported[j] == null ? `<span title="${esc_(tr('Fewer than 10 deaths, or not published by CDC'))}">—</span>` : fmt(O.drugs[key].reported[j])}</td>`).join('')}</tr>`).join('')}</tbody></table>
      <p class="pm-small">— ${esc_(tr('Fewer than 10 deaths, or not published by CDC'))}</p>`;
  }

  const habitOf = (key) => D.adults.indicators.find(i => i.key === key);
  function habitControls() {
    $('#suHabit').innerHTML = D.adults.indicators.map(i => `<option value="${i.key}">${esc_(tr(HABIT[i.key][0]))}</option>`).join('');
    $('#suHabit').value = S.habit;
    $('#suHabit').onchange = (e) => { S.habit = e.target.value; renderHabit(); };
  }
  function renderAdults() {
    const Y = D.adults.years;
    $('#suAdults').innerHTML = `<table class="pm-table hc-table"><caption class="sr-only">${esc_(tr('Adults who drink, vape and smoke: Puerto Rico and the median state'))}</caption><thead><tr><th scope="col">${esc_(tr('Habit'))}</th><th scope="col" class="num">${esc_(tr('Puerto Rico, {y}', { y: '' }).replace(/,\s*$/, ''))}</th><th scope="col" class="num">${esc_(tr('Median of the 50 states and DC'))}</th></tr></thead><tbody>${
      D.adults.indicators.map(i => { const k = Y.indexOf(i.last); return `<tr><th scope="row">${esc_(tr(HABIT[i.key][0]))} <small>${i.last}</small></th><td class="num"><b>${pct(i.pr[k])}</b><small>${esc_(tr('95% interval {a} to {b}', { a: pct(i.lo[k]), b: pct(i.hi[k]) }))}</small></td><td class="num">${pct(i.us[k])}</td></tr>`; }).join('')}</tbody></table>`;
  }
  function renderHabit() {
    const i = habitOf(S.habit), Y = D.adults.years, k = Y.indexOf(i.last), what = tr(HABIT[i.key][0]);
    lineChart($('#suAdultTrend'), tr('{what}: share of adults by year', { what }), Y.map((y, j) => (j % 2 === (Y.length - 1) % 2 ? String(y) : '')),
      [{ cls: 'su-pr', values: i.pr, name: tr('Puerto Rico') }, { cls: 'su-us', values: i.us, name: tr('Median of the 50 states and DC') }], (v) => fmt(v, 0) + '%',
      tr('Share of adults, {a} to {b}', { a: Y[0], b: Y[Y.length - 1] }));
    $('#suAdultRead').textContent = tr('In {y}, {v} of adults in Puerto Rico reported {what_l}, against {u} in the median state.', { y: i.last, v: pct(i.pr[k]), what_l: tr(HABIT[i.key][1]), u: pct(i.us[k]) });
    const part = (name, rows, label) => rows.length ? `<tr class="hc-grp"><th scope="rowgroup" colspan="3">${esc_(tr(name))}</th></tr>` + rows.map(([g, v, lo, hi, n]) =>
      `<tr><th scope="row">${esc_(label(g))}</th><td class="num">${v == null ? `<span title="${esc_(tr('Too few respondents to publish'))}">—</span>` : `<b>${pct(v)}</b><small>${esc_(tr('95% interval {a} to {b}', { a: pct(lo), b: pct(hi) }))}</small>`}</td><td class="num">${fmt(n)}</td></tr>`).join('') : '';
    $('#suAdultBy').innerHTML = `<table class="pm-table hc-table"><caption class="sr-only">${esc_(tr('{what}, {y}: by sex and age', { what, y: i.by_year }))}</caption><thead><tr><th scope="col">${esc_(tr('{what}, {y}: by sex and age', { what, y: i.by_year }))}</th><th scope="col" class="num">${esc_(tr('Share'))}</th><th scope="col" class="num">${esc_(tr('Respondents'))}</th></tr></thead><tbody>${
      part('Sex', i.by.sex || [], (g) => tr(g)) + part('Age', i.by.age || [], ageLabel)}</tbody></table>`;
  }

  function renderYouth() {
    const Y = D.youth.years, last = Y[Y.length - 1], k = Y.length - 1;
    const get = (key) => D.youth.indicators.find(i => i.key === key);
    $('#suYouth').innerHTML = `<table class="pm-table hc-table su-youth"><caption>${esc_(tr('High school students, in the last 30 days'))}</caption><thead><tr><th scope="col">${esc_(tr('Habit'))}</th>${
      Y.map(y => `<th scope="col" class="num">${esc_(tr('Puerto Rico, {y}', { y }))}</th>`).join('')}<th scope="col" class="num">${esc_(tr('United States, {y}', { y: last }))}</th><th scope="col" class="num">${esc_(tr('Girls, {y}', { y: last }))}</th><th scope="col" class="num">${esc_(tr('Boys, {y}', { y: last }))}</th></tr></thead><tbody>${
      D.youth.indicators.map(i => { const sx = (s) => (i.sex.find(r => r[0] === s) || [])[1]; return `<tr><th scope="row">${esc_(tr(YOUTH[i.key]))}</th>${
        i.pr.map((v, j) => `<td class="num">${j === k ? `<b>${pct(v)}</b><small>${esc_(tr('95% interval {a} to {b}', { a: pct(i.lo[j]), b: pct(i.hi[j]) }))}</small>` : pct(v)}</td>`).join('')}<td class="num">${pct(i.us[k])}</td><td class="num">${pct(sx('Female'))}</td><td class="num">${pct(sx('Male'))}</td></tr>`; }).join('')}</tbody></table>`;
    const al = get('hs_alcohol'), va = get('hs_vape');
    $('#suYouthRead').textContent = tr("In {y}, {a} of Puerto Rico's high school students drank alcohol in the last 30 days and {b} vaped, against {c} and {d} in the United States.",
      { y: last, a: pct(al.pr[k]), b: pct(va.pr[k]), c: pct(al.us[k]), d: pct(va.us[k]) });
  }
})(typeof window !== 'undefined' ? window : globalThis);
