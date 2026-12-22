/* Air travel page of the Knowledge Area (air-travel.html; HANDOFF decision 120; docs/air-travel.md).
   Reads data/air_travel.json and data/air_routes.json (air_travel.py: BTS T-100 Segment, All Carriers) and draws
     1 passengers arriving and leaving over time, for Puerto Rico or one airport,
     2 arrivals minus departures, by year,
     3 the routes of a year: where the passengers came from and went to,
     4 seats and how full the flights were, by year,
     5 freight and mail, by year.
   Passengers are counted on each flight segment: a connection counts arriving and leaving. No airline is named. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const fmt = (v, d = 0) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  // a count of passengers with its noun: Spanish says "millones de pasajeros"
  const pax = (v) => v != null && isFinite(v) && Math.abs(v) >= 1e6 ? tr('{v} million passengers', { v: fmt(v / 1e6, 1) }) : tr('{v} passengers', { v: fmt(v) });
  const big = (v) => v == null || !isFinite(v) ? '—' : Math.abs(v) >= 1e6 ? tr('{v} million', { v: fmt(v / 1e6, 1) }) : fmt(v);
  // an axis number in short form: 8M, 100k (Spanish puts a no-break space before the letter, which the axis would split; it is dropped)
  const compact = (v) => new Intl.NumberFormat(loc(), { notation: 'compact', maximumFractionDigits: 1 }).format(v).replace(/\s/g, '');
  const pct = (v, d = 1) => v == null || !isFinite(v) ? '—' : fmt(v, d) + '%';
  const monthName = (ym) => new Date(+ym.slice(0, 4), +ym.slice(5) - 1, 15).toLocaleDateString(loc(), { month: 'long', year: 'numeric' });
  const REGION = { mainland: 'United States (mainland)', usvi: 'US Virgin Islands', caribbean: 'Rest of the Caribbean', latin: 'Latin America', canada: 'Canada', europe: 'Europe', other: 'Other countries' };
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s));

  /** The sum of a monthly series over the 12 months that end at index k (null before 12 months exist). */
  function sum12(a, k) {
    if (k < 11) return null;
    let s = 0;
    for (let i = k - 11; i <= k; i++) s += a[i] || 0;
    return s;
  }
  /** Calendar-year totals of a monthly series: [{year, value, months}] (months: how many months of the year the data has). */
  function byYear(months, a) {
    const out = [];
    months.forEach((m, k) => {
      const y = +m.slice(0, 4);
      if (!out.length || out[out.length - 1].year !== y) out.push({ year: y, value: 0, months: 0 });
      const r = out[out.length - 1];
      r.value += a[k] || 0; r.months += 1;
    });
    return out;
  }
  /** The routes of one year: for one Puerto Rico airport, or summed over all of them by the airport at the other end. Rows {other, in, out, seats, flights, airlines, from}. */
  function routeRows(R, ap, yi) {
    const acc = new Map();
    for (const [code, list] of Object.entries(R.routes)) {
      if (ap !== 'ALL' && code !== ap) continue;
      for (const [other, y, a, b, seats, flights, airlines] of list) {
        if (y !== yi) continue;
        const r = acc.get(other) || { other, in: 0, out: 0, seats: 0, flights: 0, airlines: 0, from: [] };
        r.in += a; r.out += b; r.seats += seats; r.flights += flights; r.airlines = Math.max(r.airlines, airlines); r.from.push(code);
        acc.set(other, r);
      }
    }
    return [...acc.values()].sort((p, q) => (q.in + q.out) - (p.in + p.out) || (p.other < q.other ? -1 : 1));
  }
  /** Passengers on each side over the seats on each side, in percent (null without seats). */
  const filled = (pax, seats) => seats > 0 ? 100 * pax / seats : null;
  root.AirTravelPage = { sum12, byYear, routeRows, filled, REGION };
  if (!doc || !$('#atTrend')) return;

  let D, R, S = { ap: 'ALL', view: 'y12', rap: 'ALL', year: null, region: 'all', all: false };
  const fail = (el) => (e) => { $(el).innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; };
  fetchJson('data/air_travel.json').then((d) => {
    D = d; controls(); renderNow(); renderTrend(); renderNet(); renderSeats(); renderCargo();
    fetchJson('data/air_routes.json').then((r) => { R = r; routeControls(); renderRoutes(); }, fail('#atRoutes'));
  }, fail('#atTrend'));

  const apName = (a) => tr('{code} · {name}, {muni}', { code: a.code, name: a.name, muni: a.municipio });
  function controls() {
    const now = D.airports.filter(a => a.recent), old = D.airports.filter(a => !a.recent);
    $('#atAp').innerHTML = `<option value="ALL">${esc_(tr('Puerto Rico, every airport'))}</option>` + now.map(a => `<option value="${a.code}">${esc_(apName(a))}</option>`).join('') +
      (old.length ? `<optgroup label="${esc_(tr('Without airline passengers in the last five years'))}">${old.map(a => `<option value="${a.code}">${esc_(apName(a))}</option>`).join('')}</optgroup>` : '');
    $('#atAp').onchange = (e) => { S.ap = e.target.value; renderTrend(); };
    $('#atView').onchange = (e) => { S.view = e.target.value; renderTrend(); };
  }

  function renderNow() {
    const a = D.monthly.ALL, k = D.months.length - 1, m0 = D.months[k - 11], m1 = D.months[k];
    const i1 = sum12(a.in, k), o1 = sum12(a.out, k), i0 = sum12(a.in, k - 12), o0 = sum12(a.out, k - 12);
    const ch = (x, y) => (x - y) / y * 100;
    const peakYear = byYear(D.months, a.in.map((v, j) => v + a.out[j])).filter(r => r.months === 12).reduce((p, q) => (q.value > p.value ? q : p));
    const c = ch(i1 + o1, i0 + o0), p = { m0: monthName(m0), m1: monthName(m1), i: pax(i1), o: big(o1), c: pct(Math.abs(c)), y: peakYear.year, t: pax(peakYear.value) };
    $('#atNow').textContent = c >= 0
      ? tr('From {m0} to {m1}, {i} flew into Puerto Rico from outside the island and {o} flew out: {c} more than in the 12 months before. The busiest full year on record was {y}, with {t} both ways.', p)
      : tr('From {m0} to {m1}, {i} flew into Puerto Rico from outside the island and {o} flew out: {c} fewer than in the 12 months before. The busiest full year on record was {y}, with {t} both ways.', p);
  }

  // The charts are the shared ones (js/core/charts.js; docs/visualization.md): a tooltip and the arrow keys read each period, and each chart keeps its numbers in a table and a CSV.
  const CSV = { name: 'air-travel.csv', from: ['air_travel.json'] };
  const chart = (type, el, spec) => root.Core.charts[type](el, Object.assign({ csv: CSV }, spec));
  const full = (rows) => rows.filter(r => r.months === 12);

  function renderTrend() {
    const s = D.monthly[S.ap], ap = D.airports.find(a => a.code === S.ap), where = ap ? apName(ap) : tr('Puerto Rico, every airport');
    const y12 = S.view === 'y12', k0 = y12 ? 11 : 0, months = D.months.slice(k0);
    const v = (a) => y12 ? months.map((_, j) => sum12(a, j + k0)) : a.slice(k0);
    const series = [{ role: 'pr', values: v(s.in), name: tr('Arriving from outside Puerto Rico') }, { color: 'var(--ch-5)', values: v(s.out), name: tr('Leaving for outside Puerto Rico') }];
    if (s.island.some(x => x > 0)) series.push({ role: 'ref', values: v(s.island), name: tr('Flights within Puerto Rico') });
    chart('line', $('#atTrend'), { title: y12 ? tr('{where}: passengers in the 12 months to each month', { where }) : tr('{where}: passengers each month', { where }),
      aria: tr('Passengers arriving and leaving by air, {a} to {b}', { a: monthName(D.months[0]), b: monthName(D.latest) }), labels: months, series,
      // the axis prints January of years ending in 0 or 5; the tooltip and the table name the month
      tick: (m) => m.endsWith('-01') && +m.slice(0, 4) % 5 === 0, short: (m) => m.slice(0, 4), tip: (k) => monthName(months[k]),
      head: y12 ? tr('12 months to') : tr('Month'), format: (v) => fmt(v), axis: compact });
    const yrs = byYear(D.months, s.in).map((r, k) => ({ year: r.year, months: r.months, in: r.value, out: byYear(D.months, s.out)[k].value, isl: byYear(D.months, s.island)[k].value }));
    $('#atRead').textContent = ap && ap.first > D.months[0] ? tr('The first passengers of {code} in the data are of {m}.', { code: ap.code, m: monthName(ap.first) }) : '';
    $('#atYears').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc_(tr('{where}: passengers by year', { where }))}</caption><thead><tr><th scope="col">${esc_(tr('Year'))}</th><th scope="col" class="num">${esc_(tr('Arriving'))}</th><th scope="col" class="num">${esc_(tr('Leaving'))}</th><th scope="col" class="num">${esc_(tr('Arriving minus leaving'))}</th><th scope="col" class="num">${esc_(tr('Within Puerto Rico'))}</th></tr></thead><tbody>${
      yrs.slice().reverse().map(r => `<tr><th scope="row">${r.months < 12 ? esc_(tr('{y} (first {n} months)', { y: r.year, n: r.months })) : r.year}</th><td class="num">${fmt(r.in)}</td><td class="num">${fmt(r.out)}</td><td class="num">${fmt(r.in - r.out)}</td><td class="num">${fmt(r.isl)}</td></tr>`).join('')}</tbody></table>`;
  }

  function renderNet() {
    const a = D.monthly.ALL, ins = full(byYear(D.months, a.in)), outs = full(byYear(D.months, a.out)), years = ins.map(r => r.year), net = ins.map((r, k) => r.value - outs[k].value);
    chart('bar', $('#atNet'), { title: tr('Passengers arriving minus passengers leaving, each full year, {a} to {b}', { a: years[0], b: years[years.length - 1] }), aria: tr('Arriving minus leaving by year'),
      labels: years.map(String), series: [{ role: 'pr', values: net, name: tr('Arriving minus leaving') }], head: tr('Year'),
      format: (v) => (v > 0 ? '+' : '') + fmt(v), axis: (v) => (v > 0 ? '+' : '') + compact(v) });
    const neg = net.filter(v => v < 0).length, k = net.length - 1;
    $('#atNetRead').textContent = tr('In {n} of the {t} full years, more passengers left Puerto Rico by air than arrived. In {y}, the difference was {v}.', { n: neg, t: net.length, y: years[k], v: (net[k] > 0 ? '+' : '') + fmt(net[k]) });
  }

  function renderSeats() {
    const a = D.monthly.ALL, ys = full(byYear(D.months, a.seats_in)), years = ys.map(r => r.year);
    const get = (key) => { const m = new Map(byYear(D.months, a[key]).map(r => [r.year, r.value])); return years.map(y => m.get(y)); };
    const seats = years.map((_, k) => get('seats_in')[k] + get('seats_out')[k]), pax = years.map((_, k) => get('in')[k] + get('out')[k]);
    chart('bar', $('#atSeats'), { title: tr('Seats on flights to and from Puerto Rico, each full year'), aria: tr('Seats and passengers by year'), labels: years.map(String),
      series: [{ color: 'var(--ch-ref)', values: seats, name: tr('Seats') }, { role: 'pr', values: pax, name: tr('Passengers') }], head: tr('Year'), format: (v) => fmt(v), axis: compact });
    const fl = years.map((_, k) => filled(pax[k], seats[k])), k = years.length - 1, best = fl.reduce((p, v, j) => (v > fl[p] ? j : p), 0);
    $('#atSeatsRead').textContent = tr('In {y}, {f} of the seats were filled; the highest share was {b} in {yb}.', { y: years[k], f: pct(fl[k]), b: pct(fl[best]), yb: years[best] });
    $('#atSeatsTable').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc_(tr('Seats, passengers and the share of seats filled by year'))}</caption><thead><tr><th scope="col">${esc_(tr('Year'))}</th><th scope="col" class="num">${esc_(tr('Seats'))}</th><th scope="col" class="num">${esc_(tr('Passengers'))}</th><th scope="col" class="num">${esc_(tr('Seats filled'))}</th><th scope="col" class="num">${esc_(tr('Flights'))}</th></tr></thead><tbody>${
      years.map((y, j) => [y, j]).reverse().map(([y, j]) => `<tr><th scope="row">${y}</th><td class="num">${fmt(seats[j])}</td><td class="num">${fmt(pax[j])}</td><td class="num">${pct(fl[j])}</td><td class="num">${fmt(get('flights_in')[j] + get('flights_out')[j])}</td></tr>`).join('')}</tbody></table>`;
  }

  function renderCargo() {
    const a = D.monthly.ALL, ci = full(byYear(D.months, a.cargo_in)), co = full(byYear(D.months, a.cargo_out)), years = ci.map(r => r.year), mlb = (v) => v / 1e6;
    chart('bar', $('#atCargo'), { title: tr('Freight and mail by air, millions of pounds, each full year'), aria: tr('Freight and mail by year'), labels: years.map(String),
      series: [{ role: 'pr', values: ci.map(r => mlb(r.value)), name: tr('Arriving') }, { color: 'var(--ch-5)', values: co.map(r => mlb(r.value)), name: tr('Leaving') }], head: tr('Year'), format: (v) => fmt(v, 1), axis: (v) => fmt(v, 0) });
    const k = years.length - 1;
    $('#atCargoRead').textContent = tr('In {y}, {i} million pounds of freight and mail arrived by air and {o} million left: about {t} metric tons both ways.', { y: years[k], i: fmt(mlb(ci[k].value), 0), o: fmt(mlb(co[k].value), 0), t: fmt((ci[k].value + co[k].value) * 0.45359237 / 1000, 0) });
  }

  function routeControls() {
    const yearLabel = (y, k) => { const n = D.months.filter(m => +m.slice(0, 4) === y).length; return n < 12 ? tr('{y} (first {n} months)', { y, n }) : String(y); };
    const lastFull = R.years.filter(y => D.months.filter(m => +m.slice(0, 4) === y).length === 12).pop();
    S.year = R.years.indexOf(lastFull);
    $('#atYear').innerHTML = R.years.map((y, k) => [y, k]).reverse().map(([y, k]) => `<option value="${k}">${esc_(yearLabel(y, k))}</option>`).join('');
    $('#atYear').value = String(S.year);
    $('#atRap').innerHTML = `<option value="ALL">${esc_(tr('Every Puerto Rico airport'))}</option>` + D.airports.filter(a => R.routes[a.code]).map(a => `<option value="${a.code}">${esc_(apName(a))}</option>`).join('');
    $('#atRegion').innerHTML = `<option value="all">${esc_(tr('Everywhere'))}</option>` + R.regions.map(r => `<option value="${r}">${esc_(tr(REGION[r]))}</option>`).join('');
    $('#atYear').onchange = (e) => { S.year = +e.target.value; S.all = false; renderRoutes(); };
    $('#atRap').onchange = (e) => { S.rap = e.target.value; S.all = false; renderRoutes(); };
    $('#atRegion').onchange = (e) => { S.region = e.target.value; S.all = false; renderRoutes(); };
  }
  const place = (code) => {
    const p = R.places[code] || [code, '', 'other'];
    return p[1] ? p[0] + ', ' + (p[2] === 'mainland' || p[2] === 'usvi' ? p[1] : tr(p[1])) : p[0];
  };
  const regionOf = (code) => (R.places[code] || [0, 0, 'other'])[2];

  function renderRoutes() {
    const rows = routeRows(R, S.rap, S.year), y = R.years[S.year], one = S.rap !== 'ALL';
    const reg = {}; rows.forEach(r => { const g = regionOf(r.other); reg[g] = (reg[g] || 0) + r.in + r.out; });
    const tot = Object.values(reg).reduce((p, q) => p + q, 0) || 1;
    $('#atRegions').innerHTML = `<table class="pm-table hc-table"><caption class="sr-only">${esc_(tr('Passengers by where the other end of the flight is, {y}', { y }))}</caption><thead><tr><th scope="col">${esc_(tr('Other end of the flight'))}</th><th scope="col" class="num">${esc_(tr('Passengers, both ways'))}</th><th scope="col" class="hc-barcell"><span class="sr-only">${esc_(tr('Chart'))}</span></th></tr></thead><tbody>${
      R.regions.filter(g => reg[g]).map(g => `<tr><th scope="row">${esc_(tr(REGION[g]))}</th><td class="num"><b>${fmt(reg[g])}</b><small>${pct(100 * reg[g] / tot)}</small></td><td class="hc-barcell"><span class="hc-bar" aria-hidden="true"><i style="width:${(100 * reg[g] / tot).toFixed(1)}%"></i></span></td></tr>`).join('')}</tbody></table>`;
    const list = rows.filter(r => S.region === 'all' || regionOf(r.other) === S.region), shown = S.all ? list : list.slice(0, 25);
    $('#atRoutes').innerHTML = list.length ? `<table class="pm-table hc-table at-routes"><caption class="sr-only">${esc_(tr('Routes of {y}, by passengers both ways', { y }))}</caption><thead><tr><th scope="col">${esc_(tr('Airport at the other end'))}</th>${one ? '' : `<th scope="col">${esc_(tr('Puerto Rico airports'))}</th>`}<th scope="col" class="num">${esc_(tr('Arriving'))}</th><th scope="col" class="num">${esc_(tr('Leaving'))}</th><th scope="col" class="num">${esc_(tr('Seats filled'))}</th><th scope="col" class="num">${esc_(tr('Flights'))}</th>${one ? `<th scope="col" class="num">${esc_(tr('Airlines'))}</th>` : ''}</tr></thead><tbody>${
      shown.map(r => `<tr><th scope="row">${esc_(place(r.other))} <small class="at-code">${esc_(r.other)}</small></th>${one ? '' : `<td>${esc_(r.from.join(', '))}</td>`}<td class="num">${fmt(r.in)}</td><td class="num">${fmt(r.out)}</td><td class="num">${pct(filled(r.in + r.out, r.seats), 0)}</td><td class="num">${fmt(r.flights)}</td>${one ? `<td class="num">${fmt(r.airlines)}</td>` : ''}</tr>`).join('')}</tbody></table>` : `<p class="pm-p">${esc_(tr('No passenger flights in that year and place.'))}</p>`;
    $('#atMore').hidden = S.all || list.length <= 25;
    $('#atMore').textContent = tr('Show all {n} routes', { n: fmt(list.length) });
    $('#atMore').onclick = () => { S.all = true; renderRoutes(); };
    $('#atRoutesRead').textContent = list.length ? tr('{n} routes with passengers in {y}. The busiest: {a}, with {p} passengers both ways.', { n: fmt(list.length), y: R.years[S.year], a: place(list[0].other), p: fmt(list[0].in + list[0].out) }) : '';
  }
})(typeof window !== 'undefined' ? window : globalThis);
