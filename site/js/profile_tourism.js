/* The tourism supply block of the area profile (profile.html; HANDOFF decision 131, step 6; docs/tourism-supply.md).
   Under the profile's title: how many tourism places the municipio has in Overture Maps' listings, by category, per 1,000 residents beside Puerto
   Rico, the share with a website, and the Tourism Company's endorsed lodging; then links to the Tourism supply page (opened on the municipio), the 2D map
   and the 3D view with the tourism places on. A tourism region and the Eastern Region get the same block, as the sum of their municipios. A
   legislative district or a drawn area gets none: they do not follow municipio lines. Reads data/tourism_supply.json once, after the page is drawn
   (the profile route's "later" files): counts only, no name of a place. */
(function (root) {
  'use strict';
  const CATS = ['ATTRACTIONS', 'GASTRONOMY', 'ACCOMMODATIONS', 'VISITOR_SERVICES'];
  let data = null;
  const sum = (M, k, idx) => idx.reduce((s, i) => s + (M[k][i] || 0), 0);

  /** The figures of an area. D: tourism_supply.json; ids: municipio codes. Null when a code is unknown. */
  function figures(D, ids) {
    const M = D.municipios, idx = ids.map(id => M.ids.indexOf(id));
    if (!idx.length || idx.some(i => i < 0)) return null;
    const f = { places: sum(M, 'places', idx), residents: sum(M, 'residents', idx), web: sum(M, 'with_website', idx), endorsed: sum(M, 'endorsed', idx), rooms: sum(M, 'rooms', idx) };
    CATS.forEach(c => { f[c] = sum(M, c, idx); });
    f.per1000 = f.residents ? 1000 * f.places / f.residents : 0;
    f.prPer1000 = D.pr.residents ? 1000 * D.pr.places / D.pr.residents : 0;
    f.webPct = f.places ? 100 * f.web / f.places : 0;
    return f;
  }
  /** Where the links go. a: { id, name } for a municipio, or { reg } for a region of regions.json. Null when the area gets no block. */
  function links(a) {
    if (a.reg) {
      const r = a.reg;
      if (r.id === 'ersv') return { page: 'tourism-supply.html#east', map: 'index.html#l=places&rg=ersv', d3: '3d.html#l=places&rg=ersv' };
      if (r.kind === 'tourism') { const n = encodeURIComponent(r.name.es || r.name.en); return { page: `tourism-supply.html?r=${n}`, map: `index.html#l=places&rg=${encodeURIComponent(r.id)}`, d3: `3d.html#l=places&rg=${encodeURIComponent(r.id)}` }; }
      return null;
    }
    const n = encodeURIComponent(a.name);
    return { page: `tourism-supply.html?m=${a.id}`, map: `index.html#${n}&l=places`, d3: `3d.html#${n}&l=places` };
  }
  function html(f, L, name, o) {
    const { T, fmt, esc } = o, one = (v) => fmt(v, 1);
    const read = T('{name} has {n} tourism places in the listings of Overture Maps: {a} attractions, {g} places to eat and drink, {l} places to stay and {v} visitor services. That is {k} per 1,000 residents; Puerto Rico has {kp}. {w}% of them had a website.',
      { name, n: fmt(f.places), a: fmt(f.ATTRACTIONS), g: fmt(f.GASTRONOMY), l: fmt(f.ACCOMMODATIONS), v: fmt(f.VISITOR_SERVICES), k: one(f.per1000), kp: one(f.prPer1000), w: fmt(f.webPct, 0) })
      + ' ' + (f.endorsed ? o.Tn(f.endorsed, 'The Tourism Company endorses {e} lodging there, with {r} rooms.', 'The Tourism Company endorses {e} lodgings there, with {r} rooms.', { e: fmt(f.endorsed), r: fmt(f.rooms) }) : T('The Tourism Company endorses no lodging there.'));
    const a = (href, icon, text) => `<a class="btn" href="${esc(href)}"><span class="ms-icon" aria-hidden="true">${icon}</span>${esc(text)}</a>`;
    return `<h2>${esc(T('Tourism supply'))}</h2><p>${esc(read)}</p>
      <p class="prof-tools">${a(L.page, 'attractions', T('Open the Tourism supply page'))} ${a(L.map, 'map', T('Tourism places on the map'))} ${a(L.d3, 'view_in_ar', T('Tourism places in 3D'))}</p>`;
  }
  /** Draws the block in box for area a, or empties it. o: { T, Tn, fmt, esc, lang }. */
  function show(box, a, o) {
    if (!box) return Promise.resolve(null);
    const L = links(a), ids = a.reg ? a.reg.ids : [a.id];
    if (!L) { box.hidden = true; box.innerHTML = ''; return Promise.resolve(null); }
    data = data || fetchJson('data/tourism_supply.json');   // common.js
    return data.then((D) => {
      const f = figures(D, ids);
      if (!f) { box.hidden = true; return null; }
      box.innerHTML = html(f, L, a.reg ? (a.reg.name[o.lang] || a.reg.name.en) : a.name, o); box.hidden = false;
      return f;
    }, () => { box.hidden = true; data = null; return null; });
  }

  const api = { show, figures, links, CATS };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.ProfTourism = api;
})(typeof window !== 'undefined' ? window : globalThis);
