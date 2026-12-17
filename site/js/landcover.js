/* PR Data Observatory: the Land cover layer of the 2D map (GeoAI sources step B, HANDOFF decision 91; docs/land-cover.md). app.js loads this file and its Spanish
   (I18N.load('landcover')) the first time the layer is switched on (landcoverLoad), so the map's first load does not carry them (docs/performance.md).
   The image is landcover.py's: each 60 m cell's most common class in the latest year of Impact Observatory's 10 m land cover map (Impact Observatory, Microsoft
   and Esri; CC BY 4.0), one cell per pixel, indexed colors. Its legend lets a reader untick classes: the browser repaints the picture without them, keeping every
   other pixel as it is. A click gives the class of the cell under the point. */
map.createPane('landcover'); map.getPane('landcover').style.zIndex = 351;   // under the slope (352), landslide (353) and soil (356) layers
let lcMeta = null, lcLayer = null, lcP = null, lcPix = null, lcUrl = null;
const lcHidden = new Set();
const lcHex = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
/** The class index (1..N, 0 = none) of each pixel, read once from the picture by matching its colors to the classes' colors. */
function lcIndex(img, classes) {
  const W = img.naturalWidth, H = img.naturalHeight, cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0);
  const d = cx.getImageData(0, 0, W, H).data, idx = new Uint8Array(W * H), rgb = classes.map(c => lcHex(c.color));
  for (let i = 0, p = 0; i < idx.length; i++, p += 4) {
    if (d[p + 3] < 128) continue;
    let best = 0, bd = Infinity;
    for (let k = 0; k < rgb.length; k++) { const dd = Math.abs(d[p] - rgb[k][0]) + Math.abs(d[p + 1] - rgb[k][1]) + Math.abs(d[p + 2] - rgb[k][2]); if (dd < bd) { bd = dd; best = k + 1; } }
    idx[i] = best;
  }
  return { W, H, idx };
}
function landcoverOpen() {
  return lcP || (lcP = (async () => {
    lcMeta = await getJson('data/landcover_surface.json', T('land cover'));
    const img = new Image(); img.src = 'data/' + lcMeta.image; await img.decode();
    lcPix = lcIndex(img, lcMeta.classes);
  })().catch(e => { lcP = null; throw e; }));
}
async function landcoverOn() {
  await landcoverOpen();
  const [w, s, e, n] = lcMeta.bounds;
  if (!lcLayer) lcLayer = L.imageOverlay('data/' + lcMeta.image, [[s, w], [n, e]], { pane: 'landcover', opacity: .8, interactive: false, attribution: T('Land cover: Impact Observatory, Microsoft and Esri (CC BY 4.0)') });
  if ($('#lyLandcover').checked) { lcLayer.addTo(map); landcoverPaint(); }
}
function landcoverOff() { if (lcLayer) map.removeLayer(lcLayer); }
/** The picture without the unticked classes (the original when none is unticked), and the legend. */
function landcoverPaint() {
  if (!lcLayer || !lcPix) return;
  if (lcUrl) { URL.revokeObjectURL(lcUrl); lcUrl = null; }
  if (!lcHidden.size) lcLayer.setUrl('data/' + lcMeta.image);
  else {
    const { W, H, idx } = lcPix, cv = document.createElement('canvas'); cv.width = W; cv.height = H;
    const cx = cv.getContext('2d'), im = cx.createImageData(W, H), rgb = lcMeta.classes.map(c => lcHex(c.color)), show = lcMeta.classes.map(c => !lcHidden.has(c.key));
    for (let i = 0, p = 0; i < idx.length; i++, p += 4) { const k = idx[i]; if (k && show[k - 1]) { const c = rgb[k - 1]; im.data[p] = c[0]; im.data[p + 1] = c[1]; im.data[p + 2] = c[2]; im.data[p + 3] = 255; } }
    cx.putImageData(im, 0, 0);
    cv.toBlob(b => { lcUrl = URL.createObjectURL(b); lcLayer.setUrl(lcUrl); });
  }
  const row = (c) => `<label class="row lu-cls"><input type="checkbox" data-lc="${esc(c.key)}"${lcHidden.has(c.key) ? '' : ' checked'}><span class="sw" style="background:${c.color}"></span>${esc(T(c.en))}</label>`;
  $('#landcoverLegend').innerHTML = `<div class="legend-title">${esc(T('Land cover in {y}', { y: lcMeta.year }))} <small>${esc(T('untick to hide'))}</small></div>`
    + lcMeta.classes.map(row).join('')
    + `<div class="note">${esc(T('The most common class of the 10 m pixels of each cell of about {m} m, from a model reading Sentinel-2 images (about 75% accurate on average); Mona and Desecheo are not drawn. The shares by barrio and year since {y0} are in Explore (Environment).', { m: fmt(lcMeta.pixel_m, 0), y0: 2017 }))} ${esc(T('Built area takes in the yards and trees between homes: a second map (ESA WorldCover) reads 9% of the land as built in 2021, this one 25%.'))}</div>`;
  $('#landcoverLegend').querySelectorAll('[data-lc]').forEach(b => { b.onchange = () => { if (b.checked) lcHidden.delete(b.dataset.lc); else lcHidden.add(b.dataset.lc); landcoverPaint(); }; });
}
/** The class under a point, for the map's pop-up. */
function landcoverAt(ll) {
  if (!lcPix || !lcMeta) return [];
  const [w, s, e, n] = lcMeta.bounds, my = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360)), x = ll.lng, y = ll.lat, { W, H, idx } = lcPix;
  if (!(x >= w && x < e && y >= s && y < n)) return [];
  const c = Math.min(W - 1, Math.floor((x - w) / (e - w) * W)), r = Math.min(H - 1, Math.max(0, Math.floor((my(n) - my(y)) / (my(n) - my(s)) * H))), k = idx[r * W + c];
  if (!k) return [];
  const cl = lcMeta.classes[k - 1];
  if (lcHidden.has(cl.key)) return [];
  return [`<div class="pop-sec"><b>${esc(T('Land cover in {y}', { y: lcMeta.year }))}</b>: ${esc(T(cl.en))}<br><small>${esc(T('Most common class of the cell of about 60 m under the point (Impact Observatory 10 m map).'))}</small></div>`];
}
window.landcoverOn = landcoverOn; window.landcoverOff = landcoverOff; window.landcoverAt = landcoverAt;
/* Land cover change (docs/land-cover.md): the cells that held one class through 2017-2019 and another through 2022-2024 (landcover_change.py). The picture has one
   color per pair of old and new class; the page draws the new class's color. A 60 m cell is a fraction of a screen pixel at the island's scale, so when the map is
   zoomed out the page draws squares of several cells, each in the class most of its changed cells became, and the legend says so. */
