/* Data standards check (decision 135, step 2; docs/data-standards-plan-2026-12.md; docs/data-management.md, "Data standards").
   Measures the twelve rules of the plan on every published JSON and GeoJSON file of the data contract (dictionary_src/datasets.json), on every
   series the map's engine loads, on the contract's records and on the source records. Each rule has one test and one unit (files, series, records).
     node tests/data_standards.js           write site/data/data_standards.json (the Data management page reads it)
     node tests/data_standards.js --check   exit 1 when a file breaks a rule without a stated reason, a reason matches nothing, or data_standards.json is not current
     node tests/data_standards.js --list    print every file that breaks a rule, with what was found
   Two kinds of rule:
     checked   the standard exists today. What breaks it is an exception: it is listed in dictionary_src/standards_exceptions.json with its reason in
               English and Spanish, and only what is not listed stops a change. A listed item that no longer breaks the rule must leave the list.
               An item is "file: part" (the field, the date key, the code); "*: part" stands for that part in any file. A group with "ok": true holds
               what a person reviewed and found not to break the rule (a district that carries a town's name), with a note for the next maintainer.
     counted   the field the rule needs does not exist yet (the kind of dollars, the boundary year, a list of units). The check counts
               how many series or records have it, and stops nothing. The step of the plan that adds the field turns the rule into a checked one.
   data_standards.json changes only when a result changes (a count, an exception, a reason): "changed" is then today's date (Puerto Rico). No value of a
   dataset is written there, so a refreshed figure leaves it as it is. */
'use strict';
const path = require('path'), fs = require('fs');

const ROOT = path.resolve(__dirname, '..');
const OUT = path.join(ROOT, 'site', 'data', 'data_standards.json');
const COUNTS = path.join(ROOT, 'site', 'data', 'series_counts.json');   // what each series of the map counts (rule 12, step 8 of the plan): the legend says when two layers count different things
const EXCEPTIONS = path.join(ROOT, 'dictionary_src', 'standards_exceptions.json');

const SHARE = 0.9, MIN_ROWS = 5, MIN_LIST = 10;   // a field names (or codes) a municipio when 9 in 10 of its values do, over at least 5 rows; a list or the keys of an object, over at least 10
const MAX_DECIMALS = 6;                            // RFC 7946, section 11.2: six decimals are about 10 centimeters
const ACS_CODES = new Set([-222222222, -333333333, -555555555, -666666666, -888888888, -999999999]);   // the American Community Survey's codes for "no estimate"
const NINES = new Set([9999, 99999, 999999, 9999999, -999, -9999]), NINES_MIN = 10;                       // a number made of nines is a code when it repeats: a real value rarely does
const DATE_KEYS = /^(built|generated_at|generated|snapshot_built|updated|as_of|asof|vintage|accessed|retrieved|release)$/;
const ISO_DATE = /^\d{4}(-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01])(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?)?)?$/;       // YYYY, YYYY-MM, YYYY-MM-DD, or a date and time (ISO 8601)
const FIELD_NAME = /^[a-z][a-z0-9]*(_[a-z0-9]+)*$/;
const CENSUS_LEVELS = new Set(['municipio', 'barrio', 'tract', 'block-group', 'block']);
const BOUNDARY_YEAR = 2020;   // the areas of the crosswalk (contract.py BOUNDARY_YEAR)
const GEOID_LENGTHS = new Set([5, 10, 11, 12, 15]);                                                        // county, county subdivision, tract, block group, block
const VALUE_TYPES = new Set(['count', 'rate', 'total$', 'level$', 'ratio', 'level']);
const PROSE = new Set(['notes', 'note', 'about']);   // text for readers at any depth: a list of names there is for reading, not for joining

