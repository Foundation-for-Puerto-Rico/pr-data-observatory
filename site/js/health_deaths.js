/* Section 4 of the Health conditions page (health-conditions.html; HANDOFF decision 114, step 2; docs/heart-stroke-deaths.md):
   deaths from heart disease and from stroke by municipio. Reads data/heart_stroke_series.json (heart_stroke.py: CDC's age-adjusted
   rates of adults aged 35 and over, 3-year averages, smoothed across neighbouring municipios) and data/municipios.geojson, after the
   page's first figures are drawn, and shows a map of the 78 municipios, a sentence and a table. It changes no figure. */
(function (root) {
  'use strict';
  const doc = root.document, $ = (s) => doc.querySelector(s);
  const loc = () => (root.I18N && root.I18N.lang === 'es' ? 'es-PR' : 'en-US');
  const fmt = (v) => v == null || !isFinite(v) ? '—' : Number(v).toLocaleString(loc(), { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const sgn = (v) => v == null || !isFinite(v) ? '—' : (v > 0 ? '+' : v < 0 ? '−' : '±') + fmt(Math.abs(v));
  const CAUSES = [['hd', 'Heart disease'], ['stroke', 'Stroke']], SEXES = [['', 'Everyone'], ['_m', 'Men'], ['_f', 'Women']];
  const WHO = { '': 'adults', _m: 'men', _f: 'women' }, OF = { hd: 'heart disease', stroke: 'stroke' };
  let D, GEO, PROJ, S = { cause: 'hd', sex: '', year: null, sort: ['v', -1] };

  /** Four cuts that split the values into five classes of about the same size, to one decimal (null and missing values are left out). */
  function quintiles(values) {
    const a = values.filter(v => v != null && isFinite(v)).sort((p, q) => p - q);
    if (!a.length) return [];
    const at = (p) => { const x = (a.length - 1) * p, i = Math.floor(x), f = x - i; return Math.round((a[i] + (i + 1 < a.length ? (a[i + 1] - a[i]) * f : 0)) * 10) / 10; };
    return [0.2, 0.4, 0.6, 0.8].map(at);
  }
  /** The class of a value, 0 (lowest) to 4: the number of cuts it reaches. -1 when there is no value. */
  const classOf = (v, cuts) => v == null || !isFinite(v) ? -1 : cuts.filter(c => v >= c).length;
  /** One variable of the file by cause and sex. */
  const pick = (d, cause, sex) => d.vars.find(v => v.key === cause + '_deaths' + sex);
  /** The cuts of a variable: over every window, so a color means the same rate in each of them. */
  const cutsOf = (v, n) => quintiles(Object.values(v.years).flatMap(a => a.slice(0, n)));
  /** The municipios of a window, in the order asked: [{ id, name, v, v0, change }]. `first` is the window the change is counted from. */
  function rows(d, v, year, first, sort) {
    const n = d.geo.ids.length - 1, now = v.years[year], then = v.years[first];
    const out = d.geo.ids.slice(0, n).map((id, i) => ({ id, name: d.geo.names[i], v: now[i], v0: then[i], change: now[i] == null || then[i] == null ? null : Math.round((now[i] - then[i]) * 10) / 10 }));
    const [k, dir] = sort;
    return out.sort((p, q) => (k === 'name' ? p.name.localeCompare(q.name, 'es') : ((p[k] ?? -Infinity) - (q[k] ?? -Infinity))) * dir || p.name.localeCompare(q.name, 'es'));
  }
  /** The outlines of a GeoJSON of municipios as SVG paths, 900 units wide: { W, H, paths: [{ id, d }] }. Also used by js/health_causes.js. */
  function projectGeo(geo) {
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    const rings = (g) => (g.type === 'Polygon' ? [g.coordinates] : g.coordinates);
    geo.features.forEach(f => rings(f.geometry).forEach(p => p.forEach(r => r.forEach(([x, y]) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }))));
    const k = Math.cos(18.2 * Math.PI / 180), W = 900, sc = W / ((x1 - x0) * k), H = Math.ceil((y1 - y0) * sc);
    const pt = ([x, y]) => [((x - x0) * k * sc).toFixed(1), ((y1 - y) * sc).toFixed(1)];
    const path = (g) => rings(g).map(p => p.map(r => { let last = '', s = ''; r.forEach(c => { const q = pt(c).join(','); if (q !== last) { s += (s ? 'L' : 'M') + q; last = q; } }); return s + 'Z'; }).join('')).join('');
    return { W, H, paths: geo.features.map(f => ({ id: f.properties.GEOID, d: path(f.geometry) })) };
  }
  /** A map that answers a tap: a line under the map says what the municipio's own title says (a title shows on a pointer, not on a finger), and the
      municipio is outlined. `box` is the element that holds the map's svg; the line is added to it. */
  function tapTip(box) {
    const tip = doc.createElement('p');
    tip.className = 'hd-tip'; tip.setAttribute('aria-live', 'polite'); tip.dataset.t = 'skip';
    box.appendChild(tip);
    box.onclick = (e) => {
      const p = e.target.closest && e.target.closest('path');
      if (!p || !box.contains(p)) return;
      box.querySelectorAll('path.sel').forEach(x => x.classList.remove('sel'));
      p.classList.add('sel'); p.parentNode.appendChild(p);   // drawn last, so its outline is not covered by its neighbours
      const t = p.querySelector('title');
      tip.textContent = t ? t.textContent : '';
    };
  }
  root.HealthDeaths = { quintiles, classOf, pick, cutsOf, rows, projectGeo, tapTip };
  if (!doc || !$('#hdMap')) return;

  const win = (y) => D.notes.windows[y].replace('-', '–');
  function start() {
    Promise.all([fetchJson('data/heart_stroke_series.json'), fetchJson('data/municipios.geojson')]).then(([d, g]) => {
      D = d; GEO = g; S.year = d.notes.latest; controls(); render();
    }, (e) => { $('#hdMap').innerHTML = `<p class="pm-p">${esc(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
  }
  if (doc.readyState === 'complete') start(); else root.addEventListener('load', start);

  function controls() {
    const opt = (k, sel, lab) => `<option value="${k}"${k === sel ? ' selected' : ''}>${esc(lab)}</option>`;
    $('#hdControls').innerHTML = `<label>${esc(T('Cause of death'))} <select id="hdCause">${CAUSES.map(([k, l]) => opt(k, S.cause, T(l))).join('')}</select></label>
      <label>${esc(T('Who'))} <select id="hdSex">${SEXES.map(([k, l]) => opt(k, S.sex, T(l))).join('')}</select></label>
      <label>${esc(T('Three years'))} <select id="hdYear">${D.years.map(y => opt(String(y), S.year, win(String(y)))).join('')}</select></label>`;
    $('#hdCause').onchange = (e) => { S.cause = e.target.value; render(); };
    $('#hdSex').onchange = (e) => { S.sex = e.target.value; render(); };
    $('#hdYear').onchange = (e) => { S.year = e.target.value; render(); };
  }

  function project() { PROJ = projectGeo(GEO); }

  function render() {
    if (!PROJ) project();
    const v = pick(D, S.cause, S.sex), n = D.geo.ids.length - 1, y = S.year, y0 = String(D.years[0]), cuts = cutsOf(v, n);
    const at = new Map(D.geo.ids.map((id, i) => [id, i])), now = v.years[y], pr = now[n], us = (D.notes.nation[v.key] || {})[y];
    const cause = T(OF[S.cause]), who = T(WHO[S.sex]);
    const title = T('Map of the 78 municipios shaded by deaths from {cause} per 100,000 {who} aged 35 and over, {w}', { cause, who, w: win(y) });
    $('#hdMap').innerHTML = `<svg viewBox="0 0 ${PROJ.W} ${PROJ.H}" width="100%" role="img" aria-label="${esc(title)}"><g>${PROJ.paths.map(p => {
      const i = at.get(p.id), x = i == null ? null : now[i], k = classOf(x, cuts);
      return `<path d="${p.d}" class="${k < 0 ? 'hd-na' : 'hd-c' + k}"><title>${esc(k < 0 ? T('{name}: no rate', { name: D.geo.names[i] || p.id }) : T('{name}: {v} per 100,000', { name: D.geo.names[i], v: fmt(x) }))}</title></path>`;
    }).join('')}</g></svg>`;
    tapTip($('#hdMap'));
    const lab = cuts.length ? [T('under {a}', { a: fmt(cuts[0]) }), ...cuts.slice(0, -1).map((c, i) => T('{a} to under {b}', { a: fmt(c), b: fmt(cuts[i + 1]) })), T('{a} or more', { a: fmt(cuts[3]) })] : [];
    $('#hdLegend').innerHTML = `<span>${esc(T('Deaths per 100,000 a year'))}:</span>` + lab.map((l, i) => `<span><i class="hd-c${i}"></i>${esc(l)}</span>`).join('');
    const R = rows(D, v, y, y0, ['v', -1]).filter(r => r.v != null), hi = R[0], lo = R[R.length - 1];
    $('#hdRead').textContent = T('In {w}, {v} of every 100,000 {who} aged 35 and over in Puerto Rico died of {cause} each year, with the effect of age taken out. In the United States, {u}. Among the municipios the rate goes from {lo} ({lon}) to {hi} ({hin}).',
      { w: win(y), v: fmt(pr), who, cause, u: fmt(us), lo: fmt(lo.v), lon: lo.name, hi: fmt(hi.v), hin: hi.name })
      + (y === y0 ? '' : ' ' + T('In {w0}, Puerto Rico\'s rate was {v0}.', { w0: win(y0), v0: fmt(v.years[y0][n]) }));
    $('#hdOpen').href = 'index.html#e=' + v.key + '.f';
    table(v, y, y0, pr, n);
  }

  function table(v, y, y0, pr, n) {
    const th = (k, l, num) => { const on = S.sort[0] === k; return `<th scope="col"${num ? ' class="num"' : ''}${on ? ` aria-sort="${S.sort[1] > 0 ? 'ascending' : 'descending'}"` : ''}><button type="button" class="pm-btn" data-k="${k}">${esc(l)}${on ? (S.sort[1] > 0 ? ' ▲' : ' ▼') : ''}</button></th>`; };
    const pr0 = v.years[y0][n], same = y === y0;
    const row = (name, a, b, c, cls) => `<tr${cls ? ' class="hd-pr"' : ''}><th scope="row">${esc(name)}</th><td class="num">${fmt(a)}</td>${same ? '' : `<td class="num">${fmt(b)}</td><td class="num">${sgn(c)}</td>`}</tr>`;
    $('#hdTable').innerHTML = `<table class="pm-table hc-table"><caption>${esc(T('Deaths per 100,000 a year, {w}: select a heading to sort', { w: win(y) }))}</caption>
      <thead><tr>${th('name', T('Municipio'))}${th('v', win(y), 1)}${same ? '' : th('v0', win(y0), 1) + th('change', T('Change'), 1)}</tr></thead>
      <tbody>${row(T('Puerto Rico (not smoothed)'), pr, pr0, pr == null || pr0 == null ? null : Math.round((pr - pr0) * 10) / 10, 1)}${rows(D, v, y, y0, S.sort).map(r => row(r.name, r.v, r.v0, r.change)).join('')}</tbody></table>`;
    $('#hdTable').querySelectorAll('button[data-k]').forEach(b => { b.onclick = () => { const k = b.dataset.k; S.sort = [k, S.sort[0] === k ? -S.sort[1] : (k === 'name' ? 1 : -1)]; table(v, y, y0, pr, n); }; });
  }
})(typeof window !== 'undefined' ? window : globalThis);
