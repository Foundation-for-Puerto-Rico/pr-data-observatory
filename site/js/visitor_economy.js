/* Visitor economy page of the Knowledge Area (visitor-economy.html; HANDOFF decision 116).
   Reads data/visitor_economy.json (visitor_economy.py: the result tables of FPR's Visitor Economy Performance model, read from Microsoft Fabric) and draws
     the year's four headline figures,
     1 visitors and their spending by year, with the projection and its growth rates: the chart of the model's report, with the report's words,
     2 one year by where visitors stay,
     3 what one visitor spends on in a day,
     4 the East study (the seven tourism regions of the same section are js/visitor_regions.js),
     5 the jobs the spending supports,
     8 the contribution to GDP and GNI, only when the data file carries it (the model team holds it back).
   Sections 6 (arriving by air) and 7 (places to stay) are js/visitor_places.js.
   Every figure is the model's: the page adds only shares and the projection the model defines. It shows no change from one year to the next:
   in 2026 the model began to use observed hotel prices and better ranges of spending, so a difference between two years is not only a rise or a fall. */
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

  /** 7816819723 -> "$7.82 B", 410543631 -> "$411 M", 5655095 (no sign) -> "5.66 M". In Spanish, money is in millions, spelled out ("$7,817 millones"): "B" would be read as "billones", a million millions. */
  function compact(v, money) {
    if (v == null || !isFinite(v)) return '—';
    const a = Math.abs(v), s = money ? '$' : '';
    if (money && a >= 1e4 && loc() === 'es-PR') return a >= 1e6 ? s + nf(v / 1e6, a >= 1e8 ? 0 : 1) + ' millones' : s + nf(v / 1e3, 0) + ' mil';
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
  /** A round axis that covers max in at most n steps of 1, 2, 2.5 or 5 times a power of ten: axis(13.4e6) -> { top: 14e6, step: 2e6 }. */
  function axis(max, n = 7) {
    const raw = (max || 1) / n, p = Math.pow(10, Math.floor(Math.log10(raw))), step = [1, 2, 2.5, 5, 10].map(k => k * p).find(s => s >= raw * (1 - 1e-9));
    return { top: Math.ceil(max / step - 1e-9) * step, step };
  }
  /** A smooth line through points that never rises above or falls below them between two points (monotone cubic).
      [[x, y], ...] -> one piece for each pair of neighbours: { m: 'Mx,y' (its start), c: 'C...' (the curve to the next point) }. */
  function curve(pts) {
    const n = pts.length, f = (v) => v.toFixed(1), dx = [], sl = [], m = [];
    for (let i = 0; i < n - 1; i++) { dx[i] = pts[i + 1][0] - pts[i][0]; sl[i] = (pts[i + 1][1] - pts[i][1]) / dx[i]; }
    for (let i = 0; i < n; i++) {
      m[i] = i === 0 ? sl[0] : i === n - 1 ? sl[n - 2] : sl[i - 1] * sl[i] <= 0 ? 0 : 3 * (dx[i - 1] + dx[i]) / ((2 * dx[i] + dx[i - 1]) / sl[i - 1] + (dx[i] + 2 * dx[i - 1]) / sl[i]);
    }
    return pts.slice(0, -1).map((p, i) => {
      const q = pts[i + 1], h = dx[i] / 3;
      return { m: 'M' + f(p[0]) + ',' + f(p[1]), c: `C${f(p[0] + h)},${f(p[1] + m[i] * h)} ${f(q[0] - h)},${f(q[1] - m[i + 1] * h)} ${f(q[0])},${f(q[1])}` };
    });
  }
  root.VisitorEconomy = { compact, change, pct, signed, project, shares, daily, niceTop, axis, curve, CAT, METRIC };
  if (!doc || !$('#veTiles')) return;

  let D, S = { year: null, gv: 0.04, gs: 0.05 };
  const fmtBy = (kind, v) => v == null ? '—' : kind === 'n' ? nf(v) : kind === '%' ? pct(v) : kind === '$2' ? '$' + nf(v, 2) : '$' + nf(v);
  const kindOf = (cube, y) => cube.kind[y] === 'projected';
  const badge = (on) => on ? `<span class="ve-badge">${esc(T('projection'))}</span>` : '';
  /* for js/visitor_regions.js: the charts it shares with sections 2 and 4, and the year chosen (it also hears the event 've:year') */
  Object.assign(root.VisitorEconomy, { ui: { split, tile, matrix, badge, cite, citeDate }, year: () => S.year });

  root.VisitorEconomy.ready = fetchJson('data/visitor_economy.json').then((d) => {
    D = d; S.year = String(d.annual.years[d.annual.years.length - 1]);
    if (d.trend.growth_visitors.indexOf(S.gv) < 0) S.gv = d.trend.growth_visitors[0];
    if (d.trend.growth_spend.indexOf(S.gs) < 0) S.gs = d.trend.growth_spend[0];
    controls(); render(); tips(); openEast(); root.addEventListener('hashchange', openEast);
    return d;
  }, (e) => { $('#veTiles').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });

  function seg(id, label, options, value, on) {
    const el = $(id);
    el.innerHTML = `<span class="ve-ctl"><span>${esc(label)}</span><span class="ve-seg" role="group" aria-label="${esc(label)}">${options.map(([v, l]) => `<button type="button" data-v="${v}" aria-pressed="${String(v) === String(value)}">${l}</button>`).join('')}</span></span>`;
    el.querySelectorAll('button').forEach(b => b.onclick = () => { el.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); on(b.dataset.v); });
  }
  function controls() {
    const yrs = D.annual.years.map(y => [y, y + (kindOf(D.annual, y) ? ' · ' + esc(T('projection')) : '')]);
    seg('#veYear', T('Year'), yrs, S.year, (v) => { S.year = v; render(); doc.dispatchEvent(new root.CustomEvent('ve:year', { detail: v })); });
    const span = { a: D.trend.base[0] + 1, b: D.trend.to };   // the report's two selectors, with their titles
    seg('#veGs', T('Visitor spend growth a year, {a} to {b}', span), D.trend.growth_spend.map(r => [r, pct(r, 0)]), S.gs, (v) => { S.gs = +v; renderTrend(); });
    seg('#veGv', T('Overnight visitor growth a year, {a} to {b}', span), D.trend.growth_visitors.map(r => [r, pct(r, 0)]), S.gv, (v) => { S.gv = +v; renderTrend(); });
  }
  function render() { renderCite(); renderTiles(); renderTrend(); renderStay(); renderSpend(); renderRegion(); renderJobs(); renderGdp(); }

  /* ---- how to cite: the model, the year chosen and if it is a projection, the day the model was read, and the public address ---- */
  const PAGE_URL = 'https://observatory.foundationpr.org/visitor-economy.html';
  function citeWhat(cube, y) { return kindOf(cube, y) ? T('{y} projection', { y }) : T('{y} estimate', { y }); }
  function citeDate(iso) { return new Date(iso + 'T12:00:00').toLocaleDateString(loc(), { year: 'numeric', month: 'long', day: 'numeric' }); }
  /** One citation with its button: text is the citation without the address, hash the section it opens, note what it covers. */
  function cite(box, head, text, hash, note) {
    const url = PAGE_URL + hash;
    box.innerHTML = `<b>${esc(head)}</b> <span>${esc(text)} <a href="${url}">${url}</a></span> <button type="button">${esc(T('Copy the citation'))}</button> <span role="status"></span>${note ? `<br>${esc(note)}` : ''}`;
    box.querySelector('button').onclick = () => {
      const say = (m) => { box.querySelector('[role=status]').textContent = m; };
      (root.navigator.clipboard ? root.navigator.clipboard.writeText(text + ' ' + url) : Promise.reject()).then(() => say(T('Citation copied.')), () => say(T('This browser did not allow the copy: select the text instead.')));
    };
  }
  function renderCite() {
    const y = S.year;
    $('#veRead').textContent = T('The model is updated every month. The figures for Puerto Rico on this page were read from it on {date}.', { date: citeDate(D.read) });
    cite($('#veCite'), T('How to cite these figures.'), T('Foundation for Puerto Rico, Visitor Economy Performance model, {what} (draft), model results of {date}. PR Data Observatory.', { what: citeWhat(D.annual, y), date: citeDate(D.read) }), '');
    cite($('#veRegCite'), T('How to cite the East study.'), T('Foundation for Puerto Rico, Visitor Economy Performance model, East study, {what} (draft), model results of {date}. PR Data Observatory.', { what: citeWhat(D.region, y), date: citeDate(D.read) }), '#east',
      T('It covers the figures of the East study only, not the estimate by region.'));
  }

  /* the citation of the East study links to it: go there again once the sections above it are drawn */
  function openEast() { if (root.location.hash === '#east') $('#east').scrollIntoView(); }

  /* ---- headline tiles ---- */
  function spark(series, mark) {
    const W = 200, H = 34, vs = series.map(p => p[1]), lo = Math.min(...vs), hi = Math.max(...vs);
    const x = (k) => 4 + (W - 8) * k / (series.length - 1), y = (v) => 4 + (H - 8) * (1 - (v - lo) / ((hi - lo) || 1));
    const k = series.findIndex(p => p[0] === mark);
    return `<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true"><polyline class="sp" points="${series.map((p, i) => x(i).toFixed(1) + ',' + y(p[1]).toFixed(1)).join(' ')}"/>${k < 0 ? '' : `<circle class="sp-now" cx="${x(k).toFixed(1)}" cy="${y(series[k][1]).toFixed(1)}" r="3.5"/>`}</svg>`;
  }
  function tile(label, value, extra) {
    return `<div class="card ve-tile"><span class="k">${esc(label)}</span><span class="v">${value}</span>${extra || ''}</div>`;
  }
  function renderTiles() {
    const A = D.annual, y = S.year, v = A.values[y], tot = (o, m) => (o[m] || {}).TOTAL;
    const all = D.trend.actual.concat([D.trend.base]), upTo = all.filter(r => r[0] <= +y);
    $('#veTilesTitle').innerHTML = esc(T('Puerto Rico, {y}', { y })) + badge(kindOf(A, y));
    $('#veTiles').innerHTML =
      tile(T('Visitor spending'), compact(tot(v, 'visitor_spend_total'), true), spark(upTo.map(r => [r[0], r[2]]), +y)) +
      tile(T('Overnight visitors (non-residents)'), compact(tot(v, 'unique_visitors')), spark(upTo.map(r => [r[0], r[1]]), +y)) +
      tile(T('Visitor nights'), compact(tot(v, 'total_unique_visitor_nights'))) +
      tile(T('Spending per overnight visitor per day'), '$' + nf(daily(A, y)));
    const s = shares(A, y, 'visitor_spend_total');
    $('#veNow').textContent = T('In {y}, {n} overnight visitors, with cruise passengers, spent {s} in Puerto Rico. The group that spent the most: {c}, with {a} of every 100 dollars.',
      { y, n: compact(tot(v, 'unique_visitors')), s: compact(tot(v, 'visitor_spend_total'), true), a: nf(s[0][2] * 100), c: T(CAT[s[0][0]]).toLowerCase() }) + (kindOf(A, y) ? ' ' + T('The year is a projection: part of it is measured and the rest is estimated.') : '');
  }

  /* ---- 1 the trend: the chart of the model's report (page "Visitors & Spend Trend"), with the report's words ---- */
  function renderTrend() {
    const tr = D.trend, base = tr.base, act = tr.actual;
    const pv = project(base[0], base[1], S.gv, tr.to), ps = project(base[0], base[2], S.gs, tr.to);
    const rows = act.map(r => ({ y: r[0], v: r[1], s: r[2], p: false })).concat([{ y: base[0], v: base[1], s: base[2], p: true }], pv.map((r, i) => ({ y: r[0], v: r[1], s: ps[i][1], p: true })));
    const W = 900, L = 66, R = 70, T0 = 30, H = 340, n = rows.length, cw = (W - L - R) / n, floor = T0 + H, kA = act.length - 1;
    const maxV = Math.max(...tr.growth_visitors.map(g => base[1] * Math.pow(1 + g, tr.to - base[0]))), maxS = Math.max(...tr.growth_spend.map(g => base[2] * Math.pow(1 + g, tr.to - base[0])));
    const av = axis(maxV * 1.8), as = axis(maxS);   // the axes fit the highest growth option, so they do not jump when a rate is chosen; the bars keep the lower half, under the line, as in the report
    const x = (i) => L + cw * (i + .5), yv = (v) => T0 + H * (1 - v / av.top), ys = (v) => T0 + H * (1 - v / as.top);
    const ticks = (a) => { const o = []; for (let t = 0; t <= a.top + 1e-6; t += a.step) o.push(t); return o; };
    const mil = (v, d) => nf(v / 1e6, d) + 'M', bil = (v, d) => '$' + nf(v / 1e9, d) + (loc() === 'es-PR' ? '' : 'B'), dec = (a, u) => a.step % u ? 1 : 0;
    const bw = Math.min(34, cw * .68);
    const bar = (r, i) => {
      const yy = yv(r.v), h = floor - yy, rr = Math.min(4, h), inside = h >= 24;
      return `<path class="vt-bar${r.p ? ' proj' : ''}" d="M${(x(i) - bw / 2).toFixed(1)},${floor}v${-(h - rr).toFixed(1)}q0,${-rr},${rr},${-rr}h${(bw - 2 * rr).toFixed(1)}q${rr},0,${rr},${rr}v${(h - rr).toFixed(1)}z"/>` +
        `<text class="vt-bl${r.p ? ' proj' : ''}${inside ? '' : ' out'}" x="${x(i).toFixed(1)}" y="${(inside ? yy + 16 : yy - 5).toFixed(1)}" text-anchor="middle">${mil(r.v, 1)}</text>`;
    };
    const segs = curve(rows.map((r, i) => [x(i), ys(r.s)])), path = (a) => a.length ? a[0].m + a.map(s => s.c).join('') : '';
    const name = { v: T('Non-Resident Overnight Visitors'), vp: T('Non-Resident Overnight Visitors (Projection)'), s: T('Non-Resident Visitor Spending'), sp: T('Non-Resident Visitor Spending (Projection)') };
    const tip = (r) => `<b>${r.y}</b><span>${r.p ? name.vp : name.v}<i>${nf(r.v)}</i></span><span>${r.p ? name.sp : name.s}<i>${compact(r.s, true)}</i></span>`;
    const kP = rows.findIndex(r => r.p), mid = T0 + H / 2;
    const dip = (i) => i > 0 && i < n - 1 && rows[i].s < rows[i - 1].s * .8 && rows[i].s < rows[i + 1].s * .8;   // a sharp low point: its label goes under it, clear of the line
    $('#veTrend').innerHTML = `<svg viewBox="0 0 ${W} ${floor + 34}" role="img" aria-label="${esc(T('PR Visitor Economy - Overnight Visitor Arrivals & Spend') + '. ' + T('Non-Resident Overnight Visitors & Non-Resident Visitor Spending from 2014-2025 with Projections through 2030'))}">
      <rect class="vt-band" x="${(L + cw * kP).toFixed(1)}" y="${T0 - 14}" width="${(cw * (n - kP)).toFixed(1)}" height="${H + 14}" rx="6"/>
      ${ticks(av).map(t => `<line class="vt-grid" x1="${L}" x2="${W - R}" y1="${yv(t).toFixed(1)}" y2="${yv(t).toFixed(1)}"/><text class="vt-tick vis" x="${L - 8}" y="${(yv(t) + 4).toFixed(1)}" text-anchor="end">${mil(t, dec(av, 1e6))}</text>`).join('')}
      ${ticks(as).map(t => `<text class="vt-tick sp" x="${W - R + 8}" y="${(ys(t) + 4).toFixed(1)}">${bil(t, dec(as, 1e9))}</text>`).join('')}
      <text class="vt-axis vis" transform="translate(15 ${mid}) rotate(-90)" text-anchor="middle">${esc(T('Overnight Visitor Arrivals (Millions)'))}</text>
      <text class="vt-axis sp" transform="translate(${W - 10} ${mid}) rotate(-90)" text-anchor="middle">${esc(T('Non-Resident Visitor Spend ($Billions)'))}</text>
      ${rows.map(bar).join('')}<line class="vt-base" x1="${L}" x2="${W - R}" y1="${floor}" y2="${floor}"/>
      <path class="vt-ln" d="${path(segs.slice(0, kA))}"/><path class="vt-ln proj" d="${path(segs.slice(kA))}"/>
      ${rows.map((r, i) => `<circle class="vt-pt" cx="${x(i).toFixed(1)}" cy="${ys(r.s).toFixed(1)}" r="4.5"/><text class="vt-ll" x="${x(i).toFixed(1)}" y="${(ys(r.s) + (dip(i) ? 21 : -11)).toFixed(1)}" text-anchor="middle">${bil(r.s, 1)}</text>`).join('')}
      ${rows.map((r, i) => `<text class="vt-year" x="${x(i).toFixed(1)}" y="${floor + 20}" text-anchor="middle">${r.y}</text>`).join('')}
      ${rows.map((r, i) => `<rect class="hit" tabindex="0" x="${(L + cw * i).toFixed(1)}" y="${T0 - 14}" width="${cw.toFixed(1)}" height="${H + 14}" data-tip="${esc(tip(r))}"><title>${r.y}: ${nf(r.v)}; ${compact(r.s, true)}</title></rect>`).join('')}
    </svg>`;
    if (!S.seen) { S.seen = true; const box = $('#veTrend'); box.scrollLeft = box.scrollWidth; }   // on a narrow screen the chart scrolls sideways: it opens on the present and the projection
    const last = rows[n - 1], b = rows.find(r => r.y === base[0]);
    $('#veTrendRead').textContent = T('With visitors growing {gv} a year and spending {gs} a year after {y0}, {y1} would have {v} visitors and {s} in spending. In {y0} the model has {v0} and {s0}.',
      { gv: pct(S.gv, 0), gs: pct(S.gs, 0), y0: base[0], y1: last.y, v: compact(last.v), s: compact(last.s, true), v0: compact(b.v), s0: compact(b.s, true) });
    $('#veTrendTable').innerHTML = `<table class="pm-table"><caption class="sr-only">${esc(T('PR Visitor Economy - Overnight Visitor Arrivals & Spend'))}</caption><thead><tr><th scope="col">${esc(T('Year'))}</th><th scope="col" class="num">${esc(name.v)}</th><th scope="col" class="num">${esc(name.s)}</th><th scope="col">${esc(T('Kind'))}</th></tr></thead><tbody>${
      rows.map(r => `<tr><th scope="row">${r.y}</th><td class="num">${nf(r.v)}</td><td class="num">$${nf(r.s)}</td><td>${esc(r.p ? T('Projection') : T('Actual'))}</td></tr>`).join('')}</tbody></table>`;
  }

  /* ---- 2 one year, by where visitors stay ---- */
  function split(cube, year, metric, money, skip) {
    const s = shares(cube, year, metric, skip), top = Math.max(...s.map(r => r[2] || 0)) || 1;
    return `<ul class="ve-shares">${s.map(([c, v, sh]) => `<li class="ve-c${COLOR[c]}"><span class="n">${esc(T(CAT[c]))}</span><span class="t" aria-hidden="true"><i style="width:${Math.max(sh / top * 100, .6).toFixed(1)}%"></i></span><span class="x">${compact(v, money)}</span><b>${pct(sh, 0)}</b></li>`).join('')}</ul>`;
  }
  function dailyRows(cube, year) {
    const v = cube.values[year] || {}, tot = v.total_daily_spend || {}, lod = v.lodging_daily_spend || {}, oth = v.non_lodging_daily_spend || {};
    const rows = cube.categories.filter(c => c !== 'TOTAL' && tot[c] != null).map(c => [c, lod[c] || 0, oth[c] || 0, tot[c]]).sort((a, b) => b[3] - a[3]), top = Math.max(...rows.map(r => r[3]));
    return `<div class="ve-rows">${rows.map(([c, l, o, t]) => `<span class="n">${esc(T(CAT[c]))}</span><span class="t" data-tip="${esc(`<b>${T(CAT[c])}</b><span>${T('Lodging')}<i>$${nf(l)}</i></span><span>${T('Everything else')}<i>$${nf(o)}</i></span>`)}">${l ? `<i class="ve-c${COLOR[c]}" style="width:${(l / top * 100).toFixed(1)}%"></i>` : ''}<i class="ve-c${COLOR[c]} lt" style="width:${(o / top * 100).toFixed(1)}%"></i></span><span class="x">$${nf(t)}</span>`).join('')}</div>
      <p class="ve-key"><span class="ve-ci"><i></i>${esc(T('Lodging'))}</span><span class="ve-ci"><i class="lt"></i>${esc(T('Everything else'))}</span></p>`;
  }
  function matrix(cube, year, caption) {
    const cats = cube.categories, v = cube.values[year] || {};
    const head = `<tr><th scope="col">${esc(T('Figure'))}</th>${cats.map(c => `<th scope="col" class="num${c === 'TOTAL' ? ' tot' : ' ve-c' + COLOR[c]}">${c === 'TOTAL' ? '' : '<i></i>'}${esc(T(CAT[c]))}</th>`).join('')}</tr>`;
    const body = METRIC.map(([g, ms]) => {
      const rows = ms.filter(([m]) => v[m]).map(([m, label, kind]) => {
        const r = v[m], top = Math.max(...cats.filter(c => c !== 'TOTAL' && r[c] != null).map(c => r[c]));
        return `<tr><th scope="row">${esc(T(label))}</th>${cats.map(c => {
          const x = r[c];
          if (x == null) return `<td class="num na${c === 'TOTAL' ? ' tot' : ''}">—</td>`;
          return `<td class="num${c === 'TOTAL' ? ' tot' : ' ve-c' + COLOR[c]}">${fmtBy(kind, x)}${ADDS[m] && c !== 'TOTAL' ? `<span class="cb" aria-hidden="true"><i style="width:${(x / top * 100).toFixed(1)}%"></i></span>` : ''}</td>`;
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
  }

  /* ---- 3 what one visitor spends on in a day ---- */
  function renderSpend() {
    const Sp = D.spend, box = $('#veSpend');
    if (!Sp || !box) return;
    const k = Sp.years.length - 1, y = Sp.years[k], tot = Sp.total[k];
    const rows = Sp.categories.map(c => ({ name: c.name, v: c.daily[k] })).sort((a, b) => b.v - a.v), top = Math.max(...rows.map(r => r.v));
    $('#veSpendTitle').innerHTML = esc(T('One day of one visitor, {y}', { y })) + badge(kindOf(D.annual, String(y)));
    $('#veSpendRead').textContent = T('In {y} a visitor who stays overnight spends {t} a day. The three largest parts are {a} ({av}), {b} ({bv}) and {c} ({cv}).',
      { y, t: '$' + nf(tot), a: T(rows[0].name).toLowerCase(), av: '$' + nf(rows[0].v), b: T(rows[1].name).toLowerCase(), bv: '$' + nf(rows[1].v), c: T(rows[2].name).toLowerCase(), cv: '$' + nf(rows[2].v) });
    box.innerHTML = `<table class="pm-table ve-jobs"><caption class="sr-only">${esc(T('Spending per visitor per day by category, {y}', { y }))}</caption><thead><tr><th scope="col">${esc(T('What the money goes to'))}</th><th scope="col" class="num">${esc(T('Dollars a day, {y}', { y }))}</th><th scope="col"><span class="sr-only">${esc(T('Chart'))}</span></th><th scope="col" class="num">${esc(T('Of every 100 dollars'))}</th></tr></thead><tbody>${
      rows.map(r => `<tr><th scope="row">${esc(T(r.name))}</th><td class="num"><b>$${nf(r.v, 2)}</b></td><td class="barc"><span class="hb" data-tip="${esc(`<b>${T(r.name)}</b><span>${y}<i>$${nf(r.v, 2)}</i></span>`)}"><span><i class="ve-ci" style="width:${(r.v / top * 100).toFixed(1)}%"></i></span></span></td><td class="num">${nf(r.v / tot * 100)}</td></tr>`).join('')}
      </tbody><tfoot><tr><th scope="row">${esc(T('Total'))}</th><td class="num"><b>$${nf(tot, 2)}</b></td><td></td><td class="num">100</td></tr></tfoot></table>`;
  }

  /* ---- 4 the East region ---- */
  function renderRegion() {
    const Rg = D.region, A = D.annual, y = S.year, v = Rg.values[y] || {}, tot = (o, m) => (o[m] || {}).TOTAL;
    const island = (A.values[y].visitor_spend_total || {}).TOTAL, share = tot(v, 'visitor_spend_total') / island, day = (m) => (v[m] || {}).DAY || 0, sub = (x) => `<span class="d">${esc(x)}</span>`;
    $('#veRegTitle').innerHTML = esc(T('East region, {y}', { y })) + ` <span class="vr-chip m">${esc(T('Official figures'))}</span>` + badge(kindOf(Rg, y));
    $('#veRegTiles').innerHTML =
      tile(T('Visitor spending in the East'), compact(tot(v, 'visitor_spend_total'), true)) +
      tile(T('Share of the island\'s visitor spending'), pct(share), sub(T('{v} without day visitors', { v: pct((tot(v, 'visitor_spend_total') - day('visitor_spend_total')) / island) }))) +
      tile(T('Visitors, with day visitors'), compact(tot(v, 'unique_visitors')), sub(T('{a} stay overnight and {b} come for the day', { a: compact(tot(v, 'unique_visitors') - day('unique_visitors')), b: compact(day('unique_visitors')) }))) +
      tile(T('Lodging nights'), compact(tot(v, 'lodging_demand_nights')));
    $('#veRegSplit').innerHTML = split(Rg, y, 'visitor_spend_total', true);
    const es = v.visitor_spend_total || {}, is = A.values[y].visitor_spend_total, rows = Rg.categories.filter(c => c !== 'TOTAL' && es[c] != null && is[c] != null).map(c => [c, es[c] / is[c]]).sort((a, b) => b[1] - a[1]), top = Math.max(...rows.map(r => r[1]));
    $('#veRegShare').innerHTML = `<div class="ve-rows">${rows.map(([c, s]) => `<span class="n">${esc(T(CAT[c]))}</span><span class="t" data-tip="${esc(`<b>${T(CAT[c])}</b><span>${T('East')}<i>${compact(es[c], true)}</i></span><span>${T('Puerto Rico')}<i>${compact(is[c], true)}</i></span>`)}"><i class="ve-c${COLOR[c]}" style="width:${(s / top * 100).toFixed(1)}%"></i></span><span class="x">${pct(s)}</span>`).join('')}</div>`;
    $('#veRegMatrix').innerHTML = matrix(Rg, y, T('The model by lodging type, East region, {y}', { y }));
  }

  /* ---- 5 jobs ---- */
  function renderJobs() {
    const J = D.jobs, s = J.summary, yr = D.annual.years[D.annual.years.length - 1], k = 1;
    $('#veJobsTitle').innerHTML = esc(T('Jobs supported, {y}', { y: yr })) + badge(true);
    $('#veJobTiles').innerHTML =
      tile(T('Workers supported, in all'), nf(s.total[k])) + tile(T('By visitor spending'), nf(s.visitor[k])) +
      `<div class="card ve-tile"><span class="k">${esc(T('By residents\' spending'))}</span><span class="v">${nf(s.local[k])}</span><span class="d">${esc(T('earlier estimate (2024), under review'))}</span></div>` +
      tile(T('Workers for each $1 billion visitors spend'), nf(s.per_billion[k]));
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