/** The twelve rules, in the order of the plan. "checked" rules can stop a change; the others are counted until their field exists. */
const RULES = [
  { id: 'places', unit: 'files', checked: true,
    name: { en: 'Places are joined by code', es: 'Los lugares se unen por código' },
    what: { en: 'A file that names municipios also carries their Census code (GEOID), as text.', es: 'Un archivo que nombra municipios lleva también su código del Censo (GEOID), como texto.' } },
  { id: 'boundaries', unit: 'records', checked: true,   // required since step 5 of the plan: contract.py stops a record without it
    name: { en: 'Boundaries have a year', es: 'Los límites tienen un año' },
    what: { en: 'The record of a file with Census areas states the year of its boundaries (2020, the areas of the geography crosswalk). Each conversion between areas is listed with its tests (dictionary_src/conversions.json).',
      es: 'El registro de un archivo con áreas del Censo indica el año de sus límites (2020, las áreas de la tabla de correspondencia geográfica). Cada conversión entre áreas está en una lista, con sus pruebas (dictionary_src/conversions.json).' } },
  { id: 'period', unit: 'series', checked: true,   // required since step 3 of the plan: Core.time.faults (site/js/core/time.js) says what a series lacks
    name: { en: 'Each figure states its kind of period', es: 'Cada cifra indica su tipo de período' },
    what: { en: 'A series states its time type: a year, a survey window, a date in each year, an event or a snapshot. When its periods are named by a year it also states the kind of year: calendar, Puerto Rico fiscal (July to June), federal fiscal (October to September) or school. A snapshot states its date.',
      es: 'Una serie indica su tipo de tiempo: un año, una ventana de encuesta, una fecha de cada año, un evento o un corte. Cuando sus períodos se nombran por un año, indica también el tipo de año: natural, fiscal de Puerto Rico (julio a junio), fiscal federal (octubre a septiembre) o escolar. Un corte indica su fecha.' } },
  { id: 'dates', unit: 'files', checked: true,
    name: { en: 'Dates are written one way', es: 'Las fechas se escriben de una sola manera' },
    what: { en: 'The dates at the top of a file (when it was built, the date it refers to) are written year, month, day (ISO 8601): 2026-12-11, 2026-12 or 2026. The date a file refers to is in the field as_of.', es: 'Las fechas al inicio de un archivo (cuándo se compiló, la fecha a la que se refiere) se escriben año, mes, día (ISO 8601): 2026-12-11, 2026-12 o 2026. La fecha a la que se refiere un archivo está en el campo as_of.' } },
  { id: 'units', unit: 'series', checked: true,
    name: { en: 'A count says what it counts', es: 'Un conteo dice qué cuenta' },
    what: { en: 'Every series points to a unit of the one list of units (dictionary_src/units.json), through its dictionary entry. A count names what it counts: people, jobs, housing units.', es: 'Cada serie apunta a una unidad de la lista única de unidades (dictionary_src/units.json), por medio de su entrada del diccionario. Un conteo nombra lo que cuenta: personas, empleos, unidades de vivienda.' } },
  { id: 'dollars', unit: 'series', checked: true,
    name: { en: 'Dollar figures say which dollars', es: 'Las cifras en dólares dicen qué dólares son' },
    what: { en: 'A dollar series says which dollars its figures are: dollars of each year as reported, dollars of the last year of a survey window, or another kind the list of units names.', es: 'Una serie en dólares indica qué dólares son sus cifras: dólares de cada año según se informaron, dólares del último año de una ventana de encuesta, u otro tipo que nombra la lista de unidades.' } },
  { id: 'value_type', unit: 'series', checked: true,
    name: { en: 'Each figure has a value type', es: 'Cada cifra tiene un tipo de valor' },
    what: { en: 'A series is a count, a rate, a dollar total, a dollar level, a ratio or a level. The type decides whether the map may add it up across places.', es: 'Una serie es un conteo, una tasa, un total en dólares, un nivel en dólares, una razón o un nivel. El tipo decide si el mapa puede sumarla entre lugares.' } },
  { id: 'missing', unit: 'files', checked: true,
    name: { en: 'Missing values are blank, not a code', es: 'Los valores faltantes están en blanco, no son un código' },
    what: { en: 'No file holds a code among its numbers: not a survey code for "no estimate", and not a number made of nines that repeats. A blank or a special value takes a status from one list, matched to the international SDMX codes.', es: 'Ningún archivo guarda un código entre sus números: ni un código de encuesta para "sin estimado", ni un número hecho de nueves que se repite. Un valor en blanco o especial lleva un estado de una sola lista, alineada con los códigos internacionales SDMX.' } },
  { id: 'classes', unit: 'lists', checked: true,
    name: { en: 'Lists of classes name their revision', es: 'Las listas de clases indican su revisión' },
    what: { en: 'A list of classes (industry sectors, causes of death, flood zones, land uses) names its source and its revision, and says where the source states it. The register of lists names the files and fields that hold each one.', es: 'Una lista de clases (sectores de industria, causas de muerte, zonas de inundación, usos del terreno) indica su fuente y su revisión, y dónde la fuente la declara. El registro de listas indica los archivos y campos que contienen cada una.' } },
  { id: 'formats', unit: 'files', checked: true,
    name: { en: 'Files use standard formats', es: 'Los archivos usan formatos estándar' },
    what: { en: 'Field names are lower case with underscores. Map files use the standard reference system (WGS 84), longitude before latitude, with no more than six decimals.', es: 'Los nombres de los campos van en minúsculas con guiones bajos. Los archivos de mapa usan el sistema de referencia estándar (WGS 84), longitud antes que latitud, con seis decimales como máximo.' } },
  { id: 'description', unit: 'files', checked: true,   // required since step 9 of the plan: header.py, headerFaults below
    name: { en: 'Files describe themselves', es: 'Los archivos se describen a sí mismos' },
    what: { en: 'A file states at its top when it was built and its sources.', es: 'Un archivo indica al inicio cuándo se compiló y cuáles son sus fuentes.' } },
  { id: 'comparability', unit: 'subjects', checked: true,   // required since step 8 of the plan: dictionary_src/comparisons.json, compareFaults below
    name: { en: 'Sources say how they differ', es: 'Las fuentes dicen en qué difieren' },
    what: { en: 'Where two or more sources measure the same subject (residents, jobs, housing units, income, public money), the dictionary says what differs and which one the observatory uses for what. Each of those sources says which body has the authority over the figure and the path it took (its lineage), and the entries that hold the figures link to the subject.',
      es: 'Cuando dos o más fuentes miden un mismo tema (residentes, empleos, viviendas, ingreso, dinero público), el diccionario dice en qué difieren y cuál usa el observatorio para qué. Cada una de esas fuentes indica qué organismo tiene la autoridad sobre la cifra y el camino que siguió (su linaje), y las entradas que contienen las cifras enlazan al tema.' } },
];

