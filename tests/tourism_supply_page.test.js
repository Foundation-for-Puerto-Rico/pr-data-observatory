// The Tourism supply page's arithmetic (site/js/tourism_supply_page.js), checked on made-up figures and on the published file (tourism_supply.py; decision 131).
'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

require(path.join(__dirname, '..', 'site', 'js', 'tourism_supply_page.js'));
const { quintiles, classOf, share, rows, arcs, ringPath, projectGeo, presenceByCategory, perKm2, per1000, withDensity, tallyCube, pickPins, CATS, CAT_LABEL, SIGNS, LEVELS, SHAPES } = globalThis.TourismSupplyPage;
const file = path.join(__dirname, '..', 'site', 'data', 'tourism_supply.json');

test('classes of about the same size; equal cuts are one cut', () => {
  const cuts = quintiles([1, 2, 3, 4, 5, 6, 7, 8, 9, 10]);
  assert.deepStrictEqual(cuts, [3, 5, 6, 8]);
  assert.deepStrictEqual([1, 3, 5.5, 8, 10, null].map(v => classOf(v, cuts)), [0, 1, 2, 4, 4, -1]);
  assert.deepStrictEqual(quintiles([]), []);
  assert.deepStrictEqual(quintiles([0, 0, 0, 0, 0, 0, 1, 1, 2, 9]), [0, 1], 'many municipios with none: two cuts, three classes');
});

test('a share of a whole, and none of nothing', () => {
  assert.strictEqual(share(1, 4), 25);
  assert.strictEqual(share(0, 4), 0);
  assert.strictEqual(share(3, 0), null);
});

test('areas sort by any column, names in Spanish order, ties by name', () => {
  const sec = { ids: ['a', 'b', 'c'], names: ['Ponce', 'Añasco', 'Cayey'], region: ['Porta Caribe', 'Porta del Sol Norte', 'Porta Cordillera'], places: [5, 9, 5] };
  assert.deepStrictEqual(rows(sec, ['places', -1]).map(r => r.name), ['Añasco', 'Cayey', 'Ponce']);
  assert.deepStrictEqual(rows(sec, ['name', 1]).map(r => r.name), ['Añasco', 'Cayey', 'Ponce']);
  assert.deepStrictEqual(rows(sec, ['region', 1]).map(r => r.region), ['Porta Caribe', 'Porta Cordillera', 'Porta del Sol Norte']);
  assert.strictEqual(rows(sec, ['places', -1])[0].id, 'b');
  assert.strictEqual(rows({ names: ['R1'], places: [2] }, ['places', -1])[0].id, 'R1', 'a region has no code: its name is its id');
});

test('the ring: parts in order, in turns, zero parts left out', () => {
  const A = arcs([{ key: 'a', value: 1 }, { key: 'b', value: 0 }, { key: 'c', value: 3 }]);
  assert.deepStrictEqual(A.map(a => [a.key, a.a0, a.a1]), [['a', 0, 0.25], ['c', 0.25, 1]]);
  assert.deepStrictEqual(arcs([{ key: 'a', value: 0 }]), []);
  assert.match(ringPath(0, 0.25, 110, 104, 62), /^M110\.00 6\.00A104 104 0 0 1 214\.00 110\.00L172\.00 110\.00A62 62 0 0 0 110\.00 48\.00Z$/);
  assert.ok(ringPath(0, 0.75, 110, 104, 62).includes(' 0 1 1 '), 'more than half a turn takes the long way round');
  assert.ok(!/NaN/.test(ringPath(0, 1, 110, 104, 62)), 'a whole ring still draws');
});

test('the outlines project to a drawing 900 units wide', () => {
  const geo = { features: [{ properties: { GEOID: '72001' }, geometry: { type: 'Polygon', coordinates: [[[-67, 18], [-66, 18], [-66, 18.5], [-67, 18.5], [-67, 18]]] } }] };
  const P = projectGeo(geo);
  assert.strictEqual(P.W, 900);
  assert.strictEqual(P.paths[0].id, '72001');
  assert.match(P.paths[0].d, /^M0\.0,\d+\.\d.*Z$/);
});

test('the published file: four categories, 78 municipios, seven regions, and the sums the page shows', () => {
  const d = JSON.parse(fs.readFileSync(file, 'utf8'));
  assert.deepStrictEqual(d.categories, CATS);
  assert.deepStrictEqual(Object.keys(CAT_LABEL), CATS);
  assert.strictEqual(d.municipios.ids.length, 78);
  assert.strictEqual(d.regions.names.length, 7);
  assert.strictEqual(CATS.reduce((s, c) => s + d.pr[c], 0), d.pr.places);
  assert.strictEqual(d.types.reduce((s, t) => s + t.places, 0), d.pr.places);
  for (const k of ['places', ...CATS, 'endorsed', 'rooms']) {
    assert.strictEqual(d.municipios[k].reduce((s, v) => s + v, 0), d.pr[k], k + ' by municipio');
    assert.strictEqual(d.regions[k].reduce((s, v) => s + v, 0), d.pr[k], k + ' by region');
  }
  assert.ok(d.types.every(t => CATS.includes(t.category)));
  assert.strictEqual(rows(d.municipios, ['places', -1]).length, 78);
  const txt = fs.readFileSync(file, 'utf8');
  assert.ok(!/"(lat|lng|oid|phone|email|address)"/.test(txt), 'counts only');
});

