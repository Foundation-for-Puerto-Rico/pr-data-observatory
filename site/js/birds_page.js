/* Birds of Puerto Rico, a page of the Knowledge Area (birds.html; HANDOFF decision 130, step 1; docs/birds.md).
   Reads data/birds.json (birds.py: counts of the eBird Observation Dataset through GBIF, by municipio, month and year; the listed birds of
   Puerto Rico as a whole) and data/municipios.geojson, and draws
     1 a map of the 78 municipios shaded by records, species or checklists, and their table,
     2 the checklists, species and records by calendar month, and the records by year,
     3 the listed birds, for Puerto Rico as a whole only.
   No point, place name or observer is in the file; a listed bird is never shown by place (birds.py --check). */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const fmt = (v, d = 0) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const esc_ = (s) => (typeof esc === 'function' ? esc(s) : String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])));
  const monthName = (m) => new Date(2001, m, 15).toLocaleDateString(loc(), { month: 'long' });
  const MEASURES = [['checklists', 'Checklists'], ['species', 'Species reported'], ['records', 'Records']];
  const OF = { checklists: 'checklists', species: 'species reported', records: 'records' };
  const STATUS = { Endangered: 'Endangered', Threatened: 'Threatened', 'Proposed Endangered': 'Proposed endangered', 'Proposed Threatened': 'Proposed threatened' };
  const NAMES = {   // the listed birds' names in Spanish are T() keys of the page (make_page.py)
    'Black-capped Petrel': 1, 'Elfin-woods warbler': 1, 'Piping Plover': 1, 'Puerto Rican broad-winged hawk': 1, 'Puerto Rican nightjar': 1, 'Puerto Rican parrot': 1,
    'Puerto Rican plain Pigeon': 1, 'Puerto Rican sharp-shinned hawk': 1, 'Roseate tern': 1, 'Yellow-shouldered blackbird': 1 };

  /** Four cuts that split the values into five classes of about the same size, rounded to whole numbers. */
  function quintiles(values) {
    const a = values.filter(v => v != null && isFinite(v)).sort((p, q) => p - q);
    if (!a.length) return [];
    const at = (p) => { const x = (a.length - 1) * p, i = Math.floor(x), f = x - i; return Math.round(a[i] + (i + 1 < a.length ? (a[i + 1] - a[i]) * f : 0)); };
    return [0.2, 0.4, 0.6, 0.8].map(at);
  }
  /** The class of a value, 0 (lowest) to 4: the number of cuts it reaches; -1 when there is no value. */
  const classOf = (v, cuts) => v == null || !isFinite(v) ? -1 : cuts.filter(c => v >= c).length;
  /** The municipios as rows, in the order asked: [{ id, name, records, species, checklists }]. */
  function rows(d, sort) {
    const M = d.municipios, out = M.ids.map((id, i) => ({ id, name: M.names[i], records: M.records[i], species: M.species[i], checklists: M.checklists[i] }));
    const [k, dir] = sort;
    return out.sort((p, q) => (k === 'name' ? p.name.localeCompare(q.name, 'es') : (p[k] - q[k])) * dir || p.name.localeCompare(q.name, 'es'));
  }
  /** A count over the five years as a count a year. */
  const perYear = (v, years) => (v == null ? null : v / years);
  /** A round top for an axis: 1, 2 or 5 times a power of ten. */
  function niceTop(m) {
    if (!(m > 0)) return 1;
    const p = Math.pow(10, Math.floor(Math.log10(m))), f = m / p;
    return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p;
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
  root.BirdsPage = { quintiles, classOf, rows, perYear, niceTop, projectGeo, NAMES, STATUS };
  if (!doc || !$('#brMap')) return;

  let D, PROJ, S = { measure: 'checklists', month: 'checklists', sort: ['checklists', -1] };
  const span = () => D.period[0] + '–' + D.period[1], nYears = () => D.period[1] - D.period[0] + 1;
  const fail = (el, e) => { el.innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; };
  fetchJson('data/birds.json').then((d) => {
    D = d; monthControls(); months(); years(); table(); listed();
    fetchJson('data/municipios.geojson').then((g) => { PROJ = projectGeo(g); mapControls(); map(); }, (e) => fail($('#brMap'), e));
  }, (e) => fail($('#brMonths'), e));

  function mapControls() {
    $('#brControls').innerHTML = `<label>${esc_(tr('Shade by'))} <select id="brMeasure">${MEASURES.map(([k, l]) => `<option value="${k}"${k === S.measure ? ' selected' : ''}>${esc_(tr(l))}</option>`).join('')}</select></label>`;
    $('#brMeasure').onchange = (e) => { S.measure = e.target.value; map(); };
  }

  function map() {
    const k = S.measure, R = rows(D, [k, -1]), byId = new Map(R.map(r => [r.id, r])), cuts = quintiles(R.map(r => r[k]));
    const title = tr('Map of the 78 municipios shaded by {what} in eBird, {w}', { what: tr(OF[k]), w: span() });
    $('#brMap').innerHTML = `<svg viewBox="0 0 ${PROJ.W} ${PROJ.H}" width="100%" role="img" aria-label="${esc_(title)}"><g>${PROJ.paths.map(p => {
      const r = byId.get(p.id) || {}, c = classOf(r[k], cuts);
      const tip = tr('{name}: {c} checklists, {s} species, {r} records', { name: r.name || p.id, c: fmt(r.checklists), s: fmt(r.species), r: fmt(r.records) });
      return `<path d="${p.d}" class="${c < 0 ? 'hd-na' : 'hd-c' + c}"><title>${esc_(tip)}</title></path>`;
    }).join('')}</g></svg>`;
    tapTip($('#brMap'));
    const lab = cuts.length ? [tr('under {a}', { a: fmt(cuts[0]) }), ...cuts.slice(0, -1).map((c, i) => tr('{a} to under {b}', { a: fmt(c), b: fmt(cuts[i + 1]) })), tr('{a} or more', { a: fmt(cuts[cuts.length - 1]) })] : [];
    $('#brLegend').innerHTML = `<span>${esc_(tr(MEASURES.find(m => m[0] === k)[1]))}, ${esc_(span())}:</span>` + lab.map((l, i) => `<span><i class="hd-c${i}"></i>${esc_(l)}</span>`).join('');
    const hi = R[0], lo = R[R.length - 1];
    $('#brRead').textContent = tr('From {hi} ({hv}) to {lo} ({lv}). Every municipio has reports; the counts follow where birdwatchers go as much as where the birds are.',
      { hi: hi.name, hv: fmt(hi[k]), lo: lo.name, lv: fmt(lo[k]) });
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

  /** Bars: labels, values, a title, a formatter and an aria label. */
  function bars(el, title, labels, values, f, aria, every = 1) {
    const W = 720, H = 260, L = 58, Rm = 10, Tp = 12, B = 28, n = values.length, hi = niceTop(Math.max(1, ...values) * 1.02);
    const bw = (W - L - Rm) / n, y = (v) => Tp + (H - Tp - B) * (1 - v / hi), ticks = [0, 1, 2, 3, 4].map(i => hi * i / 4);
    el.innerHTML = `<h3 class="hc-h3">${esc_(title)}</h3><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc_(aria)}">
      ${ticks.map(t => `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" class="hc-grid"/><text class="tick" x="${L - 6}" y="${y(t) + 4}" text-anchor="end">${esc_(f(t))}</text>`).join('')}
      ${values.map((v, i) => `<rect class="br-bar" x="${(L + i * bw + bw * 0.12).toFixed(1)}" y="${y(v).toFixed(1)}" width="${(bw * 0.76).toFixed(1)}" height="${(H - B - y(v)).toFixed(1)}"><title>${esc_(labels[i] + ': ' + f(v))}</title></rect>`).join('')}
      ${labels.map((l, i) => (i % every === 0 ? `<text class="tick" x="${(L + i * bw + bw / 2).toFixed(1)}" y="${H - 8}" text-anchor="middle">${esc_(l)}</text>` : '')).join('')}</svg>`;
  }

  function monthControls() {
    $('#brMonthBy').innerHTML = MEASURES.map(([k, l]) => `<option value="${k}"${k === S.month ? ' selected' : ''}>${esc_(tr(l))}</option>`).join('');
    $('#brMonthBy').onchange = (e) => { S.month = e.target.value; months(); };
  }
  function months() {
    const k = S.month, n = nYears(), raw = D.months[k], vals = k === 'species' ? raw : raw.map(v => perYear(v, n));
    const labels = raw.map((_, m) => monthName(m).slice(0, 3)), names = raw.map((_, m) => monthName(m));
    const title = k === 'species' ? tr('Species reported in each month, {w}', { w: span() }) : tr('{what} in each month, on average a year, {w}', { what: tr(MEASURES.find(x => x[0] === k)[1]), w: span() });
    bars($('#brMonths'), title, labels, vals, (v) => fmt(v), title);
    const order = vals.map((v, m) => [v, m]).sort((a, b) => b[0] - a[0]), top = order[0], low = order[order.length - 1];
    $('#brMonthRead').textContent = tr('The most in {a} ({av}); the fewest in {b} ({bv}).', { a: names[top[1]], av: fmt(top[0]), b: names[low[1]], bv: fmt(low[0]) });
    $('#brMonthTable').innerHTML = `<table class="pm-table hc-table"><caption class="sr-only">${esc_(tr('Checklists, species and records by month, {w}', { w: span() }))}</caption><thead><tr><th scope="col">${esc_(tr('Month'))}</th><th scope="col" class="num">${esc_(tr('Checklists a year'))}</th><th scope="col" class="num">${esc_(tr('Species reported'))}</th><th scope="col" class="num">${esc_(tr('Records a year'))}</th></tr></thead><tbody>${
      names.map((nm, m) => `<tr><th scope="row">${esc_(nm)}</th><td class="num">${fmt(perYear(D.months.checklists[m], n))}</td><td class="num">${fmt(D.months.species[m])}</td><td class="num">${fmt(perYear(D.months.records[m], n))}</td></tr>`).join('')}</tbody></table>`;
  }

  function years() {
    const Y = D.years, labels = Y.records.map((_, i) => String(Y.first + i));
    bars($('#brYears'), tr('Records in eBird each year, {a} to {b}', { a: labels[0], b: labels[labels.length - 1] }), labels, Y.records, (v) => fmt(v),
      tr('Records in eBird each year, {a} to {b}', { a: labels[0], b: labels[labels.length - 1] }), 5);
  }

  function table() {
    const th = (k, l, num) => { const on = S.sort[0] === k; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${S.sort[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${k}">${esc_(l)}${on ? (S.sort[1] > 0 ? ' ▲' : ' ▼') : ''}</button></th>`; };
    const P = D.pr, row = (nm, r, pr) => `<tr${pr ? ' class="hd-pr"' : ''}><th scope="row">${esc_(nm)}</th><td class="num">${fmt(r.checklists)}</td><td class="num">${fmt(r.species)}</td><td class="num">${fmt(r.records)}</td></tr>`;
    $('#brTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Municipios, {w}: select a heading to sort', { w: span() }))}</caption>
      <thead><tr>${th('name', tr('Municipio'))}${th('checklists', tr('Checklists'), 1)}${th('species', tr('Species reported'), 1)}${th('records', tr('Records'), 1)}</tr></thead>
      <tbody>${row(tr('Puerto Rico'), P, 1)}${rows(D, S.sort).map(r => row(r.name, r)).join('')}</tbody></table>`;
    $('#brTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const k = b.dataset.k; S.sort = [k, S.sort[0] === k ? -S.sort[1] : (k === 'name' ? 1 : -1)]; table(); }; });
  }

  function listed() {
    const all = D.pr.checklists;
    $('#brListed').innerHTML = `<table class="pm-table hc-table"><caption>${esc_(tr('Listed birds of Puerto Rico in eBird, {w}: Puerto Rico as a whole', { w: span() }))}</caption>
      <thead><tr><th scope="col">${esc_(tr('Bird'))}</th><th scope="col">${esc_(tr('Status'))}</th><th scope="col" class="num">${esc_(tr('Checklists that report it'))}</th><th scope="col" class="num">${esc_(tr('Share of all checklists'))}</th></tr></thead>
      <tbody>${D.listed.map(r => `<tr><th scope="row">${esc_(NAMES[r.en] ? tr(r.en) : r.en)} <small><i>${esc_(r.sci)}</i></small></th><td>${esc_(tr(STATUS[r.status] || r.status))}${r.since ? ` <small>${esc_(tr('since {y}', { y: r.since.slice(-4) }))}</small>` : ''}</td><td class="num">${fmt(r.checklists)}</td><td class="num">${fmt(100 * r.checklists / all, 2)}%</td></tr>`).join('')}</tbody></table>`;
  }
})(typeof window !== 'undefined' ? window : globalThis);
