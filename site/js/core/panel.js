/* PR Data Observatory core: the panel of a layer stack. The card of one layer (show, hide, move, remove, settings) and the list of datasets that can be added. Both return markup;
   the page owns the buttons' behavior (the attributes data-act, data-f, data-add and data-key say what each one does). docs/engine.md, "Legend and popup". */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);   // the other core modules, in Node or in a page
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('panel', typeof window !== 'undefined' ? window : globalThis, function (root, dep) {
  'use strict';
  const { T, esc } = dep('text'), palettes = dep('palettes'), norm = dep('normalize'), classify = dep('classify');
  const plain = (s) => (s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();

  /** The field for a layer's own class limits: four numbers in rising order. */
  function limits(L) {
    const ok = !!classify.parseBreaks(L.breaks, 5);
    return `<label class="wide">${esc(T('Class limits'))}<input type="text" data-f="breaks" value="${esc(L.breaks || '')}" inputmode="text" placeholder="10, 20, 30, 40" aria-describedby="brk${L.id}"${ok ? '' : ' aria-invalid="true"'}></label><div class="note wide" id="brk${L.id}">${esc(ok ? T('Four limits between five classes; a value on a limit goes in the lower class. A scale around a center (index, difference, change) keeps its own cut-offs, and two shaded layers together use three classes each.') : T('Type four numbers in rising order, for example 10, 20, 30, 40. Until then the classes are quantiles.'))}</div>`;
  }

  /** The card of layer L, which is number k of n in the stack; `ev` is its evaluation. `on(key, mode)` says whether L's dataset is on the map as shading ('fill') or
      symbols ('symbol'), as in the dataset list: the card's Shaded and Symbol switches show it. */
  // full: the stack shades two datasets or more (on the map, the first two are cut in thirds together); o.mapBy: the larger area the whole map is shaded by (areaMenu); o.capped: it shades E.MAX_FILLS, the most side by side
  // shows (no fifth); o.aside: this layer is shaded but not on the map, which shades the first two: side by side shows it (decision 132, step 4)
  /** Settings > Area of a shaded layer: the municipios, the barrios when its dataset has them (econ_level.js), or one of the larger areas the whole map can be
      shaded by (decision 133, step 3b: econ_mapby.js). `mapBy` is the map's choice of larger area ('' for none). */
  function areaMenu(L, mapBy) {
    const cur = mapBy || L.level || '', opt = (v, label) => `<option value="${v}"${cur === v ? ' selected' : ''}>${esc(label)}</option>`;
    return `<label>${esc(T('Area'))}<select data-f="level">${opt('', T('Municipalities'))}${L.levels ? opt('barrio', T('Barrios')) : ''}<optgroup label="${esc(T('Larger areas, for the whole map'))}">${opt('tourism', T('Tourism regions (7)'))}${opt('senate', T('Senatorial districts (8)'))}${opt('house', T('Representative districts (40)'))}</optgroup></select></label>`;
  }
  function layerCard(E, L, k, n, ev, on = (key, m) => L.mode === m, full = false, o = {}) {
    const v = E.V[L.key], e = ev || {}, opts = norm.options(v);
    const names = { blue: T('Blue'), green: T('Green'), gold: T('Gold'), red: T('Red'), gray: T('Gray'), teal: T('Teal'), purple: T('Purple'), sunset: T('Sunset: yellow to purple'), pinkteal: T('Pink to turquoise'), yelblue: T('Yellow to blue'), greenred: T('Green to red: low in green, high in red'), redgreen: T('Red to green: low in red, high in green') }, colours = { '#B82415': T('Red'), '#205D7B': T('Blue'), '#B56D00': T('Gold'), '#8B6BBE': T('Purple'), '#2A2E2E': T('Charcoal') };
    return `<div class="ec-layer ${L.visible ? '' : 'off'}" data-id="${L.id}"><div class="ec-lh"><label class="ec-vis" title="${esc(T('Show'))}"><input type="checkbox" data-act="vis"${L.visible ? ' checked' : ''} aria-label="${esc(T('Show {name}', { name: T(v.label) }))}"></label>
      <div class="ec-lt" title="${esc(`${L.mode === 'fill' ? T('Shaded') : T('Symbols')} · ${E.title(L, e.y).replace(T(v.label), '').replace(/^ · /, '') || T('as published')} · ${E.chip(L, e)}`)}"><b>${esc(T(v.label))}</b></div>
      <button type="button" class="icon-btn small" data-act="up" aria-label="${esc(T('Move up'))}" title="${esc(T('Move up'))}" ${k === 0 ? 'disabled' : ''}><span class="ms-icon" aria-hidden="true">arrow_upward</span></button><button type="button" class="icon-btn small" data-act="down" aria-label="${esc(T('Move down'))}" title="${esc(T('Move down'))}" ${k === n - 1 ? 'disabled' : ''}><span class="ms-icon" aria-hidden="true">arrow_downward</span></button>
      <button type="button" class="icon-btn small" data-act="info" aria-label="${esc(T('Sources and definition of {name}', { name: T(v.label) }))}" title="${esc(T('Sources and definition'))}"><span class="ms-icon" aria-hidden="true">info</span></button><button type="button" class="icon-btn small" data-act="del" aria-label="${esc(T('Remove {name}', { name: T(v.label) }))}" title="${esc(T('Remove'))}"><span class="ms-icon" aria-hidden="true">close</span></button></div>
      <div class="ec-modes" role="group" aria-label="${esc(T('{name} on the map', { name: T(v.label) }))}">${[['fill', T('Shaded'), on(L.key, 'fill') ? T('Turn the shading off') : o.capped ? T('Four datasets are shaded already, the most side by side can show. Remove one first, or show this one as symbols.') : T('Shade the map by this dataset')], ['symbol', T('Symbol'), on(L.key, 'symbol') ? T('Turn the symbols off') : T('Show as sized symbols')]].map(([m, label, tip]) => `<button type="button" class="ec-mode ${m}" data-act="mode" data-mode="${m}" aria-pressed="${on(L.key, m)}" title="${esc(tip)}">${esc(label)}</button>`).join('')}</div>
      ${o.aside ? `<div class="note ec-aside">${esc(T('Shaded, but not on this map: a map shades two datasets together.'))} <button type="button" class="linklike" data-ecside>${esc(T('See it side by side'))}</button></div>` : ''}
      <details class="ec-set"><summary>${esc(T('Settings'))}</summary><div class="ec-grid">
        ${L.mode === 'fill' ? areaMenu(L, o.mapBy || '') : ''}
        <label>${esc(T('Show as'))}<select data-f="norm">${opts.map(o => `<option value="${o[0]}"${o[0] === L.norm ? ' selected' : ''}>${esc(T(o[1]))}</option>`).join('')}</select></label>
        ${L.mode === 'fill' ? `<label>${esc(T('Classes'))}<select data-f="classes"><option value="quantile"${L.classes === 'quantile' ? ' selected' : ''}>${esc(T('Quantiles (equal counts)'))}</option><option value="equal"${L.classes === 'equal' ? ' selected' : ''}>${esc(T('Equal intervals'))}</option><option value="jenks"${L.classes === 'jenks' ? ' selected' : ''}>${esc(T('Natural breaks'))}</option><option value="manual"${L.classes === 'manual' ? ' selected' : ''}>${esc(T('My own limits'))}</option></select></label>${full && !o.aside ? `<div class="note wide">${esc(T('Shaded with another dataset, it is cut in thirds; these classes apply when it is shaded alone.'))}</div>` : ''}<label>${esc(T('Colors'))}<select data-f="ramp">${(palettes.RAMP_MENU || palettes.RAMP_ORDER).map(r => `<option value="${r}"${L.ramp === r ? ' selected' : ''}>${esc(names[r])}</option>`).join('')}</select></label>${L.classes === 'manual' ? limits(L) : ''}` : `<label>${esc(T('Color'))}<select data-f="color">${palettes.SYMBOLS.map(c => `<option value="${c}"${L.color === c ? ' selected' : ''}>${esc(colours[c])}</option>`).join('')}</select></label>`}
        <label>${esc(T('Opacity'))}<input type="range" data-f="opacity" min="0.2" max="1" step="0.05" value="${L.opacity}"></label>
        ${v.static ? '' : `<label class="chk"><input type="checkbox" data-f="fixed" ${L.fixed ? 'checked' : ''}> ${esc(T('Same classes in every year'))}</label>`}
        ${v.unit === '$' && E.cpiRef ? `<label class="chk"><input type="checkbox" data-f="real" ${L.real ? 'checked' : ''}> ${esc(T('Inflation-adjusted ({year} dollars)', { year: E.cpiRef }))}</label>` : ''}
      </div></details></div>`;
  }

  /** The datasets that match the search text `q`, grouped, as <details> blocks; the groups in `order` come first. `on(key, mode)` says whether
      that dataset is on the map as shading ('fill') or symbols ('symbol'): each is a checkbox, so a dataset can be shaded, symbols, both or neither. Returns { html, n }.
      `o` is for a page that lists the same datasets for another use (the comparison of municipalities, js/compare.js): the main map passes none of it.
        o.filter(v)    false leaves a dataset out (one this page cannot use);
        o.actions(v)   the controls of one dataset, in place of the Shade and Symbols checkboxes; o.extra(v) is markup after its line;
        o.state(v)     a class for its line (what the page has done with it);
        o.open         the groups that are open (a Set of group names), in place of `openGroup`;
        o.empty        the text when nothing matches. */
  function actions(v, on) {
    return `<label class="ec-pick fill" title="${esc(T('Shade the map by this dataset'))}"><input type="checkbox" data-add="fill"${on(v.key, 'fill') ? ' checked' : ''} aria-label="${esc(T('Shade the map by {name}', { name: T(v.label) }))}">${esc(T('Shade'))}</label><label class="ec-pick sym" title="${esc(T('Show as sized symbols'))}"><input type="checkbox" data-add="symbol"${on(v.key, 'symbol') ? ' checked' : ''} aria-label="${esc(T('Show {name} as symbols', { name: T(v.label) }))}">${esc(T('Symbols'))}</label><button type="button" class="icon-btn small" data-act="info" aria-label="${esc(T('Sources and definition of {name}', { name: T(v.label) }))}" title="${esc(T('Sources and definition'))}"><span class="ms-icon" aria-hidden="true">info</span></button>`;
  }
  function browse(E, q, order, openGroup, on = () => false, o = {}) {
    const query = plain(q), groups = {}, isOpen = (g) => !!query || (o.open ? o.open.has(g) : g === openGroup);
    E.list().forEach(v => { if (o.filter && !o.filter(v)) return; if (query && !plain(`${T(v.label)} ${T(v.group)} ${v.ref} ${v.definition}`).includes(query)) return; (groups[v.group] = groups[v.group] || []).push(v); });
    let n = 0;
    const html = [...order.filter(g => groups[g]), ...Object.keys(groups).filter(g => !order.includes(g))].map(g => `<details class="ec-grp" data-group="${esc(g)}" ${isOpen(g) ? 'open' : ''}><summary>${esc(T(g))} <small>${groups[g].length}</small></summary>${groups[g].map(v => { n++; const yrs = v.static ? T('snapshot {year}', { year: v.ys[0] }) : v.ys.length > 1 ? `${v.ys[0]}–${v.ys[v.ys.length - 1]}` : `${v.ys[0]}`, st = o.state ? o.state(v) : ''; return `<div class="ec-ds${st ? ' ' + esc(st) : ''}" data-key="${esc(v.key)}"><div class="ec-dn"><span>${esc(T(v.label))}</span><small>${esc(yrs)}${v.moe ? ' · ' + esc(T('± margins')) : ''}</small></div><div class="ec-da">${o.actions ? o.actions(v) : actions(v, on)}</div></div>${o.extra ? o.extra(v) : ''}`; }).join('')}</details>`).join('') || `<div class="empty">${esc(o.empty || T('No dataset matches.'))}</div>`;
    return { html, n };
  }

  return { layerCard, browse };
});
