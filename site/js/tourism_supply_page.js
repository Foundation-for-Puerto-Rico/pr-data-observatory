/* Tourism supply, a page of the Knowledge Area (tourism-supply.html; HANDOFF decision 131, step 1; docs/tourism-supply.md).
   Reads data/tourism_supply.json (tourism_supply.py: the tourism places of Overture Maps counted by category, type, municipio and tourism region, and
   the Tourism Company's endorsed lodging) and data/municipios.geojson, and draws
     1 the places on a map, one pin each (js/tourism_supply_map.js, loaded after the figures are drawn, reads data/tourism_places.json), with the four
       categories as parts of a whole and the types as bars; a tourism region, a municipio, the categories or a type can be chosen, and all three follow,
     2 a map of the 78 municipios shaded by a category, and their table,
     3 the seven tourism regions, category by category,
     4 the places to stay: Overture's listings beside the endorsed lodging and its rooms,
     5 digital presence: the places whose listing had a website, a telephone or a social account, by category, municipio and type,
     6 density, variety and concentration: places per km² and per 1,000 residents, the effective number of types, and the busiest barrio.
   tourism_supply.json holds counts only: no name, point or contact detail of a place (tourism_supply.py --check). tourism_places.json holds the places
   the main map already draws, and no withheld place. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const fmt = (v, d = 0) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])));
  const CATS = ['ATTRACTIONS', 'GASTRONOMY', 'ACCOMMODATIONS', 'VISITOR_SERVICES'];
  const CAT_LABEL = { ATTRACTIONS: 'Attractions', GASTRONOMY: 'Gastronomy', ACCOMMODATIONS: 'Accommodations', VISITOR_SERVICES: 'Visitor Services' };
  const CAT_CLASS = { ATTRACTIONS: 'ts-a', GASTRONOMY: 'ts-g', ACCOMMODATIONS: 'ts-l', VISITOR_SERVICES: 'ts-v' };
  const MEASURES = [['places', 'All tourism places'], ...CATS.map(c => [c, CAT_LABEL[c]])];
  const SIGNS = [['with_website', 'With a website'], ['with_phone', 'With a telephone'], ['with_social', 'With a social account'], ['presence3', 'With all three']];
  const LEVELS = ['presence0', 'presence1', 'presence2', 'presence3'];
  const SHAPES = [['per_km2', 'Places per km²', 1], ['per_1000', 'Places per 1,000 residents', 1], ['diversity', 'Effective number of types', 1], ['top_barrio_share', 'Share in the busiest barrio', 0]];
  const LEVEL_LABEL = ['None of the three', 'One', 'Two', 'All three'];

  /** Four cuts that split the values into five classes of about the same size, rounded to whole numbers or to `digits` decimals. */
  function quintiles(values, digits = 0) {
    const a = values.filter(v => v != null && isFinite(v)).sort((p, q) => p - q);
    if (!a.length) return [];
    const k = Math.pow(10, digits);
    const at = (p) => { const x = (a.length - 1) * p, i = Math.floor(x), f = x - i; return Math.round((a[i] + (i + 1 < a.length ? (a[i + 1] - a[i]) * f : 0)) * k) / k; };
    return [...new Set([0.2, 0.4, 0.6, 0.8].map(at))];   // equal cuts (many municipios with the same small count) are one cut
  }
  /** The class of a value, 0 (lowest) upward: the number of cuts it reaches; -1 when there is no value. */
  const classOf = (v, cuts) => v == null || !isFinite(v) ? -1 : cuts.filter(c => v >= c).length;
  /** The share of a part in a whole as a percent, or null when the whole is zero. */
  const share = (part, whole) => (whole > 0 ? 100 * part / whole : null);
  /** A count per km² of land, and per 1,000 residents; null where there is no land or nobody. */
  const perKm2 = (n, km2) => (km2 > 0 ? n / km2 : null);
  const per1000 = (n, residents) => (residents > 0 ? 1000 * n / residents : null);
  /** An area row with its two densities added: { ...row, per_km2, per_1000 }. */
  const withDensity = (r) => ({ ...r, per_km2: perKm2(r.places, r.km2), per_1000: per1000(r.places, r.residents) });
  /** The digital presence of the four categories and of all places, summed from the types: [{ key, places, with_website, ..., presence3 }], all places first. */
  function presenceByCategory(types) {
    const keys = ['places', ...SIGNS.map(x => x[0]).filter(k => k !== 'presence3'), ...LEVELS], zero = () => Object.fromEntries(keys.map(k => [k, 0]));
    const all = { key: 'all', ...zero() }, by = Object.fromEntries(CATS.map(c => [c, { key: c, ...zero() }]));
    types.forEach(t => keys.forEach(k => { by[t.category][k] += t[k] || 0; all[k] += t[k] || 0; }));
    return [all, ...CATS.map(c => by[c])];
  }
  /** The places that pass a filter, counted from the places of each type in each municipio (municipios.type_counts): { places, cats: { CATEGORY: n },
      types: [n for each type] }. A filter is { cats: [the categories shown], type: '' or a type, region: '' or a tourism region, muni: '' or a municipio code }. */
  function tallyCube(D, f) {
    const M = D.municipios, T = D.types, cats = new Set(f.cats || CATS);
    const out = { places: 0, cats: Object.fromEntries(CATS.map(c => [c, 0])), types: T.map(() => 0) };
    M.ids.forEach((id, i) => {
      if ((f.muni && id !== f.muni) || (f.region && M.region[i] !== f.region)) return;
      M.type_counts[i].forEach((n, j) => { if (!n || !cats.has(T[j].category) || (f.type && T[j].type !== f.type)) return; out.places += n; out.cats[T[j].category] += n; out.types[j] += n; });
    });
    return out;
  }
  /** The pins that pass a filter: their positions in the columns of tourism_places.json. regions is the tourism region of each municipio, in the file's order. */
  function pickPins(P, regions, f) {
    const cats = new Set(f.cats || CATS), mi = f.muni ? P.municipios.indexOf(f.muni) : -1, ti = f.type ? P.types.indexOf(f.type) : -1, out = [];
    for (let i = 0; i < P.places; i++) {
      const m = P.municipio[i], t = P.type[i];
      if ((f.muni && m !== mi) || (f.region && regions[m] !== f.region) || !cats.has(P.categories[t]) || (f.type && t !== ti)) continue;
      out.push(i);
    }
    return out;
  }
  /** The rows of a section by area (municipios or regions), in the order asked. */
  function rows(sec, sort) {
    const keys = Object.keys(sec).filter(k => k !== 'names' && k !== 'ids');
    const out = sec.names.map((name, i) => { const r = { name, id: sec.ids ? sec.ids[i] : name }; keys.forEach(k => { r[k] = sec[k][i]; }); return r; });
    const [k, dir] = sort, text = (k === 'name' || k === 'region');
    return out.sort((p, q) => (text ? String(p[k]).localeCompare(String(q[k]), 'es') : (p[k] - q[k])) * dir || p.name.localeCompare(q.name, 'es'));
  }
  /** The arcs of a ring chart: [{ key, value, a0, a1 }] in turns (0 to 1), in the order given; parts of zero are left out. */
  function arcs(parts) {
    const total = parts.reduce((s, p) => s + p.value, 0);
    let at = 0;
    return total > 0 ? parts.filter(p => p.value > 0).map(p => { const a0 = at; at += p.value / total; return { key: p.key, value: p.value, a0, a1: at }; }) : [];
  }
  /** The SVG path of one arc of a ring between two radii, centred on (c, c). */
  function ringPath(a0, a1, c, r1, r0) {
    const pt = (a, r) => { const t = 2 * Math.PI * a - Math.PI / 2; return (c + r * Math.cos(t)).toFixed(2) + ' ' + (c + r * Math.sin(t)).toFixed(2); };
    const end = Math.min(a1, a0 + 0.9999), big = end - a0 > 0.5 ? 1 : 0;
    return `M${pt(a0, r1)}A${r1} ${r1} 0 ${big} 1 ${pt(end, r1)}L${pt(end, r0)}A${r0} ${r0} 0 ${big} 0 ${pt(a0, r0)}Z`;
  }
  /** The outlines of the municipios as SVG paths, 900 units wide: { W, H, paths: [{ id, d }] }. */
  function projectGeo(geo) {
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    const rings = (g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates);
    geo.features.forEach(f => rings(f.geometry).forEach(p => p.forEach(r => r.forEach(([x, y]) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }))));
    const k = Math.cos(18.2 * Math.PI / 180), W = 900, sc = W / ((x1 - x0) * k), H = Math.ceil((y1 - y0) * sc);
    const pt = ([x, y]) => ((x - x0) * k * sc).toFixed(1) + ',' + ((y1 - y) * sc).toFixed(1);
    const path = (g) => rings(g).map(p => p.map(r => { let last = '', s = ''; r.forEach(c => { const q = pt(c); if (q !== last) { s += (s ? 'L' : 'M') + q; last = q; } }); return s + 'Z'; }).join('')).join('');
    return { W, H, paths: geo.features.map(f => ({ id: f.properties.GEOID, d: path(f.geometry) })) };
  }
  root.TourismSupplyPage = { quintiles, classOf, share, rows, arcs, ringPath, projectGeo, presenceByCategory, perKm2, per1000, withDensity, tallyCube, pickPins, CATS, CAT_LABEL, SIGNS, LEVELS, SHAPES };
  if (!doc || !$('#tsMap')) return;

  let D, PROJ, PINS = null, MAP = null, S = { f: { cats: CATS.slice(), type: '', region: '', muni: '' }, view: 'pins', measure: 'places', sort: ['places', -1], sign: 'with_website', psort: ['with_website', -1], shape: 'per_km2', ssort: ['per_km2', -1] };
  const fail = (el, e) => { el.innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; };
  const catName = (c) => tr(CAT_LABEL[c]);
  const key = (c) => `<i class="${CAT_CLASS[c]}"></i>`;
  fetchJson('data/tourism_supply.json').then((d) => {
    D = d; fromLink(); filters(); mapLinks(); ring(); types(); read(); table(); regions(); stay(); signs(); levels(); typePresence(); shapeTable(); shapeRegions();
    lib({ src: 'js/tourism_supply_change.js?v=1' }).then(() => root.TourismSupplyChange.start({ box: $('#tsChange'), tr, fmt, esc: esc_, cats: CATS, catName, catClass: CAT_CLASS }));   // 8 change over time
    lib({ src: 'js/tourism_supply_east.js?v=1' }).then(() => root.TourismSupplyEast.start({ D, box: $('#tsEast'), tr, fmt, esc: esc_, cats: CATS, catName, catClass: CAT_CLASS }));   // 7 the Eastern Region baseline
    fetchJson('data/municipios.geojson').then((g) => { PROJ = projectGeo(g); loadMap(g); mapControls(); map(); presenceControls(); presenceMap(); shapeControls(); shapeMap(); }, (e) => fail($('#tsMap'), e));
  }, (e) => fail($('#tsRing'), e));

  // 1 the places on a map, with the four categories as parts of a whole and the types as bars: all three follow the filters
  const area = () => { const M = D.municipios; return S.f.muni ? M.names[M.ids.indexOf(S.f.muni)] : S.f.region || tr('Puerto Rico'); };
  function filters() {
    const M = D.municipios, f = S.f, regs = [...new Set(M.region)].sort((p, q) => p.localeCompare(q, 'es'));
    const munis = rows(M, ['name', 1]).filter(r => !f.region || r.region === f.region);
    const N = tallyCube(D, { ...f, cats: CATS, type: '' });   // the places of the area in each category, ticked or not
    const opt = (v, l, on) => `<option value="${esc_(v)}"${on ? ' selected' : ''}>${esc_(l)}</option>`;
    const changed = f.region || f.muni || f.type || f.cats.length < CATS.length || S.view !== 'pins';
    const at = doc.activeElement && (doc.activeElement.id || (doc.activeElement.dataset || {}).c);
    $('#tsFilters').innerHTML = `<label>${esc_(tr('Tourism region'))} <select id="tsFRegion">${opt('', tr('All regions'), !f.region)}${regs.map(g => opt(g, g, g === f.region)).join('')}</select></label>
      <label>${esc_(tr('Municipio'))} <select id="tsFMuni">${opt('', tr('All municipios'), !f.muni)}${munis.map(r => opt(r.id, r.name, r.id === f.muni)).join('')}</select></label>
      <label>${esc_(tr('Type'))} <select id="tsFType">${opt('', tr('All types'), !f.type)}${CATS.filter(c => f.cats.includes(c)).map(c => `<optgroup label="${esc_(catName(c))}">${D.types.filter(t => t.category === c).map(t => opt(t.type, tr(t.type), t.type === f.type)).join('')}</optgroup>`).join('')}</select></label>
      <label>${esc_(tr('Show as'))} <select id="tsFView"${MAP ? '' : ' disabled'}>${[['pins', 'Pins'], ['hex2', 'Hexagons of 2 km²'], ['hex10', 'Hexagons of 10 km²']].map(([v, l]) => opt(v, tr(l), v === S.view)).join('')}</select></label>
      <div class="ts-chips" role="group" aria-label="${esc_(tr('Category'))}">${CATS.map(c => `<button type="button" class="ts-chip" aria-pressed="${f.cats.includes(c)}" data-c="${c}">${key(c)}${esc_(catName(c))} <b>${fmt(N.cats[c])}</b></button>`).join('')}</div>
      ${changed ? `<button type="button" class="pm-btn" id="tsFReset">${esc_(tr('Reset filters'))}</button>` : ''}`;
    $('#tsFRegion').onchange = (e) => { f.region = e.target.value; if (f.muni && f.region && M.region[M.ids.indexOf(f.muni)] !== f.region) f.muni = ''; apply(); };
    $('#tsFMuni').onchange = (e) => { f.muni = e.target.value; apply(); };
    $('#tsFType').onchange = (e) => { f.type = e.target.value; apply(); };
    $('#tsFView').onchange = (e) => { S.view = e.target.value; apply(); };
    $('#tsFilters').querySelectorAll('.ts-chip').forEach(b => { b.onclick = () => {
      const c = b.dataset.c; f.cats = CATS.filter(k => (k === c) !== f.cats.includes(k));
      if (f.type && !f.cats.includes((D.types.find(t => t.type === f.type) || {}).category)) f.type = '';
      apply();
    }; });
    if ($('#tsFReset')) $('#tsFReset').onclick = () => { S.f = { cats: CATS.slice(), type: '', region: '', muni: '' }; S.view = 'pins'; apply(); };
    const back = at && (doc.getElementById(at) || $(`#tsFilters [data-c="${at}"]`));
    if (back) back.focus();
  }
  function apply() { filters(); mapLinks(); ring(); types(); read(); if (MAP) MAP.update(S.f, S.view); }
  /** A link can open the page on a municipio (?m=72113) or a tourism region (?r=Porta del Mar): the profile's tourism block does (decision 131, step 6).
      Without one, or with a code the file does not know, the page opens on Puerto Rico as before. */
  function fromLink() {
    const q = new URLSearchParams(location.search), M = D.municipios, m = q.get('m') || '', r = q.get('r') || '', i = M.ids.indexOf(m);
    if (i >= 0) { S.f.muni = m; S.f.region = M.region[i]; } else if (D.regions.names.includes(r)) S.f.region = r;
  }
  /** The links under the map into the 2D map and the 3D view, with the tourism places on, at the municipio or the region chosen (core/viewstate.js keys). */
  let REGS = null;
  function mapLinks() {
    const box = $('#tsMapLinks'); if (!box) return;
    const M = D.municipios, f = S.f, set = (at) => { $('#tsMap2d').href = `index.html#${at}`; $('#tsMap3d').href = `3d.html#${at}`; };
    if (f.muni) return set(`${encodeURIComponent(M.names[M.ids.indexOf(f.muni)])}&l=places`);
    set('l=places');
    if (!f.region) return;
    const want = f.region;
    REGS = REGS || fetchJson('data/geo/regions.json').then(g => g.regions || [], () => []);
    REGS.then((G) => { const g = G.find(x => x.kind === 'tourism' && (x.name.es === want || x.name.en === want)); if (g && S.f.region === want && !S.f.muni) set(`l=places&rg=${encodeURIComponent(g.id)}`); });
  }
  function read() {
    const N = tallyCube(D, S.f), w = PINS ? N.places - pickPins(PINS, D.municipios.region, S.f).length : 0;
    $('#tsFRead').textContent = tr('Tourism places in {area}: {n}.', { area: area(), n: fmt(N.places) })
      + (w > 0 ? ' ' + tr('Counted and not drawn (private homes, holiday rentals of an entire home, or care and shelter services): {w}.', { w: fmt(w) }) : '');
  }
  function ring() {
    const N = tallyCube(D, S.f), A = arcs(CATS.map(c => ({ key: c, value: N.cats[c] })));
    const title = tr('The {n} tourism places of {area} by category', { n: fmt(N.places), area: area() });
    $('#tsRing').innerHTML = `<div class="ts-ring"><svg viewBox="0 0 220 220" role="img" aria-label="${esc_(title)}">${A.map(a =>
      `<path d="${ringPath(a.a0, a.a1, 110, 104, 62)}" class="${CAT_CLASS[a.key]}" data-go="c=${a.key}"><title>${esc_(tr('{what}: {n} places, {p}% of all', { what: catName(a.key), n: fmt(a.value), p: fmt(share(a.value, N.places), 0) }))}</title></path>`).join('')}
      <text x="110" y="106" text-anchor="middle" class="ts-big">${fmt(N.places)}</text><text x="110" y="126" text-anchor="middle" class="tick">${esc_(tr('tourism places'))}</text></svg>
      <table class="pm-table hc-table ts-keytable"><caption class="sr-only">${esc_(title)}</caption><thead><tr><th scope="col">${esc_(tr('Category'))}</th><th scope="col" class="num">${esc_(tr('Places'))}</th><th scope="col" class="num">${esc_(tr('Share'))}</th></tr></thead>
      <tbody>${CATS.filter(c => S.f.cats.includes(c)).map(c => `<tr data-go="c=${c}"><th scope="row">${key(c)}${esc_(catName(c))}</th><td class="num">${fmt(N.cats[c])}</td><td class="num">${N.places ? fmt(share(N.cats[c], N.places), 0) + '%' : '—'}</td></tr>`).join('')}</tbody></table></div>`;
  }

  // the types, as bars
  function types() {
    const N = tallyCube(D, S.f);
    const T0 = D.types.map((t, j) => ({ ...t, places: N.types[j] })).filter(t => t.places > 0).sort((a, b) => b.places - a.places || a.type.localeCompare(b.type));
    const top = Math.max(1, ...T0.map(t => t.places)), W = 720, L = 250, Rm = 70, rowH = 22, H = T0.length * rowH + 8;
    const title = tr('Tourism places by type: {what}', { what: area() });
    if (!T0.length) { $('#tsTypes').innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><p class="pm-p">${esc_(tr('No place passes this choice.'))}</p>`; return; }
    $('#tsTypes').innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><div><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(title)}">${T0.map((t, i) => {
      const y = 4 + i * rowH, w = Math.max(1, (W - L - Rm) * t.places / top);
      return `<g data-go="t=${esc_(t.type)}"><text class="lab" x="${L - 8}" y="${y + 14}" text-anchor="end">${esc_(tr(t.type))}</text><rect class="${CAT_CLASS[t.category]}" x="${L}" y="${y + 2}" width="${w.toFixed(1)}" height="${rowH - 6}" rx="2"><title>${esc_(tr('{type} ({what}): {n} places', { type: tr(t.type), what: catName(t.category), n: fmt(t.places) }))}</title></rect><text class="val" x="${(L + w + 6).toFixed(1)}" y="${y + 14}">${fmt(t.places)}</text></g>`;
    }).join('')}</svg></div><p class="hc-key">${CATS.filter(c => N.cats[c] > 0).map(c => `<span>${key(c)}${esc_(catName(c))}</span>`).join('')}</p>`;
  }

  // the pin map: Leaflet, its marker clusters, the map's own script and the places load once the figures are drawn, off the first load (docs/tourism-supply.md)
  const CDN = 'https://cdnjs.cloudflare.com/ajax/libs/';
  const LIBS = [
    { href: CDN + 'leaflet/1.9.4/leaflet.min.css', integrity: 'sha384-c6Rcwz4e4CITMbu/NBmnNS8yN2sC3cUElMEMfP3vqqKFp7GOYaaBBCqmaWBjmkjb' },
    { href: CDN + 'leaflet.markercluster/1.5.3/MarkerCluster.min.css', integrity: 'sha384-uIZNAcoEHVWMk8LrCSX95DJk6FQzH6zG00LQC9BykRY1UKKpkDzDhbDLYQ1Ho3mI' },
    { src: CDN + 'leaflet/1.9.4/leaflet.min.js', integrity: 'sha384-NElt3Op+9NBMCYaef5HxeJmU4Xeard/Lku8ek6hoPTvYkQPh3zLIrJP7KiRocsxO' },
    { src: CDN + 'leaflet.markercluster/1.5.3/leaflet.markercluster.min.js', integrity: 'sha384-SIh+qcEBNMda8tT+rx66aCBuWtVYMVzRABqhK4eeQh4pjDHoRdVx8nYU4LQ5eGzI' },
    { src: 'js/tourism_supply_map.js?v=2' }, { src: 'js/tourism_supply_list.js?v=2' },
  ];
  const lib = (l) => new Promise((ok, no) => {
    const e = doc.createElement(l.href ? 'link' : 'script');
    if (l.href) { e.rel = 'stylesheet'; e.href = l.href; } else e.src = l.src;
    if (l.integrity) { e.integrity = l.integrity; e.crossOrigin = 'anonymous'; }
    e.onload = ok; e.onerror = () => no(new Error(l.href || l.src));
    doc.head.appendChild(e);
  });
  function loadMap(geo) {
    const box = $('#tsPins');
    Promise.all([LIBS.reduce((q, l) => q.then(() => lib(l)), Promise.resolve()), fetchJson('data/tourism_places.json')]).then(([, P]) => {
      PINS = P;
      MAP = root.TourismSupplyMap.start({ box, legend: $('#tsPinLegend'), P, D, geo, tr, th: root.Th || tr, fmt, esc: esc_, catClass: CAT_CLASS, catName, pick: pickPins, quintiles, classOf });
      apply();
      // the list behind each number (js/tourism_supply_list.js): a slice, a bar or a row opens the places it counts
      const L = root.TourismSupplyList.start({ P, D, tr, fmt, esc: esc_, cats: CATS, catClass: CAT_CLASS, catName, pick: pickPins, tally: (f) => tallyCube(D, f), notice: P.sources.overture.notice,
        show: (f, i) => { S.f = f; S.view = 'pins'; apply(); MAP.show(i); box.scrollIntoView({ block: 'center' }); } });
      const b = $('#tsListLine'); if (b) { b.hidden = false; $('#tsListOpen').onclick = () => L.open({ ...S.f, sign: '' }); }
    }).catch((e) => fail(box, e));
  }

  // 2 the map of the municipios and their table
  function mapControls() {
    $('#tsControls').innerHTML = `<label>${esc_(tr('Shade by'))} <select id="tsMeasure">${MEASURES.map(([k, l]) => `<option value="${k}"${k === S.measure ? ' selected' : ''}>${esc_(tr(l))}</option>`).join('')}</select></label>`;
    $('#tsMeasure').onchange = (e) => { S.measure = e.target.value; map(); };
  }
  /** A map of the municipios shaded in classes of about the same size: value(row) gives the figure, show(v) writes it, tip(row) the line of a municipio. */
  function shaded(box, legend, title, what, value, show, tip, digits = 0) {
    const R = rows(D.municipios, ['name', 1]).map(withDensity), byId = new Map(R.map(r => [r.id, r])), cuts = quintiles(R.map(value), digits);
    const top = 4 - cuts.length;   // with fewer than four cuts the classes use the darker end, so the top class is always the darkest
    box.innerHTML = `<svg viewBox="0 0 ${PROJ.W} ${PROJ.H}" width="100%" role="img" aria-label="${esc_(title)}"><g>${PROJ.paths.map(p => {
      const r = byId.get(p.id), c = r ? classOf(value(r), cuts) : -1;
      return `<path d="${p.d}" class="${c < 0 ? 'hd-na' : 'hd-c' + (c + top)}"><title>${esc_(r ? tip(r) : p.id)}</title></path>`;
    }).join('')}</g></svg>`;
    tapTip(box);
    const lab = cuts.length ? [tr('under {a}', { a: show(cuts[0]) }), ...cuts.slice(0, -1).map((c, i) => tr('{a} to under {b}', { a: show(c), b: show(cuts[i + 1]) })), tr('{a} or more', { a: show(cuts[cuts.length - 1]) })] : [];
    legend.innerHTML = `<span>${esc_(what)}:</span>` + lab.map((l, i) => `<span><i class="hd-c${i + top}"></i>${esc_(l)}</span>`).join('');
    return R.filter(r => value(r) != null).sort((p, q) => value(q) - value(p) || p.name.localeCompare(q.name, 'es'));
  }
  function map() {
    const k = S.measure, what = tr(MEASURES.find(m => m[0] === k)[1]);
    const R = shaded($('#tsMap'), $('#tsLegend'), tr('Map of the 78 municipios shaded by {what}', { what }), what, (r) => r[k], (v) => fmt(v),
      (r) => tr('{name}: {n} tourism places ({a} attractions, {g} gastronomy, {l} accommodations, {v} visitor services)', { name: r.name, n: fmt(r.places), a: fmt(r.ATTRACTIONS), g: fmt(r.GASTRONOMY), l: fmt(r.ACCOMMODATIONS), v: fmt(r.VISITOR_SERVICES) }));
    const hi = R[0], zero = R.filter(r => r[k] === 0).length, lo = R[R.length - 1];
    $('#tsRead').textContent = zero
      ? tr('{hi} has the most ({hv}); {z} municipios have none listed.', { hi: hi.name, hv: fmt(hi[k]), z: fmt(zero) })
      : tr('From {hi} ({hv}) to {lo} ({lv}).', { hi: hi.name, hv: fmt(hi[k]), lo: lo.name, lv: fmt(lo[k]) });
  }
  /** A line under the map says what a tapped municipio's title says (a title shows on a pointer, not on a finger). */
  function tapTip(box) {
    const tip = doc.createElement('p');
    tip.className = 'hd-tip'; tip.setAttribute('aria-live', 'polite'); tip.dataset.t = 'skip';
    box.appendChild(tip);
    box.onclick = (e) => {
      const p = e.target.closest && e.target.closest('path');
      if (!p || !box.contains(p)) return;
      box.querySelectorAll('path.sel').forEach(x => x.classList.remove('sel'));
      p.classList.add('sel'); p.parentNode.appendChild(p);
      const t = p.querySelector('title');
      tip.textContent = t ? t.textContent : '';
    };
  }
  function table() {
    const th = (k, l, num) => { const on = S.sort[0] === k; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${S.sort[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${k}">${esc_(l)}</button></th>`; };
    const cells = (r) => `<td class="num">${fmt(r.places)}</td>${CATS.map(c => `<td class="num">${fmt(r[c])}</td>`).join('')}`;
    $('#tsTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Tourism places by municipio and category: select a heading to sort'))}</caption>
      <thead><tr>${th('name', tr('Municipio'))}${th('region', tr('Tourism region'))}${th('places', tr('All places'), 1)}${CATS.map(c => th(c, catName(c), 1)).join('')}</tr></thead>
      <tbody><tr class="hd-pr" data-go><th scope="row">${esc_(tr('Puerto Rico'))}</th><td></td>${cells(D.pr)}</tr>${rows(D.municipios, S.sort).map(r => `<tr data-go="m=${r.id}"><th scope="row">${esc_(r.name)}</th><td>${esc_(r.region)}</td>${cells(r)}</tr>`).join('')}</tbody></table>`;
    $('#tsTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const k = b.dataset.k; S.sort = [k, S.sort[0] === k ? -S.sort[1] : (k === 'name' || k === 'region' ? 1 : -1)]; table(); }; });
  }

  // 3 the seven tourism regions: one bar a region, a part a category
  function regions() {
    const R = rows(D.regions, ['places', -1]), top = Math.max(1, ...R.map(r => r.places)), W = 720, L = 170, Rm = 70, rowH = 30, H = R.length * rowH + 8;
    const title = tr('Tourism places of each tourism region, by category');
    $('#tsRegions').innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><div><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(title)}">${R.map((r, i) => {
      const y = 4 + i * rowH; let x = L;
      const parts = CATS.map(c => { const w = (W - L - Rm) * r[c] / top, s = `<rect class="${CAT_CLASS[c]}" x="${x.toFixed(1)}" y="${y + 3}" width="${Math.max(0, w).toFixed(1)}" height="${rowH - 10}" data-go="r=${esc_(r.name)}&amp;c=${c}"><title>${esc_(tr('{name}, {what}: {n} places', { name: r.name, what: catName(c), n: fmt(r[c]) }))}</title></rect>`; x += w; return s; }).join('');
      return `<text class="lab" x="${L - 8}" y="${y + 18}" text-anchor="end">${esc_(r.name)}</text>${parts}<text class="val" x="${(x + 6).toFixed(1)}" y="${y + 18}">${fmt(r.places)}</text>`;
    }).join('')}</svg></div><p class="hc-key">${CATS.map(c => `<span>${key(c)}${esc_(catName(c))}</span>`).join('')}</p>`;
    $('#tsRegionTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('The seven tourism regions: municipios, residents and tourism places by category'))}</caption>
      <thead><tr><th scope="col">${esc_(tr('Tourism region'))}</th><th scope="col" class="num">${esc_(tr('Municipios'))}</th><th scope="col" class="num">${esc_(tr('Residents (2020)'))}</th><th scope="col" class="num">${esc_(tr('All places'))}</th>${CATS.map(c => `<th scope="col" class="num">${esc_(catName(c))}</th>`).join('')}</tr></thead>
      <tbody>${R.map(r => `<tr data-go="r=${esc_(r.name)}"><th scope="row">${esc_(r.name)}</th><td class="num">${fmt(r.municipios)}</td><td class="num">${fmt(r.residents)}</td><td class="num">${fmt(r.places)}</td>${CATS.map(c => `<td class="num">${fmt(r[c])}</td>`).join('')}</tr>`).join('')}
      <tr class="hd-pr" data-go><th scope="row">${esc_(tr('Puerto Rico'))}</th><td class="num">78</td><td class="num">${fmt(D.pr.residents)}</td><td class="num">${fmt(D.pr.places)}</td>${CATS.map(c => `<td class="num">${fmt(D.pr[c])}</td>`).join('')}</tr></tbody></table>`;
  }

  // 4 places to stay: Overture's listings beside the Tourism Company's endorsed lodging
  function stay() {
    const R = rows(D.regions, ['rooms', -1]), P = D.pr;
    const line = (nm, r, pr) => `<tr${pr ? ' class="hd-pr" data-go' : ` data-go="r=${esc_(nm)}"`}><th scope="row">${esc_(nm)}</th><td class="num">${fmt(r.ACCOMMODATIONS)}</td><td class="num">${fmt(r.endorsed)}</td><td class="num">${fmt(r.rooms)}</td></tr>`;
    $('#tsStay').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Places to stay by tourism region: listings in Overture Maps, and endorsed lodging with its rooms'))}</caption>
      <thead><tr><th scope="col">${esc_(tr('Tourism region'))}</th><th scope="col" class="num">${esc_(tr('Accommodation listings (Overture)'))}</th><th scope="col" class="num">${esc_(tr('Endorsed lodging'))}</th><th scope="col" class="num">${esc_(tr('Rooms in endorsed lodging'))}</th></tr></thead>
      <tbody>${R.map(r => line(r.name, r)).join('')}${line(tr('Puerto Rico'), P, 1)}</tbody></table>`;
  }

  // 5 digital presence: the three signs by category, the levels, the municipios and the types
  const pc = (part, whole) => (whole > 0 ? fmt(share(part, whole), 0) + '%' : '—');
  const barCell = (part, whole) => `<td class="num ts-barcell"><span class="ts-bar"><i style="width:${whole > 0 ? (100 * part / whole).toFixed(1) : 0}%"></i></span>${pc(part, whole)}</td>`;
  const rowName = (r) => (r.key === 'all' ? tr('All tourism places') : catName(r.key));
  function signs() {
    const R = presenceByCategory(D.types);
    $('#tsSigns').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Share of tourism places whose listing had each sign of digital presence, by category'))}</caption>
      <thead><tr><th scope="col">${esc_(tr('Category'))}</th><th scope="col" class="num">${esc_(tr('Places'))}</th>${SIGNS.map(([, l]) => `<th scope="col" class="num">${esc_(tr(l))}</th>`).join('')}</tr></thead>
      <tbody>${R.map(r => `<tr${r.key === 'all' ? ' class="hd-pr"' : ''}><th scope="row">${r.key === 'all' ? '' : key(r.key)}${esc_(rowName(r))}</th><td class="num">${fmt(r.places)}</td>${SIGNS.map(([k]) => barCell(r[k], r.places)).join('')}</tr>`).join('')}</tbody></table>`;
  }
  function levels() {
    const R = presenceByCategory(D.types), W = 720, L = 190, Rm = 12, rowH = 30, H = R.length * rowH + 8, title = tr('Tourism places by how many of the three signs their listing had');
    $('#tsLevels').innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><div><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(title)}">${R.map((r, i) => {
      const y = 4 + i * rowH; let x = L;
      const parts = LEVELS.map((k, j) => { const w = r.places > 0 ? (W - L - Rm) * r[k] / r.places : 0, t = `<rect class="hd-c${j + 1}" x="${x.toFixed(1)}" y="${y + 3}" width="${w.toFixed(1)}" height="${rowH - 10}"><title>${esc_(tr('{name}, {level}: {n} places, {p}', { name: rowName(r), level: tr(LEVEL_LABEL[j]), n: fmt(r[k]), p: pc(r[k], r.places) }))}</title></rect>`; x += w; return t; }).join('');
      return `<text class="lab" x="${L - 8}" y="${y + 18}" text-anchor="end">${esc_(rowName(r))}</text>${parts}`;
    }).join('')}</svg></div><p class="hc-key">${LEVELS.map((k, j) => `<span><i class="hd-c${j + 1}"></i>${esc_(tr(LEVEL_LABEL[j]))}</span>`).join('')}</p>`;
  }
  function presenceControls() {
    $('#tsPControls').innerHTML = `<label>${esc_(tr('Shade by the share'))} <select id="tsSign">${SIGNS.map(([k, l]) => `<option value="${k}"${k === S.sign ? ' selected' : ''}>${esc_(tr(l))}</option>`).join('')}</select></label>`;
    $('#tsSign').onchange = (e) => { S.sign = e.target.value; presenceMap(); };
  }
  function presenceMap() {
    const k = S.sign, what = tr(SIGNS.find(x => x[0] === k)[1]), val = (r) => share(r[k], r.places);
    const R = shaded($('#tsPMap'), $('#tsPLegend'), tr('Map of the 78 municipios shaded by the share of tourism places: {what}', { what }), what, val, (v) => fmt(v, 0) + '%',
      (r) => tr('{name}: of {n} tourism places, {w} had a website, {p} a telephone and {s} a social account', { name: r.name, n: fmt(r.places), w: pc(r.with_website, r.places), p: pc(r.with_phone, r.places), s: pc(r.with_social, r.places) }));
    const hi = R[0], lo = R[R.length - 1];
    $('#tsPRead').textContent = tr('From {hi} ({hv}) to {lo} ({lv}).', { hi: hi.name, hv: fmt(val(hi), 0) + '%', lo: lo.name, lv: fmt(val(lo), 0) + '%' });
  }
  function typePresence() {
    const [k, dir] = S.psort, val = (t) => (k === 'type' ? null : k === 'places' ? t.places : share(t[k], t.places));
    const T0 = D.types.slice().sort((a, b) => (k === 'type' ? tr(a.type).localeCompare(tr(b.type), 'es') : val(a) - val(b)) * dir || tr(a.type).localeCompare(tr(b.type), 'es'));
    const th = (c, l, num) => { const on = k === c; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${dir > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${c}">${esc_(l)}</button></th>`; };
    $('#tsTypePresence').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Digital presence by type of place: select a heading to sort'))}</caption>
      <thead><tr>${th('type', tr('Type'))}${th('places', tr('Places'), 1)}${SIGNS.map(([c, l]) => th(c, tr(l), 1)).join('')}</tr></thead>
      <tbody>${T0.map(t => `<tr data-go="t=${esc_(t.type)}"><th scope="row">${key(t.category)}${esc_(tr(t.type))}</th><td class="num">${fmt(t.places)}</td>${SIGNS.map(([c]) => barCell(t[c], t.places)).join('')}</tr>`).join('')}</tbody></table>`;
    $('#tsTypePresence').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const c = b.dataset.k; S.psort = [c, S.psort[0] === c ? -S.psort[1] : (c === 'type' ? 1 : -1)]; typePresence(); }; });
  }

  // 6 density, variety and concentration
  const shapeOf = (k) => SHAPES.find(x => x[0] === k);
  const showShape = (k, v) => (v == null ? '—' : fmt(v, shapeOf(k)[2]) + (k === 'top_barrio_share' ? '%' : ''));
  function shapeControls() {
    $('#tsSControls').innerHTML = `<label>${esc_(tr('Shade by'))} <select id="tsShape">${SHAPES.map(([k, l]) => `<option value="${k}"${k === S.shape ? ' selected' : ''}>${esc_(tr(l))}</option>`).join('')}</select></label>`;
    $('#tsShape').onchange = (e) => { S.shape = e.target.value; shapeMap(); };
  }
  function shapeMap() {
    const k = S.shape, what = tr(shapeOf(k)[1]), val = (r) => r[k];
    const R = shaded($('#tsSMap'), $('#tsSLegend'), tr('Map of the 78 municipios shaded by {what}', { what }), what, val, (v) => showShape(k, v),
      (r) => tr('{name}: {d} places per km², {r} per 1,000 residents; {t} types, as varied as {e} equally common types; {s} of its places in {b}',
        { name: r.name, d: fmt(r.per_km2, 1), r: fmt(r.per_1000, 1), t: fmt(r.types_n), e: fmt(r.diversity, 1), s: showShape('top_barrio_share', r.top_barrio_share), b: r.top_barrio || '—' }), shapeOf(k)[2]);
    const hi = R[0], lo = R[R.length - 1];
    $('#tsSRead').textContent = tr('From {hi} ({hv}) to {lo} ({lv}).', { hi: hi.name, hv: showShape(k, val(hi)), lo: lo.name, lv: showShape(k, val(lo)) });
  }
  function shapeTable() {
    const [k, dir] = S.ssort, text = (k === 'name' || k === 'top_barrio');
    const R = rows(D.municipios, ['name', 1]).map(withDensity).sort((p, q) => (text ? String(p[k] || '').localeCompare(String(q[k] || ''), 'es') : ((p[k] == null ? -Infinity : p[k]) - (q[k] == null ? -Infinity : q[k]))) * dir || p.name.localeCompare(q.name, 'es'));
    const th = (c, l, num) => { const on = k === c; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${dir > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${c}">${esc_(l)}</button></th>`; };
    const P = withDensity(D.pr);
    const line = (nm, r, pr) => `<tr${pr ? ' class="hd-pr" data-go' : ` data-go="m=${r.id}"`}><th scope="row">${esc_(nm)}</th><td class="num">${fmt(r.places)}</td><td class="num">${fmt(r.per_km2, 1)}</td><td class="num">${fmt(r.per_1000, 1)}</td><td class="num">${fmt(r.types_n)}</td><td class="num">${fmt(r.diversity, 1)}</td><td>${pr ? '' : esc_(r.top_barrio || '—')}</td><td class="num">${pr ? '' : showShape('top_barrio_share', r.top_barrio_share)}</td><td class="num">${pr ? '' : fmt(r.barrios_half)}</td></tr>`;
    $('#tsShapeTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Density, variety and concentration of tourism places by municipio: select a heading to sort'))}</caption>
      <thead><tr>${th('name', tr('Municipio'))}${th('places', tr('Places'), 1)}${th('per_km2', tr('Per km²'), 1)}${th('per_1000', tr('Per 1,000 residents'), 1)}${th('types_n', tr('Types present'), 1)}${th('diversity', tr('Effective number of types'), 1)}${th('top_barrio', tr('Busiest barrio'))}${th('top_barrio_share', tr('Its share'), 1)}${th('barrios_half', tr('Barrios that hold half'), 1)}</tr></thead>
      <tbody>${line(tr('Puerto Rico'), P, 1)}${R.map(r => line(r.name, r)).join('')}</tbody></table>`;
    $('#tsShapeTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const c = b.dataset.k; S.ssort = [c, S.ssort[0] === c ? -S.ssort[1] : (c === 'name' || c === 'top_barrio' ? 1 : -1)]; shapeTable(); }; });
  }
  function shapeRegions() {
    const R = rows(D.regions, ['name', 1]).map(withDensity).sort((p, q) => q.per_km2 - p.per_km2), P = withDensity(D.pr);
    const line = (nm, r, pr) => `<tr${pr ? ' class="hd-pr"' : ''}><th scope="row">${esc_(nm)}</th><td class="num">${fmt(r.places)}</td><td class="num">${fmt(r.per_km2, 1)}</td><td class="num">${fmt(r.per_1000, 1)}</td><td class="num">${fmt(r.types_n)}</td><td class="num">${fmt(r.diversity, 1)}</td></tr>`;
    $('#tsShapeRegions').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Density and variety of tourism places by tourism region'))}</caption>
      <thead><tr><th scope="col">${esc_(tr('Tourism region'))}</th><th scope="col" class="num">${esc_(tr('Places'))}</th><th scope="col" class="num">${esc_(tr('Per km²'))}</th><th scope="col" class="num">${esc_(tr('Per 1,000 residents'))}</th><th scope="col" class="num">${esc_(tr('Types present'))}</th><th scope="col" class="num">${esc_(tr('Effective number of types'))}</th></tr></thead>
      <tbody>${R.map(r => line(r.name, r)).join('')}${line(tr('Puerto Rico'), P, 1)}</tbody></table>`;
  }
})(typeof window !== 'undefined' ? window : globalThis);
