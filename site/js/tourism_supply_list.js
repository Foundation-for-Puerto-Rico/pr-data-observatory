/* The lists of the Tourism supply page (tourism-supply.html; HANDOFF decision 131, step 4; docs/tourism-supply.md). js/tourism_supply_page.js loads it
   with the pin map, once the page has drawn its figures. From any number of the page to the places behind it: a slice of the ring, a bar, or a row or
   a cell of a table carries data-go (m a municipio code, r a tourism region, c a category, t a type; a column of a table adds a category or a sign of
   digital presence); selecting it opens a window with those places, to search, sort, see on the map and save as CSV.
   The list reads data/tourism_places.json (tourism_supply.py), the file of the pins: only the places the map may draw. A withheld place (a private
   home, a holiday rental of an entire home, a care or shelter service) is in no list and no saved file: the window gives their number and no more.
   A row says what a place is and whether its listing had a website, a telephone or a social account; never the address or the number.
   A saved file says, row by row, which contributor gave the listing to Overture and under which license, and where the terms of reuse are
   (docs/overture-licences.md); saveFile (js/common.js) adds the sources and their credit lines. */
(function (root) {
  'use strict';
  const STEP = 100;   // the rows a list shows at first, and adds each time more are asked for
  const SIGNS = [[1, 'with_website', 'With a website', 'Website'], [2, 'with_phone', 'With a telephone', 'Telephone'], [4, 'with_social', 'With a social account', 'Social account']];   // the bit in "signs", the key of the page, its label, and the short one of a row
  // which column of each table adds what to its row: the first column of the categories, or of the signs; or one category for the whole row
  const COLUMNS = { tsTable: { cats: 3 }, tsRegionTable: { cats: 4 }, tsTypePresence: { signs: 2 }, tsStay: { c: 'ACCOMMODATIONS' } };
  const SORTS = ['name', 'type', 'category', 'municipio', 'region', 'signs'];
  const BOXES = ['tsRing', 'tsTypes', 'tsTable', 'tsRegions', 'tsRegionTable', 'tsStay', 'tsTypePresence', 'tsShapeTable', 'tsEast'];   // where the page draws what can be selected

  /** A text without accents or capitals, to search and to name a file. */
  const norm = (s) => String(s == null ? '' : s).normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  /** What a selection asks for: the data-go of the element and of those around it, nearest first, as one object (the nearest wins). */
  function ask(parts) {
    const o = {};
    (parts || []).forEach(p => String(p || '').split('&').forEach(kv => { const i = kv.indexOf('='); if (i > 0 && !(kv.slice(0, i) in o)) o[kv.slice(0, i)] = kv.slice(i + 1); }));
    return o;
  }
  /** What a column of a table adds to its row: { c } or { s }, or {} (table: the id of its box; col: the position of the cell; cats: the categories in the page's order). */
  function column(table, col, cats) {
    const C = COLUMNS[table] || {};
    if (C.c) return { c: C.c };
    if (C.cats != null && col >= C.cats && col < C.cats + cats.length) return { c: cats[col - C.cats] };
    if (C.signs != null && col >= C.signs && col < C.signs + SIGNS.length) return { s: SIGNS[col - C.signs][1] };
    return {};
  }
  /** The filter of a list: { cats, type, region, muni, sign }. A type names its category; a municipio stands alone, without its region. */
  function filterOf(a, types, cats) {
    const t = a.t ? types.find(x => x.type === a.t) : null, c = t ? t.category : cats.includes(a.c) ? a.c : '';
    return { cats: c ? [c] : cats.slice(), type: t ? t.type : '', region: a.m ? '' : a.r || '', muni: a.m || '', sign: SIGNS.some(x => x[1] === a.s) ? a.s : '' };
  }
  /** The places of a list: the positions, in tourism_places.json, of the drawn places that pass the filter (pick: the page's pickPins). */
  function pick(P, regions, f, pickPins) {
    const bit = (SIGNS.find(x => x[1] === f.sign) || [0])[0], idx = pickPins(P, regions, f);
    return bit ? idx.filter(i => P.signs[i] & bit) : idx;
  }
  /** The places whose name, type or municipio holds every word of the search (accents and capitals do not count). text(i): the words of place i. */
  function search(idx, q, text) {
    const words = norm(q).split(/\s+/).filter(Boolean);
    return words.length ? idx.filter(i => { const hay = text(i); return words.every(w => hay.includes(w)); }) : idx;
  }
  /** The places in the order asked: [key, 1 or -1]; cell(i, key) gives the text or the number to compare. A place with no name comes last either way. */
  function order(idx, sort, cell) {
    const [k, dir] = sort, cmp = new Intl.Collator('es', { sensitivity: 'base', numeric: true }).compare;
    return idx.slice().sort((a, b) => {
      const x = cell(a, k), y = cell(b, k);
      if (k === 'name' && !x !== !y) return x ? -1 : 1;
      return (typeof x === 'number' ? x - y : cmp(x, y)) * dir || cmp(cell(a, 'name'), cell(b, 'name')) || a - b;
    });
  }
  /** The rows of the file a reader saves: a heading and one row for each place, with its point, its contributor and the license of the row.
      L: { types, cats, regions, yes, no, head: [14 headings], credit, terms } in the reader's language. */
  function table(P, M, idx, L) {
    const yn = (v) => (v ? L.yes : L.no);
    return [L.head, ...idx.map(i => {
      const t = P.type[i], m = P.municipio[i], s = P.signs[i], c = (P.contributors || [])[P.source ? P.source[i] : -1] || ['', ''];
      return [P.names[i], L.types[t], L.cats[P.categories[t]], M.names[m], M.region[m], yn(s & 1), yn(s & 2), yn(s & 4), P.lat5[i] / 1e5, P.lng5[i] / 1e5, c[0], c[1], L.credit, L.terms];
    })];
  }
  /** A name as the order reads it: without the signs, quotes and spaces it begins with, so that "¿Te dio hambre?" is found under T. */
  const sortName = (s) => String(s || '').replace(/^[^\p{L}\p{N}]+/u, '');
  /** A name for the saved file from the words of its title: letters and digits, without accents. */
  const fileName = (words) => 'tourism_places_' + (norm(words.filter(Boolean).join(' ')).replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '') || 'puerto_rico') + '.csv';

  function start(o) {
    const doc = root.document, { P, D, tr, fmt, esc } = o, M = D.municipios, CATS = o.cats, $ = (s) => doc.querySelector(s);
    const label = { name: 'Name', type: 'Type', category: 'Category', municipio: 'Municipio', region: 'Tourism region', signs: 'Digital presence' };
    const text = [], words = (i) => text[i] || (text[i] = norm(P.names[i] + ' ' + tr(P.types[P.type[i]]) + ' ' + M.names[P.municipio[i]]));
    const signsOf = (i) => SIGNS.filter(([b]) => P.signs[i] & b).map(x => tr(x[3]));
    const cell = (i, k) => (k === 'name' ? sortName(P.names[i]) : k === 'type' ? tr(P.types[P.type[i]]) : k === 'category' ? o.catName(P.categories[P.type[i]]) : k === 'municipio' ? M.names[P.municipio[i]]
      : k === 'region' ? M.region[P.municipio[i]] : signsOf(i).length);
    const S = { f: null, all: [], rows: [], q: '', sort: ['name', 1], shown: STEP };

    doc.body.insertAdjacentHTML('beforeend', `<dialog id="tsDlg" class="data-dlg ts-dlg" aria-labelledby="tsDlgTitle" data-t="skip"><div class="dlg-head"><h2 id="tsDlgTitle"></h2>
      <button type="button" class="icon-btn" id="tsDlgClose" aria-label="${esc(tr('Close'))}"><span class="ms-icon" aria-hidden="true">close</span></button></div>
      <div class="dlg-body"><p class="pm-p" id="tsLRead" aria-live="polite"></p>
      <div class="pm-controls ts-lcontrols"><label>${esc(tr('Search the list'))} <input type="search" id="tsLQ" autocomplete="off"></label>
        <button type="button" class="pm-btn" id="tsLSave">${esc(tr('Save this list (CSV)'))}</button></div>
      <div class="pm-tablebox" id="tsLTable"></div><p class="pm-p" id="tsLMore"></p>
      <p class="pm-small">${esc(tr('To copy or share this list, give credit, pass on the license texts and say what changed.'))} <a href="${esc(o.notice)}">${esc(tr('How to reuse the list'))}</a></p></div></dialog>`);
    const dlg = $('#tsDlg');
    $('#tsDlgClose').onclick = () => dlg.close();
    dlg.addEventListener('click', (e) => { if (e.target === dlg) dlg.close(); });   // a click on the dimmed page around the window closes it

    const area = (f) => (f.muni ? M.names[M.ids.indexOf(f.muni)] : f.region || tr('Puerto Rico'));
    const what = (f) => (f.type ? tr(f.type) : f.cats.length === 1 ? o.catName(f.cats[0]) : tr('Tourism places'));
    const sign = (f) => (f.sign ? tr(SIGNS.find(x => x[1] === f.sign)[2]) : '');
    function read() {
      const f = S.f, n = S.rows.length, w = f.sign ? 0 : o.tally(f).places - S.all.length;
      $('#tsLRead').textContent = (S.q.trim() ? tr('{n} of the {all} places of the list match the search.', { n: fmt(n), all: fmt(S.all.length) }) : tr('Places in the list: {n}.', { n: fmt(n) }))
        + (w > 0 ? ' ' + tr('Counted and not listed (private homes, holiday rentals of an entire home, or care and shelter services): {w}.', { w: fmt(w) }) : '')
        + (f.sign ? ' ' + tr('The figures of the page also count the places that no map draws and no list names.') : '');
    }
    function rows() {
      const [k, dir] = S.sort, R = S.rows.slice(0, S.shown);
      const th = (c) => { const on = k === c; return `<th scope="col"${on ? ` aria-sort="${dir > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${c}">${esc(tr(label[c]))}</button></th>`; };   // css/public_money.css draws the arrow of the order
      $('#tsLTable').innerHTML = R.length ? `<table class="pm-table hc-table"><caption class="sr-only">${esc($('#tsDlgTitle').textContent)}</caption>
        <thead><tr>${SORTS.map(th).join('')}<th scope="col"><span class="sr-only">${esc(tr('Map'))}</span></th></tr></thead>
        <tbody>${R.map(i => { const c = P.categories[P.type[i]]; return `<tr><th scope="row">${esc(P.names[i] || tr('(unnamed)'))}</th><td>${esc(cell(i, 'type'))}</td><td><i class="ts-key ${o.catClass[c]}"></i>${esc(o.catName(c))}</td>
          <td>${esc(cell(i, 'municipio'))}</td><td>${esc(cell(i, 'region'))}</td><td>${esc(signsOf(i).join(' · ') || '—')}</td><td><button type="button" class="pm-btn" data-i="${i}">${esc(tr('See on the map'))}</button></td></tr>`; }).join('')}</tbody></table>`
        : `<p class="pm-p ts-none">${esc(tr('No place passes this choice.'))}</p>`;
      const left = S.rows.length - R.length;
      $('#tsLMore').innerHTML = left > 0 ? `${esc(tr('The first {n} of {all} places are shown.', { n: fmt(R.length), all: fmt(S.rows.length) }))} <button type="button" class="pm-btn" id="tsLMoreBtn">${esc(tr('Show {n} more', { n: fmt(Math.min(STEP, left)) }))}</button>` : '';
      if (left > 0) $('#tsLMoreBtn').onclick = () => { S.shown += STEP; rows(); };
      $('#tsLTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const c = b.dataset.k; S.sort = [c, S.sort[0] === c ? -S.sort[1] : (c === 'signs' ? -1 : 1)]; fill(); const again = $(`#tsLTable button[data-k="${c}"]`); if (again) again.focus(); }; });
      $('#tsLTable').querySelectorAll('button[data-i]').forEach(b => { b.onclick = () => onMap(+b.dataset.i); });
      $('#tsLSave').disabled = !S.rows.length;
    }
    function fill() { S.rows = order(search(S.all, S.q, words), S.sort, cell); read(); rows(); }
    /** Open the window with the places a filter names. */
    function open(f) {
      S.f = f; S.all = pick(P, M.region, f, o.pick); S.q = ''; S.shown = STEP; S.sort = ['name', 1];
      $('#tsDlgTitle').textContent = (sign(f) ? tr('{what} in {area}: {sign}', { what: what(f), area: area(f), sign: sign(f).toLowerCase() }) : tr('{what} in {area}', { what: what(f), area: area(f) }));
      $('#tsLQ').value = '';
      fill();
      if (!dlg.open) dlg.showModal();
      dlg.querySelector('.dlg-body').scrollTop = 0;
    }
    $('#tsLQ').oninput = (e) => { S.q = e.target.value; S.shown = STEP; fill(); };
    $('#tsLSave').onclick = () => {
      const f = S.f, ov = (P.sources || {}).overture || {};
      const L = { types: P.types.map(t => tr(t)), cats: Object.fromEntries(CATS.map(c => [c, o.catName(c)])), yes: tr('yes'), no: tr('no'),
        head: [...['Name', 'Type', 'Category', 'Municipio', 'Tourism region', 'With a website', 'With a telephone', 'With a social account', 'Latitude', 'Longitude', 'Contributor of the listing', 'License of the row', 'Credit', 'Terms of reuse'].map(h => tr(h))],
        credit: `Overture Maps Foundation, overturemaps.org${ov.release ? ', release ' + ov.release : ''}`, terms: new URL(o.notice, root.location.href).href };
      root.saveFile({ name: fileName([f.type || (f.cats.length === 1 ? f.cats[0] : ''), f.sign, area(f)]), rows: table(P, M, S.rows, L), from: ['tourism_places.json'] });
    };
    /** Close the window and show one place of the list on the page's map, with the list's filter. */
    function onMap(i) {
      dlg.close();
      o.show({ cats: S.f.cats.slice(), type: S.f.type, region: S.f.region, muni: S.f.muni }, i);
    }

    // a selection anywhere on the page: the element that carries data-go, with those around it and the column of its table
    const goOf = (el) => {
      const parts = []; let box = '';
      for (let e = el; e && e !== doc.body; e = e.parentElement) { if (e.dataset && e.dataset.go != null) parts.push(e.dataset.go); if (!box && e.id && COLUMNS[e.id]) box = e.id; }
      if (!parts.length) return null;
      const td = el.closest('td, th');
      return Object.assign(ask(parts), box && td ? column(box, td.cellIndex, CATS) : {});
    };
    const go = (el) => { const a = goOf(el); if (a) open(filterOf(a, D.types, CATS)); return !!a; };
    doc.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('main') && !e.target.closest('thead, button:not(.ts-go)')) go(e.target); });
    doc.addEventListener('keydown', (e) => { if ((e.key === 'Enter' || e.key === ' ') && e.target.matches && e.target.matches('svg [data-go]') && go(e.target)) e.preventDefault(); });
    // what can be selected says so to a keyboard and a screen reader: a part of a chart becomes a button, the name of a row is put in one
    const hint = tr('see the list of its places');
    function mark() {
      doc.querySelectorAll('main [data-go]:not([data-on])').forEach(el => {
        el.dataset.on = '1';
        if (el.closest('.ch-svg')) return;   // a shared chart (core/charts.js) is read and selected with its own keys: Enter selects the row it reads
        if (el.namespaceURI === 'http://www.w3.org/2000/svg') {
          const t = el.querySelector('title');
          el.setAttribute('tabindex', '0'); el.setAttribute('role', 'button'); el.setAttribute('aria-label', (t ? t.textContent + ': ' : '') + hint);
        } else if (el.tagName === 'TR') {
          const h = el.querySelector('th[scope="row"]');
          if (h && !h.querySelector('.ts-go')) { const b = doc.createElement('button'); b.type = 'button'; b.className = 'ts-go'; b.title = hint; while (h.firstChild) b.appendChild(h.firstChild); h.appendChild(b); }
        }
      });
    }
    let due = false;
    const seen = new root.MutationObserver(() => { if (due) return; due = true; root.requestAnimationFrame(() => { due = false; mark(); }); });
    BOXES.forEach(id => { const b = doc.getElementById(id); if (b) seen.observe(b, { childList: true, subtree: true }); });   // the page draws these boxes again when a filter or an order changes
    mark();
    doc.documentElement.classList.add('ts-lists');
    return { open, state: S };
  }

  const api = { start, ask, column, filterOf, pick, search, order, table, fileName, sortName, norm, SIGNS, STEP, BOXES, COLUMNS };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.TourismSupplyList = api;
})(typeof window !== 'undefined' ? window : globalThis);
