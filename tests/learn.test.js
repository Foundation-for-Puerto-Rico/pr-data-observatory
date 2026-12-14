// Tests for the Learn page's script and the link that opens a map tool (site/js/learn_page.js, site/js/app.js MT_LINK; docs/learn.md, HANDOFF decision 106).
// Run: node --test tests/learn.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const SITE = path.join(__dirname, '..', 'site');
const read = (f) => fs.readFileSync(path.join(SITE, f), 'utf8');
const V = require(path.join(SITE, 'js', 'core', 'viewstate.js'));
const LEARN = (() => { const js = read('js/learn_items.js'); return JSON.parse(js.slice(js.indexOf('{'), js.lastIndexOf('}') + 1)); })();

const GAUGES = { features: [[-66.0, 18.0], [-66.1, 18.0], [-66.5, 18.2]].map(c => ({ geometry: { type: 'Point', coordinates: c } })) };   // three gauges: 10.6 km, 10.6 km and far away

// learn_page.js run on a page that is only its named elements: what it writes into each is what a visitor reads
function page(lang) {
  const els = {};
  const el = (id) => (els[id] = els[id] || { id, innerHTML: '', textContent: '', href: '' });
  const fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => (v && k in v ? v[k] : m));
  const handlers = {}, asked = [];   // asked: the scripts the page adds by itself, in order
  const ctx = {
    window: { LEARN, I18N: { lang }, addEventListener: () => {} }, I18N: { lang }, location: { hash: '' }, console,
    document: { getElementById: el, querySelector: () => null, addEventListener: (type, fn) => { handlers[type] = fn; }, createElement: () => ({}), head: { appendChild: (s) => { asked.push(s); if (s.onload) s.onload(); } } },
    T: (k, v) => fill(k, v), Th: (k, v) => fill(k, v), Tn: (n, one, other) => fill(n === 1 ? one : other, { n }),
    fetchJson: () => Promise.resolve(GAUGES),
    fmt, esc: (s) => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'),
  };
  ctx.window.Core = undefined;
  vm.runInNewContext(read('js/learn_page.js'), ctx);
  const press = (data) => handlers.click({ target: { closest: () => ({ dataset: data }) } });
  return { els, press, fmt, asked };
}

test('the page draws a card for each built lesson, in its language, and says how many more are planned', () => {
  for (const lang of ['en', 'es']) {
    const { els } = page(lang);
    const cards = els.lnCards.innerHTML;
    assert.strictEqual((cards.match(/<a class="ln-card"/g) || []).length, LEARN.lessons.length);
    for (const l of LEARN.lessons) {
      assert.ok(cards.includes(`href="#lesson-${l.id}"`) && cards.includes(`<use href="#lg-${l.id}"/>`), l.id);
      assert.ok(cards.includes(`<b>${l.title[lang]}</b>`), `${l.id}: its title in ${lang}`);
      for (const t of l.tools) assert.ok(cards.includes(t[lang]), `${l.id}: the tool's name in ${lang}`);
    }
    if (LEARN.planned) assert.match(els.lnMore.textContent, new RegExp(`^${LEARN.planned} more lessons are planned\\.$`));
    else assert.strictEqual(els.lnMore.textContent, '', 'every lesson is built: no "planned" line');
  }
});

