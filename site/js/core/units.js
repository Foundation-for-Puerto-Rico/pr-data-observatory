/* PR Data Observatory core: the "out of 100" unit chart (decision 124, step 1; docs/visual-inspiration.md, "What is it made of").
   100 figures in a 10 by 10 grid, a small gap after the fifth row and column so they can be counted; the first figures carry each part
   in order, the rest are drawn hollow. Shares become whole figures by largest remainders, so the parts and the rest add up to 100.
   The page writes the words (title, sentence, key) and the colors (classes u-1, u-2, ... and u-r in its own CSS). */
(function (name, root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('units', typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';
  const GLYPH = {   // drawn in a 10 by 10 box
    person: 'M5 .3a1.9 1.9 0 1 1 0 3.8a1.9 1.9 0 1 1 0-3.8zM1.8 10V7a2.2 2.2 0 0 1 2.2-2.2h2A2.2 2.2 0 0 1 8.2 7v3z',
    home: 'M5 .8L.4 4.9H2V10h6V4.9h1.6z',
  };
  let uid = 0;
  /** Whole figures out of 100 for shares in percent (the rest is 100 minus their sum): each share rounded down, then the figures left
      go to the largest remainders, a tie to the share given first (so one share alone is ordinary rounding, half up), the rest last.
      Returns the figures of the shares given, not of the rest. */
  function count(shares) {
    const v = shares.map(s => Math.max(0, +s || 0)), all = v.concat(Math.max(0, 100 - v.reduce((a, b) => a + b, 0)));
    const n = all.map(Math.floor);
    let left = 100 - n.reduce((a, b) => a + b, 0);
    all.map((x, i) => [x - n[i], i]).sort((p, q) => (Math.abs(q[0] - p[0]) > 1e-9 ? q[0] - p[0] : 0) || p[1] - q[1]).forEach(([, i]) => { if (left > 0) { n[i]++; left--; } });
    return n.slice(0, -1);
  }
  /** The grid as SVG: figures[k] figures of class u-(k+1), then the rest in class u-r. label is the text a screen reader reads. */
  function svg(figures, glyph, label) {
    const id = 'u' + (++uid), at = (k) => k * 12 + (k > 4 ? 4 : 0);
    let k = 0, s = '';
    figures.forEach((n, p) => { for (let j = 0; j < n && k < 100; j++, k++) s += `<use href="#${id}" x="${at(k % 10)}" y="${at(Math.floor(k / 10))}" class="u-${p + 1}"/>`; });
    for (; k < 100; k++) s += `<use href="#${id}" x="${at(k % 10)}" y="${at(Math.floor(k / 10))}" class="u-r"/>`;
    const esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;');
    return `<svg class="units" viewBox="-1 -1 124 124" role="img" aria-label="${esc(label)}"><defs><path id="${id}" d="${GLYPH[glyph] || GLYPH.person}"/></defs>${s}</svg>`;
  }
  return { count, svg, GLYPH };
});
