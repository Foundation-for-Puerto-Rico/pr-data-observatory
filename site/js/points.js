/* PR Data Observatory: the places drawn on the 2D map (schools, colleges, bridges…) in the Insights and in the workbench (docs/workspace.md, "Places").

   A layer of points has no value per municipio, so the engine (js/core/) does not know it. This script counts the points of a layer by municipio, kind and
   year, from the file the layer already loaded (js/facilities.js): it downloads nothing and estimates nothing.

     list()         the point layers that are on and loaded: [{ key: 'pt:schools', k, label }]
     insights(x)    the Insights of one of them, with the region and "only what the map shows" filters of js/ws_map.js
     bench(box)     the workbench's Places tab: a table with one row per place, to sort, search, download, and open on the map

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
    const { k, W, bar, body, card } = x, L = Facilities.LAYERS[k], d = Facilities.doc(k), b = W.view && typeof map !== 'undefined' ? map.getBounds() : null;
    const inMap = (f) => !b || b.contains([f.geometry.coordinates[1], f.geometry.coordinates[0]]);
    const seenF = d.features.filter(inMap), feats = seenF.filter(f => !W.regions.size || W.regions.has(x.regionOf(f.properties.municipio)));
    const munis = x.munis.filter(n => !W.regions.size || W.regions.has(x.regionOf(n))), on = W.regions.size || W.view;
    bar.innerHTML = `<div class="ws-scope">${icon('filter_alt')}<b>${esc(on ? T('{n} of {m} places', { n: fmt(feats.length), m: fmt(d.features.length) }) : Tn(d.features.length, '{n} place', '{n} places'))}</b>${on ? `<button type="button" class="linklike" id="wsClear">${icon('restart_alt')}${esc(T('Clear filters'))}</button>` : ''}</div>
      <p class="ws-how">${esc(on ? T('The figures below count only these places. The map still shows all of them.') : T('Click a region to filter the figures below.'))}</p>
      <div class="ws-chips">${[...W.regions].map(r => `<button type="button" class="ws-chip" data-unregion="${esc(r)}">${esc(r)} ${icon('close')}</button>`).join('')}</div>
      <label class="ws-switch"><input type="checkbox" id="wsView"${W.view ? ' checked' : ''}><span></span>${esc(T('Only what the map shows'))}</label>
      <label class="ws-for">${esc(T('Figures for'))} <select id="wsFor">${x.options}</select></label>`;
    const out = [card('figure', T('On the map'), `<div class="ws-big">${esc(fmt(feats.length))}</div><div class="ws-sub">${esc(Tn(new Set(feats.map(f => f.properties.municipio)).size, 'places, in {n} municipio', 'places, in {n} municipios'))}</div>`, Facilities.note(k))];
    const ks = kinds(L, feats); if (ks.length > 1) out.push(card('kind', T('By kind'), bars(ks.slice(0, 8)), ks.length > 8 ? T('The eight most common kinds. The workbench table has all of them.') : ''));
    const Y = YEARS[k], ys = Y ? years(feats, Y.prop) : []; if (ys.length > 1) out.push(card('ptyear', T(Y.title), yearChart(ys, Y, L.color), T(Y.note)));
    if (!W.view) {   // part of a municipio can be outside the map: its count would be wrong, and "none" would be too
      const r = byMuni(feats, munis);
      if (r.top.length) out.push(card('rank', T('Municipios with the most and the fewest'), `<ol class="ws-rank">${r.top.map(([n, c], i) => `<li><button type="button" data-ptplace="${esc(n)}"><span class="n">${i + 1}</span><span class="nm">${esc(n)}</span><span class="v">${esc(fmt(c))}</span></button></li>`).join('')}</ol><div class="ws-sub">${esc(r.fewest.length > NAMES ? Tn(r.fewest.length, 'The fewest: {c}, in {n} municipio', 'The fewest: {c}, in {n} municipios', { c: fmt(r.min) }) : T('The fewest: {c}, in {names}', { c: fmt(r.min), names: r.fewest.join(', ') }))}</div>`,
        T('A count, not a rate: a municipio with more residents often has more places. Click a municipio to open it on the map.') + noPoint(d)));
    } else out.push(`<p class="ws-none">${esc(T('The ranking of municipios needs every place. Turn off "Only what the map shows" to see it.'))}</p>`);
    const regs = tally(seenF, f => x.regionOf(f.properties.municipio));
    if (regs.length) { const mx = regs[0][1]; out.push(card('region', T('By tourism region'), `<div class="ws-bars">${regs.map(([r, n]) => `<button type="button" class="ws-bar${W.regions.size && !W.regions.has(r) ? ' off' : ''}${W.regions.has(r) ? ' on' : ''}" data-region="${esc(r)}" aria-pressed="${W.regions.has(r)}"><span class="bl"><b>${esc(r)}</b><em>${esc(fmt(n))}</em></span><span class="tr"><i style="width:${Math.max(2, n / mx * 100).toFixed(1)}%"></i></span></button>`).join('')}</div>`, T('Click a region to filter.'))); }
    if (B.from !== k) { B.from = B.k = k; B.col = 0; B.dir = 1; B.find = ''; if (B.box) B.sig = ''; }   // the layer chosen here is the one the Places tab shows next (sync)
    body.innerHTML = `<div class="ws-about"><b>${esc(T(L.label))}</b><button type="button" class="linklike" data-help="fac_${esc(k)}">${icon('info')}${esc(T('What it means, source and cautions'))}</button><button type="button" class="linklike" id="ptTable">${icon('table_view')}${esc(T('See the list of places'))}</button></div>` + out.join('');
    const $1 = (id) => document.getElementById(id), again = x.again;
    if ($1('wsClear')) $1('wsClear').onclick = () => { W.regions.clear(); W.view = false; again(); };
    $1('wsView').onchange = (e) => { W.view = e.target.checked; again(); };
    $1('wsFor').onchange = (e) => { W.key = e.target.value; W.range = null; again(); };
    $1('ptTable').onclick = () => { if (B.k !== k) { B.k = k; B.col = 0; B.dir = 1; B.find = ''; } openBench('places'); };
    bar.querySelectorAll('[data-unregion]').forEach(e => { e.onclick = () => { W.regions.delete(e.dataset.unregion); again(); }; });
    body.querySelectorAll('[data-region]').forEach(e => { e.onclick = () => { const r = e.dataset.region; W.regions.has(r) ? W.regions.delete(r) : W.regions.add(r); again(); }; });
    body.querySelectorAll('[data-wfold]').forEach(e => { e.onclick = () => x.fold(e.dataset.wfold); });
    body.querySelectorAll('[data-ptplace]').forEach(e => { e.onclick = () => { if (typeof selectMuni === 'function') selectMuni(e.dataset.ptplace); }; });
  }

  // ── The workbench's Places tab ──────────────────────────────────────────────
  const B = { k: null, from: null, col: 0, dir: 1, find: '', box: null, sig: '' };
  const openBench = (tab) => ECON.api.ready().then(ok => { if (ok !== false) window.ECON.api.benchOpen(tab); });
  const plain = (s) => String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const write = (v, how) => (v == null || v === '' ? '' : how === 'n' ? fmt(v, Number.isInteger(+v) ? 0 : 1) : how === 'sy' ? schoolYear(v) : String(v));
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
    B.box = box; const ls = list(); B.sig = ls.map(l => l.k).join();
    if (!ls.length) { box.innerHTML = `<div class="empty">${esc(T('Turn on a layer of places, such as Public schools, to see its list. The other views use datasets by municipio.'))}</div>`; return; }
    if (!ls.some(l => l.k === B.k)) { B.k = ls[0].k; B.col = 0; B.dir = 1; B.find = ''; }
    const k = B.k, L = Facilities.LAYERS[k], t = table(k, L, Facilities.doc(k)); if (B.col >= t.head.length) B.col = 0;
    const rows = pick(t.rows, B), shown = rows.slice(0, ROWS);
    box.innerHTML = `<div class="eb-tools"><label>${esc(T('Places'))} <select id="ptFor">${ls.map(l => `<option value="${esc(l.k)}"${l.k === k ? ' selected' : ''}>${esc(l.label)}</option>`).join('')}</select></label><label>${esc(T('Find'))} <input type="search" id="ptFind" value="${esc(B.find)}" placeholder="${esc(T('Name, municipality or kind'))}"></label><span class="ec-count" role="status">${esc(rows.length > ROWS ? T('The first {n} of {m} places. Search, or download them all.', { n: fmt(ROWS), m: fmt(rows.length) }) : Tn(rows.length, '{n} place', '{n} places'))}</span><button type="button" class="btn small" id="ptCsv">${icon('download')}${esc(T('Download CSV'))}</button></div>
      <div class="eb-scroll" tabindex="0" role="region" aria-label="${esc(T('Table of the places on the map, scrollable'))}"><table class="ec-tbl wide"><thead><tr>${t.head.map((h, c) => `<th scope="col"${t.how[c] === 'n' ? ' class="num"' : ''} aria-sort="${B.col === c ? (B.dir > 0 ? 'ascending' : 'descending') : 'none'}"><button type="button" class="sortb" data-c="${c}">${esc(h)}${B.col === c ? (B.dir > 0 ? ' ▲' : ' ▼') : ''}</button></th>`).join('')}</tr></thead>
      <tbody>${shown.map((r, i) => `<tr>${r.v.map((v, c) => (c ? `<td${t.how[c] === 'n' ? ' class="num"' : ''}>${esc(write(v, t.how[c])) || '—'}</td>` : `<th scope="row"><button type="button" class="linklike" data-pt="${i}">${esc(v)}</button></th>`)).join('')}</tr>`).join('')}</tbody></table></div>`;
    const q = (s) => box.querySelector(s);
    q('#ptFor').onchange = (e) => { B.k = e.target.value; B.col = 0; B.dir = 1; B.find = ''; bench(box); };
    q('#ptFind').oninput = (e) => { B.find = e.target.value; const at = e.target.selectionStart; bench(box); const i = q('#ptFind'); i.focus(); try { i.setSelectionRange(at, at); } catch { /* not a text field */ } };
    q('thead').onclick = (e) => { const b = e.target.closest('.sortb'); if (!b) return; const c = +b.dataset.c; B.dir = B.col === c ? -B.dir : t.how[c] ? -1 : 1; B.col = c; bench(box); const n = q(`.sortb[data-c="${c}"]`); if (n) n.focus(); };
    q('tbody').onclick = (e) => { const b = e.target.closest('[data-pt]'); if (b) Facilities.open(k, shown[+b.dataset.pt].f); };
    q('#ptCsv').onclick = () => saveFile({ name: `pr_places_${k}.csv`, rows: [['GEOID', ...t.head, T('Latitude'), T('Longitude')], ...rows.map(r => [r.f.properties.geoid, ...r.v.map((v, c) => (t.how[c] === 'sy' ? schoolYear(v) : v)), r.f.geometry.coordinates[1], r.f.geometry.coordinates[0]])], from: [L.file] });
  }
  /** A layer went on or off: the open Places tab follows. */
  function sync() { if (B.box && B.box.isConnected && B.box.querySelector('#ptFor, .empty') && list().map(l => l.k).join() !== B.sig) bench(B.box); }

  window.PointsView = { list, insights, bench, sync, _test: { isPoints, kinds, years, byMuni, noPoint, table, pick, COLS, YEARS, schoolYear } };
})();
