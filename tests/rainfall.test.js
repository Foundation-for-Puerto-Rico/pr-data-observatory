// Rainfall by municipio (rainfall.py; docs/rainfall.md) in the engine and in the chat: the kind of period of each series, the questions people ask, and the note that goes
// with a comparison of years. Run: node --test tests/rainfall.test.js
'use strict';
const test = require('node:test'), assert = require('node:assert'), fs = require('node:fs'), path = require('node:path');
const R = require('./ask_runtime');
const DATA = path.join(__dirname, '..', 'site', 'data');
const doc = JSON.parse(fs.readFileSync(path.join(DATA, 'rainfall_series.json'), 'utf8'));
const at = (key, name, year) => doc.vars.find(v => v.key === key).years[year][doc.geo.names.indexOf(name)];
const plain = (h) => h.replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ');

test('the engine: a calendar year for the yearly series, the 30 years to 2020 for the average', () => {
  const core = (n) => require(path.join(__dirname, '..', 'site', 'js', 'core', n + '.js')), read = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
  globalThis.fmt = globalThis.fmt || ((n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d }));
  const D = core('datasets'), E = core('engine').create(), docs = {};
  for (const f of D.FILES) if (f.required || f.name === 'rainfall') docs[f.name] = read(f.file);
  D.apply(E, docs, read('municipalities.json'), 2026);
  assert.deepStrictEqual(E.V.rain_mm.time, { type: 'period', year: 'calendar' });
  assert.strictEqual(E.V.rain_avg_mm.time.yearsBack, 29);
  assert.strictEqual(E.V.rain_mm.ys.length, 45);
});

test('the chat: how much it rained, where it rains the most, dry years', async () => {
  const ask = (q, lang) => R.env({ lang, view: '2d' }).answer(q);
  for (const [q, lang, key] of [['lluvia anual', 'es', 'rain_mm'], ['yearly rainfall', 'en', 'rain_mm'], ['años secos', 'es', 'rain_pct'], ['wet and dry years', 'en', 'rain_pct'], ['¿dónde llueve más?', 'es', 'rain_avg_mm'], ['where does it rain the most?', 'en', 'rain_avg_mm'], ['how much does it rain in Maricao', 'en', 'rain_avg_mm'], ['how much did it rain in 2010', 'en', 'rain_mm'], ['where did it rain most in 1985', 'en', 'rain_mm']])
    assert.deepStrictEqual((await ask(q, lang)).data, [key], q);
  for (const [q, lang, name] of [['¿cuánta lluvia cayó en Utuado en 2010?', 'es', 'Utuado'], ['how much rain fell in San Juan in 2010', 'en', 'San Juan']]) {
    const o = await ask(q, lang);
    assert.strictEqual(o.intent, 'value', q + ': rain that fell is an amount, not a drop');
    assert.ok(plain(o.text).includes(at('rain_mm', name, '2010').toLocaleString('en-US')), q);
  }
});

const ask = (q, lang) => R.env({ lang, view: '2d' }).answer(q);
const mm = (key, name, year) => at(key, name, year).toLocaleString('en-US') + ' mm';

test('the chat: a question about change gives each year against the 1991-2020 average, with the warning, and never a difference between two years', async () => {
  for (const [q, lang, name, years] of [['has rainfall increased since 1981?', 'en', 'Puerto Rico', [1981, 2025]], ['cómo cambió la lluvia en Ponce entre 1994 y 2025', 'es', 'Ponce', [1994, 2025]], ['¿ha aumentado la lluvia en Culebra?', 'es', 'Culebra', [2025]], ['rainfall in San Juan from 1985 to 2000', 'en', 'San Juan', [1985, 2000]]]) {
    const o = await ask(q, lang), t = plain(o.text);
    assert.strictEqual(o.intent, 'trend', q); assert.deepStrictEqual(o.data, ['rain_pct'], q);
    for (const y of years) assert.ok(t.includes(`${name} · ${y}: ${mm('rain_mm', name, y)} , ${at('rain_pct', name, y)}%`), `${q}: ${y} in ${t}`);
    assert.ok(t.includes(mm('rain_avg_mm', name, 2020)), q);
    assert.match(t, /Do not use it to say whether rain has gone up or down since 1981/); assert.doesNotMatch(t, /→|[+−]\d| pts\b/, q);
  }
});