const readJson = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const plain = (o) => o !== null && typeof o === 'object' && !Array.isArray(o);
/** A name as it is compared: lower case, no accents, no "Municipio" after it. */
const norm = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/\s+municipio$/, '').trim();
const decimals = (n) => { const s = String(n), e = s.indexOf('e-'); if (e > 0) return +s.slice(e + 2) + ((s.slice(0, e).split('.')[1] || '').length); const d = s.indexOf('.'); return d < 0 ? 0 : s.length - d - 1; };

/** What one parsed file holds, for the rules that read files. places: the municipio names and codes it carries.
    geo = { names: Set of normalized municipio names, ids: Set of their five-digit codes }. */
function inspect(doc, geo) {
  const out = { named: [], coded: 0, numeric: [], mixed: [], fields: new Set(), codes: new Map(), crs: null, max_decimals: 0, swapped: 0, geojson: false };
  const isName = (v) => typeof v === 'string' && v.length < 40 && geo.names.has(norm(v));
  const isCode = (v) => typeof v === 'string' && GEOID_LENGTHS.has(v.length) && geo.ids.has(v.slice(0, 5)) && /^\d+$/.test(v);
  const isNumCode = (v) => typeof v === 'number' && geo.ids.has(String(v));
  const tally = () => ({ n: 0, name: 0, code: 0, num: 0, lens: new Set() });
  const see = (t, v) => { if (v == null || v === '') return; t.n++; if (isName(v)) t.name++; else if (isCode(v)) { t.code++; t.lens.add(v.length); } else if (isNumCode(v)) t.num++; };
  /** One group of values that belong together (the fields of a list of records, the lists of one object): does it name municipios without their code? */
  const judge = (tallies, min, where) => {
    let named = null, coded = false;
    for (const [k, t] of tallies) {
      if (t.n < min) continue;
      if (t.code / t.n >= SHARE) { coded = true; out.coded++; if (t.lens.size > 1) out.mixed.push(`${where}${k}`); }
      else if (t.num / t.n >= SHARE) out.numeric.push(`${where}${k}`);
      else if (t.name / t.n >= SHARE) named = named || `${where}${k}`;
    }
    if (named && !coded) out.named.push(named);
  };
  const position = (c) => {   // one position of a geometry: [longitude, latitude]
    const x = c[0], y = c[1]; if (typeof x !== 'number' || typeof y !== 'number') return;
    const d = Math.max(decimals(x), decimals(y)); if (d > out.max_decimals) out.max_decimals = d;
    if (x >= 5 && x <= 60 && y <= -50 && y >= -130) out.swapped++;   // latitude first, for a place between the mainland and the Lesser Antilles
  };
  const coords = (c) => { if (!Array.isArray(c)) return; if (typeof c[0] === 'number') position(c); else for (const v of c) coords(v); };
  const number = (v) => { if (ACS_CODES.has(v) || NINES.has(v)) out.codes.set(v, (out.codes.get(v) || 0) + 1); };
  const walk = (o, where) => {
    if (typeof o === 'number') return number(o);
    if (Array.isArray(o)) {
      if (!o.length) return;
      const first = o.find(v => v != null);
      if (plain(first)) {                                             // a list of records, or the features of a GeoJSON file
        const feature = first.type === 'Feature' && 'geometry' in first, tallies = new Map();
        for (const row of o) {
          if (!plain(row)) continue;
          const rec = feature ? row.properties : row; if (!plain(rec)) continue;
          for (const k in rec) { if (!/^\d+$/.test(k)) out.fields.add(k); const v = rec[k]; if (typeof v === 'string' || typeof v === 'number') see(tallies.get(k) || tallies.set(k, tally()).get(k), v); }
        }
        judge(tallies, MIN_ROWS, where + '[].');
        for (const row of o) {
          if (!plain(row)) { walk(row, where + '[]'); continue; }
          if (feature) { if (row.geometry) coords(row.geometry.coordinates || (row.geometry.geometries || []).map(g => g.coordinates)); for (const k in row) if (k !== 'geometry') walk(row[k], where + '[].' + k); }
          else for (const k in row) walk(row[k], where + '[].' + k);
        }
        return;
      }
      if (Array.isArray(first) && o.some(r => Array.isArray(r) && r.some(v => typeof v === 'string'))) {   // rows as lists, with at least one text column
        const tallies = new Map();
        for (const row of o) if (Array.isArray(row)) row.forEach((v, i) => { if (typeof v === 'string' || typeof v === 'number') see(tallies.get(i) || tallies.set(i, tally()).get(i), v); });
        judge(tallies, MIN_ROWS, where + '[] column ');
      }
      for (const v of o) walk(v, where + '[]');
      return;
    }
    if (plain(o)) {
      const keys = Object.keys(o).filter(k => !PROSE.has(k)), tallies = new Map();
      if (keys.length >= MIN_LIST) { const t = tally(); for (const k of keys) see(t, k); if (t.name / t.n >= SHARE) { const inside = keys.some(k => plain(o[k]) && Object.values(o[k]).some(isCode)); if (!inside) out.named.push(`${where || 'the file'} (keys)`); else out.coded++; } }
      for (const k of keys) { const v = o[k]; if (Array.isArray(v) && v.length >= MIN_LIST && typeof v.find(x => x != null) !== 'object') { const t = tally(); for (const x of v) see(t, x); tallies.set(k, t); } }
      judge(tallies, MIN_LIST, where ? where + '.' : '');
      for (const k of keys) if (!PROSE.has(k)) walk(o[k], where ? where + '.' + k : k);
    }
  };
  if (plain(doc) && doc.type === 'FeatureCollection') { out.geojson = true; if (doc.crs) out.crs = JSON.stringify(doc.crs); }
  walk(doc, '');
  return out;
}

