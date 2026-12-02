/* Visitor economy page of the Knowledge Area (visitor-economy.html; HANDOFF decision 116).
   Reads data/visitor_economy.json (visitor_economy.py: the result tables of FPR's Visitor Economy Performance model, read from Microsoft Fabric) and draws
     the year's four headline figures,
     1 visitors and their spending by year, with the projection and its growth rates,
     2 one year by where visitors stay,
     3 what one visitor spends on in a day,
     4 the East region,
     5 the jobs the spending supports,
     8 the contribution to GDP and GNI, only when the data file carries it (the model team holds it back).
   Sections 6 (arriving by air) and 7 (places to stay) are js/visitor_places.js.
   Every figure is the model's: the page adds only shares, changes from the year before and the projection the model defines. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const nf = (v, d = 0) => Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const CAT = { HOTEL_END: 'Hotels and endorsed lodging', HOTEL_NEND: 'Non-endorsed lodging', STR: 'Short-term rentals', VFR: 'With family or friends', CRUISE: 'Cruise passengers in transit', DAY: 'Day visitors', TOTAL: 'Total' };
  const COLOR = { HOTEL_END: 1, HOTEL_NEND: 2, STR: 3, VFR: 4, CRUISE: 5, DAY: 5 };   // a colour follows the lodging type, on every chart
  const METRIC = [
    ['Visitors and nights', [['unique_visitors', 'Visitors (non-residents)', 'n'], ['lodging_demand_nights', 'Lodging nights', 'n'], ['total_unique_visitor_nights', 'Visitor nights', 'n']]],
    ['Prices and spending per day', [['adr', 'Average daily rate', '$2'], ['addon_fee_pct', 'Fees and room taxes, as a share of the rate', '%'], ['adr_adjusted', 'Rate with fees and taxes', '$2'],
      ['lodging_daily_spend', 'Spending on lodging, per visitor per day', '$2'], ['non_lodging_daily_spend', 'Other spending, per visitor per day', '$2'], ['total_daily_spend', 'Total spending, per visitor per day', '$2']]],
    ['Spending in the year', [['visitor_spend_total', 'Visitor spending', '$']]],
  ];
  const ADDS = { unique_visitors: 1, lodging_demand_nights: 1, total_unique_visitor_nights: 1, visitor_spend_total: 1 };   // rows whose cells add to the total: they get a bar

  /** 7816819723 -> "$7.82 B", 410543631 -> "$410.5 M", 5655095 (no sign) -> "5.66 M". */
  function compact(v, money) {
    if (v == null || !isFinite(v)) return '—';
    const a = Math.abs(v), s = money ? '$' : '';
    if (a >= 1e9) return s + nf(v / 1e9, 2) + ' B';
    if (a >= 1e6) return s + nf(v / 1e6, a >= 1e8 ? 0 : a >= 1e7 ? 1 : 2) + ' M';
    if (a >= 1e4) return s + nf(v / 1e3, 0) + ' K';
    return s + nf(v, money && a < 1000 ? 2 : 0);
  }
  /** Change from a to b as a share: 0.032. Null when either is missing or a is 0. */
  const change = (a, b) => a == null || b == null || !a ? null : (b - a) / a;
  const pct = (v, d = 1) => v == null || !isFinite(v) ? '—' : nf(v * 100, d) + '%';
  const signed = (v, d = 1) => v == null || !isFinite(v) ? '' : (v > 0 ? '+' : v < 0 ? '−' : '±') + nf(Math.abs(v) * 100, d) + '%';
  /** The model's projection: the base year's value grown by one rate a year, to the last year. [[year, value], ...] without the base year. */
  function project(base, value, rate, to) {
    const out = [];
    for (let y = base + 1, v = value; y <= to; y++) { v *= 1 + rate; out.push([y, v]); }
    return out;
  }
  /** Each category's part of one metric in one year, largest first: its value over the sum of the categories shown (TOTAL and the skipped ones left out). [[code, value, share], ...] */
  function shares(cube, year, metric, skip) {
    const m = (cube.values[year] || {})[metric] || {}, rows = cube.categories.filter(c => c !== 'TOTAL' && m[c] != null && !(skip && skip[c])).map(c => [c, m[c]]);
    const tot = rows.reduce((s, r) => s + r[1], 0);
    return rows.map(([c, v]) => [c, v, tot ? v / tot : null]).sort((a, b) => b[1] - a[1]);
  }
  /** Spending per overnight visitor per day: the year's spending, without that of cruise passengers and day visitors (they have no nights), divided by its visitor nights. */
  function daily(cube, year) {
    const v = cube.values[year] || {}, sp = v.visitor_spend_total || {}, n = (v.total_unique_visitor_nights || {}).TOTAL;
    return sp.TOTAL && n ? (sp.TOTAL - (sp.CRUISE || 0) - (sp.DAY || 0)) / n : null;
  }
  const NO_NIGHTS = { CRUISE: 1, DAY: 1 };
  /** A round top for an axis and its step: niceTop(6.6e6) -> { top: 8e6, step: 2e6 }. */
  function niceTop(max) {
    const p = Math.pow(10, Math.floor(Math.log10(max || 1))), f = max / p, step = f <= 2 ? 0.5 * p : f <= 5 ? p : 2 * p;
    return { top: Math.ceil(max / step) * step, step };
  }
  root.VisitorEconomy = { compact, change, pct, signed, project, shares, daily, niceTop, CAT, METRIC };
  if (!doc || !$('#veTiles')) return;

  let D, S = { year: null, gv: 0.04, gs: 0.05 };
  const fmtBy = (kind, v) => v == null ? '—' : kind === 'n' ? nf(v) : kind === '%' ? pct(v) : kind === '$2' ? '$' + nf(v, 2) : '$' + nf(v);
  const kindOf = (cube, y) => cube.kind[y] === 'projected';
  const badge = (on) => on ? `<span class="ve-badge">${esc(T('projection'))}</span>` : '';
  const delta = (v) => v == null ? '' : `<b class="${v > 0 ? 'up' : v < 0 ? 'down' : ''}">${signed(v)}</b>`;

  fetchJson('data/visitor_economy.json').then((d) => {
    D = d; S.year = String(d.annual.years[d.annual.years.length - 1]);
    if (d.trend.growth_visitors.indexOf(S.gv) < 0) S.gv = d.trend.growth_visitors[0];
    if (d.trend.growth_spend.indexOf(S.gs) < 0) S.gs = d.trend.growth_spend[0];
    controls(); render(); tips();
  }, (e) => { $('#veTiles').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });

  function seg(id, label, options, value, on) {
    const el = $(id);
    el.innerHTML = `<span class="ve-ctl"><span>${esc(label)}</span><span class="ve-seg" role="group" aria-label="${esc(label)}">${options.map(([v, l]) => `<button type="button" data-v="${v}" aria-pressed="${String(v) === String(value)}">${l}</button>`).join('')}</span></span>`;
    el.querySelectorAll('button').forEach(b => b.onclick = () => { el.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); on(b.dataset.v); });
  }
  function controls() {
    const yrs = D.annual.years.map(y => [y, y + (kindOf(D.annual, y) ? ' · ' + esc(T('projection')) : '')]);
    seg('#veYear', T('Year'), yrs, S.year, (v) => { S.year = v; render(); });
    seg('#veGv', T('Visitors grow each year by'), D.trend.growth_visitors.map(r => [r, pct(r, 0)]), S.gv, (v) => { S.gv = +v; renderTrend(); });
    seg('#veGs', T('Spending grows each year by'), D.trend.growth_spend.map(r => [r, pct(r, 0)]), S.gs, (v) => { S.gs = +v; renderTrend(); });
  }
  function render() { renderTiles(); renderTrend(); renderStay(); renderSpend(); renderRegion(); renderJobs(); renderGdp(); }

  /* ---- headline tiles ---- */
  function spark(series, mark) {
    const W = 200, H = 34, vs = series.map(p => p[1]), lo = Math.min(...vs), hi = Math.max(...vs);
    const x = (k) => 4 + (W - 8) * k / (series.length - 1), y = (v) => 4 + (H - 8) * (1 - (v - lo) / ((hi - lo) || 1));
    const k = series.findIndex(p => p[0] === mark);
    return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><polyline class="sp" points="${series.map((p, i) => x(i).toFixed(1) + ',' + y(p[1]).toFixed(1)).join(' ')}"/>${k < 0 ? '' : `<circle class="sp-now" cx="${x(k).toFixed(1)}" cy="${y(series[k][1]).toFixed(1)}" r="3.5"/>`}</svg>`;
  }
  function tile(label, value, was, prevYear, extra) {
    return `<div class="card ve-tile"><span class="k">${esc(label)}</span><span class="v">${value}</span><span class="d">${was == null ? '&nbsp;' : delta(was) + ' ' + esc(T('from {y}', { y: prevYear }))}</span>${extra || ''}</div>`;
  }
  function renderTiles() {
    const A = D.annual, y = S.year, p = String(+y - 1), v = A.values[y], w = A.values[p] || {}, tot = (o, m) => (o[m] || {}).TOTAL;
    const all = D.trend.actual.concat([D.trend.base]), upTo = all.filter(r => r[0] <= +y);
    $('#veTilesTitle').innerHTML = esc(T('Puerto Rico, {y}', { y })) + badge(kindOf(A, y));
    $('#veTiles').innerHTML =
      tile(T('Visitor spending'), compact(tot(v, 'visitor_spend_total'), true), change(tot(w, 'visitor_spend_total'), tot(v, 'visitor_spend_total')), p, spark(upTo.map(r => [r[0], r[2]]), +y)) +
      tile(T('Overnight visitors (non-residents)'), compact(tot(v, 'unique_visitors')), change(tot(w, 'unique_visitors'), tot(v, 'unique_visitors')), p, spark(upTo.map(r => [r[0], r[1]]), +y)) +
      tile(T('Visitor nights'), compact(tot(v, 'total_unique_visitor_nights')), change(tot(w, 'total_unique_visitor_nights'), tot(v, 'total_unique_visitor_nights')), p) +
      tile(T('Spending per overnight visitor per day'), '$' + nf(daily(A, y)), change(daily(A, p), daily(A, y)), p);
    const s = shares(A, y, 'visitor_spend_total');
    $('#veNow').textContent = T('In {y}, {n} overnight visitors, with cruise passengers, spent {s} in Puerto Rico. The group that spent the most: {c}, with {a} of every 100 dollars.',
      { y, n: compact(tot(v, 'unique_visitors')), s: compact(tot(v, 'visitor_spend_total'), true), a: nf(s[0][2] * 100), c: T(CAT[s[0][0]]).toLowerCase() }) + (kindOf(A, y) ? ' ' + T('The year is a projection: part of it is measured and the rest is estimated.') : '');
  }

  /* ---- 1 the trend: two charts, one time axis ---- */
  function renderTrend() {
    const tr = D.trend, base = tr.base, act = tr.actual;
    const pv = project(base[0], base[1], S.gv, tr.to), ps = project(base[0], base[2], S.gs, tr.to);
    const rows = act.map(r => ({ y: r[0], v: r[1], s: r[2], p: false })).concat([{ y: base[0], v: base[1], s: base[2], p: true }], pv.map((r, i) => ({ y: r[0], v: r[1], s: ps[i][1], p: true })));
    const W = 760, L = 54, R = 16, H1 = 190, H2 = 190, G = 44, T0 = 26, n = rows.length, cw = (W - L - R) / n;
    const maxV = Math.max(...D.trend.growth_visitors.map(g => base[1] * Math.pow(1 + g, tr.to - base[0]))), maxS = Math.max(...D.trend.growth_spend.map(g => base[2] * Math.pow(1 + g, tr.to - base[0])));
    const av = niceTop(maxV), as = niceTop(maxS);   // the axes fit the highest growth option, so they do not jump when a rate is chosen
    const x = (i) => L + cw * (i + .5), y1 = (v) => T0 + H1 * (1 - v / av.top), top2 = T0 + H1 + G, y2 = (v) => top2 + H2 * (1 - v / as.top);
    const ticks = (a) => { const o = []; for (let t = 0; t <= a.top + 1e-6; t += a.step) o.push(t); return o; };
    const bw = Math.min(26, cw * .62), lineOf = (rs) => rs.map(r => x(rows.indexOf(r)).toFixed(1) + ',' + y2(r.s).toFixed(1)).join(' ');
    const actual = rows.filter(r => !r.p), proj = [actual[actual.length - 1]].concat(rows.filter(r => r.p));
    const bar = (r, i) => { const yy = y1(r.v), h = T0 + H1 - yy, rr = Math.min(4, h); return `<path class="bar${r.p ? ' proj' : ''}" d="M${(x(i) - bw / 2).toFixed(1)},${T0 + H1}v${-(h - rr).toFixed(1)}q0,${-rr},${rr},${-rr}h${(bw - 2 * rr).toFixed(1)}q${rr},0,${rr},${rr}v${(h - rr).toFixed(1)}z"/>`; };
    const k20 = rows.findIndex(r => r.y === 2020), kM = rows.findIndex(r => r.y === 2024);
    const tip = (r) => `<b>${r.y}${r.p ? ' · ' + T('projection') : ''}</b><span>${T('Visitors')}<i>${nf(r.v)}</i></span><span>${T('Spending')}<i>${compact(r.s, true)}</i></span>`;
    $('#veTrend').innerHTML = `<svg viewBox="0 0 ${W} ${T0 + H1 + G + H2 + 30}" role="img" aria-label="${esc(T('Overnight visitors and visitor spending in Puerto Rico by year, {a} to {b}, with the projection from {p}', { a: rows[0].y, b: tr.to, p: base[0] }))}">
      <text class="ttl" x="${L}" y="14">${esc(T('Overnight visitors (non-residents)'))}</text><text class="ttl" x="${L}" y="${top2 - 12}">${esc(T('Visitor spending'))}</text>
      ${ticks(av).map(t => `<line class="grid" x1="${L}" x2="${W - R}" y1="${y1(t)}" y2="${y1(t)}"/><text class="tick" x="${L - 6}" y="${y1(t) + 4}" text-anchor="end">${t ? compact(t) : '0'}</text>`).join('')}
      ${ticks(as).map(t => `<line class="grid" x1="${L}" x2="${W - R}" y1="${y2(t)}" y2="${y2(t)}"/><text class="tick" x="${L - 6}" y="${y2(t) + 4}" text-anchor="end">${t ? '$' + nf(t / 1e9, 0) + ' B' : '0'}</text>`).join('')}
      ${kM < 0 ? '' : `<line class="annl" x1="${L + cw * kM}" x2="${L + cw * kM}" y1="${T0 - 6}" y2="${top2 + H2}"/><text class="ann" x="${L + cw * kM + 5}" y="${T0 + 4}">${esc(T('FPR model from {y}', { y: 2024 }))}</text>`}
      ${k20 < 1 ? '' : `<text class="ann" x="${x(k20)}" y="${y1(Math.max(rows[k20 - 1].v, rows[k20 + 1].v)) - 8}" text-anchor="middle">${esc(T('pandemic'))}</text>`}
      ${rows.map(bar).join('')}<line class="base" x1="${L}" x2="${W - R}" y1="${T0 + H1}" y2="${T0 + H1}"/><line class="base" x1="${L}" x2="${W - R}" y1="${top2 + H2}" y2="${top2 + H2}"/>
      <polyline class="ln" points="${lineOf(actual)}"/><polyline class="ln proj" points="${lineOf(proj)}"/>
      ${rows.map((r, i) => `<circle class="pt${r.p ? ' proj' : ''}" cx="${x(i).toFixed(1)}" cy="${y2(r.s).toFixed(1)}" r="4"/>`).join('')}
      ${rows.map((r, i) => i % 2 && n > 12 ? '' : `<text class="tick" x="${x(i).toFixed(1)}" y="${top2 + H2 + 18}" text-anchor="middle">${r.y}</text>`).join('')}
      ${rows.map((r, i) => `<rect class="hit" tabindex="0" x="${(L + cw * i).toFixed(1)}" y="${T0}" width="${cw.toFixed(1)}" height="${H1 + G + H2}" data-tip="${esc(tip(r))}"><title>${r.y}: ${nf(r.v)}; ${compact(r.s, true)}</title></rect>`).join('')}
    </svg>`;
    const last = rows[n - 1], b = rows.find(r => r.y === base[0]);
    $('#veTrendRead').textContent = T('With visitors growing {gv} a year and spending {gs} a year after {y0}, {y1} would have {v} visitors and {s} in spending. In {y0} the model has {v0} and {s0}.',
      { gv: pct(S.gv, 0), gs: pct(S.gs, 0), y0: base[0], y1: last.y, v: compact(last.v), s: compact(last.s, true), v0: compact(b.v), s0: compact(b.s, true) });
    $('#veTrendTable').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc(T('Overnight visitors and visitor spending by year'))}</caption><thead><tr><th scope="col">${esc(T('Year'))}</th><th scope="col" class="num">${esc(T('Overnight visitors (non-residents)'))}</th><th scope="col" class="num">${esc(T('Visitor spending'))}</th><th scope="col">${esc(T('Kind'))}</th></tr></thead><tbody>${
      rows.map(r => `<tr><th scope="row">${r.y}</th><td class="num">${nf(r.v)}</td><td class="num">$${nf(r.s)}</td><td>${esc(r.p ? T('Projection') : r.y < 2024 ? T('Earlier estimate') : T('FPR model'))}</td></tr>`).join('')}</tbody></table>`;
  }

  /* ---- 2 one year, by where visitors stay ---- */
  function split(cube, year, metric, money, skip) {
    const s = shares(cube, year, metric, skip);
    return `<div class="ve-split" role="img" aria-label="${esc(s.map(r => T(CAT[r[0]]) + ' ' + pct(r[2], 0)).join(', '))}">${s.map(([c, v, sh]) =>
      `<span class="ve-c${COLOR[c]}${COLOR[c] === 4 || COLOR[c] === 3 || COLOR[c] === 5 ? ' dk' : ''}" style="flex:${Math.max(sh, .004).toFixed(4)}" data-tip="${esc(`<b>${T(CAT[c])}</b><span>${compact(v, money)}<i>${pct(sh)}</i></span>`)}">${sh >= .07 ? pct(sh, 0) : ''}</span>`).join('')}</div>
      <ul class="ve-legend">${s.map(([c, v, sh]) => `<li class="ve-c${COLOR[c]}"><i></i><span>${esc(T(CAT[c]))}</span><b>${compact(v, money)} · ${pct(sh, 0)}</b></li>`).join('')}</ul>`;
  }
  function dailyRows(cube, year) {
    const v = cube.values[year] || {}, tot = v.total_daily_spend || {}, lod = v.lodging_daily_spend || {}, oth = v.non_lodging_daily_spend || {};
    const rows = cube.categories.filter(c => c !== 'TOTAL' && tot[c] != null).map(c => [c, lod[c] || 0, oth[c] || 0, tot[c]]).sort((a, b) => b[3] - a[3]), top = Math.max(...rows.map(r => r[3]));
    return `<div class="ve-rows">${rows.map(([c, l, o, t]) => `<span class="n">${esc(T(CAT[c]))}</span><span class="t" data-tip="${esc(`<b>${T(CAT[c])}</b><span>${T('Lodging')}<i>$${nf(l)}</i></span><span>${T('Everything else')}<i>$${nf(o)}</i></span>`)}">${l ? `<i class="ve-c${COLOR[c]}" style="width:${(l / top * 100).toFixed(1)}%"></i>` : ''}<i class="ve-c${COLOR[c]} lt" style="width:${(o / top * 100).toFixed(1)}%"></i></span><span class="x">$${nf(t)}</span>`).join('')}</div>
      <p class="ve-key"><span class="ve-ci"><i></i>${esc(T('Lodging'))}</span><span class="ve-ci"><i class="lt"></i>${esc(T('Everything else'))}</span></p>`;
  }
  function matrix(cube, year, caption) {
    const cats = cube.categories, v = cube.values[year] || {}, w = cube.values[String(+year - 1)] || {};
    const head = `<tr><th scope="col">${esc(T('Figure'))}</th>${cats.map(c => `<th scope="col" class="num${c === 'TOTAL' ? ' tot' : ' ve-c' + COLOR[c]}">${c === 'TOTAL' ? '' : '<i></i>'}${esc(T(CAT[c]))}</th>`).join('')}</tr>`;
    const body = METRIC.map(([g, ms]) => {
      const rows = ms.filter(([m]) => v[m]).map(([m, label, kind]) => {
        const r = v[m], top = Math.max(...cats.filter(c => c !== 'TOTAL' && r[c] != null).map(c => r[c]));
        return `<tr><th scope="row">${esc(T(label))}</th>${cats.map(c => {
          const x = r[c], ch = change((w[m] || {})[c], x);
          if (x == null) return `<td class="num na${c === 'TOTAL' ? ' tot' : ''}">—</td>`;
          return `<td class="num${c === 'TOTAL' ? ' tot' : ' ve-c' + COLOR[c]}">${fmtBy(kind, x)}${ch == null || kind === '%' ? '' : `<small>${signed(ch)}</small>`}${ADDS[m] && c !== 'TOTAL' ? `<span class="cb" aria-hidden="true"><i style="width:${(x / top * 100).toFixed(1)}%"></i></span>` : ''}</td>`;
        }).join('')}</tr>`;
      }).join('');
      return rows ? `<tr class="grp"><th scope="rowgroup" colspan="${cats.length + 1}">${esc(T(g))}</th></tr>` + rows : '';
    }).join('');
    return `<table class="pm-table ve-matrix"><caption class="sr-only">${esc(caption)}</caption><thead>${head}</thead><tbody>${body}</tbody></table>`;
  }
  function renderStay() {
    const A = D.annual, y = S.year;
    $('#veStayTitle').innerHTML = esc(T('Who spends, {y}', { y })) + badge(kindOf(A, y));
    $('#veSplit').innerHTML = split(A, y, 'visitor_spend_total', true);
    $('#veSplitV').innerHTML = split(A, y, 'unique_visitors', false, NO_NIGHTS);
    $('#veDaily').innerHTML = dailyRows(A, y);
    $('#veMatrix').innerHTML = matrix(A, y, T('The model by lodging type, Puerto Rico, {y}', { y }));
    $('#veMatrixNote').textContent = +y > A.years[0] ? T('The small figure under each value is the change from {y}.', { y: +y - 1 }) : '';
  }

  /* ---- 3 what one visitor spends on in a day ---- */
  function renderSpend() {
    const Sp = D.spend, box = $('#veSpend');
    if (!Sp || !box) return;
    const k = Sp.years.length - 1, y = Sp.years[k], p = k ? Sp.years[k - 1] : null, tot = Sp.total[k];
    const rows = Sp.categories.map(c => ({ name: c.name, v: c.daily[k], w: k ? c.daily[k - 1] : null })).sort((a, b) => b.v - a.v), top = Math.max(...rows.map(r => Math.max(r.v, r.w || 0)));
    $('#veSpendTitle').innerHTML = esc(T('One day of one visitor, {y}', { y })) + badge(kindOf(D.annual, String(y)));
    $('#veSpendRead').textContent = T('In {y} a visitor who stays overnight spends {t} a day. The three largest parts are {a} ({av}), {b} ({bv}) and {c} ({cv}).',
      { y, t: '$' + nf(tot), a: T(rows[0].name).toLowerCase(), av: '$' + nf(rows[0].v), b: T(rows[1].name).toLowerCase(), bv: '$' + nf(rows[1].v), c: T(rows[2].name).toLowerCase(), cv: '$' + nf(rows[2].v) });
    box.innerHTML = `<table class="pm-table ve-jobs"><caption class="sr-only">${esc(T('Spending per visitor per day by category, {y}', { y }))}</caption><thead><tr><th scope="col">${esc(T('What the money goes to'))}</th><th scope="col" class="num">${esc(T('Dollars a day, {y}', { y }))}</th><th scope="col"><span class="sr-only">${esc(T('Chart'))}</span></th><th scope="col" class="num">${esc(T('Of every 100 dollars'))}</th>${p ? `<th scope="col" class="num">${esc(T('Dollars a day, {y}', { y: p }))}</th><th scope="col" class="num">${esc(T('Change'))}</th>` : ''}</tr></thead><tbody>${
      rows.map(r => `<tr><th scope="row">${esc(T(r.name))}</th><td class="num"><b>$${nf(r.v, 2)}</b></td><td class="barc"><span class="hb" data-tip="${esc(`<b>${T(r.name)}</b><span>${y}<i>$${nf(r.v, 2)}</i></span>${p ? `<span>${p}<i>$${nf(r.w, 2)}</i></span>` : ''}`)}"><span><i class="ve-ci" style="width:${(r.v / top * 100).toFixed(1)}%"></i>${p && r.w != null ? `<em style="left:${(r.w / top * 100).toFixed(1)}%"></em>` : ''}</span></span></td><td class="num">${nf(r.v / tot * 100)}</td>${p ? `<td class="num">$${nf(r.w, 2)}</td><td class="num">${signed(change(r.w, r.v))}</td>` : ''}</tr>`).join('')}
      </tbody><tfoot><tr><th scope="row">${esc(T('Total'))}</th><td class="num"><b>$${nf(tot, 2)}</b></td><td></td><td class="num">100</td>${p ? `<td class="num">$${nf(Sp.total[k - 1], 2)}</td><td class="num">${signed(change(Sp.total[k - 1], tot))}</td>` : ''}</tr></tfoot></table>`;
    $('#veSpendKey').innerHTML = `<span class="ve-ci"><i></i>${esc(String(y))}</span>${p ? `<span><i class="ve-mark"></i>${esc(String(p))}</span>` : ''}`;
  }

  /* ---- 4 the East region ---- */
  function renderRegion() {
    const Rg = D.region, A = D.annual, y = S.year, v = Rg.values[y] || {}, w = Rg.values[String(+y - 1)] || {}, tot = (o, m) => (o[m] || {}).TOTAL, p = String(+y - 1);
    const island = (A.values[y].visitor_spend_total || {}).TOTAL, share = tot(v, 'visitor_spend_total') / island, shareP = A.values[p] ? tot(w, 'visitor_spend_total') / A.values[p].visitor_spend_total.TOTAL : null;
    $('#veRegTitle').innerHTML = esc(T('East region, {y}', { y })) + badge(kindOf(Rg, y));
    $('#veRegTiles').innerHTML =
      tile(T('Visitor spending in the East'), compact(tot(v, 'visitor_spend_total'), true), change(tot(w, 'visitor_spend_total'), tot(v, 'visitor_spend_total')), p) +
      `<div class="card ve-tile"><span class="k">${esc(T('Share of the island\'s visitor spending'))}</span><span class="v">${pct(share)}</span><span class="d">${shareP == null ? '&nbsp;' : esc(T('{v} in {y}', { v: pct(shareP), y: p }))}</span></div>` +
      tile(T('Visitors, with day visitors'), compact(tot(v, 'unique_visitors')), change(tot(w, 'unique_visitors'), tot(v, 'unique_visitors')), p) +
      tile(T('Lodging nights'), compact(tot(v, 'lodging_demand_nights')), change(tot(w, 'lodging_demand_nights'), tot(v, 'lodging_demand_nights')), p);
    $('#veRegSplit').innerHTML = split(Rg, y, 'visitor_spend_total', true);
    const es = v.visitor_spend_total || {}, is = A.values[y].visitor_spend_total, rows = Rg.categories.filter(c => c !== 'TOTAL' && es[c] != null && is[c] != null).map(c => [c, es[c] / is[c]]).sort((a, b) => b[1] - a[1]), top = Math.max(...rows.map(r => r[1]));
    $('#veRegShare').innerHTML = `<div class="ve-rows">${rows.map(([c, s]) => `<span class="n">${esc(T(CAT[c]))}</span><span class="t" data-tip="${esc(`<b>${T(CAT[c])}</b><span>${T('East')}<i>${compact(es[c], true)}</i></span><span>${T('Puerto Rico')}<i>${compact(is[c], true)}</i></span>`)}"><i class="ve-c${COLOR[c]}" style="width:${(s / top * 100).toFixed(1)}%"></i></span><span class="x">${pct(s)}</span>`).join('')}</div>`;
    $('#veRegMatrix').innerHTML = matrix(Rg, y, T('The model by lodging type, East region, {y}', { y }));
  }

  /* ---- 5 jobs ---- */
  function renderJobs() {
    const J = D.jobs, s = J.summary, yr = D.annual.years[D.annual.years.length - 1], k = 1, pj = (a) => change(a[0], a[1]);
    $('#veJobsTitle').innerHTML = esc(T('Jobs supported, {y}', { y: yr })) + badge(true);
    $('#veJobTiles').innerHTML =
      tile(T('Workers supported, in all'), nf(s.total[k]), pj(s.total), yr - 1) + tile(T('By visitor spending'), nf(s.visitor[k]), pj(s.visitor), yr - 1) +
      `<div class="card ve-tile"><span class="k">${esc(T('By residents\' spending'))}</span><span class="v">${nf(s.local[k])}</span><span class="d">${esc(T('held at the 2024 estimate'))}</span></div>` +
      tile(T('Workers for each $1 billion visitors spend'), nf(s.per_billion[k]), pj(s.per_billion), yr - 1);
    const cats = J.categories.slice().sort((a, b) => b.jobs[k] - a.jobs[k]), tj = cats.reduce((a, c) => a + c.jobs[k], 0), ts = cats.reduce((a, c) => a + c.spend[k], 0), top = Math.max(...cats.map(c => Math.max(c.jobs[k] / tj, c.spend[k] / ts)));
    const hb = (sh, cls, tip) => `<span class="hb" data-tip="${esc(tip)}"><span><i class="${cls}" style="width:${(sh / top * 100).toFixed(1)}%"></i></span><b>${pct(sh, 0)}</b></span>`;
    $('#veJobs').innerHTML = `<table class="pm-table ve-jobs"><caption class="sr-only">${esc(T('Workers supported by visitor spending, by what visitors spend on, {y}', { y: yr }))}</caption>
      <thead><tr><th scope="col">${esc(T('What visitors spend on'))}</th><th scope="col" class="num">${esc(T('Workers'))}</th><th scope="col">${esc(T('Share of the workers'))}</th><th scope="col" class="num">${esc(T('Spending'))}</th><th scope="col">${esc(T('Share of the spending'))}</th><th scope="col" class="num">${esc(T('Of each dollar, paid to workers'))}</th><th scope="col" class="num">${esc(T('Sales for each worker'))}</th></tr></thead><tbody>${
      cats.map(c => `<tr><th scope="row">${esc(T(c.name))}<small>${esc(T(c.industries))}</small></th><td class="num"><b>${nf(c.jobs[k])}</b></td><td class="barc">${hb(c.jobs[k] / tj, 've-ci', `<b>${T(c.name)}</b><span>${T('Workers')}<i>${nf(c.jobs[k])}</i></span>`)}</td>
        <td class="num">${compact(c.spend[k], true)}</td><td class="barc">${hb(c.spend[k] / ts, 've-cs', `<b>${T(c.name)}</b><span>${T('Spending')}<i>${compact(c.spend[k], true)}</i></span>`)}</td><td class="num">${pct(c.labor_share)}</td><td class="num">$${nf(c.sales_per_worker)}</td></tr>`).join('')}</tbody></table>`;
    const types = [...new Set(J.multipliers.map(m => m.type))], W = 720, L = 290, R = 50, rowH = 46, H = 34 + rowH * types.length + 26, ax = niceTop(Math.max(...J.multipliers.map(m => m.jobs))), x = (v) => L + (W - L - R) * v / ax.top;
    const lab = { 'Type I': 'With the suppliers of those businesses', 'Type SAM': 'With suppliers and what workers spend' };
    let tk = ''; for (let t = 0; t <= ax.top + 1; t += ax.step) tk += `<line class="grid" stroke="var(--ws-n-line2)" x1="${x(t)}" x2="${x(t)}" y1="24" y2="${H - 24}"/><text class="tick" x="${x(t)}" y="${H - 8}" text-anchor="middle">${t ? compact(t) : '0'}</text>`;
    $('#veMult').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('Workers supported when the suppliers and the spending of workers are counted: low, central and high estimates'))}">${tk}
      <line class="ref" x1="${x(s.total[k])}" x2="${x(s.total[k])}" y1="14" y2="${H - 24}"/><text class="tick" x="${x(s.total[k])}" y="11" text-anchor="middle">${esc(T('Direct: {n}', { n: nf(s.total[k]) }))}</text>
      ${types.map((t, i) => { const m = J.multipliers.filter(q => q.type === t), g = (c) => m.find(q => q.case === c) || m[0], lo = g('Low'), mid = g('Central'), hi = g('High'), yy = 34 + rowH * i + rowH / 2;
        return `<text class="lab" x="${L - 12}" y="${yy + 4}" text-anchor="end">${esc(T(lab[t] || t))}</text><line class="rl" x1="${x(lo.jobs)}" x2="${x(hi.jobs)}" y1="${yy}" y2="${yy}"/><circle class="rd" cx="${x(mid.jobs)}" cy="${yy}" r="7" tabindex="0" data-tip="${esc(`<b>${T(lab[t] || t)}</b><span>${T('Low')}<i>${nf(lo.jobs)}</i></span><span>${T('Central')}<i>${nf(mid.jobs)}</i></span><span>${T('High')}<i>${nf(hi.jobs)}</i></span>`)}"/><text class="val" x="${x(mid.jobs)}" y="${yy - 12}" text-anchor="middle">${nf(mid.jobs)}</text>`; }).join('')}</svg>`;
    $('#veMultTable').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc(T('Workers supported with suppliers and workers\' spending counted'))}</caption><thead><tr><th scope="col">${esc(T('What is counted'))}</th><th scope="col">${esc(T('Estimate'))}</th><th scope="col" class="num">${esc(T('Multiplier'))}</th><th scope="col" class="num">${esc(T('Workers'))}</th></tr></thead><tbody>${J.multipliers.map(m => `<tr><th scope="row">${esc(T(lab[m.type] || m.type))}</th><td>${esc(T(m.case))}</td><td class="num">${nf(m.x, 2)}</td><td class="num">${nf(m.jobs)}</td></tr>`).join('')}</tbody></table>`;
  }

  /* ---- 8 GDP and GNI: drawn only when the data file has the section ---- */
  function renderGdp() {
    const G = D.gdp_gni, sec = $('#gdp'), link = doc.querySelector('.toc a[href="#gdp"]');
    if (!sec) return;
    sec.hidden = !G; if (link) link.hidden = !G;
    if (!G) return;
    const s = G.summary, k = 1, rg = (a) => compact(a[0], true) + ' – ' + compact(a[1], true);
    $('#veGdpTiles').innerHTML =
      `<div class="card ve-tile"><span class="k">${esc(T('Contribution to GDP'))}</span><span class="v">${compact(s.gdp[k], true)}</span><span class="d">${esc(T('{v} of Puerto Rico\'s GDP', { v: pct(s.gdp_share[k]) }))}</span></div>` +
      `<div class="card ve-tile"><span class="k">${esc(T('Contribution to GNI (range)'))}</span><span class="v">${rg(s.gni[k])}</span><span class="d">${esc(T('{a} to {b} of Puerto Rico\'s GNI', { a: pct(s.gni_share[k][0]), b: pct(s.gni_share[k][1]) }))}</span></div>` +
      `<div class="card ve-tile"><span class="k">${esc(T('Sales supported (not GDP)'))}</span><span class="v">${compact(s.output[k], true)}</span><span class="d">&nbsp;</span></div>`;
    const rows = G.by_type.filter(r => !/^Total/.test(r.name)), top = Math.max(...rows.map(r => r.spend));
    $('#veGdp').innerHTML = `<table class="pm-table ve-jobs"><caption class="sr-only">${esc(T('Spending, contribution to GDP and to GNI by lodging type'))}</caption><thead><tr><th scope="col">${esc(T('Spending by'))}</th><th scope="col" class="num">${esc(T('Spending'))}</th><th scope="col">${esc(T('Of it, GDP'))}</th><th scope="col" class="num">${esc(T('Contribution to GDP'))}</th><th scope="col" class="num">${esc(T('Contribution to GNI (range)'))}</th></tr></thead><tbody>${
      rows.map(r => `<tr><th scope="row">${esc(T(r.name))}</th><td class="num">${compact(r.spend, true)}</td><td class="barc"><span class="hb"><span style="width:${(r.spend / top * 100).toFixed(1)}%;flex:none"><i class="ve-ci" style="width:${(r.gdp / r.spend * 100).toFixed(1)}%"></i></span><b>${pct(r.gdp / r.spend, 0)}</b></span></td><td class="num">${compact(r.gdp, true)}</td><td class="num">${rg(r.gni)}</td></tr>`).join('')}</tbody></table>`;
  }

  /* ---- one tooltip for every mark: pointer, touch and keyboard ---- */
  function tips() {
    const tip = doc.createElement('div'); tip.className = 've-tip'; tip.hidden = true; tip.setAttribute('role', 'status'); doc.body.appendChild(tip);
    const show = (el, ev) => {
      tip.innerHTML = el.getAttribute('data-tip'); tip.hidden = false;
      const r = el.getBoundingClientRect(), px = ev && ev.clientX != null ? ev.clientX : r.left + r.width / 2, py = ev && ev.clientY != null ? ev.clientY : r.top;
      const w = tip.offsetWidth, h = tip.offsetHeight, vw = doc.documentElement.clientWidth;
      tip.style.left = Math.max(8, Math.min(px + 14, vw - w - 8)) + root.scrollX + 'px';
      tip.style.top = Math.max(8, py - h - 12) + root.scrollY + 'px';
    };
    const main = doc.querySelector('main');
    main.addEventListener('pointermove', (e) => { const el = e.target.closest && e.target.closest('[data-tip]'); if (el) show(el, e); else tip.hidden = true; });
    main.addEventListener('pointerleave', () => { tip.hidden = true; });
    main.addEventListener('focusin', (e) => { const el = e.target.closest && e.target.closest('[data-tip]'); if (el) show(el); });
    main.addEventListener('focusout', () => { tip.hidden = true; });
    root.addEventListener('scroll', () => { tip.hidden = true; }, { passive: true });
  }
})(typeof window !== 'undefined' ? window : globalThis);
