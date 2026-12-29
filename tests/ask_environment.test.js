'use strict';
const test = require('node:test'), assert = require('node:assert/strict');
const R = require('./ask_runtime');
const fs = require('node:fs');
const path = require('node:path');
const chat = fs.readFileSync(path.join(R.ROOT, 'site/js/chat.js'), 'utf8');
for (const view of ['2d', '3d']) test(view + ' changes the selected heat image on consecutive requests', async () => {
  const env = R.env({ view, lang: 'es', chatSrc: chat + `
    let surfTime = 'day';
    function surfPaint() { CH.lastPaint = surfTime; }
    CH.selectedTime = () => surfTime;
  ` });
  const night = await env.answer('Mapa de calor nocturno');
  assert.equal(night.error, null);
  assert.equal(env.chat.CH.selectedTime(), 'night');
  const morning = await env.answer('Morning heat map', { keepState: true });
  assert.equal(morning.error, null);
  assert.equal(env.chat.CH.selectedTime(), 'day');
  assert.equal(env.chat.CH.lastPaint, 'day');
});
for (const lang of ['es', 'en']) {
  const es = lang === 'es';
  test(lang + ' satellite and water questions use available layers', async () => {
    const env = R.env({ lang, view: '2d' });
    for (const [q, layer] of [
      [es ? 'Muéstrame las cuencas' : 'Show watersheds', 'lyWatersheds'],
      [es ? 'Embalses' : 'Show reservoirs', 'lyReservoirs'],
      [es ? 'Mapa de calor nocturno' : 'Show night heat', 'lySurfHeat']
    ]) {
      const o = await env.answer(q);
      assert.ok(o.layers.includes(layer), q);
      assert.deepEqual(o.data, []);
    }
    const veg = await env.answer(es ? 'Muéstrame la vegetación' : 'Show NDVI');
    assert.ok(veg.data.includes('veg_ndvi_med'));
    const weather = await env.answer(es ? 'Temperatura del aire hoy' : 'Air temperature today');
    assert.equal(weather.intent, 'airWeather');
  });
  test(lang + ' biodiversity gives dated habitat context and working follow-ups', async () => {
    const env = R.env({ lang, view: '2d' });
    const o = await env.answer(es ? 'Muestrame toda la informacion de la biodiversidad en Puerto Rico?' : 'Show me all biodiversity information for Puerto Rico');
    assert.equal(o.error, null);
    assert.match(o.text, /1983.*488\.27.*94\.99/);
    assert.match(o.text, es ? /inventario de especies/ : /species inventory/);
    assert.ok(o.layers.includes('lyProt'));
    assert.ok(o.layers.includes('lyHabitat'));
    assert.match(o.text, /USFWS.*536\.75.*12/);
    assert.match(o.text, es ? /presencia actual/ : /current presence/);
    const keys = ['wetland_km2', 'mangrove_km2', 'wetland_pct'];
    assert.equal(o.follow.length, keys.length);
    for (const [i, q] of o.follow.entries()) assert.ok((await env.answer(q)).data.includes(keys[i]), q);
  });
  test(lang + ' forest change never substitutes protected zoning', async () => {
    const env = R.env({ lang, view: '2d' });
    const o = await env.answer(es ?
      '¿Cómo cambió la cobertura forestal en los 78 municipios de Puerto Rico entre 2018 y 2025? Muéstrame los municipios con mayores pérdidas, un mapa y una tabla descargable.' :
      "Analyze how forest cover has changed across Puerto Rico's 78 municipalities between 2018 and 2025. Identify municipalities experiencing the greatest losses and generate a map and downloadable results table.");
    assert.equal(o.error, null);
    assert.equal(o.intent, 'nodata');
    assert.match(o.text, /2018.*2025/);
    assert.match(o.text, es ? /Falta una serie/ : /series is unavailable/);
    assert.deepEqual([...o.layers, ...o.data], []);
  });
}