/** The dates at the top of a file that are not written as ISO 8601: [{ key, value }]. */
function badDates(doc) {
  if (!plain(doc)) return [];
  return Object.keys(doc).filter(k => DATE_KEYS.test(k) && (doc[k] === null || typeof doc[k] !== 'object') && doc[k] != null && !(typeof doc[k] === 'string' && ISO_DATE.test(doc[k]))).map(k => ({ key: k, value: doc[k] }));
}
/** What a series lacks for the standard on units, from its dictionary entry e: a unit of the list, and for a count what it counts. */
function unitFaults(d, e) {
  if (!e) return [{ part: 'dictionary entry', detail: 'no dictionary entry, so no unit of the list' }];
  if (!e.unit_id) return [{ part: 'unit', detail: `the unit "${e.unit || ''}" of ${e.id} points to nothing in the list of units` }];
  return ['count', 'per_100k', 'ratio'].includes(e.unit_id) && !e.counts ? [{ part: 'counts', detail: `${e.id} does not say what it counts` }] : [];
}
/** What the record of a file with Census areas lacks for the standard on boundaries: the year of its boundaries, which is that of the crosswalk. */
const boundaryFaults = (g) => g.boundary_year === BOUNDARY_YEAR ? [] : [{ part: 'boundary_year', detail: g.boundary_year == null ? 'no boundary year' : `boundaries of ${g.boundary_year}, not of ${BOUNDARY_YEAR}` }];
/** What a dollar series lacks for the standard on dollars, from its dictionary entry e: the kind of dollars. */
const dollarFaults = (e) => e && e.dollars ? [] : [{ part: 'dollars', detail: `${e ? e.id : 'no dictionary entry'}: no kind of dollars` }];
/** True when a file states the date of its data in `vintage` only: `as_of` is the one field for it (the old field may stay beside it). */
const vintageOnly = (doc) => plain(doc) && doc.vintage != null && typeof doc.vintage !== 'object' && doc.as_of == null;
/** The codes among a file's numbers: a survey code at any count, a number made of nines from NINES_MIN repeats. */
const codesFound = (codes) => [...codes].filter(([v, n]) => ACS_CODES.has(v) || n >= NINES_MIN).map(([v]) => v).sort((a, b) => a - b);
/** What a file breaks in the rule of formats: [{ part, detail }]. A field name is its own part; the rest are named in parentheses. */
function formatFaults(x) {
  const out = [...x.fields].filter(k => !FIELD_NAME.test(k)).sort().map(k => ({ part: k, detail: 'field name not lower case with underscores' }));
  if (x.crs && !/CRS84|4326/.test(x.crs)) out.push({ part: '(reference system)', detail: `declares another reference system: ${x.crs.slice(0, 80)}` });
  if (x.max_decimals > MAX_DECIMALS) out.push({ part: '(decimals)', detail: `coordinates with ${x.max_decimals} decimals` });
  if (x.swapped) out.push({ part: '(latitude first)', detail: `${x.swapped} positions with latitude first` });
  return out;
}
/** What a file breaks in the rule of places: [{ part, detail }], the part being where in the file. */
const placeFaults = (x) => [...new Set(x.named)].map(w => ({ part: w, detail: 'names municipios without their code' }))
  .concat([...new Set(x.numeric)].map(w => ({ part: `${w} (number)`, detail: 'the code is a number, not text' })), [...new Set(x.mixed)].map(w => ({ part: `${w} (lengths)`, detail: 'codes of more than one length in one field' })));

