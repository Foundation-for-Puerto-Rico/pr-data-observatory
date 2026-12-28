/* PR Data Observatory core: palettes. Every color a data layer uses is defined here, once, so a map, a legend and a chart agree. docs/palettes.md says where each comes from
   and how it was tested for color-vision deficiency.

   Core.palettes.DEFAULT_RAMP  the ramp a new shaded layer starts in (sunset)
   Core.palettes.RAMPS      sequential, five classes, light to dark: blue, green, gold, red, gray, and seven gradients (teal, purple, sunset, pinkteal, yelblue, greenred, redgreen)
   Core.palettes.DIVERGING  five classes around a center: below (red) to above (blue)
   Core.palettes.diverging(ramp)  the diverging scale a layer draws: purple to orange when its color is purple (ColorBrewer PuOr; under red road lines), else DIVERGING
   Core.palettes.BIVARIATE  3 x 3 grid, [class of B][class of A], for two layers shaded together
   Core.palettes.SYMBOLS    colors for sized symbols; Core.palettes.LINES colors for chart lines (the first is Puerto Rico)
   Core.palettes.NOVAL      color of a place with no value
*/
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);   // the other core modules, in Node or in a page
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('palettes', typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';
  const RAMPS = {
    blue: ['#BDE0F2', '#8FCAE8', '#5FAFDA', '#338CB3', '#205D7B'],
    green: ['#E4EFB8', '#C2D85E', '#A6BF33', '#79901E', '#47560F'],
    gold: ['#FFE9A8', '#FFD96E', '#FFC83C', '#FFA600', '#B56D00'],
    red: ['#FFD0C9', '#FFAB9F', '#FF8270', '#E03220', '#8C180D'],
    gray: ['#CCCCCC', '#A6A6A6', '#808282', '#575B5B', '#2A2E2E'],   // lightest class 7.5 from "no value" (docs/palettes.md, finding 1)
    // Gradients a person can choose in the Colors menu (2026-11-25; docs/palettes.md). Each runs light to dark, so more is always darker. They are not FPR brand colors.
    teal: ['#D1EEEA', '#96D0D1', '#5BA7B8', '#3B7E9A', '#2A5674'],
    purple: ['#F3E0F7', '#D4B5E8', '#B28FD6', '#8B6BBE', '#5B3F94'],
    sunset: ['#F3E79B', '#FAC484', '#EB7F86', '#B95E9A', '#5C53A5'],
    pinkteal: ['#F9C6DA', '#DBA1CE', '#A68BC6', '#4F93B5', '#0E7C86'],
    yelblue: ['#F7FEAE', '#B7E6A5', '#46AEA0', '#089099', '#045275'],
    // Green to red and red to green (2026-12-19, Francis): for layers where one end is good and the other bad. Lightness still rises with the value, so the order reads without telling red from green.
    greenred: ['#B7DD8F', '#F5CB52', '#EE9A49', '#D7301F', '#8C1010'],
    redgreen: ['#FAC0AE', '#EFBB48', '#86B44A', '#3C8A39', '#164F1E'],
  };
  const DEFAULT_RAMP = 'sunset';   // a new shaded layer starts in sunset: yellow to purple is the easiest to read (Francis, 2026-12-19); the others stay in the menu
  const RAMP_ORDER = [DEFAULT_RAMP, 'blue', 'green', 'gold', 'red', 'gray'];   // the ramp a new shaded layer takes, in turn
  const RAMP_MENU = RAMP_ORDER.concat(['teal', 'purple', 'pinkteal', 'yelblue', 'greenred', 'redgreen']);   // the Colors menu
  const DIVERGING = ['#B82415', '#FF8270', '#F2F2F2', '#8FCAE8', '#205D7B'];
  const DIVERGING_PUOR = ['#5E3C99', '#B2ABD2', '#F7F7F7', '#FDB863', '#E66101'];   // ColorBrewer PuOr, below in purple, above in orange (decision 123: Home and work)
  const diverging = (ramp) => (ramp === 'purple' ? DIVERGING_PUOR : DIVERGING);
  const BIVARIATE = [['#e8e8e8', '#dbb889', '#cf8829'], ['#97b7ef', '#8f918d', '#866b2b'], ['#4685f7', '#426991', '#3e4e2c']];   // [B class][A class]
  const SYMBOLS = ['#B82415', '#205D7B', '#B56D00', '#8B6BBE', '#2A2E2E'];   // purple fourth: the old olive #47560F looked like the red under protanopia (docs/palettes.md, finding 3)
  const LINES = ['#2A2E2E', '#3C8A39', '#8B6BBE', '#B82415', '#089099', '#79901E', '#8C180D', '#E66101'];   // told apart under all three color-vision deficiencies (docs/palettes.md, finding 4)
  const NOVAL = '#EDEDED';
  const ramp = (name) => (Object.prototype.hasOwnProperty.call(RAMPS, name) ? RAMPS[name] : RAMPS[DEFAULT_RAMP]);   // own names only: a link's ramp "constructor" gets the default
  return { RAMPS, DEFAULT_RAMP, RAMP_ORDER, RAMP_MENU, DIVERGING, DIVERGING_PUOR, diverging, BIVARIATE, SYMBOLS, LINES, NOVAL, ramp };
});
