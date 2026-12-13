/* The pin map of the Tourism supply page (tourism-supply.html, section 1; HANDOFF decision 131; docs/tourism-supply.md). js/tourism_supply_page.js loads
   it once the page has drawn its figures, with Leaflet and its marker clusters. It draws data/tourism_places.json (tourism_supply.py): one pin for each
   counted place that the map may draw, in the colour of its category, in clusters; or the same places counted in hexagons of equal area
   (js/core/hexbin.js, the main map's grid). The pins follow the page's filters: tourism region, municipio, categories and type.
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

  function start(o) {
    const L = root.L, doc = root.document, { P, D, tr, fmt, esc } = o, M = D.municipios;
    const map = L.map(o.box, { minZoom: 7, maxZoom: 18, zoomSnap: 0.25, scrollWheelZoom: false }).fitBounds(PR);   // quarter steps, so the island fills the frame
    map.on('click', () => map.scrollWheelZoom.enable());   // the wheel scrolls the page until the map is clicked, and again once the pointer leaves
    map.on('mouseout', () => map.scrollWheelZoom.disable());
    map.on('zoomend moveend', () => { const c = map.getCenter(); o.box.dataset.at = [c.lat.toFixed(3), c.lng.toFixed(3), map.getZoom()].join(','); });
    const cluster = L.markerClusterGroup({ attribution: o.th('Places © <a href="https://overturemaps.org/">Overture Maps Foundation</a>'), chunkedLoading: false,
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
    // a marker is made the first time its place is shown, and kept
    const marker = (i) => markers[i] || (markers[i] = L.marker(at(i), { icon: iconOf(P.categories[P.type[i]]), title: P.names[i] || tr('(unnamed)') }).bindPopup(() => popup(i), { maxWidth: 300 }));

    let outline = null, hexLayer = null, gen = 0, lastArea = null, shown = 0;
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
    /** Draw the places that pass the filter, as pins or counted in hexagons ('pins', 'hex2', 'hex10'). */
    function update(f, view) {
      const idx = o.pick(P, M.region, f), my = ++gen, km2 = /^hex(\d+)$/.test(view) ? +view.slice(3) : 0;
      shown = idx.length;
      cluster.clearLayers();
      if (hexLayer) { map.removeLayer(hexLayer); hexLayer = null; }
      o.legend.innerHTML = '';
      outlines(f);
      o.box.dataset.shown = String(shown); o.box.dataset.view = km2 ? 'hex' + km2 : 'pins';
      if (km2) { if (map.hasLayer(cluster)) map.removeLayer(cluster); hexes(idx, km2, my); return; }
      if (!map.hasLayer(cluster)) map.addLayer(cluster);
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
    /** Bring one place into view, out of its cluster, and open its popup (the lists of the page, js/tourism_supply_list.js). */
    function show(i) { const m = marker(i); if (!cluster.hasLayer(m)) cluster.addLayer(m); cluster.zoomToShowLayer(m, () => m.openPopup()); }
    return { update, map, show, shown: () => shown };
  }

  const api = { start, signsOf, inArea, PR };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.TourismSupplyMap = api;
})(typeof window !== 'undefined' ? window : globalThis);
