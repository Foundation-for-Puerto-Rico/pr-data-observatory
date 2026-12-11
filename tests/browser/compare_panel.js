// The comparison page's data panel, its one selection and its scrolling, in a real browser (docs/municipality-focus.md, "The data panel" and "Scrolling").
// Positions and zooms are measured: scrollY, a list's scrollTop, map.getZoom(). No check rests on a screenshot or on a CSS rule being present.
// The wheel, the keys and the touch gesture are Chrome's own input events sent through the DevTools Protocol (trusted events, as from a device),
// not a physical trackpad or finger: see the manual checklist in docs/municipality-focus.md for those.
//   chrome --headless=new --remote-debugging-port=9333 --user-data-dir=<a scratch folder> --use-angle=d3d11 --enable-gpu
//   python -m http.server 8765 --bind 127.0.0.1 --directory site
//   node tests/browser/compare_panel.js [base URL, default http://127.0.0.1:8765] [screenshot folder, default none] [cases, default 1,2,3,4,5]
// Exit code: 0 when every check passed, 1 when one failed, 2 on an error.
const fs = require('node:fs');
const path = require('node:path');
const { openPage } = require('./cdp.js');
const base = process.argv[2] || 'http://127.0.0.1:8765', shots = process.argv[3] && process.argv[3] !== '-' ? process.argv[3] : null, cases = (process.argv[4] || '1,2,3,4,5').split(',');
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
let fails = 0; const check = (ok, what) => { console.log(`  ${ok ? 'ok  ' : 'FAIL'} ${what}`); if (!ok) fails++; return ok; };
const errors = (p) => p.logs.filter(l => /error|EXCEPTION/i.test(l.type) && !/favicon|ERR_BLOCKED_BY_CLIENT|Failed to load resource/.test(l.text + (l.url || '')));
const noErrors = (p) => check(errors(p).length === 0, 'no script error' + (errors(p)[0] ? ': ' + JSON.stringify(errors(p)[0]) : ''));
async function shot(p, name) {
  if (!shots) return;
  const { data } = await p.send('Page.captureScreenshot', { format: 'png' });
  fs.mkdirSync(shots, { recursive: true }); fs.writeFileSync(path.join(shots, name + '.png'), Buffer.from(data, 'base64'));
}
const ready = (p) => p.waitFor(`typeof CMP !== 'undefined' && CMP.complete && CMP.maps.size > 0`, 90000);
const J = async (p, expr) => JSON.parse(await p.eval(`JSON.stringify(${expr})`));
const TOK = `(r) => r.key + (r.norm !== 'value' ? '~' + r.norm : '')`;
const state = (p) => J(p, `{ y: Math.round(scrollY), max: document.documentElement.scrollHeight - innerHeight, zoom: [...CMP.maps.values()].map(m => m.map.getZoom()), list: Math.round(document.querySelector('#cmpBrowse').scrollTop), rows: CMP.s.rows.map(${TOK}), map: CMP.s.map ? (${TOK})(CMP.s.map) : null, hash: location.hash, hist: history.length }`);
const center = (p, sel) => J(p, `(() => { const b = document.querySelector(${JSON.stringify(sel)}).getBoundingClientRect(); return { x: Math.round(b.left + b.width / 2), y: Math.round(b.top + Math.min(b.height / 2, 200)) }; })()`);
async function wheel(p, at, dy, n = 1) { for (let i = 0; i < n; i++) await p.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: at.x, y: at.y, deltaX: 0, deltaY: dy }); await sleep(500); }
async function key(p, k, code, vk) { for (const type of ['keyDown', 'keyUp']) await p.send('Input.dispatchKeyEvent', { type, key: k, code, windowsVirtualKeyCode: vk, text: type === 'keyDown' && k === ' ' ? ' ' : undefined }); await sleep(450); }
async function click(p, sel) { const c = await center(p, sel); for (const type of ['mousePressed', 'mouseReleased']) await p.send('Input.dispatchMouseEvent', { type, x: c.x, y: c.y, button: 'left', clickCount: 1 }); await sleep(350); }
// one finger: touch start, a dozen moves, touch end, as Chrome's own touch events (Input.synthesizeScrollGesture does nothing in headless Chrome on Windows)
async function swipe(p, x, y, dy) {
  await p.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y, id: 1 }] });
  for (let i = 1; i <= 12; i++) { await p.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y: y + dy * i / 12, id: 1 }] }); await sleep(16); }
  await p.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await sleep(700);
}
const find = async (p, text) => { await p.eval(`(() => { const i = document.querySelector('#cmpFind'); i.focus(); i.value = ${JSON.stringify(text)}; i.dispatchEvent(new Event('input', { bubbles: true })); })()`); await sleep(200); };
const item = (k) => `#cmpBrowse .ec-ds[data-key="${k}"]`;
const tick = async (p, k) => { await p.eval(`(() => { const c = document.querySelector('${item(k)} input[data-act="row"]'); c.focus(); c.click(); })()`); await sleep(350); };
const maps = async (p, k) => { await p.eval(`(() => { const b = document.querySelector('${item(k)} button[data-act="map"]'); b.focus(); b.click(); })()`); await sleep(350); };
const view = (p) => J(p, `{ menu: document.querySelector('#cmpMapInd').value, legend: (document.querySelector('#cmpLegend b') || {}).textContent || '', trend: (document.querySelector('#cmpTrend b') || {}).textContent || '', vals: [...document.querySelectorAll('#cmpMaps .val')].map(e => e.textContent), fills: [...CMP.maps.values()].map(m => (m.fill.options.fillOpacity > 0 ? m.fill.options.fillColor : null)), onmapRows: [...document.querySelectorAll('#cmpTable tbody tr.onmap .lab')].map(e => e.textContent), panelOn: [...document.querySelectorAll('#cmpBrowse .ec-ds.onmap')].map(e => e.dataset.key), panelSel: [...document.querySelectorAll('#cmpBrowse .ec-ds.sel')].map(e => e.dataset.key) }`);
const mapViews = (p) => p.eval(`JSON.stringify([...CMP.maps.values()].map(m => [m.map.getZoom(), m.map.getCenter().lat.toFixed(5), m.map.getCenter().lng.toFixed(5)]))`);
const csvOf = (p) => p.eval(`(async () => { let got = null; const was = URL.createObjectURL; URL.createObjectURL = (b) => { got = b; return was.call(URL, b); }; document.querySelector('#cmpCsv').click(); URL.createObjectURL = was; return got ? await got.text() : ''; })()`);

