/* The Eastern Region baseline of the Tourism supply page (tourism-supply.html, section 7; HANDOFF decision 131, step 5; docs/tourism-supply.md).
   js/tourism_supply_page.js loads it once the page has drawn its figures. One table: the types of tourism places down the side, the 15 municipios of
   FPR's Eastern Region across (data/geo/regions.json, region "ersv": regions.py), and the region as their sum; under them the Tourism Company's
   endorsed lodging and its rooms. Every figure is a count the page already holds (data/tourism_supply.json: type_counts, endorsed, rooms), so the
   table always agrees with the rest of the page and includes the places that no map draws. No name of a place is here.
   A row or a cell carries data-go, so the lists of the page (js/tourism_supply_list.js) open the places behind a number. */
(function (root) {
  'use strict';
  const REGION = 'ersv';
  const same = (a, b) => a.length === b.length && a.slice().sort().join() === b.slice().sort().join();

  /** The table as numbers. D: tourism_supply.json; ids: the municipio codes of the region; cats: the categories in the page's order.
      { cols: [positions in D.municipios], names, rows: [{ kind: 'category' | 'type' | 'all' | 'lodging', key, category, cells: [n for each municipio], total }],
        tourism: the tourism region made of the same municipios, or '' } */
  function matrix(D, ids, cats) {
    const M = D.municipios, cols = ids.map(id => M.ids.indexOf(id)).filter(i => i >= 0).sort((a, b) => M.names[a].localeCompare(M.names[b], 'es'));
    const sum = (a) => a.reduce((s, v) => s + v, 0), rows = [];
    cats.forEach(c => {
      const types = D.types.map((t, j) => ({ t, j })).filter(x => x.t.category === c).map(x => ({ kind: 'type', key: x.t.type, category: c, cells: cols.map(i => M.type_counts[i][x.j]) })).filter(r => sum(r.cells) > 0);
      rows.push({ kind: 'category', key: c, category: c, cells: cols.map(i => M[c][i]) }, ...types.sort((a, b) => sum(b.cells) - sum(a.cells) || a.key.localeCompare(b.key)));
    });
    rows.push({ kind: 'all', key: 'places', cells: cols.map(i => M.places[i]) }, { kind: 'lodging', key: 'endorsed', cells: cols.map(i => M.endorsed[i]) }, { kind: 'lodging', key: 'rooms', cells: cols.map(i => M.rooms[i]) });
    rows.forEach(r => { r.total = sum(r.cells); });
    const regs = [...new Set(M.region)], tourism = regs.find(g => same(M.ids.filter((_, i) => M.region[i] === g), cols.map(i => M.ids[i]))) || '';
    return { cols, names: cols.map(i => M.names[i]), rows, tourism };
  }
  /** The rows of the file a reader saves: a heading, then one row for each row of the table. L: { head: [first two headings], region, label(row), category(row) }. */
  const table = (X, L) => [[...L.head, ...X.names, L.region], ...X.rows.map(r => [L.category(r), L.label(r), ...r.cells, r.total])];

  function start(o) {
    const { D, box, tr, fmt, esc } = o;
    const LABEL = { places: 'All tourism places', endorsed: 'Endorsed lodging', rooms: 'Rooms in endorsed lodging' };
    const label = (r) => (r.kind === 'category' ? o.catName(r.key) : r.kind === 'type' ? tr(r.key) : tr(LABEL[r.key]));
    return fetchJson('data/geo/regions.json').then((G) => {   // common.js
      const reg = (G.regions || []).find(g => g.id === REGION);
      if (!reg) throw new Error(REGION);
      const X = matrix(D, reg.ids, o.cats), M = D.municipios, name = tr('Eastern Region'), all = X.rows.find(r => r.kind === 'all');
      const res = X.cols.reduce((s, i) => s + M.residents[i], 0), pc = (a, b) => fmt(b > 0 ? 100 * a / b : 0, 0);
      const hi = all.cells.indexOf(Math.max(...all.cells)), lo = all.cells.indexOf(Math.min(...all.cells)), e = X.rows.find(r => r.key === 'endorsed'), rm = X.rows.find(r => r.key === 'rooms');
      const read = tr('The Eastern Region has {n} tourism places in its {m} municipios: {p}% of the places of Puerto Rico, with {q}% of its residents. {hi} has the most ({hn}) and {lo} the fewest ({ln}). The Tourism Company endorses {e} lodgings there, with {r} rooms.',
        { n: fmt(all.total), m: fmt(X.cols.length), p: pc(all.total, D.pr.places), q: pc(res, D.pr.residents), hi: X.names[hi], hn: fmt(all.cells[hi]), lo: X.names[lo], ln: fmt(all.cells[lo]), e: fmt(e.total), r: fmt(rm.total) })
        + (X.tourism ? ' ' + tr('Its municipios are the same as those of the tourism region {g}.', { g: X.tourism }) : '');
      const inRegion = X.tourism ? `&amp;r=${esc(X.tourism)}` : '';
      const go = (r) => (r.kind === 'type' ? ` data-go="t=${esc(r.key)}${inRegion}"` : r.kind === 'category' ? ` data-go="c=${r.key}${inRegion}"` : r.kind === 'all' && X.tourism ? ` data-go="r=${esc(X.tourism)}"` : '');
      const cell = (r, v, i) => `<td class="num${v ? '' : ' ts-zero'}"${r.kind === 'lodging' || i == null ? '' : ` data-go="m=${M.ids[X.cols[i]]}"`}>${fmt(v)}</td>`;
      const line = (r) => `<tr class="ts-e-${r.kind}"${go(r)}><th scope="row">${r.kind === 'type' ? `<i class="${o.catClass[r.category]}"></i>` : ''}${esc(label(r))}</th>${r.cells.map((v, i) => cell(r, v, i)).join('')}${cell(r, r.total)}</tr>`;
      box.innerHTML = `<p class="pm-p" aria-live="polite">${esc(read)}</p>
        <div class="card pm-tablebox ts-east"><table class="pm-table hc-table"><caption>${esc(tr('Tourism places by type in each municipio of the Eastern Region, with the endorsed lodging'))}</caption>
        <thead><tr><th scope="col">${esc(tr('Type'))}</th>${X.names.map(n => `<th scope="col" class="num">${esc(n)}</th>`).join('')}<th scope="col" class="num">${esc(name)}</th></tr></thead>
        <tbody>${X.rows.map(line).join('')}</tbody></table></div>
        <p class="pm-p"><button type="button" class="pm-btn" id="tsEastSave">${esc(tr('Save this table (CSV)'))}</button></p>`;
      box.querySelector('#tsEastSave').onclick = () => root.saveFile({ name: 'tourism_supply_eastern_region.csv', rows: table(X, { head: [tr('Category'), tr('Type')], region: name, label, category: (r) => (r.category ? o.catName(r.category) : '') }), from: ['tourism_supply.json'] });
      return X;
    }).catch((e) => { box.innerHTML = `<p class="pm-p">${esc(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }

  const api = { start, matrix, table, REGION };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.TourismSupplyEast = api;
})(typeof window !== 'undefined' ? window : globalThis);