test('the chat: a year before 2003, and a year the series does not have', async () => {
  for (const [q, lang, name, year] of [['how much rain fell in Utuado in 1981', 'en', 'Utuado', 1981], ['¿cuánto llovió en Maricao en 1985?', 'es', 'Maricao', 1985], ['rain in Ponce in 1999', 'en', 'Ponce', 1999]]) {
    const o = await ask(q, lang), t = plain(o.text);
    assert.deepStrictEqual(o.data, ['rain_mm'], q); assert.ok(t.includes(`${year} → ${at('rain_mm', name, year).toLocaleString('en-US')}`), t);
    assert.ok(t.includes(`by municipio, ${year};`) || t.includes(`por municipio, ${year};`), `${q}: the line about the dataset names the year shown`);
  }
  assert.match(plain((await ask('rainfall in Ponce in 2026', 'en')).text), /has no 2026 value; I used 2025/);
  assert.match(plain((await ask('lluvia en Ponce en 1975', 'es')).text), /empieza en 1981; usé 1981/);
  assert.match(plain((await ask('population of Ponce in 1995', 'en')).text), /starts in 2010; I used 2010/);
  assert.match(plain((await ask('unemployment since 1998', 'en')).text), /There is no value for 1998; I used 2010\. The series runs from 2010/);
  assert.match(plain((await ask('flood insurance claims since 1985', 'en')).text), /1985 → 2025/);
  assert.doesNotMatch(plain((await ask('homes built before 1950', 'en')).text), /1950/, 'the year of the homes, not of a figure');
});

test('the chat: rain of today, of a gauge or of one storm is never a year\'s total', async () => {
  for (const [q, lang] of [['¿cuánta lluvia cayó hoy?', 'es'], ['¿cuánto llovió ayer?', 'es'], ['lluvia de esta semana en Utuado', 'es'], ['rainfall now', 'en'], ['rain gauges in Ponce', 'en'], ['pluviómetros en Utuado', 'es'], ['how much rain did Maria bring', 'en'], ['lluvia del huracán Fiona', 'es'], ['inundaciones por lluvia', 'es'], ['flooding from rain', 'en'], ['desde que cayó la lluvia ha caído el empleo', 'es']]) {
    const o = await ask(q, lang); assert.ok(!o.data.some(k => /^rain_/.test(k)), `${q}: ${o.data}`);
  }
  assert.deepStrictEqual((await ask('desde que cayó la lluvia ha caído el empleo', 'es')).data, ['qcew_jobs']);
  assert.ok((await ask('inundaciones por lluvia', 'es')).data.includes('exp_flood_sfha_pop'));
  assert.ok((await ask('lluvia después del huracán María', 'es')).data.includes('rain_pct'), 'the years after a storm are years');
});

test('the chat: whose estimate it is, and the municipios with few cells', async () => {
  const t = plain((await ask('lluvia en Cataño en 2010', 'es')).text);
  assert.match(t, /Es un estimado del Climate Hazards Center; el observatorio saca el promedio/); assert.match(t, /menos de dos celdas de unos 5\.5 km: Cataño \(0\.4\)/);
  assert.doesNotMatch(plain((await ask('lluvia en Ponce en 2010', 'es')).text), /celdas/);
});

test('the map: the warning stands under a shading of the change, and with the cautions of the dataset', () => {
  const Rel = require(path.join(__dirname, '..', 'site', 'js', 'core', 'reliability.js')), v = R.engine().V.rain_mm, E = { V: { rain_mm: v }, geo: { pr: 78 }, base: 1981 };
  const said = (norm) => Rel.notes(E, { key: 'rain_mm', norm, mode: 'fill' }, { y: 2025, a: v.years[2025] }).map(x => x.kind);
  assert.deepStrictEqual(said('change'), ['trend']); assert.deepStrictEqual(said('value'), []);
  assert.deepStrictEqual(Rel.cautions(v).map(x => x.kind), ['dataset', 'trend', 'area']);
});
