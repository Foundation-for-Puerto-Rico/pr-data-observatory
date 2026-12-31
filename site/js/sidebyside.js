/* PR Data Observatory: side by side on the 2D map (decision 132, step 4; docs/side-by-side.md). With two datasets or more on the map, each dataset as a map of the
   same area, one beside the other, each with its own legend: shaded with its own classes, or as its circles, the way the map shows it alone. Up to four, in the order
   of the layer cards. It opens over the map ("See them side by side" in the legend, "Side by side" in the On the map panel, a link with sv=1) and follows the year,
   the layers and their settings while it is open. A click on a municipio, or the Place menu, marks it in every map and selects it on the map below (ecSelect).
   On a phone one map shows at a time, chosen with tabs.
   Where all conditions hold (decision 132, step 5; docs/side-by-side.md): a condition on any map (high, low, above or below Puerto Rico) and one more map, on
   top, shades only the municipios that meet every condition, in one color, and names them, as PolicyMap's multi-layer maps do. With a region of whole municipios
   picked (decision 133, step 3a): above or below the region's value too, and, with the legend's groups within the region, only its municipios are compared.
   economy.js loads this file, core/minimap.js and their Spanish (I18N.load('sidebyside')) the first time it opens (ecSideLib), and calls ecSideDraw while EC.side
   is on. The workbench's Small multiples stay for five to eight datasets and for one dataset across the years. */

const SBS_MAX = 4;
const sbsPaths = () => EC.mm || (EC.mm = Core.minimap.project(S.muniFc, EC.NM.slice(0, EC.PR), 600));   // the outlines, shared with the workbench's small maps
const sbsLayers = () => ecVisible().slice(0, SBS_MAX);
const SBS_R = 600 / 500;   // the circles' radii, from the map's pixels at the island's whole view (about 500 px wide) to the 600 units of the small map

// one map: the dataset alone, its legend (the block the map's legend shows for it alone, core/stack.js) and the value of the place picked out
function sbsCell(M, k, P, sel, tabs) {
  const ev = EC.eval[M.id], small = isMobile(), name = T(EC.V[M.key].label);
  const titles = EC.NM.slice(0, EC.PR).map((n, i) => `${n}: ${ev.a[i] == null ? ecBlank(M) : ecFmt(M, ev.a[i])}`);
  const o = { label: T('Map of {name}', { name }), titles, strong: sel != null ? new Set([sel]) : null, cls: 'mm sbs-svg', id: 'sbs' + k, thin: small };
  let fills = [];
  if (M.mode === 'fill') { fills = E.fillColors([M], EC.eval); o.hatch = new Set(E.flagged([M], EC.eval)); }   // a less reliable value is hatched over its color, as on the map
  else {
    const rel = E.reliability(M, ev).flagged;
    o.circles = E.symbols(M, ev, small).rows.filter(r => EC.centroids[r.i]).map(r => { const [x, y] = Core.minimap.point(P, EC.centroids[r.i][0], EC.centroids[r.i][1]); return { i: r.i, x, y, r: r.r * SBS_R, fill: r.fill, dash: !!rel[r.i], opacity: M.opacity }; });
  }
  const legend = Core.stack.blocks(E, [M], EC.eval, small)[0] || '';
  const val = sel != null ? `<div class="sbs-val"><b>${esc(EC.NM[sel])}</b>: ${esc(ev.a[sel] == null ? ecBlank(M) : ecFmt(M, ev.a[sel]))}</div>` : '';
  const hide = tabs && k !== EC.sideTab, c = EC.sideCond[M.id] || '', pr = ev.a[EC.PR], reg = !!ecRegion(), rv = reg ? sbsRegionValue(M) : null;
  const cond = `<label class="sbs-cond">${esc(T('Condition'))} <select id="sbsCond${k}" data-cond="${M.id}" aria-label="${esc(T('Condition on {name}', { name }))}"><option value="">${esc(T('None'))}</option>${SBS_CONDS.filter(x => reg || !sbsRegional(x)).map(x => `<option value="${x}"${x === c ? ' selected' : ''}${((x === 'gt' || x === 'lt') && pr == null) || (sbsRegional(x) && rv == null) ? ' disabled' : ''}>${esc(sbsCondLabel(M, x))}</option>`).join('')}</select></label>`;
  return `<figure class="sbs-cell${c ? ' has-cond' : ''}" id="sbsCell${k}"${M.mode === 'fill' ? '' : ' data-sym'}${tabs ? ` role="tabpanel" aria-labelledby="sbsTab${k}"` : ''}${hide ? ' hidden' : ''}>${cond}${Core.minimap.svg(P, fills, o)}<figcaption>${val}${legend}</figcaption></figure>`;
}

