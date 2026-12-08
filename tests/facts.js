// Facts from the source (decision 122, step 2; docs/data-management.md, "Facts from the source"). Each fact in dictionary_src/facts.json is a figure a
// publisher states, with its link; this compares it with the published file. A fact that disagrees fails node --test (tests/data_checks.test.js), so a
// change cannot be merged, and fails the publish workflow (.github/workflows/pages.yml), so the site is not published, until a person decides whether the
// file or the fact is wrong. Run: node tests/facts.js [--check | --list]
'use strict';
const path = require('path'), fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const FACTS = path.join(ROOT, 'dictionary_src', 'facts.json');
const readJson = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const num = (v) => typeof v === 'number' && isFinite(v);

/** The published value a fact points at, or undefined. series: the map engine's dataset (at.level names a finer level, such as barrio, for a dataset
 *  published only there; at.place is then that area's GEOID); file: an item of a file of site/data. */
function published(at, E, root = ROOT, files = {}) {
  if (at.series && at.level && at.level !== 'municipio') {
    const s = E.series({ key: at.series }, Number(at.year), at.level), i = s ? s.ids.indexOf(String(at.place)) : -1;
    return i >= 0 ? s.values[i] : undefined;
  }
  if (at.series) {
    const d = E.V[at.series], i = String(at.place) === '72' ? E.geo.pr : E.geo.ids.indexOf(String(at.place));
    return d && i >= 0 ? ((d.years || {})[at.year] || [])[i] : undefined;
  }
  const doc = files[at.file] = files[at.file] || readJson(path.join(root, 'site', 'data', at.file));
  const list = at.list ? at.list.split('.').reduce((o, k) => o && o[k], doc) : doc;
  if (!Array.isArray(list)) return undefined;
  const hit = list.filter(x => Object.entries(at.find || {}).every(([k, v]) => x && x[k] === v));
  if (hit.length !== 1) return undefined;   // a fact points at one item, never the first of several
  return String(at.field).split('.').reduce((o, k) => o == null ? o : o[k], hit[0]);
}

/** Whether a published value agrees with a fact: exactly by default; tol {abs}, {rel} or a range {min, max} for a source that gives a bound. */
function agrees(fact, v) {
  if (!num(v)) return false;
  const t = fact.tol || {};
  if ('min' in t || 'max' in t) return (!('min' in t) || v >= t.min) && (!('max' in t) || v <= t.max);
  const d = Math.abs(v - fact.value);
  if ('rel' in t) return d <= t.rel * Math.abs(fact.value);
  return d <= (t.abs || 0) + 1e-9;
}

/** Every fact with the published value and whether it agrees. */
function check(E, root = ROOT, facts = readJson(FACTS).facts) {
  const files = {};
  return facts.map(f => { let v; try { v = published(f.at, E, root, files); } catch (e) { v = undefined; } return { f, v, ok: agrees(f, v) }; });
}

/** Problems with the facts file itself: ids repeated, a fact with no source, link, date, value or both languages. */
function lint(facts) {
  const P = [], seen = new Set();
  for (const f of facts) {
    if (seen.has(f.id)) P.push(`${f.id}: id used twice`); seen.add(f.id);
    if (!f.at || !(f.at.series || f.at.file)) P.push(`${f.id}: no "at"`);
    if (!('value' in f) && !(f.tol && ('min' in f.tol || 'max' in f.tol))) P.push(`${f.id}: no value`);
    if (!f.source || !/^https:\/\//.test(f.source.url || '') || !f.source.name) P.push(`${f.id}: the source needs a name and an https link`);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(f.read || '')) P.push(`${f.id}: no date read`);
    if (!f.says || !f.says.en || !f.says.es) P.push(`${f.id}: what the source says, in English and Spanish`);
    if (f.at && f.at.file && !(f.label && f.label.en && f.label.es)) P.push(`${f.id}: a fact on a file needs a label in English and Spanish`);
    if (f.at && f.at.level && f.at.level !== 'municipio' && !f.at.name) P.push(`${f.id}: a fact on a ${f.at.level} needs the area's name (at.name)`);
  }
  return P;
}

/** Problems with the rest of the file: a series said to have no published figure needs the reason in both languages and no facts of its own; a
 *  finished topic has a date. */
function lintDoc(doc) {
  const P = lint(doc.facts), withFacts = new Set(doc.facts.map(f => f.at.series).filter(Boolean));
  for (const x of doc.no_figure || []) {
    if (!Array.isArray(x.series) || !x.series.length) P.push('no_figure: an entry without series');
    if (!x.why || !x.why.en || !x.why.es || !x.label || !x.label.en || !x.label.es) P.push(`no_figure ${x.series}: a label and the reason, in English and Spanish`);
    for (const k of x.series || []) if (withFacts.has(k)) P.push(`no_figure ${k}: it has facts; take it off the list`);
  }
  for (const [k, d] of Object.entries(doc.topics_done || {})) if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) P.push(`topics_done ${k}: a date`);
  return P;
}

/** The dictionary entries by id, and each series' topic: the top domain of its dictionary entry (dictionary_src/domains.json), or of its group's old
 *  name for a series without an entry (the tourism listings). */
