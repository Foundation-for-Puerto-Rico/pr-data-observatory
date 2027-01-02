/* Data checks (decision 122, step 1; docs/data-management.md, "Data checks").
   Consistency rules over every series the map's engine loads (site/js/core/datasets.js): the 78 municipios and Puerto Rico, every year.
   A flag is a candidate, not an error: a person reviews it once. A flag with a known reason is listed in dictionary_src/audit_exceptions.json,
   with the reason in English and Spanish and what was checked; after that only a new flag stops a change.
     node tests/data_checks.js           write site/data/data_checks.json (the Data management page reads it)
     node tests/data_checks.js --check   exit 1 when a flag is not explained, an explanation matches no flag, or data_checks.json is not current
     node tests/data_checks.js --list    print every flag with what was found
   data_checks.json changes only when a result changes (a rule, a flag, a reason, the number of series checked): "changed" is then today's date
   (Puerto Rico), so a rebuild that finds the same never rewrites it. Values are never written there, so a refreshed figure that raises no new flag
   leaves it as it is. */
'use strict';
const path = require('path'), fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'site', 'data', 'data_checks.json');
const OUT_FACTS = path.join(ROOT, 'site', 'data', 'data_facts.json');   // every fact, read when the page's list of facts is opened (step 4)
const EXCEPTIONS = path.join(ROOT, 'dictionary_src', 'audit_exceptions.json');
const SHARE = 0.005;      // municipios may differ from Puerto Rico's value by half a percent (rounding of the source)
const JUMP = 5, JUMP_FLOOR = 100, SAME_MIN = 20, FIRST_YEAR = 1800;
const WORDS = /\b(busiest|highest|largest|maximum|max|median|average|mean|rate)\b/i;   // a figure named like this is not added up across places
const CHANGE = /change|growth|diff|gap|net|vs/i;                                     // a percentage of change can be below 0 or over 100

const RULES = [
  { id: 'adds_up', name: { en: 'Municipios add up to Puerto Rico', es: 'Los municipios suman el total de Puerto Rico' },
    what: { en: 'For a count with a value in every municipio, the 78 values add up to Puerto Rico’s value, within 0.5%. Not applied where the source withholds small figures.',
      es: 'En un conteo con valor en cada municipio, los 78 valores suman el valor de Puerto Rico, con un margen de 0.5%. No se aplica donde la fuente oculta cifras pequeñas.' } },
  { id: 'not_negative', name: { en: 'Counts are not negative', es: 'Los conteos no son negativos' },
    what: { en: 'No count is below zero.', es: 'Ningún conteo es menor que cero.' } },
  { id: 'share_range', name: { en: 'Percentages are between 0 and 100', es: 'Los porcentajes están entre 0 y 100' },
    what: { en: 'A percentage of a whole is between 0 and 100. Changes and differences, which can be negative or larger than 100, are left out.',
      es: 'Un porcentaje de un total está entre 0 y 100. Se excluyen los cambios y las diferencias, que pueden ser negativos o mayores que 100.' } },
  { id: 'numbers', name: { en: 'Every value is a number', es: 'Cada valor es un número' },
    what: { en: 'Every value is a number or blank: no text, and nothing infinite.', es: 'Cada valor es un número o está en blanco: ni texto ni infinitos.' } },
  { id: 'years', name: { en: 'Years are in range', es: 'Los años están en el rango' },
    what: { en: 'Every year is from 1800 to the year of the build.', es: 'Cada año está entre 1800 y el año de la compilación.' } },
  { id: 'island_value', name: { en: 'Puerto Rico has a value', es: 'Puerto Rico tiene un valor' },
    what: { en: 'A year with values for municipios has a value for Puerto Rico too, unless the dataset has none by design or the source withholds it.',
      es: 'Un año con valores por municipio tiene también un valor para Puerto Rico, salvo que el conjunto de datos no lo tenga por diseño o la fuente lo oculte.' } },
  { id: 'copied_year', name: { en: 'No year is a copy of the year before', es: 'Ningún año es copia del anterior' },
    what: { en: 'No year has exactly the same value as the year before in all 79 places (when at least 20 municipios are not zero).',
      es: 'Ningún año tiene exactamente el mismo valor que el año anterior en los 79 lugares (cuando al menos 20 municipios no son cero).' } },
  { id: 'jumps', name: { en: 'No sudden jumps', es: 'Sin saltos repentinos' },
    what: { en: 'No count in a municipio grows or falls to a fifth or less, or five times or more, from one year to the next (when it is at least 100 in one of the two years).',
      es: 'Ningún conteo de un municipio sube o baja a la quinta parte o menos, o a cinco veces o más, de un año al siguiente (cuando es al menos 100 en uno de los dos años).' } },
  { id: 'type_words', name: { en: 'Highest values and averages are not added up', es: 'Los máximos y los promedios no se suman' },
    what: { en: 'A figure named as a highest value, a median, an average or a rate is not marked as a count or a total, which the map adds up across places.',
      es: 'Una cifra que se nombra como un máximo, una mediana, un promedio o una tasa no está marcada como conteo o total, que el mapa suma entre lugares.' } },
];

