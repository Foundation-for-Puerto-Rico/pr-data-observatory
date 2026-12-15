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

// learn_page.js run on a page that is only its named elements: what it writes into each is what a visitor reads. The figures of the lessons
// (learn_figs.js) are drawn when a lesson is open: whole() is the page with every lesson open (learn.html?view=all).
// opts: hash and search are the address it opens at; kept is what the browser already holds under twin.learn; store: false is a browser that keeps nothing
function page(lang, opts = {}) {
  const els = {};
  const el = (id) => (els[id] = els[id] || { id, innerHTML: '', textContent: '', href: '', hidden: false, dataset: {}, attrs: {}, setAttribute(k, v) { this.attrs[k] = v; } });
  const held = new Map(opts.kept == null ? [] : [['twin.learn', opts.kept]]), wrote = [];   // wrote: every write to the browser's store, in order
  const store = { getItem: (k) => (held.has(k) ? held.get(k) : null), setItem: (k, v) => { wrote.push([k, v]); held.set(k, String(v)); }, removeItem: (k) => { wrote.push([k]); held.delete(k); } };
  const win = { LEARN, I18N: { lang }, addEventListener: (type, fn) => { (heard[type] = heard[type] || []).push(fn); } };   // heard: what the page listens for on the window
  Object.defineProperty(win, 'localStorage', { get() { if (opts.store === false) throw new Error('no storage here'); return store; } });
  const fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => (v && k in v ? v[k] : m));
  const handlers = {}, heard = {}, asked = [];   // asked: the scripts the page adds by itself, in order
  const ctx = {
    window: win, I18N: { lang }, location: { hash: opts.hash || '', search: opts.search || '' }, console, URLSearchParams,
    document: { getElementById: el, querySelector: () => null, addEventListener: (type, fn) => { (handlers[type] = handlers[type] || []).push(fn); }, createElement: () => ({}),
      // a script the page adds: the figures' file is run, as a browser would; the files of a lesson the visitor does are only recorded (they have their own tests)
      head: { appendChild: (s) => { asked.push(s); if (/^js\/learn_figs\.js\?v=\d+$/.test(s.src)) vm.runInContext(read('js/learn_figs.js'), ctx); if (s.onload) s.onload(); } } },
    T: (k, v) => fill(k, v), Th: (k, v) => fill(k, v), Tn: (n, one, other) => fill(n === 1 ? one : other, { n }),
    fetchJson: () => Promise.resolve(GAUGES),
    fmt, esc: (s) => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'),
  };
  ctx.window.Core = undefined;
  vm.createContext(ctx);
  vm.runInContext(read('js/learn_page.js'), ctx);
  const press = (data) => { for (const fn of handlers.click) fn({ target: { closest: () => ({ dataset: data }) } }); };   // the page and the figures each listen
  const go = (hash) => { ctx.location.hash = hash; for (const fn of heard.hashchange) fn(); };   // a link of the page, or the browser's back button
  const open = () => LEARN.lessons.map(l => l.id).filter(id => !el('lesson-' + id).hidden);   // the lessons on the screen
  return { els, press, fmt, asked, go, open, held, wrote };
}

const whole = (lang) => page(lang, { search: '?view=all' });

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
    // the path: the four parts in order, each with its letter, name and goal, and its lessons in the order of their codes
    const stages = cards.split('<div class="ln-stage">').slice(1);
    assert.deepStrictEqual(stages.map(s => /<h3 id="part-(\w+)">/.exec(s)[1]), LEARN.parts.map(p => p.id));
    LEARN.parts.forEach((p, i) => {
      assert.ok(stages[i].includes(`<span class="ln-letter">${p.letter}</span>${p.name[lang]}</h3><p>${p.goal[lang]}</p><ol class="ln-cards">`), `${p.id}: its name and goal in ${lang}`);
      const codes = [...stages[i].matchAll(/<span class="ln-code">([A-Z])(\d+)/g)];
      assert.ok(codes.length && codes.every(c => c[1] === p.letter), `${p.id}: only its own lessons`);
      assert.deepStrictEqual(codes.map(c => +c[2]), codes.map((c, k) => k + 1), `${p.id}: in order`);
    });
    assert.ok(!cards.includes('ln-done') && !cards.includes('ln-count'), 'no mark before the visitor sets one');
    assert.strictEqual(els.lnStart.innerHTML, `<a class="btn primary" href="#lesson-shapes">Start with A1: ${LEARN.lessons.find(l => l.id === 'shapes').title[lang]}</a>`);
    if (LEARN.planned) assert.match(els.lnMore.textContent, new RegExp(`^${LEARN.planned} more lessons are planned\\.$`));
    else assert.strictEqual(els.lnMore.textContent, '', 'every lesson is built: no "planned" line');
  }
});

test('What is near: a distance shows its own figures, every distance is in the table, and the links open the tool at the plaza', () => {
  const { els, press, fmt } = whole('en');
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
  const { els, fmt } = whole('en');
  const F = LEARN.figures;
  let h = els.lnOwndataFig.innerHTML;
  assert.ok(h.includes(`up to ${fmt(F.owndata.max_points)} points`) && h.includes(`"fewer than ${fmt(F.owndata.min_shown)}"`));
  h = els.lnQgisFig.innerHTML;
  assert.ok(h.includes(`<b>${F.qgis.geoid.state}</b>`) && h.includes(`<b>${F.qgis.geoid.subdivision}</b>`) && h.includes('EPSG:32161'));
  assert.strictEqual(LEARN.planned, 0);
  assert.strictEqual(els.lnMore.textContent, '', 'no "more lessons are planned" line once all are built');
});

