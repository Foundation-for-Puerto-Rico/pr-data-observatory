/* PR Data Observatory core: the legends that only the map page draws.
     Stack.blocks(E, layers, evals, small)  the legend of the layer stack on the Economy tab's map: one block for one shaded layer, one for two shaded layers together (a bivariate map),
                                            and one for each layer of sized symbols; `small` is true on a phone (smaller symbols)
     Stack.box(title, rows, note, unit)     a titled box of color rows with a note (the shading menu of the Layers tab); unit(n) says what is counted in a row (municipalities unless told otherwise)
     Stack.mini(title, rows)                the same rows without the note (the legend on the map itself)
     Stack.bivCells(E, A, B, ea, eb)        two shaded layers together: each place's square of the 3 x 3 grid, [class of B, class of A], or null
     Stack.bivWords(E, A, B, r, c)          a square in words ("High in both"), for the legend and the hover card (core/popup.js)
   Two datasets together (decision 133, step 2): each dataset has an axis bar in its own colors, the one read upward in blue and the one read to the right in orange, ending
   in an arrowhead, and its name in a chip edged with that color; the low / middle / high marks recede, and pointing at a name, a mark or a color lights the parts that go
   with it (css/economy.css). "Swap" (data-ecbivswap, economy.js) puts the other dataset upward.
   Groups within a region (decision 133, step 3a): "Groups within" (data-ecwithin, economy.js) offers All of Puerto Rico (the default) and each region of whole
   municipios (data/geo/regions.json: the ERSV, the tourism regions); a region cuts the grid's groups from its municipios alone (E.within), and the others are
   drawn and counted as outside it, not as "No data".
   With two blocks or more, each block opens with the mark it explains (Color, Circles, Lines: decision 123, step 4), so a map of three or four layers reads as one legend. */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);   // the other core modules, in Node or in a page
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('stack', typeof window !== 'undefined' ? window : globalThis, function (root, dep) {
  'use strict';
  const { T, Tn, esc } = dep('text'), palettes = dep('palettes'), legend = dep('legend'), classify = dep('classify');
  const reliability = () => dep('reliability'), time = () => dep('time');   // read when a legend is drawn: on the map they load with the Economy tab (js/econ_shell.js), after this file
  const counts = legend.counts;

  /** Under the rows of a layer: what is flagged less reliable and why (hatched, or a dashed outline), and the note about withheld figures. `prefix` names the layer when two share a block. */
  function reliable(E, L, e, prefix = '', keep) {   // keep(i): count only these places (the grid's groups within a region)
    return reliability().notes(E, L, e, keep).map(n => n.swatch ? `<div class="row rel"><span class="sw ${n.swatch}"></span>${esc(prefix + n.label)}<small>${n.n}</small></div>` : `<div class="el-note">${esc(prefix + n.label)}</div>`).join('');
  }
  /** A line that says what an empty place means, for a dataset that says (a shortage area: "No area shortage designation") and has empty places; the single legend has its own. `prefix` names the layer when two share a block. */
  function empty(E, L, e, prefix = '') {
    const nv = E.V[L.key].noValue, n = nv ? e.a.slice(0, E.geo.pr).filter(x => x == null).length : 0;
    return n ? `<div class="row"><span class="sw" style="background:${palettes.NOVAL}"></span>${esc(prefix + T(nv))}<small>${n}</small></div>` : '';
  }
  /** A warning when every area with a value has the same one: the view tells no places apart (the population per 1,000 residents was 1,000 everywhere; review 2026-11-05). */
  function flat(E, e, prefix = '') {
    const v = e.a.slice(0, E.geo.pr).filter(x => x != null && isFinite(x));
    return v.length > 1 && v.every(x => x === v[0]) ? `<div class="el-note el-flat" role="note">${esc(prefix + T("Every area has the same value in this view, so the map shows no differences. Choose another view in the layer's Settings."))}</div>` : '';
  }
  function divLabels(E, L, b) {   // the five classes of a scale around a center, in words
    const sp = b.span, c = b.center, f = (x) => E.fmt(L, x, true);
    return [T('below {v}', { v: f(c - .5 * sp) }), T('{from} to {to}', { from: f(c - .5 * sp), to: f(c - .1 * sp) }), T('near {v}', { v: f(c) }), T('{from} to {to}', { from: f(c + .1 * sp), to: f(c + .5 * sp) }), T('above {v}', { v: f(c + .5 * sp) })];
  }
  // ── Two shaded layers together (a bivariate map; decision 123): a 3 x 3 grid of colors, read in words ──
  const lv = (i) => i === 0 ? T('low') : i === 1 ? T('middle') : T('high');
  const LV = (i) => i === 0 ? T('Low') : i === 1 ? T('Middle') : T('High');
  /** A dataset's name inside a sentence: without a closing remark in parentheses or a unit after a comma (", % of all people"), and with a small first letter unless it starts with an acronym (SNAP). */
  const inText = (s) => { const t = s.replace(/\s*\([^)]*\)\s*$/, '').replace(/,\s*(?:%|\$).*$/, ''); return /^\p{Lu}{2}/u.test(t) ? t : t.charAt(0).toLowerCase() + t.slice(1); };
  /** For each place (the island excluded) its square of the grid, [class of B, class of A] as palettes.BIVARIATE holds them, or null without both values. */
  function bivCells(E, A, B, ea, eb) {
    const ba = E.gridBreaks(A, ea.y), bb = E.gridBreaks(B, eb.y);
    return Array.from({ length: E.geo.pr }, (_, i) => { if (E.outside && E.outside(i)) return null; const c = classify.classOf(ba, ea.a[i], 3), r = classify.classOf(bb, eb.a[i], 3); return c < 0 || r < 0 ? null : [r, c]; });
  }
  /** Short names for the corners of the grid, where a dataset's whole name would make a label of a hundred letters (review of the two-dataset views,
      2026-12-06); any other dataset is named by inText(). */
  const SHORT = () => ({ heat_lst_med: T('morning surface heat'), night_lst_med: T('night surface heat'), poverty_pct: T('poverty'), bachelors_pct: T("bachelor's degrees"), acs_no_hs_pct: T('no high school diploma'), median_gross_rent: T('rent'), median_renter_income: T('renter income') });
  const bivName = (E, L) => SHORT()[L.key] || inText(T(E.V[L.key].label));
  /** A square in words: "High in both", "High in people under 18, low in people 65 and older" (r: the class of B, read upward; c: the class of A, read to the right). */
  function bivWords(E, A, B, r, c) {
    if (r === c) return r === 0 ? T('Low in both') : r === 1 ? T('Middle in both') : T('High in both');
    return T('{lb} in {b}, {la} in {a}', { lb: LV(r), b: bivName(E, B), la: lv(c), a: bivName(E, A) });
  }
  /** The same words with each dataset's name marked in its axis color, for the legend's key and the chosen color (decision 133, step 2): HTML, escaped here. */
  function bivWordsHtml(E, A, B, r, c) {
    if (r === c) return esc(bivWords(E, A, B, r, c));
    return T('{lb} in {b}, {la} in {a}', { lb: esc(LV(r)), b: `<span class="biv-wb">${esc(bivName(E, B))}</span>`, la: esc(lv(c)), a: `<span class="biv-wa">${esc(bivName(E, A))}</span>` });
  }
  /** An axis bar: the three colors of one dataset alone (the grid's first column or bottom row), from low to high, toward its arrowhead. */
  const axisBar = (cls, cols, dir) => `<i class="biv-bar ${cls}" aria-hidden="true" style="background:linear-gradient(to ${dir},${cols[0]} 0 33.34%,${cols[1]} 0 66.67%,${cols[2]} 0)"></i>`;
  const ink = (hex) => { const v = parseInt(hex.slice(1), 16); return .299 * (v >> 16) + .587 * (v >> 8 & 255) + .114 * (v & 255) > 150 ? '#1d2433' : '#fff'; };   // the count on a square: dark on the pale ones, white on the dark ones
  /** Why the three groups of a layer need not hold a third of the places each, in words; '' when they should. The grid always cuts thirds (E.gridBreaks), of the year shown unless "Same classes in every year" was chosen. */
  function bivWhy(L) {
    return L.fixed ? T('The limits come from all years together ("Same classes in every year"), so in the year shown the groups can hold different numbers of municipalities.') : '';
  }
  /** A dataset whose lowest value fills a third of the places or more (most at 0) puts all of them in its low group, which then holds more than a third: said with their number. */
  function bivTies(E, L, b, e, name) {
    if (b.div || !classify.single(b, 0)) return '';
    const n = e.a.slice(0, E.geo.pr).filter((x, i) => x != null && x <= b.edges[0] && !(E.outside && E.outside(i))).length;
    if (E.units) return T('{name}: {count} have the lowest value, {v}, so its low group holds all of them.', { name, count: E.units.count(n), v: E.fmt(L, b.edges[0], true) });   // areas of the map by region or district (mapby.js)
    return T('{name}: {n} municipalities have the lowest value, {v}, so its low group holds all of them.', { name, n, v: E.fmt(L, b.edges[0], true) });
  }
  /** `sel` is the square chosen in the legend ("r,c"): its municipalities are named under the grid and lit on the map (economy.js). `region`: { list: [{ id, kind,
      name, n }] }, the regions of whole municipios the groups can be cut within (the one in use is E.within); null while they load. */
  function bivariate(E, A, B, ea, eb, sel, region) {
    const ba = E.gridBreaks(A, ea.y), bb = E.gridBreaks(B, eb.y), f = (L, x) => E.fmt(L, x, true), BIV = palettes.BIVARIATE;
    const cut = (b, L, i) => i === 0 ? (classify.single(b, 0) ? f(L, b.edges[0]) : T('up to {v}', { v: f(L, b.edges[1]) })) : i === 2 ? T('above {v}', { v: f(L, b.edges[2]) }) : T('{from} to {to}', { from: f(L, b.edges[1]), to: f(L, b.edges[2]) });
    const nameA = T(E.V[A.key].label), nameB = T(E.V[B.key].label), cells = bivCells(E, A, B, ea, eb);
    const n = [0, 1, 2].map(r => [0, 1, 2].map(c => cells.filter(x => x && x[0] === r && x[1] === c).length));
    const chA = E.chip(A, ea), chB = E.chip(B, eb), one = chA === chB;
    const tick = (b, L, i, cls) => `<span class="${cls}" data-${cls === 'biv-ty' ? 'r' : 'c'}="${i}" title="${esc(cut(b, L, i))}">${esc(lv(i))}${i === 1 ? '' : `<br>${esc(cut(b, L, i))}`}</span>`;
    const cell = (r, c) => { const lab = `${bivWords(E, A, B, r, c)}: ${placesLabel(n[r][c], E)}`, on = sel === `${r},${c}`; return `<button type="button" class="biv-c${on ? ' on' : ''}" data-ecbiv="${r},${c}" aria-pressed="${on}" style="background:${BIV[r][c]};color:${ink(BIV[r][c])}" title="${esc(lab)}" aria-label="${esc(lab)}">${n[r][c]}</button>`; };
    // a dataset's name in a chip edged with its axis color, a square of that color, and its unit under it when the two differ
    const name = (L, e, ch, cls, hue) => `<div class="biv-n ${cls}"><span class="biv-chip"><span class="sw" style="background:${hue}"></span>${esc(E.title(L, e.y))}</span>${one || !ch ? '' : `<small>${esc(ch)}</small>`}</div>`;
    const barB = axisBar('biv-bb', [BIV[0][0], BIV[1][0], BIV[2][0]], 'top'), barA = axisBar('biv-ba', BIV[0], 'right');
    const grid = `${barB}${[2, 1, 0].map(r => tick(bb, B, r, 'biv-ty') + [0, 1, 2].map(c => cell(r, c)).join('')).join('')}<span></span><span></span>${barA}<span></span><span></span>${[0, 1, 2].map(c => tick(ba, A, c, 'biv-tx')).join('')}${name(A, ea, chA, 'biv-na', BIV[0][2])}`;
    const corners = [[2, 0], [0, 2], [2, 2], [0, 0]].map(([r, c]) => `<div class="row"><span class="sw" style="background:${BIV[r][c]}"></span><span>${bivWordsHtml(E, A, B, r, c)}</span></div>`).join('');
    const why = [...new Set([bivWhy(A), bivWhy(B)].filter(Boolean))], ties = [bivTies(E, A, ba, ea, nameA), bivTies(E, B, bb, eb, nameB)].filter(Boolean);
    const inside = E.within ? E.within.idx.size : 0, nOut = E.within ? E.geo.pr - inside : 0, inRegion = E.within ? (i) => !E.outside(i) : undefined;
    const cutFrom = E.within ? T('Each dataset is split into three groups (low, middle, high) within {name}: about {k} of its {n} municipalities in each.', { name: E.within.name, k: Math.round(inside / 3), n: inside })
      : E.units ? T('Each dataset is split into three groups (low, middle, high) with about the same number of {places}.', { places: E.units.word })
      : T('Each dataset is split into three groups (low, middle, high) with about the same number of municipalities.');
    const note = `<div class="el-note biv-note">${esc(why.length ? why.join(' ') : cutFrom)} ${ties.length ? esc(ties.join(' ')) + ' ' : ''}${esc(E.units ? T('The numbers count {places} of each color. Select a color to see them on the map.', { places: E.units.the }) : T('The numbers count the municipalities of each color. Select a color to see them on the map.'))}</div>`;
    // where the groups are cut from: all of Puerto Rico (the default) or a region; a region of 9 to 15 municipios holds 3 to 5 in each group
    const on = E.within ? E.within.id : '', grp = (k, label) => { const rs = region.list.filter(r => r.kind === k); return rs.length ? `<optgroup label="${esc(T(label))}">${rs.map(r => `<option value="${esc(r.id)}"${r.id === on ? ' selected' : ''}>${esc(r.name)} (${r.n})</option>`).join('')}</optgroup>` : ''; };
    const scope = region && region.list.length ? `<label class="biv-scope">${esc(T('Groups within'))} <select data-ecwithin${on ? ' class="on"' : ''}><option value="">${esc(T('All of Puerto Rico'))}</option>${grp('planning', 'FPR planning regions')}${grp('tourism', 'Tourism regions')}</select></label>` : '';
    const outRow = nOut ? `<div class="row"><span class="sw" style="background:${E.OUTSIDE}"></span>${esc(T('Outside {name}: no group', { name: E.within.name }))}<small>${nOut}</small></div>` : '';
    const m = /^([0-2]),([0-2])$/.exec(sel || ''), r0 = m && +m[1], c0 = m && +m[2];
    const names = m ? cells.map((x, i) => x && x[0] === r0 && x[1] === c0 ? E.geo.names[i] : null).filter(Boolean) : [];
    const picked = m ? `<div class="biv-sel" role="status"><span class="sw" style="background:${BIV[r0][c0]}"></span><div><b>${bivWordsHtml(E, A, B, r0, c0)}</b>: ${esc(placesLabel(names.length, E))}${names.length ? ` · ${esc(names.join(', '))}` : ''} <button type="button" class="linklike" data-ecbiv="">${esc(T('Show all'))}</button></div></div>` : '';
    const nod = cells.filter((x, i) => !x && !(E.outside && E.outside(i)) && !(E.V[A.key].noValue && ea.a[i] == null) && !(E.V[B.key].noValue && eb.a[i] == null)).length;
    const swap = `<button type="button" class="linklike biv-swap" data-ecbivswap title="${esc(T('Swap: {b} across, {a} up', { a: nameA, b: nameB }))}" aria-label="${esc(T('Swap: {b} across, {a} up', { a: nameA, b: nameB }))}"><span aria-hidden="true">⇄</span> ${esc(T('Swap'))}</button>`;
    return `<div class="el-block biv-block"><div class="el-t">${esc(T('Two datasets together'))}${one && chA ? ` <small>${esc(chA)}</small>` : ''}${swap}</div>${scope}${name(B, eb, chB, 'biv-nb', BIV[2][0])}<div class="biv" role="group" aria-label="${esc(T('Bivariate legend: {a} increases to the right, {b} increases upward', { a: nameA, b: nameB }))}">${grid}</div>${picked}<div class="biv-keys">${corners}</div>${note}${outRow}${nod ? `<div class="row"><span class="sw" style="background:${palettes.NOVAL}"></span>${esc(T('No data'))}<small>${nod}</small></div>` : ''}${flat(E, ea, nameA + ': ')}${flat(E, eb, nameB + ': ')}${empty(E, A, ea, nameA + ': ')}${empty(E, B, eb, nameB + ': ')}${reliable(E, A, ea, nameA + ': ', inRegion)}${reliable(E, B, eb, nameB + ': ', inRegion)}</div>`;
  }
  function single(E, L, e) {
    const b = E.breaks(L, e.y), cols = b.div ? palettes.diverging(L.ramp) : E.ramp(L), vals = e.a.slice(0, E.geo.pr), n = counts(b, vals);
    const labels = b.div ? divLabels(E, L, b) : cols.map((_, i) => classify.single(b, i) ? E.fmt(L, b.edges[i], true) : T('{from} to {to}', { from: E.fmt(L, b.edges[i], true), to: E.fmt(L, b.edges[i + 1], true) }));   // a class of one value (the zeros of a count, the barrios outside every non-attainment area) is named, not "0 to 0"
    const rows = cols.map((col, i) => [col, labels[i], n[i]]);
    const nod = vals.filter(x => x == null).length;
    return `<div class="el-block"><div class="el-t">${esc(E.title(L, e.y))} <small>${esc(E.chip(L, e))}</small></div>${flat(E, e)}${rows.filter((r, i) => (r[2] || !b.div) && !classify.hidden(b, i)).map(r => `<div class="row"><span class="sw" style="background:${r[0]}"></span>${esc(r[1])}<small>${r[2]}</small></div>`).join('')}${nod ? `<div class="row"><span class="sw" style="background:${palettes.NOVAL}"></span>${esc(T(E.V[L.key].noValue || 'No data'))}<small>${nod}</small></div>` : ''}${reliable(E, L, e)}</div>`;
  }
  function symbols(E, L, e, small, ring) {   // ring: drawn as hollow rings, over a shaded layer (economy.js)
    const s = E.symbols(L, e, small), neg = s.sign;
    const circ = [1, .5, .1].map(f => { const r = Math.max(2.5, s.rmax * Math.sqrt(f)); const c = neg ? '#8FCAE8' : L.color; return `<span class="sz"><i style="width:${r * 2}px;height:${r * 2}px;${ring ? `box-sizing:border-box;opacity:1;background:none;border:2px solid ${c};box-shadow:0 0 0 1.5px #fff` : `background:${c}`}"></i><small>${esc(E.fmt(L, s.mx * f, true))}</small></span>`; }).join('');
    return `<div class="el-block"><div class="el-t">${esc(E.title(L, e.y))} <small>${esc(E.chip(L, e))}</small></div><div class="el-sizes" aria-label="${esc(T('Symbol sizes: area proportional to the value'))}">${circ}</div>${empty(E, L, e)}${neg ? `<div class="row"><span class="sw" style="background:#205D7B;border-radius:50%"></span>${esc(T('increase'))}<span class="sw" style="background:#B82415;border-radius:50%;margin-left:10px"></span>${esc(T('decrease'))}</div>` : ''}${reliable(E, L, e)}</div>`;
  }
  // the mark a block explains, said first when the legend has two blocks or more
  const MARK = { fill: 'Color', symbol: 'Circles', ring: 'Circles, hollow', line: 'Lines' };
  const marked = (html, mark) => html.replace(/^<div class="el-block[^"]*">/, (m) => `${m}<div class="el-ch">${esc(T(MARK[mark]))}</div>`);
  /** A block for a line layer shown with the stack (the workers on the roads, the traffic counts): its title, the rows of its classes as `{ color, width, label }`, and a note. */
  function lines(title, rows, note) {
    return `<div class="el-block"><div class="el-t">${esc(title)}</div>${rows.map(r => `<div class="row"><i class="el-line" style="border-top:${r.width}px solid ${r.color}"></i>${esc(r.label)}</div>`).join('')}${note ? `<div class="el-note">${esc(note)}</div>` : ''}</div>`;
  }
  /** The blocks of the legend for the visible layers that have values: shaded layers first (one, or two as a bivariate map), then symbols, then the line layers of
      `o.lines` (blocks made by lines()). `o.biv` is the square chosen in a two-layer legend ("r,c"); `o.region` the region it can cut its groups from (bivariate()); `o.fill` a shading block made elsewhere, in place of the municipios' (the map by region or district). */
  function blocks(E, layers, evals, small, o = {}) {
    const vis = layers.filter(l => l.visible && evals[l.id] && evals[l.id].a), fills = vis.filter(l => l.mode === 'fill'), parts = [], marks = [];
    if (o.fill) { parts.push(o.fill); marks.push('fill'); }   // the shading drawn on other areas (econ_mapby.js) brings its own block
    else if (fills.length >= 2) { parts.push(bivariate(E, fills[0], fills[1], evals[fills[0].id], evals[fills[1].id], o.biv, o.region)); marks.push('fill'); }
    else if (fills.length === 1) { parts.push(single(E, fills[0], evals[fills[0].id])); marks.push('fill'); }
    vis.filter(l => l.mode === 'symbol').forEach(L => { parts.push(symbols(E, L, evals[L.id], small, fills.length > 0)); marks.push(fills.length ? 'ring' : 'symbol'); });
    (o.lines || []).forEach(h => { parts.push(h); marks.push('line'); });
    if (parts.length >= 2) parts.forEach((h, i) => { parts[i] = marked(h, marks[i]); });
    // layers that cover different periods (a 2020–2024 survey window beside a 2025 count) are read together with care: one year control does not make them one moment (review 2026-11-05)
    const per = [...new Set(vis.map(L => evals[L.id].y == null ? '' : E.period(E.V[L.key], evals[L.id].y)).filter(Boolean))];   // with the kind of year
    const years = new Set(vis.map(L => time().label(E.V[L.key], evals[L.id].y)).filter(Boolean));   // without it: no year matches periods of different kinds
    // "Match periods": the latest year that every moving layer has, offered while some layer shows another year
    const mov = vis.filter(L => !time().isFixed(E.V[L.key])), com = mov.length > 1 ? mov.map(L => E.V[L.key].ys).reduce((a, ys) => a.filter(y => ys.includes(y))) : [], cy = com.length ? Math.max(...com) : null;
    const btn = years.size > 1 && cy != null && mov.some(L => evals[L.id].y !== cy) ? ` <button type="button" class="linklike" data-ecyear="${cy}">${esc(T('Match periods: {year}', { year: cy }))}</button>` : '';
    if (per.length > 1 && parts.length) parts[parts.length - 1] += `<div class="el-note el-period" role="note">${esc(T('The layers cover different periods ({periods}): compare them with care.', { periods: per.join(', ') }))}${btn}</div>`;
    // layers that count different things (jobs where the work is done, residents where they live) are not parts of one whole (data standards, rule 12; E.counts)
    const what = E.counts ? [...new Map(vis.map(L => E.counts(L.key)).filter(Boolean).map(c => [c.id, c.name])).values()] : [];
    if (what.length > 1 && parts.length) parts[parts.length - 1] += `<div class="el-note el-counted" role="note">${esc(T('The layers count different things ({things}): compare them with care.', { things: what.join(', ') }))}</div>`;
    return parts;
  }

  /** "{n} municipalities", or the areas of an engine of the map by region or district (E.units: mapby.js) */
  const placesLabel = (n, E) => E && E.units ? E.units.count(n) : Tn(n, '{n} municipality', '{n} municipalities', { n });
  function box(title, rows, note, unit = placesLabel) {
    return `<div class="legend-box" role="group" aria-label="${esc(T('{label} legend', { label: title }))}"><div class="legend-title">${esc(title)}</div>${rows.map(r => `<div class="row"><span class="sw" style="background:${r.color}"></span>${esc(r.label)}${r.n != null ? ` <small>${esc(unit(r.n))}</small>` : ''}</div>`).join('')}<div class="note">${note}</div></div>`;
  }
  function mini(title, rows) {   // the legend drawn on the map itself: colors and words only
    return `<div class="legend-title">${esc(title)}</div>${rows.map(r => `<div class="row"><span class="sw" style="background:${r.color}"></span>${esc(r.label)}</div>`).join('')}`;
  }
  return { divLabels, blocks, lines, box, mini, placesLabel, bivCells, bivWords };
});