const num = (v) => typeof v === 'number' && isFinite(v);
const readJson = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));

/** The engine with every dataset the map loads, as the map loads them. */
function load(root = ROOT) {
  globalThis.fmt = globalThis.fmt || ((n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }));
  const core = (n) => require(path.join(root, 'site', 'js', 'core', n + '.js'));
  const data = (f) => readJson(path.join(root, 'site', 'data', f));
  const engine = core('engine'), datasets = core('datasets');
  const E = engine.create(), docs = {};
  for (const f of datasets.FILES) { try { docs[f.name] = data(f.file); } catch (e) { docs[f.name] = null; } }
  const meta = data('meta.json'), year = +String(meta.generated_at || '').slice(0, 4) || new Date().getFullYear();
  datasets.apply(E, docs, data('municipalities.json'), year);
  return { E, year };
}

/** Every flag: { rule, key, period, detail }. A period is a year ("2019") or two years ("2018-2019"). */
function flags(E, buildYear) {
  const out = [], PR = E.geo.pr, add = (rule, d, period, detail) => out.push({ rule, key: d.key, period: String(period), detail });
  for (const d of E.list()) {
    if ((d.type === 'count' || d.type === 'total$') && WORDS.test((d.label || '').replace(/E-Rate/g, ''))) add('type_words', d, 'all', `typed ${d.type}: "${d.label}"`);
    let prev = null, prevY = null;
    for (const y of d.ys || []) {
      const a = d.years[y]; if (!Array.isArray(a)) continue;
      if (y < FIRST_YEAR || y > buildYear) add('years', d, y, `year ${y}`);
      const bad = a.filter(v => v != null && !num(v)); if (bad.length) add('numbers', d, y, `${bad.length} values, such as ${JSON.stringify(bad.slice(0, 3))}`);
      const m = a.slice(0, PR), isl = a[PR];
      if (d.type === 'count') {
        const n = m.filter(v => num(v) && v < 0).length + (num(isl) && isl < 0 ? 1 : 0);
        if (n) add('not_negative', d, y, `${n} places below zero`);
      }
      if (d.unit === '%' && !d.diverging && !CHANGE.test(d.key + ' ' + (d.label || ''))) {
        const o = a.filter(v => num(v) && (v < 0 || v > 100));
        if (o.length) add('share_range', d, y, `${o.length} values outside 0-100, such as ${o.slice(0, 3).map(v => +v.toFixed(2)).join(', ')}`);
      }
      if (!d.noIsland && !d.withheld && m.some(num) && !num(isl)) add('island_value', d, y, 'municipio values, no Puerto Rico value');
      if (d.type === 'count' && !d.prPartial && !d.noIsland && !d.withheld && m.every(num) && num(isl) && isl !== 0) {
        const s = m.reduce((p, v) => p + v, 0), r = (s - isl) / isl;
        if (Math.abs(r) > SHARE) add('adds_up', d, y, `municipios add up to ${Math.round(s)}, Puerto Rico ${Math.round(isl)} (${(r * 100).toFixed(1)}%)`);
      }
      if (prev && !d.static && m.filter(v => num(v) && v !== 0).length >= SAME_MIN && a.every((v, i) => v === prev[i])) add('copied_year', d, `${prevY}-${y}`, `${y} has the values of ${prevY} in all ${a.length} places`);
      if (prev && d.type === 'count') {
        const hit = [];
        for (let i = 0; i < PR; i++) {
          const p = prev[i], v = a[i];
          if (num(p) && num(v) && Math.max(p, v) >= JUMP_FLOOR && Math.min(p, v) > 0 && Math.max(p, v) / Math.min(p, v) >= JUMP) hit.push(`${E.geo.names[i]} ${fmt(p)} to ${fmt(v)}`);
        }
        if (hit.length) add('jumps', d, `${prevY}-${y}`, `${hit.length} municipios: ${hit.slice(0, 3).join('; ')}${hit.length > 3 ? '…' : ''}`);
      }
      prev = a; prevY = y;
    }
  }
  return out;
}

