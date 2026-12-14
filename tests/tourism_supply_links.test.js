// Tourism supply, step 6 (HANDOFF decision 131; docs/tourism-supply.md): the block of the area profile (site/js/profile_tourism.js), the page opened
// on a municipio or a region from a link, the links into the 2D and 3D maps, and the chat's button to the page.
// Run: node --test tests/tourism_supply_links.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const PT = require(path.join(ROOT, 'site', 'js', 'profile_tourism.js'));
const D = JSON.parse(read('site/data/tourism_supply.json')), REG = JSON.parse(read('site/data/geo/regions.json')).regions;

test('profile block: a municipio has the counts of the page, a region the sum of its municipios, an unknown code nothing', () => {
  const M = D.municipios, i = M.names.indexOf('Ponce'), f = PT.figures(D, [M.ids[i]]);
  for (const k of ['places', 'endorsed', 'rooms', ...PT.CATS]) assert.strictEqual(f[k], M[k][i], k);
  assert.strictEqual(PT.CATS.reduce((s, c) => s + f[c], 0), f.places, 'the categories add up');
  assert.ok(Math.abs(f.prPer1000 - 1000 * D.pr.places / D.pr.residents) < 1e-9);
  for (const g of REG.filter(r => r.kind === 'tourism')) {
    const j = D.regions.names.indexOf(g.name.es);
    assert.ok(j >= 0, g.name.es + ': the page knows the region by this name');
    assert.strictEqual(PT.figures(D, g.ids).places, D.regions.places[j], g.name.es);
  }
  assert.strictEqual(PT.figures(D, ['72113', 'x']), null);
});

test('profile block: the links open the page on the area and the maps with the tourism places on it; districts get no block', () => {
  assert.deepStrictEqual(PT.links({ id: '72113', name: 'Ponce' }), { page: 'tourism-supply.html?m=72113', map: 'index.html#Ponce&l=places', d3: '3d.html#Ponce&l=places' });
  assert.strictEqual(PT.links({ id: '72097', name: 'Mayagüez' }).map, 'index.html#Mayag%C3%BCez&l=places');
  const east = REG.find(r => r.id === 'ersv'), mar = REG.find(r => r.id === 'reg-mar');
  assert.strictEqual(PT.links({ reg: east }).page, 'tourism-supply.html#east');
  assert.deepStrictEqual(PT.links({ reg: mar }), { page: 'tourism-supply.html?r=Porta%20del%20Mar', map: 'index.html#l=places&rg=reg-mar', d3: '3d.html#l=places&rg=reg-mar' });
  assert.strictEqual(PT.links({ reg: { id: 'sd-1', kind: 'senate', ids: [] } }), null);
  assert.strictEqual(PT.links({ reg: { id: 'custom', kind: 'custom', ids: [] } }), null);
});

test('the profile loads the block after its own scripts, reads the file later, and has its icon and Spanish', () => {
  const html = read('site/profile.html'), pages = JSON.parse(read('i18n_src/pages.json')).pages.profile, es = JSON.parse(read('i18n_src/es/profile.json'));
  assert.ok(html.indexOf('js/profile_tourism.js') > 0 && html.indexOf('js/profile_tourism.js') < html.indexOf('js/profile.js'));
  assert.match(html, /<div class="prof-tourism" id="pTourism" data-t="skip" hidden><\/div>/);
  assert.ok(/icon_names=([a-z0-9_,]+)/.exec(html)[1].split(',').includes('attractions'), 'the icon font has the icon of the page');
  assert.ok(pages.scripts.includes('profile_tourism.js'));
  assert.ok(JSON.parse(read('dictionary_src/routes.json')).routes.profile.later.includes('tourism_supply.json'));
  const src = read('site/js/profile_tourism.js');
  for (const m of src.matchAll(/\bT\('([^']+)'/g)) assert.ok(es[m[1]], 'Spanish for: ' + m[1]);
  for (const m of src.matchAll(/o\.Tn\([^,]+, '([^']+)'/g)) assert.ok(Array.isArray(es[m[1]]), 'Spanish one and other for: ' + m[1]);
  assert.ok(!/tourism_places\.json/.test(src), 'counts only, no place');
});

test('the page opens on a municipio or a region from its link, as before without one, and links into both maps', () => {
  const src = read('site/js/tourism_supply_page.js'), html = read('site/tourism-supply.html');
  assert.match(src, /D = d; fromLink\(\); filters\(\); mapLinks\(\);/);
  assert.match(src, /if \(i >= 0\) \{ S\.f\.muni = m; S\.f\.region = M\.region\[i\]; \} else if \(D\.regions\.names\.includes\(r\)\) S\.f\.region = r;/);
  assert.match(html, /<a id="tsMap2d" href="index\.html#l=places">/);
  assert.match(html, /id="tsMapLinks"><span>[^<]+<\/span> <a/, 'the sentence is its own element, so the Spanish bundle translates it (a sentence mixed with links is read as one unit: i18n.js isUnit)');
  assert.match(html, /<a id="tsMap3d" href="3d\.html#l=places">/);
});

test('chat: a question on tourism places or supply offers the page; tourism jobs and other topics do not', async () => {
  const R = require('./ask_runtime');
  const page = (o) => o.actions.filter(l => /^(Oferta turística: lugares por municipio y tipo|Tourism supply: places by municipio and type)$/.test(l));
  const env = { es: R.env({ lang: 'es', view: '2d' }), en: R.env({ lang: 'en', view: '2d' }) };
  for (const [q, lang] of [['oferta turística', 'es'], ['oferta turistica en Culebra', 'es'], ['lugares turisticos en Ponce', 'es'], ['tourism supply', 'en'], ['tourism places in Rincón', 'en']]) {
    const o = await env[lang].answer(q);
    assert.strictEqual(page(o).length, 1, q + ': ' + o.actions.join(' | '));
  }
  for (const [q, lang] of [['empleos en turismo', 'es'], ['pobreza en Ponce', 'es'], ['hotel jobs', 'en']]) assert.strictEqual(page(await env[lang].answer(q)).length, 0, q);
});
