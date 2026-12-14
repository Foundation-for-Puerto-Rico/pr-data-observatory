// The ready-made views of each topic (navigation plan PR 6, decision 81) against the map's data engine: every dataset a view shows is one the engine has, and every
// scale it asks for (norm) is one that dataset offers (Core.normalize.options), and every color ramp is one of core/palettes.js, so ECON.api.show draws the view as
// written; every layer is an l= key of app.js.
// The build checks the rest (catalog.py presets(); tests/test_catalog.py ReadyMadeViews).  Run: node --test tests/presets.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..'), SITE = path.join(ROOT, 'site');
const core = (n) => require(path.join(SITE, 'js', 'core', n + '.js'));
const read = (f) => JSON.parse(fs.readFileSync(path.join(SITE, 'data', f), 'utf8'));

test('every view draws what it names: known datasets, offered scales, known layers', async () => {
  const engine = core('engine'), datasets = core('datasets'), normalize = core('normalize'), palettes = core('palettes'); core('adapters');
  const E = engine.create();
  await datasets.load(E, (p) => Promise.resolve(read(p.replace(/^data\//, ''))), read('municipalities.json'), 2026);
  const app = fs.readFileSync(path.join(SITE, 'js', 'app.js'), 'utf8'), keys = new Set([...app.match(/const LAYER_KEYS = \{([^}]*)\}/)[1].matchAll(/(\w+): 'ly\w+'/g)].map(m => m[1]));
  const views = read('catalog_views.json').presets, bad = [];
  let n = 0;
  for (const [dom, vs] of Object.entries(views)) for (const v of vs) {
    n++;
    for (const [key, mode, o = {}] of v.show) {
      const norm = o.norm;
      if (o.ramp && !palettes.RAMPS[o.ramp]) bad.push(`${dom}.${v.id}: ${key} has no ramp ${o.ramp}`);
      if (!E.V[key]) { bad.push(`${dom}.${v.id}: no dataset ${key}`); continue; }
      if (norm && !normalize.options(E.V[key]).some(o => o[0] === norm)) bad.push(`${dom}.${v.id}: ${key} offers no scale ${norm}`);
      if (mode !== 'fill' && mode !== 'symbol') bad.push(`${dom}.${v.id}: ${key} as ${mode}`);
    }
    v.on.filter(k => !keys.has(k)).forEach(k => bad.push(`${dom}.${v.id}: no layer ${k}`));
  }
  assert.ok(n >= 20, `the views are read (${n})`);
  assert.deepStrictEqual(bad, []);
});

// Decision 133, step 1 (2026-12-11; the project lead: circles are never the default, anywhere): every view of the Map Gallery and every "Start from a view"
// button of the Analysis tab shades all its datasets, each with its fair denominator; circles are one switch away on the dataset's card. Decision 132, step 2
// had kept circles in 16 views. Where shading the second dataset would repeat the first, or leave most of the island without a value in the two-dataset grid,
// it left the view; each one is listed here with the reason, so it is not added back as circles.
const DROPPED = {
  'population.home_work': 'qcew_jobs: jobs per resident repeat the daytime change, which is jobs against residents',
  'economy.poverty': 'laus_unemployed: unemployed per resident repeat the unemployment rate',
  'economy.visitor-economy.tourism': 'accommodation_jobs: published for 13 to 20 municipios only (QCEW confidentiality)',
  'public-money.per_resident': 'fema_pa_obligated: 2024 values in 43 municipios only; FEMA has its own view',
  'housing.vacant': 'vacant_units: vacant homes per home is the vacancy rate',
  'health.primary': 'hpsa_pc_score: a score in the 20 municipios with a designated shortage only',
  'health.hospital': 'cms_hospitals_er: most municipios have none; the drive time already measures the distance to one',
  'infrastructure.broadband': 'bb_below100_n: includes the unserved locations shaded; the hexagon layer shows the detail',
};
// The views that pair two subjects: both shaded, so the map opens on the two-dataset grid.
const GRIDS = ['population.change', 'economy.jobs', 'economy.poverty', 'economy.long_commutes', 'economy.agriculture.farms', 'economy.agriculture.coffee',
  'public-money.fema', 'education.schools', 'environment.green', 'hazards.landslides', 'infrastructure.water'];
const viewOf = (views, id) => { const dom = id.slice(0, id.lastIndexOf('.')), vid = id.slice(id.lastIndexOf('.') + 1); return (views[dom] || []).find(x => x.id === vid); };
test('no view of the Map Gallery opens with circles (decision 133, step 1)', () => {
  const views = read('catalog_views.json').presets, withCircles = [];
  for (const [dom, vs] of Object.entries(views)) for (const v of vs) if (v.show.some(s => s[1] !== 'fill')) withCircles.push(`${dom}.${v.id}`);
  assert.deepStrictEqual(withCircles, [], 'every dataset of a view is shaded');
  for (const id of GRIDS) assert.deepStrictEqual(viewOf(views, id).show.map(s => s[1]), ['fill', 'fill'], `${id}: two subjects, both shaded`);
  for (const [id, why] of Object.entries(DROPPED)) {
    const v = viewOf(views, id), key = why.split(':')[0];
    assert.ok(v, id); assert.ok(!v.show.some(s => s[0] === key), `${id}: ${key} left the view (${why})`);
    assert.ok(!/Circles|Círculos/.test(v.note.en + v.note.es), `${id}: its note no longer speaks of circles`);
  }
  for (const vs of Object.values(views)) for (const v of vs) assert.ok(!/\bCircles:|\bCírculos:/.test(v.note.en + ' ' + v.note.es), `${v.id}: a note that names circles`);
});
test('the Analysis tab\'s ready-made views shade every dataset too', () => {
  const src = fs.readFileSync(path.join(SITE, 'js', 'economy.js'), 'utf8'), P = src.match(/\n  const P = (\[\[T\('Jobs and pay'\)[^\n]*\]\]\]);/);
  assert.ok(P, 'the Analysis tab\'s list of views');
  assert.ok(!/'symbol'/.test(P[1]), 'no view of the Analysis tab draws circles');
  assert.strictEqual((P[1].match(/\[T\('/g) || []).length, 7);
});
test('the Data Dictionary opens datasets shaded, except where an entry explains the circles themselves', () => {
  const KEEP = new Set(['measures.proportional_symbols', 'layers.economy_symbols']), bad = [];
  const dir = path.join(ROOT, 'dictionary_src', 'entries');
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.json'))) {
    const entries = JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')), list = Array.isArray(entries) ? entries : entries.entries || Object.values(entries);
    for (const e of list) {
      const links = JSON.stringify(e).match(/index\.html#[^"]*/g) || [];
      if (!KEEP.has(e.id) && links.some(h => /(?:^|[=,]|%2C)[a-z0-9_]+\.s\./.test(h.replace(/^index\.html#/, '')))) bad.push(`${f}: ${e.id}`);
    }
  }
  assert.deepStrictEqual(bad, []);
});