/** Spanish labels of the datasets, from the translation sources (keyed by the English label). */
function spanishLabels(root = ROOT) {
  const es = {}, dir = path.join(root, 'i18n_src', 'es');
  const files = fs.readdirSync(dir).filter(f => f.endsWith('.json')).sort((a, b) => (b.startsWith('labels') - a.startsWith('labels')) || a.localeCompare(b));
  for (const f of files) {
    let d; try { d = readJson(path.join(dir, f)); } catch (e) { continue; }
    if (d && typeof d === 'object' && !Array.isArray(d)) for (const [k, v] of Object.entries(d)) if (typeof v === 'string' && !(k in es)) es[k] = v;
  }
  try { for (const [k, v] of Object.entries(readJson(path.join(root, 'dictionary_src', 'es', 'labels.json')))) if (typeof v === 'string' && !(k in es)) es[k] = v; } catch (e) { /* optional */ }
  return es;
}

/** Flags against the explanations: { explained: [...], unexplained: [...], stale: [...] }. */
function review(found, exceptions) {
  const ex = exceptions.map(x => ({ ...x, used: new Set() }));
  const match = (f) => ex.find(x => x.rule === f.rule && x.key === f.key && (x.periods === 'all' || (Array.isArray(x.periods) && x.periods.includes(f.period))));
  const explained = [], unexplained = [];
  for (const f of found) { const x = match(f); if (x) { x.used.add(f.period); explained.push({ ...f, x }); } else unexplained.push(f); }
  const stale = [];
  for (const x of ex) {
    if (!x.used.size) stale.push(`${x.rule} ${x.key}: no flag left to explain`);
    else if (Array.isArray(x.periods)) for (const p of x.periods) if (!x.used.has(p)) stale.push(`${x.rule} ${x.key} ${p}: no flag in this period`);
  }
  return { explained, unexplained, stale };
}