/** The engine with every series the map loads (tests/data_checks.js), and the 78 municipios' names and codes. */
function engine(root = ROOT) {
  const { E } = require(path.join(root, 'tests', 'data_checks.js')).load(root);
  const ids = E.geo.ids.filter(i => /^\d{5}$/.test(i)), names = E.geo.names.filter((n, i) => /^\d{5}$/.test(E.geo.ids[i]));
  return { E, geo: { ids: new Set(ids), names: new Set(names.map(norm)) } };
}

/** Every rule measured: { id: { of, met, units: [{ unit, faults: [{ part, detail }], only }] } }.
    A unit is a file or a series. For a checked rule, units holds the ones with a fault, and "met" comes after the review (review()), because a
    reviewed fault does not count. "only" marks a file that is in the rule's count only because of its faults (it carries no code). */
function measure(root = ROOT) {
  const { E, geo } = engine(root), dir = path.join(root, 'site', 'data'), time = require(path.join(root, 'site', 'js', 'core', 'time.js'));
  const records = readJson(path.join(root, 'dictionary_src', 'datasets.json')).datasets;
  const R = {}; for (const r of RULES) R[r.id] = { of: 0, met: 0, units: [] };
  const count = (id, ok) => { R[id].of++; if (ok) R[id].met++; };
  const check = (id, unit, faults, only) => { R[id].of++; if (faults.length) R[id].units.push({ unit, faults, only: !!only }); };
  let files = 0;
  for (const rec of records) {
    if (!/\.(geo)?json$/.test(rec.file)) continue;
    let doc; try { doc = readJson(path.join(dir, rec.file)); } catch (e) { check('formats', rec.file, [{ part: '(not JSON)', detail: `does not read as JSON (${e.message.slice(0, 60)})` }]); continue; }
    files++;
    check('dates', rec.file, [...badDates(doc).map(d => ({ part: d.key, detail: `${d.key}: ${JSON.stringify(d.value)}` })), ...(vintageOnly(doc) ? [{ part: 'as_of', detail: 'the date of its data is in vintage only, not in as_of' }] : [])]);
    if (/^system\.(docs|tools)/.test(rec.domains[0])) continue;       // the observatory's own lists (catalog, dictionary, registry, checks) are not datasets
    const x = inspect(doc, geo);
    const pf = placeFaults(x); if (pf.length || x.coded) check('places', rec.file, pf, !x.coded);
    check('missing', rec.file, codesFound(x.codes).map(c => ({ part: String(c), detail: `holds the code ${c}` })));
    check('formats', rec.file, formatFaults(x));
    check('description', rec.file, headerFaults(doc, rec));
  }
  for (const rec of records) {
    const g = rec.geography || {};
    if (CENSUS_LEVELS.has(g.level) || CENSUS_LEVELS.has(g.joins_to)) check('boundaries', rec.file, boundaryFaults(g));
  }
  const blanks = statusCount(E.list(), readJson(path.join(root, 'dictionary_src', 'value_status.json')), records);
  const dict = readJson(path.join(dir, 'dictionary.json')), byId = new Map(dict.entries.map(e => [e.id, e])), alias = dict.id_alias || {};
  const entryOf = (d) => [d.dictId, 'economy.' + d.key].map(id => byId.get(alias[id] || id)).find(Boolean);
  for (const d of E.list()) {
    check('units', d.key, unitFaults(d, entryOf(d)));
    if (d.type === 'total$' || d.type === 'level$') check('dollars', d.key, dollarFaults(entryOf(d)));
    check('period', d.key, time.faults(d).map(f => ({ part: f, detail: `states no ${f}` })));
    check('value_type', d.key, VALUE_TYPES.has(d.type) ? [] : [{ part: 'type', detail: `type ${JSON.stringify(d.type)}` }]);
  }
  const sources = readJson(path.join(root, 'dictionary_src', 'sources.json'));
  for (const c of classFaults(root, sources, byId, alias)) check('classes', c.id, c.faults);
  for (const c of compareFaults(root, sources, byId, alias)) check('comparability', c.id, c.faults);
  return { R, files, series: E.list().length, blanks, counted: countedOf(E.list(), entryOf, readJson(path.join(root, 'dictionary_src', 'units.json'))) };
}