// ── Where all conditions hold (decision 132, step 5) ─────────────────────────
// High and low are the thirds of the two-dataset grid (E.gridBreaks: the year shown, the lowest value alone when it fills a third or more), so "high" here is
// "high" in the grid's legend; above and below Puerto Rico compare with the value for the whole island, which a dataset without one (noIsland) does not offer.
const SBS_CONDS = ['hi', 'lo', 'gt', 'lt', 'rg', 'rl'];   // rg, rl: above, below the region picked (economy.js ecRegion)
const sbsRegional = (c) => c === 'rg' || c === 'rl';
const SBS_MET = '#3b4994', SBS_NOT = '#D5DADF', SBS_NONE = '#FFFFFF';   // meets every condition; does not; has no value for one of the datasets
function sbsCondOk(M, c, i) {   // whether municipio i meets condition c of layer M; null when it has no value (left out, and counted apart)
  const ev = EC.eval[M.id], v = ev.a[i]; if (v == null || !isFinite(v)) return null;
  if (c === 'hi' || c === 'lo') { const k = Core.classify.classOf(E.gridBreaks(M, ev.y), v, 3); return k < 0 ? null : c === 'hi' ? k === 2 : k === 0; }
  if (sbsRegional(c)) { const r = sbsRegionValue(M); return r == null ? null : c === 'rg' ? v > r.v : v < r.v; }
  const pr = ev.a[EC.PR]; return pr == null ? null : c === 'gt' ? v > pr : v < pr;
}

