/* What we pay for electricity, a page of the Knowledge Area (electricity-bill.html; docs/electricity-bill.md).
   Reads data/electricity_bill.json (electricity_bill.py: the factors read from the Energy Bureau's orders and the tariff books' base rates; EIA's annual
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
  const usd = (v) => v == null || !isFinite(v) ? '—' : (v < 0 ? '-$' : '$') + fmt(Math.abs(v), 2);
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
    { id: 'refund', name: 'Refund (TUP)', f: ['tup'] },   // below zero: July 2019 to June 2020
  ];
  // The groups of the chart of section 2
  const GROUPS = [
    { id: 'base', name: 'Base rate (customer and energy charges)', parts: ['customer', 'energy'] },
    { id: 'fuel', name: 'Fuel (FCA)', parts: ['fuel'] },
    { id: 'power', name: 'Purchased power (PPCA)', parts: ['power'] },
    { id: 'other', name: 'Municipalities, subsidies and efficiency, less the refund of 2019-20', parts: ['cilt', 'subsidy', 'ee', 'refund'] },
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
  root.ElectricityBillPage = { PARTS, GROUPS, baseOf, billParts, total, periodOf, averages };
  if (!doc || !$('#ebBill')) return;

  let D;
  const S = { rate: 'GRS', kwh: 800, p: null };
  const periodName = (per) => {   // the months the period is in force ('October to December 2026')
    const a = per.from, b = per.to;
    return a === b ? monthName(a) : tr('{a} to {b}', { a: a.slice(0, 4) === b.slice(0, 4) ? monthOnly(a) : monthName(a), b: monthName(b) });
  };
  const sourceCell = (per) => per.orders.map(i => D.factors.orders[i]).map(o => `<a href="${esc_(o.url)}" rel="noopener" target="_blank">${esc_(dayName(o.date))}</a>`).join('; ');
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
    const charges = shown.filter(r => r.v > 0), sum = total(charges.map(r => r.v));   // the bar shows the charges; a refund is in the table only
    const who = S.rate === 'GRS' ? tr('a home (GRS rate)') : tr('a small business (GSS rate)');
    $('#ebBill').innerHTML = `<div class="eb-stack" role="img" aria-label="${esc_(tr('The bill of {who} for {k} kWh, {per}: {t}', { who, k: fmt(S.kwh), per: periodName(per), t: usd(t) }))}">${
      charges.map(r => `<i class="eb-${r.x.id}" style="width:${sum > 0 ? (100 * r.v / sum).toFixed(2) : 0}%" title="${esc_(tr(r.x.name) + ': ' + usd(r.v))}"></i>`).join('')}</div>
      <table class="pm-table eb-table"><caption class="sr-only">${esc_(tr('The bill of {who} for {k} kWh, {per}: {t}', { who, k: fmt(S.kwh), per: periodName(per), t: usd(t) }))}</caption>
      <thead><tr><th scope="col">${esc_(tr('Charge'))}</th><th scope="col" class="num">${esc_(tr('Price per kWh'))}</th><th scope="col" class="num">${esc_(tr('Dollars'))}</th><th scope="col" class="num">${esc_(tr('Share'))}</th></tr></thead><tbody>${
      shown.map(r => `<tr><th scope="row"><i class="eb-key eb-${r.x.id}" aria-hidden="true"></i>${esc_(tr(r.x.name))}</th><td class="num">${r.x.id === 'customer' ? esc_(tr('a month')) : S.kwh ? esc_(cents(100 * r.v / S.kwh)) : '—'}</td><td class="num">${usd(r.v)}</td><td class="num">${t > 0 ? pct(100 * r.v / t) : '—'}</td></tr>`).join('')}
      <tr class="eb-total"><th scope="row">${esc_(tr('Total'))}</th><td class="num">${S.kwh ? esc_(cents(100 * t / S.kwh)) : '—'}</td><td class="num"><b>${usd(t)}</b></td><td class="num">100%</td></tr></tbody></table>`;
    const fuel = parts[2] + parts[3];
    $('#ebBillRead').textContent = tr('{who} that uses {k} kWh a month, {per}, pays {t}. Of that, {f} ({s}) pays for fuel and for power bought from private plants, costs passed on to the customer at what they cost.', { who: S.rate === 'GRS' ? tr('A home') : tr('A small business'), k: fmt(S.kwh), per: periodName(per), t: usd(t), f: usd(fuel), s: t > 0 ? pct(100 * fuel / t) : '—' });
    const ref = D.reference.filter(r => r.rate === S.rate && periodOf(D, r.from) === S.p && r.kwh === S.kwh)[0];
    $('#ebRef').textContent = ref ? tr("The Energy Bureau's order of {d} prints this bill as {v}.", { d: dayName(ref.order), v: usd(ref.dollars) }) : '';
  }

  // The charts are the shared ones (js/core/charts.js; docs/visualization.md): a tooltip and the arrow keys read each period, and each chart keeps its numbers in a table and a CSV.
  // The pieces of the bill keep the colors of the calculator above them (css/electricity_bill.css), so a piece is the same color everywhere on the page.
  const COLOR = { base: 'var(--ramp-4)', fuel: '#d9822b', power: '#8e6bbf', other: '#3f9a7f', prov: '#c44e52' };
  const chart = (type, el, spec) => root.Core.charts[type](el, Object.assign({ csv: { name: 'electricity-bill.csv', from: ['electricity_bill.json'] } }, spec));
  /** Months on an axis: January of each year is printed as the year; the tooltip and the table name the month. */
  const months_ = (M, step) => ({ tick: (m) => m.endsWith('-01') && +m.slice(0, 4) % (step || 1) === 0, short: (m) => m.slice(0, 4), tip: (k) => monthName(M[k]), head: tr('Month') });

  function renderHistory() {
    const M = D.factors.months, rows = M.map(m => billParts(D, 'GRS', 800, periodOf(D, m)));
    const series = GROUPS.map(g => ({ color: COLOR[g.id], name: tr(g.name), values: rows.map(r => g.parts.reduce((s, id) => s + r[PARTS.findIndex(x => x.id === id)], 0) / 8) }));
    chart('bar', $('#ebHistory'), Object.assign({ title: tr('Cents per kWh of an 800 kWh home bill, by charge, each month'), labels: M, series, stacked: true,
      aria: tr('Cents per kWh of an 800 kWh home bill, {a} to {b}', { a: monthName(M[0]), b: monthName(M[M.length - 1]) }), format: (v) => fmt(v, 2) + '¢', axis: (v) => fmt(v, 0) + '¢' }, months_(M)));
    const tot = rows.map(total), lo = tot.indexOf(Math.min(...tot)), fuelShare = rows.map(r => 100 * (r[2] + r[3]) / total(r));
    const k = M.length - 1;
    $('#ebHistoryRead').textContent = tr('The bill of an 800 kWh home went from {a} in {ma} to {b} in {mb}; the lowest was {c}, in {mc}. Fuel and purchased power were between {f0} and {f1} of the bill; the base rate stayed the same from {ma} to June 2026.', {
      a: usd(tot[0]), ma: monthName(M[0]), b: usd(tot[k]), mb: monthName(M[k]), c: usd(tot[lo]), mc: monthName(M[lo]), f0: pct(Math.min(...fuelShare)), f1: pct(Math.max(...fuelShare)) });
    const P = D.factors.periods, keys = D.factors.keys;
    $('#ebPeriods').innerHTML = `<table class="pm-table eb-ptable"><caption class="sr-only">${esc_(tr("The factors of each period, in cents per kWh, as the Energy Bureau's orders set them"))}</caption><thead><tr><th scope="col">${esc_(tr('Period'))}</th><th scope="col">${esc_(tr('Set by the orders of'))}</th>${
      keys.map(k => `<th scope="col" class="num">${esc_(k.toUpperCase().replace('_', '-'))}</th>`).join('')}<th scope="col" class="num">${esc_(tr('800 kWh home bill'))}</th></tr></thead><tbody>${
      P.map((per, p) => [per, p]).reverse().map(([per, p]) => `<tr><th scope="row">${esc_(periodName(per))}</th><td>${sourceCell(per)}</td>${per.f.map(v => `<td class="num">${fmt(v * 100, 3)}</td>`).join('')}<td class="num">${usd(total(billParts(D, 'GRS', 800, p)))}</td></tr>`).join('')}</tbody></table>
      <p class="pm-src">${esc_(tr("The factors are those printed in {t} orders of the Energy Bureau, published on energia.pr.gov. {s} of the orders are scanned images, read with text recognition software; each of their factors appears at least twice in the orders.", { t: D.factors.orders.length, s: D.factors.orders.filter(o => o.scan).length }))}</p>`;
  }

  function renderAverage() {
    const R = averages(D, 'residential'), C = averages(D, 'commercial'), years = D.eia.years.map(String), n = R.length - 1;
    chart('bar', $('#ebAvgChart'), { title: tr('The average home bill, dollars a month'), aria: tr('The average monthly bill of a home in Puerto Rico, {a} to {b}', { a: years[0], b: years[n] }),
      labels: years, series: [{ role: 'pr', name: tr('Average home bill'), values: R.map(r => r.bill) }], values: true, key: false, head: tr('Year'), format: usd, axis: usd0 });
    chart('line', $('#ebUsChart'), { title: tr('Average price, cents per kWh: Puerto Rico and the United States'), labels: years, head: tr('Year'),
      series: [{ role: 'pr', name: tr('Homes, Puerto Rico'), values: R.map(r => r.cents) }, { role: 'pr', dash: true, name: tr('Homes, United States'), values: R.map(r => r.us) },
        { color: 'var(--ch-8)', dash: false, name: tr('Businesses, Puerto Rico'), values: C.map(r => r.cents) }, { color: 'var(--ch-8)', dash: true, name: tr('Businesses, United States'), values: C.map(r => r.us) }],
      format: (v) => fmt(v, 2) + '¢', axis: (v) => fmt(v, 0) + '¢', aria: tr('Average price of electricity in cents per kWh, homes and businesses, Puerto Rico and the United States, {a} to {b}', { a: years[0], b: years[n] }) });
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
    chart('line', $('#ebFuel'), Object.assign({ title: tr('The fuel and purchased power charges, cents per kWh'), labels: M, height: 220,
      series: [{ color: COLOR.fuel, name: tr('Fuel (FCA)'), values: fca }, { color: COLOR.power, name: tr('Purchased power (PPCA)'), values: ppca }], format: (v) => fmt(v, 2) + '¢', axis: (v) => fmt(v, 0) + '¢',
      aria: tr('The fuel and purchased power charges in cents per kWh, {a} to {b}', { a: monthName(M[0]), b: monthName(M[M.length - 1]) }) }, months_(M)));
    chart('line', $('#ebOil'), Object.assign({ title: tr('Brent crude oil, dollars a barrel'), labels: M, height: 200, series: [{ role: 'ref', dash: false, name: tr('Brent, monthly average'), values: oil }],
      format: usd, axis: usd0, csv: { name: 'brent-oil.csv', from: ['electricity_bill.json'] },
      aria: tr('The price of Brent crude oil in dollars a barrel, {a} to {b}', { a: monthName(M[0]), b: monthName(M[M.length - 1]) }) }, months_(M)));
    const k = M.length - 1, lo = fca.indexOf(Math.min(...fca)), hi = fca.indexOf(Math.max(...fca));
    const ok = oil.map((v, j) => [v, j]).filter(([v]) => v != null), olo = ok.reduce((p, q) => (q[0] < p[0] ? q : p)), ohi = ok.reduce((p, q) => (q[0] > p[0] ? q : p));
    $('#ebFuelRead').textContent = tr('The fuel charge went from {a}¢ per kWh in {ma}, its lowest, to {b}¢ in {mb}, its highest; it is {c}¢ in {mc}. Oil cost {oa} a barrel in {moa} and {ob} in {mob}. The charge follows oil and gas prices with a lag: each quarter it is set on the fuel expected for the next three months, plus what was over- or under-collected before.', {
      a: fmt(fca[lo], 2), ma: monthName(M[lo]), b: fmt(fca[hi], 2), mb: monthName(M[hi]), c: fmt(fca[k], 2), mc: monthName(M[k]), oa: usd0(olo[0]), moa: monthName(M[olo[1]]), ob: usd0(ohi[0]), mob: monthName(M[ohi[1]]) });
  }
})(typeof window !== 'undefined' ? window : globalThis);
