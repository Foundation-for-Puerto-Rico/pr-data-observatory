// The monthly spot check (decision 122, step 3; docs/data-management.md, "Monthly spot check"). Each month a seeded draw picks published values; a person
// compares each with its source and marks it right, wrong or "cannot tell from the source". The draw is repeatable: the seed is the month, the generator is
// mulberry32 (site/js/core/stats.js), the input is the map's engine (tests/data_checks.js load()).
//   node tests/spot_check.js draw 2026-12     write dictionary_src/spot_checks/2026-12.json (never over a month already drawn)
//   node tests/spot_check.js --check          every month's file is valid (the draw's repeatability is tested on fixed data: tests/spot_check.test.js)
'use strict';
const path = require('path'), fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const DIR = path.join(ROOT, 'dictionary_src', 'spot_checks');
const SIZE = 20, ROTATE = 8, FEATURED_WEIGHT = 3;   // 20 values a month; up to 8 from sources not drawn in the last 12 months, so every source is drawn at least once a year
const RESULTS = ['right', 'wrong', 'cannot_tell'];
const readJson = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const num = (v) => typeof v === 'number' && isFinite(v);

/** The seed of a month: its digits as a number (2026-12 gives 202612), so anyone can repeat the draw. */
const seedOf = (month) => +month.replace('-', '');

/** The series of the engine that have a municipio or island value, with the source each comes from (its dictionary entry's first source) and whether the site features it. */
function universe(E, root = ROOT) {
  const ent = {};
  for (const f of fs.readdirSync(path.join(root, 'dictionary_src', 'entries')).filter(f => f.endsWith('.json')).sort())
    for (const e of readJson(path.join(root, 'dictionary_src', 'entries', f))) ent[e.id] = e;
  const featured = new Set();
  const views = readJson(path.join(root, 'site', 'data', 'catalog_views.json'));
  JSON.stringify(views, (k, v) => { if (k === 'show' && Array.isArray(v)) v.forEach(s => Array.isArray(s) && featured.add(s[0])); return v; });
  const cat = readJson(path.join(root, 'site', 'data', 'catalog.json'));
  JSON.stringify(cat, (k, v) => { if ((k === 'headline' || k === 'figure') && v && typeof v === 'object' && v.key) featured.add(v.key); return v; });
  const out = [];
  for (const d of E.list().slice().sort((a, b) => a.key.localeCompare(b.key))) {
    const e = ent[d.dictId], src = e && (e.sources || [])[0];
    if (!src) continue;   // a series with no dictionary source cannot be checked against one
    if (!(d.ys || []).some(y => (d.years[y] || []).some(num))) continue;   // no municipio or island value (the WCRP index is by barrio only)
    out.push({ key: d.key, source: src, featured: featured.has(d.key), weight: featured.has(d.key) ? FEATURED_WEIGHT : 1 });
  }
  return out;
}

/** The sources drawn in the 12 months before this one. */
function recentSources(month, root = ROOT) {
  const [y, m] = month.split('-').map(Number), seen = new Set();
  for (let i = 1; i <= 12; i++) {
    const d = new Date(Date.UTC(y, m - 1 - i, 1)), mm = `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}`;
    const f = path.join(root, 'dictionary_src', 'spot_checks', `${mm}.json`);
    if (fs.existsSync(f)) for (const v of readJson(f).values) seen.add(v.source);
  }
  return seen;
}

/** One value of a series: a place and a year with a published number, drawn evenly. */
function pickValue(E, key, rnd) {
  const d = E.V[key], cells = [];
  for (const y of d.ys || []) (d.years[y] || []).forEach((v, i) => { if (num(v)) cells.push([y, i]); });
  if (!cells.length) return null;
  const [year, i] = cells[Math.floor(rnd() * cells.length)];
  return { year, i, value: d.years[year][i] };
}

/** The month's draw: first one series from each source not drawn in the last 12 months (up to ROTATE, in a seeded order), then series weighted by
 *  whether the site features them, no series twice. */
function draw(E, month, stats, root = ROOT, recent = recentSources(month, root)) {
  const rnd = stats.prng(seedOf(month)), U = universe(E, root), bySource = {};
  for (const u of U) (bySource[u.source] = bySource[u.source] || []).push(u);
  const due = Object.keys(bySource).sort().filter(s => !recent.has(s));
  for (let i = due.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [due[i], due[j]] = [due[j], due[i]]; }
  const picked = [], used = new Set();
  const take = (u) => { const v = pickValue(E, u.key, rnd); used.add(u.key); if (!v) return false; picked.push({ u, v }); return true; };
  // a due source gives one series; a series with no published value passes to the next of that source, a source with none to the next source
  let taken = 0;
  for (const s of due) {
    if (taken === ROTATE) break;
    const list = bySource[s].slice();
    for (let i = list.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [list[i], list[j]] = [list[j], list[i]]; }
    if (list.some(u => take(u))) taken++;
  }
  while (picked.length < SIZE) {
    const pool = U.filter(u => !used.has(u.key)), total = pool.reduce((t, u) => t + u.weight, 0);
    if (!pool.length) break;
    let r = rnd() * total, k = 0; while (r >= pool[k].weight) { r -= pool[k].weight; k++; }
    take(pool[k]);
  }
  return picked.map(({ u, v }, n) => ({ n: n + 1, key: u.key, source: u.source, featured: u.featured, place: v.i === E.geo.pr ? '72' : E.geo.ids[v.i], year: v.year, value: v.value, result: null, note: null }));
}