map.createPane('landcoverchange'); map.getPane('landcoverchange').style.zIndex = 351;   // after the land cover pane, so over it
let lccMeta = null, lccPix = null, lccP = null, lccLayer = null, lccUrl = null, lccDrawn = null, lccStep = 0;
const lccHidden = new Set();
const lccSpan = (ys) => ys[0] + '–' + ys[ys.length - 1];
/** True over a dark base map or a satellite picture, where two classes are drawn lighter (meta.classes[].color_dark). */
const lccDark = () => (typeof bmH !== 'undefined' && bmH ? ['dark', 'fiord', 'imagery'].includes(bmH.name) : document.documentElement.dataset.theme === 'dark');
let lccWasDark = false;
/** Cells on a side of a drawn square at a zoom: 1 where a cell covers about a screen pixel or more. */
const lccBlock = (zoom) => (zoom >= 11 ? 1 : zoom >= 10 ? 3 : 5);
/** Per square of `k` cells, the pair (index of meta.pairs + 1, 0 = none) most of its changed cells have, among the pairs `show` lets through; `part` is the share of its cells with one. */
function lccBlocks({ W, H, idx }, k, n, show) {
  const bw = Math.ceil(W / k), bh = Math.ceil(H / k), out = new Uint8Array(bw * bh), part = new Float32Array(bw * bh), cnt = new Uint16Array(n + 1);
  for (let r = 0; r < bh; r++) for (let c = 0; c < bw; c++) {
    let best = 0, some = 0; cnt.fill(0);
    for (let y = r * k; y < Math.min(H, (r + 1) * k); y++) for (let x = c * k; x < Math.min(W, (c + 1) * k); x++) { const v = idx[y * W + x]; if (v && show(v)) { some++; if (++cnt[v] > cnt[best]) best = v; } }
    out[r * bw + c] = best; part[r * bw + c] = some / (k * k);
  }
  return { W: bw, H: bh, idx: out, part, k };
}
/** The squares `d` of `k` cells as a picture, each in the color rgb[its value - 1], fainter where fewer of its cells have one when `faint`: calls cb(url, its corners). */
function lccImage(d, k, [w, s, e, n], pix, rgb, cb, faint = false) {
  const cv = document.createElement('canvas'); cv.width = d.W; cv.height = d.H;
  const cx = cv.getContext('2d'), im = cx.createImageData(d.W, d.H);
  for (let i = 0, p = 0; i < d.idx.length; i++, p += 4) { const v = d.idx[i]; if (v) { const c = rgb[v - 1]; im.data[p] = c[0]; im.data[p + 1] = c[1]; im.data[p + 2] = c[2]; im.data[p + 3] = faint ? Math.round(255 * Math.max(0.12, d.part[i])) : 255; } }
  cx.putImageData(im, 0, 0);
  // the last square of each row and column can reach past the picture: the corners move out by the same amount
  const my = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360)), yn = my(n), ys = yn - (yn - my(s)) * d.H * k / pix.H;
  cv.toBlob(b => cb(URL.createObjectURL(b), [[(2 * Math.atan(Math.exp(ys)) - Math.PI / 2) * 180 / Math.PI, w], [n, w + (e - w) * d.W * k / pix.W]]));
}
/** The value drawn at a point: of the cell, or of the square of `k` cells there (0 = none). */
function lccValue(d, [w, s, e, n], pix, ll) {
  const my = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360));
  const c = Math.floor((ll.lng - w) / (e - w) * pix.W / d.k), r = Math.floor((my(n) - my(ll.lat)) / (my(n) - my(s)) * pix.H / d.k);
  return c >= 0 && c < d.W && r >= 0 && r < d.H ? d.idx[r * d.W + c] : 0;
}
async function landcoverChangeOn() {
  await (lccP || (lccP = (async () => {
    lccMeta = await getJson('data/landcover_surface_change.json', T('land cover change'));
    const img = new Image(); img.src = 'data/' + lccMeta.image; await img.decode();
    lccPix = lcIndex(img, lccMeta.pairs);
    map.on('zoomend', () => { if (lccLayer && map.hasLayer(lccLayer) && lccBlock(map.getZoom()) !== lccStep) landcoverChangePaint(); });
  })().catch(e => { lccP = null; throw e; })));
  if ($('#lyLandcoverChange').checked) landcoverChangePaint();
}
function landcoverChangeOff() { if (lccLayer) map.removeLayer(lccLayer); }
function landcoverChangePaint() {
  const k = lccStep = lccBlock(map.getZoom()), P = lccMeta.pairs, byKey = new Map(lccMeta.classes.map(c => [c.key, c]));
  const d = lccDrawn = lccBlocks(lccPix, k, P.length, v => !lccHidden.has(P[v - 1].to));
  const dark = lccWasDark = lccDark(), col = (c) => (dark ? c.color_dark : c.color), rgb = P.map(p => lcHex(col(byKey.get(p.to))));
  lccImage(d, k, lccMeta.bounds, lccPix, rgb, (url, box) => {
    if (d !== lccDrawn) { URL.revokeObjectURL(url); return; }        // a later paint replaced this one
    const old = lccUrl; lccUrl = url;
    if (!lccLayer) lccLayer = L.imageOverlay(lccUrl, box, { pane: 'landcoverchange', className: 'lcc-img', interactive: false, attribution: T('Land cover: Impact Observatory, Microsoft and Esri (CC BY 4.0)') });
    else { lccLayer.setUrl(lccUrl); lccLayer.setBounds(box); }
    if (old) URL.revokeObjectURL(old);
    if ($('#lyLandcoverChange').checked) lccLayer.addTo(map);
  });
  const row = (c) => `<label class="row lu-cls"><input type="checkbox" data-lcc="${esc(c.key)}"${lccHidden.has(c.key) ? '' : ' checked'}><span class="sw" style="background:${col(c)}"></span>${esc(T(c.en))} <small>${esc(T('{n} ha', { n: fmt(c.became_ha, 0) }))}</small></label>`;
  const el = $('#landcoverChangeLegend');
  el.innerHTML = `<div class="legend-title">${esc(T('Land that became, {a} to {b}', { a: lccSpan(lccMeta.first), b: lccSpan(lccMeta.last) }))} <small>${esc(T('untick to hide'))}</small></div>`
    + lccMeta.classes.map(row).join('')
    + `<div class="note">${k > 1 ? esc(T('Squares of {m} m are drawn larger than the land that changed; zoom in to see each 60 m cell.', { m: fmt(k * 60, 0) })) + ' ' : ''}${esc(T('A cell counts only if it held one class in all three years of each period; {p}% of the land changed this way. Another {u}% of the cells had no steady class and are not judged. The maps are about 75% accurate on average, and almost none of the new trees stand where Hurricane María took tree cover in 2017 (see Tree cover loss).', { p: fmt(lccMeta.changed_pct, 1), u: fmt(lccMeta.unsettled_pct, 0) }))} ${esc(T('Changes between trees and built area are the least certain: many are homes among trees that the maps read one way and then the other.'))}</div>`;
  el.querySelectorAll('[data-lcc]').forEach(b => { b.onchange = () => { if (b.checked) lccHidden.delete(b.dataset.lcc); else lccHidden.add(b.dataset.lcc); landcoverChangePaint(); }; });
}
/** The old and new class under a point, for the map's pop-up: of the cell, or of most changed cells of the square drawn there. */
function landcoverChangeAt(ll) {
  if (!lccDrawn) return [];
  const k = lccDrawn.k, v = lccValue(lccDrawn, lccMeta.bounds, lccPix, ll);
  if (!v) return [];
  const p = lccMeta.pairs[v - 1], name = (key) => T(lccMeta.classes.find(x => x.key === key).en);
  return [`<div class="pop-sec"><b>${esc(T('Land cover change'))}</b>: ${esc(T('{a} in {p}, {b} in {q}', { a: name(p.from), p: lccSpan(lccMeta.first), b: name(p.to), q: lccSpan(lccMeta.last) }))}<br><small>${esc(k > 1 ? T('Most common change in the {m} m square under the point.', { m: fmt(k * 60, 0) }) : T('Most common class of the 60 m cell under the point, the same in all three years of each period.'))}</small></div>`];
}
/** Called when the base map has changed: new colors when it went from light to dark or back. */
function landcoverChangeBase() { if (lccLayer && map.hasLayer(lccLayer) && lccDark() !== lccWasDark) landcoverChangePaint(); }
window.landcoverChangeBase = landcoverChangeBase;
window.landcoverChangeOn = landcoverChangeOn; window.landcoverChangeOff = landcoverChangeOff; window.landcoverChangeAt = landcoverChangeAt;
/* Tree cover loss (docs/tree-cover-loss.md): the 60 m cells where at least half of the land lost its tree cover, from Hansen Global Forest Change (treeloss.py). The
   picture has one color per year; the page draws the color of the year's period and the pop-up gives the year. */
