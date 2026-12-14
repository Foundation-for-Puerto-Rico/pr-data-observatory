/* PR Data Observatory core: time. Each dataset declares one time type and the year control treats it accordingly (docs/engine.md, section "Time").

   point     a dated count (census 2010, 2020)            shown for the chosen year, otherwise the latest at or before it (the date is shown)
   period    a calendar or fiscal year (QCEW, USAspending) the exact year, otherwise the latest at or before it (flagged)
   window    a survey window (ACS 5-year)                 the window ending at or before the year; the label gives the whole window (2020-2024)
   vintage   population estimates                         the latest vintage for each year
   snapshot  transit, places, flood, exposure             always the current one, labeled with its date; not animated
   static    boundaries, the land use plan                always shown
   event     storms, declarations                         filtered to the year (a count or a list, not a value for each place)

   Core.time.resolve(ds, year) -> { y, exact, early }: the year a dataset shows when the control says `year` (null = the latest). `early` says the dataset starts after the chosen year.

   Kind of period (data standards, rule 3; docs/engine.md, "Time"): `time.year` is calendar, pr_fiscal, us_fiscal or school (`time.named`: 'start' or 'end');
   a snapshot gives `time.asOf` (ISO 8601); `windowYears` or `yearsBack` say how far back a longer period starts. faults(ds) lists what is not stated. */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);   // the other core modules, in Node or in a page
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('time', typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';
  const TYPES = ['point', 'period', 'window', 'vintage', 'snapshot', 'static', 'event'];
  const FIXED = new Set(['snapshot', 'static']);   // not animated: one period only
  const YEAR_KINDS = ['calendar', 'pr_fiscal', 'us_fiscal', 'school'];
  const ISO = /^\d{4}(-\d{2}(-\d{2})?)?$/;   // a year, a month or a day

  function faults(ds) {
    const t = ds && ds.time;
    if (!t || !TYPES.includes(t.type)) return ['time type'];
    if (t.type === 'static') return [];
    if (t.type === 'snapshot') return t.asOf == null ? ['date of the snapshot'] : ISO.test(String(t.asOf)) ? [] : ['date of the snapshot written as year, month, day'];
    if (!YEAR_KINDS.includes(t.year)) return ['kind of year'];
    return t.year === 'school' && t.named !== 'start' && t.named !== 'end' ? ['which year names the school year'] : [];
  }

  /** A dataset is fixed in time when it is a snapshot or static (or says so with `static: true`). */
  const isFixed = (ds) => !!ds && (!!ds.static || FIXED.has(ds.time && ds.time.type));

  function resolve(ds, year) {
    if (!ds || !ds.ys || !ds.ys.length) return { y: null, exact: false };
    const ys = ds.ys;
    if (isFixed(ds)) return { y: ys[0], exact: true };
    if (year == null) return { y: ys[ys.length - 1], exact: true };
    let y = null; for (const x of ys) if (x <= year) y = x;
    return y == null ? { y: ys[0], exact: false, early: true } : { y, exact: y === year };
  }

  /** The years the control offers: every year (from `from`) that at least one moving dataset has. */
  function years(datasets, from = 2010) {
    const s = new Set();
    for (const v of datasets) if (!isFixed(v)) v.ys.forEach(y => { if (y >= from) s.add(y); });
    return [...s].sort((a, b) => a - b);
  }

  /** The period a legend names for a dataset at year y: "2020–2024" for a window with a known start or a period of several years, "2024–25" for a school
      year, otherwise the year. `ds.time.windowYears` is the length of a window (5 for ACS). */
  function label(ds, y) {
    if (y == null) return '';
    const t = ds && ds.time;
    if (t && t.type === 'window' && t.windowYears) return `${y - t.windowYears + 1}–${y}`;
    if (t && t.yearsBack) return `${y - t.yearsBack}–${y}`;
    if (t && t.year === 'school') { const a = t.named === 'start' ? y : y - 1; return `${a}–${String(a + 1).slice(-2)}`; }
    return String(y);
  }

  return { TYPES, YEAR_KINDS, isFixed, resolve, years, label, faults };
});