/** Problems with one month's file. */
function lint(doc, month) {
  const P = [];
  if (doc.month !== month) P.push(`${month}: "month" says ${doc.month}`);
  if (doc.seed !== seedOf(month)) P.push(`${month}: the seed is ${seedOf(month)}`);
  const done = doc.values.filter(v => v.result != null);
  for (const v of doc.values) {
    if (v.result != null && !RESULTS.includes(v.result)) P.push(`${month} #${v.n}: result is one of ${RESULTS.join(', ')}`);
    if (v.result === 'wrong' && !/^https:\/\/github\.com\/.+\/issues\/\d+$/.test(v.issue || '')) P.push(`${month} #${v.n}: a wrong value links its issue`);
  }
  if (done.length && !doc.reviewed) P.push(`${month}: results without the date reviewed`);
  if (doc.reviewed && done.length !== doc.values.length) P.push(`${month}: reviewed, but ${doc.values.length - done.length} values have no result`);
  const role = doc.reviewer_role;
  if (doc.reviewed && !(role && role.en && role.es)) P.push(`${month}: the reviewer's role in English and Spanish (never a name)`);
  for (const r of role ? [role.en, role.es] : []) if (/\b[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+ [A-ZÁÉÍÓÚÑ][a-záéíóúñ]+\b/.test(r || '')) P.push(`${month}: reviewer_role looks like a name; give the role`);
  return P;
}

const months = (root = ROOT) => { const d = path.join(root, 'dictionary_src', 'spot_checks'); return fs.existsSync(d) ? fs.readdirSync(d).filter(f => /^\d{4}-\d{2}\.json$/.test(f)).map(f => f.slice(0, 7)).sort() : []; };
const fileOf = (month, root = ROOT) => path.join(root, 'dictionary_src', 'spot_checks', `${month}.json`);

/** What the Data management page shows: the latest month's values with labels and sources, and every month's counts. */
function results(E, es, root = ROOT) {
  const src = readJson(path.join(root, 'dictionary_src', 'sources.json')), all = months(root);
  const summary = all.map(m => { const d = readJson(fileOf(m, root)), c = (r) => d.values.filter(v => v.result === r).length;
    return { month: m, values: d.values.length, reviewed: d.reviewed || null, right: c('right'), wrong: c('wrong'), cannot_tell: c('cannot_tell') }; });
  const last = all.length ? readJson(fileOf(all[all.length - 1], root)) : null;
  const list = last ? last.values.map(v => {
    const d = E.V[v.key] || {}, en = d.label || v.key, s = src[v.source] || {}, i = v.place === '72' ? E.geo.pr : E.geo.ids.indexOf(v.place);
    return { n: v.n, key: v.key, label: { en, es: es[en] || en }, doc: d.dictId || null, place: i === E.geo.pr ? 'Puerto Rico' : E.geo.names[i], year: v.year,
      value: v.value, unit: d.unit || '', source: { id: v.source, name: s.name || v.source, url: s.url || null }, result: v.result, issue: v.issue || null };
  }) : [];
  return { month: last ? last.month : null, drawn: last ? last.drawn : null, reviewed: last ? last.reviewed || null : null, reviewer_role: last ? last.reviewer_role || null : null, size: SIZE, list, months: summary };
}

function main(argv) {
  const DC = require(path.join(__dirname, 'data_checks.js')), stats = require(path.join(ROOT, 'site', 'js', 'core', 'stats.js'));
  const { E } = DC.load();
  if (argv[0] === 'draw') {
    const month = argv[1];
    if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month || '')) { console.error('usage: node tests/spot_check.js draw YYYY-MM'); return 2; }
    const f = fileOf(month);
    if (fs.existsSync(f)) { console.error(`${month} is already drawn (${path.relative(ROOT, f)}); a month is drawn once`); return 1; }
    const doc = { month, seed: seedOf(month), drawn: new Date(Date.now() - 4 * 3600e3).toISOString().slice(0, 10), reviewed: null, reviewer_role: null, values: draw(E, month, stats) };
    fs.mkdirSync(path.dirname(f), { recursive: true });
    fs.writeFileSync(f, JSON.stringify(doc, null, 1) + '\n');
    console.log(`${path.relative(ROOT, f)}: ${doc.values.length} values from ${new Set(doc.values.map(v => v.source)).size} sources`);
    return 0;
  }
  const P = [];
  for (const m of months()) P.push(...lint(readJson(fileOf(m)), m));
  if (P.length) { console.error(`spot check: ${P.length} problem(s)\n  ${P.join('\n  ')}`); return 1; }
  console.log(`spot check: ${months().length} month(s), files valid`);
  return 0;
}

module.exports = { SIZE, ROTATE, RESULTS, seedOf, universe, recentSources, draw, lint, months, results };
if (require.main === module) process.exitCode = main(process.argv.slice(2));
