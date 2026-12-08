/* PR Data Observatory core: which storms the 3D view shows for the time the visitor picked (twin3d.js; docs/view-state.md, "The time bar and the storms").
   One state says it, { range, year, y0, y1 }:
     range false (the default)  only the storms recorded in `year`;
     range true                 the storms recorded from y0 to y1, a period the visitor chose in the Time tab.
   A storm's year is the dataset's own (NOAA HURDAT2, data/hurricanes.json). Nothing here widens the selection to nearby years: a year with no storm shows
   none. The time bar, the Time tab, the list, the map and the address are all written from this one state (twin3d.js setStorm and syncStorms). */
(function (name, root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('stormtime', typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';
  const year = (v) => (v !== null && v !== '' && Number.isInteger(+v) ? +v : null);
  const cat = (s) => s.cat_near_pr ?? 0;

  /** The dataset's first and last year, { first, last }, or null when it has no storm. */
  function span(storms) {
    let first = Infinity, last = -Infinity;
    for (const s of storms || []) { if (s.year < first) first = s.year; if (s.year > last) last = s.year; }
    return first <= last ? { first, last } : null;
  }
  const inSpan = (y, sp) => y != null && y >= sp.first && y <= sp.last;

  /** The state a view opens on: what the address asked (sy=, sr= as viewstate.parse reads them) when it is within the dataset's years; without it, the
   *  dataset's last year alone. A year the dataset does not span is not moved to a nearby one: it is ignored. Never a period the visitor did not choose. */
  function start(asked, sp) {
    const st = { range: false, year: sp.last, y0: sp.first, y1: sp.last };
    const sy = year(asked && asked.sy), sr = asked && asked.sr;
    if (inSpan(sy, sp)) st.year = sy;
    if (Array.isArray(sr) && sr.length === 2 && inSpan(year(sr[0]), sp) && inSpan(year(sr[1]), sp) && +sr[0] <= +sr[1]) { st.range = true; st.y0 = +sr[0]; st.y1 = +sr[1]; }
    return st;
  }

  /** Whether a storm is in the period the state names, whatever its strength. */
  const inPeriod = (s, st) => (st.range ? s.year >= st.y0 && s.year <= st.y1 : s.year === st.year);
  /** The storms the map shows: those of the period, at least `minCat` near Puerto Rico (0: tropical storms too). */
  const shown = (storms, st, minCat = 0) => (storms || []).filter(s => inPeriod(s, st) && cat(s) >= minCat);
  /** How many storms of the period the strength filter leaves out. */
  const hidden = (storms, st, minCat = 0) => (storms || []).filter(s => inPeriod(s, st) && cat(s) < minCat).length;

  /** The period as text: "2017", or "2010–2019" for a range (one year when both ends are the same). */
  const period = (st) => (st.range ? (st.y0 === st.y1 ? String(st.y0) : `${st.y0}–${st.y1}`) : String(st.year));

  /** The state once a year is picked on the time bar or the Year slider: that year alone. */
  const toYear = (st, y) => ({ ...st, range: false, year: y });
  /** The state once a period is picked; the ends come in either order and stay within the dataset. */
  function toRange(st, a, b, sp) {
    const lo = Math.max(sp.first, Math.min(a, b)), hi = Math.min(sp.last, Math.max(a, b));
    return { ...st, range: true, y0: lo, y1: hi };
  }
  /** The state once a storm is picked by name (the list, a search): its own year. A period the visitor chose stays when it holds that year. */
  const pick = (st, storm) => (st.range && storm.year >= st.y0 && storm.year <= st.y1 ? { ...st, year: storm.year } : toYear(st, storm.year));

  /** What the address carries: sy= the year, and sr=first-last only while a range is chosen. `on` false (the layer off and the bar on another clock) takes both out. */
  const keys = (st, on = true) => ({ sy: on ? String(st.year) : null, sr: on && st.range ? `${st.y0}-${st.y1}` : null });

  return { span, start, inPeriod, shown, hidden, period, toYear, toRange, pick, keys };
});
