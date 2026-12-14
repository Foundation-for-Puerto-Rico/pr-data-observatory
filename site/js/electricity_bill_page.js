/* What we pay for electricity, a page of the Knowledge Area (electricity-bill.html; docs/electricity-bill.md).
   Reads data/electricity_bill.json (electricity_bill.py: the Energy Bureau's factors and the tariff books' base rates, kept by hand; EIA's annual
   tables and the Brent price) and draws
     1 a bill piece by piece, for a home (GRS) or a small business (GSS), any kWh and any period since May 2019 (the calculator),
     2 each charge of an 800 kWh home bill, month by month,
     3 what homes and businesses paid on average each year, and the price beside the United States',
     4 the fuel charge beside the price of oil.
   A bill = customer charge + energy charge (by block) + the factors x kWh, as the tariff book says. FOS is left out: it is a credit for qualified
   subsidized homes only, and the Bureau's reference bills leave it out too. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const fmt = (v, d = 0) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const usd = (v) => v == null || !isFinite(v) ? '—' : '$' + fmt(v, 2);
  const usd0 = (v) => v == null || !isFinite(v) ? '—' : '$' + fmt(v, 0);
  const cents = (v) => tr('{v}¢ per kWh', { v: fmt(v, 2) });
  const pct = (v, d = 0) => v == null || !isFinite(v) ? '—' : fmt(v, d) + '%';
  const monthName = (ym) => new Date(+ym.slice(0, 4), +ym.slice(5) - 1, 15).toLocaleDateString(loc(), { month: 'long', year: 'numeric' });
  const monthOnly = (ym) => new Date(+ym.slice(0, 4), +ym.slice(5) - 1, 15).toLocaleDateString(loc(), { month: 'long' });
  const dayName = (d) => new Date(+d.slice(0, 4), +d.slice(5, 7) - 1, +d.slice(8, 10)).toLocaleDateString(loc(), { day: 'numeric', month: 'long', year: 'numeric' });
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s));

  // The pieces of a bill, in the order they are drawn; f: the factor keys each one adds up (null: from the base rate)
  const PARTS = [
    { id: 'customer', name: 'Customer charge', f: null },
    { id: 'energy', name: 'Base energy charge', f: null },
    { id: 'fuel', name: 'Fuel (FCA)', f: ['fca'] },
    { id: 'power', name: 'Purchased power (PPCA)', f: ['ppca'] },
    { id: 'cilt', name: 'Municipalities (CILTA)', f: ['cilta'] },
    { id: 'subsidy', name: 'Subsidies (SUBA)', f: ['suba_hh', 'suba_nhh'] },
    { id: 'ee', name: 'Energy efficiency (EE)', f: ['ee'] },
    { id: 'pension', name: 'Pensions (provisional)', f: ['pension'] },
    { id: 'provisional', name: 'Provisional rate', f: ['provisional'] },
  ];
  // The groups of the chart of section 2
  const GROUPS = [
    { id: 'base', name: 'Base rate (customer and energy charges)', parts: ['customer', 'energy'] },
    { id: 'fuel', name: 'Fuel (FCA)', parts: ['fuel'] },
    { id: 'power', name: 'Purchased power (PPCA)', parts: ['power'] },
    { id: 'other', name: 'Municipalities, subsidies and efficiency', parts: ['cilt', 'subsidy', 'ee'] },
    { id: 'prov', name: 'Pensions and provisional rate (Sep 2025 to Jun 2026)', parts: ['pension', 'provisional'] },
  ];

  /** The base rate of a rate class ('GRS' or 'GSS') in force in month ym. */
  function baseOf(D, rate, ym) {
    return D.base.find(b => b.rate === rate && b.from <= ym && (!b.to || ym <= b.to)) || null;
  }
  /** The dollars of each piece of the bill (PARTS order) for kwh in the period with index p of D.factors.periods. */
  function billParts(D, rate, kwh, p) {
    const per = D.factors.periods[p], b = baseOf(D, rate, per.from);
    if (!b) return null;
    const n1 = b.block1_kwh ? Math.min(kwh, b.block1_kwh) : kwh, f = (k) => per.f[D.factors.keys.indexOf(k)] || 0;
    return PARTS.map(x => x.id === 'customer' ? b.customer : x.id === 'energy' ? n1 * b.energy1 + (kwh - n1) * b.energy2 : kwh * x.f.reduce((s, k) => s + f(k), 0));
  }
  const total = (parts) => parts.reduce((s, v) => s + v, 0);
  /** Index of the period in force in month ym (the later order wins where two periods cover it). */
  function periodOf(D, ym) {
    const k = D.factors.months.indexOf(ym);
    return k < 0 ? -1 : D.factors.period_of[k];
  }
  /** The average monthly bill and kWh of a sector each year (EIA): revenue / customers / 12, sales / customers / 12. */
  function averages(D, sector) {
    const s = D.eia.sectors[sector];
    return D.eia.years.map((y, j) => ({ year: y, bill: s.revenue_k[j] * 1000 / s.customers[j] / 12, kwh: s.mwh[j] * 1000 / s.customers[j] / 12, cents: s.cents[j], us: D.eia.us_cents[sector][j] }));
  }
  /** A round top for an axis over the largest value: 1, 2 or 5 times a power of ten (2.5 too, for prices). */
  function niceTop(m) {
    if (!(m > 0)) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(m))), f = m / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
  }
  root.ElectricityBillPage = { PARTS, GROUPS, baseOf, billParts, total, periodOf, averages, niceTop };
  if (!doc || !$('#ebBill')) return;

  let D;
  const S = { rate: 'GRS', kwh: 800, p: null };
  const periodName = (per) => {   // the months the period is in force ('October to December 2026', 'October 2019 to May 2020'): a later order can replace its last months
    const [a, b] = per.in_force || [per.from, per.to];
    return a === b ? monthName(a) : tr('{a} to {b}', { a: a.slice(0, 4) === b.slice(0, 4) ? monthOnly(a) : monthName(a), b: monthName(b) });
  };
  const orderUrl = (d) => (D.factors.orders.find(o => o.date === d) || {}).url;
  const sourceCell = (per) => per.src === 'bureau'
    ? per.checked.map(d => `<a href="${esc_(orderUrl(d))}" rel="noopener" target="_blank">${esc_(dayName(d))}</a>`).join(', ')
    : esc_(tr('Compiled by FPR'));
  fetchJson('data/electricity_bill.json').then((d) => {
    D = d; S.p = D.factors.periods.length - 1;
    controls(); renderNow(); renderBill(); renderHistory(); renderAverage(); renderDrivers();
  }, (e) => { $('#ebBill').innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });

  function homeAvg() { const a = averages(D, 'residential'); return a[a.length - 1]; }

  function renderNow() {
    const P = D.factors.periods, last = P.length - 1, first = 0;
    const b = total(billParts(D, 'GRS', 800, last)), b0 = total(billParts(D, 'GRS', 800, first)), parts = billParts(D, 'GRS', 800, last);
    const highest = P.every((_, p) => total(billParts(D, 'GRS', 800, p)) <= b + 1e-9), h = homeAvg();
    const p = { per: periodName(P[last]), b: usd(b), c: fmt(b / 8, 1), x: pct(100 * (b - b0) / b0), m0: monthName(P[first].from), s: pct(100 * (parts[2] + parts[3]) / b), y: h.year, k: fmt(h.kwh), a: usd(h.bill) };
    $('#ebNow').textContent = highest
      ? tr('For {per}, a home that uses 800 kWh a month pays {b}: {c}¢ for each kWh, the most since at least {m0} and {x} more than then. Fuel and the power bought from private plants are {s} of that bill. Most homes use less: in {y}, the average home used {k} kWh a month and paid {a}.', p)
      : tr('For {per}, a home that uses 800 kWh a month pays {b}: {c}¢ for each kWh, {x} more than in {m0}. Fuel and the power bought from private plants are {s} of that bill. Most homes use less: in {y}, the average home used {k} kWh a month and paid {a}.', p);
  }

  function controls() {
    const P = D.factors.periods, sel = $('#ebPeriod');
    sel.innerHTML = P.map((per, p) => [per, p]).reverse().map(([per, p]) => `<option value="${p}">${esc_(periodName(per))}</option>`).join('');
    sel.value = String(S.p);
    sel.onchange = (e) => { S.p = +e.target.value; renderBill(); };
    $('#ebRate').onchange = (e) => { S.rate = e.target.value; S.kwh = S.rate === 'GRS' ? 800 : 1200; $('#ebKwh').value = S.kwh; renderBill(); };
    $('#ebKwh').oninput = (e) => { const v = Math.round(+e.target.value); if (v >= 0 && v <= 100000) { S.kwh = v; renderBill(); } };
    const h = homeAvg();
    $('#ebAvg').textContent = tr('Use the average home: {k} kWh', { k: fmt(h.kwh) });
    $('#ebAvg').onclick = () => { S.rate = 'GRS'; S.kwh = Math.round(h.kwh); $('#ebRate').value = 'GRS'; $('#ebKwh').value = S.kwh; renderBill(); };
  }

  function renderBill() {
    const parts = billParts(D, S.rate, S.kwh, S.p), per = D.factors.periods[S.p];
    if (!parts) { $('#ebBill').innerHTML = ''; return; }
    const t = total(parts), shown = PARTS.map((x, j) => ({ x, v: parts[j] })).filter(r => Math.abs(r.v) > 0.004);
    const who = S.rate === 'GRS' ? tr('a home (GRS rate)') : tr('a small business (GSS rate)');
    $('#ebBill').innerHTML = `<div class="eb-stack" role="img" aria-label="${esc_(tr('The bill of {who} for {k} kWh, {per}: {t}', { who, k: fmt(S.kwh), per: periodName(per), t: usd(t) }))}">${
      shown.map(r => `<i class="eb-${r.x.id}" style="width:${t > 0 ? (100 * r.v / t).toFixed(2) : 0}%" title="${esc_(tr(r.x.name) + ': ' + usd(r.v))}"></i>`).join('')}</div>
      <table class="pm-table eb-table"><caption class="sr-only">${esc_(tr('The bill of {who} for {k} kWh, {per}: {t}', { who, k: fmt(S.kwh), per: periodName(per), t: usd(t) }))}</caption>
      <thead><tr><th scope="col">${esc_(tr('Charge'))}</th><th scope="col" class="num">${esc_(tr('Price per kWh'))}</th><th scope="col" class="num">${esc_(tr('Dollars'))}</th><th scope="col" class="num">${esc_(tr('Share'))}</th></tr></thead><tbody>${
      shown.map(r => `<tr><th scope="row"><i class="eb-key eb-${r.x.id}" aria-hidden="true"></i>${esc_(tr(r.x.name))}</th><td class="num">${r.x.id === 'customer' ? esc_(tr('a month')) : S.kwh ? esc_(cents(100 * r.v / S.kwh)) : '—'}</td><td class="num">${usd(r.v)}</td><td class="num">${t > 0 ? pct(100 * r.v / t) : '—'}</td></tr>`).join('')}
      <tr class="eb-total"><th scope="row">${esc_(tr('Total'))}</th><td class="num">${S.kwh ? esc_(cents(100 * t / S.kwh)) : '—'}</td><td class="num"><b>${usd(t)}</b></td><td class="num">100%</td></tr></tbody></table>`;
    const fuel = parts[2] + parts[3];
    $('#ebBillRead').textContent = tr('{who} that uses {k} kWh a month, {per}, pays {t}. Of that, {f} ({s}) pays for fuel and for power bought from private plants, costs passed on to the customer at what they cost.', { who: S.rate === 'GRS' ? tr('A home') : tr('A small business'), k: fmt(S.kwh), per: periodName(per), t: usd(t), f: usd(fuel), s: t > 0 ? pct(100 * fuel / t) : '—' });
    const ref = D.reference.filter(r => r.rate === S.rate && periodOf(D, r.from) === S.p && r.kwh === S.kwh)[0];
    $('#ebRef').textContent = ref ? tr("The Energy Bureau's order of {d} prints this bill as {v}.", { d: dayName(ref.order), v: usd(ref.dollars) }) : '';
  }

  /** Stacked bars: one bar per label, series [{cls, name, values}] stacked from 0 up; f formats the axis. */
  function stackChart(el, title, labels, series, f, aria, every) {
    const W = 720, H = 300, L = 46, Rm = 10, Tp = 14, B = 30, sums = labels.map((_, k) => series.reduce((s, x) => s + (x.values[k] || 0), 0));
    const top = niceTop(Math.max(...sums) * 1.02), y = (v) => Tp + (H - Tp - B) * (1 - v / top), slot = (W - L - Rm) / labels.length, bw = Math.max(1, slot * 0.82);
    const ticks = [0, 1, 2, 3, 4].map(i => top * i / 4);
    let bars = '';
    labels.forEach((lab, k) => {
      let acc = 0;
      series.forEach(s => {
        const v = s.values[k] || 0;
        if (v > 0) bars += `<rect class="${s.cls}" x="${(L + slot * k + (slot - bw) / 2).toFixed(1)}" y="${y(acc + v).toFixed(1)}" width="${bw.toFixed(1)}" height="${(y(acc) - y(acc + v)).toFixed(1)}"><title>${esc_(lab + ' · ' + s.name + ': ' + f(v))}</title></rect>`;
        acc += v;
      });
    });
    el.innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(aria)}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${esc_(f(t))}</text>`).join('')}
      ${bars}
      ${labels.map((l, k) => (labels.length - 1 - k) % every ? '' : `<text class="tick" x="${(L + slot * (k + 0.5)).toFixed(1)}" y="${H - 8}" text-anchor="middle">${esc_(l)}</text>`).join('')}</svg>
      <p class="hc-key">${series.map(s => `<span><i class="${s.cls}-k"></i>${esc_(s.name)}</span>`).join('')}</p>`;
  }
  /** Lines over labels; series [{cls, name, values}]; f formats the axis. */
  function lineChart(el, title, labels, series, f, aria, every, h) {
    const W = 720, H = h || 260, L = 46, Rm = 14, Tp = 14, B = 30, all = series.flatMap(s => s.values).filter(v => v != null);
    const top = niceTop(Math.max(...all) * 1.02), x = (k) => L + (W - L - Rm) * k / Math.max(1, labels.length - 1), y = (v) => Tp + (H - Tp - B) * (1 - v / top);
    const ticks = [0, 1, 2, 3, 4].map(i => top * i / 4);
    const path = (vals) => { let d = '', pen = false; vals.forEach((v, k) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + x(k).toFixed(1) + ',' + y(v).toFixed(1); pen = true; }); return d; };
    el.innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(aria)}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${esc_(f(t))}</text>`).join('')}
      ${labels.map((l, k) => (labels.length - 1 - k) % every ? '' : `<text class="tick" x="${x(k)}" y="${H - 8}" text-anchor="middle">${esc_(l)}</text>`).join('')}
      ${series.map(s => `<path class="${s.cls}" d="${path(s.values)}"/>`).join('')}</svg>
      <p class="hc-key">${series.map(s => `<span><i class="${s.cls}-k"></i>${esc_(s.name)}</span>`).join('')}</p>`;
  }

  function renderHistory() {
    const M = D.factors.months, rows = M.map(m => billParts(D, 'GRS', 800, periodOf(D, m)));
    const series = GROUPS.map(g => ({ cls: 'eb-g-' + g.id, name: tr(g.name), values: rows.map(r => g.parts.reduce((s, id) => s + r[PARTS.findIndex(x => x.id === id)], 0) / 8) }));
    stackChart($('#ebHistory'), tr('Cents per kWh of an 800 kWh home bill, by charge, each month'), M.map(m => m.slice(0, 4)), series, (v) => fmt(v, 0) + '¢',
      tr('Cents per kWh of an 800 kWh home bill, {a} to {b}', { a: monthName(M[0]), b: monthName(M[M.length - 1]) }), 12);
    const tot = rows.map(total), lo = tot.indexOf(Math.min(...tot)), fuelShare = rows.map(r => 100 * (r[2] + r[3]) / total(r));
    const k = M.length - 1;
    $('#ebHistoryRead').textContent = tr('The bill of an 800 kWh home went from {a} in {ma} to {b} in {mb}; the lowest was {c}, in {mc}. Fuel and purchased power were between {f0} and {f1} of the bill; the base rate stayed the same from {ma} to June 2026.', {
      a: usd(tot[0]), ma: monthName(M[0]), b: usd(tot[k]), mb: monthName(M[k]), c: usd(tot[lo]), mc: monthName(M[lo]), f0: pct(Math.min(...fuelShare)), f1: pct(Math.max(...fuelShare)) });
    const P = D.factors.periods, keys = D.factors.keys;
    $('#ebPeriods').innerHTML = `<table class="pm-table eb-ptable"><caption class="sr-only">${esc_(tr("The factors of each period, in cents per kWh, as the Energy Bureau's orders set them"))}</caption><thead><tr><th scope="col">${esc_(tr('Period'))}</th><th scope="col">${esc_(tr('Order'))}</th><th scope="col">${esc_(tr('Checked in the orders of'))}</th>${
      keys.map(k => `<th scope="col" class="num">${esc_(k.toUpperCase().replace('_', '-'))}</th>`).join('')}<th scope="col" class="num">${esc_(tr('800 kWh home bill'))}</th></tr></thead><tbody>${
      P.map((per, p) => [per, p]).reverse().map(([per, p]) => `<tr><th scope="row">${esc_(periodName(per))}</th><td>${esc_(per.order)}</td><td>${sourceCell(per)}</td>${per.f.map(v => `<td class="num">${fmt(v * 100, 3)}</td>`).join('')}<td class="num">${usd(total(billParts(D, 'GRS', 800, p)))}</td></tr>`).join('')}</tbody></table>
      <p class="pm-src">${esc_(tr("{n} of {t} periods: every factor is printed in an Energy Bureau order that a script reads from energia.pr.gov. The other {f}, marked \"Compiled by FPR\", come from LUMA's table of factors, because the orders that set them cannot be read by a script.", { n: P.filter(x => x.src === 'bureau').length, t: P.length, f: P.filter(x => x.src !== 'bureau').length }))}</p>`;
  }

  function renderAverage() {
    const R = averages(D, 'residential'), C = averages(D, 'commercial'), years = D.eia.years.map(String), n = R.length - 1;
    const el = $('#ebAvgChart'), W = 720, H = 260, L = 50, Rm = 10, Tp = 14, B = 30, top = niceTop(Math.max(...R.map(r => r.bill)) * 1.05);
    const y = (v) => Tp + (H - Tp - B) * (1 - v / top), slot = (W - L - Rm) / years.length, bw = slot * 0.6, ticks = [0, 1, 2, 3, 4].map(i => top * i / 4);
    el.innerHTML = `<h3 class="hc-h3">${esc_(tr('The average home bill, dollars a month'))}</h3><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(tr('The average monthly bill of a home in Puerto Rico, {a} to {b}', { a: years[0], b: years[n] }))}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${usd0(t)}</text>`).join('')}
      ${R.map((r, k) => `<rect class="eb-res" x="${(L + slot * k + (slot - bw) / 2).toFixed(1)}" y="${y(r.bill).toFixed(1)}" width="${bw.toFixed(1)}" height="${(y(0) - y(r.bill)).toFixed(1)}"><title>${esc_(r.year + ': ' + usd(r.bill))}</title></rect><text class="tick" x="${(L + slot * (k + 0.5)).toFixed(1)}" y="${(y(r.bill) - 4).toFixed(1)}" text-anchor="middle">${usd0(r.bill)}</text>`).join('')}
      ${years.map((yr, k) => `<text class="tick" x="${(L + slot * (k + 0.5)).toFixed(1)}" y="${H - 8}" text-anchor="middle">${yr}</text>`).join('')}</svg>`;
    lineChart($('#ebUsChart'), tr('Average price, cents per kWh: Puerto Rico and the United States'), years,
      [{ cls: 'eb-l-pr', name: tr('Homes, Puerto Rico'), values: R.map(r => r.cents) }, { cls: 'eb-l-us', name: tr('Homes, United States'), values: R.map(r => r.us) },
       { cls: 'eb-l-prc', name: tr('Businesses, Puerto Rico'), values: C.map(r => r.cents) }, { cls: 'eb-l-usc', name: tr('Businesses, United States'), values: C.map(r => r.us) }],
      (v) => fmt(v, 0) + '¢', tr('Average price of electricity in cents per kWh, homes and businesses, Puerto Rico and the United States, {a} to {b}', { a: years[0], b: years[n] }), 1);
    const pk = R.reduce((p, q) => (q.bill > p.bill ? q : p));
    $('#ebAvgRead').textContent = tr('In {y}, the average home in Puerto Rico used {k} kWh a month and paid {b}; the average business used {kc} kWh and paid {bc}. Homes paid {c}¢ per kWh, {x} times the United States average ({u}¢). The highest average home bill was {pb}, in {py}.', {
      y: R[n].year, k: fmt(R[n].kwh), b: usd(R[n].bill), kc: fmt(C[n].kwh), bc: usd(C[n].bill), c: fmt(R[n].cents, 1), x: fmt(R[n].cents / R[n].us, 1), u: fmt(R[n].us, 1), pb: usd(pk.bill), py: pk.year });
    $('#ebAvgTable').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc_(tr('Average monthly use, bill and price by year, homes and businesses'))}</caption><thead><tr><th scope="col">${esc_(tr('Year'))}</th><th scope="col" class="num">${esc_(tr('Home: kWh a month'))}</th><th scope="col" class="num">${esc_(tr('Home: bill a month'))}</th><th scope="col" class="num">${esc_(tr('Home: ¢ per kWh'))}</th><th scope="col" class="num">${esc_(tr('Business: kWh a month'))}</th><th scope="col" class="num">${esc_(tr('Business: bill a month'))}</th><th scope="col" class="num">${esc_(tr('Business: ¢ per kWh'))}</th><th scope="col" class="num">${esc_(tr('Homes, United States: ¢ per kWh'))}</th></tr></thead><tbody>${
      R.map((r, j) => [r, C[j]]).reverse().map(([r, c]) => `<tr><th scope="row">${r.year}</th><td class="num">${fmt(r.kwh)}</td><td class="num">${usd(r.bill)}</td><td class="num">${fmt(r.cents, 2)}</td><td class="num">${fmt(c.kwh)}</td><td class="num">${usd(c.bill)}</td><td class="num">${fmt(c.cents, 2)}</td><td class="num">${fmt(r.us, 2)}</td></tr>`).join('')}</tbody></table>`;
  }

  function renderDrivers() {
    const M = D.factors.months, fca = M.map(m => 100 * D.factors.periods[periodOf(D, m)].f[D.factors.keys.indexOf('fca')]);
    const ppca = M.map(m => 100 * D.factors.periods[periodOf(D, m)].f[D.factors.keys.indexOf('ppca')]);
    const oil = M.map(m => { const k = D.brent.months.indexOf(m); return k < 0 ? null : D.brent.usd[k]; });
    const labels = M.map(m => m.slice(0, 4));
    lineChart($('#ebFuel'), tr('The fuel and purchased power charges, cents per kWh'), labels,
      [{ cls: 'eb-l-fuel', name: tr('Fuel (FCA)'), values: fca }, { cls: 'eb-l-ppca', name: tr('Purchased power (PPCA)'), values: ppca }], (v) => fmt(v, 0) + '¢',
      tr('The fuel and purchased power charges in cents per kWh, {a} to {b}', { a: monthName(M[0]), b: monthName(M[M.length - 1]) }), 12, 220);
    lineChart($('#ebOil'), tr('Brent crude oil, dollars a barrel'), labels, [{ cls: 'eb-l-oil', name: tr('Brent, monthly average'), values: oil }], usd0,
      tr('The price of Brent crude oil in dollars a barrel, {a} to {b}', { a: monthName(M[0]), b: monthName(M[M.length - 1]) }), 12, 200);
    const k = M.length - 1, lo = fca.indexOf(Math.min(...fca)), hi = fca.indexOf(Math.max(...fca));
    const ok = oil.map((v, j) => [v, j]).filter(([v]) => v != null), olo = ok.reduce((p, q) => (q[0] < p[0] ? q : p)), ohi = ok.reduce((p, q) => (q[0] > p[0] ? q : p));
    $('#ebFuelRead').textContent = tr('The fuel charge went from {a}¢ per kWh in {ma}, its lowest, to {b}¢ in {mb}, its highest; it is {c}¢ in {mc}. Oil cost {oa} a barrel in {moa} and {ob} in {mob}. The charge follows oil and gas prices with a lag: each quarter it is set on the fuel expected for the next three months, plus what was over- or under-collected before.', {
      a: fmt(fca[lo], 2), ma: monthName(M[lo]), b: fmt(fca[hi], 2), mb: monthName(M[hi]), c: fmt(fca[k], 2), mc: monthName(M[k]), oa: usd0(olo[0]), moa: monthName(M[olo[1]]), ob: usd0(ohi[0]), mob: monthName(M[ohi[1]]) });
  }
})(typeof window !== 'undefined' ? window : globalThis);
