/* PR Data Observatory: side by side on the 2D map (decision 132, step 4; docs/side-by-side.md). With two datasets or more on the map, each dataset as a map of the
   same area, one beside the other, each with its own legend: shaded with its own classes, or as its circles, the way the map shows it alone. Up to four, in the order
   of the layer cards. It opens over the map ("See them side by side" in the legend, "Side by side" in the On the map panel, a link with sv=1) and follows the year,
   the layers and their settings while it is open. A click on a municipio, or the Place menu, marks it in every map and selects it on the map below (ecSelect).
   On a phone one map shows at a time, chosen with tabs.
   economy.js loads this file, core/minimap.js and their Spanish (I18N.load('sidebyside')) the first time it opens (ecSideLib), and calls ecSideDraw while EC.side
   is on. The workbench's Small multiples stay for five to eight datasets and for one dataset across the years. */

const SBS_MAX = 4;
const sbsPaths = () => EC.mm || (EC.mm = Core.minimap.project(S.muniFc, EC.NM.slice(0, EC.PR), 600));   // the outlines, shared with the workbench's small maps
const sbsLayers = () => ecVisible().slice(0, SBS_MAX);
const SBS_R = 600 / 500;   // the circles' radii, from the map's pixels at the island's whole view (about 500 px wide) to the 600 units of the small map

// one map: the dataset alone, its legend (the block the map's legend shows for it alone, core/stack.js) and the value of the place picked out
function sbsCell(M, k, P, sel, tabs) {
  const ev = EC.eval[M.id], small = isMobile(), name = T(EC.V[M.key].label);
  const titles = EC.NM.slice(0, EC.PR).map((n, i) => `${n}: ${ev.a[i] == null ? T('No data') : ecFmt(M, ev.a[i])}`);
  const o = { label: T('Map of {name}', { name }), titles, strong: sel != null ? new Set([sel]) : null, cls: 'mm sbs-svg', id: 'sbs' + k, thin: small };
  let fills = [];
  if (M.mode === 'fill') { fills = E.fillColors([M], EC.eval); o.hatch = new Set(E.flagged([M], EC.eval)); }   // a less reliable value is hatched over its color, as on the map
  else {
    const rel = E.reliability(M, ev).flagged;
    o.circles = E.symbols(M, ev, small).rows.filter(r => EC.centroids[r.i]).map(r => { const [x, y] = Core.minimap.point(P, EC.centroids[r.i][0], EC.centroids[r.i][1]); return { i: r.i, x, y, r: r.r * SBS_R, fill: r.fill, dash: !!rel[r.i], opacity: M.opacity }; });
  }
  const legend = Core.stack.blocks(E, [M], EC.eval, small)[0] || '';
  const val = sel != null ? `<div class="sbs-val"><b>${esc(EC.NM[sel])}</b>: ${esc(ev.a[sel] == null ? T('No data') : ecFmt(M, ev.a[sel]))}</div>` : '';
  const hide = tabs && k !== EC.sideTab;
  return `<figure class="sbs-cell" id="sbsCell${k}"${M.mode === 'fill' ? '' : ' data-sym'}${tabs ? ` role="tabpanel" aria-labelledby="sbsTab${k}"` : ''}${hide ? ' hidden' : ''}>${Core.minimap.svg(P, fills, o)}<figcaption>${val}${legend}</figcaption></figure>`;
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
  const had = box.contains(document.activeElement) ? document.activeElement.id : null;
  box.innerHTML = `<div class="sbs-head"><h2 id="sbsTitle"><span class="ms-icon" aria-hidden="true">grid_view</span>${esc(T('Side by side'))}</h2>`
    + `<label class="sbs-place">${esc(T('Place'))} <select id="sbsPlace"><option value="">${esc(T('Choose a municipality…'))}</option>${EC.NM.slice(0, EC.PR).map((n, i) => `<option value="${i}"${i === sel ? ' selected' : ''}>${esc(n)}</option>`).join('')}</select></label>`
    + `<button type="button" class="btn small" id="sbsClose"><span class="ms-icon" aria-hidden="true">close</span>${esc(T('Back to the map'))}</button></div>`
    + `<p class="sbs-note">${esc(T('Each map has its own classes: compare where values are high or low, not the colors of one map with another.'))}${more > 0 ? ' ' + esc(Tn(more, '{n} more dataset is on the map: the Small multiples view of the workbench shows up to eight.', '{n} more datasets are on the map: the Small multiples view of the workbench shows up to eight.', { n: more })) : ''}${none.length && E.year != null ? ' ' + esc(T('No value for {year}, so not shown: {list}.', { year: E.year, list: none.join(', ') })) : ''}</p>`
    + (tabs ? `<div class="sbs-tabs" role="tablist" aria-label="${esc(T('Datasets'))}">${vis.map((M, k) => `<button type="button" role="tab" id="sbsTab${k}" aria-controls="sbsCell${k}" aria-selected="${k === EC.sideTab}" tabindex="${k === EC.sideTab ? 0 : -1}" data-tab="${k}">${esc(T(EC.V[M.key].label))}</button>`).join('')}</div>` : '')
    + `<div class="sbs-grid n${vis.length}">${vis.map((M, k) => sbsCell(M, k, P, sel, tabs)).join('')}</div>`;
  sbsSizes(box);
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
    const p = e.target.closest('svg [data-i]'); if (p) sbsPick(+p.dataset.i);
  });
  if (!sbsResize) window.addEventListener('resize', sbsResize = () => { const b = $('#sbsView'); if (b) sbsSizes(b); });
  box.addEventListener('change', e => { if (e.target.id === 'sbsPlace' && e.target.value !== '') sbsPick(+e.target.value); });
  box.addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.stopPropagation(); ecSideClose(); return; }
    const t = e.target.closest('[role="tab"]'); if (!t || !['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;   // the tabs of a phone: the arrows move between them
    const n = box.querySelectorAll('[role="tab"]').length, k = +t.dataset.tab;
    EC.sideTab = e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : (k + (e.key === 'ArrowRight' ? 1 : n - 1)) % n;
    e.preventDefault(); ecSideDraw(); const f = $('#sbsTab' + EC.sideTab); if (f) f.focus();
  });
}
