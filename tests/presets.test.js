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

// Decision 132, step 2 (2026-12-10): a view keeps circles only where they count the same people or things the shading measures, or mark the few places
// the view is about; two different subjects are both shaded, so the map shows the two-dataset grid. Each view with circles was reviewed and is listed with
// its reason; a new one is added here after the same review. Coffee and plantain farms, and Bridges and drinking water, were the two that became grids.
const CIRCLES = {
  'population.change': 'residents, whose change is shaded',
  'population.home_work': 'jobs, which draw the daytime population (decision 123)',
  'economy.jobs': 'jobs, whose average pay is shaded',
  'economy.poverty': 'unemployed residents, whose rate is shaded',
  'economy.long_commutes': 'workers, whose long trips are shaded',
  'economy.visitor-economy.tourism': 'accommodation jobs, part of the tourism jobs shaded',
  'economy.agriculture.farms': 'the sales of the farms shaded',
  'public-money.per_resident': 'FEMA Public Assistance, part of the federal money shaded',
  'public-money.fema': 'Individual Assistance: shaded too, the grid would leave 35 municipios gray (Public Assistance has 2024 values in 43)',
  'housing.vacant': 'vacant homes, whose rate is shaded',
  'health.primary': 'the few municipios with a designated shortage',
  'health.hospital': 'the hospitals the drive time is measured to',
  'education.schools': 'students, whose ratio to teachers is shaded',
  'environment.green': 'residents on land with little vegetation, the other side of the green cover shaded',
  'hazards.landslides': 'the landslides that happened, against the susceptibility shaded',
  'infrastructure.broadband': 'locations below 100/20 Mbps, beside the unserved share shaded',
};
test('circles only where they count what the shading measures (decision 132, step 2)', () => {
  const views = read('catalog_views.json').presets, withCircles = [];
  for (const [dom, vs] of Object.entries(views)) for (const v of vs) if (v.show.some(s => s[1] === 'symbol')) withCircles.push(`${dom}.${v.id}`);
  assert.deepStrictEqual(withCircles.sort(), Object.keys(CIRCLES).sort(), 'a view with circles is reviewed and listed here');
  for (const id of ['economy.agriculture.coffee', 'infrastructure.water']) {
    const [dom, vid] = [id.slice(0, id.lastIndexOf('.')), id.slice(id.lastIndexOf('.') + 1)], v = views[dom].find(x => x.id === vid);
    assert.deepStrictEqual(v.show.map(s => s[1]), ['fill', 'fill'], `${id}: two subjects, both shaded`);
  }
});
