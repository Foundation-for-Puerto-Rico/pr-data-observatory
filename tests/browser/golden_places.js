// Renews, in tests/golden/economy.json, the entries that hold the tourism places, after the places were renewed (places_refresh.py):
// the value fingerprints of the five place datasets and the legend, cards, colors and symbols of the layer stacks that show one of them.
//   node tests/browser/golden_places.js           write the file
//   node tests/browser/golden_places.js --dry     say what would change
// Every other entry of the file is left as it is, so the rest of the engine is still compared with what the Economy tab drew before the engine
// was shared. The script runs the definitions of tests/core.test.js itself (the engine on the real files, the layer stacks, the normalizers of
// the comparison) with its tests switched off, so what it writes is what the tests compare.
const fs = require('node:fs'), path = require('node:path'), { createRequire } = require('node:module');
const testFile = path.join(__dirname, '..', 'core.test.js'), goldenFile = path.join(__dirname, '..', 'golden', 'economy.json');
const dry = process.argv.includes('--dry');
const head = "const test = require('node:test');";
let src = fs.readFileSync(testFile, 'utf8');
if (!src.includes(head)) throw new Error('tests/core.test.js no longer starts as this script expects');
src = src.replace(head, 'const test = () => {};');

const update = `
const KEYS = ['tourism_places', 'lodging_places', 'gastronomy_places', 'attractions_places', 'visitor_services_places'];
const changed = [];
for (const k of KEYS) {
  const g = golden.perKey[k];
  if (!g || !E.V[k]) throw new Error(k + ': not in the golden file or not in the engine');
  for (const c of Object.keys(g.values)) {
    const [norm, year, real] = c.split('|');
    const r = E.values(k, { year: year === 'null' ? null : +year, norm, real: real === 'real', base: 2014 });
    const now = r ? { year: r.year, exact: r.exact, sha1: sha(r.values) } : null;
    if (JSON.stringify(now) !== JSON.stringify(g.values[c])) { g.values[c] = now; changed.push(k + ' ' + c); }
  }
}
for (const cfg of configs) {
  if (!cfg.layers.some(l => KEYS.includes(l.key))) continue;
  const g = golden.configs[cfg.id], { layers, evals } = stack(cfg), before = JSON.stringify(g);
  g.legend = noWindow(flat(stripRel(stackLegend.blocks(E, layers, evals, false).join(''))));
  g.cards = noManual(flat(layers.map((L, k) => panel.layerCard(E, L, k, layers.length, evals[L.id])).join('')));
  const fills = layers.filter(l => l.mode === 'fill' && l.visible && evals[l.id] && evals[l.id].a);
  if (g.fills) { g.fills = E.fillColors(fills, evals); g.opacity = fills[0].opacity; }
  g.symbols = layers.filter(l => l.mode === 'symbol' && l.visible && evals[l.id] && evals[l.id].a).flatMap(L => E.symbols(L, evals[L.id], false).rows.map(r => [+r.r.toFixed(3), r.fill, L.opacity]));
  if (JSON.stringify(g) !== before) changed.push('stack ' + cfg.id);
}
return { golden, changed };
`;
const run = new Function('require', '__dirname', '__filename', src + update);
const { golden, changed } = run(createRequire(testFile), path.dirname(testFile), testFile);
if (!dry && changed.length) fs.writeFileSync(goldenFile, JSON.stringify(golden) + '\n');
console.log(`${changed.length} entries ${dry ? 'would change' : 'renewed'}${changed.length ? ': ' + changed.join('; ') : ''}`);