function topicOf(E, root = ROOT) {
  const ents = {}, dir = path.join(root, 'dictionary_src', 'entries');
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.json'))) {
    const d = readJson(path.join(dir, f));
    for (const e of Array.isArray(d) ? d : (d.entries || [d])) if (e && e.id) ents[e.id] = e;
  }
  const D = readJson(path.join(root, 'dictionary_src', 'domains.json')), top = (id) => String(id || '').split('.')[0] || null;
  const bySeries = (k) => { const d = E.V[k] || {}, e = ents[d.dictId]; return top(e ? e.domain : D.legacy_names[d.group]); };
  const byDoc = (id) => top((ents[id] || {}).domain || id);
  return { bySeries, byDoc, domains: D.domains.filter(d => !d.parent && !String(d.id).startsWith('system')).sort((a, b) => a.order - b.order) };
}

/** Facts by topic (step 4): for each topic, the series the map loads, those with two facts or more, those no publisher states (doc.no_figure, with the
 *  reason) and the date the topic was finished (doc.topics_done). A finished topic has every series covered (tests/facts.test.js). */
function coverage(E, doc = readJson(FACTS), root = ROOT, tp = topicOf(E, root)) {
  const n = {}, none = new Set((doc.no_figure || []).flatMap(x => x.series));
  for (const f of doc.facts) if (f.at.series) n[f.at.series] = (n[f.at.series] || 0) + 1;
  return tp.domains.map(d => {
    const series = Object.keys(E.V).filter(k => tp.bySeries(k) === d.id);
    const covered = series.filter(k => (n[k] || 0) >= 2), noFig = series.filter(k => none.has(k) && !((n[k] || 0) >= 2));
    return { id: d.id, name: d.name, series: series.length, facts: covered.length, no_figure: noFig.length,
      missing: series.filter(k => !covered.includes(k) && !noFig.includes(k)), done: (doc.topics_done || {})[d.id] || null };
  });
}

/** The facts as the Data management page shows them. */
function results(E, checked, es = {}, doc = readJson(FACTS), root = ROOT) {
  const PR = E.geo.pr, tp = topicOf(E, root);
  const facts = checked.map(({ f, v, ok }) => {
    const d = f.at.series ? E.V[f.at.series] || {} : {}, en = f.label ? f.label.en : d.label || f.at.series;
    const i = f.at.series ? (String(f.at.place) === '72' ? PR : E.geo.ids.indexOf(String(f.at.place))) : -1;
    const place = f.at.series ? (f.at.level && f.at.level !== 'municipio' ? f.at.name : i === PR ? 'Puerto Rico' : E.geo.names[i]) : null;
    return { id: f.id, topic: f.at.series ? tp.bySeries(f.at.series) : tp.byDoc(f.doc), label: f.label || { en, es: es[en] || en }, doc: f.doc || d.dictId || null, place, year: f.at.year || null,
      value: 'value' in f ? f.value : null, tol: f.tol || null, unit: f.unit || d.unit || '', published: num(v) ? v : null, ok,
      says: f.says, source: f.source, read: f.read };
  });
  const cov = coverage(E, doc, root, tp), none = (doc.no_figure || []).map(x => ({ label: x.label || null, series: x.series, labels: x.series.map(k => { const en = (E.V[k] || {}).label || k; return { en, es: es[en] || en }; }), why: x.why }));
  return { facts: facts.length, agree: facts.filter(x => x.ok).length, topics: cov.map(({ missing, ...c }) => c), no_figure: none, list: facts };
}

function main(argv) {
  const DC = require(path.join(__dirname, 'data_checks.js'));
  const { E } = DC.load(), doc = readJson(FACTS), facts = doc.facts, checked = check(E, ROOT, facts), bad = checked.filter(x => !x.ok), P = lintDoc(doc);
  for (const t of coverage(E, doc)) if (t.done && t.missing.length) P.push(`topic ${t.id} is marked done on ${t.done}, but ${t.missing.length} series have fewer than two facts and no reason: ${t.missing.join(', ')}`);
  if (argv.includes('--topics')) for (const t of coverage(E, doc)) console.log(`${t.id.padEnd(16)} ${String(t.series).padStart(4)} series, ${String(t.facts).padStart(4)} with facts, ${String(t.no_figure).padStart(3)} no published figure${t.done ? ', done ' + t.done : ''}`);
  if (argv.includes('--list')) for (const { f, v, ok } of checked) console.log(`${ok ? '   ' : 'NO '} ${f.id.padEnd(30)} source ${JSON.stringify(f.tol || f.value).padEnd(24)} published ${v}`);
  for (const { f, v } of bad) P.push(`${f.id}: the source says ${JSON.stringify(f.tol && ('min' in f.tol || 'max' in f.tol) ? f.tol : f.value)}, the published file has ${v === undefined ? 'nothing there' : v} (${f.source.url})`);
  if (P.length) { console.error(`facts from the source: ${P.length} problem(s)\n  ${P.join('\n  ')}\nDecide whether the file or the fact is wrong: fix the data, or correct the fact in dictionary_src/facts.json with a new date read.`); return 1; }
  console.log(`facts from the source: ${checked.length} facts, all agree with the published files`);
  return 0;
}

module.exports = { FACTS, published, agrees, check, lint, lintDoc, topicOf, coverage, results };
if (require.main === module) process.exitCode = main(process.argv.slice(2));