test('step 4: two sizes of area, a correlation at each, and what is counted and not drawn', () => {
  const { els, fmt } = whole('en');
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

test('step 3: the lessons of Read a map draw themselves: the page holds none of their figures', () => {
  const { els } = whole('en');
  const F = LEARN.figures;
  assert.strictEqual(F.classes, undefined, 'the classes of lesson A4 are not part of the page: the lesson loads them when it is opened');
  for (const l of ['attributes', 'relations', 'sure', 'stack']) assert.strictEqual(F[l], undefined, `${l}: its values are in the lesson's own file`);
  assert.deepStrictEqual([Object.keys(F.shapes), Object.keys(F.rates)], [['cell_m'], ['top_count']], 'of a lesson the visitor does, the page keeps only what another lesson\'s figure quotes');
  for (const id of ['Shapes', 'Attributes', 'Relations', 'Classes', 'Rates', 'Sure', 'Stack']) assert.strictEqual(els[`ln${id}Fig`], undefined, `${id}: drawn by the lesson's own script, loaded when it is opened`);
  assert.ok(els.lnNearFig.innerHTML.length > 0, 'the lessons that are not yet lessons the visitor does keep their figures');
  const R = require(path.join(SITE, 'js', 'core', 'reliability.js'));
  assert.strictEqual(R.MOE_SHARE, 0.3, 'learn.py flags with the map\'s own share');
});

test('step 2: the count by barrio, the overlay, the walk beside its ring, the gauges and the hexagons', async () => {
  const { els, press, fmt } = whole('en');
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
  assert.match(read('js/app.js'), /js\/help\.js\?v=15/);
});

// ---- the lessons the visitor does (HANDOFF decision 137, step 1; docs/learn.md "Lessons you do"): the kit, and lesson A4 as the model ----
const DO = (id) => { const js = read(`js/learn_do_${id}_data.js`), at = `window.LEARN_DO.${id} = `; return JSON.parse(js.slice(js.indexOf(at) + at.length, js.lastIndexOf(';'))); };
const MAP = (() => { const js = read('js/learn_map.js'); return JSON.parse(js.slice(js.indexOf('{'), js.lastIndexOf('}') + 1)); })();
const Classify = require(path.join(SITE, 'js', 'core', 'classify.js'));
const DOING = ['shapes', 'attributes', 'relations', 'classes', 'rates', 'sure', 'stack'];   // the lessons the visitor does, in the order of the path
const SPANISH = Object.assign({}, ...['learn_kit', ...DOING.map(l => 'learn_do_' + l)].map(s => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', s + '.json'), 'utf8'))));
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
    window: { LEARN_DO: Object.fromEntries(DOING.map(l => [l, DO(l)])), LEARN_MAP: MAP, Core, I18N }, Core, I18N,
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

// ---- the six other lessons of "Read a map" (decision 137, step 3): each on the model of lesson A4, each answer the data file's ----
const cap = (id) => id[0].toUpperCase() + id.slice(1);
const said = (h) => { const m = /<p class="lk-say (lk-\w+)"><b>([^<]+)<\/b> ([\s\S]*?)<\/p>/.exec(h); return m ? [m[2], m[3]] : null; };
// every option of a question, pressed in turn: the right one is the one the data names, and at least `reasons` of them give a reason of their own
function tryAll(t, id, n, right, reasons) {
  const whys = new Set();
  assert.ok(right >= 0 && right < n, `${id}: the answer is one of the options`);
  for (let i = 0; i < n; i++) {
    t.press(id, 'pick', i);
    const s = said(t.els['ln' + cap(id)].innerHTML);
    assert.strictEqual(s[0], i === right ? 'Right.' : 'Not quite.', `${id}: option ${i}`);
    whys.add(s[1]);
  }
  assert.ok(whys.size >= reasons, `${id}: ${whys.size} reasons for ${n} options`);
}
const done = (h) => count(h, /<li class="lk-done">/g);
const fills = (h) => [...h.matchAll(/fill="(#[0-9A-Fa-f]{6})" data-i="\d+"/g)].map(x => x[1]);

test('the kit, what the lessons of Read a map added: goals, the practice questions, a switch of several, a number with decimals and a list of names', () => {
  const { el, Kit, type } = doing('en');
  assert.strictEqual(Kit.goals([{ text: 'One', done: 'because <b>a</b>' }, { text: 'Two', done: false }], 'All done'),
    '<ol class="lk-goals"><li class="lk-done">One <span class="lk-say lk-yes"><b>Done.</b> because <b>a</b></span></li><li class="">Two</li></ol>');
  assert.ok(Kit.goals([{ text: 'One', done: 'a' }, { text: 'Two', done: 'b' }], 'All done').endsWith('</ol><p class="lk-say lk-yes">All done</p>'), 'the last line comes once every goal is reached');
  el('lnDemoCheck').innerHTML = '<details>two questions written into the page</details>';
  const [p1, p2] = Kit.practice('Demo');
  assert.strictEqual(el('lnDemoCheck').innerHTML, '<div id="lnDemoP1"></div><div id="lnDemoP2"></div>');
  assert.deepStrictEqual([p1.id, p2.id], ['lnDemoP1', 'lnDemoP2']);
  const chips = Kit.chips('f', 'layer', [{ v: 'a', label: 'A' }, { v: 'b', label: 'B' }, { v: 'c', label: 'C' }], new Set(['a', 'c']), 'Layers');
  assert.deepStrictEqual([...chips.matchAll(/data-v="(\w)" aria-pressed="(\w+)"/g)].map(m => m[1] + m[2]), ['atrue', 'bfalse', 'ctrue'], 'a set: several can be on');
  Kit.estimate(el('n'), { id: 'n', q: 'What rate?', answer: 14.2, within: 0.1, d: 1, why: 'divided' });
  assert.ok(el('n').innerHTML.includes('inputmode="decimal"') && el('n').innerHTML.includes('step="any"'));
  type('n', '15');
  assert.ok(el('n').innerHTML.includes('<b>Close enough.</b> The answer is 14.2. divided'), 'the answer keeps its decimal');
  assert.strictEqual(Kit.list(['Ponce', 'Jayuya', 'Adjuntas']), 'Ponce, Jayuya, and Adjuntas');
  assert.strictEqual(doing('es').Kit.list(['Ponce', 'Jayuya', 'Isabela']), 'Ponce, Jayuya e Isabela', 'in Spanish, "e" before a name that starts with that sound');
  assert.strictEqual(Kit.list(['Ponce']), 'Ponce');
  assert.doesNotThrow(() => Kit.show('demo'), 'a page with no such lesson');
});

test('Layers and shapes, the part the visitor does: four real layers, the order the map draws them in and the kind of each', async () => {
  const D = DO('shapes'), t = doing('en', ['shapes']), { els, press, fmt } = t;
  await tick();
  const name = { places: 'Tourism places', streams: 'Streams', barrios: 'Barrios', surfheat: 'Surface heat' }, keys = D.layers.map(l => l.key);
  let h = els.lnShapesFig.innerHTML;
  for (const l of D.layers) assert.ok(h.includes(name[l.key]) && h.includes(fmt(l.n)), l.key);
  assert.ok(h.includes(`a grid of ${fmt(D.cells.across)} cells across and ${fmt(D.cells.down)} down, each ${D.cells.m} m wide`));
  assert.ok(h.includes(`around ${D.at.place} in ${D.at.municipality}`));
  assert.strictEqual(els.lnShapesTry.href, `index.html#c=${D.at.lat},${D.at.lng},14&l=places,watersheds,barrios,surfheat`, 'the map opens on the same piece, with the four layers');
  // the piece of the map: the four layers, the grid first (at the bottom), as the map draws them
  const parts = (v) => ({ cells: count(v, /<rect x=/g), areas: count(v, /<title>/g), points: count(v, /<circle /g) });
  h = els.lnShapesView1.innerHTML;
  assert.deepStrictEqual(parts(h), { cells: [...D.map.grid.cls].filter(c => /\d/.test(c)).length, areas: D.map.areas.length, points: D.map.points.length });
  assert.ok(h.indexOf('<rect x=') < h.indexOf('<title>') && h.indexOf('<title>') < h.indexOf('<circle '), 'the grid under the areas, the points on top');
  assert.ok(h.includes(`Drawn from the bottom up: <b>${D.order.map(k => name[k]).join(', ')}</b>.`));
  // a layer turned off leaves the piece; the two sets of controls and the two pieces go together
  press('shapes1', 'layer', 'surfheat');
  assert.strictEqual(parts(els.lnShapesView1.innerHTML).cells, 0);
  assert.strictEqual(els.lnShapesView2.innerHTML, els.lnShapesView1.innerHTML);
  assert.ok(els.lnShapesCtl2.innerHTML.includes('data-act="layer" data-v="surfheat" aria-pressed="false"'));
  assert.strictEqual(done(els.lnShapesGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  // upside down: the grid is drawn last and covers the rest
  press('shapes1', 'layer', 'surfheat'); press('shapes1', 'order', 'flip');
  h = els.lnShapesView1.innerHTML;
  assert.ok(h.indexOf('<circle ') < h.indexOf('<title>') && h.indexOf('<title>') < h.indexOf('<rect x='));
  assert.ok(h.includes(`Drawn from the bottom up: <b>${D.order.slice().reverse().map(k => name[k]).join(', ')}</b>.`));
  press('shapes1', 'order', 'map');
  for (const k of keys) press('shapes1', 'layer', k);
  assert.ok(els.lnShapesView1.innerHTML.includes('No layer is on.'));
  for (const k of keys) press('shapes1', 'layer', k);
  // the challenge: the vector layers alone, then the four upside down
  press('shapes2', 'layer', 'surfheat');
  let g = els.lnShapesGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes('<b>Done.</b> Points, lines and areas are left.'));
  press('shapes2', 'order', 'flip');
  assert.strictEqual(done(els.lnShapesGoals.innerHTML), 1, 'the second goal needs the four layers on');
  press('shapes2', 'layer', 'surfheat');
  g = els.lnShapesGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes('<b>Done.</b> Surface heat is now on top.') && g.includes('what is drawn last covers what was drawn before'));
  assert.ok(t.said.some(s => s.startsWith('Done. Surface heat is now on top')), 'a goal reached is read to a screen reader');
  // the questions
  tryAll(t, 'shapesGuess', 4, keys.indexOf(D.guess.answer), 4);
  press('shapesGuess', 'pick', keys.indexOf(D.guess.answer));
  assert.ok(els.lnShapesGuess.innerHTML.includes(`about ${fmt(D.guess.times)} times the points`));
  tryAll(t, 'shapesBack', 4, keys.indexOf(D.back.answer), 4);
  assert.strictEqual(els.lnShapesCheck.innerHTML, '<div id="lnShapesP1"></div><div id="lnShapesP2"></div>', 'the two questions written into the page give way to the lesson\'s own');
  const S = D.practice.sort;
  press('shapesP1', 'check');
  assert.ok(els.lnShapesP1.innerHTML.includes('Choose a group for each one first.'));
  S.items.forEach((k, i) => press('shapesP1', 'put', `${i}:point`)); press('shapesP1', 'check');
  assert.ok(els.lnShapesP1.innerHTML.includes(`<b>Not quite.</b> ${S.items.filter(k => S.answer[k] === 'point').length} of ${S.items.length} are in the right group.`));
  S.items.forEach((k, i) => press('shapesP1', 'put', `${i}:${S.answer[k]}`)); press('shapesP1', 'check');
  assert.ok(els.lnShapesP1.innerHTML.includes('<b>Right.</b>'));
  tryAll(t, 'shapesP2', 4, ['point', 'line', 'area', 'grid'].indexOf(D.practice.river.answer), 4);
});

test('What a shape knows, the part the visitor does: a row, and a join by name beside a join by code', async () => {
  const D = DO('attributes'), t = doing('en', ['attributes']), { els, press, choose, place, fmt } = t;
  await tick();
  const top = D.rows.find(r => r.name === D.top);
  let h = els.lnAttributesView1.innerHTML;
  assert.strictEqual(count(h, /<path d="M[^"]+" fill="#[0-9A-F]{6}" data-i="\d+">/g), D.rows.length, 'a place for each barrio of the municipio');
  assert.ok(h.includes(`<caption>The row of ${top.name} in the Barrios layer</caption>`), 'opens on the barrio with the most places');
  for (const v of [D.municipality, top.geoid, fmt(top.km2, 1), fmt(top.assets), fmt(top.sfha), fmt(top.lodging)]) assert.ok(h.includes(`<td>${v}</td>`), String(v));
  assert.ok(h.includes(`Joined by GEOID: the code ${top.geoid} finds <b>one row</b> of the survey. ${top.name} gains its columns: ${fmt(top.residents)} residents, and more.`));
  assert.strictEqual(els.lnAttributesTry.href, `index.html#c=${D.back.lat},${D.back.lng},13&l=barrios`, 'the map opens on that barrio');
  // by name: a barrio whose name others have finds their rows too; one with a name of its own finds one
  const shared = D.rows.findIndex(r => r.same > 1), alone = D.rows.findIndex(r => r.same === 1);
  press('attributes1', 'join', 'name'); choose('attributes1', 'pick', shared);
  h = els.lnAttributesView1.innerHTML;
  assert.ok(h.includes(`the name ${D.rows[shared].name} finds <b>${D.rows[shared].same} rows</b> of the survey`));
  assert.strictEqual(D.rows[shared].where.length, D.rows[shared].same - 1);
  for (const m of D.rows[shared].where) assert.ok(h.includes(m), m);
  place('attributes1', alone);
  assert.ok(els.lnAttributesView1.innerHTML.includes(`the name ${D.rows[alone].name} finds <b>one row</b> of the survey. No other barrio has this name`));
  assert.ok(els.lnAttributesView2.innerHTML.includes(`the name ${D.rows[alone].name} finds`), 'the two figures go together');
  assert.strictEqual(done(els.lnAttributesGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  choose('attributes1', 'pick', -1);
  assert.ok(els.lnAttributesView1.innerHTML.includes('Choose a barrio to read its row.'));
  // the challenge: a shared name joined by name, then the same barrio by its code
  place('attributes2', alone);
  assert.strictEqual(done(els.lnAttributesGoals.innerHTML), 0, 'a name of its own does not reach the first goal');
  choose('attributes2', 'pick', shared);
  let g = els.lnAttributesGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> ${D.rows[shared].name} is also the name of a barrio in `));
  press('attributes2', 'join', 'geoid');
  g = els.lnAttributesGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes(`The code ${D.rows[shared].geoid} belongs to ${D.rows[shared].name} of ${D.municipality} and to no other barrio: the ${fmt(D.barrios)} barrios have ${fmt(D.barrios)} different codes.`));
  // the questions
  tryAll(t, 'attributesGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  assert.ok(els.lnAttributesGuess.innerHTML.includes(`Puerto Rico has ${fmt(D.barrios)} barrios.`));
  tryAll(t, 'attributesBack', 4, D.back.options.indexOf(D.back.answer), 4);
  assert.ok(els.lnAttributesBack.innerHTML.includes(`click ${D.top}, in ${D.municipality}`));
  tryAll(t, 'attributesP1', 4, ['barrio', 'municipality', 'geoid', 'km2'].indexOf(D.practice.key.answer), 4);
  tryAll(t, 'attributesP2', 3, D.practice.rows.options.indexOf(D.practice.rows.answer), 3);
});

test('How shapes relate, the part the visitor does: a point inside a barrio, on an edge and outside, as the map\'s own code finds it', async () => {
  const D = DO('relations'), t = doing('en', ['relations']), { els, press, slide, type, fmt } = t;
  await tick();
  const kinds = D.stops.map(s => s.s), edge = kinds.indexOf('edge'), coast = kinds.indexOf('coast'), last = D.stops.length - 1;
  const at = /data-act="at" min="0" max="(\d+)" step="1" value="(\d+)"/.exec(els.lnRelationsCtl1.innerHTML);
  assert.deepStrictEqual([+at[1], kinds[+at[2]]], [last, 'in'], 'a stop for each place on the line; the point starts inside a barrio');
  assert.ok(els.lnRelationsView1.innerHTML.includes(`The point is <b>inside ${D.names[D.stops[+at[2]].a]}</b>.`));
  assert.strictEqual(count(els.lnRelationsView1.innerHTML, /<title>/g), D.map.d.length, 'the barrios the line crosses');
  // each stop says what the map's code found there
  slide('relations1', 'at', edge);
  let h = els.lnRelationsView1.innerHTML;
  assert.ok(h.includes('The point is <b>on the edge</b> that') && h.includes(D.first) && h.includes(D.second));
  assert.strictEqual(els.lnRelationsView2.innerHTML, h, 'the two figures go together');
  assert.strictEqual(done(els.lnRelationsGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  slide('relations1', 'at', coast);
  assert.ok(els.lnRelationsView1.innerHTML.includes('The point is <b>on the drawn coast</b>'));
  slide('relations1', 'at', last);
  assert.ok(els.lnRelationsView1.innerHTML.includes(`The point is <b>in no barrio</b>, ${fmt(D.stops[last].near)} m from the nearest outline.`));
  assert.ok(els.lnRelationsCtl2.innerHTML.includes(`value="${last}"`) && els.lnRelationsCtl2.innerHTML.includes('aria-label="One step north" aria-disabled="true"'), 'the line ends there');
  press('relations1', 'step', 1);
  assert.ok(els.lnRelationsCtl2.innerHTML.includes(`value="${last}"`), 'a step past the end changes nothing');
  press('relations1', 'step', -1);
  assert.ok(els.lnRelationsCtl1.innerHTML.includes(`value="${last - 1}"`) && els.lnRelationsCtl2.innerHTML.includes(`value="${last - 1}"`));
  // the challenge: on the edge, then in no barrio
  slide('relations2', 'at', edge);
  assert.strictEqual(done(els.lnRelationsGoals.innerHTML), 1);
  slide('relations2', 'at', last);
  const g = els.lnRelationsGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes('A count by area needs a rule for a point that falls exactly on it.') && g.includes('a point and an area relate in one of three ways'));
  // the questions
  tryAll(t, 'relationsGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  assert.ok(els.lnRelationsGuess.innerHTML.includes(`The observatory counts ${fmt(D.places.counted)} tourism places.`));
  tryAll(t, 'relationsBack', 4, D.back.options.indexOf(D.back.answer), 3);
  press('relationsBack', 'pick', D.back.options.indexOf(D.back.answer));
  for (const n of D.back.list) assert.ok(els.lnRelationsBack.innerHTML.includes(n), n);
  tryAll(t, 'relationsP1', 3, D.practice.region.options.indexOf(D.practice.region.answer), 3);
  for (const n of D.practice.region.names) assert.ok(els.lnRelationsP1.innerHTML.includes(n), n);
  const left = D.practice.left;
  type('relationsP2', String(left.answer - 1));
  assert.ok(els.lnRelationsP2.innerHTML.includes('<b>Too low.</b>'), 'a count is right or it is not: no "close enough"');
  type('relationsP2', String(left.answer));
  assert.ok(els.lnRelationsP2.innerHTML.includes(`<b>Right.</b> ${fmt(left.count)} less ${fmt(left.in_barrios)} is ${fmt(left.answer)}.`));
});

test('Counts and rates, the part the visitor does: the same places as a count, per 1,000 residents and per km²', async () => {
  const D = DO('rates'), t = doing('en', ['rates']), { els, press, choose, place, type, fmt } = t;
  await tick();
  const col = { count: 0, per1000: 2, perkm2: 4 };
  const order = (m) => D.names.map((n, i) => i).sort((a, b) => D.rows[b][col[m]] - D.rows[a][col[m]] || a - b), rank = (m, i) => order(m).indexOf(i) + 1;
  const bars = (v) => [...v.matchAll(/<span class="ln-rank">(\d+)<\/span><span class="ln-name">([^<]+)<\/span>/g)].map(x => [+x[1], x[2]]);
  const first = (m) => order(m).slice(0, D.top).map((i, k) => [k + 1, D.names[i]]);
  let h = els.lnRatesView1.innerHTML;
  assert.ok(els.lnRatesCtl1.innerHTML.includes('data-v="count" aria-pressed="true"'), 'opens on the count');
  assert.deepStrictEqual(bars(h), first('count'));
  assert.deepStrictEqual(fills(h), [...D.cls.count].map(c => D.ramp[+c]), 'each municipio in the color of its class');
  for (const m of ['per1000', 'perkm2']) {
    press('rates1', 'mode', m);
    h = els.lnRatesView1.innerHTML;
    assert.deepStrictEqual(bars(h), first(m), m);
    assert.deepStrictEqual(fills(h), [...D.cls[m]].map(c => D.ramp[+c]), m);
    assert.deepStrictEqual(fills(els.lnRatesView2.innerHTML), fills(h), 'the two maps go together');
  }
  assert.notDeepStrictEqual(first('count'), first('per1000'), 'the lesson\'s point: the order changes');
  // a municipio followed: its place in the three orders
  const b = D.back.i, top = D.guess.answer;
  choose('rates1', 'pick', b);
  assert.ok(els.lnRatesFollow1.innerHTML.includes(`<b>${D.names[b]}</b>, with ${fmt(D.rows[b][0])} tourism places and ${fmt(D.rows[b][1])} residents: number ${rank('count', b)} by count, number ${rank('per1000', b)} per 1,000 residents and number ${rank('perkm2', b)} per km².`));
  assert.ok(els.lnRatesView1.innerHTML.includes(`pointer-events="none"><path d="${MAP.d[b]}"/>`), 'outlined on the map');
  assert.strictEqual(done(els.lnRatesGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  // the challenge: one that falls out of the first ten, one that comes into it
  choose('rates2', 'pick', b);
  let g = els.lnRatesGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> ${D.names[b]} is number ${rank('count', b)} by count and number ${rank('per1000', b)} per 1,000 residents. It has ${fmt(D.rows[b][0])} places because ${fmt(D.rows[b][1])} people live there.`));
  place('rates2', top);
  g = els.lnRatesGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes(`${D.names[top]} is number ${rank('per1000', top)} per 1,000 residents and number ${rank('count', top)} by count`) && g.includes('The order changed because the question changed'));
  choose('rates2', 'pick', -1);
  assert.strictEqual(els.lnRatesFollow2.innerHTML, '');
  // the questions
  tryAll(t, 'ratesGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  assert.deepStrictEqual([...els.lnRatesGuess.innerHTML.matchAll(/data-act="pick" data-v="\d+" aria-pressed="\w+">([^<]+)</g)].map(m => m[1]), D.guess.options.map(i => D.names[i]));
  tryAll(t, 'ratesBack', D.back.classes, D.back.answer, 2);
  assert.ok(els.lnRatesBack.innerHTML.includes(`find ${D.names[b]}. By count it is number ${rank('count', b)} of the 78 municipios.`));
  const w = D.practice.work;
  type('ratesP1', String(w.answer));
  assert.ok(els.lnRatesP1.innerHTML.includes(`<b>Right.</b> ${fmt(D.rows[w.i][0])} divided by ${fmt(D.rows[w.i][1])}, times ${fmt(D.per)}, is ${fmt(w.answer, 1)}.`));
  type('ratesP1', String(Math.round(w.answer * 2)));
  assert.ok(els.lnRatesP1.innerHTML.includes('<b>Too high.</b>'));
  tryAll(t, 'ratesP2', 3, ['people', 'share', 'land'].indexOf(D.practice.older.answer), 3);
});

test('How old, how sure, the part the visitor does: a limit for the margin of error, and two estimates side by side', async () => {
  const D = DO('sure'), t = doing('en', ['sure']), { els, slide, choose, type, fmt } = t;
  await tick();
  const at = (pct) => D.limits.findIndex(l => l.pct === pct), rule = D.limits[at(D.rule)];
  const h = els.lnSureView1.innerHTML;
  assert.ok(els.lnSureLim1.innerHTML.includes(`max="${D.limits.length - 1}" step="1" value="${at(D.rule)}"`), 'opens on the map\'s own limit');
  assert.ok(h.includes(`<td>${D.n.muni}</td><td>${rule.muni}</td><td>${D.n.muni - rule.muni}</td>`) && h.includes(`<td>${fmt(D.n.barrio)}</td><td>${fmt(rule.barrio)}</td><td>${fmt(D.n.barrio - rule.barrio)}</td>`));
  assert.strictEqual(D.n.barrio - rule.barrio, D.guess.answer, 'what the map marks is what its own limit leaves out');
  // every stop of the slider
  D.limits.forEach((l, i) => {
    slide('sure1', 'lim', i);
    assert.ok(els.lnSureView1.innerHTML.includes(`With a limit of <b>${l.pct}%</b>, a map would keep <b>${fmt(l.muni)}</b> of the ${D.n.muni} municipios and <b>${fmt(l.barrio)}</b> of the ${fmt(D.n.barrio)} barrios.`), l.pct + '%');
  });
  const end = D.limits[D.limits.length - 1];
  assert.ok(els.lnSureView2.innerHTML.startsWith(`<p class="lk-now">With a limit of <b>${end.pct}%</b>, a map would keep <b>${fmt(end.muni)}</b> of the ${D.n.muni} municipios`), 'the two figures go together');
  assert.ok(!els.lnSureView2.innerHTML.includes('<table'), 'the challenge says the result in a sentence: the table is in the figure above');
  assert.strictEqual(done(els.lnSureGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  // two municipios: told apart when their gap is wider than its margin of error, the root of the sum of the squares of the two margins
  const gap = (i, j) => Math.abs(D.rate[i] - D.rate[j]), room = (i, j) => Math.hypot(D.moe[i], D.moe[j]);
  assert.ok(gap(D.first, D.last) > room(D.first, D.last));
  assert.ok(els.lnSurePair.innerHTML.includes(`${D.names[D.first]} and ${D.names[D.last]} are ${fmt(gap(D.first, D.last), 1)} points apart. The margin of error of that gap is ${fmt(room(D.first, D.last), 1)} points. The gap is larger: the survey <b>can tell them apart</b>.`));
  let pair = null;
  for (let i = 0; i < D.names.length && !pair; i++) for (let j = 0; j < i; j++) if (gap(i, j) <= room(i, j)) { pair = [i, j]; break; }
  choose('sure1', 'a', pair[0]); choose('sure1', 'b', pair[1]);
  assert.ok(els.lnSurePair.innerHTML.includes(`${D.names[pair[0]]}: ${fmt(D.rate[pair[0]], 1)}% ± ${fmt(D.moe[pair[0]], 1)}`) && els.lnSurePair.innerHTML.includes('The gap is smaller: the survey <b>cannot tell</b> which one is higher.'));
  choose('sure1', 'b', pair[0]);
  assert.ok(els.lnSurePair.innerHTML.includes('Choose two different municipios.'));
  // the challenge: more than half of the barrios kept, then two municipios the survey cannot tell apart
  assert.ok(D.limits[at(D.goal.at) - 1].barrio <= D.goal.more_than && D.limits[at(D.goal.at)].barrio > D.goal.more_than, 'the first limit that keeps more than half');
  slide('sure2', 'lim', at(D.goal.at) - 1);
  assert.strictEqual(done(els.lnSureGoals.innerHTML), 0, 'half or fewer is not enough');
  slide('sure2', 'lim', at(D.goal.at));
  let g = els.lnSureGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> At ${D.goal.at}% the map would keep ${fmt(D.limits[at(D.goal.at)].barrio)} of the ${fmt(D.n.barrio)} barrios. The map's own limit is ${D.rule}%: it keeps ${fmt(rule.barrio)}.`));
  choose('sure2', 'a', pair[0]); choose('sure2', 'b', pair[1]);
  g = els.lnSureGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes('inside the margin of error of the gap') && g.includes('The choice of the limit is part of the map.'));
  // the questions
  tryAll(t, 'sureGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  tryAll(t, 'sureBack', 4, D.back.options.indexOf(D.back.answer), 4);
  assert.ok(els.lnSureBack.innerHTML.includes(`with a margin of error above ${D.rule}% of the estimate`), 'the words of the map\'s legend');
  const low = D.practice.low;
  assert.ok(els.lnSureP1.innerHTML.includes(`${low.barrio}, in ${low.municipality}, has ${fmt(low.residents)} residents.`));
  type('sureP1', String(low.answer));
  assert.ok(els.lnSureP1.innerHTML.includes(`<b>Right.</b> ${fmt(low.rate, 1)} less ${fmt(low.moe, 1)} is ${fmt(low.answer, 1)}.`));
  type('sureP1', String(low.rate));
  assert.ok(els.lnSureP1.innerHTML.includes('<b>Too high.</b>'));
  tryAll(t, 'sureP2', 3, ['answers', 'newer', 'land'].indexOf(D.practice.why.answer), 3);
});

test('Several layers at once, the part the visitor does: one color, two colors in nine boxes, and circles', async () => {
  const D = DO('stack'), t = doing('en', ['stack']), { els, press, type, fmt } = t;
  await tick();
  const G = D.guess.groups, cells = Array.from({ length: G * G }, (_, i) => [Math.floor(i / G), i % G]), level = ['low', 'middle', 'high'];
  const inBox = (b, a) => D.names.filter((n, i) => +D.b[i] === b && +D.a[i] === a);
  let h = els.lnStackView1.innerHTML;
  assert.deepStrictEqual(fills(h), [...D.cls5].map(c => D.ramp[+c]), 'opens as the map shades one dataset: classes of one color');
  assert.ok(h.includes(`This map carries <b>one dataset in ${D.ramp.length} shades of one color</b>.`) && !h.includes('lk-box') && count(h, /<circle /g) === 0);
  // two colors: each municipio takes the color of its pair of groups, and the legend counts each box
  press('stack1', 'set', 'deg');
  h = els.lnStackView1.innerHTML;
  assert.deepStrictEqual(fills(h), D.names.map((n, i) => D.grid[+D.b[i]][+D.a[i]]), 'the map\'s own nine colors, [degrees group][poverty group]');
  const boxes = [...h.matchAll(/<button type="button" class="lk-box[^"]*"[^>]*data-act="box" data-v="(\d):(\d)"[^>]*>(\d+)</g)].map(x => [+x[1], +x[2], +x[3]]);
  assert.strictEqual(boxes.length, G * G);
  for (const [b, a, n] of boxes) assert.deepStrictEqual([n, inBox(b, a).length], [D.counts[b][a], D.counts[b][a]], `box ${b}:${a}`);
  assert.deepStrictEqual(boxes.slice(0, G).map(x => x[0]), Array(G).fill(G - 1), 'the high group of degrees is the top row, as on the map\'s legend');
  assert.ok(h.includes(`This map carries <b>two datasets in one grid of ${G * G} colors</b>.`));
  assert.strictEqual(els.lnStackView2.innerHTML.replace(/stack2/g, 'stack1'), h, 'the two figures go together');
  // the other color alone
  press('stack1', 'set', 'pov');
  assert.deepStrictEqual(fills(els.lnStackView1.innerHTML), [...D.cls5b].map(c => D.ramp_b[+c]));
  press('stack1', 'set', 'pov');
  // a box selected: its municipios by name
  const [fb, fa] = cells.find(([b, a]) => D.counts[b][a] === D.min), [mb, ma] = cells.find(([b, a]) => D.counts[b][a] === D.max);
  press('stack1', 'box', `${fb}:${fa}`);
  h = els.lnStackView1.innerHTML;
  assert.ok(h.includes(`<b>Degrees: ${level[fb]} group. Poverty: ${level[fa]} group.</b> Municipios in this box (${D.min}): ${inBox(fb, fa).join(', ')}.`));
  assert.strictEqual(done(els.lnStackGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  // circles: hollow, as the map draws them over a shaded map, or filled
  press('stack1', 'set', 'res');
  h = els.lnStackView1.innerHTML;
  assert.strictEqual(count(h, /<circle cx="[\d.]+" cy="[\d.]+" r="[\d.]+"\/>/g), D.names.length, 'a circle for each municipio');
  assert.ok(h.includes(`<g fill="none" stroke="${D.circle}"`) && h.includes('one dataset in circles') && els.lnStackCtl1.innerHTML.includes('data-act="solid" data-v="no" aria-pressed="true"'));
  press('stack1', 'solid', 'yes');
  assert.ok(els.lnStackView1.innerHTML.includes(`<g fill="${D.circle}" stroke="${D.circle}"`));
  // the challenge: the box that holds the most, then one that holds the fewest
  press('stack2', 'box', `${mb}:${ma}`);
  let g = els.lnStackGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> Degrees: ${level[mb]} group. Poverty: ${level[ma]} group. This box holds ${D.max} municipios, the most of the ${G * G} boxes.`));
  press('stack2', 'box', `${fb}:${fa}`);
  g = els.lnStackGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes(`This box holds ${D.min}: ${inBox(fb, fa).join(', ')}.`) && g.includes('The map shows that they go together. It does not say why.'), 'a pattern, and no cause');
  // the questions
  tryAll(t, 'stackGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  tryAll(t, 'stackBack', 3, D.back.options.indexOf(D.back.answer), 3);
  type('stackP1', String(D.practice.ninth.answer));
  assert.ok(els.lnStackP1.innerHTML.includes(`<b>Right.</b> ${D.names.length} divided by ${G * G} is about ${D.practice.ninth.answer}. The real boxes hold from ${D.min} to ${D.max}`));
  type('stackP1', String(D.practice.ninth.answer * 3));
  assert.ok(els.lnStackP1.innerHTML.includes('<b>Too high.</b>'));
  tryAll(t, 'stackP2', 3, ['cover', 'none', 'missing'].indexOf(D.practice.hollow.answer), 3);
  press('stackP2', 'pick', 0);
  assert.ok(els.lnStackP2.innerHTML.includes(`more than half of ${D.practice.hollow.hidden} of the ${D.names.length} municipios, ${D.names[D.practice.hollow.worst]} most of all`));
});

test('the six other lessons of Read a map in Spanish: every sentence has its Spanish, in usted, and no value is left unfilled', async () => {
  const six = DOING.filter(l => l !== 'classes'), t = doing('es', six), { els, press, slide, choose } = t;
  await tick();
  // each lesson's own file translates every sentence its script says, and nothing else
  for (const l of six) {
    const es = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', `learn_do_${l}.json`), 'utf8'));
    const keys = [...read(`js/learn_do_${l}.js`).matchAll(/\bTh?\('((?:[^'\\]|\\.)+)'/g)].map(m => m[1].replace(/\\'/g, '\''));
    assert.ok(keys.length >= 30, `${l}: ${keys.length} sentences`);
    for (const k of keys) {
      assert.strictEqual(typeof es[k], 'string', `${l}: no Spanish for: ${k}`);
      assert.deepStrictEqual((es[k].match(/\{\w+\}/g) || []).sort(), (k.match(/\{\w+\}/g) || []).sort(), `${l}: the values of: ${k}`);
      assert.ok(!/"/.test(es[k]), `«…», not straight quotes: ${es[k]}`);
      assert.ok(!/\b(tú|tu|tus|te|ti|contigo)\b/i.test(es[k]), `usted, not tú: ${es[k]}`);
    }
    assert.deepStrictEqual(Object.keys(es).filter(k => k !== '_about' && !keys.includes(k)), [], `${l}: Spanish for a sentence the lesson no longer says`);
  }
  // the challenges and a wrong answer of each, so that their sentences are on the page too
  const R = DO('relations'), S = DO('sure'), A = DO('attributes'), T5 = DO('rates');
  press('shapes2', 'layer', 'surfheat'); press('shapes2', 'order', 'flip'); press('shapes2', 'layer', 'surfheat');
  press('attributes2', 'join', 'name'); choose('attributes2', 'pick', A.rows.findIndex(r => r.same > 1)); press('attributes2', 'join', 'geoid');
  slide('relations2', 'at', R.stops.findIndex(s => s.s === 'edge')); slide('relations2', 'at', R.stops.length - 1);
  press('rates2', 'mode', 'per1000'); choose('rates2', 'pick', T5.back.i); choose('rates2', 'pick', T5.guess.answer);
  slide('sure2', 'lim', S.limits.findIndex(l => l.pct === S.goal.at));
  press('stack2', 'set', 'deg'); press('stack2', 'set', 'res'); press('stack2', 'box', '2:0'); press('stack2', 'box', '2:2');
  for (const l of six) for (const q of ['Guess', 'Back']) { press(l + q, 'pick', 0); press(l + q, 'pick', 1); }
  const text = (id) => els[id].innerHTML.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<option[^>]*>[^<]*<\/option>/g, '').replace(/<[^>]+>/g, ' ');
  for (const id of Object.keys(els)) {
    assert.ok(!/undefined|NaN|\{\w+\}/.test(els[id].innerHTML), `${id}: a value left unfilled`);
    for (const en of ['Done.', 'Right.', 'Not quite.', ' the ', ' of the ', 'Choose', 'Tourism places', 'municipios in', ' and ', 'Layers', 'residents'])
      assert.ok(!text(id).includes(en), `${id} still says "${en}": ${text(id).slice(0, 200)}`);
  }
  assert.strictEqual(done(els.lnShapesGoals.innerHTML) + done(els.lnAttributesGoals.innerHTML) + done(els.lnRelationsGoals.innerHTML) + done(els.lnRatesGoals.innerHTML) + done(els.lnStackGoals.innerHTML), 10, 'the goals reached are said in Spanish too');
  assert.ok(els.lnShapesGoals.innerHTML.includes('<b>Logrado.</b> Calor de la superficie está ahora encima.'));
  assert.ok(els.lnAttributesView1.innerHTML.includes('Unido por GEOID: el código'));
  assert.ok(els.lnRelationsView1.innerHTML.includes('El punto <b>no está en ningún barrio</b>'));
  assert.ok(els.lnRatesCtl1.innerHTML.includes('>Por cada 1,000 residentes<') && els.lnRatesGoals.innerHTML.includes('Donde vive poca gente'));
  assert.ok(els.lnSureView1.innerHTML.includes('un mapa conservaría <b>') && els.lnSurePair.innerHTML.includes(`${S.names[S.first]} y ${S.names[S.last]} están a `));
  assert.ok(els.lnStackView1.innerHTML.includes('dos conjuntos de datos en una cuadrícula de 9 colores y un conjunto de datos en círculos'), 'a list joined as Spanish joins it');
  assert.ok(els.lnRelationsP1.innerHTML.includes(`Usted une ${R.practice.region.names.slice(0, 2).join(', ')} y ${R.practice.region.names[2]} en una región.`));
});

test('a lesson the visitor does loads when it is opened: its scripts are not in the page', () => {
  const { asked, els } = page('en');
  const html = read('learn.html'), srcs = asked.map(s => s.src);
  const own = (id) => [`js/learn_do_${id}_data.js`, `js/learn_do_${id}.js`];
  assert.deepStrictEqual(srcs.map(s => s.replace(/\?v=\d+$/, '')), ['js/core/text.js', 'js/learn_kit.js', ...own('shapes'), 'js/core/minimap.js', ...own('attributes'), ...own('relations'),
    'js/core/classify.js', 'js/learn_map.js', ...own('classes'), ...own('rates'), ...own('sure'), ...own('stack')],
    'the kit first, then what each lesson needs, its own script last; a file two lessons share is asked for once (this page has no way to see which lesson is on the screen, so it asks for all)');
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
  assert.deepStrictEqual(lessons, DOING, 'the seven lessons of Read a map');
  for (const l of DOING) assert.ok(html.includes(`<section class="block lesson" id="lesson-${l}" data-lesson="${l}" data-do="${l}">`), l);
  assert.strictEqual(html.match(/ data-do="/g).length, DOING.length);
});

// ---- one lesson at a time, and the marks the visitor sets (decision 137, step 2) ----
const PATH = LEARN.parts.flatMap(p => LEARN.lessons.filter(l => l.part === p.id).sort((a, b) => +a.code.slice(1) - +b.code.slice(1)));   // the lessons in the order of the path
const LIST = ['lnHero', 'lessons', 'about'];

test('one lesson at a time: the address says what is open, and the whole page stays one link away', () => {
  const home = page('en');
  assert.strictEqual(home.els.lnMain.dataset.view, 'home');
  assert.deepStrictEqual(home.open(), [], 'the page opens on the lesson list');
  assert.ok(LIST.every(id => !home.els[id].hidden) && home.els.guide.hidden && home.els.lnBar.hidden && home.els.lnEnd.hidden);
  assert.strictEqual(home.els.lnAll.innerHTML, '<a href="learn.html?view=all">All lessons on one page</a>, for reading or printing.');
  for (const p of LEARN.parts) assert.strictEqual(home.els['lnToc-' + p.id].href, '#part-' + p.id, 'the bar opens the list at that part');
  assert.strictEqual(home.els.lnBar.attrs['aria-label'], 'Lesson navigation');

  // a card opens its lesson alone, with where it is in its part and the lessons before and after
  home.go('#lesson-rates');
  assert.strictEqual(home.els.lnMain.dataset.view, 'lesson');
  assert.deepStrictEqual(home.open(), ['rates']);
  assert.ok(LIST.every(id => home.els[id].hidden) && home.els.guide.hidden && !home.els.lnBar.hidden && !home.els.lnEnd.hidden);
  const bar = home.els.lnBar.innerHTML, end = home.els.lnEnd.innerHTML;
  assert.ok(bar.includes('href="#lessons"') && bar.includes('<span class="ln-where">Read a map: lesson 5 of 7</span>'), bar);
  assert.ok(bar.includes('<a class="btn" rel="prev" href="#lesson-classes" title="A4 · Colors and classes">Previous lesson</a>'), bar);
  assert.ok(bar.includes('<a class="btn" rel="next" href="#lesson-sure" title="A6 · How old, how sure">Next lesson</a>'), bar);
  assert.ok(end.includes('<a class="btn" rel="next" href="#lesson-sure">Next: A6 · How old, how sure<span aria-hidden="true"> →</span></a>'), end);
  assert.ok(end.includes('aria-pressed="false">Mark as done</button>') && end.includes('The marks are kept only in this browser. Nothing is sent.'), end);

  // the path crosses from one part to the next, and stops at its two ends
  const step = (id) => { home.go('#lesson-' + id); return [/rel="prev" href="#lesson-(\w+)"/, /rel="next" href="#lesson-(\w+)"/].map(re => (re.exec(home.els.lnBar.innerHTML) || [])[1]); };
  PATH.forEach((l, i) => assert.deepStrictEqual(step(l.id), [(PATH[i - 1] || {}).id, (PATH[i + 1] || {}).id], l.id));
  assert.deepStrictEqual([PATH[0].id, PATH[PATH.length - 1].id], ['shapes', 'qgis']);
  assert.ok(!home.els.lnEnd.innerHTML.includes('rel="next"'), 'the last lesson offers the list, not a next lesson');
  home.go('#lesson-count');
  assert.ok(home.els.lnBar.innerHTML.includes('Ask a question: lesson 1 of 6') && home.els.lnBar.innerHTML.includes('rel="prev" href="#lesson-stack"'));

  // the guide alone, a part of the list, and an address that is neither (the skip link) changes nothing
  home.go('#guide');
  assert.strictEqual(home.els.lnMain.dataset.view, 'guide');
  assert.ok(!home.els.guide.hidden && home.open().length === 0 && LIST.every(id => home.els[id].hidden) && !home.els.lnBar.hidden && home.els.lnEnd.hidden);
  assert.ok(home.els.lnBar.innerHTML.includes('href="#lessons"') && !home.els.lnBar.innerHTML.includes('rel='));
  home.go('#lnMain');
  assert.strictEqual(home.els.lnMain.dataset.view, 'guide');
  home.go('#part-judge');
  assert.strictEqual(home.els.lnMain.dataset.view, 'home');
  assert.ok(LIST.every(id => !home.els[id].hidden) && home.els.guide.hidden && home.els.lnBar.hidden);
  home.go('#lesson-near'); home.go('#about');
  assert.strictEqual(home.els.lnMain.dataset.view, 'home');
  home.go('#lesson-near'); home.go('');   // the browser's back button, to the address with no part
  assert.deepStrictEqual([home.els.lnMain.dataset.view, home.open().length], ['home', 0]);

  // a link from the map, a layer's help or a term's pop-up opens that lesson alone
  for (const l of LEARN.lessons) {
    const p = page('es', { hash: '#lesson-' + l.id });
    assert.deepStrictEqual([p.els.lnMain.dataset.view, p.open()], ['lesson', [l.id]], l.id);
    const part = LEARN.parts.find(x => x.id === l.part);
    assert.ok(p.els.lnBar.innerHTML.includes(part.name.es + ': lesson '), 'the part by its Spanish name');
  }
  assert.strictEqual(page('en', { hash: '#guide' }).els.lnMain.dataset.view, 'guide');

  // the whole page, as before this step: every lesson, the guide and the list, whatever the address; its links move within the page
  for (const hash of ['', '#lesson-near', '#guide', '#about']) {
    const all = page('en', { search: '?lang=en&view=all', hash });
    assert.strictEqual(all.els.lnMain.dataset.view, 'all');
    assert.strictEqual(all.open().length, LEARN.lessons.length);
    assert.ok(LIST.every(id => !all.els[id].hidden) && !all.els.guide.hidden && all.els.lnBar.hidden && all.els.lnEnd.hidden);
    assert.strictEqual(all.els.lnAll.innerHTML, '<a href="learn.html?lang=en">One lesson at a time</a>');
    assert.ok(LEARN.parts.every(p => all.els['lnToc-' + p.id] === undefined), 'the bar keeps its links to each part\'s first lesson');
    all.go('#lesson-qgis');
    assert.strictEqual(all.open().length, LEARN.lessons.length);
  }
  assert.strictEqual(page('es', { search: '?lang=es' }).els.lnAll.innerHTML, '<a href="learn.html?lang=es&view=all">All lessons on one page</a>, for reading or printing.', 'the language goes along');
  assert.strictEqual(page('en', { search: '?view=allofit' }).els.lnMain.dataset.view, 'home', 'only view=all is the whole page');
});

test('a mark on a finished lesson: set by the visitor, kept in this browser only, and cleared on request', () => {
  const p = page('en', { hash: '#lesson-rates' });
  assert.deepStrictEqual([p.held.size, p.wrote.length], [0, 0], 'opening the page and a lesson writes nothing');
  p.press({ ln: 'mark' });
  assert.deepStrictEqual(p.wrote, [['twin.learn', 'rates']], 'one name; the lesson\'s id and nothing else');
  assert.ok(p.els.lnEnd.innerHTML.includes('aria-pressed="true"><span aria-hidden="true">✓ </span>Marked as done</button>'));
  assert.ok(p.els.lnEnd.innerHTML.includes('<a class="btn primary" rel="next"'), 'once marked, the next lesson is the main button');
  const cards = p.els.lnCards.innerHTML;
  assert.strictEqual(count(cards, /class="ln-done"/g), 1);
  assert.match(cards, /<span class="ln-code">A5<span class="ln-done"><span aria-hidden="true">✓ <\/span>Marked as done<\/span><\/span><b>Counts and rates<\/b>/);
  assert.ok(cards.includes('Read a map<span class="ln-count">1 of 7 done</span></h3>') && count(cards, /class="ln-count"/g) === 1, 'the part says how many');
  assert.ok(p.els.lnStart.innerHTML.includes('href="#lesson-shapes">Continue with A1: Layers and shapes</a>'), 'the path goes on at the first lesson without a mark');
  assert.ok(p.els.lnProgress.innerHTML.startsWith('<p>1 of 18 lessons marked as done. The marks are kept only in this browser. Nothing is sent. <button type="button" class="btn" data-ln="clear">Clear my progress</button>'));

  // more marks are kept in the order of the path, whatever the order they were set in
  p.go('#lesson-qgis'); p.press({ ln: 'mark' });
  p.go('#lesson-shapes'); p.press({ ln: 'mark' });
  assert.strictEqual(p.held.get('twin.learn'), 'shapes,rates,qgis');
  assert.ok(p.els.lnStart.innerHTML.includes('Continue with A2: What a shape knows'));
  // pressed again, a mark is taken back
  p.press({ ln: 'mark' });
  assert.strictEqual(p.held.get('twin.learn'), 'rates,qgis');
  assert.ok(p.els.lnEnd.innerHTML.includes('aria-pressed="false">Mark as done</button>'));

  // the page asks before it clears, and "No" keeps the marks
  p.go('#lessons'); p.press({ ln: 'clear' });
  assert.ok(p.els.lnProgress.innerHTML.startsWith('<p>Clear the 2 marks? <button type="button" class="btn" data-ln="yes">Yes, clear them</button> <button type="button" class="btn" data-ln="no">No, keep them</button>'));
  p.press({ ln: 'no' });
  assert.strictEqual(p.held.get('twin.learn'), 'rates,qgis');
  p.press({ ln: 'clear' }); p.press({ ln: 'yes' });
  assert.ok(!p.held.has('twin.learn'), 'cleared: the name is removed, not left empty');
  assert.deepStrictEqual(p.wrote[p.wrote.length - 1], ['twin.learn']);
  assert.ok(!p.els.lnCards.innerHTML.includes('ln-done') && !p.els.lnProgress.innerHTML.includes('data-ln'));
  assert.ok(p.els.lnStart.innerHTML.includes('Start with A1: Layers and shapes'));
  assert.ok(p.wrote.every(w => w[0] === 'twin.learn'), 'the page writes under one name only');

  // the marks are there on the next visit; anything else under the name is dropped; with every lesson marked there is nothing to continue with
  const back = page('es', { kept: 'classes,nosuch,<script>,shapes' });
  assert.strictEqual(count(back.els.lnCards.innerHTML, /class="ln-done"/g), 2);
  assert.ok(back.els.lnStart.innerHTML.includes('href="#lesson-attributes">Continue with A2: '));
  assert.ok(back.els.lnProgress.innerHTML.startsWith('<p>2 of 18 lessons marked as done.'), 'only lessons count');
  assert.strictEqual(back.wrote.length, 0, 'reading the marks writes nothing');
  back.go('#lesson-attributes'); back.press({ ln: 'mark' });
  assert.strictEqual(back.held.get('twin.learn'), 'shapes,attributes,classes', 'what was not a lesson is gone at the next write');
  const every = page('en', { kept: PATH.map(l => l.id).join(',') });
  assert.strictEqual(every.els.lnStart.innerHTML, '');
  assert.strictEqual(count(every.els.lnCards.innerHTML, /class="ln-done"/g), LEARN.lessons.length);
  assert.ok(every.els.lnProgress.innerHTML.includes('18 of 18 lessons marked as done.'));

  // a browser that keeps nothing: the page works, and a mark lasts while the page is open
  const none = page('en', { store: false, hash: '#lesson-near' });
  assert.deepStrictEqual(none.open(), ['near']);
  none.press({ ln: 'mark' });
  assert.ok(none.els.lnEnd.innerHTML.includes('Marked as done') && count(none.els.lnCards.innerHTML, /class="ln-done"/g) === 1);
  assert.strictEqual(none.wrote.length, 0);

  // the switches of the lessons still work beside the marks
  const r = page('en', { hash: '#lesson-near' });
  r.press({ ring: '0' });
  assert.strictEqual(r.wrote.length, 0, 'a lesson\'s own switch stores nothing');
  assert.ok(r.els.lnNearFig.innerHTML.includes('data-ring="0" aria-pressed="true"'));
});

test('the figures of the lessons load when a lesson is opened: the list asks for none of their code', () => {
  const figs = (p) => p.asked.map(s => s.src).filter(s => s.startsWith('js/learn_figs.js'));
  const home = page('en');
  assert.deepStrictEqual(figs(home), [], 'the list needs no figure');
  assert.strictEqual(home.els.lnNearFig, undefined);
  home.go('#guide'); home.go('#part-ask');
  for (const l of DOING) home.go('#lesson-' + l);
  assert.deepStrictEqual(figs(home), [], 'neither does the guide, nor a lesson that draws itself (one the visitor does)');
  home.go('#lesson-near');
  assert.strictEqual(figs(home).length, 1);
  assert.match(figs(home)[0], /^js\/learn_figs\.js\?v=\d+$/);
  assert.ok(home.els.lnNearFig.innerHTML.includes('data-ring="') && home.els.lnCountFig.innerHTML.length > 0, 'the open lesson has its figure, and the others are ready');
  home.go('#lesson-overlay'); home.go('#lessons'); home.go('#lesson-shapes');
  assert.strictEqual(figs(home).length, 1, 'asked once');
  home.press({ ring: '0' });
  assert.ok(home.els.lnNearFig.innerHTML.includes('data-ring="0" aria-pressed="true"'), 'a lesson\'s switch works after its code came');
  assert.strictEqual(figs(page('es', { hash: '#lesson-qgis' })).length, 1, 'a link straight to a lesson');
  assert.strictEqual(figs(whole('en')).length, 1, 'the whole page');
  const html = read('learn.html'), js = read('js/learn_page.js'), f = read('js/learn_figs.js');
  assert.ok(!html.includes('learn_figs.js'), 'not part of the page\'s first load');
  assert.ok(fs.existsSync(path.join(SITE, 'js', 'learn_figs.js')));
  // each file does its own part: the page script draws no figure, and the figures' file keeps nothing
  assert.ok(!/function draw(?!Cards|Open)\w+/.test(js) && !js.includes('L.figures'), 'no figure in the page script');
  assert.strictEqual((f.match(/function draw\w+\(/g) || []).length, LEARN.lessons.length - DOING.length, 'one figure for each lesson that does not draw itself');
  for (const word of ['localStorage', 'sessionStorage', 'indexedDB', 'cookie', 'sendBeacon', 'XMLHttpRequest', ' fetch(']) assert.ok(!f.includes(word), word);
});

test('every text of the path and the marks has its Spanish, in usted', () => {
  const es = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', 'learn.json'), 'utf8'));
  const js = read('js/learn_page.js');   // the page script holds the list, the views and the marks, and no lesson's figure
  const keys = [...js.matchAll(/\bT[hn]?\((?:done\.size, )?'((?:[^'\\]|\\.)+)'(?:, '((?:[^'\\]|\\.)+)')?/g)].flatMap(m => (m[0].startsWith('Tn(') ? [m[1]] : [m[1]]));
  assert.ok(keys.length >= 18, `the texts of the path and the marks: ${keys.length}`);
  for (const k of keys) {
    const v = es[k];
    assert.ok(v !== undefined, `no Spanish for: ${k}`);
    for (const s of [].concat(v)) {
      assert.ok(!/\b(tú|tu|tus|ti|contigo|marca tu|sigue|comienza|borra)\b/.test(s), `usted, not tú: ${s}`);
      assert.deepStrictEqual((s.match(/\{\w+\}/g) || []).filter(x => !k.includes(x)), [], `a value the English does not give: ${s}`);
      assert.ok(!/"/.test(s.replace(/<a href="\{u\}">/g, '')), `«…», not straight quotes: ${s}`);
    }
  }
  assert.deepStrictEqual(es['Clear the {n} mark?'], ['¿Borrar la marca?', '¿Borrar las {n} marcas?']);
  for (const p of LEARN.parts) assert.ok(p.goal.es && p.goal.es !== p.goal.en && !/\d/.test(p.goal.es + p.goal.en), `${p.id}: its goal in Spanish, with no digit`);
});
