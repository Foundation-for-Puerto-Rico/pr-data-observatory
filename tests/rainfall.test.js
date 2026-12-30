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
  for (const [q, lang, key] of [['lluvia anual', 'es', 'rain_mm'], ['yearly rainfall', 'en', 'rain_mm'], ['años secos', 'es', 'rain_pct'], ['wet and dry years', 'en', 'rain_pct'], ['¿dónde llueve más?', 'es', 'rain_avg_mm'], ['where does it rain the most?', 'en', 'rain_avg_mm']])
    assert.deepStrictEqual((await ask(q, lang)).data, [key], q);
  for (const [q, lang, name] of [['¿cuánta lluvia cayó en Utuado en 2010?', 'es', 'Utuado'], ['how much rain fell in San Juan in 2010', 'en', 'San Juan']]) {
    const o = await ask(q, lang);
    assert.strictEqual(o.intent, 'value', q + ': rain that fell is an amount, not a drop');
    assert.ok(plain(o.text).includes(at('rain_mm', name, '2010').toLocaleString('en-US')), q);
  }
});

test('the chat: a comparison of years is in mm and says why it is not for long-term change', async () => {
  const t = plain((await R.env({ lang: 'en', view: '2d' }).answer('has rainfall increased since 1981?')).text);
  assert.match(t, /mm\)/); assert.doesNotMatch(t, / pts\b| points\b/);
  assert.match(t, /Do not use it to say whether rain has gone up or down since 1981/);
});