/** What data_checks.json holds, without its date. */
function results(E, found, exceptions, es) {
  const { explained, unexplained } = review(found, exceptions);
  const group = new Map();
  for (const f of [...explained, ...unexplained]) {
    const id = f.rule + '|' + f.key, g = group.get(id) || { rule: f.rule, key: f.key, periods: [], x: f.x || null };
    if (f.period !== 'all') g.periods.push(f.period); group.set(id, g);
  }
  const order = new Map(RULES.map((r, i) => [r.id, i]));
  const items = [...group.values()].sort((a, b) => order.get(a.rule) - order.get(b.rule) || a.key.localeCompare(b.key)).map(g => {
    const v = E.V[g.key] || {}, en = v.label || g.key;
    return { rule: g.rule, key: g.key, label: { en, es: es[en] || en }, doc: v.dictId || null, periods: g.periods, status: g.x ? g.x.status || 'explained' : 'new',
      reason: g.x ? g.x.reason : null, checked: g.x ? g.x.checked : null, date: g.x ? g.x.date || null : null };
  });
  const L = E.list();
  return {
    series: L.length, places: E.geo.pr + 1,
    rules: RULES.map(r => { const of = items.filter(i => i.rule === r.id); return { ...r, datasets: of.length, explained: of.filter(i => i.status === 'explained').length, to_fix: of.filter(i => i.status === 'to_fix').length, new: of.filter(i => i.status === 'new').length }; }),
    flags: items,
  };
}

const today = () => new Date(Date.now() - 4 * 3600e3).toISOString().slice(0, 10);   // Puerto Rico (UTC-4, no daylight saving time)
const ABOUT = 'Written by node tests/data_checks.js (decision 122; docs/data-management.md, "Data checks", "Facts from the source" and "Monthly spot check"). The consistency rules, the number of series checked and every flag the rules raise, with the reason a person recorded in dictionary_src/audit_exceptions.json; and the facts from the source (dictionary_src/facts.json, tests/facts.js): how many agree, and how many series of each topic have facts (the list of facts is data_facts.json); the latest month of the spot check (dictionary_src/spot_checks, tests/spot_check.js); and the public list of corrections (dictionary_src/corrections.json). "changed" is the date the results last changed. A flag without a reason stops a change until it is fixed or explained; a fact that disagrees stops a change and the publishing of the site.';

function build(root = ROOT) {
  const { E, year } = load(root);
  // a year is in range up to the year of the last full build or the current year in Puerto Rico, whichever is later: a snapshot that a nightly job
  // rebuilds (transit exposure, the climb on the walk to a stop) takes the year of the day it runs, so on 1 January it is newer than the last full build
  // (found 2027-01-01). The build year itself still dates the other snapshots (datasets.apply), so it is not moved.
  const found = flags(E, Math.max(year, +today().slice(0, 4)));
  const exc = readJson(EXCEPTIONS).exceptions, es = spanishLabels(root);
  const FX = require(path.join(__dirname, 'facts.js')), checked = FX.check(E, root);   // step 2: facts from the source
  const SC = require(path.join(__dirname, 'spot_check.js'));   // step 3: the monthly spot check
  const { list, ...fx } = FX.results(E, checked, es, readJson(path.join(root, 'dictionary_src', 'facts.json')), root);
  const res = { ...results(E, found, exc, es), facts: fx, spot: SC.results(E, es, root), corrections: readJson(path.join(root, 'dictionary_src', 'corrections.json')).corrections };
  return { E, found, exc, rev: review(found, exc), res, checked, factList: { list } };
}

function current(file = OUT) { try { return readJson(file); } catch (e) { return null; } }
const currentFacts = () => current(OUT_FACTS);
const ABOUT_FACTS = 'Written by node tests/data_checks.js (decision 122, steps 2 and 4; docs/data-management.md, "Facts from the source"). Every fact from the source (dictionary_src/facts.json) with its topic, the published value and whether it agrees; data_checks.json has the count by topic. The Data management page reads this file when its list of facts is opened. "changed" is the date the list last changed.';
const same = (a, b) => { if (!a || !b) return false; const { about: _a, changed: _c, ...x } = a, { about: _b, changed: _d, ...y } = b; return JSON.stringify(x) === JSON.stringify(y); };

