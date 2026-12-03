/* Visitor economy page, sections 6 and 7 (visitor-economy.html; HANDOFF decision 116).
     6 Arriving by air: data/visitor_air.json (visitor_economy.py: BTS T-100 segments that land in Puerto Rico, by month, airport and origin airport).
     7 Places to stay: data/visitor_lodging.json (the Tourism Company's room inventory of endorsed lodging, and FPR's list of non-endorsed lodging).
   Both files load after the page is ready. js/visitor_economy.js gives the number helpers (VisitorEconomy) and the tooltip (any element with data-tip). */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s), V = root.VisitorEconomy;
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const nf = (v, d = 0) => Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const AIRPORT = { SJU: 'San Juan (Luis Muñoz Marín)', BQN: 'Aguadilla (Rafael Hernández)', PSE: 'Ponce (Mercedita)', VQS: 'Vieques', CPX: 'Culebra', SIG: 'San Juan (Isla Grande)', JRV: 'Ceiba', MAZ: 'Mayagüez' };
  const CITY = { ATL: 'Atlanta', BDL: 'Hartford', BOG: 'Bogotá', BOS: 'Boston', BWI: 'Baltimore', CLT: 'Charlotte', DCA: 'Washington (Reagan)', DFW: 'Dallas-Fort Worth', EIS: 'Tortola', EWR: 'Newark', FLL: 'Fort Lauderdale',
    IAD: 'Washington (Dulles)', IAH: 'Houston', JFK: 'New York (JFK)', MAD: 'Madrid', MCO: 'Orlando', MIA: 'Miami', ORD: 'Chicago (O\'Hare)', PHL: 'Philadelphia', PTY: 'Panama City', PUJ: 'Punta Cana', RDU: 'Raleigh-Durham',
    SDQ: 'Santo Domingo', STT: 'St. Thomas', STX: 'St. Croix', TPA: 'Tampa' };

  /** One airport's (or every airport's) passengers by month: { total: [..], by: { origin: [..] } }. With all = true, flights within Puerto Rico are left out: they are not arrivals to the island. */
  function arrivals(air, code) {
    const n = air.months.length, by = {}, total = new Array(n).fill(0);
    for (const d of (code === 'ALL' ? air.airports : [code])) {
      for (const o of Object.keys(air.arrivals[d] || {})) {
        if (code === 'ALL' && o === 'PR') continue;
        const row = by[o] || (by[o] = new Array(n).fill(0));
        for (const [m, v] of air.arrivals[d][o]) { row[m] += v; total[m] += v; }
      }
    }
    return { total, by };
  }
  /** The sum of the last 12 values that end at index end (inclusive); null when there are fewer than 12. */
  const year12 = (a, end) => end < 11 ? null : a.slice(end - 11, end + 1).reduce((s, v) => s + v, 0);
  /** Lodging by municipio: [{ g, m, e, rooms, n }] (endorsed places, endorsed rooms, non-endorsed places), most endorsed rooms first. A place with no municipio is left out. */
  function byMunicipio(L) {
    const out = {};
    const row = (r) => out[r.g] || (out[r.g] = { g: r.g, m: r.m, e: 0, rooms: 0, n: 0 });
    for (const r of L.endorsed) { const x = row(r); x.e++; x.rooms += r.rooms; }
    for (const r of L.non_endorsed) if (r.g) row(r).n++;
    return Object.values(out).sort((a, b) => b.rooms - a.rooms || b.n - a.n || a.m.localeCompare(b.m));
  }
  root.VisitorPlaces = { arrivals, year12, byMunicipio, AIRPORT, CITY };
  if (!doc || !$('#vaChart')) return;

  const pct = V.pct, signed = V.signed, compact = V.compact, change = V.change;   // esc, T and fetchJson are the page's globals (js/common.js, js/i18n.js)
  const delta = (v) => v == null ? '' : `<b class="${v > 0 ? 'up' : v < 0 ? 'down' : ''}">${signed(v)}</b>`;
  const tile = (k, v, d) => `<div class="card ve-tile"><span class="k">${esc(k)}</span><span class="v">${v}</span><span class="d">${d || '&nbsp;'}</span></div>`;
  const fail = (sel) => (e) => { $(sel).innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; };
  const monthName = (ym) => { const [y, m] = ym.split('-').map(Number); return new Date(Date.UTC(y, m - 1, 15)).toLocaleDateString(loc(), { month: 'short', year: 'numeric', timeZone: 'UTC' }); };
  const start = () => { fetchJson('data/visitor_air.json').then(air, fail('#vaChart')); fetchJson('data/visitor_lodging.json').then(lodging, fail('#vlTiles')); };
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);

  /* ---- 6 arriving by air ---- */
  function air(A) {
    const sel = $('#vaAirport');
    sel.innerHTML = `<option value="ALL">${esc(T('All of Puerto Rico'))}</option>` + A.airports.map(c => `<option value="${c}">${esc(AIRPORT[c] || c)} · ${c}</option>`).join('');
    const draw = () => drawAir(A, sel.value);
    sel.onchange = draw; draw();
  }
  function drawAir(A, code) {
    const { total, by } = arrivals(A, code), n = A.months.length, last = n - 1, cur = year12(total, last), prev = year12(total, last - 12);
    const seats = (code === 'ALL' ? A.airports : [code]).reduce((s, d) => s + year12(A.seats[d], last), 0), allPax = (code === 'ALL' ? A.airports : [code]).reduce((s, d) => s + Object.values(A.arrivals[d]).reduce((q, c) => q + c.filter(x => x[0] > last - 12).reduce((z, x) => z + x[1], 0), 0), 0);
    const span = T('{a} to {b}', { a: monthName(A.months[last - 11]), b: monthName(A.months[last]) });
    $('#vaTiles').innerHTML =
      tile(T('Passengers arriving, 12 months'), compact(cur), delta(change(prev, cur)) + ' ' + esc(T('from the 12 months before'))) +
      tile(T('In {m}', { m: monthName(A.months[last]) }), compact(total[last]), delta(change(total[last - 12], total[last])) + ' ' + esc(T('from {m}', { m: monthName(A.months[last - 12]) }))) +
      tile(T('Seats filled, 12 months'), pct(seats ? allPax / seats : null, 0), esc(T('passengers for every 100 seats flown in')));
    $('#vaSpan').textContent = span;
    // the chart: one line, every month
    const W = 760, H = 250, L = 54, R = 14, T0 = 14, B = 28, ax = V.niceTop(Math.max(...total)), x = (i) => L + (W - L - R) * i / (n - 1), y = (v) => T0 + (H - T0 - B) * (1 - v / ax.top);
    let grid = ''; for (let t = 0; t <= ax.top + 1e-6; t += ax.step) grid += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${t ? compact(t) : '0'}</text>`;
    const years = A.months.map((m, i) => m.endsWith('-01') ? i : -1).filter(i => i >= 0), cw = (W - L - R) / (n - 1);
    $('#vaChart').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('Passengers arriving by air each month, {a} to {b}', { a: monthName(A.months[0]), b: monthName(A.months[last]) }))}">${grid}
      ${years.map((i, k) => k % 2 ? '' : `<text class="tick" x="${x(i)}" y="${H - 8}" text-anchor="middle">${A.months[i].slice(0, 4)}</text>`).join('')}
      <line class="base" x1="${L}" x2="${W - R}" y1="${y(0)}" y2="${y(0)}"/>
      <polyline class="ln" points="${total.map((v, i) => x(i).toFixed(1) + ',' + y(v).toFixed(1)).join(' ')}"/>
      <circle class="pt" cx="${x(last).toFixed(1)}" cy="${y(total[last]).toFixed(1)}" r="4"/>
      ${total.map((v, i) => `<rect class="hit" x="${(x(i) - cw / 2).toFixed(1)}" y="${T0}" width="${cw.toFixed(2)}" height="${H - T0 - B}" data-tip="${esc(`<b>${monthName(A.months[i])}</b><span>${T('Passengers')}<i>${nf(v)}</i></span>`)}"/>`).join('')}</svg>`;
    // where they come from, last 12 months
    const rows = Object.keys(by).map(o => ({ o, v: year12(by[o], last), p: year12(by[o], last - 12) })).filter(r => r.v > 0).sort((a, b) => (a.o === 'OTHER') - (b.o === 'OTHER') || b.v - a.v), top = Math.max(...rows.map(r => r.v)), sum = rows.reduce((s, r) => s + r.v, 0);
    const name = (o) => o === 'OTHER' ? T('Other airports') : o === 'PR' ? T('Other airports in Puerto Rico') : (CITY[o] || o) + ' · ' + o;
    $('#vaOrigins').innerHTML = `<table class="pm-table ve-jobs"><caption class="sr-only">${esc(T('Passengers arriving by origin airport, {span}', { span }))}</caption><thead><tr><th scope="col">${esc(T('Coming from'))}</th><th scope="col" class="num">${esc(T('Passengers'))}</th><th scope="col">${esc(T('Share of the passengers'))}</th><th scope="col" class="num">${esc(T('Change from the 12 months before'))}</th></tr></thead><tbody>${
      rows.map(r => `<tr><th scope="row">${esc(name(r.o))}</th><td class="num"><b>${nf(r.v)}</b></td><td class="barc"><span class="hb"><span><i class="ve-ci" style="width:${(r.v / top * 100).toFixed(1)}%"></i></span><b>${pct(r.v / sum, r.v / sum < 0.1 ? 1 : 0)}</b></span></td><td class="num">${r.p ? signed(change(r.p, r.v)) : '—'}</td></tr>`).join('')}</tbody></table>`;
  }

  /* ---- 7 places to stay ---- */
  let Ld, S = { sort: ['rooms', -1], q: '', list: 'all' };
  function lodging(L) {
    Ld = L;
    const rooms = L.endorsed.reduce((s, r) => s + r.rooms, 0), M = byMunicipio(L);
    $('#vlTiles').innerHTML = tile(T('Endorsed places to stay'), nf(L.endorsed.length), esc(T('in {n} municipios', { n: M.filter(r => r.e).length }))) + tile(T('Endorsed rooms'), nf(rooms), esc(T('inventory of {m}', { m: monthName(L.snapshot) }))) +
      tile(T('Non-endorsed places to stay'), nf(L.non_endorsed.length), esc(T('in {n} municipios', { n: M.filter(r => r.n).length }))) + tile(T('Municipios with a place on either list'), nf(M.length), esc(T('of 78')));
    const topM = M.slice(0, 10), top = topM[0].rooms;
    $('#vlTop').innerHTML = `<div class="ve-rows">${topM.map(r => `<span class="n">${esc(r.m)}</span><span class="t" data-tip="${esc(`<b>${r.m}</b><span>${T('Endorsed rooms')}<i>${nf(r.rooms)}</i></span><span>${T('Endorsed places')}<i>${nf(r.e)}</i></span><span>${T('Non-endorsed places')}<i>${nf(r.n)}</i></span>`)}"><i class="ve-ci" style="width:${(r.rooms / top * 100).toFixed(1)}%"></i></span><span class="x">${nf(r.rooms)} · ${pct(r.rooms / rooms, 0)}</span>`).join('')}</div>`;
    $('#vlQ').oninput = (e) => { S.q = e.target.value; list(); };
    $('#vlWhich').onchange = (e) => { S.list = e.target.value; list(); };
    table(); list();
  }
  function table() {
    const M = byMunicipio(Ld), [k, dir] = S.sort;
    M.sort((a, b) => k === 'm' ? dir * a.m.localeCompare(b.m, 'es') : dir * (a[k] - b[k]) || a.m.localeCompare(b.m, 'es'));
    const th = (key, label, num) => `<th scope="col"${num ? ' class="num"' : ''}${k === key ? ` aria-sort="${dir > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" data-k="${key}">${esc(label)}</button></th>`;
    $('#vlMuni').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc(T('Places to stay by municipio: select a heading to sort'))}</caption><thead><tr>${th('m', T('Municipio'))}${th('rooms', T('Endorsed rooms'), 1)}${th('e', T('Endorsed places'), 1)}${th('n', T('Non-endorsed places'), 1)}</tr></thead><tbody>${
      M.map(r => `<tr><th scope="row">${esc(r.m)}</th><td class="num">${r.rooms ? nf(r.rooms) : '—'}</td><td class="num">${r.e || '—'}</td><td class="num">${r.n || '—'}</td></tr>`).join('')}</tbody></table>`;
    $('#vlMuni').querySelectorAll('button[data-k]').forEach(b => b.onclick = () => { S.sort = [b.dataset.k, S.sort[0] === b.dataset.k ? -S.sort[1] : (b.dataset.k === 'm' ? 1 : -1)]; table(); });
  }
  function list() {
    const fold = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase(), q = fold(S.q.trim());
    const rows = (S.list === 'non' ? [] : Ld.endorsed.map(r => ({ ...r, e: 1 }))).concat(S.list === 'end' ? [] : Ld.non_endorsed.map(r => ({ ...r, e: 0 })))
      .filter(r => !q || fold(r.n).includes(q) || fold(r.m).includes(q)).sort((a, b) => a.n.localeCompare(b.n, 'es'));
    $('#vlCount').textContent = T('{n} places to stay', { n: nf(rows.length) });
    $('#vlList').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc(T('Places to stay: name, municipio, kind and rooms'))}</caption><thead><tr><th scope="col">${esc(T('Name'))}</th><th scope="col">${esc(T('Municipio'))}</th><th scope="col">${esc(T('List'))}</th><th scope="col">${esc(T('Kind'))}</th><th scope="col" class="num">${esc(T('Rooms'))}</th></tr></thead><tbody>${
      rows.map(r => `<tr><th scope="row">${esc(r.n)}</th><td>${esc(r.m || T('Not stated'))}</td><td>${esc(r.e ? T('Endorsed') : T('Non-endorsed'))}</td><td>${r.k ? esc(T(r.k)) : '—'}</td><td class="num">${r.e ? nf(r.rooms) : '—'}</td></tr>`).join('')}</tbody></table>`;
  }
})(typeof window !== 'undefined' ? window : globalThis);