/** What each series of the map counts, from its dictionary entry (rule 5): { counted: { id: { en, es } }, series: { key: id } }, keys in order.
    The legend reads it (Core.engine E.counts) to say when the layers on the map count different things: jobs where the work is done, residents where they live. */
function countedOf(list, entryOf, units) {
  const series = {}, used = new Set();
  for (const d of [...list].sort((a, b) => (a.key < b.key ? -1 : a.key > b.key ? 1 : 0))) {
    const e = entryOf(d), id = e && e.counts;
    if (id && units.counted[id]) { series[d.key] = id; used.add(id); }
  }
  const counted = {};
  for (const id of [...used].sort()) counted[id] = { en: units.counted[id].en, es: units.counted[id].es };
  return { counted, series };
}

/** Rule 11 (decision 135, step 9): the file says when it was built (`built`) and its sources: `sources`, `source` (a sentence; a list is a column of
    its table) or `source_ids`, which header.py writes and which are those of the file's record in the data contract. */
function headerFaults(doc, rec) {
  if (!plain(doc)) return [{ part: '(list)', detail: 'is a list, which has no top to state them in' }];
  const faults = [], ids = doc.source_ids;
  if (!('built' in doc)) faults.push({ part: 'built', detail: 'states no date it was built (run python registry.py)' });
  if (!('sources' in doc || ids || ('source' in doc && !Array.isArray(doc.source)))) faults.push({ part: 'sources', detail: 'states no sources (run python registry.py)' });
  if (ids && JSON.stringify(ids) !== JSON.stringify(rec.sources)) faults.push({ part: 'source_ids', detail: 'its source_ids are not the sources of its contract record (run python registry.py)' });
  return faults;
}

/** Rule 9 (decision 135, step 7): each list of dictionary_src/classifications.json against the repository. Its sources are records of sources.json,
    its revision is stated (a null revision is a fault the exceptions explain), the words of revision_from are in that file, each file it names is
    published and holds each field it names (as a key or a value of the JSON text), and its crosswalk and dictionary entry exist. */
function classFaults(root, sources, byId, alias) {
  const reg = readJson(path.join(root, 'dictionary_src', 'classifications.json')), known = (id) => !!(sources[id] && sources[id].id) || !!(sources._aliases || {})[id];
  const text = new Map(), read = (f) => { if (!text.has(f)) { try { text.set(f, fs.readFileSync(path.join(root, f), 'utf8')); } catch (e) { text.set(f, null); } } return text.get(f); };
  return reg.lists.map(c => {
    const faults = [];
    for (const s of c.sources) if (!known(s)) faults.push({ part: 'source ' + s, detail: `its source ${s} is not in sources.json` });
    if (!c.revision) faults.push({ part: 'revision', detail: 'names no revision' });
    else if (!c.revision_from || !(read(c.revision_from.file) || '').includes(c.revision_from.text)) faults.push({ part: 'revision_from', detail: `the words ${JSON.stringify(c.revision_from && c.revision_from.text)} are not in ${c.revision_from && c.revision_from.file}` });
    for (const u of c.uses) {
      const t = read(path.join('site', 'data', u.file));
      if (t == null) { faults.push({ part: 'file ' + u.file, detail: `${u.file} is not published` }); continue; }
      for (const f of u.fields) if (!t.includes('"' + f)) faults.push({ part: `field ${u.file} ${f}`, detail: `${u.file} holds no field or value ${f}` });
    }
    if (c.crosswalk && read(c.crosswalk) == null) faults.push({ part: 'crosswalk', detail: `${c.crosswalk} is not in the repository` });
    if (c.entry && !byId.get(alias[c.entry] || c.entry)) faults.push({ part: 'entry', detail: `no dictionary entry ${c.entry}` });
    return { id: c.id, faults };
  });
}

/** Rule 12 (decision 135, step 8): each subject of dictionary_src/comparisons.json. It names two sources or more, each a record of sources.json
    with a lineage; it says what differs, in English (the Spanish may be held for review); each dictionary entry it names exists and shares a
    source with it; and the dictionary has its entry (compare.<id>, comparisons.py), which the named entries link back to. */