test('digital presence by category is the sum of its types, all places first', () => {
  const types = [{ category: 'GASTRONOMY', type: 'Bars', places: 4, with_website: 1, with_phone: 3, with_social: 4, presence0: 0, presence1: 1, presence2: 2, presence3: 1 },
    { category: 'GASTRONOMY', type: 'Cafes', places: 2, with_website: 2, with_phone: 2, with_social: 2, presence0: 0, presence1: 0, presence2: 0, presence3: 2 },
    { category: 'ATTRACTIONS', type: 'Beaches', places: 3, with_website: 0, with_phone: 0, with_social: 2, presence0: 1, presence1: 2, presence2: 0, presence3: 0 }];
  const R = presenceByCategory(types);
  assert.deepStrictEqual(R.map(r => r.key), ['all', ...CATS]);
  assert.deepStrictEqual([R[0].places, R[0].with_website, R[0].with_phone, R[0].with_social, R[0].presence3], [9, 3, 5, 8, 3]);
  const g = R.find(r => r.key === 'GASTRONOMY');
  assert.deepStrictEqual([g.places, g.with_website, g.presence2, g.presence3], [6, 3, 2, 3]);
  assert.strictEqual(R.find(r => r.key === 'VISITOR_SERVICES').places, 0, 'a category with no type is a row of zeros');
});

test('the published file: the three signs and the four levels agree for every area and type', () => {
  const d = JSON.parse(fs.readFileSync(file, 'utf8'));
  const signs = SIGNS.map(x => x[0]).filter(k => k !== 'presence3');
  assert.deepStrictEqual(signs, ['with_website', 'with_phone', 'with_social']);
  const ok = (r) => LEVELS.reduce((s, k) => s + r[k], 0) === r.places && LEVELS.reduce((s, k, i) => s + i * r[k], 0) === signs.reduce((s, k) => s + r[k], 0);
  assert.ok(ok(d.pr));
  assert.ok(d.types.every(ok));
  assert.ok(rows(d.municipios, ['name', 1]).every(ok));
  const all = presenceByCategory(d.types)[0];
  for (const k of ['places', ...signs, ...LEVELS]) assert.strictEqual(all[k], d.pr[k], k);
});

test('density per km² and per 1,000 residents; cuts of a fractional measure keep a decimal', () => {
  assert.strictEqual(perKm2(10, 4), 2.5);
  assert.strictEqual(perKm2(10, 0), null);
  assert.strictEqual(per1000(10, 2000), 5);
  assert.strictEqual(per1000(10, 0), null);
  assert.deepStrictEqual(withDensity({ places: 10, km2: 4, residents: 2000 }), { places: 10, km2: 4, residents: 2000, per_km2: 2.5, per_1000: 5 });
  assert.deepStrictEqual(quintiles([0.4, 1.2, 2.5, 3.3, 5.5, 11.9, 27.6], 1), [1.5, 2.8, 4.6, 10.6]);
  assert.deepStrictEqual(quintiles([0.4, 1.2, 2.5, 3.3, 5.5, 11.9, 27.6]), [1, 3, 5, 11], 'whole numbers when no digits are asked');
});

test('the published file carries what the four measures of section 6 need', () => {
  const d = JSON.parse(fs.readFileSync(file, 'utf8'));
  assert.deepStrictEqual(SHAPES.map(x => x[0]), ['per_km2', 'per_1000', 'diversity', 'top_barrio_share']);
  const R = rows(d.municipios, ['name', 1]).map(withDensity);
  assert.strictEqual(R.length, 78);
  assert.ok(R.every(r => r.per_km2 > 0 && r.per_1000 > 0 && r.diversity >= 1 && r.diversity <= r.types_n));
  assert.ok(R.every(r => r.top_barrio_share == null || (r.top_barrio && r.barrios_half >= 1)));
  const P = withDensity(d.pr);
  assert.ok(Math.abs(P.per_km2 - d.pr.places / d.pr.km2) < 1e-9);
  assert.ok(rows(d.regions, ['name', 1]).map(withDensity).every(r => r.per_km2 > 0 && r.diversity >= 1));
});