async function scrolling() {
  console.log('1. scrolling: the page is the document');
  const p = await openPage(`${base}/compare.html?lang=en#m=72013,72113`, { width: 1400, height: 800, noCache: true });
  check(await ready(p), 'the page loaded every data file'); await sleep(2000);
  const s0 = await state(p);
  check(s0.max > 400 && s0.y === 0, `the content is taller than the window (${s0.max} px to scroll)`);
  await wheel(p, { x: 900, y: 120 }, 300, 2); const s1 = await state(p);
  check(s1.y > s0.y + 200, `the wheel over the page scrolls it (scrollY ${s0.y} to ${s1.y})`);
  await p.eval(`scrollTo(0, 0)`); await sleep(200);
  const mc = await center(p, '.cmp-mapbox'); await wheel(p, mc, 300, 2); const s2 = await state(p);
  check(s2.y > 200, `the wheel over a map scrolls the page (scrollY ${s2.y})`);
  check(s2.zoom.join() === s0.zoom.join(), `and does not zoom the map (zoom stays ${s2.zoom.join(' / ')})`);
  // over the data panel: the list scrolls first, and at its end the wheel goes on to the page
  await p.eval(`scrollTo(0, 0); document.querySelectorAll('#cmpBrowse details').forEach(d => { d.open = true; })`); await sleep(300);
  const pc = await center(p, '#cmpBrowse'); await wheel(p, pc, 400, 2); const s3 = await state(p);
  check(s3.list > 300 && s3.y === 0, `the wheel over a long list scrolls the list (${s3.list} px) and leaves the page where it was`);
  await p.eval(`(() => { const b = document.querySelector('#cmpBrowse'); b.scrollTop = b.scrollHeight; })()`); await sleep(900);   // a new wheel gesture, with the list at its end
  await wheel(p, pc, 400, 3); const s4 = await state(p);
  check(s4.y > 300, `with the list at its end, the wheel over the panel scrolls the page: the panel does not trap it (scrollY ${s4.y})`);
  await p.eval(`document.querySelectorAll('#cmpBrowse details').forEach((d, k) => { d.open = k === 0; })`); await sleep(200);
  for (let i = 0; i < 30 && (await state(p)).y < s0.max - 2; i++) await wheel(p, { x: 900, y: 400 }, 600);
  const end = await state(p), last = await J(p, `(() => { const r = document.querySelector('.cmp-trend').getBoundingClientRect(); return { bottom: Math.round(r.bottom), room: innerHeight }; })()`);
  check(end.y >= end.max - 2, `the wheel reaches the end of the page (scrollY ${end.y} of ${end.max})`);
  check(last.bottom <= last.room, `the last of the trend is inside the window (${last.bottom} of ${last.room} px)`);
  // the keys, with nothing in focus, then inside a control
  await p.eval(`scrollTo(0, 0); document.activeElement && document.activeElement.blur()`); await sleep(200);
  await key(p, 'PageDown', 'PageDown', 34); const k1 = await state(p); check(k1.y > 300, `PageDown scrolls the page (scrollY ${k1.y})`);
  await key(p, ' ', 'Space', 32); const k2 = await state(p); check(k2.y > k1.y + 300, `Space scrolls it further (scrollY ${k2.y})`);
  await key(p, 'PageUp', 'PageUp', 33); const k3 = await state(p); check(k3.y < k2.y - 300, `PageUp scrolls back (scrollY ${k3.y})`);
  await key(p, 'End', 'End', 35); const k4 = await state(p); check(k4.y >= k4.max - 2, 'End goes to the end');
  await key(p, 'Home', 'Home', 36); check((await state(p)).y === 0, 'Home goes to the top');
  await p.eval(`document.querySelector('#cmpSame').focus()`); const before = await p.eval(`document.querySelector('#cmpSame').checked`);
  await key(p, ' ', 'Space', 32); const k5 = await state(p);
  check(k5.y === 0 && (await p.eval(`document.querySelector('#cmpSame').checked`)) !== before, 'Space on a checkbox ticks it and does not scroll: the keys of a control are its own');
  await p.eval(`document.querySelector('#cmpSame').click()`); await sleep(400);
  const z0 = (await state(p)).zoom[0]; await p.eval(`document.querySelector('.cmp-map .leaflet-control-zoom-in').click()`); await sleep(800);
  check((await state(p)).zoom[0] > z0, 'the + button zooms a map');
  check(await p.eval(`!!document.querySelector('.cmp-map .leaflet-control-zoom-in').getAttribute('aria-label') && !!document.querySelector('.cmp-map .leaflet-control-zoom-out').getAttribute('aria-label')`), 'the zoom buttons are named');
  check((await p.eval(`document.documentElement.scrollWidth - innerWidth`)) <= 0, 'the page has no sideways scroll');
  noErrors(p); await p.close();
}