function compareFaults(root, sources, byId, alias) {
  const reg = readJson(path.join(root, 'dictionary_src', 'comparisons.json')), rec = (id) => sources[(sources._aliases || {})[id] || id];
  return reg.subjects.map(s => {
    const faults = [], mine = new Set(s.sources.map(x => (sources._aliases || {})[x] || x));
    if (s.sources.length < 2) faults.push({ part: 'sources', detail: 'names fewer than two sources' });
    for (const x of s.sources) {
      const r = rec(x);
      if (!r || !r.id) faults.push({ part: 'source ' + x, detail: `its source ${x} is not in sources.json` });
      else if (!r.lineage) faults.push({ part: 'lineage ' + x, detail: `its source ${x} states no lineage` });
    }
    if (!s.differs || !s.differs.en) faults.push({ part: 'differs', detail: 'says nothing of what differs' });
    const own = byId.get('compare.' + s.id);
    if (!own) faults.push({ part: 'entry', detail: `no dictionary entry compare.${s.id} (run python comparisons.py)` });
    for (const id of s.entries) {
      const e = byId.get(alias[id] || id);
      if (!e) { faults.push({ part: 'entry ' + id, detail: `no dictionary entry ${id}` }); continue; }
      if (!(e.sources || []).some(x => mine.has(x))) faults.push({ part: 'entry ' + id, detail: `${id} shares no source with the subject` });
      if (own && !(e.see_also || []).includes(own.id)) faults.push({ part: 'link ' + id, detail: `${id} does not link back to compare.${s.id}` });
    }
    return { id: s.id, faults };
  });
}

/** Rule 8's statuses (decision 135, step 6; dictionary_src/value_status.json). For the series the map loads: how many have blanks, how many say why
    (their noValue, tied to a status by blank_reasons), the blanks by status (a blank with no reason is "missing"), the series marked as a whole
    (an estimate, provisional, with margins, partial), and the reasons that no status takes (unknown). */
function statusCount(list, vs, records = []) {
  const reasons = vs.blank_reasons || {}, marks = vs.series_marks || {}, by = {}, marked = {}, unknown = new Set();
  let of = 0, said = 0;
  const hasBlank = (d) => Object.values(d.years || {}).some(a => Array.isArray(a) && a.some(v => v == null));
  for (const d of list) {
    if (d.noValue && !reasons[d.noValue]) unknown.add(d.noValue);
    if (hasBlank(d)) {
      of++;
      const st = (d.noValue && reasons[d.noValue]) || 'missing';
      if (st !== 'missing') said++;
      by[st] = (by[st] || 0) + 1;
    }
    for (const [k, st] of Object.entries(marks)) {
      const [f, v] = k.split(':');
      if (v === undefined ? !!d[f] : d[f] === v) marked[st] = (marked[st] || 0) + 1;
    }
  }
  const files = {};   // the files whose contract record says what a blank in a field means (value_status; step 6b)
  for (const r of records) for (const v of Object.values(r.value_status || {})) if (v && v.blank) (files[v.blank] = files[v.blank] || new Set()).add(r.file);
  const statuses = (vs.statuses || []).map(x => ({ id: x.id, sdmx: x.sdmx, blank: x.blank, name: x.name, means: x.means, series: (x.blank ? by[x.id] : marked[x.id]) || 0, files: files[x.id] ? files[x.id].size : 0 }));
  return { of, said, statuses, unknown: [...unknown].sort() };
}

/** Every fault against the stated groups (dictionary_src/standards_exceptions.json). For each checked rule: how many units meet it, the units that
    break it under each stated reason, the faults with no reason, and the stated items that match nothing.
    A fault is matched by "unit: part", then by "*: part". A group with ok: true clears its faults: they do not break the rule. */
function review(R, stated) {
  const groups = (stated.groups || []).map((g, i) => ({ ...g, i })), used = new Set(), unexplained = [], out = {};
  const find = (rule, unit, part) => {
    for (const item of [`${unit}: ${part}`, `*: ${part}`]) { const g = groups.find(x => x.rule === rule && x.items.includes(item)); if (g) { used.add(`${g.i} ${item}`); return g; } }
    return null;
  };
  for (const r of RULES) {
    if (!r.checked) continue;
    const x = R[r.id], by = new Map(), fresh = new Set(); let of = x.of;
    for (const u of x.units) {
      let broken = false;
      for (const f of u.faults) {
        const g = find(r.id, u.unit, f.part);
        if (g && g.ok) continue;
        broken = true;
        if (g) (by.get(g.i) || by.set(g.i, new Set()).get(g.i)).add(u.unit);
        else { fresh.add(u.unit); unexplained.push({ rule: r.id, item: `${u.unit}: ${f.part}`, detail: f.detail }); }
      }
      if (!broken && u.only) of--;                 // every fault was reviewed and the file carries no code: the rule does not apply to it
      if (broken) x.broken = (x.broken || 0) + 1;
    }
    out[r.id] = { of, met: of - (x.broken || 0), groups: groups.filter(g => by.has(g.i)).map(g => ({ reason: g.reason, items: [...by.get(g.i)].sort() })), fresh: [...fresh].sort() };
    delete x.broken;
  }
  const stale = []; for (const g of groups) for (const item of g.items) if (!used.has(`${g.i} ${item}`)) stale.push(`${g.rule} ${item}`);
  return { rules: out, unexplained, stale };
}

