/* Crops by agricultural region, a page of the Knowledge Area (crops-by-region.html; docs/agriculture.md).
   Reads data/ag_regions.json (ag_regions.py: the Census of Agriculture of 2018 and 2022, Puerto Rico and its eight agricultural regions) once the page is ready, and draws
     1 the change in cuerdas of each crop from 2018 to 2022, for Puerto Rico,
     2 for the municipio chosen, the items with the most cuerdas in its region (never a figure of the municipio),
     3 for each crop, when its table is opened, the eight regions in both censuses, by the measure chosen.
   The tables are in the page (make_page.py). A withheld or not available figure has no bar, and the line under the chart names it: it is never a zero. */
(function (root) {
  'use strict';
  const doc = root.document;
  const tr = (s, p) => (root.T ? root.T(s, p) : String(s).replace(/\{(\w+)\}/g, (_, k) => (p && k in p ? p[k] : '{' + k + '}')));
  const finite = (v) => v != null && isFinite(v);

  /** The value and the flag (D withheld, NA not available, Z under half a unit) of one figure; i is 0 for Puerto Rico, 1 to 8 for a region. */
  function figure(d, key, measure, year, i) {
    const by = (d.values[key] || {})[measure], row = by && by[String(year)];
    if (!row) return { v: null, flag: null, none: true };   // the census of that year does not have the item
    const f = (((d.flags || {})[key] || {})[measure] || {})[String(year)] || {};
    return { v: finite(row[i]) ? row[i] : null, flag: f[d.ids[i]] || null, none: false };
  }
  /** The change of a measure from the older census to the newer one, for Puerto Rico: the crops with both figures, from the largest rise to the largest fall. */
  function changes(d, measure) {
    const a = Math.min(...d.years), b = Math.max(...d.years);
    return d.crops.filter(c => c.group === 'crops').map(c => ({ key: c.key, name: c.name, from: figure(d, c.key, measure, a, 0).v, to: figure(d, c.key, measure, b, 0).v }))
      .filter(r => finite(r.from) && finite(r.to)).map(r => Object.assign(r, { change: r.to - r.from })).sort((p, q) => q.change - p.change || p.name.localeCompare(q.name));
  }
  /** The third measure of an item: its harvest, or its sales when the census gives no harvest, or null when it gives neither. */
  const measureOf = (crop, choice) => (choice !== 'third' ? choice : crop.measures.find(m => m === 'quantity' || m === 'sales') || null);
  /** The regions with no bar, by census and reason: [{ year, flag, regions: [numbers] }]; flag is D, NA or 'none' (not in that census). */
  function missing(d, key, measure) {
    const out = [];
    [...d.years].sort((p, q) => p - q).forEach(year => {
      const by = {};
      for (let i = 1; i < d.ids.length; i++) { const f = figure(d, key, measure, year, i); if (!finite(f.v)) (by[f.none ? 'none' : f.flag || 'NA'] = by[f.none ? 'none' : f.flag || 'NA'] || []).push(i); }
      Object.keys(by).forEach(flag => out.push({ year, flag, regions: by[flag] }));
    });
    return out;
  }
  /** The items of region i with the most cuerdas in the newer census, the totals of census tables left out: { top: [{ key, name, from, to }], withheld: [names] }. */
  function regionTop(d, i, n) {
    const a = Math.min(...d.years), b = Math.max(...d.years), all = d.crops.filter(c => !c.total).map(c => ({ key: c.key, name: c.name, from: figure(d, c.key, 'cuerdas', a, i).v, to: figure(d, c.key, 'cuerdas', b, i) }));
    return { top: all.filter(r => r.to.v > 0).map(r => Object.assign(r, { to: r.to.v })).sort((p, q) => q.to - p.to || p.name.localeCompare(q.name)).slice(0, n), withheld: all.filter(r => r.to.flag === 'D').map(r => r.name) };
  }
  root.CropsPage = { figure, changes, measureOf, missing, regionTop };
  if (!doc || !doc.querySelector('#crChange')) return;

  const $ = (s) => doc.querySelector(s), esc_ = (s) => root.Core.text.escape(s), num = (v) => root.Core.text.num(v, 0);
  const signed = (v) => (v > 0 ? '+' : v < 0 ? '−' : '') + num(Math.abs(v));
  const UNIT = { cwt: 'hundredweight', tons: 'tons', thousands: 'thousands of fruit', hundreds: 'hundreds of fruit', pounds: 'pounds' };
  const TITLE = { farms: '{crop}: farms by region, {a} and {b}', cuerdas: '{crop}: cuerdas by region, {a} and {b}', quantity: '{crop}: harvest by region, in {unit}, {a} and {b}', sales: '{crop}: sales by region, in dollars, {a} and {b}' };
  const ISLAND = { farms: 'Puerto Rico: {v} farms in {a} and {w} in {b}.', cuerdas: 'Puerto Rico: {v} cuerdas in {a} and {w} in {b}.', quantity: 'Puerto Rico: {v} {unit} in {a} and {w} in {b}.', sales: 'Puerto Rico: ${v} in {a} and ${w} in {b}.' };
  const WHY = { D: 'Withheld in {y}: {r}.', NA: 'Not available in {y}: {r}.', none: 'Not in the census of {y}.' };
  // the hays in a region's chart: on a phone the census's names ("Dry hay from …") would all be cut to the same letters
  const HAY = { hay_paragrass: 'Paragrass hay', hay_guinea: 'Guinea hay', hay_merker: 'Merker hay', hay_pangola: 'Pangola hay', hay_star: 'Star hay', hay_pajon: 'Pajón hay', hay_maralfalfa: 'Maralfalfa hay', hay_other: 'Other hay' };
  let D, choice = 'cuerdas';

  function overview() {
    const R = changes(D, 'cuerdas'), a = Math.min(...D.years), b = Math.max(...D.years);
    root.Core.charts.rows($('#crChange'), {
      title: tr('Change in cuerdas from {a} to {b}, by crop, Puerto Rico', { a, b }), head: tr('Crop'),
      labels: R.map(r => tr(r.name)), series: [{ name: tr('Change in cuerdas'), role: 'pr', values: R.map(r => r.change) }],
      format: signed, axis: signed,
      csv: { name: 'crops-change-cuerdas.csv', from: ['ag_regions.json'] },
    });
  }
  function crop(box) {
    const c = D.crops.find(x => x.key === box.dataset.crop), m = c && measureOf(c, choice), a = Math.min(...D.years), b = Math.max(...D.years);
    if (!c) return;
    const say = (s) => `<p class="pm-p">${esc_(s)}</p>`;
    if (!m) { box.innerHTML = say(tr('The census gives no harvest or sales for this item.')); return; }
    const at = (y) => D.ids.slice(1).map((id, i) => figure(D, c.key, m, y, i + 1).v), va = at(a), vb = at(b);
    const p = figure(D, c.key, m, a, 0), q = figure(D, c.key, m, b, 0), unit = c.quantity_unit ? tr(UNIT[c.quantity_unit]) : '';
    const lead = finite(p.v) && finite(q.v) ? tr(ISLAND[m], { v: num(p.v), w: num(q.v), a, b, unit }) : '';
    const why = missing(D, c.key, m).map(x => tr(WHY[x.flag], { y: x.year, r: x.regions.length === 8 ? tr('all eight regions') : x.regions.length === 1 ? tr('Region {n}', { n: x.regions[0] }) : tr('Regions {n}', { n: x.regions.join(', ') }) })).join(' ');
    const any = va.concat(vb).some(v => v > 0);
    box.innerHTML = (lead ? say(lead) : '') + (any ? '<div class="cr-plot"></div>' : say(tr('No region has a figure above zero to draw.'))) + (why ? `<p class="hc-key"><span>${esc_(tr('No bar:'))} ${esc_(why)}</span></p>` : '');
    if (!any) return;
    const f = m === 'sales' ? (v) => '$' + num(v) : num;
    const axis = (v) => (v % 1 ? root.Core.text.num(v, 2) : f(v));   // a chart whose largest figure is 1 or 2 has ticks between whole numbers
    root.Core.charts.rows(box.querySelector('.cr-plot'), {
      title: tr(TITLE[m], { crop: tr(c.name), a, b, unit }), head: tr('Region'),
      labels: D.regions.map(r => tr(r.name)),
      series: [{ name: String(a), role: 'ref', values: va }, { name: String(b), color: 'var(--ch-2)', values: vb }],
      format: f, axis, blank: tr('no figure (withheld or not available)'), table: false,   // the numbers are in the page's own table, under the chart
      csv: { name: `crops-${c.key.replace(/_/g, '-')}-${m}.csv`, from: ['ag_regions.json'], note: why || undefined }   // the regions without a figure, and why,
    });
  }
  function region(code) {
    const box = $('#crRegion'), i = D.regions.findIndex(r => r.municipios.includes(code)), g = D.regions[i], a = Math.min(...D.years), b = Math.max(...D.years);
    if (!g) { box.innerHTML = ''; return; }
    const m = g.municipio_names[g.municipios.indexOf(code)], { top, withheld } = regionTop(D, i + 1, 10), name = tr(g.name);
    const why = withheld.length ? tr('Not in this chart, because the census withholds their {b} cuerdas in this region and their size is not known: {r}.', { b, r: withheld.map(x => tr(x)).join('; ') }) : '';
    box.innerHTML = `<p class="pm-p">${esc_(tr("{m} is in {region}, with {others}. These figures are the whole region's, not the figures of {m}.", { m, region: name, others: new Intl.ListFormat(doc.documentElement.lang || 'en').format(g.municipio_names.filter(x => x !== m)) }))} ${esc_(tr("Select a crop's name to open its chart and table."))}</p><div class="card cr-card"><div class="cr-plot"></div></div>${why ? `<p class="cr-why">${esc_(why)}</p>` : ''}`;
    root.Core.charts.rows(box.querySelector('.cr-plot'), {
      title: tr('{region}: the crops and grasses with the most cuerdas in {b}, beside {a}', { region: name, a, b }), head: tr('Crop'),
      labels: top.map(r => tr(HAY[r.key] || r.name)), series: [{ name: String(a), role: 'ref', values: top.map(r => r.from) }, { name: String(b), color: 'var(--ch-2)', values: top.map(r => r.to) }],
      format: num, axis: num, blank: tr('no figure (withheld or not available)'), go: (k) => top[k].key, goHelp: tr('Press Enter to open its chart and table.'),
      csv: { name: `crops-region-${i + 1}-cuerdas.csv`, from: ['ag_regions.json'], note: why || undefined },
    });
  }
  function openCrop(key) {
    const x = doc.getElementById('crop-' + key.replace(/_/g, '-')), s = x && x.querySelector('summary');
    if (!x) return;
    x.open = true; x.scrollIntoView({ block: 'start' }); s.focus({ preventScroll: true });
  }
  const drawOpen = () => doc.querySelectorAll('.cr-crop[open] .cr-chart').forEach(crop);

  fetchJson('data/ag_regions.json').then((d) => {
    D = d; overview(); drawOpen();
    doc.querySelectorAll('.cr-crop').forEach(x => x.addEventListener('toggle', () => { if (x.open) crop(x.querySelector('.cr-chart')); }));
    const m = $('#crMuni');
    D.regions.flatMap(r => r.municipios.map((id, k) => [id, r.municipio_names[k]])).sort((p, q) => p[1].localeCompare(q[1], 'es')).forEach(([id, name]) => m.add(new Option(name, id)));
    m.disabled = false; m.onchange = () => region(m.value);
    if (m.value) region(m.value);   // the browser keeps a choice after "Back"
    $('#crRegion').addEventListener('click', (e) => { const g = e.target.closest('[data-go]'); if (g) openCrop(g.dataset.go); });
    const s = $('#crMeasure'); s.disabled = false;
    s.onchange = () => { choice = s.value; drawOpen(); };
  }, (e) => { $('#crChange').innerHTML = `<p class="pm-p">${esc_(tr('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`; });
})(typeof window !== 'undefined' ? window : globalThis);
