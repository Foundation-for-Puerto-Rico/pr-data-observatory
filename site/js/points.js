/* PR Data Observatory: the places drawn on the 2D map (schools, colleges, bridges…) in the Insights and in the workbench (docs/workspace.md, "Places").

   A layer of points has no value per municipio, so the engine (js/core/) does not know it. This script counts the points of a layer by municipio, kind and
   year, from the file the layer already loaded (js/facilities.js): it downloads nothing and estimates nothing.

     list()         the point layers that are on and loaded: [{ key: 'pt:schools', k, label }]
     insights(x)    the Insights of one of them, with the region and "only what the map shows" filters of js/ws_map.js
     bench(box)     the workbench's Places tab: a table with one row per place (or per tract or hexagon, js/areas.js), to sort, search, download, and open on the map
     redo()         draws the open Places tab again: the area picked in the Region menu, or its switch, changed

   With "Count only this area" on (app.js MapArea), both count only the places inside the area of the Region menu (core/area.js).

   js/ws_map.js loads it, with its Spanish, the first time a point layer is on. */
(function () {
  'use strict';
  const TK = (s) => s;   // marks a text for i18n.py; T() translates it when it is shown
  const icon = (n) => `<span class="ms-icon" aria-hidden="true">${n}</span>`;
  const ROWS = 300, TOP = 10, NAMES = 8;   // rows drawn in the table at once; municipios ranked; names listed for the fewest
  const schoolYear = (y) => (y ? `${y}-${String((+y + 1) % 100).padStart(2, '0')}` : '');
  // More columns of the table, by layer: [property, heading, how it is written]. Every layer has name, municipio and kind.
  const COLS = {
    schools: [['students', TK('Students'), 'n'], ['grades', TK('Grades')]],
    schoolmeasures: [['students', TK('Students'), 'n'], ['teachers', TK('Teachers'), 'n'], ['ratio', TK('Students per teacher'), 'n'], ['change', TK('Change in five years (%)'), 'n'], ['grades', TK('Grades')]],
    closedschools: [['last', TK('Last school year open'), 'sy'], ['students', TK('Students that year'), 'n'], ['grades', TK('Grades')]],
    colleges: [['students', TK('Students'), 'n']],
    privateschools: [['students', TK('Students'), 'n'], ['year', TK('Funding year')]],
    pubhousing: [['units', TK('Housing units'), 'n']],
    lihtc: [['units', TK('Housing units'), 'n'], ['year', TK('Year placed in service')]],
    assisted: [['units', TK('Housing units'), 'n']],
    plants: [['mw', TK('Capacity (MW)'), 'n']],
    historic: [['listed', TK('Listed')]],
  };
  // The column that adds up for an area (the students of the closed schools do not: each school has the count of its own last year)
  const ADDS = { schools: 'students', colleges: 'students', pubhousing: 'units', lihtc: 'units', assisted: 'units', plants: 'mw' };
  // Layers whose points carry a year worth counting: the property, the title and what the bars count
  const YEARS = { closedschools: { prop: 'last', fmt: schoolYear, title: TK('Last school year open'), note: TK('Each bar counts the schools on the map whose last year open in the directory was that school year.') } };

  const isPoints = (d) => !!(d && d.features && d.features.length && d.features.every(f => f.geometry && f.geometry.type === 'Point' && f.properties.municipio));
  const seen = new WeakMap(), points = (d) => { if (!d) return false; if (!seen.has(d)) seen.set(d, isPoints(d)); return seen.get(d); };
  const list = () => (typeof Facilities === 'undefined' || !Facilities.doc ? [] : Object.entries(Facilities.LAYERS).filter(([k, L]) => { const e = document.getElementById(L.id); return e && e.checked && points(Facilities.doc(k)); }).map(([k, L]) => ({ key: 'pt:' + k, k, label: T(L.label) })));

  /** The kind of a point: the class its color shows, or its type. */
  function kindOf(L, p) {
    const z = L.sized; if (z && z.cat) { const c = String(p[z.cat] == null ? z.dflt || '' : p[z.cat]); if (z.labels && z.labels[c]) return { id: c, label: z.labels[c], color: z.colors && z.colors[c] }; }
    return { id: p.type || '', label: p.type || '', color: L.color };
  }
  /** Count by a key, most first; equal counts by name. */
  function tally(feats, key) { const m = new Map(); feats.forEach(f => { const k = key(f); if (k != null && k !== '') m.set(k, (m.get(k) || 0) + 1); }); return [...m].sort((a, b) => b[1] - a[1] || String(a[0]).localeCompare(String(b[0]), 'es')); }
  function kinds(L, feats) { const by = new Map(); feats.forEach(f => { const k = kindOf(L, f.properties), o = by.get(k.id) || { ...k, n: 0 }; o.n++; by.set(k.id, o); }); return [...by.values()].sort((a, b) => b.n - a.n); }
  /** Every year from the first to the last, the years with none too. */
  function years(feats, prop) { const c = new Map(tally(feats, f => +f.properties[prop] || null)), ys = [...c.keys()]; if (!ys.length) return []; const a = Math.min(...ys), b = Math.max(...ys); return Array.from({ length: b - a + 1 }, (_, i) => [a + i, c.get(a + i) || 0]); }
  /** The count of each municipio of `names`, the ones with none too: the most, and those that share the fewest. */
  function byMuni(feats, names) {
    const c = new Map(tally(feats, f => f.properties.municipio)), all = names.map(n => [n, c.get(n) || 0]).sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0], 'es'));
    const min = all.length ? all[all.length - 1][1] : 0;
    return { top: all.filter(r => r[1] > 0).slice(0, TOP), min, fewest: all.filter(r => r[1] === min).map(r => r[0]), withAny: all.filter(r => r[1] > 0).length, n: all.length };
  }

  // ── "Count only this area": the area of the Region menu ─────────────────────
  let files = null, filesP = null, failed = false, made = null;
  const picked = () => (typeof MapArea === 'undefined' ? null : MapArea.region());
  /** The area the places are counted in: null when all of Puerto Rico is, else { title, area } or { title, wait: what to say } until a district's files are in. */
  function scope(again) {
    const r = picked(); if (!r || !MapArea.on()) return null;
    if (r.district && !files) {
      if (failed) { failed = false; return { title: r.title, wait: T('The districts could not be loaded. Check your connection and turn the switch on again.') }; }
      filesP = filesP || Promise.all([fetchJson('data/legislative_districts.geojson'), fetchJson('data/geo/districts.json')]).then(([g, d]) => { files = { features: g.features, districts: d.districts }; }, () => { failed = true; filesP = null; });
      filesP.then(again); return { title: r.title, wait: T('Loading…') };
    }
    if (!made || made.id !== r.id) made = Core.area.make(r, files);
    return { title: r.title, r, area: made };
  }
  /** The sum of the layer's own column over some places, and the places with no figure, or ''. */
  function added(k, feats) {
    const c = (COLS[k] || []).find(x => x[0] === ADDS[k]); if (!c) return '';
    const xs = feats.map(f => f.properties[c[0]]).filter(v => typeof v === 'number'), none = feats.length - xs.length; if (!xs.length) return '';
    const t = xs.reduce((a, b) => a + b, 0);
    return T('{what}: {n}', { what: T(c[1]), n: fmt(t, Number.isInteger(t) ? 0 : 1) }) + (none ? ' ' + Tn(none, '({n} place has no figure)', '({n} places have no figure)') : '');
  }
  /** The switch, once an area is picked; before that, where to pick one. */
  const areaSwitch = (id) => { const r = picked(); return r ? `<label class="ws-switch"><input type="checkbox" id="${id}"${MapArea.on() ? ' checked' : ''}><span></span>${esc(T('Count only: {name}', { name: r.title }))}</label>` : ''; };

  /** A file that counts places it has no point for (notes.by_municipio: { municipio: [known, with a point] }): a municipio with no point can still have some. */
  function noPoint(d) { const n = Object.values((d.notes && d.notes.by_municipio) || {}).some(v => v[0] > v[1]); return n ? ' ' + T('Only places with a point on the map are counted. Others are known but have no point, so a municipio with 0 here can still have some.') : ''; }

  const bars = (rows) => { const mx = Math.max(1, ...rows.map(r => r.n)); return `<div class="ws-bars">${rows.map(r => `<div class="ws-kind"><span class="bl"><b>${esc(T(r.label))}</b><em>${esc(fmt(r.n))}</em></span><span class="tr"><i style="width:${Math.max(2, r.n / mx * 100).toFixed(1)}%${r.color ? `;background:${esc(r.color)}` : ''}"></i></span></div>`).join('')}</div>`; };
  function yearChart(rows, Y, color, w = 300, h = 120) {
    const m = { l: 6, r: 6, t: 8, b: 20 }, mx = Math.max(1, ...rows.map(r => r[1])), bw = (w - m.l - m.r) / rows.length, top = rows.reduce((a, b) => (b[1] > a[1] ? b : a)), mid = rows[Math.floor(rows.length / 2)];
    const lab = (r, x, a) => `<text class="t" x="${x}" y="${h - 5}" text-anchor="${a}">${esc(Y.fmt(r[0]))}</text>`;
    return `<svg class="ws-chart" viewBox="0 0 ${w} ${h}" width="100%" role="img" aria-label="${esc(T('{title}: the most, {n}, in {year}', { title: T(Y.title), n: fmt(top[1]), year: Y.fmt(top[0]) }))}"><line class="g" x1="${m.l}" x2="${w - m.r}" y1="${h - m.b}" y2="${h - m.b}"/>
      ${rows.map(([y, n], i) => { const bh = n ? Math.max(2, n / mx * (h - m.t - m.b)) : 0; return `<rect x="${(m.l + i * bw + 1).toFixed(1)}" y="${(h - m.b - bh).toFixed(1)}" width="${Math.max(1, bw - 2).toFixed(1)}" height="${bh.toFixed(1)}" rx="2" fill="${esc(color)}"><title>${esc(Y.fmt(y))}: ${esc(fmt(n))}</title></rect>`; }).join('')}
      ${lab(rows[0], m.l, 'start')}${rows.length > 4 ? lab(mid, w / 2, 'middle') : ''}${rows.length > 1 ? lab(rows[rows.length - 1], w - m.r, 'end') : ''}</svg><div class="ws-sub">${esc(T('The most: {n}, in {year}', { n: fmt(top[1]), year: Y.fmt(top[0]) }))}</div>`;
  }

  /** x: what js/ws_map.js lends: { k, W, bar, body, card, munis, regionOf, options, again } */
  function insights(x) {
    const { k, W, bar, body, card } = x, L = Facilities.LAYERS[k], d = Facilities.doc(k), sc = scope(x.again), ar = sc && sc.area, b = W.view && typeof map !== 'undefined' ? map.getBounds() : null;
    const inMap = (f) => !b || b.contains([f.geometry.coordinates[1], f.geometry.coordinates[0]]);
    const R = sc ? new Set() : W.regions;   // one area at a time
    const seenF = d.features.filter(f => inMap(f) && (!ar || ar.has(f))), feats = seenF.filter(f => !R.size || R.has(x.regionOf(f.properties.municipio)));
    const munis = x.munis.filter(n => (!R.size || R.has(x.regionOf(n))) && (!ar || ar.ids.has(x.codeOf(n)))), on = sc || R.size || W.view;
    bar.innerHTML = `<div class="ws-scope">${icon('filter_alt')}<b>${esc(sc && sc.wait ? sc.title : on ? T('{n} of {m} places', { n: fmt(feats.length), m: fmt(d.features.length) }) : Tn(d.features.length, '{n} place', '{n} places'))}</b>${on ? `<button type="button" class="linklike" id="wsClear">${icon('restart_alt')}${esc(T('Clear filters'))}</button>` : ''}</div>
      <p class="ws-how">${esc(ar ? T('The figures below count only this area: {name}. The map shows the other places faded.', { name: sc.title }) : on ? T('The figures below count only these places. The map still shows all of them.') : picked() ? T('Click a region to filter the figures below.') : T('Click a region to filter the figures below, or pick a district or a municipality in the Region menu (Map layers, Reference).'))}</p>
      <div class="ws-chips">${[...R].map(r => `<button type="button" class="ws-chip" data-unregion="${esc(r)}">${esc(r)} ${icon('close')}</button>`).join('')}</div>
      ${areaSwitch('wsArea')}<label class="ws-switch"><input type="checkbox" id="wsView"${W.view ? ' checked' : ''}><span></span>${esc(T('Only what the map shows'))}</label>
      <label class="ws-for">${esc(T('Figures for'))} <select id="wsFor">${x.options}</select></label>`;
    if (sc && sc.wait) { body.innerHTML = `<div class="ws-empty" role="status"><p>${esc(sc.wait)}</p></div>`; return wireBar(x); }
    const out = [card('figure', ar ? sc.title : T('On the map'), `<div class="ws-big">${esc(fmt(feats.length))}</div><div class="ws-sub">${esc(Tn(new Set(feats.map(f => f.properties.municipio)).size, 'places, in {n} municipio', 'places, in {n} municipios'))}</div>${ar && added(k, feats) ? `<div class="ws-sub">${esc(added(k, feats))}</div>` : ''}`, ar ? T('All of Puerto Rico: {note}', { note: Facilities.note(k) }) : Facilities.note(k))];
    const ks = kinds(L, feats); if (ks.length > 1) out.push(card('kind', T('By kind'), bars(ks.slice(0, 8)), ks.length > 8 ? T('The eight most common kinds. The workbench table has all of them.') : ''));
    const Y = YEARS[k], ys = Y ? years(feats, Y.prop) : []; if (ys.length > 1) out.push(card('ptyear', T(Y.title), yearChart(ys, Y, L.color), T(Y.note)));
    if (ar && ar.ids.size === 1) { /* one municipio: there is nothing to rank */ } else if (!W.view) {   // part of a municipio can be outside the map: its count would be wrong, and "none" would be too
      const r = byMuni(feats, munis);
      if (r.top.length) out.push(card('rank', T('Municipios with the most and the fewest'), `<ol class="ws-rank">${r.top.map(([n, c], i) => `<li><button type="button" data-ptplace="${esc(n)}"><span class="n">${i + 1}</span><span class="nm">${esc(n)}</span><span class="v">${esc(fmt(c))}</span></button></li>`).join('')}</ol><div class="ws-sub">${esc(r.fewest.length > NAMES ? Tn(r.fewest.length, 'The fewest: {c}, in {n} municipio', 'The fewest: {c}, in {n} municipios', { c: fmt(r.min) }) : T('The fewest: {c}, in {names}', { c: fmt(r.min), names: r.fewest.join(', ') }))}</div>`,
        T('A count, not a rate: a municipio with more residents often has more places. Click a municipio to open it on the map.') + (ar && ar.split.size ? ' ' + T('A municipio divided between districts counts only its places inside this one.') : '') + noPoint(d)));
    } else out.push(`<p class="ws-none">${esc(T('The ranking of municipios needs every place. Turn off "Only what the map shows" to see it.'))}</p>`);
    const regs = ar ? [] : tally(seenF, f => x.regionOf(f.properties.municipio));
    if (regs.length) { const mx = regs[0][1]; out.push(card('region', T('By tourism region'), `<div class="ws-bars">${regs.map(([r, n]) => `<button type="button" class="ws-bar${R.size && !R.has(r) ? ' off' : ''}${R.has(r) ? ' on' : ''}" data-region="${esc(r)}" aria-pressed="${R.has(r)}"><span class="bl"><b>${esc(r)}</b><em>${esc(fmt(n))}</em></span><span class="tr"><i style="width:${Math.max(2, n / mx * 100).toFixed(1)}%"></i></span></button>`).join('')}</div>`, T('Click a region to filter.'))); }
    follow(k);
    body.innerHTML = `<div class="ws-about"><b>${esc(T(L.label))}</b><button type="button" class="linklike" data-help="fac_${esc(k)}">${icon('info')}${esc(T('What it means, source and cautions'))}</button><button type="button" class="linklike" id="ptTable">${icon('table_view')}${esc(T('See the list of places'))}</button></div>` + out.join('');
    const $1 = (id) => document.getElementById(id), again = x.again;
    wireBar(x);
    $1('ptTable').onclick = () => show(k);
    body.querySelectorAll('[data-region]').forEach(e => { e.onclick = () => { const r = e.dataset.region; W.regions.has(r) ? W.regions.delete(r) : W.regions.add(r); again(); }; });
    body.querySelectorAll('[data-wfold]').forEach(e => { e.onclick = () => x.fold(e.dataset.wfold); });
    body.querySelectorAll('[data-ptplace]').forEach(e => { e.onclick = () => { if (typeof selectMuni === 'function') selectMuni(e.dataset.ptplace); }; });
  }

  function wireBar({ W, bar, again }) {
    const $1 = (id) => document.getElementById(id), refocus = (id) => { const e = $1(id); if (e) e.focus(); };
    if ($1('wsClear')) $1('wsClear').onclick = () => { W.regions.clear(); W.view = false; if (typeof MapArea !== 'undefined' && MapArea.on()) MapArea.set(false); again(); };
    if ($1('wsArea')) $1('wsArea').onchange = (e) => { MapArea.set(e.target.checked); again(); refocus('wsArea'); };
    $1('wsView').onchange = (e) => { W.view = e.target.checked; again(); };
    $1('wsFor').onchange = (e) => { W.key = e.target.value; W.range = null; again(); };
    bar.querySelectorAll('[data-unregion]').forEach(e => { e.onclick = () => { W.regions.delete(e.dataset.unregion); again(); }; });
  }

  // ── The workbench's Places tab ──────────────────────────────────────────────
  const B = { k: null, from: null, col: 0, dir: 1, find: '', box: null, sig: '' };
  // The tab also lists the areas of a layer by census tract, hexagon, ZIP code or subbarrio: js/areas.js makes their table, which starts at the measure the map shows, the highest first.
  const areas = () => (window.AreasView ? AreasView.list() : []), listed = () => list().concat(areas()), isNum = (how) => how === 'n' || typeof how === 'function';
  const start = (k) => { const c = areas().some(l => l.k === k) ? AreasView.shown(k) : 0; B.k = k; B.col = c; B.dir = c ? -1 : 1; B.find = ''; };
  /** The layer chosen in the Insights is the one the tab shows next (sync). */
  const follow = (k) => { if (B.from !== k) { B.from = k; start(k); if (B.box) B.sig = ''; } };
  const show = (k) => { if (B.k !== k) start(k); openBench('places'); };
  const openBench = (tab) => ECON.api.ready().then(ok => { if (ok !== false) window.ECON.api.benchOpen(tab); });
  const plain = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const write = (v, how) => (v == null || v === '' ? '' : typeof how === 'function' ? how(v) : how === 'n' ? fmt(v, Number.isInteger(+v) ? 0 : 1) : how === 'sy' ? schoolYear(v) : String(v));
  /** The table of a layer: the headings, and a row per place with its values as numbers or text. */
  function table(k, L, d) {
    const more = COLS[k] || [], head = [T('Name'), T('Municipality'), T('Kind'), ...more.map(c => T(c[1]))], how = [null, null, null, ...more.map(c => c[2])];
    return { head, how, rows: d.features.map(f => { const p = f.properties; return { f, v: [p.name || T('No name recorded'), p.municipio, T(kindOf(L, p).label), ...more.map(c => (p[c[0]] == null ? null : p[c[0]]))] }; }) };
  }
  function pick(rows, st) {
    const q = plain(st.find), out = q ? rows.filter(r => plain(r.v[0]).includes(q) || plain(r.v[1]).includes(q) || plain(r.v[2]).includes(q)) : rows.slice();
    const c = st.col; return out.sort((a, b) => { const x = a.v[c], y = b.v[c]; if (x == null || y == null) return (x == null) - (y == null); return st.dir * (typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), 'es')); });
  }
  function bench(box) {
    B.box = box; const ls = listed(); B.sig = ls.map(l => l.k).join();
    if (!ls.length) { box.innerHTML = `<div class="empty">${esc(T('Turn on a layer of places, tracts or hexagons, such as Public schools, to see its list. The other views use datasets by municipio.'))}</div>`; return; }
    if (!ls.some(l => l.k === B.k)) start(ls[0].k);
    const k = B.k, L = Facilities.LAYERS[k], A = areas().some(l => l.k === k), t = A ? AreasView.table(k) : table(k, L, Facilities.doc(k)); if (B.col >= t.head.length) B.col = 0;
    const sc = A ? null : scope(redo), ar = sc && sc.area, all = t.rows.length;
    if (ar) t.rows = t.rows.filter(r => ar.has(r.f)); else if (sc) t.rows = [];
    const rows = pick(t.rows, B), shown = rows.slice(0, ROWS);
    box.innerHTML = `<div class="eb-tools"><label>${esc(A ? T('Layer') : T('Places'))} <select id="ptFor">${ls.map(l => `<option value="${esc(l.k)}"${l.k === k ? ' selected' : ''}>${esc(l.label)}</option>`).join('')}</select></label><label>${esc(T('Find'))} <input type="search" id="ptFind" value="${esc(B.find)}" placeholder="${esc(A ? T('Name or municipality') : T('Name, municipality or kind'))}"></label>${A ? '' : areaSwitch('ptArea')}<span class="ec-count" role="status">${esc(A ? (rows.length > ROWS ? T('The first {n} of {areas}. Search, or download them all.', { n: fmt(ROWS), areas: AreasView.count(k, rows.length) }) : AreasView.count(k, rows.length)) : sc && sc.wait ? sc.wait : ar && rows.length <= ROWS ? T('{n} of {m} places', { n: fmt(rows.length), m: fmt(all) }) : rows.length > ROWS ? T('The first {n} of {m} places. Search, or download them all.', { n: fmt(ROWS), m: fmt(rows.length) }) : Tn(rows.length, '{n} place', '{n} places'))}</span><button type="button" class="btn small" id="ptCsv"${sc && sc.wait ? ' disabled' : ''}>${icon('download')}${esc(T('Download CSV'))}</button></div>
      <div class="eb-scroll" tabindex="0" role="region" aria-label="${esc(A ? T('Table of the areas on the map, scrollable') : T('Table of the places on the map, scrollable'))}"><table class="ec-tbl wide"><thead><tr>${t.head.map((h, c) => `<th scope="col"${isNum(t.how[c]) ? ' class="num"' : ''} aria-sort="${B.col === c ? (B.dir > 0 ? 'ascending' : 'descending') : 'none'}"><button type="button" class="sortb" data-c="${c}">${esc(h)}${B.col === c ? (B.dir > 0 ? ' ▲' : ' ▼') : ''}</button></th>`).join('')}</tr></thead>
      <tbody>${shown.map((r, i) => `<tr>${r.v.map((v, c) => (c ? `<td${isNum(t.how[c]) ? ' class="num"' : ''}>${esc(write(v, t.how[c])) || (r.say && r.say[c] ? '' : '—')}${r.say && r.say[c] ? ` <i>(${esc(r.say[c])})</i>` : ''}</td>` : `<th scope="row"><button type="button" class="linklike" data-pt="${i}">${esc(v)}</button></th>`)).join('')}</tr>`).join('')}</tbody></table></div>`;
    const q = (s) => box.querySelector(s);
    q('#ptFor').onchange = (e) => { start(e.target.value); bench(box); };
    if (q('#ptArea')) q('#ptArea').onchange = (e) => { MapArea.set(e.target.checked); redo(); const i = q('#ptArea'); if (i) i.focus(); };
    q('#ptFind').oninput = (e) => { B.find = e.target.value; const at = e.target.selectionStart; bench(box); const i = q('#ptFind'); i.focus(); try { i.setSelectionRange(at, at); } catch { /* not a text field */ } };
    q('thead').onclick = (e) => { const b = e.target.closest('.sortb'); if (!b) return; const c = +b.dataset.c; B.dir = B.col === c ? -B.dir : t.how[c] ? -1 : 1; B.col = c; bench(box); const n = q(`.sortb[data-c="${c}"]`); if (n) n.focus(); };
    q('tbody').onclick = (e) => { const b = e.target.closest('[data-pt]'); if (b) Facilities.open(k, shown[+b.dataset.pt].f); };
    q('#ptCsv').onclick = () => (A ? saveFile({ name: `pr_areas_${k}.csv`, note: T('Each row is one area. Its latitude and longitude are those of its center.'), rows: [t.csv.head, ...rows.map(r => t.csv.row(r))], from: [L.file] }) : saveFile({ name: `pr_places_${k}${ar ? '_' + sc.r.id : ''}.csv`, note: ar ? areaText(sc) : undefined, rows: [['GEOID', ...t.head, T('Latitude'), T('Longitude')], ...rows.map(r => [r.f.properties.geoid, ...r.v.map((v, c) => (t.how[c] === 'sy' ? schoolYear(v) : v)), r.f.geometry.coordinates[1], r.f.geometry.coordinates[0]])], from: [L.file] }));
  }
  /** What the download says of its area. */
  const areaText = (sc) => T('Only the places in this area: {name}.', { name: sc.title }) + (sc.r.district ? ' ' + T('A place in a municipio divided between districts is in the district whose outline holds it, or in the nearest one of its municipio.') : '');
  const redo = () => { if (B.box && B.box.isConnected && B.box.querySelector('#ptFor')) bench(B.box); };
  /** A layer went on or off: the open Places tab follows. */
  function sync() { if (B.box && B.box.isConnected && B.box.querySelector('#ptFor, .empty') && listed().map(l => l.k).join() !== B.sig) bench(B.box); }

  window.PointsView = { list, insights, bars, wireBar, follow, show, bench, sync, redo, _test: { isPoints, kinds, years, byMuni, noPoint, added, table, pick, COLS, YEARS, schoolYear } };
})();