// ── The region's value (decision 133, step 3a) ───────────────────────────────
// Made as the regional profile makes it (profile_region.js agg, loaded here on first use; docs/regions.md): a count or a total divided by residents, homes, land
// or jobs is the sum over the sum, exact; a rate whose parts are published is pooled, exact; any other rate, ratio or median is the average of its municipios
// weighted by residents, land or what the figure is about, an estimate (≈). A count or a total itself, or its share of the island, has no region value a municipio can be compared with.
function sbsRegionValue(M) {
  const R = ecRegion(), ev = EC.eval[M.id]; if (!R || !ev || ev.y == null || typeof ProfRegion === 'undefined') return null;
  const key = [M.key, M.norm, M.real ? 1 : 0, E.base, ev.y, R.id].join('|'), C = EC.rvC || (EC.rvC = new Map());
  if (!C.has(key)) { if (C.size > 300) C.clear(); let r = null; try { r = sbsRegionCalc(M, ev.y, [...R.idx]); } catch { r = null; } C.set(key, r && isFinite(r.v) ? r : null); }
  return C.get(key);
}
function sbsRegionCalc(M, y, ids) {
  const v = E.V[M.key], PR = EC.PR, raw = (yy) => E.calc({ ...M, norm: 'value' }, yy);
  const sum = (a) => { if (!a) return null; let t = 0; for (const i of ids) { if (a[i] == null || !isFinite(a[i])) return null; t += a[i]; } return t; };
  const ratio = (n, d, k = 1) => { const p = sum(n), q = sum(d); return p == null || !q ? null : { v: k * p / q, est: false }; };
  const base = () => { const ys = v.ys.filter(k => k <= E.base); return ys.length && y > ys[ys.length - 1] ? ys[ys.length - 1] : null; };
  if (ProfRegion.agg.NONE.has(v.key)) return null;   // no sum or average of municipios gives it
  if (v.type === 'count' || v.type === 'total$') {
    switch (M.norm) {
      case 'per1000': return ratio(raw(y), E.pop(y), 1000);
      case 'perCapita': return ratio(raw(y), E.pop(y));
      case 'perHU': return ratio(raw(y), E.hu(y), 1000);
      case 'perkm2': return ratio(raw(y), E.geo.area);
      case 'shareJobs': return ratio(raw(y), E.jobs(y), 100);
      case 'shareOf': { const k = Core.normalize.PART[v.key]; return k ? ratio(raw(y), E.arr(k, y), 100) : null; }
      case 'shareArea': return v.denom && v.denom.total ? ratio(raw(y), v.denom.total, 100) : null;
      case 'lq': { const a = raw(y), j = E.jobs(y), r = ratio(a, j); return r && a[PR] && j[PR] ? { v: r.v / (a[PR] / j[PR]), est: false } : null; }
      case 'change': { const b = base(), now = sum(raw(y)), was = b == null ? null : sum(raw(b)); return now == null || !was ? null : { v: 100 * (now / was - 1), est: false }; }
      default: return null;
    }
  }
  const agg = (yy) => {   // the region's own value in year yy, in the map's dollars when they are of one year
    const W = { pop: E.calc({ key: E.denominators.pop, norm: 'value' }, E.resolve(E.denominators.pop, yy).y), field: (i, f) => { const m = S.muni && S.muni[EC.NM[i]]; return m && m[f] != null ? m[f] : null; } };
    const r = ProfRegion.agg(E, v, ids, yy, W); if (!r) return null;
    return { v: r.value * (v.unit === '$' && M.real ? E.cpiFactor(yy) : 1), est: r.how.startsWith('avg') };
  };
  const pr = () => { const a = raw(y); return a ? a[PR] : null; };
  switch (M.norm) {
    case 'value': return agg(y);
    case 'change': { const b = base(), r1 = agg(y), r0 = b == null ? null : agg(b); if (!r1 || !r0) return null; return { v: v.type === 'rate' || v.type === 'ratio' ? r1.v - r0.v : r0.v ? 100 * (r1.v / r0.v - 1) : NaN, est: r1.est || r0.est }; }
    case 'index': { const r = agg(y), p = pr(); return r && p ? { v: 100 * r.v / p, est: r.est } : null; }
    case 'diff': { const r = agg(y), p = pr(); return r && p != null ? { v: r.v - p, est: r.est } : null; }
    default: return null;
  }
}
function sbsCondLabel(M, c) {   // the words of a condition, with its limit: "High: above 51.8%", "Below Puerto Rico (42.2%)"
  const ev = EC.eval[M.id], f = (x) => E.fmt(M, x, true);
  if (c === 'hi' || c === 'lo') {
    const b = E.gridBreaks(M, ev.y);
    return c === 'hi' ? T('High: above {v}', { v: f(b.edges[2]) }) : Core.classify.single(b, 0) ? T('Low: {v}', { v: f(b.edges[0]) }) : T('Low: up to {v}', { v: f(b.edges[1]) });
  }
  if (sbsRegional(c)) {
    const R = ecRegion(), r = sbsRegionValue(M), name = R ? R.name : T('the region');
    return r == null ? T(c === 'rg' ? 'Above {name}' : 'Below {name}', { name }) : T(c === 'rg' ? 'Above {name} ({v})' : 'Below {name} ({v})', { name, v: (r.est ? '≈ ' : '') + f(r.v) });
  }
  const pr = ev.a[EC.PR];
  return pr == null ? (c === 'gt' ? T('Above Puerto Rico') : T('Below Puerto Rico')) : T(c === 'gt' ? 'Above Puerto Rico ({v})' : 'Below Puerto Rico ({v})', { v: f(pr) });
}
function sbsWhere(vis, P, sel) {
  const on = vis.filter(M => EC.sideCond[M.id]);
  EC.sideSw = on.length ? vis.map(M => EC.sideCond[M.id] || '-').join('.') : '';   // the link (economy.js ECON.extra): one code per map, in their order
  if (!on.length) return `<p class="sbs-hint">${esc(T('Give a map a condition to see, on one more map, where every condition holds.'))}</p>`;
  const met = [], not = [], none = [], out = [], hatch = new Set(), rel = on.map(M => E.reliability(M, EC.eval[M.id]).flagged), W = E.within;
  for (let i = 0; i < EC.PR; i++) {
    if (E.outside(i)) { out.push(i); continue; }   // groups within a region: only its municipios are compared
    const r = on.map(M => sbsCondOk(M, EC.sideCond[M.id], i));
    if (r.some(x => x == null)) none.push(i); else if (r.every(Boolean)) { met.push(i); if (rel.some(f => f[i])) hatch.add(i); } else not.push(i);
  }
  const ok = new Set(met), no = new Set(none), ex = new Set(out), total = EC.PR - out.length;
  const fills = Array.from({ length: EC.PR }, (_, i) => (ok.has(i) ? SBS_MET : ex.has(i) ? E.OUTSIDE : no.has(i) ? SBS_NONE : SBS_NOT));
  const titles = EC.NM.slice(0, EC.PR).map((n, i) => `${n}: ${ok.has(i) ? T('meets the conditions') : ex.has(i) ? T('Outside {name}: no group', { name: W.name }) : no.has(i) ? T('No data') : T('does not meet them')}`);
  const R = ecRegion(), regional = on.some(M => sbsRegional(EC.sideCond[M.id]));
  const svg = Core.minimap.svg(P, fills, { label: T('Map of where the conditions hold'), titles, strong: sel != null ? new Set([sel]) : null, cls: 'mm sbs-svg', id: 'sbsw', hatch });
  const row = (c, label, n) => `<div class="row"><span class="sw${c === 'hatch' ? ' hatch' : ''}"${c === 'hatch' ? '' : ` style="background:${c}"`}></span>${esc(label)}<small>${n}</small></div>`;
  const what = on.map(M => `${T(EC.V[M.key].label)}: ${sbsCondLabel(M, EC.sideCond[M.id])}`);
  return `<section class="sbs-where" aria-labelledby="sbsWhereT"><h3 id="sbsWhereT">${esc(on.length === 1 ? T('Where the condition holds') : T('Where all {n} conditions hold', { n: on.length }))}</h3>`
    + `<ul class="sbs-what">${what.map(w => `<li>${esc(w)}</li>`).join('')}</ul>`
    + `<div class="sbs-where-body"><figure class="sbs-where-map">${svg}</figure><div class="sbs-where-text">`
    + `<p class="sbs-where-n" role="status"><b>${esc(Tn(met.length, '{n} of {total} municipality meets the conditions', '{n} of {total} municipalities meet the conditions', { n: met.length, total }))}</b></p>`
    + (met.length ? `<ul class="sbs-where-list">${met.map(i => `<li><button type="button" class="linklike" data-pick="${i}"${i === sel ? ' aria-current="true"' : ''}>${esc(EC.NM[i])}</button></li>`).join('')}</ul>` : `<p>${esc(T('No municipality meets all the conditions.'))}</p>`)
    + row(SBS_MET, T('Meets the conditions'), met.length) + row(SBS_NOT, T('Does not meet them'), not.length) + (none.length ? row(SBS_NONE, T('No value for one of the datasets'), none.length) : '')
    + (out.length ? row(E.OUTSIDE, T('Outside {name}: no group', { name: W.name }), out.length) : '')
    + (hatch.size ? row('hatch', T('Hatched: at least one of its values is less reliable'), hatch.size) : '')
    + `<p class="el-note">${esc(T('High and low are the top and bottom thirds used when two datasets are shaded together; above or below Puerto Rico compares with the value for the whole island.'))}`
    + (W ? ' ' + esc(T('The thirds are cut within {name}, from its {n} municipalities.', { name: W.name, n: total })) : '')
    + (R && regional ? ' ' + esc(T('Above or below {name} compares with the value of the region: the sum of its municipios over the sum of what they are divided by, a pooled rate, or (≈) the average of its municipios weighted by residents, land or what the figure is about, an estimate.', { name: R.name })) : '')
    + `</p>`
    + `</div></div></section>`;
}

