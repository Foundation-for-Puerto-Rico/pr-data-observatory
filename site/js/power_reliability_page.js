/* PR Data Observatory: the Electric service reliability page (power-reliability.html, Knowledge Area).
   Loads data/energy.json (energy_series.py) and reads its reliability block, "saidi": LUMA's monthly reliability metrics as filed with the Energy Bureau
   (case NEPR-MI-2019-0007) since June 2021, the same figures as section 4 of the Energy page. It shows:
     - now: the fiscal year so far (July to the latest month) against the same months of earlier fiscal years, and the last 12 months;
     - the fiscal year month by month: hours without power (SAIDI) or interruptions (SAIFI) added up from July, one line per fiscal year;
     - LUMA's 16 districts: the last 12 months against the 12 before, sortable, and one district month by month against the whole grid;
     - where outages start: the share of the hours without power that began in distribution and in transmission or substations, by fiscal year;
     - what the monthly figures leave out: 2025 in LUMA's monthly reports against the utility's EIA-861 report with and without major event days.
   SAIDI is in minutes per customer in the file; the page shows hours (minutes / 60). Every visible string goes through T(): its Spanish is in
   i18n_src/es/power.json, written by docs/analysis/power-reliability-2026-12/make_page.py. The chosen district and metric are kept in the address (#d=, #m=). */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s);
  const lang = () => (root.I18N && I18N.lang === 'es' ? 'es' : 'en');
  const loc = () => (lang() === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v, d = 1) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const sgn = (v, d = 1) => v == null || !isFinite(v) ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '±') + fmt(Math.abs(v), d);
  const EAST = ['Canóvanas', 'Fajardo', 'Humacao'];   // the districts FPR's Eastern Region baseline followed
  const METRIC = {
    saidi: { label: 'Hours without power per customer', unit: (v) => T('{v} h', { v: fmt(v) }), scale: 1 / 60 },
    saifi: { label: 'Interruptions per customer', unit: (v) => fmt(v, 2), scale: 1 },
  };
  let D, S = { metric: 'saidi', sort: ['h12', -1], sel: null };

  const fy = (ym) => Number(ym.slice(0, 4)) + (Number(ym.slice(5, 7)) >= 7 ? 1 : 0);   // the fiscal year (July to June) a month belongs to, named by the year it ends
  const fyIdx = (ym) => (Number(ym.slice(5, 7)) + 5) % 12;                                // 0 = July … 11 = June
  const monthName = (ym, style = 'long') => new Date(Date.UTC(+ym.slice(0, 4), +ym.slice(5, 7) - 1, 15)).toLocaleString(loc(), { month: style, timeZone: 'UTC' });
  const monthYear = (ym) => new Date(Date.UTC(+ym.slice(0, 4), +ym.slice(5, 7) - 1, 15)).toLocaleString(loc(), { month: 'long', year: 'numeric', timeZone: 'UTC' });
  const sum = (xs) => xs.reduce((a, b) => a + (b || 0), 0);
  const fyLabel = (y) => T('FY {y}', { y });

  /** The page's shape of the data from energy.json's "saidi" block: months, the whole grid's series and the districts (SAIDI in minutes). */
  function shape(s) {
    return { months: s.months, eia: s.eia861_2025,
      system: { saidi: s.td, saifi: s.saifi, saidi_dist: s.dist, saidi_trans: s.trans },
      districts: Object.keys(s.districts).sort((a, b) => a.localeCompare(b, 'es')).map(name => ({ name, saidi: s.districts[name], saifi: (s.saifi_districts || {})[name] || s.districts[name].map(() => null) })) };
  }
  if (doc) fetchJson('data/energy.json').then((d) => { D = shape(d.saidi); prepare(); render(); }, (e) => {
    $('#prNow').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`;
  });

  function prepare() {
    const h = new URLSearchParams(location.hash.slice(1));
    S.metric = h.get('m') === 'saifi' ? 'saifi' : 'saidi';
    S.sel = D.districts.some(x => x.name === h.get('d')) ? h.get('d') : null;
  }
  function keep() { const p = new URLSearchParams(); if (S.metric !== 'saidi') p.set('m', S.metric); if (S.sel) p.set('d', S.sel); history.replaceState(null, '', p.toString() ? '#' + p : location.pathname + location.search); }

  // ── figures ──
  /** The fiscal years in the file (a year needs July), each with its monthly values of one series. */
  function byFiscalYear(series) {
    const out = {};
    D.months.forEach((ym, i) => { const y = fy(ym); (out[y] = out[y] || Array(12).fill(null))[fyIdx(ym)] = series[i]; });
    return Object.keys(out).map(Number).filter(y => out[y][0] != null).map(y => ({ y, v: out[y] }));
  }
  function nowFigures() {
    const s = D.system, last = D.months[D.months.length - 1], n = fyIdx(last) + 1, cur = fy(last);
    const years = byFiscalYear(s.saidi), yearsF = byFiscalYear(s.saifi);
    const same = years.map((x, i) => ({ y: x.y, h: sum(x.v.slice(0, n)) / 60, f: sum(yearsF[i].v.slice(0, n)) }));
    const now = same.find(x => x.y === cur), past = same.filter(x => x.y < cur);
    const avg = (k) => past.length ? sum(past.map(x => x[k])) / past.length : null;
    const h12 = sum(s.saidi.slice(-12)) / 60, f12 = sum(s.saifi.slice(-12)), h12p = sum(s.saidi.slice(-24, -12)) / 60, f12p = sum(s.saifi.slice(-24, -12));
    return { last, n, cur, now, past, same, hAvg: avg('h'), fAvg: avg('f'), h12, f12, h12p, f12p, caidi12: f12 ? h12 / f12 : null,
      rankH: same.filter(x => x.h > now.h).length + 1, dist12: sum(s.saidi_dist.slice(-12)) / sum(s.saidi.slice(-12)) * 100 };
  }

  // ── the page ──
  function render() {
    if (!D) return;
    renderNow();
    renderFiscal();
    renderDistricts();
    renderWhere();
    renderMissing();
  }

  function renderNow() {
    const f = nowFigures(), first = D.months.find(ym => fy(ym) === f.cur);
    $('#prRange').textContent = T("LUMA's monthly reports from {from} to {to}.", { from: monthYear(D.months[0]), to: monthYear(f.last) });
    const card = (big, label, sub) => `<div class="pr-card"><b>${big}</b><span>${esc(label)}</span><small>${esc(sub)}</small></div>`;
    $('#prNow').innerHTML = `<div class="pr-cards">
      ${card(esc(T('{v} h', { v: fmt(f.now.h) })), T('without power per customer, {from} to {to}', { from: monthName(first), to: monthYear(f.last) }), T('Fiscal year (FY) {y} so far; the same months averaged {v} h in FY {a}-{b}', { y: f.cur, v: fmt(f.hAvg), a: f.past[0].y, b: f.past[f.past.length - 1].y }))}
      ${card(fmt(f.now.f, 2), T('interruptions per customer in the same months', {}), T('averaged {v} in the same months of FY {a}-{b}', { v: fmt(f.fAvg, 2), a: f.past[0].y, b: f.past[f.past.length - 1].y }))}
      ${card(esc(T('{v} h', { v: fmt(f.h12) })), T('without power per customer in the last 12 months', {}), T('{n} interruptions, about {c} h each; the 12 months before: {p} h', { n: fmt(f.f12, 1), c: fmt(f.caidi12), p: fmt(f.h12p) }))}
    </div>`;
    $('#prNowRead').textContent = T('From July to {month}, the average customer was without power for {h} hours, more than in {k} of the {n} earlier fiscal years over the same months. In the last 12 months: {h12} hours and {f12} interruptions, against {h12p} hours and {f12p} interruptions in the 12 months before.',
      { month: monthName(f.last), h: fmt(f.now.h), k: f.past.filter(x => x.h < f.now.h).length, n: f.past.length, h12: fmt(f.h12), f12: fmt(f.f12, 1), h12p: fmt(f.h12p), f12p: fmt(f.f12p, 1) });
  }

  // ── charts: one axis each, thin marks, a hover tooltip ──
  const tip = () => $('#prTip');
  function hover(svg, pts, text) {   // pts: [[x, y, data]]; the nearest point answers
    const dot = svg.querySelector('.hov');
    svg.onpointermove = (e) => {
      const b = svg.getBoundingClientRect(), vx = (e.clientX - b.left) / b.width * svg.viewBox.baseVal.width, vy = (e.clientY - b.top) / b.height * svg.viewBox.baseVal.height;
      let best = null, bd = Infinity; for (const p of pts) { const dd = Math.abs(p[0] - vx) * 4 + Math.abs(p[1] - vy); if (dd < bd) { bd = dd; best = p; } }
      if (!best) return;
      dot.setAttribute('cx', best[0]); dot.setAttribute('cy', best[1]); dot.style.display = '';
      const t = tip(); t.innerHTML = text(best[2]); t.hidden = false;
      t.style.left = Math.min(innerWidth - t.offsetWidth - 8, Math.max(8, e.clientX + 12)) + 'px'; t.style.top = (e.clientY + window.scrollY - t.offsetHeight - 10) + 'px';
    };
    svg.onpointerleave = () => { tip().hidden = true; dot.style.display = 'none'; };
  }
  const niceTicks = (lo, hi, n = 4) => { const st = Math.pow(10, Math.floor(Math.log10((hi - lo) / n || 1))), m = [1, 2, 2.5, 5, 10].find(k => (hi - lo) / (k * st) <= n) * st; const out = []; for (let v = Math.ceil(lo / m) * m; v <= hi + 1e-9; v += m) out.push(+v.toFixed(6)); return out; };
  const axisY = (ys, y, W, L, d) => ys.map(v => `<line class="grid" x1="${L}" x2="${W - 6}" y1="${y(v)}" y2="${y(v)}"/><text class="tick" x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${fmt(v, d)}</text>`).join('');

  function renderFiscal() {
    const M = METRIC[S.metric], years = byFiscalYear(D.system[S.metric]), cur = fy(D.months[D.months.length - 1]);
    doc.querySelectorAll('#prMetric button').forEach(b => { b.setAttribute('aria-pressed', String(b.dataset.m === S.metric)); b.onclick = () => { S.metric = b.dataset.m; keep(); renderFiscal(); renderDistrictChart(); }; });
    const cum = years.map(x => { let r = 0; return { y: x.y, v: x.v.map(v => v == null ? null : (r += v * M.scale)) }; });
    const hi = Math.max(...cum.flatMap(x => x.v.filter(v => v != null))) * 1.06;
    const W = 720, H = 260, L = 44, B = 26, x = (i) => L + i / 11 * (W - L - 70), y = (v) => H - B - v / hi * (H - B - 12);
    const pts = [], labs = [];
    const lines = cum.map(c => {
      let path = '', pen = false;
      c.v.forEach((v, i) => { if (v == null) { pen = false; return; } path += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`; pen = true; pts.push([x(i), y(v), { y: c.y, i, v }]); });
      const li = c.v.reduce((a, v, i) => v == null ? a : i, -1);
      labs.push({ li, at: y(c.v[li]) + 4, c });
      return `<path class="pr-fy ${c.y === cur ? 'cur' : ''}" d="${path}"/>`;
    }).join('');
    // the labels at a line's end, moved apart where several years end in the same month (12 px at least between them)
    for (const li of new Set(labs.map(l => l.li))) {
      const g = labs.filter(l => l.li === li).sort((a, b) => a.at - b.at);
      for (let k = 1; k < g.length; k++) g[k].at = Math.max(g[k].at, g[k - 1].at + 12);
    }
    const labels = labs.map(l => `<text class="pr-fylab ${l.c.y === cur ? 'cur' : ''}" x="${x(l.li) + 6}" y="${l.at.toFixed(1)}">${esc(fyLabel(l.c.y))}</text>`).join('');
    const mo = ['07', '08', '09', '10', '11', '12', '01', '02', '03', '04', '05', '06'].map((m, i) => `<text class="tick" x="${x(i)}" y="${H - 8}" text-anchor="middle">${esc(monthName('2000-' + m, 'short'))}</text>`).join('');
    $('#prFiscal').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('{metric} added up month by month from July, one line for each fiscal year since {y}', { metric: T(M.label), y: cum[0].y }))}">
      ${axisY(niceTicks(0, hi), y, W, L, S.metric === 'saidi' ? 0 : 1)}${lines}${labels}${mo}<text class="lab" x="${L}" y="10">${esc(T(M.label))}${esc(T(', added up from July'))}</text><circle class="hov" r="5" style="display:none"/></svg>
      <div class="pm-legend"><span><i class="pr-key cur"></i>${esc(T('{fy}, so far', { fy: fyLabel(cur) }))}</span><span><i class="pr-key"></i>${esc(T('Earlier fiscal years'))}</span></div>`;
    hover($('#prFiscal svg'), pts, (p) => { const ym = (p.i < 6 ? p.y - 1 : p.y) + '-' + ['07', '08', '09', '10', '11', '12', '01', '02', '03', '04', '05', '06'][p.i]; return `<b>${esc(fyLabel(p.y))}</b><br>${esc(T('July to {month}: {v}', { month: monthYear(ym), v: M.unit(p.v) }))}`; });
    const totals = years.filter(x => x.v[11] != null).map(x => `${fyLabel(x.y)}: ${M.unit(sum(x.v) * M.scale)}`);
    $('#prFiscalRead').textContent = T('Whole fiscal years: {list}.', { list: totals.join('; ') });
  }

  // ── the districts ──
  function districtRows() {
    return D.districts.map(x => {
      const h12 = sum(x.saidi.slice(-12)) / 60, h12p = sum(x.saidi.slice(-24, -12)) / 60, f12 = sum(x.saifi.slice(-12));
      return { name: x.name, east: EAST.includes(x.name), h12, dh: h12 - h12p, f12, c: f12 ? h12 / f12 : null, gaps: x.saidi.slice(-12).filter(v => v == null).length };
    });
  }
  const COLS = [['name', 'District', ''], ['h12', 'Hours without power, last 12 months', 'num'], ['dh', 'Change from the 12 months before (h)', 'num'], ['f12', 'Interruptions, last 12 months', 'num'], ['c', 'Hours per interruption', 'num']];
  function renderDistricts() {
    const rows = districtRows(), [k, dir] = S.sort;
    const list = rows.slice().sort((a, b) => { const p = a[k], q = b[k]; return (p == null) - (q == null) || (typeof p === 'string' ? p.localeCompare(q, loc()) : (p - q)) * dir; });
    const f = nowFigures();
    const head = COLS.map(([c, l, cls]) => `<th scope="col" class="${cls}" aria-sort="${c === k ? (dir > 0 ? 'ascending' : 'descending') : 'none'}"><button type="button" data-sort="${c}">${esc(T(l))}</button></th>`).join('');
    const grid = `<tr class="pr-overall"><th scope="row">${esc(T('Puerto Rico, the whole grid'))}</th><td class="num">${fmt(f.h12)}</td><td class="num">${sgn(f.h12 - f.h12p)}</td><td class="num">${fmt(f.f12, 2)}</td><td class="num">${fmt(f.caidi12)}</td></tr>`;
    const body = list.map(x => `<tr data-d="${esc(x.name)}" tabindex="0" class="${x.name === S.sel ? 'sel' : ''}"><th scope="row"><b>${esc(x.name)}</b>${x.east ? `<small class="pr-east">${esc(T('East'))}</small>` : ''}${x.gaps ? `<small>${esc(T('{n} months without a value', { n: x.gaps }))}</small>` : ''}</th><td class="num"><span class="pr-bar" style="width:${Math.round(x.h12 / Math.max(...rows.map(r => r.h12)) * 70)}px"></span>${fmt(x.h12)}</td><td class="num ${x.dh > 0 ? 'pr-up' : x.dh < 0 ? 'pr-down' : ''}">${sgn(x.dh)}</td><td class="num">${fmt(x.f12, 2)}</td><td class="num">${fmt(x.c)}</td></tr>`).join('');
    $('#prDistricts').innerHTML = `<table class="pm-table pr-table"><caption class="sr-only">${esc(T('LUMA\'s districts: hours without power and interruptions per customer in the last 12 months'))}</caption><thead><tr>${head}</tr></thead><tbody>${grid}${body}</tbody></table>`;
    $('#prDistricts').querySelectorAll('button[data-sort]').forEach(b => b.onclick = () => { const c = b.dataset.sort; S.sort = [c, S.sort[0] === c ? -S.sort[1] : (c === 'name' ? 1 : -1)]; renderDistricts(); });
    $('#prDistricts').querySelectorAll('tr[data-d]').forEach(tr => { const go = () => { S.sel = tr.dataset.d; keep(); renderDistricts(); renderDistrictChart(); $('#prOne').scrollIntoView({ behavior: 'smooth', block: 'start' }); }; tr.onclick = go; tr.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } }; });
    const sel = $('#prSel');
    if (!sel.options.length) { sel.innerHTML = D.districts.map(x => `<option value="${esc(x.name)}">${esc(x.name)}</option>`).join(''); sel.onchange = () => { S.sel = sel.value; keep(); renderDistricts(); renderDistrictChart(); }; }
    const worst = rows.slice().sort((a, b) => b.h12 - a.h12), east = rows.filter(r => r.east).map(r => T('{name} {v} h', { name: r.name, v: fmt(r.h12) })).join(', ');
    $('#prDistrictsRead').textContent = T('In the last 12 months the most hours without power were in {a} ({ha} h) and {b} ({hb} h), the fewest in {z} ({hz} h). The three districts of the east: {east}.',
      { a: worst[0].name, ha: fmt(worst[0].h12), b: worst[1].name, hb: fmt(worst[1].h12), z: worst[worst.length - 1].name, hz: fmt(worst[worst.length - 1].h12), east });
    renderDistrictChart();
  }

  function renderDistrictChart() {
    const name = S.sel || 'Humacao', x0 = D.districts.find(x => x.name === name), M = METRIC[S.metric], N = Math.min(36, D.months.length);
    $('#prSel').value = name;
    const months = D.months.slice(-N), dv = x0[S.metric].slice(-N).map(v => v == null ? null : v * M.scale), sv = D.system[S.metric].slice(-N).map(v => v == null ? null : v * M.scale);
    const hi = Math.max(...dv.concat(sv).filter(v => v != null)) * 1.08;
    const W = 720, H = 240, L = 44, B = 26, bw = (W - L - 8) / N, x = (i) => L + (i + 0.5) * bw, y = (v) => H - B - v / hi * (H - B - 12);
    const bars = dv.map((v, i) => v == null ? '' : `<rect class="pr-dbar" x="${(x(i) - bw * 0.36).toFixed(1)}" y="${y(v).toFixed(1)}" width="${(bw * 0.72).toFixed(1)}" height="${(H - B - y(v)).toFixed(1)}"/>`).join('');
    let path = '', pen = false; sv.forEach((v, i) => { if (v == null) { pen = false; return; } path += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`; pen = true; });
    const ticks = months.map((ym, i) => ym.endsWith('-01') ? `<text class="tick" x="${x(i)}" y="${H - 8}" text-anchor="middle">${ym.slice(0, 4)}</text>` : '').join('');
    $('#prOneChart').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('{name}: {metric} each month, the last {n} months, with the whole grid as a line', { name, metric: T(M.label), n: N }))}">
      ${axisY(niceTicks(0, hi), y, W, L, S.metric === 'saidi' ? 0 : 1)}${bars}<path class="pr-sysline" d="${path}"/>${ticks}<text class="lab" x="${L}" y="10">${esc(T(M.label))}${esc(T(', each month'))}</text><circle class="hov" r="5" style="display:none"/></svg>
      <div class="pm-legend"><span><i class="pr-key bar"></i>${esc(name)}</span><span><i class="pr-key sys"></i>${esc(T('Puerto Rico, the whole grid'))}</span></div>`;
    hover($('#prOneChart svg'), dv.map((v, i) => [x(i), y(v == null ? 0 : v), i]), (i) => `<b>${esc(monthYear(months[i]))}</b><br>${esc(name)}: ${dv[i] == null ? '—' : esc(M.unit(dv[i]))}<br>${esc(T('Puerto Rico, the whole grid'))}: ${esc(M.unit(sv[i]))}`);
  }

  // ── where outages start: distribution, or transmission and substations ──
  function renderWhere() {
    const s = D.system, dist = byFiscalYear(s.saidi_dist), trans = byFiscalYear(s.saidi_trans), cur = fy(D.months[D.months.length - 1]);
    const rows = dist.map((x, i) => ({ y: x.y, d: sum(x.v) / 60, t: sum(trans[i].v) / 60, n: x.v.filter(v => v != null).length }));
    const hi = Math.max(...rows.map(r => r.d + r.t)) * 1.1, W = 720, H = 220, L = 44, B = 26, bw = (W - L - 8) / rows.length, x = (i) => L + i * bw, y = (v) => H - B - v / hi * (H - B - 12);
    const bars = rows.map((r, i) => `<rect class="pr-dist" x="${(x(i) + bw * 0.2).toFixed(1)}" y="${y(r.d).toFixed(1)}" width="${(bw * 0.6).toFixed(1)}" height="${(H - B - y(r.d)).toFixed(1)}"/><rect class="pr-trans" x="${(x(i) + bw * 0.2).toFixed(1)}" y="${y(r.d + r.t).toFixed(1)}" width="${(bw * 0.6).toFixed(1)}" height="${(y(r.d) - y(r.d + r.t)).toFixed(1)}"/><text class="tick" x="${x(i) + bw / 2}" y="${H - 8}" text-anchor="middle">${esc(r.y === cur ? T('{fy} so far', { fy: fyLabel(r.y) }) : fyLabel(r.y))}</text>`).join('');
    $('#prWhere').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('Hours without power per customer in each fiscal year, split by where the outage started'))}">${axisY(niceTicks(0, hi), y, W, L, 0)}${bars}<text class="lab" x="${L}" y="10">${esc(T('Hours without power per customer'))}</text><circle class="hov" r="0" style="display:none"/></svg>
      <div class="pm-legend"><span><i class="pr-key dist"></i>${esc(T('Started in distribution (the lines along the streets)'))}</span><span><i class="pr-key trans"></i>${esc(T('Started in transmission or a substation'))}</span></div>`;
    hover($('#prWhere svg'), rows.map((r, i) => [x(i) + bw / 2, y(r.d + r.t), r]), (r) => `<b>${esc(fyLabel(r.y))}</b>${r.n < 12 ? ' ' + esc(T('({n} months)', { n: r.n })) : ''}<br>${esc(T('Distribution: {v} h', { v: fmt(r.d) }))}<br>${esc(T('Transmission and substations: {v} h', { v: fmt(r.t) }))}`);
    $('#prWhereRead').textContent = T('In the last 12 months, {p}% of the time without power started in distribution.', { p: fmt(nowFigures().dist12, 0) });
  }

  // ── what the monthly figures leave out: 2025 counted three ways ──
  function renderMissing() {
    const e = D.eia, idx = D.months.map((ym, i) => ym.startsWith('2025-') ? i : -1).filter(i => i >= 0);
    if (!e || idx.length !== 12) { $('#missing').hidden = true; return; }
    const luma = { h: sum(idx.map(i => D.system.saidi[i])) / 60, n: sum(idx.map(i => D.system.saifi[i])) };
    const rows = [[T("LUMA's monthly reports: transmission and distribution only"), luma.h, luma.n, 'pr-m1'],
      [T('EIA: every outage except major event days'), e.saidi_no_med / 60, e.saifi_no_med, 'pr-m2'],
      [T('EIA: every outage, including major event days and lack of generation'), e.saidi_all / 60, e.saifi_all, 'pr-m3']];
    const hi = Math.max(...rows.map(r => r[1])) * 1.05, W = 720, H = 190, L = 8, R = 150, bh = 34, gap = 22, x = (v) => L + v / hi * (W - L - R);
    const bars = rows.map((r, i) => { const y0 = 14 + i * (bh + gap); return `<text class="lab" x="${L}" y="${y0 - 3}">${esc(r[0])}</text><rect class="${r[3]}" x="${L}" y="${y0}" width="${(x(r[1]) - L).toFixed(1)}" height="${bh - 14}"/><text class="tick pr-mval" x="${(x(r[1]) + 6).toFixed(1)}" y="${y0 + 15}">${esc(T('{h} h, {n} interruptions', { h: fmt(r[1], 0), n: fmt(r[2], 1) }))}</text>`; }).join('');
    $('#prMissing').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('Hours without power per customer in 2025, three ways of counting'))}">${bars}</svg>`;
    $('#prMissingRead').textContent = T("In 2025, LUMA's monthly reports add up to {a} hours without power per customer. The utility's report to the US Energy Information Administration (EIA) for the same year counts {c} hours when every outage is included, about {x} times as many.",
      { a: fmt(luma.h, 0), c: fmt(e.saidi_all / 60, 0), x: fmt(e.saidi_all / 60 / luma.h, 1) });
  }

  root.PowerPage = { fy, fyIdx, shape };
})(typeof window !== 'undefined' ? window : globalThis);