/** What the page reads: each rule with its counts and, for a checked rule, the files that break it under each reason. */
function results(m, rev) {
  const rules = RULES.map((r, i) => {
    const out = { id: r.id, n: i + 1, name: r.name, what: r.what, unit: r.unit, checked: r.checked };
    if (!r.checked) { const x = m.R[r.id]; out.met = x.met; out.of = x.of; if (x.met < x.of || !x.of) out.open = r.open; return out; }
    const v = rev.rules[r.id]; out.met = v.met; out.of = v.of;
    out.exceptions = v.groups.concat(v.fresh.length ? [{ reason: null, items: v.fresh }] : []);
    return out;
  });
  const miss = rules.find(r => r.id === 'missing');
  if (miss && m.blanks) miss.blanks = { of: m.blanks.of, said: m.blanks.said, statuses: m.blanks.statuses };
  return { files: m.files, series: m.series, rules };
}

const today = () => new Date(Date.now() - 4 * 3600e3).toISOString().slice(0, 10);   // Puerto Rico (UTC-4, no daylight saving time)
const COUNTS_ABOUT = 'Written by node tests/data_standards.js (decision 135, step 8): what each series of the map counts, from its dictionary entry (dictionary_src/units.json, "counted"). The legend says when the layers on the map count different things.';
const ABOUT = 'Written by node tests/data_standards.js (decision 135, step 2; docs/data-management.md, "Data standards"). The twelve data standards, how many files, series or records meet each, and the files that break a checked standard with the reason stated in dictionary_src/standards_exceptions.json. "changed" is the date a result last changed.';

function build(root = ROOT) {
  const m = measure(root), stated = readJson(path.join(root, 'dictionary_src', 'standards_exceptions.json'));
  const rev = review(m.R, stated);
  return { m, rev, res: results(m, rev) };
}
function current(file = OUT) { try { return readJson(file); } catch (e) { return null; } }
const same = (a, b) => { if (!a || !b) return false; const { about: _a, changed: _c, ...x } = a, { about: _b, changed: _d, ...y } = b; return JSON.stringify(x) === JSON.stringify(y); };

function main(argv) {
  const { m, rev, res } = build(), old = current();
  const counts = JSON.stringify({ about: COUNTS_ABOUT, ...m.counted }) + '\n', countsOld = (() => { try { return fs.readFileSync(COUNTS, 'utf8'); } catch (e) { return null; } })();
  if (argv.includes('--list')) {
    for (const r of res.rules) {
      console.log(`${r.id}: ${r.met} of ${r.of} ${r.unit}${r.checked ? '' : ' (counted, not checked)'}`);
      if (r.checked) for (const u of m.R[r.id].units) for (const f of u.faults) console.log(`    ${u.unit}: ${f.part}   (${f.detail})`);
    }
    return 0;
  }
  if (argv.includes('--check')) {
    const P = [];
    for (const f of rev.unexplained) P.push(`"${f.item}" breaks the standard "${f.rule}" (${f.detail}): fix the file, or add that item with its reason to dictionary_src/standards_exceptions.json`);
    for (const r of m.blanks.unknown) P.push(`the reason "${r}" given for blanks in a series has no status: add it to blank_reasons in dictionary_src/value_status.json (rule 8)`);
    for (const k of rev.stale) P.push(`a stated reason matches nothing: ${k} (remove it from dictionary_src/standards_exceptions.json)`);
    if (!same(old, res)) P.push('site/data/data_standards.json is not current: run node tests/data_standards.js and commit what it writes');
    if (countsOld !== counts) P.push('site/data/series_counts.json is not current: run node tests/data_standards.js and commit what it writes');
    for (const p of P) console.error(p);
    if (!P.length) console.log(`data standards: ${res.files} files and ${res.series} series measured, every exception has its reason`);
    return P.length ? 1 : 0;
  }
  if (countsOld !== counts) { fs.writeFileSync(COUNTS, counts); console.log(`series_counts.json: written (${Object.keys(m.counted.series).length} series)`); }
  if (same(old, res)) { console.log(`data_standards.json: unchanged (${res.files} files, ${res.series} series, ${rev.unexplained.length} without a reason)`); return 0; }
  fs.writeFileSync(OUT, JSON.stringify({ about: ABOUT, changed: today(), ...res }, null, 1) + '\n');
  console.log(`data_standards.json: written (${res.files} files, ${res.series} series, ${rev.unexplained.length} without a reason)`);
  return 0;
}

module.exports = { RULES, statusCount, countedOf, classFaults, compareFaults, headerFaults, inspect, badDates, vintageOnly, unitFaults, dollarFaults, boundaryFaults, codesFound, formatFaults, placeFaults, measure, review, results, build, same, current, norm, decimals, ISO_DATE, FIELD_NAME };
if (require.main === module) process.exit(main(process.argv.slice(2)));
