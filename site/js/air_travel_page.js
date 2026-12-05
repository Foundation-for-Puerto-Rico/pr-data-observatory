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
  const compact = (v) => new Intl.NumberFormat(loc(), { notation: 'compact', maximumFractionDigits: 1 }).format(v);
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
  /** A round top for an axis over the largest value: 1, 2 or 5 times a power of ten. */
  function niceTop(m) {
    if (!(m > 0)) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(m))), f = m / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
  }
  root.AirTravelPage = { sum12, byYear, routeRows, filled, niceTop, REGION };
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

  /** A line chart: labels on the x axis (every n-th shown), series [{cls, values, name}], values formatted by f. */
  function lineChart(el, title, labels, series, every, f, aria) {
    const W = 720, H = 300, L = 54, Rm = 14, Tp = 14, B = 30, all = series.flatMap(s => s.values).filter(v => v != null);
    const lo = Math.min(0, ...all), hi = niceTop(Math.max(...all) * 1.02), x = (k) => L + (W - L - Rm) * k / Math.max(1, labels.length - 1), y = (v) => Tp + (H - Tp - B) * (1 - (v - lo) / (hi - lo));
    const ticks = []; for (let i = 0; i <= 4; i++) ticks.push(lo + (hi - lo) * i / 4);
    const path = (vals) => { let d = '', pen = false; vals.forEach((v, k) => { if (v == null) { pen = false; return; } d += (pen ? 'L' : 'M') + x(k).toFixed(1) + ',' + y(v).toFixed(1); pen = true; }); return d; };
    el.innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(aria)}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${esc_(f(t))}</text>`).join('')}
      ${lo < 0 ? `<line x1="${L}" x2="${W - Rm}" y1="${y(0)}" y2="${y(0)}" class="at-zero"/>` : ''}
      ${labels.map((l, k) => k % every ? '' : `<text class="tick" x="${x(k)}" y="${H - 8}" text-anchor="middle">${esc_(l)}</text>`).join('')}
      ${series.map(s => `<path class="${s.cls}" d="${path(s.values)}"/>`).join('')}</svg>
      <p class="hc-key">${series.map(s => `<span><i class="${s.cls}-k"></i>${esc_(s.name)}</span>`).join('')}</p>`;
  }
  /** Bars by year, side by side for each series; negative values go below the zero line. */
  function barChart(el, title, years, series, f, aria) {
    const W = 720, H = 280, L = 54, Rm = 10, Tp = 14, B = 30, all = series.flatMap(s => s.values);
    const top = niceTop(Math.max(0, ...all)), bot = Math.min(0, ...all) < 0 ? -niceTop(-Math.min(...all)) : 0;
    const y = (v) => Tp + (H - Tp - B) * (top - v) / (top - bot), slot = (W - L - Rm) / years.length, bw = Math.max(1, slot * 0.8 / series.length);
    const ticks = []; for (let i = 0; i <= 4; i++) ticks.push(bot + (top - bot) * i / 4);
    const every = years.length > 24 ? 5 : years.length > 12 ? 2 : 1;
    el.innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(aria)}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${esc_(f(t))}</text>`).join('')}
      ${series.map((s, j) => s.values.map((v, k) => `<rect class="${s.cls}${v < 0 ? ' neg' : ''}" x="${(L + slot * k + slot * 0.1 + bw * j).toFixed(1)}" y="${Math.min(y(v), y(0)).toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.abs(y(v) - y(0)).toFixed(1)}"><title>${esc_(s.name + ', ' + years[k] + ': ' + f(v))}</title></rect>`).join('')).join('')}
      <line x1="${L}" x2="${W - Rm}" y1="${y(0)}" y2="${y(0)}" class="at-zero"/>
      ${years.map((yr, k) => (years.length - 1 - k) % every ? '' : `<text class="tick" x="${(L + slot * (k + 0.5)).toFixed(1)}" y="${H - 8}" text-anchor="middle">${yr}</text>`).join('')}</svg>
      <p class="hc-key">${series.map(s => `<span><i class="${s.cls}-k"></i>${esc_(s.name)}</span>`).join('')}</p>`;
  }
  const full = (rows) => rows.filter(r => r.months === 12);

  function renderTrend() {
    const s = D.monthly[S.ap], ap = D.airports.find(a => a.code === S.ap), where = ap ? apName(ap) : tr('Puerto Rico, every airport');
    const y12 = S.view === 'y12', k0 = y12 ? 11 : 0, months = D.months.slice(k0);
    const v = (a) => y12 ? months.map((_, j) => sum12(a, j + k0)) : a.slice(k0);
    const labels = months.map(m => m.slice(0, 4)), every = 12 * 5, first = labels.findIndex(l => +l % 5 === 0);
    const lab = labels.map((l, k) => (k - first) % every === 0 && k >= first ? l : '');
    const series = [{ cls: 'at-in', values: v(s.in), name: tr('Arriving from outside Puerto Rico') }, { cls: 'at-out', values: v(s.out), name: tr('Leaving for outside Puerto Rico') }];
    if (s.island.some(x => x > 0)) series.push({ cls: 'at-isl', values: v(s.island), name: tr('Flights within Puerto Rico') });
    lineChart($('#atTrend'), y12 ? tr('{where}: passengers in the 12 months to each month', { where }) : tr('{where}: passengers each month', { where }),
      lab.map(x => x || ''), series, 1, compact, tr('Passengers arriving and leaving by air, {a} to {b}', { a: monthName(D.months[0]), b: monthName(D.latest) }));
    // the x labels: only years ending in 0 or 5 are kept (lab is '' elsewhere)
    $('#atTrend').querySelectorAll('svg text.tick[text-anchor="middle"]').forEach(t => { if (!t.textContent) t.remove(); });
    const yrs = byYear(D.months, s.in).map((r, k) => ({ year: r.year, months: r.months, in: r.value, out: byYear(D.months, s.out)[k].value, isl: byYear(D.months, s.island)[k].value }));
    $('#atRead').textContent = ap && ap.first > D.months[0] ? tr('The first passengers of {code} in the data are of {m}.', { code: ap.code, m: monthName(ap.first) }) : '';
    $('#atYears').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc_(tr('{where}: passengers by year', { where }))}</caption><thead><tr><th scope="col">${esc_(tr('Year'))}</th><th scope="col" class="num">${esc_(tr('Arriving'))}</th><th scope="col" class="num">${esc_(tr('Leaving'))}</th><th scope="col" class="num">${esc_(tr('Arriving minus leaving'))}</th><th scope="col" class="num">${esc_(tr('Within Puerto Rico'))}</th></tr></thead><tbody>${
      yrs.slice().reverse().map(r => `<tr><th scope="row">${r.months < 12 ? esc_(tr('{y} (first {n} months)', { y: r.year, n: r.months })) : r.year}</th><td class="num">${fmt(r.in)}</td><td class="num">${fmt(r.out)}</td><td class="num">${fmt(r.in - r.out)}</td><td class="num">${fmt(r.isl)}</td></tr>`).join('')}</tbody></table>`;
  }

  function renderNet() {
    const a = D.monthly.ALL, ins = full(byYear(D.months, a.in)), outs = full(byYear(D.months, a.out)), years = ins.map(r => r.year), net = ins.map((r, k) => r.value - outs[k].value);
    barChart($('#atNet'), tr('Passengers arriving minus passengers leaving, each full year, {a} to {b}', { a: years[0], b: years[years.length - 1] }), years,
      [{ cls: 'at-net', values: net, name: tr('Arriving minus leaving') }], (v) => (v > 0 ? '+' : '') + compact(v), tr('Arriving minus leaving by year'));
    // the key: one colour for each sign of the bar (rect.at-net and rect.at-net.neg)
    $('#atNet .hc-key').innerHTML = [['at-in-k', tr('More passengers arriving than leaving')], ['at-out-k', tr('More passengers leaving than arriving')]].map(([c, n]) => `<span><i class="${c}"></i>${esc_(n)}</span>`).join('');
    const neg = net.filter(v => v < 0).length, k = net.length - 1;
    $('#atNetRead').textContent = tr('In {n} of the {t} full years, more passengers left Puerto Rico by air than arrived. In {y}, the difference was {v}.', { n: neg, t: net.length, y: years[k], v: (net[k] > 0 ? '+' : '') + fmt(net[k]) });
  }

  function renderSeats() {
    const a = D.monthly.ALL, ys = full(byYear(D.months, a.seats_in)), years = ys.map(r => r.year);
    const get = (key) => { const m = new Map(byYear(D.months, a[key]).map(r => [r.year, r.value])); return years.map(y => m.get(y)); };
    const seats = years.map((_, k) => get('seats_in')[k] + get('seats_out')[k]), pax = years.map((_, k) => get('in')[k] + get('out')[k]);
    barChart($('#atSeats'), tr('Seats on flights to and from Puerto Rico, each full year'), years, [{ cls: 'at-seat', values: seats, name: tr('Seats') }, { cls: 'at-in', values: pax, name: tr('Passengers') }], compact, tr('Seats and passengers by year'));
    const fl = years.map((_, k) => filled(pax[k], seats[k])), k = years.length - 1, best = fl.reduce((p, v, j) => (v > fl[p] ? j : p), 0);
    $('#atSeatsRead').textContent = tr('In {y}, {f} of the seats were filled; the highest share was {b} in {yb}.', { y: years[k], f: pct(fl[k]), b: pct(fl[best]), yb: years[best] });
    $('#atSeatsTable').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc_(tr('Seats, passengers and the share of seats filled by year'))}</caption><thead><tr><th scope="col">${esc_(tr('Year'))}</th><th scope="col" class="num">${esc_(tr('Seats'))}</th><th scope="col" class="num">${esc_(tr('Passengers'))}</th><th scope="col" class="num">${esc_(tr('Seats filled'))}</th><th scope="col" class="num">${esc_(tr('Flights'))}</th></tr></thead><tbody>${
      years.map((y, j) => [y, j]).reverse().map(([y, j]) => `<tr><th scope="row">${y}</th><td class="num">${fmt(seats[j])}</td><td class="num">${fmt(pax[j])}</td><td class="num">${pct(fl[j])}</td><td class="num">${fmt(get('flights_in')[j] + get('flights_out')[j])}</td></tr>`).join('')}</tbody></table>`;
  }

  function renderCargo() {
    const a = D.monthly.ALL, ci = full(byYear(D.months, a.cargo_in)), co = full(byYear(D.months, a.cargo_out)), years = ci.map(r => r.year), mlb = (v) => v / 1e6;
    barChart($('#atCargo'), tr('Freight and mail by air, millions of pounds, each full year'), years,
      [{ cls: 'at-in', values: ci.map(r => mlb(r.value)), name: tr('Arriving') }, { cls: 'at-out', values: co.map(r => mlb(r.value)), name: tr('Leaving') }], (v) => fmt(v, 0), tr('Freight and mail by year'));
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
