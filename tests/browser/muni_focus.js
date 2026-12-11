// One municipality in focus on the 2D map, and the comparison page, in a real browser (docs/municipality-focus.md).
//  1. Focus: pick Arecibo from the selector; the map frames it, the base map is on, everything outside is covered and takes no click; the surroundings toggle;
//     another municipality (Vieques, Culebra: islands and separate parts); Back to Puerto Rico keeps the datasets and the year; reload and old name links.
//  2. Compare: Arecibo, then Ponce, San Juan and Culebra; no duplicate and no fifth; reorder, replace, remove; one legend and the same colors in every map;
//     Arecibo's Plan Vital of 2022 stays missing; year, base map, same scale and differences apply to every panel; Back / Forward and reload give the view back.
//  3. Spanish, a phone (390 px), the light theme, and a base map that does not load.
// Screenshots go to the folder in the second argument.
//   chrome --headless=new --remote-debugging-port=9333 --user-data-dir=<a scratch folder> --use-angle=d3d11 --enable-gpu     (or your own port in CDP_PORT)
//   python -m http.server 8765 --bind 127.0.0.1 --directory site
//   node tests/browser/muni_focus.js [base URL, default http://127.0.0.1:8765] [screenshot folder, default none] [cases, default 1,2,3]
// Exit code: 0 when every check passed, 1 when one failed, 2 on an error.
const fs = require('node:fs');
const path = require('node:path');
const { openPage } = require('./cdp.js');
const base = process.argv[2] || 'http://127.0.0.1:8765', shots = process.argv[3] && process.argv[3] !== '-' ? process.argv[3] : null, cases = (process.argv[4] || '1,2,3').split(',');
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let fails = 0; const check = (ok, what) => { console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${what}`); if (!ok) fails++; return ok; };
const errors = (p) => p.logs.filter(l => /error|EXCEPTION/i.test(l.type) && !/favicon|ERR_BLOCKED_BY_CLIENT|Failed to load resource/.test(l.text + (l.url || '')));
async function shot(p, name) {
  if (!shots) return;
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  fs.mkdirSync(shots, { recursive: true }); fs.writeFileSync(path.join(shots, name + '.png'), Buffer.from(data, 'base64'));
}
const POV = 'e=poverty_pct.f.value.blue.q.1.1.0.85.0';
const mapReady = (p) => p.waitFor(`document.querySelector('#loader') && document.querySelector('#loader').classList.contains('hide') && typeof selectMuni === 'function'`, 60000);
// what is on top of the page at a place of the map: the cover, or something else
const topAt = (lat, lng) => `(() => { const r = map.getContainer().getBoundingClientRect(), q = map.latLngToContainerPoint([${lat}, ${lng}]), e = document.elementFromPoint(r.left + q.x, r.top + q.y); return { x: r.left + q.x, y: r.top + q.y, veil: !!e && e.classList.contains('focus-veil'), onMap: !!e && !!e.closest('.leaflet-pane'), tag: e ? e.tagName + '.' + (e.getAttribute('class') || '') : null, inView: q.x > 0 && q.y > 0 && q.x < r.width && q.y < r.height }; })()`;
const framed = `(() => { const f = focusFeature(); return !!f && map.getBounds().pad(0.02).contains(L.latLngBounds(Core.munifocus.bounds(f.geometry))); })()`;
async function click(p, x, y) { for (const type of ['mousePressed', 'mouseReleased']) await p.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); }

async function focusCase() {
  console.log('1. focus on the 2D map');
  const p = await openPage(`${base}/index.html?lang=en#${POV}&ey=2022`, { width: 1500, height: 950, noCache: true });
  check(await mapReady(p), 'the map is ready');
  await p.eval(`(() => { const s = document.querySelector('#muniSel'); s.value = 'Arecibo'; s.dispatchEvent(new Event('change')); })()`);
  check(await p.waitFor(`S.selected === 'Arecibo' && !!document.querySelector('#muniFocus')`, 15000), 'picking Arecibo selects it');
  await sleep(800);
  check(await p.eval(`S.focus === null && document.querySelector('#focusBar').hidden && !document.querySelector('.focus-veil')`), 'picking does not open the focus: the island stays as it was');
  await p.eval(`document.querySelector('#muniFocus').click()`);
  check(await p.waitFor(`S.focus === 'hide' && !document.querySelector('#focusBar').hidden && document.querySelectorAll('.focus-veil').length > 0`, 15000), 'Focus on this municipality opens its focus: the bar shows and the cover is drawn');
  await sleep(1200);
  check(await p.eval(framed), 'the whole of Arecibo is inside the map');
  check(await p.eval(`document.querySelector('#focusSel').value`) === 'Arecibo', 'the bar names Arecibo');
  check(/^#Arecibo&.*mf=1/.test(await p.eval('location.hash')), 'the address has the municipality and mf=1');
  check(/poverty_pct/.test(await p.eval('location.hash')) && /ey=2022/.test(await p.eval('location.hash')), 'the dataset and the year are still in the address');
  const bm = await p.waitFor(`map.getContainer().dataset.basemap === 'on'`, 30000);
  check(bm, 'the base map is drawn (streets and labels inside the municipality)');
  check(await p.eval(`!document.querySelector('#lyMuni').checked`), 'the boundaries layer is off and the focus still works');
  check(await p.eval(`getComputedStyle(map.getPane('focusmask')).zIndex`) === '645', 'the cover is over the markers and under the pop-ups');
  check(await p.eval(`getComputedStyle(document.querySelector('.focus-veil')).fill === getComputedStyle(map.getContainer()).backgroundColor`), 'the cover has the color of the map ground');
  // a place outside Arecibo that no panel of the page lies over (Hatillo, Barceloneta, Utuado, the sea), then the middle of Arecibo
  let out = null, at = null; for (const q of [[18.40, -66.82], [18.42, -66.53], [18.27, -66.70], [18.51, -66.70], [18.33, -66.80]]) { const o = await p.eval(topAt(q[0], q[1])); if (o.inView && o.onMap) { out = o; at = q; break; } }
  if (!check(!!out, 'a place outside Arecibo is in the map and under no panel')) { await p.close(); return; }
  const inn = await p.eval(topAt(18.40, -66.69));
  check(out.inView && out.veil, `outside (Hatillo) the cover is on top: ${out.tag}`);
  check(inn.inView && !inn.veil, `inside Arecibo the cover is not on top: ${inn.tag}`);
  await p.eval(`(() => { for (const id of ['lyStops', 'lyRoutes', 'lyFlood']) { const e = document.querySelector('#' + id); if (e && !e.checked) { e.checked = true; e.dispatchEvent(new Event('change')); } } })()`);
  await sleep(4000);
  const out2 = await p.eval(topAt(at[0], at[1]));
  check(out2.veil, 'with stops, routes and flood zones on, the cover is still on top outside');
  await click(p, out.x, out.y); await sleep(500);
  const after = await p.eval(`({ sel: S.selected, popup: ((document.querySelector('.leaflet-popup') || {}).innerText || '').slice(0, 80) })`);
  check(after.sel === 'Arecibo' && !after.popup, 'a click outside opens nothing and keeps Arecibo' + (after.sel === 'Arecibo' && !after.popup ? '' : ': ' + JSON.stringify(after) + ' at ' + at));
  await click(p, inn.x, inn.y); await sleep(700);
  check(await p.eval(`S.selected`) === 'Arecibo', 'a click inside (a flood zone pop-up or nothing) does not change the municipality');
  await p.eval(`map.closePopup(); 0`);
  await shot(p, 'focus_arecibo_en');
  check(/Arecibo alone/.test(await p.eval(`(document.querySelector('.ws-focusnote') || {}).textContent || ''`)), 'the Insights say their figures are not figures for Arecibo');
  // surroundings
  await p.eval(`document.querySelector('#focusCtx').click()`); await sleep(600);
  check(await p.eval(`S.focus === 'show' && document.querySelectorAll('.focus-veil').length === 0 && document.querySelectorAll('.focus-edge').length > 0`), 'Show surroundings: the cover goes, the outline stays');
  check(/mf=s/.test(await p.eval('location.hash')) && await p.eval(`document.querySelector('#focusCtx').getAttribute('aria-pressed')`) === 'true', 'mf=s in the address, the button says it is pressed');
  await shot(p, 'focus_arecibo_surroundings');
  await p.eval(`document.querySelector('#focusCtx').click()`); await sleep(400);
  // another municipality, from the bar, while the surroundings are hidden
  for (const [name, parts] of [['Vieques', 1], ['Culebra', 2]]) {
    await p.eval(`(() => { const s = document.querySelector('#focusSel'); s.value = '${name}'; s.dispatchEvent(new Event('change')); })()`);
    await p.waitFor(`S.selected === '${name}' && S.focus === 'hide'`, 8000); await sleep(1500);
    check(await p.eval(framed), `${name}: every part is inside the map`);
    check(await p.eval(`Core.munifocus.parts(focusFeature().geometry).length`) >= parts, `${name}: its separate parts are kept`);
    await shot(p, 'focus_' + name.toLowerCase());
  }
  const href = await p.eval(`(() => { const a = document.querySelector('#focusCmp'); a.onclick({ currentTarget: a }); return a.getAttribute('href'); })()`);
  check(/^compare\.html\?lang=en#m=72049&i=poverty_pct&mi=poverty_pct&y=2022/.test(href), 'Compare municipalities carries Culebra, the dataset and the year: ' + href);
  // back to the island
  await p.eval(`document.querySelector('#focusBack').click()`); await sleep(900);
  const h = await p.eval('location.hash');
  check(await p.eval(`S.focus === null && S.selected === null && document.querySelector('#focusBar').hidden && document.querySelectorAll('.focus-veil, .focus-edge').length === 0`), 'Back to Puerto Rico: no focus, no cover, no bar');
  check(!/mf=/.test(h) && !/Culebra/.test(h) && /poverty_pct/.test(h) && /ey=2022/.test(h), 'the address keeps the dataset and the year: ' + h);
  check(await p.eval(`map.getBounds().contains([18.2, -66.5]) && map.getZoom() < 10`), 'the island is in view again');
  check(errors(p).length === 0, 'no script error' + (errors(p).length ? ': ' + JSON.stringify(errors(p).slice(0, 3)) : ''));
  await p.close();
  // reload, old links, a region in the same address
  const q = await openPage(`${base}/index.html?lang=en#Ponce&mf=1&${POV}&ey=2022`, { width: 1500, height: 950 });
  await mapReady(q);
  check(await q.waitFor(`S.focus === 'hide' && S.selected === 'Ponce' && document.querySelectorAll('.focus-veil').length > 0`, 15000), 'a link with mf=1 opens Ponce alone');
  await sleep(800); check(await q.eval(framed), 'Ponce and Caja de Muertos are inside the map');
  await q.close();
  const o = await openPage(`${base}/index.html?lang=en#Ponce`, { width: 1500, height: 950 });
  await mapReady(o); await sleep(1500);
  check(await o.eval(`S.selected === 'Ponce' && S.focus === null && document.querySelector('#focusBar').hidden`), 'an old link by name selects Ponce and leaves the island as it was');
  await o.close();
  const r = await openPage(`${base}/index.html?lang=en#Arecibo&mf=1&rg=ersv`, { width: 1500, height: 950 });
  await mapReady(r); await sleep(2500);
  check(await r.eval(`S.focus === 'hide' && !rgLink`) && !/rg=/.test(await r.eval('location.hash')), 'a municipality in focus and a region in one address: the focus wins and rg= leaves');
  await r.close();
}

async function compareCase() {
  console.log('2. the comparison page');
  const p = await openPage(`${base}/compare.html?lang=en#m=72013`, { width: 1500, height: 1000, noCache: true });
  check(await p.waitFor(`typeof CMP !== 'undefined' && CMP.complete`, 90000), 'every data file has loaded');
  check(/second municipality/.test(await p.eval(`document.querySelector('#cmpStatus').textContent`)), 'with one municipality the page asks for the second');
  const add = (name) => p.eval(`(() => { const i = document.querySelector('#cmpAddM'); if (!i) return false; i.value = ${JSON.stringify(name)}; i.dispatchEvent(new Event('change')); return true; })()`);
  await add('Ponce'); await sleep(600);
  check((await p.eval(`CMP.s.m.join()`)) === '72013,72113', 'Ponce is added after Arecibo');
  await add('ponce'); await sleep(300);
  check((await p.eval(`CMP.s.m.length`)) === 2 && /already/.test(await p.eval(`document.querySelector('#cmpStatus').textContent`)), 'Ponce cannot be added twice, and the page says so');
  await add('Atlantis'); await sleep(200);
  check(/No municipality named/.test(await p.eval(`document.querySelector('#cmpStatus').textContent`)), 'an unknown name is refused in words');
  const fills = () => p.eval(`JSON.stringify(CMP.s.m.map(id => [id, CMP.maps.get(id) ? CMP.maps.get(id).fill.options.fillColor || null : null]))`);
  const before = JSON.parse(await fills());
  await add('San Juan'); await sleep(500); await add('Culebra'); await sleep(900);
  check((await p.eval(`CMP.s.m.join()`)) === '72013,72113,72127,72049', 'San Juan and Culebra are added: four municipalities');
  check(await p.eval(`!document.querySelector('#cmpAddM') && /Four municipalities/.test(document.querySelector('#cmpPlaces').textContent)`), 'a fifth cannot be added');
  check((await p.eval(`document.querySelectorAll('#cmpMaps .cmp-map').length`)) === 4 && (await p.eval(`document.querySelector('#cmpMaps').dataset.n`)) === '4', 'four maps, two by two');
  const after = JSON.parse(await fills());
  check(before.every(([id, c]) => after.find(a => a[0] === id)[1] === c), 'adding municipalities did not recolor the first two');
  check(await p.waitFor(`[...CMP.maps.values()].every(m => m.bm && m.bm.state === 'on')`, 40000), 'every map has its base map (streets and labels)');
  check(await p.eval(`[...CMP.maps.values()].every(m => m.map.getBounds().pad(0.02).contains(L.latLngBounds(m.bounds)))`), 'each map holds its whole municipality');
  check(await p.eval(`[...document.querySelectorAll('.cmp-map')].every(f => f.querySelectorAll('.focus-veil').length > 0 && f.querySelector('.leaflet-control-scale'))`), 'each map covers what is outside and has a scale bar');
  check(await p.eval(`[...document.querySelectorAll('#cmpMaps .cmp-map .cmp-n')].map(e => e.textContent).join() === [...document.querySelectorAll('#cmpTable thead .cmp-n')].map(e => e.textContent).join()`), 'the number on each map is the number of its column');
  await shot(p, 'compare_four_en');
  // one indicator for one period; Arecibo's Plan Vital of 2022
  await p.eval(`(() => { const i = document.querySelector('#cmpFind'); i.value = 'People in Plan Vital'; i.dispatchEvent(new Event('input')); })()`); await sleep(300);
  await p.eval(`document.querySelector('#cmpBrowse .ec-ds[data-key="vital_enrolled"] input[data-act="row"]').click()`); await sleep(500);
  check(await p.eval(`CMP.s.rows.some(r => r.key === 'vital_enrolled')`), 'the data panel adds People in Plan Vital');
  await p.eval(`(() => { const s = document.querySelector('#cmpMapInd'); s.value = 'vital_enrolled'; s.dispatchEvent(new Event('change')); })()`); await sleep(300);
  await p.eval(`(() => { const s = document.querySelector('#cmpYear'); s.value = '2022'; s.dispatchEvent(new Event('change')); })()`); await sleep(700);
  const row = await p.eval(`(() => { const tr = [...document.querySelectorAll('#cmpTable tbody tr')].find(t => /People in Plan Vital/.test(t.querySelector('th').textContent)); const tds = [...tr.querySelectorAll('td')]; return { per: tds[0].textContent.trim(), a: tds[1].textContent.trim(), aMiss: tds[1].classList.contains('miss'), b: tds[2].textContent.trim() }; })()`);
  check(row.per.startsWith('2022') && row.aMiss && !/^0$|^0[^-9]/.test(row.a) && /\d/.test(row.b), `2022: Arecibo is "${row.a}" (missing, not 0) and Ponce is ${row.b}`);
  check(await p.eval(`(() => { const f = document.querySelector('.cmp-map[data-id="72013"]'); return f.querySelector('.val').classList.contains('miss') && CMP.maps.get('72013').fill.options.fillOpacity === 0; })()`), 'the map of Arecibo is left unshaded and says the value is missing');
  check(await p.eval(`(document.querySelector('#cmpTrend path').getAttribute('d').match(/M/g) || []).length === 2`), 'the line of Arecibo breaks at 2022');
  check(/y=2022/.test(await p.eval('location.hash')) && /mi=vital_enrolled/.test(await p.eval('location.hash')), 'the year and the indicator of the maps are in the address');
  await shot(p, 'compare_vital_2022');
  // the same colors for the same values
  await p.eval(`(() => { const s = document.querySelector('#cmpYear'); s.value = ''; s.dispatchEvent(new Event('change')); })()`); await sleep(500);
  check(await p.eval(`(() => { const E = CMP.E, L = { key: 'vital_enrolled', norm: 'value', classes: E.V.vital_enrolled.classes || 'quantile', ramp: 'blue', fixed: false }, r = E.values('vital_enrolled', {}), b = E.breaks(L, r.year), ramp = Core.palettes.ramp('blue'); return CMP.s.m.every(id => { const v = r.values[E.geo.ids.indexOf(id)]; return CMP.maps.get(id).fill.options.fillColor === ramp[Core.classify.classOf(b, v)]; }); })()`), 'each map has the color of its class among all 78 municipios');
  // reorder, replace, remove: the settings stay
  await p.eval(`document.querySelector('[data-move="1"][data-id="72013"]').click()`); await sleep(400);
  check((await p.eval(`CMP.s.m.join()`)) === '72113,72013,72127,72049' && (await p.eval(`CMP.s.map.key`)) === 'vital_enrolled', 'Arecibo moves later; the indicator of the maps stays');
  check((await p.eval(`[...document.querySelectorAll('#cmpMaps .cmp-map')].map(f => f.dataset.id).join()`)) === '72113,72013,72127,72049', 'the maps follow the order');
  await p.eval(`(() => { const s = document.querySelector('[data-replace="72127"]'); s.value = '72097'; s.dispatchEvent(new Event('change')); })()`); await sleep(700);
  check((await p.eval(`CMP.s.m.join()`)) === '72113,72013,72097,72049' && (await p.eval(`!CMP.maps.has('72127') && CMP.maps.has('72097')`)), 'San Juan is replaced by Mayagüez, and its map is gone');
  await p.eval(`(() => { const s = document.querySelector('[data-replace="72097"]'); s.value = '72113'; s.dispatchEvent(new Event('change')); })()`); await sleep(500);
  check((await p.eval(`CMP.s.m.join()`)) === '72097,72013,72113,72049', 'replacing with one already there swaps them: no duplicate');
  await p.eval(`document.querySelector('[data-remove="72049"]').click()`); await sleep(500);
  check((await p.eval(`CMP.s.m.length`)) === 3 && (await p.eval(`document.querySelectorAll('#cmpMaps .cmp-map').length`)) === 3 && (await p.eval(`CMP.maps.size`)) === 3, 'Culebra is removed: three maps, none left behind');
  // shared controls
  await p.eval(`document.querySelector('#cmpSame').click()`); await sleep(700);
  check(await p.eval(`new Set([...CMP.maps.values()].map(m => m.map.getZoom())).size === 1`), 'Same map scale: one zoom for every map');
  await shot(p, 'compare_same_scale');
  await p.eval(`(() => { const s = document.querySelector('#cmpBm'); s.value = 'liberty'; s.dispatchEvent(new Event('change')); })()`);
  check(await p.waitFor(`[...CMP.maps.values()].every(m => m.bm.name === 'liberty' && m.bm.state === 'on')`, 30000) && /bm=liberty/.test(await p.eval('location.hash')), 'the base map changes in every map and is in the address');
  await p.eval(`document.querySelector('#cmpDiff').click()`); await sleep(400);
  check(await p.eval(`(() => { const tr = [...document.querySelectorAll('#cmpTable tbody tr')].find(t => /poverty/i.test(t.querySelector('th').textContent)); const d = [...tr.querySelectorAll('.diff')].map(e => e.textContent); return d[0] === 'baseline' && /pp$/.test(d[1]); })()`), 'differences: the first is the baseline, a percentage differs in percentage points');
  // Back, Forward, reload
  const here = await p.eval('location.hash');
  await p.eval('history.back()'); await sleep(600);
  check(await p.eval(`!CMP.s.diff && !document.querySelector('#cmpDiff').checked`), 'Back undoes the last change');
  await p.eval('history.forward()'); await sleep(600);
  check((await p.eval('location.hash')) === here && await p.eval(`CMP.s.diff`), 'Forward gives it back');
  await p.close();
  const q = await openPage(`${base}/compare.html?lang=en${here}`, { width: 1500, height: 1000 });
  await q.waitFor(`typeof CMP !== 'undefined' && CMP.complete`, 90000); await sleep(1500);
  check((await q.eval(`CMP.s.m.join()`)) === '72097,72013,72113' && (await q.eval(`CMP.s.same && CMP.s.diff && CMP.s.bm === 'liberty' && CMP.s.map.key === 'vital_enrolled'`)), 'a reload of the address gives the same comparison');
  check((await q.eval('location.hash')) === here, 'and writes the same address');
  check(await q.eval(`/#Mayag/.test(document.querySelector('#cmpBack').getAttribute('href')) && /mf=1/.test(document.querySelector('#cmpBack').getAttribute('href'))`), 'Back to the map opens the first municipality in focus');
  const csv = await q.eval(`Core.compare.csv(rowsNow(CMP.s.m.map((_, k) => k)), CMP.s.m, CMP.s.m.map(nameOf))`);
  check(/^municipality_id,municipality,indicator_id/.test(csv) && /72013,Arecibo,vital_enrolled/.test(csv), 'the CSV has the ids of the municipalities and the indicators');
  check(errors(q).length === 0, 'no script error' + (errors(q).length ? ': ' + JSON.stringify(errors(q).slice(0, 3)) : ''));
  await q.close();
  // a topic, snapshots and the two tests
  const t = await openPage(`${base}/compare.html?lang=en#m=72013,72113&i=crece_math_pct,prof_math_pct,ptax_real_rate&y=2018`, { width: 1500, height: 1000 });
  await t.waitFor(`typeof CMP !== 'undefined' && CMP.complete`, 90000); await sleep(800);
  const rows = await t.eval(`[...document.querySelectorAll('#cmpTable tbody tr')].map(tr => [tr.querySelector('th .lab').textContent, tr.querySelector('td.per').textContent.trim(), !!tr.querySelector('td.none')])`);
  check(rows.length === 3 && rows[0][2] === true && rows[1][2] === false, 'for 2018 CRECE has no data and META-PR has its own: ' + JSON.stringify(rows.map(r => r.slice(1))));
  check(/different tests/.test(await t.eval(`document.querySelector('#cmpNote').textContent`)), 'the page says CRECE and META-PR are different tests');
  await shot(t, 'compare_crece_metapr');
  await t.close();
}

async function otherCase() {
  console.log('3. Spanish, a phone, the light theme, no base map');
  const es = await openPage(`${base}/compare.html?lang=es#m=72013,72113,72127,72049&i=population,vital_enrolled,poverty_pct&mi=vital_enrolled&y=2022`, { width: 1500, height: 1000 });
  await es.waitFor(`typeof CMP !== 'undefined' && CMP.complete`, 90000); await sleep(2500);
  check((await es.eval(`document.querySelector('#cmpTitle').textContent`)) === 'Comparar municipios', 'Spanish: the title');
  const missed = await es.eval(`JSON.stringify([...(I18N.missed || [])].slice(0, 12))`);
  check(missed === '[]', 'Spanish: no text without a translation ' + missed);
  check(/No reportado/.test(await es.eval(`document.querySelector('#cmpTable').textContent`)), 'Spanish: the missing value is said in Spanish');
  await shot(es, 'compare_four_es');
  await es.eval(`I18N.setTheme ? I18N.setTheme('light') : (document.documentElement.dataset.theme = 'light')`); await sleep(900);
  check(await es.eval(`getComputedStyle(document.querySelector('.cmp-map .focus-veil')).fill === getComputedStyle(document.querySelector('.cmp-mapbox')).backgroundColor`), 'light theme: the cover follows the map ground');
  await shot(es, 'compare_four_es_light');
  await es.close();
  const ph = await openPage(`${base}/compare.html?lang=en#m=72013,72113,72127,72049&i=population,vital_enrolled,poverty_pct&mi=poverty_pct`, { width: 390, height: 844, mobile: true });
  await ph.waitFor(`typeof CMP !== 'undefined' && CMP.complete`, 90000); await sleep(2500);
  check((await ph.eval(`document.querySelectorAll('#cmpMaps .cmp-map').length`)) === 2 && !(await ph.eval(`document.querySelector('#cmpPair').hidden`)), 'phone: two maps at a time, with the pair selector');
  check((await ph.eval(`document.querySelectorAll('#cmpPlaces .cmp-place').length`)) === 4, 'phone: all four municipalities stay in the comparison');
  check(await ph.eval(`document.querySelector('.cmp-mapbox').getBoundingClientRect().width > 300`), 'phone: a map takes the width of the screen, not a thumbnail');
  check(await ph.eval(`document.documentElement.scrollWidth <= window.innerWidth + 1`), 'phone: the page does not scroll sideways');
  check(await ph.eval(`getComputedStyle(document.querySelector('.cmp-table th.ind')).position === 'sticky'`), 'phone: the names of the indicators stay in sight');
  await ph.eval(`(() => { const s = document.querySelector('[data-pair="1"]'); s.value = '3'; s.dispatchEvent(new Event('change')); })()`); await sleep(900);
  check((await ph.eval(`[...document.querySelectorAll('#cmpMaps .cmp-map')].map(f => f.dataset.id).join()`)) === '72013,72049' && /pp=0,3/.test(await ph.eval('location.hash')), 'phone: the pair changes to Arecibo and Culebra and is in the address');
  await shot(ph, 'compare_phone');
  await ph.close();
  const fp = await openPage(`${base}/index.html?lang=es#Arecibo&mf=1`, { width: 390, height: 844, mobile: true });
  await mapReady(fp); await fp.waitFor(`S.focus === 'hide' && document.querySelectorAll('.focus-veil').length > 0`, 15000); await sleep(2500);
  check((await fp.eval(`document.querySelector('#focusCtx .lbl').textContent`)) === 'Mostrar alrededores', 'Spanish: the focus bar');
  check(await fp.eval(`(() => { const r = document.querySelector('#focusBar').getBoundingClientRect(); return r.left >= 0 && r.right <= window.innerWidth; })()`), 'phone: the focus bar fits the screen');
  await shot(fp, 'focus_phone_es');
  await fp.close();
  const nb = await openPage(`${base}/compare.html?lang=en#m=72013,72113`, { width: 1500, height: 1000, block: ['*openfreemap.org*', '*maplibre*'] });
  await nb.waitFor(`typeof CMP !== 'undefined' && CMP.complete`, 90000); await sleep(9000);
  check((await nb.eval(`document.querySelectorAll('#cmpMaps .cmp-map').length`)) === 2 && (await nb.eval(`document.querySelectorAll('#cmpTable tbody tr').length`)) > 5, 'no base map: the maps and the table are still there');
  check(await nb.eval(`[...CMP.maps.values()].every(m => m.fill.options.fillColor && m.map.getBounds().contains(L.latLngBounds(m.bounds)))`), 'no base map: each boundary is drawn and shaded');
  check(await nb.eval(`[...document.querySelectorAll('.cmp-mapnote')].every(e => e.textContent.length > 10)`), 'no base map: each map says so');
  await shot(nb, 'compare_no_basemap');
  await nb.close();
}

(async () => {
  try {
    if (cases.includes('1')) await focusCase();
    if (cases.includes('2')) await compareCase();
    if (cases.includes('3')) await otherCase();
    console.log(fails ? `${fails} check(s) failed` : 'every check passed');
    process.exit(fails ? 1 : 0);
  } catch (e) { console.error(e); process.exit(2); }
})();
