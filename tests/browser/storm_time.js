// The time bar and the storms it shows, in a real browser (docs/view-state.md, "The time bar and the storms"; tests/stormtime.test.js covers the rules).
// The fault: the bar said 2019 while the map drew Hurricane Maria of 2017 (the bar drew the ten years up to its year).
//   node tests/browser/storm_time.js [base URL, default http://127.0.0.1:8152]      (headless Chrome on CDP_PORT or 9333; tests/browser/README.md)
const { openPage } = require('./cdp.js');
const BASE = (process.argv[2] || 'http://127.0.0.1:8152').replace(/\/$/, '');
let pass = 0, fail = 0;
const check = (ok, what) => { if (ok) pass++; else { fail++; console.log('  FAIL ' + what); } return ok; };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

// What the page shows, read from the page: the deck.gl layer's own data, the bar, the Time tab, the note above the bar, the open card, the address.
const SHOWN = `(() => {
  const L = (overlay._props.layers || []).find(l => l && l.id === 'storm-paths'), d = L ? L.props.data : [];
  const b = document.getElementById('stormBadge'), r = document.getElementById('tbRange');
  return { on: !!L, names: d.map(s => s.name + ' ' + s.year).sort(), years: [...new Set(d.map(s => s.year))].sort(), st: { ...S.st }, mode: S.mode,
    label: document.getElementById('tbLabel').textContent, bar: +r.value, barOff: r.disabled, slider: +document.getElementById('stormYear').value,
    one: document.getElementById('stormYearOne').textContent, count: document.getElementById('stormCount').textContent, note: document.getElementById('stormNote').textContent,
    badge: b.hidden ? '' : b.textContent, seg: [...document.querySelectorAll('#stormSeg button')].filter(x => x.getAttribute('aria-pressed') === 'true').map(x => x.dataset.st).join(),
    yearCtl: !document.getElementById('stormYearCtl').hidden, rangeCtl: !document.getElementById('stormRangeCtl').hidden, rangeVal: document.getElementById('stormYearVal').textContent,
    card: !!(pop && pop.isOpen() && pop.getElement().querySelector('[data-storm]')), tip: document.getElementById('tip').classList.contains('show'), hash: location.hash };
})()`;
const READY = "typeof S !== 'undefined' && !!S.storms && !!S.st && VS.ready && typeof overlay !== 'undefined' && !!overlay";
const setBar = (y) => `(() => { const r = document.getElementById('tbRange'); r.value = ${y}; r.dispatchEvent(new Event('input', { bubbles: true })); r.dispatchEvent(new Event('change', { bubbles: true })); })()`;
const setRange = (id, y) => `(() => { const r = document.getElementById('${id}'); r.value = ${y}; r.dispatchEvent(new Event('input', { bubbles: true })); r.dispatchEvent(new Event('change', { bubbles: true })); })()`;
const click = (sel) => `document.querySelector(${JSON.stringify(sel)}).click()`;

async function open(url) { const p = await openPage(url, { width: 1400, height: 900, noCache: true }); const ok = await p.waitFor(READY, 90000); return { p, ok }; }
async function shown(p, settle = 350) { await sleep(settle); return p.eval(SHOWN); }