map.createPane('treeloss'); map.getPane('treeloss').style.zIndex = 351;
let tlMeta = null, tlPix = null, tlP = null, tlLayer = null, tlUrl = null, tlDrawn = null;
const tlHidden = new Set(), tlSpan = (p) => (p.from === p.to ? String(p.from) : p.from + '–' + p.to);
const tlPeriod = (meta, v) => meta.periods.findIndex(p => p.from <= meta.years[v - 1].year && meta.years[v - 1].year <= p.to);
async function treeLossOn() {
  await (tlP || (tlP = (async () => {
    tlMeta = await getJson('data/treeloss_surface.json', T('tree cover loss'));
    const img = new Image(); img.src = 'data/' + tlMeta.image; await img.decode();
    tlPix = lcIndex(img, tlMeta.years);
    map.on('zoomend', () => { if (tlLayer && map.hasLayer(tlLayer) && lccBlock(map.getZoom()) !== tlDrawn.k) treeLossPaint(); });
  })().catch(e => { tlP = null; throw e; })));
  if ($('#lyTreeLoss').checked) treeLossPaint();
}
function treeLossOff() { if (tlLayer) map.removeLayer(tlLayer); }
function treeLossPaint() {
  const per = tlMeta.years.map((y, i) => tlPeriod(tlMeta, i + 1)), k = lccBlock(map.getZoom());
  const d = tlDrawn = lccBlocks(tlPix, k, per.length, v => !tlHidden.has(per[v - 1]));
  lccImage(d, k, tlMeta.bounds, tlPix, per.map(i => lcHex(tlMeta.periods[i].color)), (url, box) => {
    if (d !== tlDrawn) { URL.revokeObjectURL(url); return; }
    const old = tlUrl; tlUrl = url;
    if (!tlLayer) tlLayer = L.imageOverlay(url, box, { pane: 'treeloss', className: 'lcc-img', interactive: false, attribution: T('Tree cover loss: Hansen/UMD/Google/USGS/NASA (CC BY 4.0)') });
    else { tlLayer.setUrl(url); tlLayer.setBounds(box); }
    if (old) URL.revokeObjectURL(old);
    if ($('#lyTreeLoss').checked) tlLayer.addTo(map);
  }, true);
  const name = (p) => (p.from === 2017 ? T('{y}, the year of Hurricane María', { y: 2017 }) : tlSpan(p)), el = $('#treeLossLegend');
  el.innerHTML = `<div class="legend-title">${esc(T('Tree cover lost in'))} <small>${esc(T('untick to hide'))}</small></div>`
    + tlMeta.periods.map((p, i) => `<label class="row lu-cls"><input type="checkbox" data-tl="${i}"${tlHidden.has(i) ? '' : ' checked'}><span class="sw" style="background:${p.color}"></span>${esc(name(p))} <small>${fmt(p.lost_pct, 1)}%</small></label>`).join('')
    + `<div class="note">${k > 1 ? esc(T('In squares of {m} m: the stronger the color, the more of the square lost its tree cover. Zoom in to see each 60 m cell.', { m: fmt(k * 60, 0) })) + ' ' : ''}${esc(T('Cells of about 60 m where at least half of the land lost its tree cover. The percentages are of the tree cover of 2000 ({p}% of the land).', { p: fmt(tlMeta.tree_cover_2000_pct, 0) }))} ${esc(T('Damage by a hurricane, fire and clearing all count, even where the trees grew back: it is not deforestation. In the land cover maps, land hit in 2017 still reads as trees. Years before 2011 were made with an older method.'))}</div>`;
  el.querySelectorAll('[data-tl]').forEach(b => { b.onchange = () => { const i = Number(b.dataset.tl); if (b.checked) tlHidden.delete(i); else tlHidden.add(i); treeLossPaint(); }; });
}
/** The year under a point, for the map's pop-up. */
function treeLossAt(ll) {
  const v = tlDrawn ? lccValue(tlDrawn, tlMeta.bounds, tlPix, ll) : 0;
  if (!v) return [];
  return [`<div class="pop-sec"><b>${esc(T('Tree cover loss'))}</b>: ${esc(T('in {y}', { y: tlMeta.years[v - 1].year }))}<br><small>${esc(tlDrawn.k > 1 ? T('Most common year of the loss in the {m} m square under the point.', { m: fmt(tlDrawn.k * 60, 0) }) : T('The year most of the loss in this 60 m cell was detected. The trees may have grown back.'))}</small></div>`];
}
window.treeLossOn = treeLossOn; window.treeLossOff = treeLossOff; window.treeLossAt = treeLossAt;
if (typeof module === 'object' && module.exports) module.exports = { lcIndex, lccBlock, lccBlocks, lccValue, tlPeriod };
