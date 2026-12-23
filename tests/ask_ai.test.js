// The model step of "Ask the observatory" (docs/ask-ai.md): what it may send and what its answer may change. No network: fetch is a stand-in.
'use strict';
const test = require('node:test'), assert = require('node:assert');
const fs = require('fs'), path = require('path');
const R = require('./ask_runtime');

const SRC = fs.readFileSync(path.join(__dirname, '..', 'site', 'js', 'chat.js'), 'utf8');
const OFF = SRC.replace('CH_AI = { all: true', 'CH_AI = { all: false');
const envs = {};
const envOf = (on, lang, view = '2d') => envs[on + lang + view] || (envs[on + lang + view] = R.env({ chatSrc: on ? SRC : OFF, lang, view }));
/** A question with the model step on; `pick` is what the function answers (an object, a status or an error). */
async function ask(q, pick, { on = true, lang = 'es', view } = {}) {
  const sent = [], was = globalThis.fetch;
  globalThis.fetch = async (url, o) => {
    sent.push({ url, ...o });
    if (pick instanceof Error) throw pick;
    return typeof pick === 'number' ? { ok: false, status: pick } : { ok: true, json: async () => ({ layers: [], datasets: [], place: null, order: null, missing: false, ...pick }) };
  };
  try { return { ...(await envOf(on, lang, view).answer(q)), sent }; } finally { globalThis.fetch = was; }
}
const plain = ({ data, layers, intent, text }) => ({ data, layers, intent, text });
const Q = 'comunidades WCRP con riesgo de deslizamientos';

test('a person who chose "Answer without AI" sends nothing, and the switch in the code does the same', async () => {
  assert.notStrictEqual(OFF, SRC);
  const env = R.env({ chatSrc: SRC + '\nglobalThis.__ai = CH_AI;', lang: 'es' }), ai = globalThis.__ai, was = globalThis.fetch;
  let n = 0; globalThis.fetch = async () => { n++; return { ok: false }; };
  try {
    ai.quit = true; await env.answer(Q); assert.strictEqual(n, 0, 'turned off');
    ai.quit = false; await env.answer(Q); assert.strictEqual(n, 1, 'turned on');
  } finally { delete globalThis.__ai; globalThis.fetch = was; }
  for (const q of [Q, 'pobreza en Ponce', 'zxcv qwer']) assert.deepStrictEqual((await ask(q, { layers: ['lySlide'] }, { on: false })).sent, [], q);
});

test('on: the question goes to the site\'s own function, and the layers it names are the ones on the map', async () => {
  const o = await ask(Q, { layers: ['lySlide', 'lyWcrp'] });
  assert.strictEqual(o.sent.length, 1);
  assert.strictEqual(o.sent[0].url, '/api/ask');
  assert.deepStrictEqual(JSON.parse(o.sent[0].body), { q: Q });
  assert.deepStrictEqual(o.layers, ['lySlide', 'lyWcrp']);
  assert.match(o.text, /Un modelo de IA escogió/);
});

test('any failure leaves the answer of the rules, word for word', async () => {
  const rules = plain(await ask(Q, null, { on: false }));
  for (const fail of [503, 429, 502, new Error('offline')]) assert.deepStrictEqual(plain(await ask(Q, fail)), rules, String(fail));
  assert.deepStrictEqual(plain(await ask(Q, { layers: ['made_up'], datasets: ['made_up'] })), rules, 'ids the map does not have');
});

test('a crisis, a person, "near me", an email, a telephone or a long number is never sent', async () => {
  for (const q of ['quiero suicidarme', 'I want to kill myself', 'hospitales cerca de mí', 'pobreza, escríbeme a ana@example.com', 'vivienda 787-555-0123', 'ayuda 123-45-6789', 'caso 12345678'])
    assert.deepStrictEqual((await ask(q, { datasets: ['poverty_pct'] })).sent, [], q);
});

test('comparisons, sources and commands stay with the rules', async () => {
  for (const q of ['Compara Ponce y Caguas', '¿Cuáles son las fuentes?', 'ayuda']) assert.deepStrictEqual((await ask(q, { datasets: ['poverty_pct'] })).sent, [], q);
});