test('Layers and shapes quotes the layers\' own counts', () => {
  const { els, fmt } = page('en');
  const s = LEARN.figures.shapes, h = els.lnShapesFig.innerHTML;
  for (const n of [s.points, s.lines, s.barrios, s.municipios, s.cells_across, s.cells_down]) assert.ok(h.includes(fmt(n)), String(n));
  assert.match(els.lnShapesTry.href, /^index\.html#c=[\d.]+,-[\d.]+,14&l=places,watersheds,barrios,surfheat$/);
});

test('Counts and rates: the two orders, with the two municipios the text follows kept in view', () => {
  const { els, press, fmt } = page('en');
  const r = LEARN.figures.rates;
  let h = els.lnRatesFig.innerHTML;
  assert.ok(h.includes('aria-pressed="true">A count<'), 'opens on the count');
  const first = (html) => /<li class="ln-row[^"]*"><span class="ln-rank">1<\/span><span class="ln-name">([^<]+)</.exec(html)[1];
  assert.strictEqual(first(h), r.top_count.name);
  assert.ok(h.includes(`<span class="ln-rank">${r.top_rate.rank_by_count}</span><span class="ln-name">${r.top_rate.name}</span>`), 'the highest rate is shown at its rank by count');
  assert.ok(h.includes(fmt(r.top_count.count)) && h.includes(fmt(r.top_rate.rate, 1)));
  press({ rates: 'rate' });
  h = els.lnRatesFig.innerHTML;
  assert.ok(h.includes('aria-pressed="true">Per 1,000 residents<'));
  assert.strictEqual(first(h), r.top_rate.name);
  assert.ok(h.includes(`<span class="ln-rank">${r.top_count.rank_by_rate}</span><span class="ln-name">${r.top_count.name}</span>`), 'the highest count is shown at its rank by rate');
  assert.strictEqual((h.match(/class="ln-row/g) || []).length, 8 + (r.top_count.rank_by_rate > 8 ? 1 : 0), 'eight rows, and the followed municipio when it is further down');
});

test('What is near: a distance shows its own figures, every distance is in the table, and the links open the tool at the plaza', () => {
  const { els, press, fmt } = page('en');
  const n = LEARN.figures.near;
  let h = els.lnNearFig.innerHTML;
  const def = n.rings.findIndex(r => r.m === 800);
  assert.ok(h.includes(`data-ring="${def}" aria-pressed="true"`), 'opens on 800 m, the tool\'s own first distance');
  for (const r of n.rings) assert.ok(h.includes(`<td>${fmt(r.places)}</td><td>${fmt(r.residents)}</td><td>${fmt(r.km2, 1)}</td>`), `${r.m} m is in the table`);
  assert.ok(h.includes('<b>4 times</b>'), 'twice the distance, four times the area');
  press({ ring: '0' });
  h = els.lnNearFig.innerHTML;
  assert.ok(h.includes('data-ring="0" aria-pressed="true"') && h.includes('This is the shortest distance.'));
  assert.ok(h.includes(`<b>${fmt(n.rings[0].places)}</b>`));
  assert.strictEqual(els.lnNearTry.href, `index.html#c=${n.lat},${n.lng},16&l=places&mt=b:study:saAroundH`);
  assert.strictEqual(els.lnNearRings.href, `index.html#c=${n.lat},${n.lng},16&l=stops,rings`);
});

test('step 5: the tools\' own limits, the parts of a GEOID, and every lesson has a card', () => {
  const { els, fmt } = page('en');
  const F = LEARN.figures;
  let h = els.lnOwndataFig.innerHTML;
  assert.ok(h.includes(`up to ${fmt(F.owndata.max_points)} points`) && h.includes(`"fewer than ${fmt(F.owndata.min_shown)}"`));
  h = els.lnQgisFig.innerHTML;
  assert.ok(h.includes(`<b>${F.qgis.geoid.state}</b>`) && h.includes(`<b>${F.qgis.geoid.subdivision}</b>`) && h.includes('EPSG:32161'));
  assert.strictEqual(LEARN.planned, 0);
  assert.strictEqual(els.lnMore.textContent, '', 'no "more lessons are planned" line once all are built');
});

test('step 4: two sizes of area, a correlation at each, and what is counted and not drawn', () => {
  const { els, fmt } = page('en');
  const F = LEARN.figures;
  let h = els.lnAreasizeFig.innerHTML;
  assert.ok(h.includes(`<b>${F.areasize.spread.municipality}</b>`) && h.includes(`${fmt(F.areasize.barrio.above)} barrios are above`));
  assert.ok(!h.includes(F.areasize.spread.high.barrio), 'the barrios of the widest spread are not named');
  h = els.lnCauseFig.innerHTML;
  assert.strictEqual((h.match(/<circle /g) || []).length, F.cause.muni.points.filter(p => p[0] != null && p[1] != null).length, 'one dot for each municipio');
  assert.ok(h.includes(`<b>r = ${fmt(F.cause.muni.r, 2)}</b>`) && h.includes(`<b>r = ${fmt(F.cause.barrio.r, 2)}</b>`));
  h = els.lnLeftoutFig.innerHTML;
  assert.ok(h.includes(`<b>${fmt(F.leftout.withheld)}</b>`) && h.includes(fmt(F.leftout.reasons.holiday_rental)));
});

test('step 3: a barrio\'s row, the points in no barrio, the classes by method and the margins by size', () => {
  const { els, press, fmt } = page('en');
  const F = LEARN.figures;
  let h = els.lnAttributesFig.innerHTML;
  assert.ok(h.includes(`<b>${F.attributes.barrio}</b>`) && h.includes(F.attributes.geoid) && h.includes(`${fmt(F.attributes.residents[0])} ± ${fmt(F.attributes.residents[1])}`));
  h = els.lnRelationsFig.innerHTML;
  assert.ok(h.includes(`<b>${fmt(F.relations.in_barrio)}</b>`) && h.includes(`<b>${fmt(F.relations.loose)}</b>`) && h.includes(`${fmt(F.relations.median_m)} m`));
  assert.strictEqual(F.classes, undefined, 'the classes of lesson A4 are not part of the page: the lesson loads them when it is opened');
  h = els.lnSureFig.innerHTML;
  assert.ok(h.includes(`<b>${F.sure.window}</b>`) && h.includes(`<td>${fmt(F.sure.barrio.flagged)}</td>`) && h.includes(F.sure.small.barrio));
  const R = require(path.join(SITE, 'js', 'core', 'reliability.js'));
  assert.strictEqual(R.MOE_SHARE, 0.3, 'learn.py flags with the map\'s own share');
});

test('step 2: the count by barrio, the overlay, the walk beside its ring, the gauges and the hexagons', async () => {
  const { els, press, fmt } = page('en');
  const F = LEARN.figures;
  let h = els.lnCountFig.innerHTML;
  assert.ok(h.includes(`<b>${fmt(F.count.mean, 1)}</b>`) && h.includes(`<b>${fmt(F.count.median)}</b>`) && h.includes(F.count.max_barrio));
  assert.strictEqual((h.match(/class="ln-row"/g) || []).length, F.count.hist.length, 'one bar for each class');
  assert.ok(h.includes('>none<') && h.includes(`>${fmt(F.count.bins[F.count.bins.length - 1])} or more<`));
  h = els.lnOverlayFig.innerHTML;
  assert.ok(h.includes('data-overlay="flood" aria-pressed="true"') && h.includes(`<b>${fmt(F.overlay.flood.inside)}</b>`) && h.includes(F.overlay.flood.top[0][0]));
  press({ overlay: 'protected' });
  h = els.lnOverlayFig.innerHTML;
  assert.ok(h.includes('data-overlay="protected" aria-pressed="true"') && h.includes(`<b>${fmt(F.overlay.protected.inside)}</b>`) && h.includes('inside a protected area'));
  h = els.lnNetworkFig.innerHTML;
  const ten = F.walk.steps.find(s => s.min === 10);
  assert.ok(h.includes('data-walk="1" aria-pressed="true"') && h.includes(`<b>${fmt(ten.residents)}</b>`) && h.includes(fmt(ten.ring_residents)), 'opens on 10 minutes, with the ring beside it');
  press({ walk: '3' });
  const twenty = F.walk.steps[3];
  assert.ok(els.lnNetworkFig.innerHTML.includes(`<b>${fmt(twenty.residents)}</b>`));
  assert.strictEqual(els.lnWalkTry.href, `index.html#c=${F.walk.lat},${F.walk.lng},15&mt=b:study:saWalkH`);
  h = els.lnConcentrateFig.innerHTML;
  assert.ok(h.includes(`<b>${fmt(F.hex.cells)}</b>`) && h.includes(`<b>${fmt(F.hex.half_cells)}</b>`));
  await new Promise(r => setTimeout(r, 20));   // the gauges are read from their own file
  h = els.lnBetweenFig.innerHTML;
  assert.ok(h.includes('<b>3</b> rain gauges') && h.includes(`one gauge for every <b>${fmt(F.land_km2 / 3)}</b> km`), 'counted from the file, not typed');
  assert.match(h, /nearest other gauge is 10\.6 km away/);
});

test('the glossary pop-up links to the lesson that teaches the term, when there is one', () => {
  const G = require(path.join(SITE, 'js', 'core', 'glossary.js'));
  global.T = (k, v) => String(k).replace(/\{(\w+)\}/g, (m, x) => (v && x in v ? v[x] : m));
  const d = ['Buffer', '', 'The area within a set distance.', 'QGIS', 'https://docs.qgis.org/', '2026-11-09', 0];
  const withLesson = G.tipHtml(d, 'buffer', { lesson: ['near', 'What is near'] });
  assert.match(withLesson, /<p class="gl-lesson"><a href="learn\.html#lesson-near">Lesson: What is near<\/a><\/p>/);
  assert.ok(!G.tipHtml(d, 'buffer', {}).includes('gl-lesson'), 'no link for a term no lesson teaches');
  delete global.T;
});

test('mt= opens a map tool once: read by the map before it rewrites its address, never written back, and only for a tool the pane has', () => {
  assert.ok(V.ONCE.has('mt'));
  assert.strictEqual(V.write('2d', '#c=18,-66,9&l=places&mt=b:study:saAroundH', { c: V.cOf(18.1, -66.2, 10) }), '#c=18.1000,-66.2000,10&l=places', 'mt= is dropped when the map writes its address');
  const app = read('js/app.js');
  const re = /const MT_LINK = \((\/.+?\/)\.exec\(location\.hash\)/.exec(app);
  assert.ok(re, 'app.js reads mt= from the address as it came');
  const rx = eval(re[1]);
  const got = (h) => (rx.exec(h) || [])[1] || null;
  assert.strictEqual(got('#c=18,-66,16&l=places&mt=b:study:saAroundH'), 'b:study:saAroundH');
  assert.strictEqual(got('#mt=l:lySlope'), 'l:lySlope');
  assert.strictEqual(got('#Ponce&format=x'), null, 'a key that only ends in mt is not the request');
  assert.strictEqual(got('#mt=<img src=x>'), null, 'only the characters a tool code has');
  assert.match(app, /function openToolLink\(spec\) \{\s*if \(!Array\.from\(document\.querySelectorAll\('#tab-maptools \[data-mt\]'\)\)\.some\(b => b\.dataset\.mt === spec\)\) return;/, 'a code no button has opens nothing');
  assert.match(app, /performance\.mark\('ready'\);[^\n]*\n\s*if \(MT_LINK\) openToolLink\(MT_LINK\);/, 'the tool opens once the map is ready');
  const tools = new Set(Array.from(read('index.html').matchAll(/class="mt-tool" data-mt="([^"]+)"/g), m => m[1]));
  for (const l of LEARN.lessons) for (const t of l.tools) assert.ok(tools.has(t.mt), `${l.id}: ${t.mt} is a tool of the map`);
});

test('the help texts load on a map where the Analysis engine has not loaded (no global TK), and leave no TK behind for economy.js to trip on', () => {
  const HELP = {}, ctx = { HELP, T: (s) => s, Object };
  vm.runInNewContext(read('js/help.js'), ctx);
  assert.strictEqual(HELP.flood[0], 'Flood zones');
  assert.strictEqual(vm.runInContext('typeof TK', vm.createContext(ctx)), 'undefined', 'TK stays inside help.js');
  assert.match(read('js/app.js'), /js\/help\.js\?v=14/);
});

// ---- the lessons the visitor does (HANDOFF decision 137, step 1; docs/learn.md "Lessons you do"): the kit, and lesson A4 as the model ----
const DO = (id) => { const js = read(`js/learn_do_${id}_data.js`), at = `window.LEARN_DO.${id} = `; return JSON.parse(js.slice(js.indexOf(at) + at.length, js.lastIndexOf(';'))); };
const MAP = (() => { const js = read('js/learn_map.js'); return JSON.parse(js.slice(js.indexOf('{'), js.lastIndexOf('}') + 1)); })();
const Classify = require(path.join(SITE, 'js', 'core', 'classify.js'));
const SPANISH = Object.assign({}, ...['learn_kit', 'learn_do_classes'].map(s => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', s + '.json'), 'utf8'))));
const tick = () => new Promise(r => setImmediate(r));

// the kit, and the lessons asked for, run on a page that is only its named elements; the controls are pressed as the page's one listener hears them
function doing(lang, lessons = []) {
  const els = {}, handlers = {}, said = [];
  const el = (id) => (els[id] = els[id] || { id, innerHTML: '', textContent: '', hidden: true });
  const fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => (v && k in v ? v[k] : m));
  const word = (k, v) => fill(lang === 'es' ? SPANISH[k] : k, v);
  const Core = { classify: Classify, minimap: require(path.join(SITE, 'js', 'core', 'minimap.js')) };
  const I18N = { lang, load: () => Promise.resolve() };
  const ctx = {
    window: { LEARN_DO: { classes: DO('classes') }, LEARN_MAP: MAP, Core, I18N }, Core, I18N,
    document: { getElementById: el, addEventListener: (type, fn) => { handlers[type] = fn; }, body: { appendChild: () => {} },
      createElement: () => ({ setAttribute: () => {}, set textContent(v) { said.push(v); } }) },
    T: word, Th: word, fmt, esc: (s) => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'),
  };
  vm.createContext(ctx);
  vm.runInContext(read('js/learn_kit.js'), ctx);
  for (const l of lessons) vm.runInContext(read(`js/learn_do_${l}.js`), ctx);
  const only = (sel, o) => ({ target: { closest: (s) => (s === sel ? o : null) } });
  return {
    els, el, said, fmt, Kit: ctx.window.LearnKit,
    press: (lk, act, v, off) => handlers.click(only('button[data-lk]', { dataset: { lk, act, v: String(v) }, getAttribute: () => (off ? 'true' : null) })),
    slide: (lk, act, v) => handlers.input(only('input[type="range"][data-lk]', { dataset: { lk, act }, value: String(v) })),
    choose: (lk, act, v) => handlers.change(only('select[data-lk]', { dataset: { lk, act }, value: String(v) })),
    type: (lk, v) => handlers.submit({ preventDefault: () => {}, target: { closest: (s) => (s === 'form[data-lk]' ? { dataset: { lk }, querySelector: () => ({ value: v }) } : null) } }),
    place: (lk, i) => handlers.click({ target: { closest: (s) => (s === '[data-i]' ? { dataset: { i: String(i) } } : s === '[data-lk-map]' ? { dataset: { lkMap: lk } } : null) } }),
  };
}
const count = (h, re) => (h.match(re) || []).length;

test('the kit, choose one: any option can be tried, and each says why', () => {
  const { el, Kit, press, said } = doing('en');
  const heard = [];
  Kit.choose(el('q'), { id: 'q', q: 'Which?', options: [{ label: 'A', why: 'because a' }, { label: 'B', right: true, why: 'because <b>b</b>' }, { label: 'C', why: 'because c' }], done: (i, ok) => heard.push([i, ok]) });
  let h = el('q').innerHTML;
  assert.strictEqual(count(h, /<button type="button" class="lk-opt" /g), 3, 'three buttons, none tried');
  assert.ok(!h.includes('lk-say'), 'no answer before a choice');
  assert.ok(h.includes('<p class="lk-print"><b>Answer: B.</b> because <b>b</b></p>'), 'on paper, the answer and its reason');
  press('q', 'pick', 0);
  h = el('q').innerHTML;
  assert.ok(h.includes('<p class="lk-say lk-no"><b>Not quite.</b> because a</p>'));
  assert.ok(h.includes('class="lk-opt lk-no" data-lk="q" data-act="pick" data-v="0" aria-pressed="true"'));
  press('q', 'pick', 1);
  h = el('q').innerHTML;
  assert.ok(h.includes('<p class="lk-say lk-yes"><b>Right.</b> because <b>b</b></p>'));
  assert.ok(h.includes('class="lk-opt lk-no" data-lk="q" data-act="pick" data-v="0" aria-pressed="false"'), 'an option already tried stays marked');
  assert.ok(h.includes('class="lk-opt lk-yes" data-lk="q" data-act="pick" data-v="1" aria-pressed="true"'));
  assert.deepStrictEqual(heard, [[0, false], [1, true]]);
  assert.deepStrictEqual(said, ['Not quite. because a', 'Right. because b'], 'read to a screen reader as text, without the markup');
});

test('the kit, estimate a number: low, high, close enough, right, and the answer on request', () => {
  const { el, Kit, type, press } = doing('en');
  assert.deepStrictEqual([['', 180, .1], ['abc', 180, .1], ['180', 180, .1], ['162', 180, .1], ['198', 180, .1], ['161', 180, .1], ['199', 180, .1], ['179', 180, 0], [' 180 ', 180, 0]].map(a => Kit.judge(...a)),
    ['none', 'none', 'exact', 'close', 'close', 'low', 'high', 'low', 'exact']);
  const heard = [];
  Kit.estimate(el('n'), { id: 'n', q: 'How many?', answer: 180, within: 0.1, why: 'a fifth', done: (r) => heard.push(r) });
  assert.ok(el('n').innerHTML.includes('<form class="lk-ask" data-lk="n" novalidate><label class="lk-q" for="lk-n">How many?</label>'), 'a form: Enter checks the number');
  type('n', '');
  assert.ok(el('n').innerHTML.includes('Type a number first.'));
  type('n', '120');
  assert.ok(el('n').innerHTML.includes('<b>Too low.</b> Try a higher number.') && el('n').innerHTML.includes('value="120"'), 'the number typed stays in its box');
  type('n', '300');
  assert.ok(el('n').innerHTML.includes('<b>Too high.</b> Try a lower number.'));
  type('n', '190');
  assert.ok(el('n').innerHTML.includes('<b>Close enough.</b> The answer is 180. a fifth'));
  type('n', '180');
  assert.ok(el('n').innerHTML.includes('<b>Right.</b> a fifth'));
  press('n', 'show');
  assert.ok(el('n').innerHTML.includes('<p class="lk-say lk-yes"><b>Answer: 180.</b> a fifth</p>'));
  assert.deepStrictEqual(heard, ['none', 'low', 'high', 'close', 'exact', 'shown']);
});

test('the kit, put in order and put in groups: by buttons, never by dragging', () => {
  const { el, Kit, press } = doing('en');
  const items = [{ key: 'b', label: 'Bee' }, { key: 'a', label: 'Ant' }, { key: 'c', label: 'Cat' }], heard = [];
  Kit.order(el('o'), { id: 'o', q: 'Order', items, answer: ['a', 'b', 'c'], why: 'by the alphabet', done: (ok) => heard.push(ok) });
  const names = () => [...el('o').innerHTML.matchAll(/<li><span>(\w+)<\/span>/g)].map(m => m[1]);
  assert.deepStrictEqual(names(), ['Bee', 'Ant', 'Cat']);
  assert.ok(el('o').innerHTML.includes('data-act="up" data-v="0" aria-label="Move up: Bee" aria-disabled="true"') && el('o').innerHTML.includes('data-act="down" data-v="2" aria-label="Move down: Cat" aria-disabled="true"'));
  press('o', 'check');
  assert.ok(el('o').innerHTML.includes('<b>Not quite.</b> 1 of 3 are in the right place.'));
  press('o', 'up', 0);
  assert.deepStrictEqual(names(), ['Bee', 'Ant', 'Cat'], 'the first cannot go higher');
  press('o', 'up', 1);
  assert.deepStrictEqual(names(), ['Ant', 'Bee', 'Cat']);
  assert.ok(!el('o').innerHTML.includes('lk-say'), 'a move clears the last answer');
  press('o', 'check');
  assert.ok(el('o').innerHTML.includes('<b>Right.</b> by the alphabet'));
  assert.deepStrictEqual(heard, [false, true]);
  assert.ok(!/drag/i.test(read('js/learn_kit.js').replace(/\/\*[\s\S]*?\*\//, '').replace(/\/\/.*$/gm, '')), 'no drag event anywhere in the kit');

  const things = [{ key: 'r', label: 'Rain' }, { key: 'p', label: 'Poverty rate' }], groups = [{ key: 'count', label: 'Count' }, { key: 'rate', label: 'Rate' }];
  Kit.group(el('g'), { id: 'g', q: 'Group', items: things, groups, answer: { r: 'count', p: 'rate' }, why: 'divided or not' });
  press('g', 'check');
  assert.ok(el('g').innerHTML.includes('Choose a group for each one first.'));
  press('g', 'put', '0:rate'); press('g', 'put', '1:rate');
  assert.ok(el('g').innerHTML.includes('data-v="0:rate" aria-pressed="true"') && el('g').innerHTML.includes('data-v="0:count" aria-pressed="false"'));
  press('g', 'check');
  assert.ok(el('g').innerHTML.includes('<b>Not quite.</b> 1 of 2 are in the right group.'));
  press('g', 'put', '0:count'); press('g', 'check');
  assert.ok(el('g').innerHTML.includes('<b>Right.</b> divided or not'));
});

test('the kit, the controls of a figure: a switch, a stepper, a slider, a menu of places and the small map', () => {
  const { Kit, press, slide, choose, place } = doing('en');
  const chips = Kit.chips('f', 'm', [{ v: 'a', label: 'A' }, { v: 'b', label: 'B' }], 'b', 'Method');
  assert.ok(chips.includes('role="group" aria-label="Method"') && chips.includes('data-v="a" aria-pressed="false">A<') && chips.includes('data-v="b" aria-pressed="true">B<'));
  const step = (value) => Kit.stepper('f', 'k', { value, min: 3, max: 7, label: 'Classes', less: 'Fewer', more: 'More' });
  assert.ok(step(3).includes('data-v="-1" aria-label="Fewer" aria-disabled="true"') && step(3).includes('data-v="1" aria-label="More" aria-disabled="false"'));
  assert.ok(step(7).includes('data-v="1" aria-label="More" aria-disabled="true"') && step(5).includes('<output class="lk-val">5</output>'));
  const sl = Kit.slider('f', 'limit', { min: 40, max: 60, step: 0.1, value: 50.3, label: 'Limit', text: '50.3%' });
  assert.ok(sl.startsWith('<input type="range"') && sl.includes('min="40" max="60" step="0.1" value="50.3" aria-label="Limit" aria-valuetext="50.3%"'), 'the browser\'s own slider: the arrow keys move it');
  const pick = Kit.picker('f', 'pick', ['Yauco', 'Adjuntas', 'Ponce'], 2, { label: 'Follow', none: 'None' });
  assert.deepStrictEqual([...pick.matchAll(/<option value="(-?\d+)"( selected)?>([^<]+)</g)].map(m => [m[1], !!m[2], m[3]]), [['-1', false, 'None'], ['1', false, 'Adjuntas'], ['2', true, 'Ponce'], ['0', false, 'Yauco']], 'in the order of the alphabet, each with its own number');
  const map = Kit.map('f', MAP, MAP.d.map(() => '#BDE0F2'), { label: 'The municipios', titles: MAP.names, picked: 3 });
  assert.strictEqual(count(map, /<path d="M[^"]+" fill="#BDE0F2" data-i="\d+">/g), 78, 'a place for each municipio, each with its number');
  assert.ok(map.startsWith('<figure class="ln-fig lk-map" data-lk-map="f">') && map.includes(`<title>${MAP.names[3]}</title>`) && map.includes('aria-label="The municipios"'));
  assert.ok(map.includes(`pointer-events="none"><path d="${MAP.d[3]}"/></g></svg>`), 'the place picked is outlined');
  const heard = [];
  Kit.on('f', (what, v, c, how) => heard.push([what, v, how]));
  press('f', 'm', 'a'); press('f', 'k', 1, true); slide('f', 'limit', 51.2); choose('f', 'pick', 4); place('f', 9);
  assert.deepStrictEqual(heard, [['m', 'a', undefined], ['limit', '51.2', 'input'], ['pick', '4', undefined], ['pick', '9', undefined]], 'a button at its end (aria-disabled) is not heard');
});

test('Colors and classes, the part the visitor does: every answer is the data\'s, and the figure is cut by the map\'s own code', async () => {
  const D = DO('classes'), { els, press, slide, choose, place, type, fmt } = doing('en', ['classes']);
  assert.strictEqual(els.lnClassesFig.innerHTML, '', 'nothing is drawn before the Spanish of the kit and of the lesson is in');
  await tick();
  const pool = D.values.filter(v => v != null).sort((a, b) => a - b), pct = (v) => fmt(+v.toFixed(1), 1);
  const counts = (m, k) => { const b = Classify.make(pool, { method: m, k }); return Array.from({ length: k }, (_, c) => D.values.filter(v => Classify.classOf(b, v, k) === c).length); };
  const now = (n, x) => `The darkest class holds <b>${n}</b> of the 78 municipios. It starts at <b>${x}%</b>.`;
  // guess first: the options and the right one are the data file's
  let h = els.lnClassesGuess.innerHTML;
  assert.deepStrictEqual([...h.matchAll(/data-v="\d+" aria-pressed="false">(\d+)</g)].map(m => +m[1]), D.guess.options);
  const whys = new Set();
  D.guess.options.forEach((x, i) => {
    press('classesGuess', 'pick', i);
    const say = /<p class="lk-say (lk-\w+)"><b>([^<]+)<\/b> ([^<]+)<\/p>/.exec(els.lnClassesGuess.innerHTML);
    assert.strictEqual(say[2], x === D.guess.answer ? 'Right.' : 'Not quite.', String(x));
    whys.add(say[3]);
  });
  assert.strictEqual(whys.size, D.guess.options.length, 'a reason of its own for each option');
  assert.strictEqual(D.guess.answer, counts('quantile', 5)[4]);
  // the figure starts as the map draws the layer: five classes, in quantiles, in the layer's own colors
  h = els.lnClassesView1.innerHTML;
  assert.strictEqual(count(h, /<path d="M[^"]+" fill="#[0-9A-F]{6}" data-i="\d+">/g), 78);
  assert.strictEqual(count(h, /<circle /g), 78, 'one dot for each municipio');
  D.ramp.forEach(c => assert.ok(h.includes(`fill="${c}"`) && h.includes(`style="background:${c}"`), c));
  assert.deepStrictEqual([...h.matchAll(/<td>(\d+)<\/td>/g)].map(m => +m[1]), counts('quantile', 5));
  assert.ok(h.includes(now(D.guess.answer, pct(D.back.by.quantile))));
  assert.ok(els.lnClassesCtl1.innerHTML.includes('data-act="m" data-v="quantile" aria-pressed="true"') && els.lnClassesCtl2.innerHTML.includes('data-act="m" data-v="quantile" aria-pressed="true"'));
  // another method, from the first set of controls: both sets and both maps follow; the challenge counts only its own controls
  press('classes1', 'm', 'equal');
  assert.ok(els.lnClassesView1.innerHTML.includes(now(D.guess.equal, pct(D.back.answer))), 'the limit the real map shows in equal intervals');
  assert.ok(els.lnClassesView2.innerHTML.includes(now(D.guess.equal, pct(D.back.answer))));
  assert.ok(els.lnClassesCtl2.innerHTML.includes('data-act="m" data-v="equal" aria-pressed="true"'));
  assert.ok(D.guess.equal < D.goals.few && !els.lnClassesGoals.innerHTML.includes('lk-done'), 'a goal is done only with the challenge\'s own controls');
  // the number of classes: other colors along the same ramp, and no further than the registry allows
  press('classes1', 'k', 1);
  assert.deepStrictEqual([...els.lnClassesView1.innerHTML.matchAll(/<td>(\d+)<\/td>/g)].map(m => +m[1]), counts('equal', 6));
  for (let i = 0; i < 5; i++) press('classes1', 'k', 1);
  assert.strictEqual(count(els.lnClassesView1.innerHTML, /<tr><th scope="row">/g), D.k_max);
  for (let i = 0; i < 9; i++) press('classes1', 'k', -1);
  assert.strictEqual(count(els.lnClassesView1.innerHTML, /<tr><th scope="row">/g), D.k_min);
  // the challenge: both goals can be reached with its controls, and each says why
  press('classes2', 'm', 'quantile');
  let g = els.lnClassesGoals.innerHTML;
  assert.strictEqual(count(g, /class="lk-done"/g), 1);
  assert.ok(g.includes(`<b>Done.</b> Quantiles put about the same number in each class. With ${D.k_min} classes, the darkest holds ${counts('quantile', D.k_min)[D.k_min - 1]} of the 78 municipios.`));
  press('classes2', 'k', 1); press('classes2', 'k', 1); press('classes2', 'm', 'equal');
  g = els.lnClassesGoals.innerHTML;
  assert.strictEqual(count(g, /class="lk-done"/g), 2);
  assert.ok(g.includes(`The top step holds ${D.guess.equal} of the 78 municipios.`) && g.includes(`The darkest class went from ${D.guess.equal} to ${counts('quantile', D.k_min)[D.k_min - 1]} municipios because the classes changed.`));
  // a municipio followed: from the menu, or from a place on either map
  const ponce = D.names.indexOf('Ponce'), cls = (m, i) => { const b = Classify.make(pool, { method: m, k: 5 }); return Classify.classOf(b, D.values[i], 5) + 1; };
  choose('classes1', 'pick', ponce);
  assert.ok(els.lnClassesFollow.innerHTML.includes(`<b>Ponce</b>, ${fmt(D.values[ponce], 1)}%: class ${cls('quantile', ponce)} of 5 in quantiles, class ${cls('equal', ponce)} in equal intervals and class ${cls('jenks', ponce)} in natural breaks.`));
  assert.ok(els.lnClassesView2.innerHTML.includes(`pointer-events="none"><path d="${MAP.d[ponce]}"/>`), 'outlined on both maps');
  place('classes2', 0);
  assert.ok(els.lnClassesFollow.innerHTML.includes(`<b>${D.names[0]}</b>`));
  choose('classes1', 'pick', -1);
  assert.strictEqual(els.lnClassesFollow.innerHTML, '');
  // the question on the real map and the two practice questions
  h = els.lnClassesBack.innerHTML;
  assert.deepStrictEqual([...h.matchAll(/aria-pressed="false">([\d.]+)%</g)].map(m => +m[1]), D.back.options);
  D.back.options.forEach((x, i) => { press('classesBack', 'pick', i); assert.strictEqual(els.lnClassesBack.innerHTML.includes('<b>Right.</b>'), x === D.back.answer, String(x)); });
  assert.ok(els.lnClassesCheck.innerHTML === '<div id="lnClassesP1"></div><div id="lnClassesP2"></div>', 'the two questions written into the page give way to the lesson\'s own');
  assert.ok(els.lnClassesP1.innerHTML.includes(`Puerto Rico has ${fmt(D.practice.fifth.n)} barrios.`));
  type('classesP1', String(D.practice.fifth.answer));
  assert.ok(els.lnClassesP1.innerHTML.includes('<b>Right.</b>'));
  type('classesP1', String(Math.round(D.practice.fifth.answer / 2)));
  assert.ok(els.lnClassesP1.innerHTML.includes('<b>Too low.</b>'));
  ['quantile', 'equal', 'jenks'].forEach((m, i) => { press('classesP2', 'pick', i); assert.strictEqual(els.lnClassesP2.innerHTML.includes('<b>Right.</b>'), m === D.practice.skew.answer, m); });
  assert.ok(els.lnClassesP2.innerHTML.includes(`${D.practice.skew.name} has ${fmt(D.practice.skew.max)}`));

  // a limit moved by hand: the classes are the map's own "manual" classes, no method is pressed, and the slider in use stays in place
  const two = doing('en', ['classes']);
  await tick();
  const before = two.els.lnClassesCtl2.innerHTML, edges = Classify.make(pool, { method: 'quantile', k: 5 }).edges, top = +(pool[pool.length - 1] - 0.5).toFixed(1);
  two.slide('classes2', 'limit', top);
  const b = Classify.make(pool, { method: 'manual', k: 5, edges: [...edges.slice(1, 4), top] }), above = D.values.filter(v => Classify.classOf(b, v, 5) === 4).length;
  assert.ok(two.els.lnClassesView2.innerHTML.includes(now(above, pct(top))));
  assert.strictEqual(two.els.lnClassesCtl2.innerHTML, before, 'the slider being moved is not drawn again');
  assert.ok(!two.els.lnClassesCtl1.innerHTML.includes('aria-pressed="true"') && two.els.lnClassesCtl1.innerHTML.includes(`value="${top}"`), 'the other set of controls shows the same limit, and no method');
  assert.ok(above < D.goals.few && two.els.lnClassesGoals.innerHTML.includes(`<b>Done.</b> You moved the limit up to ${pct(top)}%. The darkest class now holds ${above} of the 78 municipios.`));
  assert.ok(two.said.some(s => s.startsWith('Done. You moved the limit up')), 'a goal reached is read to a screen reader');
});

test('Colors and classes in Spanish: the kit and the lesson speak it, in usted', async () => {
  const D = DO('classes'), { els, press, type } = doing('es', ['classes']);
  await tick();
  assert.ok(els.lnClassesGuess.innerHTML.includes('Un mapa ordena los 78 municipios en cinco clases'));
  press('classesGuess', 'pick', D.guess.options.indexOf(D.guess.answer));
  assert.ok(els.lnClassesGuess.innerHTML.includes('<b>Correcto.</b>'));
  assert.ok(els.lnClassesCtl1.innerHTML.includes('>Cuantiles<') && els.lnClassesCtl1.innerHTML.includes('aria-label="Una clase menos"'));
  assert.ok(els.lnClassesView1.innerHTML.includes('La clase más oscura contiene <b>'));
  assert.ok(els.lnClassesGoals.innerHTML.includes('Deje menos de <b>'));
  type('classesP1', '1');
  assert.ok(els.lnClassesP1.innerHTML.includes('<b>Muy bajo.</b> Pruebe un número más alto.'));
  for (const id of ['lnClassesGuess', 'lnClassesFig', 'lnClassesCtl1', 'lnClassesView1', 'lnClassesGoals', 'lnClassesBack', 'lnClassesP1', 'lnClassesP2'])
    for (const en of ['The darkest', 'Quantiles', 'Equal intervals', 'Natural breaks', 'Check', 'Answer', 'municipios in', 'Follow a'])
      assert.ok(!els[id].innerHTML.includes(en), `${id} still says "${en}"`);
});

test('a lesson the visitor does loads when it is opened: its scripts are not in the page', () => {
  const { asked, els } = page('en');
  const html = read('learn.html'), srcs = asked.map(s => s.src);
  assert.deepStrictEqual(srcs.map(s => s.replace(/\?v=\d+$/, '')), ['js/core/text.js', 'js/learn_kit.js', 'js/core/classify.js', 'js/core/minimap.js', 'js/learn_map.js', 'js/learn_do_classes_data.js', 'js/learn_do_classes.js'],
    'the kit first, then what the lesson needs, its own script last');
  for (const s of asked) {
    assert.match(s.src, /\?v=\d+$/, s.src);
    assert.strictEqual(s.async, false, 'run in the order asked');
    assert.ok(fs.existsSync(path.join(SITE, s.src.split('?')[0])), s.src);
    assert.ok(!html.includes(s.src.split('?')[0]), `${s.src} is not part of the page's first load`);
  }
  assert.strictEqual(els.lnClassesFig, undefined, 'the page script draws nothing of the lesson');
  // the modules of the map load here at the version every other page asks for, so a visitor holds one copy
  const all = fs.readdirSync(SITE).filter(f => f.endsWith('.html')).map(read).join('') + fs.readdirSync(path.join(SITE, 'js')).filter(f => f.endsWith('.js')).map(f => read('js/' + f)).join('');
  for (const m of ['text', 'classify', 'minimap']) assert.strictEqual(new Set([...all.matchAll(new RegExp(`core/${m}\\.js\\?v=(\\d+)`, 'g'))].map(x => x[1])).size, 1, `one version of core/${m}.js`);
  const lessons = LEARN.lessons.filter(l => l.do).map(l => l.id);
  assert.deepStrictEqual(lessons, ['classes']);
  assert.ok(html.includes('<section class="block lesson" id="lesson-classes" data-lesson="classes" data-do="classes">'));
});