function ecSideDraw() {
  const vis = sbsLayers();
  if (vis.length < 2) { ecSideClose(T('Side by side needs two datasets on the map.')); return; }
  let box = $('#sbsView');
  if (!box) {
    $('#map').insertAdjacentHTML('beforeend', `<section class="sbs" id="sbsView" aria-labelledby="sbsTitle" tabindex="-1"></section>`);
    box = $('#sbsView'); sbsWire(box);
  }
  document.body.classList.add('sbs-open');
  const P = sbsPaths(), sel = EC.selected != null && EC.selected < EC.PR ? EC.selected : null, tabs = isMobile(), more = ecVisible().length - vis.length;
  const none = EC.layers.filter(l => l.visible && !(EC.eval[l.id] && EC.eval[l.id].a)).map(l => T(EC.V[l.key].label));   // on the map's list, but no value for the year shown: left out, as on the map
  if (EC.sideTab == null || EC.sideTab >= vis.length) EC.sideTab = 0;
  if (!EC.sideCond) EC.sideCond = {};
  if (EC.sideSwLink) { const codes = EC.sideSwLink.split('.'); vis.forEach((M, k) => { if (SBS_CONDS.includes(codes[k])) EC.sideCond[M.id] = codes[k]; }); EC.sideSwLink = null; }   // a link's conditions (sw=), by the maps' order
  if (EC.regions && !ecRegion()) for (const id of Object.keys(EC.sideCond)) if (sbsRegional(EC.sideCond[id])) delete EC.sideCond[id];   // the region was taken off: its conditions go with it
  if (ecRegion() && typeof ProfRegion === 'undefined' && !EC.prP) EC.prP = ecScripts(['js/profile_region.js?v=13']).then(() => { if (EC.side) ecSideDraw(); }, () => { EC.prP = null; });   // the region's values (sbsRegionValue)
  const had = box.contains(document.activeElement) ? document.activeElement.id : null;
  box.innerHTML = `<div class="sbs-head"><h2 id="sbsTitle"><span class="ms-icon" aria-hidden="true">grid_view</span>${esc(T('Side by side'))}</h2>`
    + `<label class="sbs-place">${esc(T('Place'))} <select id="sbsPlace"><option value="">${esc(T('Choose a municipality…'))}</option>${EC.NM.slice(0, EC.PR).map((n, i) => `<option value="${i}"${i === sel ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>`
    + `<button type="button" class="btn small" id="sbsClose"><span class="ms-icon" aria-hidden="true">close</span>${esc(T('Back to the map'))}</button></div>`
    + `<p class="sbs-note">${esc(T('Each map has its own classes: compare where values are high or low, not the colors of one map with another.'))}${more > 0 ? ' ' + esc(Tn(more, '{n} more dataset is on the map: the Small multiples view of the workbench shows up to eight.', '{n} more datasets are on the map: the Small multiples view of the workbench shows up to eight.', { n: more })) : ''}${none.length && E.year != null ? ' ' + esc(T('No value for {year}, so not shown: {list}.', { year: E.year, list: none.join(', ') })) : ''}</p>`
    + (tabs ? `<div class="sbs-tabs" role="tablist" aria-label="${esc(T('Datasets'))}">${vis.map((M, k) => `<button type="button" role="tab" id="sbsTab${k}" aria-controls="sbsCell${k}" aria-selected="${k === EC.sideTab}" tabindex="${k === EC.sideTab ? 0 : -1}" data-tab="${k}">${esc(T(EC.V[M.key].label))}</button>`).join('')}</div>` : '')
    + sbsWhere(vis, P, sel)
    + `<div class="sbs-grid n${vis.length}">${vis.map((M, k) => sbsCell(M, k, P, sel, tabs)).join('')}</div>`;
  sbsSizes(box);
  const G = window.Core && Core.glossary, gn = box.querySelector('.sbs-where .el-note'); if (G && G.mark && gn) try { G.mark(gn); } catch { /* the glossary is optional */ }   // its terms (a pooled rate, weighted by residents) explained on hover
  if (had && $('#' + had)) $('#' + had).focus();
}

// The size key of a map of circles, drawn at the small map's scale: the key the map's legend draws is for the map's pixels (up to 30 px), and a small map is
// smaller. A circle of the key is then as big as a circle of the same value in the small map beside it. Run after each drawing and when the window changes size.
function sbsSizes(box) {
  box.querySelectorAll('.sbs-cell[data-sym]').forEach(c => {
    const s = c.querySelector('svg'), w = s && s.getBoundingClientRect().width; if (!w) return;   // a tab not shown: sized when it is
    const k = w / 600 * SBS_R;
    c.querySelectorAll('.el-sizes i').forEach(i => { const d0 = +i.dataset.d || parseFloat(i.style.width); i.dataset.d = d0; i.style.width = i.style.height = Math.max(3, d0 * k).toFixed(1) + 'px'; });
  });
}
let sbsResize = null;

function ecSideClose(msg) {
  const box = $('#sbsView'), back = box && box.contains(document.activeElement);
  EC.side = false; if (box) box.remove();
  document.body.classList.remove('sbs-open');
  ecRenderLegend(); ecWriteHash(); Core.activelayers.changed();
  if (msg) toast(msg, 4000);
  if (back) { const b = $('#econLegend [data-ecside]') || $('#alChip'); if (b) b.focus(); }
}

function sbsPick(i) {   // a municipio picked out in every map, and selected on the map
  if (!(i >= 0 && i < EC.PR)) return;
  ecSelect(i); ecSideDraw();
}

function sbsWire(box) {
  // the map under it must not answer: no pan, zoom, hover box or click goes through
  if (window.L && L.DomEvent) { L.DomEvent.disableClickPropagation(box); L.DomEvent.disableScrollPropagation(box); }
  ['mousemove', 'mouseover', 'mouseout', 'contextmenu', 'pointerdown', 'pointermove'].forEach(t => box.addEventListener(t, e => e.stopPropagation()));
  box.addEventListener('click', e => {
    if (e.target.closest('#sbsClose')) { ecSideClose(); return; }
    const t = e.target.closest('[data-tab]'); if (t) { EC.sideTab = +t.dataset.tab; ecSideDraw(); const f = $('#sbsTab' + EC.sideTab); if (f) f.focus(); return; }
    const p = e.target.closest('svg [data-i], [data-pick]'); if (p) sbsPick(+(p.dataset.i ?? p.dataset.pick));
  });
  if (!sbsResize) window.addEventListener('resize', sbsResize = () => { const b = $('#sbsView'); if (b) sbsSizes(b); });
  box.addEventListener('change', e => {
    if (e.target.id === 'sbsPlace' && e.target.value !== '') sbsPick(+e.target.value);
    const id = e.target.dataset.cond; if (id == null) return;   // a map's condition: the map of where all hold follows, and the link keeps them
    if (e.target.value) EC.sideCond[id] = e.target.value; else delete EC.sideCond[id];
    ecSideDraw(); ecWriteHash();
  });
  box.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.stopPropagation(); ecSideClose(); return; }
    const t = e.target.closest('[role="tab"]'); if (!t || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;   // the tabs of a phone: the arrows move between them
    const n = box.querySelectorAll('[role="tab"]').length, k = +t.dataset.tab;
    EC.sideTab = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (k + (e.key === 'ArrowRight' ? 1 : n - 1)) % n;
    e.preventDefault(); ecSideDraw(); const f = $('#sbsTab' + EC.sideTab); if (f) f.focus();
  });
}
