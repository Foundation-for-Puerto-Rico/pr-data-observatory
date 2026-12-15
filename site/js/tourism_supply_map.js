/* The pin map of the Tourism supply page (tourism-supply.html, section 1; HANDOFF decision 131; docs/tourism-supply.md). js/tourism_supply_page.js loads
   it once the page has drawn its figures, with Leaflet; the marker clusters come the first time the groups are asked for. It draws data/tourism_places.json (tourism_supply.py): one pin for each
   counted place that the map may draw, in the colour of its category, every pin on its own (the default, on one canvas) or near ones in groups; or the
   same places as a heat map (density(), places per km²) or counted in hexagons of equal area (js/core/hexbin.js, the main map's grid). Every view
   follows the page's filters: tourism region, municipio, categories and type.
   A withheld place (a private home, a holiday rental of an entire home, a care or shelter service) is not in the file: the page counts it and no map
   draws it. A popup says what a place is and whether its listing had a website, a telephone or a social account; never the address or the number. */
(function (root) {
  'use strict';
  const PR = [[17.87, -67.3], [18.53, -65.22]];   // the main island with Vieques and Culebra
  const SIGNS = [[1, 'With a website'], [2, 'With a telephone'], [4, 'With a social account']];
  /** The signs of digital presence in a place's number (1 a website, 2 a telephone, 4 a social account), as their labels. */
  const signsOf = (n) => SIGNS.filter(([b]) => n & b).map(([, l]) => l);
  /** Whether a municipio (the properties of its outline) is in the area a filter names; false when the filter names none. */
  const inArea = (p, f) => (f.muni ? p.GEOID === f.muni : f.region ? p.region === f.region : false);

  // the heat map: each place spread over the HEAT_KM around it (quartic kernel: the weight falls from the place to 0 at that distance), as places per km²
  const HEAT_KM = 2, HEAT_CELL = 250, R = 6378137, RAD = Math.PI / 180;
  const HEAT = ['#F3E79B', '#FAC484', '#EB7F86', '#B95E9A', '#5C53A5'];   // the site's "sunset" ramp (core/palettes.js), few to many; the other way round on a dark background, so that many always stands out
  const HEAT_DARK = HEAT.slice().reverse();
  /** The density of points [[lat, lng]] on a grid of square cells in the map's projection, so that the picture lies on the map with no distortion:
      { w, h, v (places per km², rows from the north), max, bounds [[south, west], [north, east]], cellKm2 }; null with no point. */
  function density(pts, km = HEAT_KM, cell = HEAT_CELL) {
    if (!pts.length) return null;
    const my = (lat) => R * Math.log(Math.tan(Math.PI / 4 + lat * RAD / 2)), lats = pts.map(p => p[0]), low = (a) => a.reduce((m, v) => Math.min(m, v), Infinity), high = (a) => -low(a.map(v => -v));
    const k = Math.cos((low(lats) + high(lats)) / 2 * RAD), c = cell / k, r = km * 1000 / k;   // a ground metre is 1/k metres of the projection
    const X = pts.map(p => R * p[1] * RAD), Y = lats.map(my), x0 = low(X) - r - c, y1 = high(Y) + r + c;
    const w = Math.ceil((high(X) + r + c - x0) / c), h = Math.ceil((y1 - low(Y) + r + c) / c), v = new Float32Array(w * h), top = 3 / (Math.PI * km * km), n = Math.ceil(r / c), s = c * c / (r * r);
    X.forEach((x, p) => {
      const cx = (x - x0) / c - 0.5, cy = (y1 - Y[p]) / c - 0.5, i0 = Math.round(cx), j0 = Math.round(cy);
      for (let j = Math.max(0, j0 - n); j <= Math.min(h - 1, j0 + n); j++) for (let i = Math.max(0, i0 - n); i <= Math.min(w - 1, i0 + n); i++) {
        const a = i - cx, b = j - cy, q = 1 - (a * a + b * b) * s;
        if (q > 0) v[j * w + i] += top * q * q;
      }
    });
    const lng = (x) => x / R / RAD, lat = (y) => (2 * Math.atan(Math.exp(y / R)) - Math.PI / 2) / RAD;
    return { w, h, v, max: v.reduce((m, a) => Math.max(m, a), 0), bounds: [[lat(y1 - h * c), lng(x0)], [lat(y1), lng(x0 + w * c)]], cellKm2: cell * cell / 1e6 };
  }
  /** The colour of a density at t (0 to 1) of the ramp, as [r, g, b, a]; the lowest part fades out. The ramp runs on the square root of the density:
      San Juan holds over ten times the density of most of the island, and an even scale would leave the rest of the island blank. */
  function heatColor(t, H = HEAT) {
    const x = Math.max(0, Math.min(1, t)) * (H.length - 1), i = Math.min(H.length - 2, Math.floor(x)), at = (h, k) => parseInt(h.slice(1 + 2 * k, 3 + 2 * k), 16);
    return [0, 1, 2].map(k => Math.round(at(H[i], k) + (at(H[i + 1], k) - at(H[i], k)) * (x - i))).concat(Math.round(255 * Math.min(0.85, t * 4)));
  }
  /** The places in a fixed mixed order: where pins cover each other, the colours on top then show in the proportion of the categories. */
  const mixed = (idx) => { const k = (i) => Math.imul(i + 1, 2654435761) >>> 0; return idx.slice().sort((a, b) => k(a) - k(b)); };
  /** The radius of a pin, in pixels, at a zoom: small over the whole island, so that the pins of a town show apart, larger in a street. */
  const pinSize = (z) => (z < 10 ? 2.5 : z < 11 ? 3 : z < 13 ? 4 : z < 15 ? 5.5 : 7.5), edge = (r) => (r > 3.5 ? 1 : 0);   // a white edge would hide the colour of the smallest

  const VIEWS = [['pins', 'Pins'], ['groups', 'Grouped pins'], ['heat', 'Heat map'], ['hex2', 'Hexagons of 2 km²'], ['hex10', 'Hexagons of 10 km²']];

  function start(o) {
    const L = root.L, doc = root.document, { P, D, tr, fmt, esc } = o, M = D.municipios;
    const map = L.map(o.box, { minZoom: 7, maxZoom: 18, zoomSnap: 0.25, scrollWheelZoom: false }).fitBounds(PR);   // quarter steps, so the island fills the frame
    map.on('click', () => map.scrollWheelZoom.enable());   // the wheel scrolls the page until the map is clicked, and again once the pointer leaves
    map.on('mouseout', () => map.scrollWheelZoom.disable());
    map.on('zoomend moveend', () => { const c = map.getCenter(); o.box.dataset.at = [c.lat.toFixed(3), c.lng.toFixed(3), map.getZoom()].join(','); });
    map.attributionControl.addAttribution(o.th('Places © <a href="https://overturemaps.org/">Overture Maps Foundation</a>'));
    let cluster = null;
    const makeCluster = () => L.markerClusterGroup({ chunkedLoading: false,
      maxClusterRadius: 55, disableClusteringAtZoom: 16, spiderfyOnMaxZoom: true, showCoverageOnHover: false });
    map.createPane('outlines'); map.getPane('outlines').style.zIndex = 350; map.getPane('outlines').style.pointerEvents = 'none';
    map.createPane('hexes'); map.getPane('hexes').style.zIndex = 360;
    const icons = {}, markers = new Array(P.places);
    const iconOf = (c) => icons[c] || (icons[c] = L.divIcon({ className: 'ts-pin-wrap', html: `<i class="ts-pin ${o.catClass[c]}"></i>`, iconSize: [16, 16], iconAnchor: [8, 8], popupAnchor: [0, -8] }));
    const at = (i) => [P.lat5[i] / 1e5, P.lng5[i] / 1e5];
    function popup(i) {
      const t = P.type[i], c = P.categories[t], m = P.municipio[i], has = signsOf(P.signs[i]).map(l => tr(l));
      return `<div class="ts-pop"><h4>${esc(P.names[i] || tr('(unnamed)'))}</h4><p><i class="ts-pin ${o.catClass[c]}"></i> ${esc(tr(P.types[t]))} · ${esc(o.catName(c))}</p>
        <p>${esc(M.names[m])} · ${esc(M.region[m])}</p>${has.length ? `<p>${esc(has.join(' · '))}</p>` : ''}</div>`;
    }
    // every pin on its own: circles on one canvas, since thousands of page elements would freeze the map
    const coarse = root.matchMedia && root.matchMedia('(pointer: coarse)').matches, dotPane = map.createPane('dots'), canvas = L.canvas({ pane: 'dots', padding: 0.3, tolerance: coarse ? 8 : 2 });
    const dots = new Array(P.places), tint = {}, same = {};
    P.lat5.forEach((a, i) => { const k = a + ',' + P.lng5[i]; (same[k] = same[k] || []).push(i); });
    const tints = () => Object.keys(o.catClass).forEach(c => { const e = doc.createElement('i'); e.className = o.catClass[c]; o.box.appendChild(e); tint[c] = root.getComputedStyle(e).backgroundColor; e.remove(); });
    const dot = (i) => {
      const c = P.categories[P.type[i]], d = dots[i] || (dots[i] = L.circleMarker(at(i), { pane: 'dots', renderer: canvas, color: '#fff', fillOpacity: 1, bubblingMouseEvents: false }));
      d.options.fillColor = tint[c]; d.options.radius = pinSize(map.getZoom()); d.options.weight = edge(d.options.radius); d.setRadius(d.options.radius); d.i = i;
      return d;
    };
    // one point can hold several places (a mall, a hotel with its restaurants): the popup of its pin lists those on the map
    let on = new Set();
    const here = (i) => [i].concat(same[P.lat5[i] + ',' + P.lng5[i]].filter(j => j !== i && on.has(j)));
    const pins = L.featureGroup().bindPopup((d) => { const a = here(d.i); return (a.length > 1 ? `<p><b>${esc(tr('{n} places at this point', { n: fmt(a.length) }))}</b></p>` : '') + a.map(popup).join(''); }, { maxWidth: 300, maxHeight: 260 })
      .bindTooltip((d) => { const n = here(d.i).length - 1; return esc((P.names[d.i] || tr('(unnamed)')) + (n ? ' +' + fmt(n) : '')); }, { sticky: true });
    map.on('zoomend', () => { const r = pinSize(map.getZoom()); if (map.hasLayer(pins)) pins.eachLayer(d => { if (d.options.radius !== r) d.setStyle({ radius: r, weight: edge(r) }); }); });
    doc.addEventListener('themechange', () => { tints(); pins.eachLayer(d => d.setStyle({ fillColor: tint[P.categories[P.type[d.i]]] })); });
    doc.addEventListener('themechange', () => { if (heatLayer) last(); });
    tints();
    // a marker of the groups is made the first time its place is shown, and kept
    const marker = (i) => markers[i] || (markers[i] = L.marker(at(i), { icon: iconOf(P.categories[P.type[i]]), title: P.names[i] || tr('(unnamed)') }).bindPopup(() => popup(i), { maxWidth: 300 }));

    // the switch over the map: every pin (the default), near pins in groups, a heat map, or hexagons
    o.bar.innerHTML = VIEWS.map(([v, l]) => `<button type="button" data-v="${v}">${esc(tr(l))}</button>`).join('');
    o.bar.onclick = (e) => { const b = e.target.closest('button'); if (b) o.onView(b.dataset.v); };
    let outline = null, hexLayer = null, heatLayer = null, last = null, gen = 0, lastArea = null, shown = 0;
    function outlines(f) {
      if (outline) map.removeLayer(outline);
      outline = L.geoJSON(o.geo, { pane: 'outlines', interactive: false, style: (ft) => ({ className: inArea(ft.properties, f) ? 'ts-out on' : 'ts-out', fill: false }) }).addTo(map);
      const k = f.muni || f.region || '';
      if (k === lastArea) return;   // the view moves when the area changes, not when a category does
      lastArea = k;
      const b = L.latLngBounds([]);
      outline.eachLayer(l => { if (inArea(l.feature.properties, f)) b.extend(l.getBounds()); });
      if (b.isValid()) map.fitBounds(b, { padding: [14, 14], maxZoom: 14 }); else map.fitBounds(PR);
    }
    function hexes(idx, km2, my) {
      const draw = () => {
        if (my !== gen) return;
        const H = root.Core.hexbin, bins = H.bin(idx.map(i => ({ lat: at(i)[0], lng: at(i)[1] })), { area: km2 }), cuts = o.quintiles(bins.cells.map(c => c.n)), top = 4 - cuts.length;
        hexLayer = L.geoJSON({ type: 'FeatureCollection', features: H.features(bins) }, { pane: 'hexes',
          style: (ft) => ({ className: 'ts-hex hd-c' + (o.classOf(ft.properties.n, cuts) + top), weight: 0.5, fillOpacity: 0.78 }),
          onEachFeature: (ft, l) => l.bindTooltip(tr('{n} places drawn in this hexagon', { n: fmt(ft.properties.n) }), { sticky: true }) }).addTo(map);
        const lab = cuts.length ? [tr('under {a}', { a: fmt(cuts[0]) }), ...cuts.slice(0, -1).map((c, i) => tr('{a} to under {b}', { a: fmt(c), b: fmt(cuts[i + 1]) })), tr('{a} or more', { a: fmt(cuts[cuts.length - 1]) })] : [];
        o.legend.innerHTML = lab.length ? `<span>${esc(tr('Places drawn in each hexagon of {a} km²', { a: fmt(km2) }))}:</span>` + lab.map((l, i) => `<span><i class="hd-c${i + top}"></i>${esc(l)}</span>`).join('') : '';
      };
      if (root.Core && root.Core.hexbin) { draw(); return; }
      const s = doc.createElement('script'); s.src = 'js/core/hexbin.js?v=1'; s.onload = draw; doc.body.appendChild(s);
    }
    function heat(idx) {
      const H = density(idx.map(at)), ramp = doc.documentElement.dataset.theme === 'dark' ? HEAT_DARK : HEAT;
      if (!H) return;
      const c = doc.createElement('canvas'), x = c.getContext('2d'); c.width = H.w; c.height = H.h;
      const im = x.createImageData(H.w, H.h);
      const lut = Array.from({ length: 256 }, (_, t) => heatColor(t / 255, ramp));
      H.v.forEach((v, i) => { if (v) im.data.set(lut[Math.round(255 * Math.sqrt(v / H.max))], 4 * i); });
      x.putImageData(im, 0, 0);
      heatLayer = L.imageOverlay(c.toDataURL(), H.bounds, { pane: 'hexes', className: 'ts-heat', alt: tr('Heat map of the tourism places') }).addTo(map);
      const n = (v) => fmt(v, v < 10 ? 1 : 0);
      o.legend.innerHTML = `<span>${esc(tr('Places drawn per km², spread over {a} km around each place', { a: fmt(HEAT_KM) }))}:</span><span>0 <i class="ts-heatbar" style="background:linear-gradient(90deg,transparent,${ramp.join(',')})"></i> ${n(H.max)}</span><span>${esc(tr('middle of the bar: {a}', { a: n(H.max / 4) }))}</span>`;
    }
    /** Draw the places that pass the filter: each as a pin ('pins'), near pins in groups ('groups'), a heat map ('heat'), or counted in hexagons ('hex2', 'hex10'). */
    function update(f, view) {
      const idx = o.pick(P, M.region, f), my = ++gen; last = () => update(f, view);
      const km2 = /^hex(\d+)$/.test(view) ? +view.slice(3) : 0;
      shown = idx.length;
      if (cluster) cluster.clearLayers();
      pins.clearLayers(); on = new Set(idx);
      dotPane.style.zIndex = 400; dotPane.style.display = view === 'pins' ? '' : 'none';   // an empty canvas over the hexagons would take their pointer
      if (view !== 'pins') map.removeLayer(pins);
      if (view !== 'groups' && cluster) map.removeLayer(cluster);
      if (heatLayer) { map.removeLayer(heatLayer); heatLayer = null; }
      if (hexLayer) { map.removeLayer(hexLayer); hexLayer = null; }
      o.legend.innerHTML = '';
      outlines(f);
      o.box.dataset.shown = String(shown); o.box.dataset.view = view;
      o.bar.querySelectorAll('button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === view)));
      if (km2) { hexes(idx, km2, my); return; }
      if (view === 'heat') { heat(idx); return; }
      if (view === 'pins') {
        map.addLayer(pins); mixed(idx).forEach(i => pins.addLayer(dot(i)));
        return;
      }
      if (!cluster && !L.markerClusterGroup) { o.groups().then(() => { if (my === gen) update(f, view); }, (e) => { o.legend.textContent = tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }); }); return; }
      cluster = cluster || makeCluster(); map.addLayer(cluster);
      let i = 0;   // in steps, so a long list does not freeze the page; a newer choice stops the steps of an older one
      const step = () => { if (my !== gen) return; cluster.addLayers(idx.slice(i, i + 4000).map(marker)); i += 4000; if (i < idx.length) root.setTimeout(step, 0); };
      step();
    }
    // the base map (js/core/basemap.js: OpenFreeMap vector tiles under the map's layers), as on the other maps of the Knowledge Area (docs/basemap.md)
    const s = doc.createElement('script'); s.src = 'js/core/basemap.js?v=8';
    s.onload = () => {
      let h = null;
      try { h = root.Core.basemap.leaflet(map); } catch (e) { o.box.dataset.basemap = 'off'; return; }
      doc.addEventListener('themechange', () => { try { if (h && h.set) h.set(root.Core.basemap.defaultOf('2d')); } catch (e) { /* the map keeps its style */ } });
    };
    s.onerror = () => { o.box.dataset.basemap = 'off'; };
    doc.body.appendChild(s);
    root.setTimeout(() => map.invalidateSize(), 0);
    /** Bring one place into view and open its popup, among the single pins (the lists of the page, js/tourism_supply_list.js). */
    function show(i) { map.setView(at(i), Math.max(16, map.getZoom()), { animate: false }); dot(i).fire('click', { latlng: L.latLng(at(i)) }, true); }   // as a click on the pin: the popup belongs to the group of pins
    return { update, map, show, shown: () => shown };
  }

  const api = { start, signsOf, inArea, density, heatColor, pinSize, mixed, HEAT, PR };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.TourismSupplyMap = api;
})(typeof window !== 'undefined' ? window : globalThis);
