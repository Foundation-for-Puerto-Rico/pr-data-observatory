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
    + `<div class="note">${esc(T('The most common class of the 10 m pixels of each cell of about {m} m, from a model reading Sentinel-2 images (about 75% accurate on average); Mona and Desecheo are not drawn. The shares by barrio and year since {y0} are in Explore (Environment).', { m: fmt(lcMeta.pixel_m, 0), y0: 2017 }))}</div>`;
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
if (typeof module === 'object' && module.exports) module.exports = { lcIndex };