async function selection() {
  console.log('2. one selection: the panel, the menu, the table, the maps, the legend and the trend');
  const p = await openPage(`${base}/compare.html?lang=en#m=72013,72113&i=population`, { width: 1400, height: 900, noCache: true });
  check(await ready(p), 'the page loaded'); await sleep(1500);
  let s = await state(p), v = await view(p);
  check(s.rows.join() === 'population' && s.map === 'population' && v.panelOn.join() === 'population' && v.panelSel.join() === 'population', 'a link with one row: that row is selected and on the maps, in the panel too');
  const h0 = s.hist; await find(p, 'median gross rent'); s = await state(p);
  check(s.hist === h0 && s.rows.join() === 'population' && s.hash.indexOf('rent') < 0, 'typing in the search adds no history entry and changes neither the selection nor the address');
  check(await p.eval(`document.activeElement.id === 'cmpFind' && document.activeElement.value === 'median gross rent'`), 'the search keeps the keyboard and its text');
  await tick(p, 'median_gross_rent'); s = await state(p); v = await view(p);
  check(s.rows.join() === 'population,median_gross_rent' && s.map === 'median_gross_rent', 'ticking rent adds its row and puts it on the maps');
  check(v.menu === 'median_gross_rent' && /rent/i.test(v.legend) && /rent/i.test(v.trend) && v.onmapRows.length === 1 && /rent/i.test(v.onmapRows[0]) && v.panelOn.join() === 'median_gross_rent', 'the menu, the legend, the trend, the table\'s marker and the panel all say rent');
  check(v.vals.every(t => /\$/.test(t)) && v.fills.every(Boolean), `each map's header has its rent (${v.vals.join(', ')}) and each map is shaded`);
  check(await p.eval(`document.querySelector('#cmpFind').value === 'median gross rent' && document.activeElement === document.querySelector('${item('median_gross_rent')} input[data-act="row"]')`), 'after the tick the search text is as it was and the keyboard is on the same checkbox');
  check(s.y === 0, 'the page did not jump');
  await p.eval(`window.__maps = [...CMP.maps.values()].map(m => m.map); 1`);
  await find(p, 'poverty'); await tick(p, 'poverty_pct'); s = await state(p);
  check(s.rows.join() === 'population,median_gross_rent,poverty_pct' && s.map === 'poverty_pct', 'a third indicator (poverty) is added and shown');
  await find(p, 'resident population'); await maps(p, 'population'); s = await state(p); v = await view(p);
  check(s.rows.join() === 'population,median_gross_rent,poverty_pct' && s.map === 'population' && v.menu === 'population', 'Maps on a row that is already selected moves the maps to it and adds no duplicate');
  check(await p.eval(`[...CMP.maps.values()].every((m, k) => m.map === window.__maps[k])`), 'the maps are the same map objects: none was built again');
  await p.eval(`(() => { const sel = document.querySelector('#cmpBrowse select[data-also="population"]'); sel.focus(); sel.value = 'perkm2'; sel.dispatchEvent(new Event('change', { bubbles: true })); })()`); await sleep(400);
  s = await state(p); v = await view(p);
  check(s.rows.join() === 'population,median_gross_rent,poverty_pct,population~perkm2' && s.map === 'population~perkm2', 'population per km² is a row of its own beside population');
  check(v.menu === 'population~perkm2' && /km/.test(v.legend), 'and the maps show the density');
  await find(p, '');
  await p.eval(`(() => { const s = document.querySelector('#cmpMapInd'); s.value = 'median_gross_rent'; s.dispatchEvent(new Event('change')); })()`); await sleep(400);
  s = await state(p); v = await view(p);
  check(s.map === 'median_gross_rent' && v.panelOn.join() === 'median_gross_rent' && s.rows.length === 4, 'the "shaded by" menu moves the maps and the panel follows');
  await p.eval(`document.querySelector('#cmpTable [data-rowmap]').click()`); await sleep(400); s = await state(p);
  check(s.map === 'population' && s.rows.length === 4, 'the table\'s "Show on maps" does the same');
  await shot(p, 'panel_selected_en');
  // the list stays where it was: open groups and scroll position
  await find(p, ''); await p.eval(`document.querySelectorAll('#cmpBrowse details').forEach((d, k) => { d.open = k < 6; })`); await sleep(300);
  await p.eval(`document.querySelector('#cmpBrowse').scrollTop = 420`); await sleep(100);
  const openBefore = await p.eval(`[...document.querySelectorAll('#cmpBrowse details[open]')].map(d => d.dataset.group).join('|')`);
  const k = await p.eval(`(() => { const box = document.querySelector('#cmpBrowse').getBoundingClientRect(); const ds = [...document.querySelectorAll('#cmpBrowse .ec-ds:not(.sel)')].find(d => { const r = d.getBoundingClientRect(); return r.top > box.top + 40 && r.bottom < box.bottom - 40; }); const c = ds.querySelector('input[data-act="row"]'); c.focus({ preventScroll: true }); c.click(); return ds.dataset.key; })()`); await sleep(400);
  s = await state(p);
  check(s.rows.includes(k) && Math.abs(s.list - 420) <= 2, `adding from the middle of the list leaves it where it was (scrollTop ${s.list})`);
  check((await p.eval(`[...document.querySelectorAll('#cmpBrowse details[open]')].map(d => d.dataset.group).join('|')`)) === openBefore && openBefore.split('|').length === 6, 'and the same groups are open');
  // removing: the row on the maps, a row that is not on them, then every row
  await tick(p, k); s = await state(p);
  check(!s.rows.includes(k) && s.rows.length === 4 && s.map === 'population~perkm2', 'unticking the row on the maps removes it and moves the maps to the nearest row left (it was the last: the one before it)');
  await maps(p, 'poverty_pct'); const fillsBefore = (await view(p)).fills.join();
  await p.eval(`document.querySelector('#cmpTable [data-rowdel="0"]').click()`); await sleep(400); s = await state(p); v = await view(p);
  check(s.rows.join() === 'median_gross_rent,poverty_pct,population~perkm2' && s.map === 'poverty_pct' && v.fills.join() === fillsBefore, 'removing a row that is not on the maps leaves the maps as they were');
  await p.eval(`document.querySelector('#cmpTable [data-rowdel="1"]').click()`); await sleep(400); s = await state(p);
  check(s.rows.join() === 'median_gross_rent,population~perkm2' && s.map === 'population~perkm2', 'removing the row on the maps puts the next row on them (people per km²)');
  await p.eval(`document.querySelector('#cmpTable [data-rowdel="1"]').click()`); await sleep(400); s = await state(p);
  check(s.rows.join() === 'median_gross_rent' && s.map === 'median_gross_rent', 'removing the last row of the list puts the one before it on the maps');
  await p.eval(`document.querySelector('#cmpTable [data-rowdel="0"]').click()`); await sleep(500); s = await state(p); v = await view(p);
  check(s.rows.length === 0 && s.map === null && /[#&]i=(&|$)/.test(s.hash) && !/mi=/.test(s.hash), `removing the final row leaves none, and the address says so (${s.hash})`);
  check(v.fills.every(f => f === null) && v.vals.every(t => t === '') && /No indicator is selected/.test(await p.eval(`document.querySelector('#cmpTable').textContent`)) && /not shaded/.test(await p.eval(`document.querySelector('#cmpLegend').textContent`)), 'the maps are unshaded and the page says the table is empty: the overview does not come back by itself');
  check(await p.eval(`document.querySelector('#cmpMapInd').disabled && document.activeElement.matches('[data-openpanel]')`), 'the menu is off and the keyboard is on "Choose data"');
  await shot(p, 'panel_empty_en');
  await p.send('Page.reload', {}); await sleep(500); await ready(p); await sleep(1200); s = await state(p);
  check(s.rows.length === 0 && /[#&]i=(&|$)/.test(s.hash), 'a reload keeps the empty table');
  await p.eval(`history.back()`); await sleep(700); s = await state(p); v = await view(p);
  check(s.rows.join() === 'median_gross_rent' && s.map === 'median_gross_rent' && v.fills.every(Boolean), 'Back gives the last row back, and its shading');
  await p.eval(`history.forward()`); await sleep(700); check((await state(p)).rows.length === 0, 'Forward empties it again');
  await p.eval(`document.querySelector('[data-overview]').click()`); await sleep(500); s = await state(p);
  check(s.rows.length >= 8 && /t=overview/.test(s.hash), '"Start from the overview" brings the overview when the person asks for it');
  check(/replaces every row/.test(await p.eval(`document.querySelector('#cmpTopicNote').textContent`)) && (await p.eval(`document.querySelector('#cmpTopic').getAttribute('aria-describedby')`)) === 'cmpTopicNote', 'the set menu says that it replaces the rows');
  noErrors(p); await p.close();
}

async function links() {
  console.log('3. links, older links, missing values and the CSV');
  const old = await openPage(`${base}/compare.html?lang=en#m=72013,72113`, { width: 1400, height: 900 });
  await ready(old); await sleep(800); let s = await state(old);
  check(s.rows.length >= 8 && s.rows[0] === 'population' && s.rows.includes('population~perkm2') && /t=overview/.test(s.hash), 'an older link with no rows named opens with the overview');
  await old.close();
  const link = '#m=72013,72113,72127,72049&i=population~perkm2,vital_enrolled,poverty_pct,crece_math_pct&mi=vital_enrolled&y=2022&bm=dark&ss=1&d=1';
  const p = await openPage(`${base}/compare.html?lang=en${link}`, { width: 1500, height: 1000 });
  await ready(p); await sleep(2500); s = await state(p);
  check(s.hash === link, 'a full link is read and written back unchanged (m, i, mi, y, bm, ss, d)');
  const row = await J(p, `(() => { const tr = [...document.querySelectorAll('#cmpTable tbody tr')].find(t => /Plan Vital/.test(t.querySelector('th').textContent)), tds = [...tr.querySelectorAll('td')]; return { per: tds[0].textContent.trim(), a: tds[1].textContent.trim(), miss: tds[1].classList.contains('miss'), b: tds[2].textContent.trim(), on: tr.classList.contains('onmap') }; })()`);
  check(row.per.startsWith('2022') && row.miss && !/^0\b/.test(row.a) && /\d/.test(row.b) && row.on, `Plan Vital 2022 is the row on the maps; Arecibo is "${row.a}" (missing, not 0), Ponce has ${row.b.split(/\s/)[0]}`);
  const v = await view(p);
  check(v.fills[0] === null && v.fills.slice(1).every(Boolean), 'Arecibo\'s map is left unshaded and the others are shaded');
  check(/No data for 2022/.test(await p.eval(`[...document.querySelectorAll('#cmpTable tbody tr')].find(t => /CRECE/.test(t.textContent)).textContent`)), 'CRECE has no 2022: the row says so and shows no older year');
  check(new Set(s.zoom).size === 1, `"Same map scale": the four maps have one zoom (${s.zoom[0]})`);
  const w0 = await p.eval(`document.querySelector('.cmp-mapbox').clientWidth`);
  await click(p, '#cmpPanelClose'); await sleep(900);
  const w1 = await p.eval(`document.querySelector('.cmp-mapbox').clientWidth`), s1 = await state(p);
  check(w1 > w0 + 80 && (await p.eval(`document.querySelector('#cmpPanelOpen').getAttribute('aria-expanded')`)) === 'false' && (await p.eval(`document.activeElement.id`)) === 'cmpPanelOpen', `closing the panel widens the maps (${w0} to ${w1} px) and puts the keyboard on "Choose data"`);
  check(new Set(s1.zoom).size === 1 && await p.eval(`[...CMP.maps.values()].every(m => { const s = m.map.getSize(), b = m.el.querySelector('.cmp-mapbox'); return s.x === b.clientWidth && s.y === b.clientHeight && m.map.getBounds().pad(0.02).contains(L.latLngBounds(m.bounds)); })`), `each map knows its new size, holds its whole municipality and they keep one zoom (${s1.zoom[0]})`);
  check(s1.hash === link, 'closing the panel is not part of the address');
  await shot(p, 'panel_closed_four_en');
  await click(p, '#cmpPanelOpen'); await sleep(900);
  check((await p.eval(`document.querySelector('.cmp-mapbox').clientWidth`)) === w0 && new Set((await state(p)).zoom).size === 1 && (await p.eval(`document.activeElement.id`)) === 'cmpFind', 'opening it again gives the first widths back, one zoom, and the keyboard in the search');
  check(await p.eval(`(() => { const m = CMP.maps.get('72113'), parts = Core.munifocus.parts(CMP.ix.byId['72113'].geometry); return parts.length > 1 && m.map.getBounds().contains(L.latLngBounds(m.bounds)); })()`), 'Ponce\'s map holds every part of the municipality, the island off its coast included');
  const csv = await csvOf(p), lines = csv.trim().split('\r\n');
  check(lines.length === 1 + 4 * 4 && ['72013', '72113', '72127', '72049'].every(id => lines.filter(l => l.startsWith(id + ',')).length === 4), `the CSV has ${lines.length - 1} lines: four rows for each of the four municipalities`);
  check(/72013,Arecibo,vital_enrolled,[^\r\n]*,missing,/.test(csv) && /no data for the period/.test(csv) && /72113,Ponce,population,[^\r\n]*,perkm2,/.test(csv), 'with the rescaling of each row, the word "missing" for a missing value and the words for a year with no data');
  check(/all selected municipalities/.test(await p.eval(`document.querySelector('#cmpCsv').getAttribute('aria-label')`)), 'the button says the file has all the selected municipalities');
  noErrors(p); await p.close();
  const bad = await openPage(`${base}/compare.html?lang=en#m=72013,72113&i=population,not_a_dataset,poverty_pct&mi=not_a_dataset`, { width: 1400, height: 900 });
  await ready(bad); await sleep(800); s = await state(bad);
  check(s.rows.join() === 'population,poverty_pct' && s.map === 'population' && /not_a_dataset/.test(await bad.eval(`document.querySelector('#cmpStatus').textContent`)) && !/not_a_dataset/.test(s.hash), 'an unknown indicator is left out, named in the status line, and the valid ones stay');
  await bad.close();
  const slow = await openPage(`${base}/compare.html?lang=en#m=72013,72113&i=vital_enrolled,crece_math_pct&mi=crece_math_pct`, { width: 1400, height: 900, noCache: true, network: { offline: false, latency: 200, downloadThroughput: 400000, uploadThroughput: 200000 } });
  await slow.waitFor(`typeof CMP !== 'undefined' && CMP.s && CMP.maps.size > 0`, 90000);
  const early = await J(slow, `{ complete: CMP.complete, rows: CMP.s.rows.map(r => r.key) }`);
  await slow.waitFor(`CMP.complete`, 240000, 500); await sleep(500); s = await state(slow);
  check(!early.complete && early.rows.join() === 'vital_enrolled,crece_math_pct' && s.rows.join() === 'vital_enrolled,crece_math_pct' && s.map === 'crece_math_pct', 'rows of files still on their way are kept while they load and are there at the end');
  await slow.close();
}

async function phone() {
  console.log('4. a phone and a tablet: the drawer, the pair, a finger over a map');
  const p = await openPage(`about:blank`, { width: 390, height: 844, mobile: true });
  await p.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 });
  await p.send('Page.navigate', { url: `${base}/compare.html?lang=es#m=72013,72113,72127,72049&i=population,median_gross_rent,poverty_pct&mi=poverty_pct` });
  await sleep(1000); check(await ready(p), 'the page loaded in Spanish at 390 px'); await sleep(2500);
  check(await p.eval(`matchMedia('(pointer: coarse)').matches`), 'the browser reports a touch screen');
  let s = await state(p);
  check((await p.eval(`document.querySelectorAll('#cmpMaps .cmp-map').length`)) === 2 && !(await p.eval(`document.querySelector('#cmpPair').hidden`)), 'two of the four municipalities are shown, with the pair selector');
  check(await p.eval(`getComputedStyle(document.querySelector('#cmpPanel')).visibility === 'hidden' && !document.querySelector('#cmpMain').inert`), 'the data panel is closed and out of the way');
  check((await p.eval(`document.documentElement.scrollWidth - innerWidth`)) <= 0, 'the page has no sideways scroll');
  await p.eval(`document.querySelector('#cmpMaps').scrollIntoView({ block: 'start' }); scrollBy(0, -330)`); await sleep(400);
  const y0 = (await state(p)).y, mc = await J(p, `(() => { const b = document.querySelector('.cmp-mapbox').getBoundingClientRect(); return { x: Math.round(b.left + b.width / 2), y: Math.round(b.bottom - 20), top: Math.round(b.top) }; })()`), view0 = await mapViews(p);
  check(await p.eval(`!!document.elementFromPoint(${mc.x}, ${mc.y}).closest('.cmp-mapbox')`) && mc.y - 200 > mc.top, 'the finger starts on a map and stays on it');
  await swipe(p, mc.x, mc.y, -200);
  const y1 = (await state(p)).y;
  check(y1 > y0 + 120, `a one-finger swipe that starts on a map scrolls the page (scrollY ${y0} to ${y1})`);
  check((await mapViews(p)) === view0, 'and the map neither moves nor zooms');
  check(await p.eval(`!!document.querySelector('.cmp-map .leaflet-control-zoom-in')`), 'the map keeps its + and − buttons');
  await p.eval(`scrollTo(0, 300)`); await sleep(200); const yBefore = (await state(p)).y;
  await p.eval(`document.querySelector('#cmpPanelOpen').focus(); document.querySelector('#cmpPanelOpen').click()`); await sleep(500);
  check(await p.eval(`(() => { const a = document.querySelector('#cmpPanel'), r = a.getBoundingClientRect(); return a.classList.contains('open') && getComputedStyle(a).visibility === 'visible' && r.left >= 0 && r.right <= innerWidth && a.getAttribute('role') === 'dialog' && a.getAttribute('aria-modal') === 'true' && document.querySelector('#cmpMain').inert && document.activeElement.id === 'cmpFind'; })()`), '"Elegir datos" opens the drawer as a dialog, with the keyboard in its search and the page behind it out of reach');
  await shot(p, 'drawer_es_phone');
  await find(p, 'alquiler'); const wasIn = (await state(p)).rows.includes('median_gross_rent'); await tick(p, 'median_gross_rent'); await tick(p, 'median_gross_rent'); if (!wasIn) await tick(p, 'median_gross_rent');
  await maps(p, 'median_gross_rent'); s = await state(p);
  check(s.rows.includes('median_gross_rent') && s.map === 'median_gross_rent' && await p.eval(`document.querySelector('#cmpPanel').classList.contains('open')`), 'choosing in the drawer changes the selection and leaves the drawer open');
  await key(p, 'Escape', 'Escape', 27);
  check(await p.eval(`!document.querySelector('#cmpPanel').classList.contains('open') && !document.querySelector('#cmpMain').inert && document.querySelector('#cmpBackdrop').hidden && document.activeElement.id === 'cmpPanelOpen' && getComputedStyle(document.body).overflowY !== 'hidden' && getComputedStyle(document.documentElement).overflowY !== 'hidden'`), 'Escape closes it: the keyboard is back on the button, the page is in reach and nothing locks its scroll');
  const yA = (await state(p)).y; await swipe(p, 195, 700, -300);
  check(Math.abs(yA - yBefore) < 5 && (await state(p)).y > yA + 150, `the page is where it was (scrollY ${yA}) and scrolls on after the drawer closed`);
  await p.eval(`scrollTo(0, document.documentElement.scrollHeight)`); await sleep(400);
  const fit = await J(p, `(() => { const nav = document.querySelector('.topbar .views').getBoundingClientRect(), t = document.querySelector('.cmp-trend').getBoundingClientRect(); return { nav: Math.round(nav.top), bottom: Math.round(t.bottom), navAtBottom: nav.top > innerHeight / 2 }; })()`);
  check(fit.navAtBottom && fit.bottom <= fit.nav, `the end of the page is above the navigation bar at the bottom (${fit.bottom} of ${fit.nav} px)`);
  check(await p.eval(`(() => { const t = document.querySelector('#cmpTable'); return t.scrollWidth <= t.clientWidth || getComputedStyle(t).overflowX === 'auto'; })()`), 'a wide table scrolls sideways inside its own frame');
  const csv = await csvOf(p);
  check(['72013', '72113', '72127', '72049'].every(id => csv.includes('\r\n' + id + ',')), 'the CSV has the four municipalities though the screen shows two');
  await shot(p, 'phone_es_end');
  noErrors(p); await p.close();
  const t = await openPage(`${base}/compare.html?lang=en#m=72013,72113`, { width: 820, height: 1000 });
  await ready(t); await sleep(1500);
  await t.eval(`document.documentElement.dataset.theme !== 'light' && document.querySelector('.theme-btn, #themeBtn, [data-theme-toggle]') && document.querySelector('.theme-btn, #themeBtn, [data-theme-toggle]').click()`); await sleep(500);
  await t.eval(`document.querySelector('#cmpPanelOpen').click()`); await sleep(400);
  check(await t.eval(`document.querySelector('#cmpPanel').classList.contains('open') && document.querySelector('#cmpMain').inert`), 'at 820 px the panel is a drawer');
  await shot(t, 'drawer_en_tablet');
  await t.send('Emulation.setDeviceMetricsOverride', { width: 1300, height: 900, deviceScaleFactor: 1, mobile: false }); await sleep(900);
  check(await t.eval(`!document.querySelector('#cmpMain').inert && document.querySelector('#cmpBackdrop').hidden && getComputedStyle(document.querySelector('#cmpPanel')).position === 'sticky'`), 'widened to 1300 px it is a column again and the page is not left out of reach');
  await shot(t, 'narrow_desktop_en');
  noErrors(t); await t.close();
}

async function mainMap() {
  console.log('5. the main map still has its own list and its full-screen layout');
  const p = await openPage(`${base}/index.html?lang=en`, { width: 1500, height: 950 });
  check(await p.waitFor(`document.querySelector('#loader') && document.querySelector('#loader').classList.contains('hide')`, 90000), 'the map loaded');
  check(await p.eval(`getComputedStyle(document.body).overflowY === 'hidden' && document.documentElement.scrollHeight <= innerHeight + 1`), 'the map page is still one full screen that does not scroll');
  await p.eval(`(() => { const t = [...document.querySelectorAll('.tab, [data-tab]')].find(b => /econ/i.test(b.dataset.tab || '') || /Analysis/.test(b.textContent)); if (t) t.click(); })()`);
  check(await p.waitFor(`!!document.querySelector('#ecBrowse .ec-ds')`, 90000), 'the Analysis tab draws its list of datasets');
  const r = await J(p, `(() => { const d = document.querySelector('#ecBrowse'), n = d.querySelectorAll('.ec-ds').length; return { n, fill: d.querySelectorAll('input[data-add="fill"]').length, sym: d.querySelectorAll('input[data-add="symbol"]').length, info: d.querySelectorAll('[data-act="info"]').length, cmp: d.querySelectorAll('.cmp-mapbtn').length, open: d.querySelectorAll('details[open]').length }; })()`);
  check(r.n > 100 && r.fill === r.n && r.sym === r.n && r.info === r.n && r.cmp === 0 && r.open === 1, `each of its ${r.n} datasets has the map's Shade and Symbols checkboxes, and one group is open`);
  await p.eval(`(() => { const i = document.querySelector('#ecFind'); i.value = 'poverty'; i.dispatchEvent(new Event('input')); })()`); await sleep(400);
  await p.eval(`document.querySelector('#ecBrowse .ec-ds[data-key="poverty_pct"] input[data-add="fill"]').click()`); await sleep(1200);
  check(await p.eval(`EC.layers.some(l => l.key === 'poverty_pct' && l.mode === 'fill')`), 'ticking Shade there still puts the dataset on the map');
  noErrors(p); await p.close();
}

(async () => {
  const all = { 1: scrolling, 2: selection, 3: links, 4: phone, 5: mainMap };
  for (const c of cases) if (all[c]) await all[c]();
  console.log(fails ? `${fails} check(s) failed` : 'every check passed');
  process.exit(fails ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