async function run(lang) {
  const L = lang, q = `?lang=${lang}`;
  const WORD = lang === 'es' ? { storms: 'Tormentas', none: 'ninguna registrada', no: 'No hay tormentas registradas para', tracks: 'Trayectorias de tormentas' }
    : { storms: 'Storms', none: 'none recorded', no: 'No storms recorded for', tracks: 'Storm tracks shown' };
  let { p, ok } = await open(`${BASE}/3d.html${q}#l=storms`);
  if (!check(ok, `${L}: the 3D view starts with the storms loaded`)) { console.log(p.logs.slice(-5)); await p.close(); return; }

  // 1. an old link with the storm layer and no year: one year, the record's last, and no period nobody chose
  let s = await shown(p, 800);
  const last = await p.eval('S.stormSpan.last'), first = await p.eval('S.stormSpan.first');
  check(s.st.range === false && s.st.year === last && s.seg === 'year' && s.yearCtl && !s.rangeCtl, `${L}: opens on one year, the last of the record (${s.st.year}), "Selected year only" pressed`);
  check(s.on && s.years.every(y => y === last), `${L}: the map draws only ${last} (${s.names.join(', ') || 'none'})`);
  check(s.badge.includes(String(last)), `${L}: with the bar on the transit's clock, the note above it names the storms' year ("${s.badge}")`);

  // 2. the bar in its storm mode: 2017 has Maria, 2019 does not
  await p.eval(click('.tb-modes button[data-mode="storms"]'));
  await p.eval(setBar(2017)); s = await shown(p, 900);   // the address is written at most every 400 ms
  check(s.names.includes('Maria 2017') && s.years.join() === '2017', `${L}: 2017 shows Maria and only 2017 (${s.names.join(', ')})`);
  check(s.label === `${WORD.storms}: 2017` && s.bar === 2017 && s.slider === 2017 && s.one === '2017' && s.count === '(2)', `${L}: bar, Time tab and count agree on 2017 ("${s.label}", ${s.bar}, ${s.slider}, ${s.count})`);
  check(/sy=2017/.test(s.hash) && /tm=storms/.test(s.hash) && !/sr=/.test(s.hash), `${L}: the address carries the year and the bar's clock (${s.hash})`);
  await p.eval(setBar(2019)); s = await shown(p);
  check(!s.names.some(n => /Maria/.test(n)) && s.years.join() === '2019' && s.names.length === 2, `${L}: 2019 shows only 2019, Maria gone (${s.names.join(', ')})`);
  check(s.label === `${WORD.storms}: 2019` && s.slider === 2019, `${L}: the label says 2019 ("${s.label}")`);

  // 3. a year with no storm: none drawn, and the page says so
  await p.eval(setBar(2016)); s = await shown(p);
  check(s.names.length === 0 && s.count === '(0)', `${L}: 2016 draws no storm`);
  check(s.badge.startsWith(WORD.no) && s.badge.includes('2016') && s.note === s.badge && s.label === `${WORD.storms}: 2016 · ${WORD.none}`, `${L}: and says so above the bar, in the Time tab and on the bar ("${s.badge}" / "${s.label}")`);
  // a year whose storms the minimum category leaves out says that, not that there were none
  await p.eval(setBar(2019)); await p.eval("(() => { const c = document.getElementById('stormCat'); c.value = '3'; c.dispatchEvent(new Event('change', { bubbles: true })); })()"); s = await shown(p);
  check(s.names.length === 0 && /2019/.test(s.badge) && /2/.test(s.badge.replace('2019', '').replace('250', '')), `${L}: 2019 at Category 3+ shows none and says two weaker storms are left out ("${s.badge}")`);
  await p.eval("(() => { const c = document.getElementById('stormCat'); c.value = '0'; c.dispatchEvent(new Event('change', { bubbles: true })); })()");

  // 4. picking Maria by name sets the bar to its own year; pointing at a track does not
  await p.eval(setBar(2019)); await shown(p);
  const hasRow = await p.eval(`!!document.querySelector('#stormList .storm[data-id="' + Storms.find('Maria', 2017).id + '"]')`);
  check(hasRow, `${L}: Maria is in the list of the strongest on record while the bar is on 2019`);
  await p.eval(`document.querySelector('#stormList .storm[data-id="' + Storms.find('Maria', 2017).id + '"]').click()`); s = await shown(p, 2200);
  check(s.st.year === 2017 && s.bar === 2017 && s.label === `${WORD.storms}: 2017` && s.names.includes('Maria 2017') && /sy=2017/.test(s.hash), `${L}: picking Maria in the list sets the bar to 2017 ("${s.label}", ${s.hash})`);
  check(await p.eval("Storms.find('Maria', 2017).year === 2017 && S.storms.filter(x => x.name === 'Maria').every(x => x.year !== 2019)"), `${L}: Maria keeps its year in the data`);
  await p.eval(setBar(2019)); await p.eval("Storms.select('Maria', 2017)"); s = await shown(p, 2200);
  check(s.st.year === 2017 && s.bar === 2017, `${L}: a pick by name (search, chat) does the same`);
  // point at Maria's track: a tooltip, and the year stays
  const pt = await p.eval(`(() => { const m = Storms.find('Maria', 2017), W = map.getContainer().getBoundingClientRect(); for (const q of m.track) { const x = map.project([q[0], q[1]]); if (x.x > 430 && x.x < W.width - 80 && x.y > 120 && x.y < W.height - 160) return { x: W.left + x.x, y: W.top + x.y }; } return null; })()`);
  if (check(!!pt, `${L}: a point of Maria's track is on the screen`)) {
    await p.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: pt.x - 3, y: pt.y - 3 }); await p.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: pt.x, y: pt.y }); s = await shown(p, 500);
    check(s.st.year === 2017 && s.bar === 2017, `${L}: pointing at a track leaves the year where it was (tooltip ${s.tip ? 'shown' : 'not shown'})`);
    // 5. a card left open closes when its storm leaves the map
    await p.send('Input.dispatchMouseEvent', { type: 'mousePressed', x: pt.x, y: pt.y, button: 'left', clickCount: 1 }); await p.send('Input.dispatchMouseEvent', { type: 'mouseReleased', x: pt.x, y: pt.y, button: 'left', clickCount: 1 }); s = await shown(p, 900);
    if (!s.card) { await p.eval(`(() => { const m = Storms.find('Maria', 2017), q = m.track[Math.floor(m.track.length / 2)]; const c = deckCard({ object: m, layer: { id: 'storm-paths' }, coordinate: [q[0], q[1]] }); popup(c[0], c[1]); })()`); s = await shown(p); }
    check(s.card, `${L}: Maria's card is open on 2017`);
    await p.eval(setBar(2017)); s = await shown(p); check(s.card, `${L}: it stays while 2017 stays`);
    await p.eval(setBar(2019)); s = await shown(p);
    check(!s.card && !s.tip, `${L}: on 2019 the card and the tooltip of 2017 are closed`);
  }

  // 6. playing: each year alone, the bar and the map together at every look
  await p.eval(setBar(2015)); await p.eval(click('#tbPlay'));
  const seen = []; let together = true;
  for (let i = 0; i < 14; i++) { await sleep(300); const x = await p.eval(SHOWN); seen.push(x.st.year); if (!(x.years.every(y => y === x.st.year) && x.bar === x.st.year && x.label.startsWith(`${WORD.storms}: ${x.st.year}`))) together = false; }
  await p.eval("S.stormPlaying && document.getElementById('tbPlay').click()"); s = await shown(p);
  check(new Set(seen).size >= 4 && seen.every((y, i) => !i || y >= seen[i - 1]), `${L}: the years play forward (${[...new Set(seen)].join(', ')})`);
  check(together, `${L}: at every look the map drew only the bar's year`);
  check(new RegExp('sy=' + s.st.year).test(s.hash), `${L}: paused, the address has the year it stopped on (${s.st.year})`);

  // 7. a range is a choice, and the bar names the whole period
  await p.eval(click('#stormSeg button[data-st="range"]')); await p.eval(setRange('stormY0', 2010)); await p.eval(setRange('stormY1', 2019)); s = await shown(p, 700);
  check(s.st.range && s.seg === 'range' && s.rangeCtl && !s.yearCtl && s.rangeVal === '2010 – 2019', `${L}: "A range of years" chosen: 2010 – 2019`);
  check(s.label === `${WORD.storms}: 2010–2019` && s.barOff, `${L}: the bar says the whole period and its slider is off ("${s.label}")`);
  check(s.names.includes('Maria 2017') && s.years[0] >= 2010 && s.years[s.years.length - 1] <= 2019, `${L}: the map draws 2010 to 2019 (${s.names.length} storms)`);
  check(/sr=2010-2019/.test(s.hash) && /tm=storms/.test(s.hash), `${L}: the address carries the range (${s.hash})`);
  const rangeHash = s.hash;
  await p.eval(click('.tb-modes button[data-mode="day"]')); s = await shown(p);
  check(s.badge.includes('2010–2019') && s.badge.startsWith(WORD.tracks) && !s.barOff, `${L}: back on the transit's clock, the note above the bar names the period ("${s.badge}")`);
  await p.close();

  // 8. a reload and a shared link open on the same thing
  ({ p, ok } = await open(`${BASE}/3d.html${q}${rangeHash}`)); s = await shown(p, 900);
  check(ok && s.st.range && s.st.y0 === 2010 && s.st.y1 === 2019 && s.mode === 'storms' && s.label === `${WORD.storms}: 2010–2019` && s.names.includes('Maria 2017'), `${L}: the range's link opens on the range ("${s.label}")`);
  await p.eval(click('#stormSeg button[data-st="year"]')); await p.eval(setRange('stormYear', 2017)); s = await shown(p, 700);
  check(!s.st.range && s.st.year === 2017 && !/sr=/.test(s.hash) && /sy=2017/.test(s.hash) && !s.barOff, `${L}: back to one year, sr= leaves the address (${s.hash})`);
  const yearHash = s.hash; await p.close();
  ({ p, ok } = await open(`${BASE}/3d.html${q}${yearHash}`)); s = await shown(p, 900);
  check(ok && !s.st.range && s.st.year === 2017 && s.mode === 'storms' && s.label === `${WORD.storms}: 2017` && s.years.join() === '2017', `${L}: reloaded, 2017 alone and no range ("${s.label}", ${s.names.join(', ')})`);
  check(!p.logs.some(l => l.type === 'EXCEPTION'), `${L}: no script error in the 3D view${p.logs.filter(l => l.type === 'EXCEPTION').map(l => ' · ' + l.text).join('')}`);
  await p.close();

  // 9. through the 2D map and back: the time keys are kept
  const p2 = await openPage(`${BASE}/index.html${q}${yearHash}`, { width: 1400, height: 900, noCache: true });
  await p2.waitFor("typeof writeHash === 'function' && typeof map !== 'undefined' && !!map.getCenter", 60000); await sleep(1500);
  await p2.eval("map.panBy([40, 0], { animate: false }); writeHash()"); await sleep(900);
  const h2 = await p2.eval('location.hash'); const link3 = await p2.eval("(document.querySelector('.views a[href*=\"3d.html\"]') || {}).href || ''");
  check(/tm=storms/.test(h2) && /sy=2017/.test(h2), `${L}: the 2D map keeps tm= and sy= in the address (${h2})`);
  check(!link3 || (/sy=2017/.test(link3) && /tm=storms/.test(link3)), `${L}: and in its link to the 3D view`);
  await p2.close();
  ({ p, ok } = await open(`${BASE}/3d.html${q}${h2}`)); s = await shown(p, 900);
  check(ok && !s.st.range && s.st.year === 2017 && s.mode === 'storms' && s.names.includes('Maria 2017'), `${L}: back in 3D from the 2D address: 2017 and Maria`);
  // the sea level's clock is a projection and says so; the storms keep their own year beside it
  await p.eval(click('.tb-modes button[data-mode="year"]')); s = await shown(p, 900);
  check(/20\d\d/.test(s.label) && !s.label.includes('2017') && s.badge.includes('2017') && /fy=20\d\d/.test(s.hash) && /tm=year/.test(s.hash), `${L}: the sea level bar names its own year and the storms' note still says 2017 ("${s.label}" / "${s.badge}")`);
  await p.close();
}

(async () => {
  for (const lang of ['en', 'es']) { console.log(`— ${lang}`); await run(lang); }
  console.log(`${pass} passed, ${fail} failed`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(2); });