function main(argv) {
  const { found, rev, res, checked, factList } = build();
  if (argv.includes('--list')) {
    for (const f of found) console.log(`${rev.unexplained.includes(f) ? 'NEW ' : '    '}${f.rule.padEnd(13)} ${f.key.padEnd(28)} ${f.period.padEnd(10)} ${f.detail}`);
    console.log(`\n${res.series} series, ${found.length} flags, ${rev.unexplained.length} not explained, ${rev.stale.length} explanations that match no flag`);
    return 0;
  }
  const old = current(), oldFacts = currentFacts();
  if (argv.includes('--check')) {
    const P = [];
    for (const f of rev.unexplained) P.push(`not explained: ${f.rule} ${f.key} ${f.period} (${f.detail})`);
    for (const s of rev.stale) P.push(`explanation to remove or correct in dictionary_src/audit_exceptions.json: ${s}`);
    for (const { f, v } of checked.filter(x => !x.ok)) P.push(`fact from the source disagrees: ${f.id} (node tests/facts.js --list; published ${v})`);
    { const SC = require(path.join(__dirname, 'spot_check.js')); for (const m of SC.months(ROOT)) for (const p of SC.lint(JSON.parse(fs.readFileSync(path.join(ROOT, 'dictionary_src', 'spot_checks', `${m}.json`), 'utf8')), m)) P.push(`spot check: ${p}`); }
    P.push(...lintCorrections(res.corrections));
    if (!same(old, res)) P.push('site/data/data_checks.json is not current: run node tests/data_checks.js and commit what it writes');
    if (!same(oldFacts, factList)) P.push('site/data/data_facts.json is not current: run node tests/data_checks.js and commit what it writes');
    if (P.length) { console.error(`data checks: ${P.length} problem(s)\n  ` + P.join('\n  ') + '\nA new flag is fixed in the data, or explained in dictionary_src/audit_exceptions.json with what was checked (docs/data-management.md, "Data checks").'); return 1; }
    console.log(`data checks: ${res.series} series, ${found.length} flags, all explained; ${res.facts.facts} facts from the source, all agree; data_checks.json is current`);
    return 0;
  }
  if (!same(oldFacts, factList)) { fs.writeFileSync(OUT_FACTS, JSON.stringify({ about: ABOUT_FACTS, changed: today(), ...factList }, null, 1) + '\n'); console.log(`data_facts.json: written (${factList.list.length} facts)`); }
  if (same(old, res)) { console.log(`data_checks.json: unchanged (${res.series} series, ${found.length} flags, ${rev.unexplained.length} not explained)`); return 0; }
  const doc = { about: ABOUT, changed: today(), ...res };
  fs.writeFileSync(OUT, JSON.stringify(doc, null, 1) + '\n');
  console.log(`data_checks.json: written (${res.series} series, ${found.length} flags, ${rev.unexplained.length} not explained)`);
  return 0;
}

/** Problems with the list of corrections (dictionary_src/corrections.json): a date, the texts in both languages, the change that fixed it, oldest first. */
function lintCorrections(list) {
  const P = [], CHANGE = /^https:\/\/github\.com\/Foundation-for-Puerto-Rico\/pr-data-observatory\/(pull|issues)\/\d+$/;
  list.forEach((c, i) => {
    const id = `correction ${i + 1} (${c.date})`;
    if (!/^\d{4}-\d{2}-\d{2}$/.test(c.date || '')) P.push(`${id}: a date, YYYY-MM-DD`);
    if (i && c.date < list[i - 1].date) P.push(`${id}: the list goes oldest first`);
    for (const k of ['label', 'was', 'now', 'found']) if (!(c[k] && c[k].en && c[k].es)) P.push(`${id}: "${k}" in English and Spanish`);
    if (!CHANGE.test(c.change || '')) P.push(`${id}: "change" links the pull request or issue that fixed it`);
  });
  return P;
}

module.exports = { lintCorrections, RULES, load, flags, review, results, build, same, current, currentFacts, spanishLabels };
if (require.main === module) process.exitCode = main(process.argv.slice(2));