test('the filters count from the places of each type in each municipio', () => {
  const D = { types: [{ category: 'GASTRONOMY', type: 'Bars' }, { category: 'GASTRONOMY', type: 'Cafes' }, { category: 'ATTRACTIONS', type: 'Parks' }],
    municipios: { ids: ['72001', '72003', '72005'], region: ['East', 'East', 'West'], type_counts: [[5, 1, 2], [0, 3, 4], [7, 0, 0]] } };
  const all = tallyCube(D, { cats: CATS, type: '', region: '', muni: '' });
  assert.deepStrictEqual([all.places, all.cats.GASTRONOMY, all.cats.ATTRACTIONS, all.types], [22, 16, 6, [12, 4, 6]]);
  assert.strictEqual(tallyCube(D, { cats: CATS, type: '', region: 'East', muni: '' }).places, 15);
  assert.strictEqual(tallyCube(D, { cats: CATS, type: '', region: '', muni: '72005' }).places, 7);
  assert.deepStrictEqual(tallyCube(D, { cats: ['ATTRACTIONS'], type: '', region: 'East', muni: '' }).types, [0, 0, 6]);
  assert.strictEqual(tallyCube(D, { cats: CATS, type: 'Cafes', region: '', muni: '72003' }).places, 3);
  assert.strictEqual(tallyCube(D, { cats: [], type: '', region: '', muni: '' }).places, 0, 'no category ticked: nothing');
  assert.strictEqual(tallyCube(D, { cats: CATS, type: '', region: 'West', muni: '72001' }).places, 0, 'a municipio outside the region: nothing');
});

test('the pins that pass a filter are the rows of the same municipio, region, category and type', () => {
  const P = { places: 5, types: ['Bars', 'Cafes', 'Parks'], categories: ['GASTRONOMY', 'GASTRONOMY', 'ATTRACTIONS'], municipios: ['72001', '72003', '72005'],
    municipio: [0, 0, 1, 2, 2], type: [0, 2, 1, 0, 2] }, regions = ['East', 'East', 'West'];
  assert.deepStrictEqual(pickPins(P, regions, { cats: CATS, type: '', region: '', muni: '' }), [0, 1, 2, 3, 4]);
  assert.deepStrictEqual(pickPins(P, regions, { cats: CATS, type: '', region: 'East', muni: '' }), [0, 1, 2]);
  assert.deepStrictEqual(pickPins(P, regions, { cats: ['ATTRACTIONS'], type: '', region: '', muni: '' }), [1, 4]);
  assert.deepStrictEqual(pickPins(P, regions, { cats: CATS, type: 'Bars', region: '', muni: '72005' }), [3]);
  assert.deepStrictEqual(pickPins(P, regions, { cats: [], type: '', region: '', muni: '' }), []);
});

test('on the published files, the pins of every filter are the counted places less the withheld ones', () => {
  const d = JSON.parse(fs.readFileSync(file, 'utf8')), P = JSON.parse(fs.readFileSync(path.join(path.dirname(file), 'tourism_places.json'), 'utf8'));
  const none = { cats: CATS, type: '', region: '', muni: '' };
  assert.strictEqual(tallyCube(d, none).places, d.pr.places);
  assert.strictEqual(pickPins(P, d.municipios.region, none).length, d.pr.places - d.pr.withheld);
  d.municipios.ids.forEach((id, i) => {
    const f = { ...none, muni: id };
    assert.strictEqual(tallyCube(d, f).places, d.municipios.places[i]);
    assert.strictEqual(tallyCube(d, f).places - pickPins(P, d.municipios.region, f).length, d.municipios.withheld[i], d.municipios.names[i]);
  });
  d.regions.names.forEach((g, i) => assert.strictEqual(tallyCube(d, { ...none, region: g }).places, d.regions.places[i]));
  CATS.forEach(c => assert.strictEqual(tallyCube(d, { ...none, cats: [c] }).places, d.pr[c]));
  d.types.forEach(t => assert.ok(pickPins(P, d.municipios.region, { ...none, type: t.type }).length <= t.places));
});

test('the map script reads the signs of a pin and the area of a filter', () => {
  const Map = require(path.join(__dirname, '..', 'site', 'js', 'tourism_supply_map.js'));
  assert.deepStrictEqual(Map.signsOf(0), []);
  assert.deepStrictEqual(Map.signsOf(5), ['With a website', 'With a social account']);
  assert.deepStrictEqual(Map.signsOf(7).length, 3);
  assert.strictEqual(Map.inArea({ GEOID: '72001', region: 'East' }, { muni: '', region: '' }), false);
  assert.strictEqual(Map.inArea({ GEOID: '72001', region: 'East' }, { muni: '', region: 'East' }), true);
  assert.strictEqual(Map.inArea({ GEOID: '72001', region: 'East' }, { muni: '72003', region: 'East' }), false);
});
