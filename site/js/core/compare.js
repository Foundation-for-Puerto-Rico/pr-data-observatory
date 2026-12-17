/* PR Data Observatory core: the figures of a comparison of municipalities (docs/municipality-focus.md).

   No calculation of its own: every number, period, format and "no value" text comes from the engine (core/engine.js). This file only puts the engine's answers
   for a few municipalities side by side, by one rule: one indicator, one period, for every municipality in the row.

     Core.compare.row(E, { key, norm }, year, idx)    one row: the period resolved once for the dataset, then each municipality's value for that period
     Core.compare.csv(E, rows, ids, names)            the rows as CSV text, one line for each municipality and indicator
     Core.compare.topics(E, sortGroups)               the topics a comparison can start from: [{ id, label, keys }] from the datasets' own groups
     Core.compare.OVERVIEW                            the indicators a comparison opens with (only those the engine has are used)

   A cell's status is one of: 'value' (a number, zero included), 'missing' (the source has no value for this municipality in this period), 'none' (the dataset
   has no data for the chosen year at all). A missing value is never filled from another year and is never written as 0. */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);
  const api = factory(dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('compare', typeof window !== 'undefined' ? window : globalThis, function (dep) {
  'use strict';
  const time = dep('time'), norm = dep('normalize'), { T } = dep('text');

  // population twice: the count, then the count on the land (people per km²). Land area itself is a row of its own (AREA), read from the boundaries file.
  const OVERVIEW = [{ key: 'population', norm: 'value' }, { key: 'population', norm: 'perkm2' }, { key: 'median_hh_income' }, { key: 'poverty_pct' }, { key: 'median_gross_rent' }, { key: 'median_home_value' }, { key: 'laus_unemp_rate' }, { key: 'bachelors_pct' }];
  const AREA = '_land_km2';   // not a dataset: the land area the engine divides by (E.geo.area), shown so density can be read beside it

  const offered = (v, n) => norm.options(v).some(o => o[0] === n);
  /** The rescaling a row shows: the one asked for when the dataset offers it, else the values as published. */
  const normOf = (v, n) => (n && offered(v, n) ? n : 'value');

  /** One indicator for the municipalities at positions `idx` of the engine's places.
      year null: the latest period the dataset has. A year: that year only; a dataset without it has no row values ('none'), and a snapshot keeps its one date. */
  function row(E, ind, year, idx) {
    if (ind.key === AREA) {
      const cells = idx.map(i => { const x = E.geo.area[i]; return x == null ? { status: 'missing', value: null, text: T('No data') } : { status: 'value', value: x, text: x.toLocaleString(undefined, { maximumFractionDigits: 1 }) }; });
      return { key: AREA, norm: 'value', label: T('Land area'), unit: T('km²'), period: T('2020 boundaries'), year: 2020, fixed: true, status: 'ok', cells, pr: null, dictId: null, type: 'count', pct: false, years: [] };
    }
    const v = E.V[ind.key]; if (!v) return null;
    const n = normOf(v, ind.norm), L = { key: v.key, norm: n }, out = E.out(L), fixed = time.isFixed(v);
    const base = { key: v.key, norm: n, label: E.title(L, year), unit: out.unit || '', suffix: out.suffix || '', dictId: E.dictId(v.key), type: v.type, pct: (out.unit || '') === '%', fixed, years: fixed ? [] : v.ys.slice(), timeType: (v.time && v.time.type) || (fixed ? 'snapshot' : 'period') };
    if (year != null && !fixed && !v.ys.includes(year)) {
      return { ...base, status: 'none', year: null, period: '', why: T('No data for {year}. This dataset has {first} to {last}.', { year, first: time.label(v, v.ys[0]), last: time.label(v, v.ys[v.ys.length - 1]) }), cells: idx.map(() => ({ status: 'none', value: null, text: '' })), pr: null };
    }
    const r = E.values(v.key, { year, norm: n });
    if (!r) return { ...base, status: 'none', year: null, period: '', why: T('No data'), cells: idx.map(() => ({ status: 'none', value: null, text: '' })), pr: null };
    const cell = (i) => {
      const x = r.values[i];
      if (x == null || !isFinite(x)) return { status: 'missing', value: null, text: E.missing(L, i) || T('Not reported') };
      return { status: 'value', value: x, text: E.fmt(L, x) };
    };
    const prv = v.noIsland ? null : r.values[E.geo.pr];
    return { ...base, status: 'ok', year: r.year, period: E.chip(L, { y: r.year, exact: true }), cells: idx.map(cell), pr: prv == null || !isFinite(prv) ? null : { value: prv, text: E.fmt(L, prv) } };
  }

  /** The difference of a cell from the first municipality's: percentage points for a rate written as a percentage, else the same unit. null when either is missing. */
  function difference(E, r, cell, first) {
    if (!cell || !first || cell.status !== 'value' || first.status !== 'value') return null;
    const d = cell.value - first.value, sign = d > 0 ? '+' : d < 0 ? '−' : '±';
    if (r.pct) return { value: d, text: T('{sign}{n} pp', { sign, n: Math.abs(d).toFixed(1) }) };
    const txt = r.key === AREA ? Math.abs(d).toLocaleString(undefined, { maximumFractionDigits: 1 }) : E.fmt({ key: r.key, norm: r.norm }, Math.abs(d));
    return { value: d, text: sign + txt };
  }

  /** A row's values over its dataset's years for the same municipalities: [{ year, label, values: [number or null] }]. A year without a value stays null. */
  function trend(E, ind, idx) {
    const v = E.V[ind.key]; if (!v || time.isFixed(v)) return [];
    const L = { key: v.key, norm: normOf(v, ind.norm) };
    return v.ys.map(y => { const a = E.calc(L, y); return { year: y, label: time.label(v, y), values: idx.map(i => (a && a[i] != null && isFinite(a[i]) ? a[i] : null)) }; });
  }

  /** The table of the CSV: the heading row, then one row for each cell. rows: what row() returned, for the municipalities `ids` (GEOIDs) named `names`, in the same order as the cells. */
  function table(rows, ids, names) {
    const out = [['municipality_id', 'municipality', 'indicator_id', 'indicator', 'rescaling', 'value', 'unit', 'period', 'period_type', 'status', 'note']];
    rows.forEach(r => r.cells.forEach((c, k) => {
      out.push([ids[k], names[k], r.key, r.label, r.norm, c.status === 'value' ? c.value : '', (r.unit || '') + (r.suffix || ''), r.period || '', r.fixed ? 'snapshot' : (r.timeType || 'period'), c.status === 'value' ? 'value' : c.status === 'missing' ? 'missing' : 'no data for the period', c.status === 'value' ? '' : (c.text || r.why || '')]);
    }));
    return out;
  }

  /** What a brief may say about a table and nothing more (js/compare_brief.js). rows: what row() returned; names: the municipalities, in the order of the cells.
      facts: for each row with a value in two or more municipalities, who has the highest and who the lowest (ties named together), or that all are the same.
      gaps: each cell without a value, with the reason the row or the cell gives. No score, no rank across indicators, no "better" or "worse". */
  function brief(rows, names) {
    const facts = [], gaps = [];
    rows.forEach(r => {
      if (!r || r.pending) return;
      if (r.status === 'none') { gaps.push({ label: r.label, period: '', who: null, why: r.why || T('No data') }); return; }
      const have = [];
      r.cells.forEach((c, k) => { if (c.status === 'value') have.push({ c, k }); else gaps.push({ label: r.label, period: r.period, who: names[k], why: c.text || T('Not reported') }); });
      if (have.length < 2) return;
      const hi = Math.max(...have.map(x => x.c.value)), lo = Math.min(...have.map(x => x.c.value)), partial = have.length < r.cells.length;
      const at = (v) => { const xs = have.filter(x => x.c.value === v); return { who: xs.map(x => names[x.k]), text: xs[0].c.text }; };
      if (hi === lo) facts.push({ label: r.label, period: r.period, same: true, who: have.map(x => names[x.k]), text: have[0].c.text, partial });
      else facts.push({ label: r.label, period: r.period, same: false, high: at(hi), low: at(lo), partial });
    });
    return { facts, gaps };
  }

  /** The topics: the first part of each dataset's group ("Housing · Flood insurance" is Housing), in the order the pages list groups.
      A page names a topic by the first part of T(sample). */
  function topics(E, sortGroups) {
    const by = new Map();
    E.list().forEach(v => { if (v.level === 'barrio') return; const g = String(v.group || 'Other').split(' · ')[0]; if (!by.has(g)) by.set(g, []); by.get(g).push(v.key); });
    const order = sortGroups ? sortGroups([...by.keys()]) : [...by.keys()];
    return order.map(g => ({ id: g.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''), group: g, sample: E.V[by.get(g)[0]].group || g, keys: by.get(g) }));   // sample: a whole group name, which is what the pages have Spanish for
  }

  return { OVERVIEW, AREA, row, difference, trend, table, brief, topics, normOf };
});
