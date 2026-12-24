/* Visitor economy page, section 4: the visitor economy by tourism region (visitor-economy.html; HANDOFF decision 117).
   Reads data/visitor_regions.json (visitor_economy.py: table ve_regions_yoy of FPR's Visitor Economy Performance model, notebook 16_ve_regions). The model splits
   the island's figures of each lodging type among the seven tourism regions by one measure of each region's size, so the regions add up to Puerto Rico.
   Draws a map of the regions shaded by the statistic chosen, the regions in order, and the profile of the region selected: its figures, who spends there,
   and what each part of the estimate rests on (model data, a proxy or an assumption).
   js/visitor_economy.js gives the number helpers, the charts shared with sections 2 and 4 (VisitorEconomy.ui), the year chosen and the tooltip (data-tip). */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s), V = root.VisitorEconomy;
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const nf = (v, d = 0) => Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const RAMP = ['#EAF4FA', '#BDE0F2', '#8FCAE8', '#5FAFDA', '#338CB3', '#205D7B'];
  /* key, name, short name, 1 when the regions add up to the island (a count or an amount) and 0 when the figure is a ratio */
  const STAT = [
    ['spend', 'Visitor spending', 'Spending', 1], ['visitors', 'Overnight visitors (non-residents)', 'Visitors', 1], ['nights', 'Visitor nights', 'Nights', 1],
    ['stay', 'Average stay, in nights', 'Average stay', 0], ['day', 'Spending per overnight visitor per day', 'Spending per day', 0],
  ];
  /* what the model splits each group by, and what that is: m model data, p a proxy, a an assumption */
  const BASIS = {
    HOTEL_END: ['Endorsed rooms in each region (Tourism Company inventory)', 'm'], HOTEL_NEND: ['Rooms of the non-endorsed places in each region (counts for 90 of 109)', 'm'],
    STR: ['Seasonal housing units in each region (Census, 2020-2024)', 'p'], VFR: ['Residents of each region (Census, 2020-2024)', 'p'],
    CRUISE: ['All in the Metro region, where the port of San Juan is', 'a'],
  };
  const KIND = { m: 'Model data', p: 'Proxy', a: 'Assumption', x: 'Missing' };

  /** One region's figures in the shape the page's helpers read: { categories, kind, values: { year: { metric: { category: value } } } }. */
  const cube = (R, id) => ({ categories: R.categories, kind: R.kind, values: R.values[id] || {} });
  /** What visitors who stay overnight spend in a region in a year: its total without the cruise passengers. */
  function overnightSpend(R, id, year) {
    const s = ((R.values[id] || {})[year] || {}).visitor_spend_total || {};
    return s.TOTAL == null ? null : s.TOTAL - (s.CRUISE || 0);
  }
  /** One statistic of one region in one year; null when the file lacks it. */
  function stat(R, id, year, key) {
    const v = (R.values[id] || {})[year] || {}, tot = (m) => (v[m] || {}).TOTAL, n = tot('total_unique_visitor_nights');
    if (key === 'spend') return tot('visitor_spend_total') == null ? null : tot('visitor_spend_total');
    if (key === 'visitors') return tot('unique_visitors') == null ? null : tot('unique_visitors');
    if (key === 'nights') return n == null ? null : n;
    if (key === 'stay') return n && tot('unique_visitors') ? n / tot('unique_visitors') : null;
    return n ? overnightSpend(R, id, year) / n : null;
  }
  /** The island's value of a statistic, from the regions: a sum, or for a ratio the ratio of the sums. */
  function island(R, year, key) {
    const sum = (f) => R.regions.reduce((s, r) => s + (f(r.id) || 0), 0), of = (k) => sum((id) => stat(R, id, year, k));
    if (key === 'stay') return of('visitors') ? of('nights') / of('visitors') : null;
    if (key === 'day') return of('nights') ? sum((id) => overnightSpend(R, id, year)) / of('nights') : null;
    return of(key);
  }
  /** The regions in order of a statistic, largest first: [{ id, v, share, cls }]. share is the region's part of the island (null for a ratio).
      cls is the shade, 0 to 5: for a count or an amount the scale starts at zero, for a ratio at the lowest region. */
  function ranked(R, year, key) {
    const adds = (STAT.find(s => s[0] === key) || [])[3], rows = R.regions.map(r => ({ id: r.id, v: stat(R, r.id, year, key) })).filter(r => r.v != null);
    const vs = rows.map(r => r.v), hi = Math.max(...vs), lo = adds ? 0 : Math.min(...vs), tot = vs.reduce((a, b) => a + b, 0);
    rows.forEach(r => { r.share = adds && tot ? r.v / tot : null; r.cls = hi > lo ? Math.min(5, Math.floor((r.v - lo) / (hi - lo) * 6)) : 5; });
    return rows.sort((a, b) => b.v - a.v);
  }
  /** A region's part of the island's spending of each group in a year: [[group, share, the region's spending], ...] in the order of the file. */
  function parts(R, id, year) {
    const mine = ((R.values[id] || {})[year] || {}).visitor_spend_total || {};
    return R.categories.filter(c => c !== 'TOTAL').map(c => {
      const all = R.regions.reduce((s, r) => s + ((((R.values[r.id] || {})[year] || {}).visitor_spend_total || {})[c] || 0), 0);
      return [c, all ? (mine[c] || 0) / all : null, mine[c] || 0];
    });
  }
  /** The two sets of figures of the East in a year: the East study (table ve_region_yoy, official) and the estimate by region (table ve_regions_yoy). D is
      data/visitor_economy.json. [{ key, study, est }, ...]; est is null for day visitors, which the estimate does not count. Every figure is the model's; only the
      shares of the island and the visitors who stay overnight (all visitors less day visitors) are worked out here. */
  function twoSets(R, D, year, id = 'reg-mar') {
    const s = D.region.values[year], e = (R.values[id] || {})[year], isl = D.annual.values[year];
    if (!s || !e || !isl) return null;
    const S = 'visitor_spend_total', U = 'unique_visitors', N = 'total_unique_visitor_nights', all = isl[S].TOTAL, night = (m) => s[m].TOTAL - (s[m].DAY || 0);
    return [
      ...D.region.categories.filter(c => c !== 'TOTAL').map(c => ({ key: c, study: s[S][c], est: c === 'DAY' ? null : e[S][c] })),
      { key: 'spend', study: s[S].TOTAL, est: e[S].TOTAL },
      { key: 'share', study: s[S].TOTAL / all, est: e[S].TOTAL / all },
      { key: 'shareNight', study: night(S) / all, est: e[S].TOTAL / all },
      { key: 'overnight', study: night(U), est: e[U].TOTAL },
      { key: 'day', study: s[U].DAY, est: null },
      { key: 'nights', study: s[N].TOTAL, est: e[N].TOTAL },
    ];
  }
  root.VisitorRegions = { stat, island, ranked, parts, cube, twoSets, STAT, BASIS };
  if (!doc || !$('#vrMap')) return;

  const pct = V.pct, compact = V.compact, CAT = V.CAT;   // esc, T and fetchJson are the page's globals (js/common.js, js/i18n.js)
  let R, D, S = { year: null, stat: 'spend', region: 'reg-mar' };
  const money = (v) => v ? compact(v, true) : '$0';
  const fmt = (key, v) => v == null ? '—' : key === 'spend' ? money(v) : key === 'stay' ? nf(v, 1) : key === 'day' ? '$' + nf(v) : compact(v);
  const full = (key, v) => v == null ? '—' : key === 'spend' ? '$' + nf(v) : key === 'stay' ? nf(v, 2) : key === 'day' ? '$' + nf(v, 2) : nf(v);
  const region = (id) => R.regions.find(r => r.id === id), name = (r) => T(r.plain) + ' · ' + r.name;

  const start = () => Promise.all([fetchJson('data/visitor_regions.json'), V.ready]).then(([d, all]) => {
    R = d; D = all; S.year = (V.year && V.year() && d.kind[V.year()]) ? V.year() : String(d.years[d.years.length - 1]);
    if (!region(S.region)) S.region = d.regions[0].id;
    const el = $('#vrStat'), label = T('Shade the map by');
    el.innerHTML = `<span class="ve-ctl"><span>${esc(label)}</span><span class="ve-seg" role="group" aria-label="${esc(label)}">${STAT.map(s => `<button type="button" data-v="${s[0]}" aria-pressed="${s[0] === S.stat}">${esc(T(s[2]))}</button>`).join('')}</span></span>`;
    el.onclick = (e) => { const b = e.target.closest('button'); if (!b) return; S.stat = b.dataset.v; el.querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b)); render(); };
    const pick = (e) => { const t = e.target.closest('[data-id]'); if (!t || (e.type === 'keydown' && e.key !== 'Enter' && e.key !== ' ')) return; e.preventDefault(); S.region = t.dataset.id; render(); const again = e.currentTarget.querySelector(`[data-id="${S.region}"]`); if (again) again.focus({ preventScroll: true }); };
    for (const id of ['#vrMap', '#vrRank']) { $(id).addEventListener('click', pick); $(id).addEventListener('keydown', pick); }
    doc.addEventListener('ve:year', (e) => { if (R.kind[e.detail]) { S.year = String(e.detail); render(); } });
    render();
  }, (e) => { $('#vrMap').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);

  function render() {
    const st = STAT.find(s => s[0] === S.stat), rows = ranked(R, S.year, S.stat), by = {};
    rows.forEach(r => { by[r.id] = r; });
    const proj = R.kind[S.year] === 'projected';
    $('#vrMapTitle').innerHTML = esc(T(st[1])) + ' · ' + esc(S.year) + V.ui.badge(proj);

    /* the map: every region shaded by the statistic, with its value written on it */
    const [W, H] = R.frame;
    const tip = (r, q) => `<b>${name(r)}</b><span>${T(st[1])}<i>${fmt(S.stat, q.v)}</i></span>${q.share == null ? '' : `<span>${T('Share of Puerto Rico')}<i>${pct(q.share)}</i></span>`}`;
    $('#vrMap').innerHTML = `<svg viewBox="-10 -10 ${W + 20} ${H + 20}" role="group" aria-label="${esc(T('Map of the seven tourism regions shaded by: {s}', { s: T(st[1]) }))}">${
      R.regions.map(r => { const q = by[r.id] || { v: null, cls: 0 }, lab = name(r) + ': ' + fmt(S.stat, q.v);
        return `<path class="vr-reg" d="${r.d}" fill="${RAMP[q.cls]}" data-id="${r.id}" tabindex="0" role="button" aria-pressed="${r.id === S.region}" aria-label="${esc(lab)}" data-tip="${esc(tip(r, q))}"/>`; }).join('')}
      <path class="vr-sel" d="${region(S.region).d}"/>
      ${R.regions.map(r => `<text class="vr-lab" x="${r.at[0]}" y="${r.at[1] - 8}" text-anchor="middle"><tspan class="n" x="${r.at[0]}">${esc(T(r.plain))}</tspan><tspan x="${r.at[0]}" dy="42">${esc(fmt(S.stat, (by[r.id] || {}).v).replace(' millones', ' M'))}</tspan></text>`).join('')}</svg>`;
    const vs = rows.map(r => r.v), lo = st[3] ? 0 : Math.min(...vs), hi = Math.max(...vs);
    $('#vrLegend').innerHTML = `<span>${esc(fmt(S.stat, lo))}</span><span class="sw">${RAMP.map(c => `<i style="background:${c}"></i>`).join('')}</span><span>${esc(fmt(S.stat, hi))}</span>`;

    /* the regions in order: each row selects its region */
    $('#vrRank').innerHTML = rows.map(q => { const r = region(q.id);
      return `<button type="button" class="vr-row" data-id="${q.id}" aria-pressed="${q.id === S.region}"><span class="n"><i style="background:${RAMP[q.cls]}"></i>${esc(name(r))}</span><span class="x">${esc(fmt(S.stat, q.v))}${q.share == null ? '' : `<small>${pct(q.share)}</small>`}</span><span class="t"><i style="width:${(q.v / hi * 100).toFixed(1)}%"></i></span></button>`; }).join('');

    /* the profile of the region selected */
    const r = region(S.region), C = cube(R, r.id), y = S.year;
    const g = (k, yr) => stat(R, r.id, yr, k), isl = (k) => island(R, y, k), sh = (yr) => g('spend', yr) / island(R, yr, 'spend');
    const cmp = (label, value, sub) => `<div class="card ve-tile"><span class="k">${esc(label)}</span><span class="v">${value}</span><span class="d">${sub}</span></div>`;
    $('#vrTitle').innerHTML = esc(name(r)) + ' · ' + esc(y) + ` <span class="vr-chip p">${esc(T('Estimate for comparing regions'))}</span>` + V.ui.badge(proj);
    const two = D && twoSets(R, D, y), of = (k) => two.find(q => q.key === k), offi = $('#vrOfficial');
    offi.hidden = !(two && r.id === 'reg-mar');
    if (!offi.hidden) offi.innerHTML = `<b>${esc(T('For the East, use the East study.'))}</b> ${esc(T('It has the official figures for {y}: {spend} of visitor spending, {share} of the island\'s. The figures below are the estimate for comparing regions.', { y, spend: compact(of('spend').study, true), share: pct(of('share').study) }))} <a href="#east">${esc(T('See the two sets side by side'))}</a>`;
    if (two) renderTwo(two, y, proj);
    $('#vrMunis').textContent = T('{n} municipios: {list}.', { n: r.municipios.length, list: r.municipios.join(', ') });
    $('#vrTiles').innerHTML =
      V.ui.tile(T('Visitor spending'), compact(g('spend', y), true)) +
      V.ui.tile(T('Share of the island\'s visitor spending'), pct(sh(y))) +
      V.ui.tile(T('Overnight visitors (non-residents)'), compact(g('visitors', y))) +
      V.ui.tile(T('Visitor nights'), compact(g('nights', y))) +
      cmp(T('Average stay, in nights'), nf(g('stay', y), 1), esc(T('Puerto Rico: {v}', { v: nf(isl('stay'), 1) }))) +
      cmp(T('Spending per overnight visitor per day'), '$' + nf(g('day', y)), esc(T('Puerto Rico: {v}', { v: '$' + nf(isl('day')) })));
    const what = proj ? T('{y} projection', { y }) : T('{y} estimate', { y });
    V.ui.cite($('#vrCite'), T('How to cite this region.'), T('Foundation for Puerto Rico, Visitor Economy Performance model, estimate by tourism region, {r}, {what} (draft), model results of {date}. PR Data Observatory.', { r: name(r), what, date: V.ui.citeDate(R.read) }), '#regions',
      r.id === 'reg-mar' ? T('It covers the estimate by region only. The official figures for the East are those of the East study below, which has its own citation.') : '');
    $('#vrSplit').innerHTML = V.ui.split(C, y, 'visitor_spend_total', true);

    /* what each part of the estimate rests on */
    const ps = parts(R, r.id, y), top = Math.max(...ps.map(q => q[1] || 0)) || 1;
    const chip = (k) => `<span class="vr-chip ${k}">${esc(T(KIND[k]))}</span>`;
    $('#vrBasis').innerHTML = `<table class="pm-table ve-jobs vr-basis"><caption class="sr-only">${esc(T('What the estimate of each group rests on, {r}, {y}', { r: name(r), y }))}</caption><thead><tr><th scope="col">${esc(T('Group of visitors'))}</th><th scope="col" class="num">${esc(T('Spending in the region'))}</th><th scope="col">${esc(T('The region\'s part of Puerto Rico'))}</th><th scope="col">${esc(T('Split among the regions by'))}</th><th scope="col">${esc(T('Basis'))}</th></tr></thead><tbody>${
      ps.map(([c, s, v]) => `<tr><th scope="row">${esc(T(CAT[c]))}</th><td class="num">${money(v)}</td><td class="barc"><span class="hb" data-tip="${esc(`<b>${T(CAT[c])}</b><span>${name(r)}<i>${money(v)}</i></span><span>${T('Share of Puerto Rico')}<i>${pct(s)}</i></span>`)}"><span><i class="ve-ci" style="width:${((s || 0) / top * 100).toFixed(1)}%"></i></span><b>${pct(s)}</b></span></td><td>${esc(T(BASIS[c][0]))}</td><td>${chip(BASIS[c][1])}</td></tr>`).join('')}
      <tr><th scope="row">${esc(T('Day visitors from other regions'))}</th><td class="num na">—</td><td class="na">—</td><td>${esc(T('Not estimated: no source says how many visitors spend the day in one region and sleep in another'))}</td><td>${chip('x')}</td></tr></tbody></table>`;
    $('#vrMatrix').innerHTML = V.ui.matrix(C, y, T('The model by lodging type, {r}, {y}', { r: name(r), y }));

    /* the seven regions side by side, with the island they add up to */
    const cols = STAT.map(s => s[0]), order = ranked(R, y, 'spend'), cell = (k, v) => `<td class="num">${full(k, v)}</td>`;
    $('#vrAll').innerHTML = `<table class="pm-table vr-all"><caption class="sr-only">${esc(T('The seven tourism regions and Puerto Rico, {y}', { y }))}</caption><thead><tr><th scope="col">${esc(T('Region'))}</th>${STAT.map(s => `<th scope="col" class="num">${esc(T(s[1]))}</th>`).join('')}<th scope="col" class="num">${esc(T('Share of the island\'s visitor spending'))}</th></tr></thead><tbody>${
      order.map(q => `<tr${q.id === r.id ? ' class="sel"' : ''}><th scope="row">${esc(name(region(q.id)))}</th>${cols.map(k => cell(k, stat(R, q.id, y, k))).join('')}<td class="num">${pct(q.share)}</td></tr>`).join('')}</tbody>
      <tfoot><tr><th scope="row">${esc(T('Puerto Rico'))}</th>${cols.map(k => cell(k, isl(k))).join('')}<td class="num">${pct(1)}</td></tr></tfoot></table>`;
  }

  /* the East's two sets of figures side by side: spending by group first, then what they add up to */
  function renderTwo(two, y, proj) {
    const NAME = { spend: 'Visitor spending', share: 'Share of the island\'s visitor spending', shareNight: 'The same share, without day visitors', overnight: 'Overnight visitors (non-residents)', day: 'Day visitors', nights: 'Visitor nights' };
    const isShare = (k) => k === 'share' || k === 'shareNight', usd = (k) => k === 'spend' || CAT[k];
    const amount = (v, on) => compact(v, on).replace(/\u00a0/g, ' ');   // on a phone the unit goes to a second line
    const show = (k, v) => v == null ? esc(T('not counted')) : isShare(k) ? pct(v) : amount(v, !!usd(k));
    const diff = (q) => { const d = q.study - (q.est || 0), sg = d < 0 ? '−' : '+'; return isShare(q.key) ? T('{v} points', { v: sg + nf(Math.abs(d) * 100, 1) }) : sg + amount(Math.abs(d), !!usd(q.key)); };
    const row = (q) => `<tr${q.key === 'spend' ? ' class="sel"' : ''}><th scope="row">${esc(T(CAT[q.key] || NAME[q.key]))}</th><td class="num">${show(q.key, q.study)}</td><td class="num${q.est == null ? ' na' : ''}">${show(q.key, q.est)}</td><td class="num">${esc(diff(q))}</td></tr>`;
    const head = (label) => `<tr class="vr-grp"><th scope="rowgroup" colspan="4">${esc(T(label))}</th></tr>`;
    $('#vrTwoTitle').innerHTML = esc(T('The two sets of figures of the East, {y}', { y })) + V.ui.badge(proj);
    $('#vrTwo').innerHTML = `<table class="pm-table vr-all vr-two"><caption class="sr-only">${esc(T('The two sets of figures of the East, {y}', { y }))}</caption><thead><tr><td></td><th scope="col" class="num">${esc(T('East study (official)'))}</th><th scope="col" class="num">${esc(T('Estimate by region'))}</th><th scope="col" class="num">${esc(T('Difference'))}</th></tr></thead>
      <tbody>${head('Visitor spending by group')}${two.filter(q => CAT[q.key]).map(row).join('')}</tbody><tbody>${head('In all')}${two.filter(q => !CAT[q.key]).map(row).join('')}</tbody></table>`;
  }
})(typeof window !== 'undefined' ? window : globalThis);
