/* Change over time on the Tourism supply page (tourism-supply.html, section 8; HANDOFF decision 131, step 7; docs/tourism-supply.md).
   js/tourism_supply_page.js loads it once the page has drawn its figures. Reads data/tourism_change.json (tourism_change.py: for each Overture release
   kept, the counted places of each municipio by type, on the page's one basis) and draws the island's places by category in each release, and each
   municipio's places in the first and the newest release with the change. Counts only: no name of a place. */
(function (root) {
  'use strict';
  const sum = (a) => a.reduce((s, v) => s + v, 0);

  /** The figures. H: tourism_change.json; cats: the categories in the page's order.
      { rel: [release], pr: { [cat]: [n per release], all: [n per release] }, munis: [{ id, name, first, last, change, pct }] } */
  function series(H, cats) {
    const R = H.releases, col = (c) => H.types.map((t, j) => (t[0] === c ? j : -1)).filter(j => j >= 0);
    const pr = { all: R.map(r => sum(r.counts.map(sum))) };
    cats.forEach(c => { const js = col(c); pr[c] = R.map(r => sum(r.counts.map(row => sum(js.map(j => row[j]))))); });
    const first = R[0], last = R[R.length - 1];
    const munis = H.municipios.ids.map((id, i) => {
      const a = sum(first.counts[i]), b = sum(last.counts[i]);
      return { id, name: H.municipios.names[i], first: a, last: b, change: b - a, pct: a ? 100 * (b - a) / a : null };
    });
    return { rel: R.map(r => r.release), accessed: R.map(r => r.accessed), pr, munis };
  }
  /** Rows in an order: [key, direction]; ties by name. */
  function order(rows, k, dir) {
    return rows.slice().sort((a, b) => (k === 'name' ? dir * a.name.localeCompare(b.name, 'es') : dir * (((a[k] == null ? -Infinity : a[k]) - (b[k] == null ? -Infinity : b[k])) || 0)) || a.name.localeCompare(b.name, 'es'));
  }

  function start(o) {
    const { box, tr, fmt, esc, cats, catName } = o, lang = root.I18N && root.I18N.lang === 'es' ? 'es' : 'en';
    const month = (rel) => new Date(rel.slice(0, 10) + 'T12:00:00').toLocaleDateString(lang === 'es' ? 'es-PR' : 'en-US', { month: 'long', year: 'numeric' });
    const sign = (n) => (n > 0 ? '+' : n < 0 ? '−' : '') + fmt(Math.abs(n));
    const pct = (v) => (v == null ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '') + fmt(Math.abs(v), 1) + '%');
    return fetchJson('data/tourism_change.json').then((H) => {   // common.js
      const X = series(H, cats), n = X.rel.length, a = X.pr.all[0], b = X.pr.all[n - 1];
      if (n < 2) { box.innerHTML = `<p class="pm-p">${esc(tr('Only one release has been counted so far: the change will show from the next one.'))}</p>`; return X; }
      const up = X.munis.filter(m => m.change > 0).length, down = X.munis.filter(m => m.change < 0).length, same = X.munis.length - up - down;
      const where = !down && !same ? 'They rose in every municipio.' : !down ? 'They rose in {up} municipios and fell in none; {same} stayed the same.' : !same ? 'They rose in {up} municipios and fell in {down}.' : 'They rose in {up} municipios, fell in {down} and stayed the same in {same}.';
      const read = tr(b >= a ? 'From {first} to {last} the tourism places counted in Puerto Rico went from {a} to {b}: {n} more ({p}).' : 'From {first} to {last} the tourism places counted in Puerto Rico went from {a} to {b}: {n} fewer ({p}).',
        { first: month(X.rel[0]), last: month(X.rel[n - 1]), a: fmt(a), b: fmt(b), n: fmt(Math.abs(b - a)), p: pct(100 * (b - a) / a) }) + ' ' + tr(where, { up: fmt(up), down: fmt(down), same: fmt(same) });
      const head = X.rel.map((r, i) => `<th scope="col" class="num"><abbr title="${esc(tr('Overture release {r}, downloaded {d}', { r, d: X.accessed[i] || '—' }))}">${esc(month(r))}</abbr></th>`).join('');
      const line = (label, v, bold) => `<tr${bold ? ' class="ts-e-all"' : ''}><th scope="row">${label}</th>${v.map(x => `<td class="num">${fmt(x)}</td>`).join('')}<td class="num">${sign(v[n - 1] - v[0])}</td><td class="num">${pct(v[0] ? 100 * (v[n - 1] - v[0]) / v[0] : null)}</td></tr>`;
      let S = ['change', -1];
      const munis = () => {
        const th = (k, l, num) => `<th scope="col"${num ? ' class="num"' : ''}${S[0] === k ? ` aria-sort="${S[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${k}">${esc(l)}</button></th>`;
        const t = box.querySelector('#tsChMunis');
        t.innerHTML = `<table class="pm-table hc-table"><caption>${esc(tr('Tourism places of each municipio in the first and the newest release: select a heading to sort'))}</caption>
          <thead><tr>${th('name', tr('Municipio'))}${th('first', month(X.rel[0]), 1)}${th('last', month(X.rel[n - 1]), 1)}${th('change', tr('Change'), 1)}${th('pct', tr('Change (%)'), 1)}</tr></thead>
          <tbody>${order(X.munis, S[0], S[1]).map(m => `<tr><th scope="row">${esc(m.name)}</th><td class="num">${fmt(m.first)}</td><td class="num">${fmt(m.last)}</td><td class="num">${sign(m.change)}</td><td class="num">${pct(m.pct)}</td></tr>`).join('')}</tbody></table>`;
        t.querySelectorAll('button[data-k]').forEach(btn => { btn.onclick = () => { const k = btn.dataset.k; S = [k, S[0] === k ? -S[1] : (k === 'name' ? 1 : -1)]; munis(); }; });
      };
      box.innerHTML = `<p class="pm-p" aria-live="polite">${esc(read)}</p>
        <div class="card pm-tablebox"><table class="pm-table hc-table"><caption>${esc(tr('Tourism places of Puerto Rico by category in each Overture release'))}</caption>
        <thead><tr><th scope="col">${esc(tr('Category'))}</th>${head}<th scope="col" class="num">${esc(tr('Change'))}</th><th scope="col" class="num">${esc(tr('Change (%)'))}</th></tr></thead>
        <tbody>${cats.map(c => line(`<i class="${o.catClass[c]}"></i>${esc(catName(c))}`, X.pr[c])).join('')}${line(esc(tr('All tourism places')), X.pr.all, true)}</tbody></table></div>
        <h3 class="hc-h3">${esc(tr('The municipios'))}</h3><div class="card pm-tablebox" id="tsChMunis"></div>
        <p class="pm-p"><button type="button" class="pm-btn" id="tsChSave">${esc(tr('Save the counts of every release (CSV)'))}</button></p>`;
      munis();
      box.querySelector('#tsChSave').onclick = () => root.saveFile({ name: 'tourism_supply_by_release.csv', rows: table(H, tr, catName), from: ['tourism_change.json'] });
      return X;
    }).catch((e) => { box.innerHTML = `<p class="pm-p">${esc(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }
  /** The saved file: one row for each release, municipio and type with places in any release. */
  function table(H, tr, catName = (c) => c) {
    const out = [[tr('Overture release'), tr('Downloaded'), tr('Municipio code'), tr('Municipio'), tr('Category'), tr('Type'), tr('Places')]];
    const keep = H.types.map((_, j) => H.releases.some(r => r.counts.some(row => row[j] > 0)));
    H.releases.forEach(r => H.municipios.ids.forEach((id, i) => H.types.forEach((t, j) => { if (keep[j] && H.releases.some(x => x.counts[i][j] > 0)) out.push([r.release, r.accessed, id, H.municipios.names[i], catName(t[0]), tr(t[1]), r.counts[i][j]]); })));
    return out;
  }

  const api = { start, series, order, table };
  if (typeof module === 'object' && module.exports) module.exports = api; else root.TourismSupplyChange = api;
})(typeof window !== 'undefined' ? window : globalThis);
