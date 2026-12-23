/* PR Data Observatory core: the region filter of the Layers tab's Reference group, on the 2D map (index.html, Leaflet) and the 3D view (3d.html, MapLibre)
   (docs/regions.md, "The region filter"; HANDOFF decision 113).

   A region is a list of whole municipios, the same list as the map's Region tab and the regional profile (data/geo/regions.json, written by regions.py): the
   Eastern Region of FPR's Eastern Region Strategic Vision (ERSV) and the Puerto Rico Tourism Company's seven tourism regions. No region is defined here.

   Picking a region outlines its municipios, lays a light veil over the rest of the island and frames the map on the region. It does not cut the data layers:
   what is drawn outside the region stays on the map, faded, and every legend, count, ranking and download still covers all of Puerto Rico. (Cutting each layer
   to a region would change what its numbers mean in every panel; the Region tab and the regional profile already give a region's own figures.)

   The same menu lists the legislative districts (decision 127): the 8 senatorial districts (sd-1 to sd-8) and the 40 representative districts (rd-1 to
   rd-40) of the plan of 2022, each representative district with a short hint of where it is ("District 1 · San Juan (Santurce)", from
   data/geo/districts.json, read with the regions file). Their outlines come from data/legislative_districts.geojson (legislative_districts.py), read the first time one is picked; a
   district is not a list of whole municipios, so it is outlined by its own polygons. Its legislators are in the Legislative districts layer (Public money).

   The menu's last group is the 78 municipios, one by one (m- and the county code).

   "Count only this area" (the 2D map, off by default; app.js MapArea, core/area.js) counts the layers of places inside the pick in the Insights and in the
   workbench's Places tab. The module itself still cuts nothing.

   The pick is kept in the address as rg=<id> (core/viewstate.js, docs/view-state.md), in both views and in their links to each other. app.js and twin3d.js load
   this file and the regions file on use: the first time the Reference group opens, or at ready when the address has rg=. */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('regionfilter', typeof window !== 'undefined' ? window : globalThis, function (root, dep) {
  'use strict';
  const { T, esc, num } = dep('text');
  const ID_RE = /^[a-z0-9-]+$/;   // the ids of regions.py: "ersv" and the crosswalk's "reg-…" codes
  const LINE = '#1d2433', VEIL = '#ffffff', VEIL_OPACITY = 0.55;
  const KINDS = [['planning', 'FPR planning regions'], ['tourism', 'Tourism regions'], ['senate', 'Senatorial districts'], ['house', 'Representative districts'], ['muni', 'Municipalities']];   // the optgroups, in this order
  const SENATE = ['San Juan', 'Bayamón', 'Arecibo', 'Mayagüez-Aguadilla', 'Ponce', 'Guayama', 'Humacao', 'Carolina'], ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII'];
  /** The legislative districts as entries of the menu: senatorial district k holds representative districts 5k-4 to 5k (legislative_districts.py checks it). */
  const DISTRICTS = [...SENATE.map((c, i) => ({ id: 'sd-' + (i + 1), kind: 'senate', district: { s: i + 1 }, label: ROMAN[i] + ' ' + c })),
    ...Array.from({ length: 40 }, (_, i) => ({ id: 'rd-' + (i + 1), kind: 'house', district: { n: i + 1 } }))];
  /** A district's representative districts and the others: { inside, outside } features of legislative_districts.geojson. */
  function splitDistrict(features, d) {
    const inside = [], outside = [];
    for (const f of features || []) { const p = f.properties || {}; ((d.n ? p.n === d.n : p.s === d.s) ? inside : outside).push(f); }
    return { inside, outside };
  }

  /** The municipios as entries of the menu, by name; their ids are m- and the county code. */
  const munisOf = (features) => (features || []).map(f => ({ id: 'm-' + codeOf(f), kind: 'muni', ids: [codeOf(f)], label: (f.properties || {}).municipality })).sort((a, b) => a.label.localeCompare(b.label, 'es'));
  const codeOf = (f) => String((f.properties || {}).GEOID || '').slice(0, 5);   // a municipio's county code (municipios.geojson: GEOID)
  /** The region of `id` in `regions`, or null (own ids only: an address cannot name a prototype key). */
  const find = (regions, id) => (typeof id === 'string' && ID_RE.test(id) && (regions || []).find(r => r.id === id)) || null;
  /** A region's municipios and the others: { inside, outside } features of `features` (municipios.geojson), by county code. */
  function split(features, ids) {
    const want = new Set(ids || []), inside = [], outside = [];
    for (const f of features || []) (want.has(codeOf(f)) ? inside : outside).push(f);
    return { inside, outside };
  }
  /** The bounding box of features: [[west, south], [east, north]], or null when there is no coordinate. */
  function bbox(features) {
    let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
    const walk = (a) => { if (typeof a[0] === 'number') { if (a[0] < w) w = a[0]; if (a[0] > e) e = a[0]; if (a[1] < s) s = a[1]; if (a[1] > n) n = a[1]; } else a.forEach(walk); };
    for (const f of features || []) if (f && f.geometry) walk(f.geometry.coordinates);
    return w <= e && s <= n ? [[w, s], [e, n]] : null;
  }
  const lang = () => (root.I18N && root.I18N.lang === 'es' ? 'es' : 'en');
  /** The representative districts with the place hints of data/geo/districts.json (district_view.py): `places` is its districts list, or null when it
   *  did not load (the menu then shows the numbers alone). A number alone tells a reader nothing of where a district is. */
  function withPlaces(places) {
    const by = {};
    for (const p of places || []) if (p && p.place) by[p.id] = p;
    return DISTRICTS.map(d => (by[d.id] ? { ...d, place: by[d.id].place, where: by[d.id].where } : d));
  }
  const inLang = (o, l) => (o && (o[l] || o.en)) || '';
  const nameOf = (r, l) => r.district ? (r.label || (r.place ? T('District {n} · {place}', { n: r.district.n, place: inLang(r.place, l) }) : T('District {n}', { n: r.district.n })))
    : r.kind === 'muni' ? r.label : (r.name && (r.name[l] || r.name.en)) || r.id;
  const longName = (r, l) => r.district ? (r.district.n ? T('Representative district {n}', { n: r.district.n }) + (r.where ? ` (${inLang(r.where, l)})` : '') : T('Senatorial district {r}', { r: r.label })) : nameOf(r, l);
  /** The select's options: "All of Puerto Rico", then each kind's regions in an optgroup, each with its number of municipios. */
  function options(regions, l) {
    const opt = (r) => `<option value="${esc(r.id)}">${esc(nameOf(r, l))}${r.ids && r.kind !== 'muni' ? ` (${r.ids.length})` : ''}</option>`;
    return `<option value="">${esc(T('All of Puerto Rico'))}</option>` + KINDS.map(([k, label]) => {
      const rs = (regions || []).filter(r => r.kind === k);
      return rs.length ? `<optgroup label="${esc(T(label))}">${rs.map(opt).join('')}</optgroup>` : '';
    }).join('');
  }

  /** The 2D map: the veil and the outlines in their own pane, above the data layers' panes and canvas and under the markers and pop-ups; never clickable, so
   *  every layer under it still answers a click. */
  function leaflet(map, L) {
    if (!map.getPane('regionfilter')) { const p = map.createPane('regionfilter'); p.style.zIndex = 410; p.style.pointerEvents = 'none'; }
    const renderer = L.svg({ pane: 'regionfilter' });
    let group = null;
    return {
      show(parts, fit) {
        if (group) map.removeLayer(group);
        const veil = L.geoJSON({ type: 'FeatureCollection', features: parts.outside }, { pane: 'regionfilter', renderer, interactive: false, style: { stroke: false, fillColor: VEIL, fillOpacity: VEIL_OPACITY } });
        const line = L.geoJSON({ type: 'FeatureCollection', features: parts.inside }, { pane: 'regionfilter', renderer, interactive: false, style: { color: LINE, weight: 2.5, opacity: 0.9, fill: false } });
        group = L.layerGroup([veil, line]).addTo(map);
        if (fit && parts.inside.length) map.fitBounds(line.getBounds().pad(0.08));
      },
      clear() { if (group) { map.removeLayer(group); group = null; } },
    };
  }

  /** The 3D view: one GeoJSON source and two layers (the veil, a flat fill draped on the terrain, and the outlines), under the base map's labels (o.before()).
   *  o.fit(bounds) frames the camera (twin3d.js fitTo). A base map switch carries them into the new style (twin3d.js carryStyle). */
  function maplibre(map, o) {
    const SRC = 'region-filter', VEIL_ID = 'region-veil', LINE_ID = 'region-line';
    const tag = (f, inside) => ({ type: 'Feature', geometry: f.geometry, properties: { in: inside ? 1 : 0 } });
    const vis = (v) => [VEIL_ID, LINE_ID].forEach(id => map.getLayer(id) && map.setLayoutProperty(id, 'visibility', v));
    return {
      show(parts, fit) {
        const data = { type: 'FeatureCollection', features: [...parts.outside.map(f => tag(f, false)), ...parts.inside.map(f => tag(f, true))] };
        if (map.getSource(SRC)) map.getSource(SRC).setData(data);
        else map.addSource(SRC, { type: 'geojson', data });
        const before = o && o.before ? o.before() : undefined;
        if (!map.getLayer(VEIL_ID)) map.addLayer({ id: VEIL_ID, type: 'fill', source: SRC, filter: ['==', ['get', 'in'], 0], paint: { 'fill-color': VEIL, 'fill-opacity': VEIL_OPACITY } }, before);
        if (!map.getLayer(LINE_ID)) map.addLayer({ id: LINE_ID, type: 'line', source: SRC, filter: ['==', ['get', 'in'], 1], paint: { 'line-color': LINE, 'line-width': ['interpolate', ['linear'], ['zoom'], 8, 1.6, 12, 3], 'line-opacity': 0.9 } }, before);
        vis('visible');
        const b = fit ? bbox(parts.inside) : null;
        if (b && o && o.fit) o.fit(b);
      },
      clear() { vis('none'); },
    };
  }

  /** Wires the select: its options, its note (aria-describedby) and the drawing. o: { regions, features (municipios.geojson's), view (leaflet() or
   *  maplibre()), value (the address's rg=), fit (frame the map on the address's region: false when the address has its own camera), onPick(id|null),
   *  districts (optional: a function that returns a promise of legislative_districts.geojson; with it the menu also lists the legislative districts),
   *  places (optional: the districts of data/geo/districts.json, for the place hint after each representative district's number), more (optional: a
   *  function of a region of whole municipios that returns one more sentence for its note), scope (optional: a function that returns the sentence on what is
   *  counted inside the area, or null while nothing is: the 2D map's "Count only this area") }. The menu also lists the 78 municipios, one by one.
   *  Returns { set(id) (a pasted address), value(), region() (the picked one, with its `title`, or null), note() (writes the note again) }. */
  function control(sel, o) {
    if (!sel) return null;
    const doc = root.document, note = doc && doc.getElementById(sel.getAttribute('aria-describedby') || ''), first = note ? note.innerHTML : '';
    const all = [...(o.regions || []), ...(o.districts ? withPlaces(o.places) : []), ...munisOf(o.features)];
    const uncut = () => (o.scope && o.scope()) || T('The data layers are not cut: their legends, counts and rankings still cover all of Puerto Rico.');
    let write = null;   // writes the note of the drawn area
    let load = null, turn = 0;   // the districts file, read once; turn: only the last pick draws
    sel.innerHTML = options(all, lang());
    const mark = () => { const G = root.Core && root.Core.glossary; if (note && G && G.mark) try { G.mark(note); } catch (e) { /* the glossary is optional */ } };
    const profile = (q, label) => `<span style="display:block;margin-top:8px"><a class="btn primary" href="profile.html?${q}"><span class="ms-icon" aria-hidden="true">bar_chart</span>${esc(label)}</a></span>`;   // the way to every dataset of the area
    function apply(id, fit) {
      const r = find(all, id), mine = ++turn;
      sel.value = r ? r.id : ''; write = null;
      if (!r) { o.view.clear(); if (note) note.innerHTML = first; return null; }
      if (r.district) {
        load = load || o.districts();
        load.then(doc => {
          if (mine !== turn) return;
          const parts = splitDistrict(doc.features, r.district);
          o.view.show(parts, fit);
          const p = num(parts.inside.reduce((a, f) => a + ((f.properties || {}).p || 0), 0));
          write = () => { note.innerHTML = esc([T('{name}: outlined, and the rest of the island is faded; {p} residents (2020 Census).', { name: longName(r, lang()), p }), uncut(), T('Its legislators are in the Legislative districts layer (Public money).')].join(' ')) + profile('district=' + encodeURIComponent(r.id), T('Every dataset for the district')); mark(); };
          if (note) write();
        }, () => { load = null; if (mine === turn && note) note.textContent = T('The districts could not be loaded. Check your connection and reload the page.'); });
        return r.id;
      }
      const parts = split(o.features, r.ids);
      o.view.show(parts, fit);
      const one = r.kind === 'muni';
      write = () => {
        note.innerHTML = esc((one ? T('{name}: outlined, and the rest of the island is faded.', { name: r.label }) : T('{name}: its {n} municipios are outlined and the rest of the island is faded.', { name: nameOf(r, lang()), n: parts.inside.length })) + ' ' + uncut())
          + (o.more && !one ? ' ' + esc(o.more(r)) : '')   // the 2D map: what can be cut within a region of whole municipios (app.js)
          + profile(one ? 'area=' + r.ids[0] : 'region=' + encodeURIComponent(r.id), one ? T('Every dataset for the municipality') : T('Regional profile: all data'));
        mark();
      };
      if (note) write();
      return r.id;
    }
    sel.disabled = false;
    apply(o.value, o.fit !== false);
    sel.addEventListener('change', () => { const id = apply(sel.value, true); o.onPick(id); });
    const region = () => { const r = find(all, sel.value); return r && { ...r, title: r.district ? longName({ ...r, where: null }, lang()) : nameOf(r, lang()) }; };
    return { set: (id) => apply(id, true), value: () => sel.value || null, region, note: () => { if (note && write) write(); } };
  }

  return { find, split, splitDistrict, munisOf, bbox, options, withPlaces, leaflet, maplibre, control, ID_RE, DISTRICTS };
});
