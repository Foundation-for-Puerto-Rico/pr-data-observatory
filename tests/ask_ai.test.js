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