test('a ranking, a place, and a place the visitor named keep their figures from the datasets', async () => {
  const low = await ask('dónde hay menos gente pobre', { datasets: ['poverty_pct'], order: 'lowest' });
  assert.strictEqual(low.intent, 'rank');
  assert.deepStrictEqual(low.data, ['poverty_pct']);
  assert.match(low.text, /más bajos/);
  const here = await ask('how are folks doing for money in Ponce', { datasets: ['poverty_pct'], place: 'Caguas' }, { lang: 'en' });
  assert.strictEqual(here.intent, 'value');
  assert.match(here.text, /Ponce/);
  assert.doesNotMatch(here.text, /Caguas/, 'the place the visitor wrote wins over the model\'s');
});

test('what the observatory does not have is said', async () => {
  const some = await ask('casas de madera en zonas de deslizamiento', { layers: ['lyHomes', 'lySlide'], missing: true });
  assert.match(some.text, /no tiene todo lo que pide/);
  const none = await ask('How many Airbnb guests stayed in each town last week?', { missing: true }, { lang: 'en' });
  assert.deepStrictEqual([none.data, none.layers], [[], []], 'nothing on the map');
});

test('the footer says that the question is sent only where the model step is on', () => {
  assert.match(SRC, /footAi: 'Your question is sent to/);
  assert.match(SRC, /const on = chAiOn\(\)|on = chAiOn\(\)/);
});

// ── Other readings of a question, and regions (docs/ask-ai.md, docs/regions.md) ──
test('other readings: an answer comes first, and up to three buttons with the observatory\'s own names follow', async () => {
  const o = await ask('best agricultural land in WCRP communities', { layers: ['lyWcrp', 'lySoil', 'lyLanduse'], datasets: ['lc_crops_pct'], order: 'highest', options: ['ag_sales', 'made_up', 'lySoil', 'ag_farms'] }, { lang: 'en' });
  assert.deepStrictEqual(o.layers, ['lyLanduse', 'lySoil', 'lyWcrp']);
  assert.deepStrictEqual(o.data, ['lc_crops_pct']);
  assert.deepStrictEqual(o.refine, ['Farm sales (market value of products sold)', 'Farms'], 'no unknown id, and nothing already on the map');
  assert.deepStrictEqual((await ask(Q, { layers: ['lySlide', 'lyWcrp'] })).refine, [], 'a clear question has none');
});

test('a question nobody can read: the visitor chooses, nothing goes on the map, and the wishlist gets nothing', async () => {
  const o = await ask('necesito datos para mi comunidad', { options: ['poverty_pct', 'lyWcrp'] });
  assert.strictEqual(o.intent, 'clarify');
  assert.deepStrictEqual([o.data, o.layers], [[], []]);
  assert.match(o.text, /No estoy seguro de qué busca/);
  assert.deepStrictEqual(o.refine, ['Población bajo el nivel de pobreza', 'Comunidades WCRP']);
});

test('a chosen reading is answered without the model, and does not say that a model chose it', async () => {
  let n = 0; const was = globalThis.fetch; globalThis.fetch = async () => { n++; return { ok: false }; };
  try {
    const env = envOf(true, 'es'); await env.answer('ayuda');
    const { st, out } = await env.chat.chAnswer('necesito datos de Ponce para mi comunidad', { layers: [], datasets: ['median_hh_income'], place: null, order: null, chosen: true });
    assert.strictEqual(n, 0);
    assert.deepStrictEqual([st.keys, st.places], [['median_hh_income'], ['Ponce']]);
    assert.doesNotMatch(out.html, /modelo de IA/);
  } finally { globalThis.fetch = was; }
});

test('a region alone: its municipios, their residents and its profile, without the model', async () => {
  const R0 = require('../site/data/geo/regions.json').regions, X = R.engine();
  for (const [q, lang, id] of [['Tell me about the Eastern Region', 'en', 'ersv'], ['información de la región este', 'es', 'ersv'], ['the east side of the island', 'en', 'ersv'], ['¿cómo está la región de Porta Caribe?', 'es', 'reg-caribe'], ['Porta del Mar', 'en', 'reg-mar']]) {
    const o = await ask(q, {}, { lang }), r = R0.find(x => x.id === id), v = X.values('population', {});
    assert.deepStrictEqual(o.sent, [], q); assert.strictEqual(o.intent, 'region', q);
    assert.deepStrictEqual(o.hrefs, ['profile.html?region=' + id], q);
    const pop = r.ids.reduce((t, g) => t + v.values[X.geo.ids.indexOf(g)], 0);
    assert.ok(o.text.includes(fmt(pop)) && r.names.every(m => o.text.includes(m)), q);
  }
  assert.strictEqual((await ask('datos regionales', {})).refine.length, R0.length, 'no region named: all of them, to choose');
  assert.strictEqual((await ask('porta del sol', {})).refine.length, 2);
});

test('a dataset in a region: only its municipios, a sum only for a count, and no region for "este municipio"', async () => {
  const n = require('../site/data/geo/regions.json').regions.find(r => r.id === 'ersv').names;
  const rate = await ask('pobreza en la región este', { datasets: ['poverty_pct'] });
  assert.strictEqual(rate.sent.length, 1); assert.deepStrictEqual(rate.data, ['poverty_pct']);
  assert.ok(n.every(m => rate.text.includes(m)) && !rate.text.includes('Guánica') && !/Suma de la región/.test(rate.text));
  const X = R.engine(), jobs = X.values('qcew_jobs', {}), sum = n.reduce((t, m) => t + jobs.values[X.placeIndex(m)], 0);
  assert.ok((await ask('empleos en la región este', { datasets: ['qcew_jobs'] })).text.includes(fmt(sum)));
  for (const q of ['este municipio tiene pobreza', 'pobreza en el noreste']) assert.notStrictEqual((await ask(q, { datasets: ['poverty_pct'] })).intent, 'region', q);
  const off = await ask('pobreza en la región este', 503); assert.strictEqual(off.intent, 'region', 'the rules know the regions too'); assert.deepStrictEqual(off.data, ['poverty_pct']);
});

test('layers shown together: the answer says that where they coincide is not calculated', async () => {
  assert.match((await ask(Q, { layers: ['lySlide', 'lyWcrp'] })).text, /no calcula dónde coinciden/);
  assert.match((await ask('farms in flood zones', { layers: ['lySoil'], datasets: ['ag_harvested'] }, { lang: 'en' })).text, /does not calculate where they coincide/);
  assert.doesNotMatch((await ask('dónde están las bibliotecas', { layers: ['lyLibraries'] })).text, /no calcula/);
});

test('money by disaster: a municipio gets the sum of its disasters, and the map the largest one, not the latest', async () => {
  const pick = { datasets: ['fema_pa_obligated'], place: 'Loíza' }, q = '¿Cuánto dinero de FEMA ha recibido Loíza por residente?';
  const all = await ask(q, pick);
  assert.match(all.text, /suma de 5 años, de 2004 a 2024 → \$31,480,112 \(\$[\d,]+ por residente/);
  assert.match(all.text, /2017: \$29,521,304/);
  assert.match(all.text, /año en que se declaró el desastre/);
  assert.match(all.text, /por municipio, de 2001 a 2024/);
  assert.match((await ask(q + ' en 2024', pick)).text, /2024 → \$103,026/);
  const fiona = (await ask('dinero de FEMA para Loíza por el huracán Fiona', pick)).text;
  assert.match(fiona, /2022 → \$1,078,929/); assert.doesNotMatch(fiona, /suma de/);
  assert.match((await ask('Which towns get the most FEMA money for roads?', { datasets: ['fema_pa_cat_c'], order: 'highest' }, { lang: 'en' })).text, /use 2017, the year with the most money/);
  assert.doesNotMatch((await ask('pobreza en Loíza', { datasets: ['poverty_pct'], place: 'Loíza' })).text, /desastre/);
});
