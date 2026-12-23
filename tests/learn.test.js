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

// five rain gauges for lesson B5, which reads the layer's own file: two 10.6 km apart in the east, one in the middle, two in the west
const GAUGES = { features: [[-66.0, 18.0, 'Gauge Este'], [-66.1, 18.0, 'Gauge Sur'], [-66.5, 18.2, 'Gauge Centro'], [-67.1, 18.3, 'Gauge Oeste'], [-66.9, 18.4, 'Gauge Norte']].map(c => ({ properties: { name: c[2] }, geometry: { type: 'Point', coordinates: c.slice(0, 2) } })) };

// learn_page.js run on a page that is only its named elements: what it writes into each is what a visitor reads. The files of a lesson
// are only recorded: each lesson has its own tests. whole() is the page with every lesson open (learn.html?view=all).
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
      head: { appendChild: (s) => { asked.push(s); if (s.onload) s.onload(); } } },
    T: (k, v) => fill(k, v), Th: (k, v) => fill(k, v), Tn: (n, one, other) => fill(n === 1 ? one : other, { n }),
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

test('every lesson draws itself: the page holds none of their figures, and no lesson is left to build', () => {
  const { els } = whole('en');
  assert.deepStrictEqual(Object.keys(LEARN), ['parts', 'lessons', 'planned'], 'no figure is part of the page');
  assert.deepStrictEqual(PATH.map(l => l.id), DOING, 'every lesson is one the visitor does');
  for (const id of DOING.map(cap)) assert.strictEqual(els[`ln${id}Fig`], undefined, `${id}: drawn by the lesson's own script, loaded when it is opened`);
  assert.strictEqual(LEARN.planned, 0);
  assert.strictEqual(els.lnMore.textContent, '', 'no "more lessons are planned" line once all are built');
  assert.ok(!fs.existsSync(path.join(SITE, 'js', 'learn_figs.js')), 'the file of the figures is gone');
  assert.ok(!read('js/learn_page.js').includes('learn_figs'));
  const R = require(path.join(SITE, 'js', 'core', 'reliability.js'));
  assert.strictEqual(R.MOE_SHARE, 0.3, 'learn.py flags with the map\'s own share');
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
  assert.match(read('js/app.js'), /js\/help\.js\?v=19/);
});

// ---- the lessons the visitor does (HANDOFF decision 137, step 1; docs/learn.md "Lessons you do"): the kit, and lesson A4 as the model ----
const DO = (id) => { const js = read(`js/learn_do_${id}_data.js`), at = `window.LEARN_DO.${id} = `; return JSON.parse(js.slice(js.indexOf(at) + at.length, js.lastIndexOf(';'))); };
const MAP = (() => { const js = read('js/learn_map.js'); return JSON.parse(js.slice(js.indexOf('{'), js.lastIndexOf('}') + 1)); })();
const Classify = require(path.join(SITE, 'js', 'core', 'classify.js'));
const READ = ['shapes', 'attributes', 'relations', 'classes', 'rates', 'sure', 'stack'], ASK = ['count', 'overlay', 'near', 'network', 'between', 'concentrate'];
const LAST = ['areasize', 'cause', 'leftout', 'owndata', 'qgis', 'workflow'];   // "Judge a map" and "Take it further"
const SIX = ['pair', 'relief', 'conditions', 'regions', 'years', 'source'];   // the six lessons added in step 6
const DOING = [...READ, 'pair', 'relief', ...ASK, 'conditions', 'regions', 'years', ...LAST.slice(0, 3), 'source', ...LAST.slice(3)];   // the lessons the visitor does, in the order of the path
const SPANISH = Object.assign({}, ...['learn_kit', ...DOING.map(l => 'learn_do_' + l)].map(s => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', s + '.json'), 'utf8'))));
const tick = () => new Promise(r => setImmediate(r));

// the kit, and the lessons asked for, run on a page that is only its named elements; the controls are pressed as the page's one listener hears them
// opts.gauges: what the rain gauges' file gives lesson B5 (null: the file cannot be read)
function doing(lang, lessons = [], opts = {}) {
  const els = {}, handlers = {}, said = [];
  const el = (id) => (els[id] = els[id] || { id, innerHTML: '', textContent: '', hidden: true });
  const fmt = (n, d = 0) => Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const fill = (s, v) => String(s).replace(/\{(\w+)\}/g, (m, k) => (v && k in v ? v[k] : m));
  const word = (k, v) => fill(lang === 'es' ? SPANISH[k] : k, v);
  const Core = { classify: Classify, minimap: require(path.join(SITE, 'js', 'core', 'minimap.js')) };
  const I18N = { lang, load: () => Promise.resolve() }, esc = (s) => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const ctx = {
    window: { LEARN_DO: Object.fromEntries(DOING.map(l => [l, DO(l)])), LEARN_MAP: MAP, Core, I18N }, Core, I18N,
    document: { getElementById: el, addEventListener: (type, fn) => { handlers[type] = fn; }, body: { appendChild: () => {} },
      createElement: () => ({ setAttribute: () => {}, set textContent(v) { said.push(v); } }) },
    fetchJson: () => (opts.gauges === null ? Promise.reject(new Error('offline')) : Promise.resolve(opts.gauges || GAUGES)),
    T: word, Th: (k, v) => word(k, v && Object.fromEntries(Object.entries(v).map(([n, x]) => [n, esc(x)]))), fmt, esc,   // Th escapes its values, as js/i18n.js does: a value escaped before it shows its code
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
  const six = READ.filter(l => l !== 'classes'), t = doing('es', six), { els, press, slide, choose } = t;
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

// ---- the six lessons of "Ask a question" (decision 137, step 4): each on the model of lesson A4, each answer the data file's ----
const Study = require(path.join(SITE, 'js', 'core', 'study.js')), Hexbin = require(path.join(SITE, 'js', 'core', 'hexbin.js'));
const DATA = (f) => JSON.parse(read('data/' + f));
const COUNTED = () => DATA('places.json').filter(p => (p.confidence || 0) >= 0.5 && p.type !== 'Places of Worship');
const total = (a) => a.reduce((s, x) => s + x, 0);

test('How many, how much, the part the visitor does: the mean falls and the median stays as the largest barrios are left out', async () => {
  const D = DO('count'), t = doing('en', ['count']), { els, press, slide, type, fmt } = t;
  await tick();
  // the two numbers at every step, worked out here from the barrios' own file
  const v = DATA('barrios.geojson').features.map(f => f.properties.assets).sort((a, b) => a - b);
  const med = (a) => (a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2);
  assert.ok(D.means.length > 50 && D.means.length === D.medians.length && D.largest.length === D.means.length - 1);
  D.means.forEach((m, k) => { const a = v.slice(0, v.length - k); assert.strictEqual(m, +(total(a) / a.length).toFixed(1), `the mean without ${k}`); assert.strictEqual(D.medians[k], med(a), `the median without ${k}`); });
  assert.deepStrictEqual(D.largest, v.slice(-D.largest.length).reverse());
  assert.deepStrictEqual([D.n, D.total, total(D.hist)], [v.length, total(v), v.length]);
  assert.strictEqual(D.goals.moves, D.medians.findIndex(m => m !== D.medians[0]), 'the fewest barrios that move the median');
  assert.ok(D.goals.one === 1 && D.medians[1] === D.medians[0] && D.means[1] < D.means[0] && D.goals.moves > 1);
  const bars = (h) => [...h.matchAll(/<span class="ln-num">([\d,]+)<\/span>/g)].map(x => +x[1].replace(/,/g, ''));
  let h = els.lnCountView1.innerHTML;
  assert.ok(h.includes(`With all ${fmt(D.n)} barrios, the mean is <b>${fmt(D.means[0], 1)}</b> tourism places a barrio and the median is <b>${fmt(D.medians[0])}</b>.`));
  assert.deepStrictEqual(bars(h), D.hist, 'one bar for each class');
  assert.ok(h.includes('>none<') && h.includes(`>${fmt(D.bins[D.bins.length - 1])} or more<`));
  slide('count1', 'drop', 3);
  h = els.lnCountView1.innerHTML;
  assert.ok(h.includes(`Without the 3 largest barrios, the mean is <b>${fmt(D.means[3], 1)}</b>: it was ${fmt(D.means[0], 1)}. The median is still <b>${fmt(D.medians[3])}</b>.`));
  assert.strictEqual(total(bars(h)), D.n - 3, 'the barrios left out leave the chart');
  assert.ok(h.includes('stroke-dasharray'), 'where the two numbers stood with every barrio stays on the line');
  slide('count1', 'drop', D.goals.one); slide('count1', 'drop', D.goals.moves);
  assert.strictEqual(done(els.lnCountGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  slide('count1', 'drop', D.goals.moves + 5); press('count2', 'step', 1);
  assert.strictEqual(done(els.lnCountGoals.innerHTML), 0, 'more barrios left out than a goal asks for is not the goal');
  slide('count1', 'drop', 2);
  // the challenge: only the largest, then the fewest that move the median
  press('count2', 'step', -1);
  let g = els.lnCountGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> Without ${D.top.barrio}, in ${D.top.municipality}, and its ${fmt(D.top.count)} tourism places, the mean falls from ${fmt(D.means[0], 1)} to ${fmt(D.means[1], 1)}. The median stays at ${fmt(D.medians[0])}.`));
  for (let k = 1; k < D.goals.moves; k++) { assert.strictEqual(done(els.lnCountGoals.innerHTML), 1, `not yet at ${k}`); press('count2', 'step', 1); }
  g = els.lnCountGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes(`It takes the ${D.goals.moves} largest barrios to move the median`) && g.includes('The mean follows the few largest barrios.'));
  for (let k = 0; k < D.goals.moves + 3; k++) press('count2', 'step', -1);
  assert.ok(els.lnCountView2.innerHTML.includes(`With all ${fmt(D.n)} barrios`) && els.lnCountStep2.innerHTML.includes('data-v="-1" aria-label="Leave out one barrio fewer" aria-disabled="true"'), 'the stepper stops at none');
  // the questions
  assert.strictEqual(D.guess.answer, med(v));
  tryAll(t, 'countGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  const B = DATA('barrios.geojson').features.map(f => f.properties).sort((a, b) => b.assets - a.assets);
  assert.deepStrictEqual([D.back.barrio, D.back.answer, D.top.barrio, D.top.count], [B[1].barrio, B[1].assets, B[0].barrio, B[0].assets], 'the second barrio, as its box on the map gives it');
  tryAll(t, 'countBack', 4, D.back.options.indexOf(D.back.answer), 4);
  assert.strictEqual(els.lnCountTry.href, `index.html#c=${D.back.at[0]},${D.back.at[1]},13&l=barrios`);
  const l = D.practice.list;
  assert.deepStrictEqual([l.answer, l.values.length % 2, l.reach], [med(l.values), 0, l.values.filter(x => x >= l.mean).length]);
  assert.deepStrictEqual(l.values, B.filter(b => b.municipality === l.name).map(b => b.assets).sort((a, b) => a - b), 'the barrios of a real municipio');
  type('countP1', String(l.answer));
  assert.ok(els.lnCountP1.innerHTML.includes(`<b>Right.</b> With an even number of barrios, the median is halfway between the two in the middle: ${l.mid[0]} and ${l.mid[1]} give ${fmt(l.answer, 1)}.`));
  type('countP1', String(l.mean));
  assert.ok(els.lnCountP1.innerHTML.includes('<b>Too high.</b>'), 'the mean is not the median');
  assert.ok(D.practice.border.in_barrios <= D.practice.border.counted && D.practice.border.counted === COUNTED().length);
  tryAll(t, 'countP2', 3, ['both', 'one', 'none'].indexOf(D.practice.border.answer), 3);
});

test('What overlaps, the part the visitor does: two layers over the places of a real piece of the map, counted inside one, either or both', async () => {
  const D = DO('overlay'), t = doing('en', ['overlay']), { els, press, type, fmt } = t, I = D.inside;
  await tick();
  const n = (g) => D.pts[g].length / 2;
  assert.deepStrictEqual([D.n, I.flood, I.prot, I.both, I.either], [n('none') + n('flood') + n('prot') + n('both'), n('flood') + n('both'), n('prot') + n('both'), n('both'), n('flood') + n('prot') + n('both')], 'each place is in one group, and the counts are the groups\'');
  assert.ok(I.both > 0 && I.both < Math.min(I.flood, I.prot) && D.d.flood.length > 500 && D.d.prot.length > 500);
  // across the island: the build's flags against the map's own test on the outlines the map draws
  const flood = DATA('flood.geojson').features.filter(f => f.properties.SFHA_TF === 'T').map(f => ({ g: f.geometry, box: Study.bbox(f.geometry) }));
  const drawn = COUNTED().filter(p => isFinite(p.lat) && isFinite(p.lng));
  const moved = drawn.filter(p => !!p.sfha !== flood.some(a => p.lng >= a.box[0] && p.lng <= a.box[2] && p.lat >= a.box[1] && p.lat <= a.box[3] && Study.inside(a.g, p.lng, p.lat))).length;
  assert.deepStrictEqual([D.island.drawn, D.island.moved], [drawn.length, moved], 'the places that change sides between the full outlines and the drawn ones');
  const muni = DATA('municipalities.json'), sum = (k) => total(Object.values(muni).map(m => m[k]));
  assert.deepStrictEqual([D.island.places, D.island.inside, D.island.pct], [sum('assets'), sum('in_sfha'), +(sum('in_sfha') / sum('assets') * 100).toFixed(1)]);
  let h = els.lnOverlayView1.innerHTML;
  assert.ok(h.includes(`holds <b>${fmt(D.n)}</b> tourism places. Turn a layer on`) && !h.includes('<path'), 'no layer is on at the start');
  assert.strictEqual(count(h, /<circle /g), D.n, 'one point for each place');
  assert.ok(!els.lnOverlayCtl1.innerHTML.includes('data-act="mode"'), 'how to count two layers is asked once two are on');
  press('overlay1', 'layer', 'flood');
  h = els.lnOverlayView1.innerHTML;
  assert.ok(h.includes(`<b>${fmt(I.flood)}</b> of the ${fmt(D.n)} places are inside the flood hazard area: ${fmt(I.flood / D.n * 100, 1)}%.`) && h.includes(`<path d="${D.d.flood}"`) && !h.includes(D.d.prot));
  const red = (v) => count((v.split('fill="#B82415"').slice(1).join('')), /<circle /g);
  assert.strictEqual(red(h), I.flood, 'the places inside are the red ones');
  press('overlay1', 'layer', 'prot');
  h = els.lnOverlayView1.innerHTML;
  assert.ok(h.includes(`<b>${fmt(I.either)}</b> of the ${fmt(D.n)} places are inside at least one of the two layers`) && h.includes(`fewer than ${fmt(I.flood)} plus ${fmt(I.prot)}, because ${fmt(I.both)} places are inside both.`));
  assert.strictEqual(red(h), I.either);
  assert.ok(els.lnOverlayCtl1.innerHTML.includes('data-act="mode" data-v="either" aria-pressed="true"'));
  assert.strictEqual(done(els.lnOverlayGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  // the challenge: inside both, then inside at least one. The second is not done before the first
  press('overlay2', 'mode', 'either');
  assert.strictEqual(done(els.lnOverlayGoals.innerHTML), 0, '"at least one" is how the figure starts: it counts once "both" was seen');
  press('overlay2', 'mode', 'both');
  let g = els.lnOverlayGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> ${fmt(I.both)} of the ${fmt(D.n)} places are inside the two layers at once.`));
  assert.strictEqual(red(els.lnOverlayView2.innerHTML), I.both);
  press('overlay2', 'mode', 'either');
  g = els.lnOverlayGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes(`${fmt(I.either)} places: ${fmt(I.flood)} in the flood hazard area plus ${fmt(I.prot)} in a protected area, less the ${fmt(I.both)} that both hold.`) && g.includes('An overlay answers the one you ask.'));
  press('overlay2', 'layer', 'flood');
  assert.ok(els.lnOverlayView2.innerHTML.includes(`<b>${fmt(I.prot)}</b> of the ${fmt(D.n)} places are inside a protected area`));
  // the questions
  assert.strictEqual(D.guess.answer, I.flood);
  tryAll(t, 'overlayGuess', 4, D.guess.options.indexOf(D.guess.answer), 3);
  const b = DATA('barrios.geojson').features.map(f => f.properties).find(x => x.barrio === D.back.barrio && x.municipality === D.back.municipality);
  assert.deepStrictEqual([D.back.places, D.back.inside, D.back.answer], [b.assets, b.sfha, b.assets - b.sfha], 'the barrio\'s box on the map gives the two numbers; the answer is their difference');
  tryAll(t, 'overlayBack', 4, D.back.options.indexOf(D.back.answer), 4);
  assert.strictEqual(els.lnOverlayTry.href, `index.html#c=${D.back.at[0]},${D.back.at[1]},14&l=places,flood,barrios`);
  const s = D.practice.share, two = D.practice.two, share = (m) => muni[m].in_sfha / muni[m].assets;
  const most = Object.keys(muni).filter(m => muni[m].assets).sort((p, q) => share(q) - share(p))[0], count1 = Object.keys(muni).sort((p, q) => muni[q].in_sfha - muni[p].in_sfha)[0];
  assert.deepStrictEqual([s.name, s.answer, two.a.name, two.b.name], [most, Math.round(share(most) * 100), most, count1], 'the municipio with the largest share, and the one with the most places inside');
  type('overlayP1', String(s.answer));
  assert.ok(els.lnOverlayP1.innerHTML.includes(`<b>Right.</b> ${fmt(s.inside)} divided by ${fmt(s.places)} is about ${s.answer}%`));
  type('overlayP1', String(s.answer + 3));
  assert.ok(els.lnOverlayP1.innerHTML.includes('<b>Close enough.</b>'));
  tryAll(t, 'overlayP2', 3, 2, 3);
  assert.strictEqual(two.answer, 'each');
});

// the plaza of lessons B3 and B4, and what a ring around it holds, counted here as the Area around a point tool counts
const PLAZA = (D) => {
  const k = 111320 * Math.cos(D.lat * Math.PI / 180), away = (lng, lat) => Math.hypot((lng - D.lng) * k, (lat - D.lat) * 110574);
  const listed = DATA('places.json').filter(p => !p.withheld && isFinite(p.lat) && isFinite(p.lng)), blocks = DATA('population_blocks.json');
  return { places: (m) => listed.filter(p => away(p.lng, p.lat) <= m).length, residents: (m) => total(blocks.filter(b => away(b[0], b[1]) <= m).map(b => b[2])) };
};

test('What is near, the part the visitor does: the distance of a ring around the plaza, and what it holds', async () => {
  const D = DO('near'), t = doing('en', ['near']), { els, press, slide, type, fmt } = t, R = D.rings, P = PLAZA(D);
  await tick();
  const dist = (m) => (m >= 1000 ? `${fmt(m / 1000, m % 1000 ? 1 : 0)} km` : `${fmt(m)} m`);
  for (const r of R) assert.deepStrictEqual([r.places, r.residents, r.km2], [P.places(r.m), P.residents(r.m), +(Math.PI * r.m * r.m / 1e6).toFixed(2)], `the ring of ${r.m} m`);
  assert.ok(R.length >= 6 && R.every((r, i) => !i || r.m > R[i - 1].m) && D.tool.length >= 3);
  assert.strictEqual(D.pts.length / 2, R[R.length - 1].places, 'the drawing holds the places of the widest ring');
  let h = els.lnNearView1.innerHTML;
  assert.ok(h.includes(`Within <b>${dist(R[D.start].m)}</b> of the plaza: <b>${fmt(R[D.start].places)}</b> tourism places and about <b>${fmt(R[D.start].residents)}</b> residents`));
  assert.strictEqual(count(h, /<circle /g), D.pts.length / 2 + 3, 'every place, the two rings and the plaza');
  for (const r of R) assert.ok(h.includes(`<td>${fmt(r.places)}</td><td>${fmt(r.residents)}</td><td>${fmt(r.km2, 1)}</td>`), `${r.m} m is in the table`);
  const twice = R.findIndex(r => r.m === R[D.start].m * 2);
  slide('near1', 'ring', twice);
  h = els.lnNearView1.innerHTML;
  assert.ok(h.includes('The distance is 2 times that of the ' + dist(R[D.start].m) + ' ring, and the area 4 times.'), 'twice the distance, four times the area');
  assert.ok(h.includes(`<tr class="ln-on"><th scope="row">${dist(R[twice].m)}</th>`));
  // the challenge: half of the places, then half of the residents, each at the shortest distance that holds it
  const last = R[R.length - 1], half = (k) => R.findIndex(r => r[k] * 2 > last[k]);
  assert.deepStrictEqual([D.goals.places, D.goals.residents], [half('places'), half('residents')]);
  assert.ok(D.goals.places < D.goals.residents && D.goals.places !== D.start, 'the places gather nearer the plaza than the residents');
  slide('near1', 'ring', D.goals.places);
  assert.strictEqual(done(els.lnNearGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  press('near2', 'ring', R.length - 1);
  assert.strictEqual(done(els.lnNearGoals.innerHTML), 0, 'the widest ring holds everything and is not the shortest');
  press('near2', 'ring', D.goals.places);
  let g = els.lnNearGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> At ${dist(R[D.goals.places].m)} the ring holds ${fmt(R[D.goals.places].places)} of the ${fmt(last.places)} tourism places within ${dist(last.m)}`));
  press('near2', 'ring', D.goals.residents);
  g = els.lnNearGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes('The residents live farther out.') && g.includes('What is near depends on what you count.'));
  // the questions
  assert.strictEqual(D.guess.answer, Math.round(R[D.guess.b].km2 / R[D.guess.a].km2));
  assert.strictEqual(R[D.guess.b].m, 2 * R[D.guess.a].m);
  tryAll(t, 'nearGuess', 3, D.guess.options.indexOf(D.guess.answer), 3);
  assert.deepStrictEqual(D.tool.map(i => R[i].m), [400, 800, 1000, 1600].filter(m => m <= last.m), 'the distances the tool offers (site/js/studyareas.js DIST), as far as the slider goes');
  assert.match(read('js/studyareas.js'), /DIST = \[400, 800, 1000, 1600, 5000\]/);
  assert.strictEqual(D.back.answer, P.residents(R[D.back.i].m));
  tryAll(t, 'nearBack', D.back.options.length, D.back.options.indexOf(D.back.answer), D.back.options.length);
  assert.strictEqual(els.lnNearTry.href, `index.html#c=${D.lat},${D.lng},16&l=places&mt=b:study:saAroundH`);
  assert.strictEqual(els.lnNearRings.href, `index.html#c=${D.lat},${D.lng},16&l=stops,rings`);
  const p = D.practice.triple;
  assert.deepStrictEqual([R[p.b].m, p.answer], [3 * R[p.a].m, R[p.b].km2]);
  type('nearP1', String(p.answer));
  assert.ok(els.lnNearP1.innerHTML.includes(`<b>Right.</b> 3 times the distance gives 9 times the area: ${fmt(p.answer, 1)} km².`));
  type('nearP1', String(+(R[p.a].km2 * 9).toFixed(1)));
  assert.ok(/<b>(Close enough|Right)\.<\/b>/.test(els.lnNearP1.innerHTML), 'nine times the rounded area is close enough');
  const w = DO('network').steps.find(s => s.m === R[D.practice.bridge.i].m);
  assert.deepStrictEqual([D.practice.bridge.ring, D.practice.bridge.walk, D.practice.bridge.minutes], [R[D.practice.bridge.i].residents, w.residents, w.min], 'the walk of lesson B4, beside the ring of the same distance');
  tryAll(t, 'nearP2', 3, 0, 3);
});

test('How to get there, the part the visitor does: a walk along the roads beside the ring of the same distance', async () => {
  const D = DO('network'), t = doing('en', ['network']), { els, press, type, fmt } = t, W = D.steps, P = PLAZA(D);
  await tick();
  assert.deepStrictEqual(W.map(s => s.min), [5, 10, 15, 20], 'the minutes the tool offers');
  assert.match(read('js/studyareas.js'), /WALK_MPM = 80[\s\S]*WALK_MIN = \[5, 10, 15, 20\]|WALK_MIN = \[5, 10, 15, 20\][\s\S]*WALK_MPM = 80/);
  for (const s of W) {
    assert.deepStrictEqual([s.m, s.ring_residents, s.ring_km2], [s.min * D.mpm, P.residents(s.m), +(Math.PI * s.m * s.m / 1e6).toFixed(2)], `the ring of ${s.min} minutes`);
    // the shape drawn is the walk: its rows of cells add up to the walk's area, and none leaves the ring by more than a cell
    let cells = 0, far = 0;
    for (let k = 0; k < s.rects.length; k += 4) {
      const [x0, y0, x1, y1] = s.rects.slice(k, k + 4);
      assert.ok(x1 > x0 && y1 > y0);
      cells += (x1 - x0) * (y1 - y0);
      for (const [x, y] of [[x0, y0], [x1, y0], [x0, y1], [x1, y1]]) far = Math.max(far, Math.hypot(x - D.at[0], y - D.at[1]) * D.cell);
    }
    assert.ok(Math.abs(cells * D.cell * D.cell / 1e6 - s.km2) < 0.02, `${s.min} minutes: ${cells} cells for ${s.km2} km²`);
    assert.ok(far <= s.m + 2 * D.cell && s.km2 < s.ring_km2 && s.residents <= s.ring_residents, `${s.min} minutes: the walk stays inside its ring`);
  }
  let h = els.lnNetworkView1.innerHTML;
  const now = (s) => `In <b>${s.min} minutes</b> (${s.m >= 1000 ? fmt(s.m / 1000, 1) + ' km' : s.m + ' m'}) the walk along mapped roads reaches about <b>${fmt(s.residents)}</b> residents.`;
  assert.ok(els.lnNetworkCtl1.innerHTML.includes(`data-v="${D.start}" aria-pressed="true"`) && h.includes(now(W[D.start])), 'opens on the walk the registry names');
  assert.ok(h.includes(`The walk reaches <b>${fmt(W[D.start].residents / W[D.start].ring_residents * 100)}%</b> of them.`));
  for (const s of W) assert.ok(h.includes(`<td>${fmt(s.residents)}</td><td>${fmt(s.ring_residents)}</td><td>${fmt(s.km2, 1)}</td><td>${fmt(s.ring_km2, 1)}</td>`), `${s.min} minutes is in the table`);
  assert.strictEqual(count(h, /<path d="M/g), 1, 'one shape for the walk');
  // the challenge
  const pct = W.map(s => s.residents / s.ring_residents);
  assert.deepStrictEqual([D.goals.low, D.goals.promise], [pct.indexOf(Math.min(...pct)), W.findIndex(s => s.residents >= W[D.start].ring_residents)]);
  assert.ok(D.goals.promise > D.start, 'by road it takes longer than the straight line says');
  press('network1', 'walk', D.goals.low);
  assert.ok(els.lnNetworkView1.innerHTML.includes(now(W[D.goals.low])));
  assert.strictEqual(done(els.lnNetworkGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  press('network2', 'walk', D.goals.low);
  let g = els.lnNetworkGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> In ${W[D.goals.low].min} minutes the walk reaches ${fmt(W[D.goals.low].residents)} of the ${fmt(W[D.goals.low].ring_residents)} residents of its ring`));
  press('network2', 'walk', D.goals.promise);
  g = els.lnNetworkGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes(`It takes ${W[D.goals.promise].min} minutes: the walk reaches ${fmt(W[D.goals.promise].residents)} residents.`) && g.includes('A walk says who can arrive.'));
  // the questions
  assert.strictEqual(D.guess.answer, W[D.guess.i].residents);
  tryAll(t, 'networkGuess', 3, D.guess.options.indexOf(D.guess.answer), 3);
  assert.strictEqual(D.back.answer, W[D.back.i].residents);
  const near = D.back.options.slice().sort((a, b) => Math.abs(a - D.back.answer) - Math.abs(b - D.back.answer));
  assert.ok(Math.abs(near[1] - D.back.answer) > 0.3 * D.back.answer, 'the other choices are far from the walk: a summary a few percent off still has one closest');
  tryAll(t, 'networkBack', 4, D.back.options.indexOf(D.back.answer), 4);
  assert.strictEqual(els.lnWalkTry.href, `index.html#c=${D.lat},${D.lng},15&mt=b:study:saWalkH`);
  const p = D.practice.share, s = W[p.i];
  assert.strictEqual(p.answer, Math.round(s.residents / s.ring_residents * 100));
  type('networkP1', String(p.answer));
  assert.ok(els.lnNetworkP1.innerHTML.includes(`<b>Right.</b> ${fmt(s.residents)} divided by ${fmt(s.ring_residents)} is about ${p.answer}%.`));
  tryAll(t, 'networkP2', 3, 1, 3);
  assert.strictEqual(D.practice.larger.answer, 'no');
});

test('Between measurements, the part the visitor does: the gauges nearest to a municipio, read from the layer\'s own file, and no surface', async () => {
  const D = DO('between'), t = doing('en', ['between']), { els, choose, place, type, fmt } = t;
  await new Promise(r => setTimeout(r, 20));   // the gauges are read from their own file
  const G = GAUGES.features.map(f => f.geometry.coordinates), N = D.names.length;
  const km = (a, b) => Math.hypot((a[0] - b[0]) * 111.32 * Math.cos(a[1] * Math.PI / 180), (a[1] - b[1]) * 110.574);
  const near = D.mid.map(m => G.map((g, j) => [km(m, g), j]).sort((p, q) => p[0] - q[0]));
  const order = D.names.map((_, i) => i).sort((p, q) => near[q][0][0] - near[p][0][0] || (D.names[p] < D.names[q] ? -1 : 1)), rank = (i) => order.indexOf(i) + 1;
  // what the build knows: the middle of each municipio and the projection of the small map
  const fc = DATA('municipios.geojson');
  D.names.forEach((n, i) => { const b = Study.bbox(fc.features.find(f => f.properties.municipality === n).geometry); assert.deepStrictEqual(D.mid[i], [+((b[0] + b[2]) / 2).toFixed(4), +((b[1] + b[3]) / 2).toFixed(4)], n); });
  const mm = require(path.join(SITE, 'js', 'core', 'minimap.js')).project(fc, D.names, MAP.w);
  assert.deepStrictEqual([D.proj.x0, D.proj.y1, D.proj.s], [mm.x0, mm.y1, +mm.s.toFixed(4)], 'the gauges are placed on the small map by its own projection');
  assert.strictEqual(D.land_km2, Math.round(total(D.names.map(n => DATA('municipalities.json')[n].land_km2))));
  let h = els.lnBetweenView1.innerHTML;
  assert.ok(h.includes(`<b>${G.length}</b> rain gauges for ${fmt(D.land_km2)} km² of land: one for every <b>${fmt(D.land_km2 / G.length)}</b> km².`), 'counted from the file, not typed');
  const apart = G.map((a, i) => Math.min(...G.filter((_, j) => j !== i).map(b => km(a, b)))).sort((a, b) => a - b);
  assert.strictEqual(fmt(apart[0], 1), '10.6', 'the two gauges of the east');
  assert.ok(h.includes(`the nearest other gauge is ${fmt(apart[(G.length - 1) / 2], 1)} km away (the median). The most isolated gauge is ${fmt(apart[G.length - 1], 1)} km from any other.`));
  assert.strictEqual(count(h, /<circle /g), G.length, 'one point for each gauge');
  assert.ok(!/<(image|rect|linearGradient|radialGradient)/.test(h) && new Set(fills(h)).size === 1, 'no surface between the gauges: every municipio has the same plain fill (decision 93 (c))');
  assert.ok(!h.includes('<line') && !h.includes('<table'), 'nothing is followed at the start');
  const far = order[0], close = order[N - 1];
  choose('between1', 'pick', far);
  h = els.lnBetweenView1.innerHTML;
  assert.strictEqual(count(h, /<line /g), D.nearest, 'a line to each of its nearest gauges');
  assert.strictEqual(count(h, /<tr><th scope="row">Gauge /g), D.nearest);
  assert.ok(h.includes(`<b>${D.names[far]}</b>: the gauge nearest to its middle is ${GAUGES.features[near[far][0][1]].properties.name}, <b>${fmt(near[far][0][0], 1)} km</b> away. Of the ${N} municipios it is number 1,`));
  assert.ok(h.includes(`<td>${fmt(near[far][D.nearest - 1][0], 1)}</td>`) && new Set(fills(h)).size === 2, 'only the municipio followed is marked');
  assert.strictEqual(done(els.lnBetweenGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  // the challenge: one of the farthest, one of the nearest; a municipio in the middle reaches neither
  choose('between2', 'pick', order[Math.floor(N / 2)]);
  assert.strictEqual(done(els.lnBetweenGoals.innerHTML), 0);
  choose('between2', 'pick', order[D.far - 1]);
  let g = els.lnBetweenGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`It is number ${D.far} of the ${N} municipios, counted from the farthest.`));
  place('between2', close);
  g = els.lnBetweenGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes(`${D.names[close]}: ${GAUGES.features[near[close][0][1]].properties.name} is ${fmt(near[close][0][0], 1)} km from its middle.`) && g.includes('paints no surface between them'));
  assert.ok(rank(close) > N - D.far && D.far * 2 < N);
  // the questions: the two that need the gauges, and the two that need only what the build knows
  const opts = [...els.lnBetweenGuess.innerHTML.matchAll(/data-act="pick" data-v="\d+" aria-pressed="\w+">([^<]+)</g)].map(m => m[1]);
  assert.deepStrictEqual(opts, [far, order[Math.floor(N / 2)], close].map(i => D.names[i]).sort(), 'the farthest, one in the middle and the nearest, by name');
  tryAll(t, 'betweenGuess', 3, opts.indexOf(D.names[far]), 3);
  assert.deepStrictEqual([D.back.answer, D.back.cells], ['slope', DATA('slope_surface.json').cells_drawn], 'Slope has a value in every cell it draws');
  tryAll(t, 'betweenBack', 3, ['rain', 'slope', 'both'].indexOf(D.back.answer), 3);
  const heat = DATA('heat_surface.json');
  assert.deepStrictEqual([D.cell_m, D.practice.cells.answer, D.practice.trust.cells], [Math.round(heat.pixel_m), Math.round(1e6 / (heat.pixel_m * heat.pixel_m)), heat.cells_drawn]);
  type('betweenP1', String(D.practice.cells.answer));
  assert.ok(els.lnBetweenP1.innerHTML.includes(`<b>Right.</b> One km² is 1,000,000 m². A cell of ${D.cell_m} m covers ${fmt(D.cell_m * D.cell_m)} m².`));
  tryAll(t, 'betweenP2', 3, 0, 3);
  // the layer's own file is the one thing this lesson reads: nothing is stored, nothing is sent, and no figure is built ahead from it
  const js = read('js/learn_do_between.js');
  assert.deepStrictEqual(js.match(/fetchJson\('[^']+'\)/g), ['fetchJson(\'data/rain_gauges.geojson\')']);
  for (const word of ['localStorage', 'sessionStorage', 'indexedDB', 'cookie', 'sendBeacon', 'XMLHttpRequest', ' fetch(', 'method:']) assert.ok(!js.includes(word), word);
  for (const l of ASK.filter(x => x !== 'between')) assert.ok(!read(`js/learn_do_${l}.js`).includes('fetch'), `${l} reads nothing`);
  assert.ok(!JSON.stringify(D).includes('Gauge') && D.gauges === undefined, 'the data file holds no gauge');
});

test('Between measurements when the gauges cannot be read: the lesson keeps its practice questions and says so', async () => {
  const t = doing('en', ['between'], { gauges: null }), { els } = t;
  await new Promise(r => setTimeout(r, 20));
  assert.ok(els.lnBetweenFig.innerHTML.includes('The rain gauges could not be read.'));
  assert.ok(els.lnBetweenP1.innerHTML.includes('About how many cells cover one km²?') && els.lnBetweenP2.innerHTML.includes('contour lines'));
  assert.strictEqual(els.lnBetweenGuess.innerHTML, '', 'no question that needs the gauges');
  const few = doing('en', ['between'], { gauges: { features: GAUGES.features.slice(0, 2) } });
  await new Promise(r => setTimeout(r, 20));
  assert.ok(few.els.lnBetweenFig.innerHTML.includes('could not be read'), 'too few gauges to name the nearest ones');
});

test('Where things concentrate, the part the visitor does: the same places in hexagons of the three sizes the map offers', async () => {
  const D = DO('concentrate'), t = doing('en', ['concentrate']), { els, press, type, fmt } = t, Z = D.sizes;
  await tick();
  assert.deepStrictEqual(Z.map(z => 'hex' + z.km2), [...read('index.html').matchAll(/<option value="(hex\d+)">/g)].map(m => m[1]), 'the sizes of the map\'s own menu');
  const pts = COUNTED().filter(p => isFinite(p.lat) && isFinite(p.lng)).map(p => ({ lat: p.lat, lng: p.lng }));
  const blocks = DATA('population_blocks.json').map(b => ({ lat: b[1], lng: b[0], w: b[2] }));
  Z.forEach((z, i) => {
    const bins = Hexbin.bin(pts, { area: z.km2 }), c = bins.cells.map(x => x.n).sort((a, b) => b - a);
    let run = 0, half = 0; for (const n of c) { run += n; half++; if (run * 2 >= pts.length) break; }
    assert.deepStrictEqual([z.cells, z.places, z.max, z.second, z.half, z.one], [c.length, pts.length, c[0], c[1], half, c.filter(n => n === 1).length], `hexagons of ${z.km2} km²`);
    const marks = z.rows.join('').replace(/\./g, '');
    assert.deepStrictEqual([marks.length, count(marks, /[5-9]/g)], [z.cells, z.half], 'one mark for each hexagon, and the fullest half told apart');
    const top = (cells, f) => new Set(cells.slice().sort((a, b) => f(b) - f(a) || (a.id < b.id ? -1 : 1)).slice(0, D.top).map(x => x.id));
    const a = top(bins.cells, x => x.n), b = top(Hexbin.bin(blocks, { area: z.km2 }).cells, x => x.w);
    assert.strictEqual(z.people, [...a].filter(id => b.has(id)).length, `${z.km2} km²: the fullest for places that are also the fullest for residents`);
    press('concentrate1', 'size', i);
    const h = els.lnConcentrateView1.innerHTML;
    assert.ok(h.includes(`fall in <b>${fmt(z.cells)}</b> hexagons of ${z.km2} km². The fullest holds <b>${fmt(z.max)}</b>, and ${fmt(z.one)} hold a single place.`));
    assert.strictEqual(count(h, /M-?[\d.]+ -?[\d.]+l/g), z.cells, 'one hexagon drawn for each cell');
  });
  assert.strictEqual(done(els.lnConcentrateGoals.innerHTML), 0, 'a goal is reached only with the challenge\'s own controls');
  press('concentrate1', 'size', D.start);
  assert.ok(!els.lnConcentrateView1.innerHTML.includes('#B82415'));
  press('concentrate1', 'mark', 'half');
  let h = els.lnConcentrateView1.innerHTML;
  assert.ok(h.includes(`Half of the places are in the <b>${fmt(Z[D.start].half)}</b> fullest hexagons, shown in red: ${fmt(Z[D.start].half / Z[D.start].cells * 100, 1)}% of the hexagons.`));
  const red = total([...h.matchAll(/<path d="([^"]+)" fill="#B82415"/g)].map(m => count(m[1], /M/g)));
  assert.strictEqual(red, Z[D.start].half, 'the red hexagons are the fullest half');
  press('concentrate1', 'mark', 'half');
  assert.ok(!els.lnConcentrateView1.innerHTML.includes('#B82415'), 'the mark comes off');
  // the challenge
  const share = Z.map(z => z.half / z.cells);
  assert.deepStrictEqual([D.goals.tight, Z.map((z, i) => (z.max >= D.times * z.second ? i : -1)).filter(i => i >= 0)], [share.indexOf(Math.min(...share)), [D.goals.alone]]);
  assert.ok(D.goals.tight !== D.start && D.goals.alone !== D.start && D.goals.tight !== D.goals.alone);
  press('concentrate2', 'size', D.goals.tight);
  let g = els.lnConcentrateGoals.innerHTML;
  assert.strictEqual(done(g), 1);
  assert.ok(g.includes(`<b>Done.</b> With hexagons of ${Z[D.goals.tight].km2} km², half of the places are in ${fmt(Z[D.goals.tight].half)} of the ${fmt(Z[D.goals.tight].cells)} hexagons`));
  press('concentrate2', 'size', D.goals.alone);
  g = els.lnConcentrateGoals.innerHTML;
  assert.strictEqual(done(g), 2);
  assert.ok(g.includes(`the fullest holds ${fmt(Z[D.goals.alone].max)} places and the next ${fmt(Z[D.goals.alone].second)}`) && g.includes('The size of the cell is a choice'));
  // the questions
  assert.strictEqual(D.guess.answer, Z[D.start].half);
  tryAll(t, 'concentrateGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  assert.strictEqual(D.back.answer, Z[D.back.i].cells, 'the number the note under the map\'s legend gives');
  assert.match(read('js/app.js'), /\{n\} places in \{h\} hexagons\./);
  tryAll(t, 'concentrateBack', D.back.options.length, D.back.options.indexOf(D.back.answer), 4);
  const p = D.practice.density, q = D.practice.people;
  assert.strictEqual(p.answer, +(Z[D.start].max / Z[D.start].km2).toFixed(1));
  type('concentrateP1', String(p.answer));
  assert.ok(els.lnConcentrateP1.innerHTML.includes(`<b>Right.</b> ${fmt(Z[D.start].max)} divided by ${Z[D.start].km2} is ${fmt(p.answer, 1)} for each km².`));
  assert.deepStrictEqual([q.answer, Z[q.low].people], [Z[q.i].people, Math.min(...Z.map(z => z.people))]);
  assert.ok(q.answer > Z[q.low].people, 'at the largest size the fullest hexagons for places are more often the fullest for residents');
  tryAll(t, 'concentrateP2', q.options.length, q.options.indexOf(q.answer), 3);
});

test('the six lessons of Ask a question in Spanish: every sentence has its Spanish, in usted, and no value is left unfilled', async () => {
  const t = doing('es', ASK), { els, press, slide, choose } = t;
  await new Promise(r => setTimeout(r, 20));
  for (const l of ASK) {
    const es = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', `learn_do_${l}.json`), 'utf8'));
    const js = read(`js/learn_do_${l}.js`), keys = [...js.matchAll(/\bTh?\('((?:[^'\\]|\\.)+)'/g)].map(m => m[1].replace(/\\'/g, '\''));
    assert.ok(keys.length >= 30, `${l}: ${keys.length} sentences`);
    for (const k of keys) {
      assert.strictEqual(typeof es[k], 'string', `${l}: no Spanish for: ${k}`);
      assert.deepStrictEqual((es[k].match(/\{\w+\}/g) || []).sort(), (k.match(/\{\w+\}/g) || []).sort(), `${l}: the values of: ${k}`);
      assert.ok(!/"/.test(es[k]), `«…», not straight quotes: ${es[k]}`);
      assert.ok(!/\b(tú|tu|tus|te|ti|contigo)\b/i.test(es[k]), `usted, not tú: ${es[k]}`);
      assert.ok(!/\d/.test(k.replace(/\{\w+\}/g, '')), `${l}: a number typed into a sentence: ${k}`);
    }
    assert.deepStrictEqual(Object.keys(es).filter(k => k !== '_about' && !keys.includes(k)), [], `${l}: Spanish for a sentence the lesson no longer says`);
    assert.ok(!/\bTn\(/.test(js), `${l}: every sentence is a T() or Th() key`);
  }
  // the challenges and two answers of each question, so that their sentences are on the page too
  const C = DO('count'), N = DO('near'), W = DO('network'), H = DO('concentrate');
  slide('count1', 'drop', 1); slide('count1', 'drop', C.goals.moves + 1);
  for (let k = 0; k < C.goals.moves; k++) press('count2', 'step', -1);
  for (let k = 0; k < C.goals.moves - 1; k++) press('count2', 'step', 1);
  press('overlay2', 'layer', 'flood'); press('overlay2', 'layer', 'prot'); press('overlay2', 'mode', 'both'); press('overlay2', 'mode', 'either');
  slide('near1', 'ring', N.goals.places); press('near2', 'ring', N.goals.places); press('near2', 'ring', N.goals.residents);
  press('network2', 'walk', W.goals.low); press('network2', 'walk', W.goals.promise);
  choose('between2', 'pick', 0); for (let i = 0; i < DO('between').names.length; i++) choose('between2', 'pick', i); choose('between1', 'pick', 3);
  press('concentrate2', 'size', H.goals.tight); press('concentrate2', 'size', H.goals.alone); press('concentrate1', 'mark', 'half');
  for (const l of ASK) for (const q of ['Guess', 'Back', 'P2']) for (let i = 0; i < 3; i++) press(l + q, 'pick', i);
  const text = (id) => els[id].innerHTML.replace(/<svg[\s\S]*?<\/svg>/g, '').replace(/<option[^>]*>[^<]*<\/option>/g, '').replace(/<[^>]+>/g, ' ');
  for (const id of Object.keys(els)) {
    assert.ok(!/undefined|NaN|\{\w+\}/.test(els[id].innerHTML), `${id}: a value left unfilled`);
    for (const en of ['Done.', 'Right.', 'Not quite.', ' the ', ' of the ', 'Choose', 'Tourism places', 'tourism places', ' and ', 'Layers', 'residents', 'hexagons', 'minutes', 'gauges', 'barrios are', 'Ring'])
      assert.ok(!text(id).includes(en), `${id} still says "${en}": ${text(id).slice(0, 200)}`);
  }
  for (const l of ASK) assert.strictEqual(done(els[`ln${cap(l)}Goals`].innerHTML), 2, `${l}: the goals reached are said in Spanish too`);
  assert.ok(els.lnCountGoals.innerHTML.includes('<b>Logrado.</b> Sin ') && els.lnCountView1.innerHTML.includes('>Mediana '));
  assert.ok(els.lnOverlayGoals.innerHTML.includes('«Dentro de las dos» y «dentro de al menos una» son dos preguntas'));
  assert.ok(els.lnNearView1.innerHTML.includes('lugares turísticos y unos <b>') && els.lnNetworkView1.innerHTML.includes('La caminata alcanza al <b>'));
  assert.ok(els.lnBetweenView1.innerHTML.includes('Los 3 pluviómetros más cercanos al centro de') && els.lnBetweenGoals.innerHTML.includes('no pinta ninguna superficie'));
  assert.ok(els.lnConcentrateView1.innerHTML.includes('en rojo') && els.lnConcentrateGoals.innerHTML.includes('Los otros tamaños dan ') && / y \d/.test(els.lnConcentrateGoals.innerHTML), 'a list joined as Spanish joins it');
});

// ---- the five lessons of "Judge a map" and "Take it further" (decision 137, step 5) ----
test('The size of the area, the part the visitor does: one dot for each area, the municipio followed, and the fullest area at each size', async () => {
  const D = DO('areasize'), t = doing('en', ['areasize']), { els, press, choose, type, fmt } = t, pc = (v) => `${fmt(v, 1)}%`;
  await tick();
  assert.strictEqual(count(els.lnAreasizeView1.innerHTML, /<circle /g), 78, 'one dot for each municipio');
  assert.ok(els.lnAreasizeView1.innerHTML.includes(`from <b>${pc(D.lo)}</b> to <b>${pc(D.hi)}</b>`));
  press('areasize1', 'size', 'barrio');
  let h = els.lnAreasizeView1.innerHTML;
  assert.strictEqual(count(h, /<circle /g), D.kept, 'one dot for each barrio with a rate sure enough');
  assert.ok(h.includes(`${fmt(D.above)} barrios are above the highest municipio, and ${fmt(D.below)} below the lowest`));
  assert.ok([...h.matchAll(/cy="([\d.]+)"/g)].every(m => +m[1] > 2), 'the tallest stack fits the figure');
  const i = D.goals.hides[0], b = D.by[i];
  choose('areasize1', 'pick', i);
  h = els.lnAreasizeView1.innerHTML;
  assert.strictEqual(count(h, /fill="#B82415"/g), b.length, 'its barrios, and no other, are in red');
  assert.ok(h.includes(`Its ${b.length} barrios drawn, in red, run from ${pc(b[0])} to ${pc(b[b.length - 1])}`) && h.includes('stroke-dasharray'));
  const bare = D.by.findIndex(a => !a.length), one = D.by.findIndex(a => a.length === 1);
  choose('areasize1', 'pick', bare); assert.ok(els.lnAreasizeView1.innerHTML.includes('None of its barrios has a rate sure enough to draw.'));
  choose('areasize1', 'pick', one); assert.ok(els.lnAreasizeView1.innerHTML.includes('One of its barrios is drawn'));
  assert.ok(!els.lnAreasizeGoals.innerHTML.includes('lk-done'), 'the first figure does not answer the challenge');
  // no poverty rate for a hexagon, and the fullest area changes with the size
  press('areasize1', 'size', 'hex');
  assert.ok(!els.lnAreasizeView1.innerHTML.includes('<circle') && els.lnAreasizeView1.innerHTML.includes('publishes no poverty rate for a hexagon'));
  press('areasize1', 'what', 'places');
  const first = ['muni', 'barrio', 'hex'].map(z => { press('areasize1', 'size', z); return /this size: <b>([^<]+)<\/b>/.exec(els.lnAreasizeView1.innerHTML)[1]; });
  assert.deepStrictEqual(first, [D.tops.muni[0].name, `${D.tops.barrio[0].name}, in ${D.tops.barrio[0].of}`, `A hexagon in ${D.tops.hex[0].of}`]);
  for (const z of Object.values(D.tops)) assert.ok(z.every((x, k) => !k || z[k - 1].v >= x.v), 'the highest first');
  // the challenge: only in its own figure, and only with the barrios drawn
  press('areasize2', 'what', 'poverty'); press('areasize2', 'size', 'muni'); choose('areasize2', 'pick', i);
  assert.strictEqual(done(els.lnAreasizeGoals.innerHTML), 0, 'the municipios alone show nothing of what they hide');
  press('areasize2', 'size', 'barrio');
  assert.strictEqual(done(els.lnAreasizeGoals.innerHTML), 1);
  const other = D.names.findIndex((_, k) => !D.goals.hides.includes(k) && !D.goals.even.includes(k));
  choose('areasize2', 'pick', other); assert.strictEqual(done(els.lnAreasizeGoals.innerHTML), 1, 'another municipio reaches nothing');
  choose('areasize2', 'pick', D.goals.even[0]);
  assert.strictEqual(done(els.lnAreasizeGoals.innerHTML), 2);
  assert.ok(els.lnAreasizeGoals.innerHTML.includes('hides a lot in one municipio and little in another'));
  tryAll(t, 'areasizeGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  tryAll(t, 'areasizeBack', D.back.classes, D.back.answer, 2);
  const m = D.practice.mean;
  assert.strictEqual(m.answer, (m.people[0] * m.rates[0] + m.people[1] * m.rates[1]) / (m.people[0] + m.people[1]));
  type('areasizeP1', String(m.plain)); assert.strictEqual(said(els.lnAreasizeP1.innerHTML)[0], 'Too high.', 'the plain average of the two rates is not accepted');
  type('areasizeP1', String(m.answer)); assert.strictEqual(said(els.lnAreasizeP1.innerHTML)[0], 'Right.');
  tryAll(t, 'areasizeP2', 3, 1, 3);
  // a poverty rate is never put beside a barrio's name: the rates come as numbers alone, and only the fullest barrios for tourism places are named
  assert.ok(D.by.flat().every(v => typeof v === 'number'));
  assert.deepStrictEqual([...new Set(D.tops.barrio.flatMap(Object.keys))].sort(), ['n', 'name', 'of', 'v']);
});

test('Two patterns that match, the part the visitor does: leave a municipio out and the correlation is the map\'s own without it', async () => {
  const D = DO('cause'), t = doing('en', ['cause']), { els, press, choose, place, type, fmt } = t, St = require(path.join(SITE, 'js', 'core', 'stats.js'));
  await tick();
  assert.strictEqual(count(els.lnCauseView1.innerHTML, /<circle data-i=/g), 78);
  D.names.forEach((n, i) => assert.strictEqual(D.without[i], +St.correlation(D.deg.filter((_, j) => j !== i), D.pov.filter((_, j) => j !== i), 77).r.toFixed(2), n));
  const [s] = D.goals.stronger, [w] = D.goals.weaker, step = (i) => Math.round((Math.abs(D.without[i]) - Math.abs(D.r)) * 100) / 100;
  assert.deepStrictEqual(D.names.map((_, i) => i).filter(i => step(i) >= D.moves), D.goals.stronger);
  assert.deepStrictEqual(D.names.map((_, i) => i).filter(i => step(i) <= -D.moves), D.goals.weaker);
  place('cause1', s);
  assert.ok(els.lnCauseView1.innerHTML.includes(`Without <b>${D.names[s]}</b>`) && els.lnCauseView1.innerHTML.includes(`<b>r = ${fmt(D.without[s], 2)}</b>`), 'a click on a point leaves it out');
  assert.strictEqual(count(els.lnCauseView1.innerHTML, /stroke-dasharray="3 2"/g), 1, 'the one left out is an empty ring');
  assert.strictEqual(done(els.lnCauseGoals.innerHTML), 0, 'the first figure does not answer the challenge');
  press('cause2', 'size', 'barrio');
  assert.strictEqual(count(els.lnCauseView2.innerHTML, /<circle /g), D.barrio.n);
  assert.ok(els.lnCauseView2.innerHTML.includes(`<b>r = ${fmt(D.barrio.r, 2)}</b>`) && !els.lnCauseCtl2.innerHTML.includes('<select') && !els.lnCauseView2.innerHTML.includes('data-lk-map'), 'a barrio is not named and cannot be chosen');
  press('cause2', 'size', 'muni');
  place('cause2', s); assert.strictEqual(done(els.lnCauseGoals.innerHTML), 1);
  choose('cause2', 'pick', D.names.findIndex((_, i) => step(i) === 0)); assert.strictEqual(done(els.lnCauseGoals.innerHTML), 1);
  choose('cause2', 'pick', w); assert.strictEqual(done(els.lnCauseGoals.innerHTML), 2);
  tryAll(t, 'causeGuess', 3, D.guess.options.indexOf(D.r), 3);
  tryAll(t, 'causeBack', D.back.options.length, D.back.options.indexOf(D.back.answer), 2);
  tryAll(t, 'causeP1', 3, 1, 3);
  type('causeP2', String(D.practice.people.answer)); assert.strictEqual(said(els.lnCauseP2.innerHTML)[0], 'Right.');
  assert.strictEqual(D.practice.people.answer, Math.round(100 - Math.max(...D.pov)));
});

test('What a map leaves out, the part the visitor does: two gaps by municipio, and a small count is never a number', async () => {
  const D = DO('leftout'), t = doing('en', ['leftout']), { els, press, choose, place, fmt } = t;
  await tick();
  assert.ok(els.lnLeftoutView1.innerHTML.includes(`<b>${fmt(D.all.counted)}</b>`) && els.lnLeftoutView1.innerHTML.includes(`<b>${fmt(D.all.off)}</b>`));
  assert.ok(D.off.every(v => v === 0 || v === -1 || v >= D.least), 'a count under the limit is not in the file');
  D.names.forEach((n, i) => {
    place('leftout1', i);
    const p = /<p class="lk-follow">([^<]+)</.exec(els.lnLeftoutView1.innerHTML)[1];
    assert.ok(p.startsWith(n + ': ') && p.includes(D.off[i] === 0 ? 'all of them drawn' : D.off[i] < 0 ? `Fewer than ${D.least} of them` : `${fmt(D.total[i] - D.off[i])} drawn as points and ${fmt(D.off[i])} never drawn`), p);
  });
  assert.deepStrictEqual(fills(els.lnLeftoutView1.innerHTML).map(f => f === '#D9DCDC'), D.off.map(v => v === 0), 'gray only where nothing is left out');
  press('leftout1', 'gap', 'income');
  assert.deepStrictEqual(fills(els.lnLeftoutView1.innerHTML).map(f => f === '#D9DCDC'), D.none.map(v => v === 0));
  assert.ok(els.lnLeftoutView1.innerHTML.includes(`<b>${fmt(D.all.none)}</b>`));
  assert.strictEqual(done(els.lnLeftoutGoals.innerHTML), 0);
  // the challenge: each goal asks for its own gap
  const both = D.goals.privacy.find(i => D.goals.blank.includes(i)), p = D.goals.privacy.find(i => !D.goals.blank.includes(i));
  choose('leftout1', 'pick', p); press('leftout2', 'gap', 'income');
  assert.strictEqual(done(els.lnLeftoutGoals.innerHTML), 0, 'the goal of the places is not reached on the map of income');
  press('leftout2', 'gap', 'places'); assert.strictEqual(done(els.lnLeftoutGoals.innerHTML), 1);
  if (both != null) { choose('leftout2', 'pick', both); assert.strictEqual(done(els.lnLeftoutGoals.innerHTML), 1, 'nor the other way'); }
  choose('leftout2', 'pick', D.goals.blank[0]); press('leftout2', 'gap', 'income');
  assert.strictEqual(done(els.lnLeftoutGoals.innerHTML), 2);
  tryAll(t, 'leftoutGuess', 4, D.guess.options.indexOf(D.all.withheld), 3);
  tryAll(t, 'leftoutBack', 4, D.back.options.indexOf(D.back.answer), 4);
  assert.strictEqual(D.back.points + D.back.answer, D.total[D.back.i]);
  assert.ok(read('learn.html').includes('href="index.html#l=places,muni"'), 'the map opens with the outlines on: a click on a municipio needs them');
  press('leftoutP1', 'put', '0:privacy'); press('leftoutP1', 'put', '1:suppression'); press('leftoutP1', 'put', '2:suppression'); press('leftoutP1', 'check');
  assert.strictEqual(said(els.lnLeftoutP1.innerHTML)[0], 'Not quite.');
  press('leftoutP1', 'put', '2:license'); press('leftoutP1', 'check'); assert.strictEqual(said(els.lnLeftoutP1.innerHTML)[0], 'Right.');
  tryAll(t, 'leftoutP2', 3, 2, 3);
});

test('Bring your own data, the part the visitor does: the answers are the tool\'s own reader\'s', async () => {
  const D = DO('owndata'), t = doing('en', ['owndata']), { els, press } = t, Study = require(path.join(SITE, 'js', 'core', 'study.js'));
  await tick();
  assert.strictEqual(Object.keys(D.states).length, 8);
  for (const [k, s] of Object.entries(D.states)) {
    const r = Study.points(s.text, 'points.csv');
    assert.deepStrictEqual([s.error, s.rows, s.points, s.outside], r.error ? [r.error, undefined, undefined, undefined] : [undefined, r.rows, r.pts.length, r.outside], k);
    k.split(' ').forEach((v, i) => press('owndata1', ['cols', 'sign', 'order'][i], v));
    const h = els.lnOwndataView1.innerHTML;
    assert.ok(h.includes(`>${s.text}</pre>`), `${k}: the file shown is the file read`);
    assert.ok(h.includes(s.error ? 'The tool cannot read it.' : `reads ${s.rows} rows and counts ${s.points} points`), k);
  }
  assert.strictEqual(done(els.lnOwndataGoals.innerHTML), 0, 'the first file is not the one to repair');
  assert.ok(els.lnOwndataView2.innerHTML.includes('The tool cannot read it.'), 'the second figure has a file of its own, and it starts broken');
  press('owndata2', 'sign', 'minus'); press('owndata2', 'order', 'right');
  assert.strictEqual(done(els.lnOwndataGoals.innerHTML), 0, 'without its column names nothing is read');
  press('owndata2', 'order', 'swapped'); press('owndata2', 'cols', 'named');
  assert.strictEqual(done(els.lnOwndataGoals.innerHTML), 1, 'read, and still in the wrong place');
  press('owndata2', 'order', 'right');
  assert.strictEqual(done(els.lnOwndataGoals.innerHTML), 2);
  tryAll(t, 'owndataGuess', 3, 1, 3);
  tryAll(t, 'owndataBack', 4, D.back.options.indexOf(D.limits.max_points), 3);
  assert.deepStrictEqual(D.practice.files.answer, { comma: 'yes', address: 'no', points: 'yes', area: 'no' });
  ['yes', 'no', 'yes', 'yes'].forEach((v, i) => press('owndataP1', 'put', `${i}:${v}`)); press('owndataP1', 'check');
  assert.ok(els.lnOwndataP1.innerHTML.includes('3 of 4 are in the right group'));
  press('owndataP1', 'put', '3:no'); press('owndataP1', 'check'); assert.strictEqual(said(els.lnOwndataP1.innerHTML)[0], 'Right.');
  assert.ok(D.practice.few.n > 0 && D.practice.few.n < D.limits.min_shown);
  tryAll(t, 'owndataP2', 3, 1, 3);
});

test('From the observatory to QGIS, the part the visitor does: the parts of a code, and the steps in order', async () => {
  const D = DO('qgis'), t = doing('en', ['qgis']), { els, press, choose } = t, B = JSON.parse(read('data/barrios.geojson')).features.map(f => f.properties);
  await tick();
  assert.ok(!els.lnQgisCtl1.innerHTML.includes('value="-1"'), 'the figure always shows one code: its menu has no empty choice');
  D.names.forEach((n, i) => {
    choose('qgis1', 'pick', i);
    const [barrio, id, k] = D.barrios[i];
    for (const d of D.digits) {
      press('qgis1', 'digits', d);
      const h = els.lnQgisView1.innerHTML, like = B.filter(b => b.geoid.startsWith(id.slice(0, d)));
      assert.ok(h.includes(`<b>${id.slice(0, d)}</b> is `), n);
      assert.strictEqual(count(h, /ln-off/g), D.digits.filter(x => x > d).length, 'the digits not read are faded');
      assert.strictEqual(like.length, d === 2 ? D.all : d === 5 ? k : 1, `${n}: what starts with ${d} digits`);
      if (d === 5) assert.ok(like.every(b => b.municipality === n) && h.includes(k === 1 ? 'its only barrio' : `its ${k} barrios`));
      if (d === 10) assert.ok(h.includes(`is ${barrio}, in ${n}. No other barrio has it.`));
    }
  });
  const s = D.steps, order = s.start.slice();
  press('qgisOrder', 'check');
  assert.ok(els.lnQgisGoal.innerHTML.includes('0 of 5 are in the right place'), 'no step starts in its place');
  for (let k = 0; k < s.answer.length; k++) for (let i = order.indexOf(s.answer[k]); i > k; i--) { press('qgisOrder', 'up', i); [order[i - 1], order[i]] = [order[i], order[i - 1]]; }
  press('qgisOrder', 'check');
  assert.strictEqual(said(els.lnQgisGoal.innerHTML)[0], 'Right.');
  assert.ok(els.lnQgisGoal.innerHTML.includes('NAD83 / Puerto Rico &amp; Virgin Is. (EPSG:32161)'));
  assert.ok(s.answer.indexOf('project') < s.answer.indexOf('area'), 'reproject before measuring');
  tryAll(t, 'qgisGuess', 3, 0, 3);
  tryAll(t, 'qgisBack', 4, D.back.options.indexOf(B.find(b => b.barrio === D.back.barrio && b.municipality === D.back.municipality).assets), 2);
  tryAll(t, 'qgisP1', 3, 0, 2);
  tryAll(t, 'qgisP2', 3, 0, 2);
});

test('Steps that give a result, the part the visitor does: a change reaches the steps after it, and the numbers are the Workflows page\'s', async () => {
  const D = DO('workflow'), t = doing('en', ['workflow']), { els, press } = t, tags = (n) => [...els['lnWorkflowView' + n].innerHTML.matchAll(/<span class="lk-tag">([^<]+)</g)].map(m => m[1]);
  await tick();
  assert.deepStrictEqual(tags(1), [], 'nothing is marked before a change');
  const others = D.sizes.filter(s => s !== D.start.size);
  for (const s of [...others, D.start.size]) {
    press('workflow1', 'size', String(s));
    assert.deepStrictEqual(tags(1), ['As before', ...Array(4).fill('Worked out again')], 'the second step and every one after it');
    const x = D.states[s + ' ' + D.start.area], h = els.lnWorkflowView1.innerHTML;
    for (const w of [`${x.kept} of ${x.all} schools kept.`, `${x.inside} of ${x.kept} schools lie inside.`, `A table with ${x.municipios} rows`]) assert.ok(h.includes(w), w);
    for (const [n, all, inside] of x.top) assert.ok(h.includes(`<th scope="row">${n}</th><td>${all}</td><td>${inside}</td>`), n);
  }
  press('workflow1', 'area', D.areas[1]);
  assert.deepStrictEqual(tags(1), ['As before', 'As before', ...Array(3).fill('Worked out again')]);
  press('workflow1', 'size', '400');
  assert.strictEqual(done(els.lnWorkflowGoals.innerHTML), 0, 'the figure does not finish the challenge');
  press('workflow2', 'area', D.areas[1]); assert.strictEqual(done(els.lnWorkflowGoals.innerHTML), 0, 'more schools inside, but the whole list is still there');
  press('workflow2', 'size', String(D.sizes[0])); assert.strictEqual(done(els.lnWorkflowGoals.innerHTML), 0, 'a longer list');
  press('workflow2', 'size', '400'); assert.strictEqual(done(els.lnWorkflowGoals.innerHTML), 1);
  press('workflow2', 'area', D.areas[1]); assert.strictEqual(done(els.lnWorkflowGoals.innerHTML), 1, 'the same choice again changes nothing');
  press('workflow2', 'area', D.areas[0]); assert.strictEqual(done(els.lnWorkflowGoals.innerHTML), 1, 'fewer inside is not the goal');
  press('workflow2', 'area', D.areas[1]); assert.strictEqual(done(els.lnWorkflowGoals.innerHTML), 2);
  tryAll(t, 'workflowGuess', 3, 1, 3);
  tryAll(t, 'workflowBack', 4, D.back.options.indexOf(D.back.answer), 3);
  const o = D.practice.order.start.slice(), a = D.practice.order.answer;
  press('workflowP1', 'check'); assert.ok(els.lnWorkflowP1.innerHTML.includes('0 of 4 are in the right place'), 'no step starts in its place');
  for (let k = 0; k < a.length; k++) for (let i = o.indexOf(a[k]); i > k; i--) { press('workflowP1', 'up', i); [o[i - 1], o[i]] = [o[i], o[i - 1]]; }
  press('workflowP1', 'check'); assert.strictEqual(said(els.lnWorkflowP1.innerHTML)[0], 'Right.');
  ['yes', 'no', 'yes', 'no'].forEach((v, i) => press('workflowP2', 'put', `${i}:${v}`)); press('workflowP2', 'check');
  assert.strictEqual(said(els.lnWorkflowP2.innerHTML)[0], 'Right.');
});

test('the Workflows page has a button that opens its lesson, and the lesson opens the examples the page has', () => {
  const wf = read('workflows.html'), js = read('js/ws_flows.js'), sec = /<section class="block lesson" id="lesson-workflow"[\s\S]*?<\/section>/.exec(read('learn.html'))[0];
  assert.match(wf, /<a class="btn" href="learn\.html#lesson-workflow">.*Learn how to use Workflows<\/a>/);
  const links = [...sec.matchAll(/workflows\.html#example=([a-z]+)"/g)].map(m => m[1]);
  assert.deepStrictEqual(links, ['bridges', 'schools']);
  for (const id of links) assert.ok(js.includes(`{ id: '${id}', file: `), `the page has the example ${id}`);
  // the step names and column names are the page's, in both languages; so are the buttons the lesson tells the visitor to press
  const own = read('js/learn_do_workflow.js'), es = (s) => JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', s + '.json'), 'utf8')), P = es('workspace_pages'), L = es('learn_do_workflow'), T = es('learn');
  for (const k of ['Source: a set of places', 'Keep the rows where', 'Mark the ones that lie inside', 'Summarize by municipio', 'Output: a table to download', 'Places', 'Inside']) {
    assert.ok(js.includes(`T('${k}')`) && own.includes(`T('${k}')`), k);
    assert.strictEqual(L[k], P[k], k);
  }
  const pressed = Object.entries(T).filter(([k]) => /^(Open an example, or|Choose from the menus|Press <b>Run|Download the table)/.test(k));
  assert.strictEqual(pressed.length, 4);
  for (const [k, v] of pressed) { const b = /<b>([^<]+)<\/b>/, en = b.exec(k)[1]; assert.strictEqual(b.exec(v)[1], (P[en] || P[en + ':']).replace(/:$/, ''), `the button's own Spanish: ${en}`); }
  // what the second practice question says the page can do: it has those places and areas, and no step that measures a distance
  const files = JSON.parse(read('data/registry.json')).files;
  for (const f of ['libraries.geojson', 'historic_places.geojson', 'public_schools.geojson']) assert.ok(files.some(x => x.file === f && /\bpoints\b/i.test(x.title)), `${f} is a set of places of the page`);
  assert.ok(files.some(x => x.file === 'protected.geojson') && js.includes("['protected', "));
  assert.deepStrictEqual([.../const OPS = \(\) => \(\{(.*)\}\)/.exec(js)[1].matchAll(/(\w+): T\(/g)].map(m => m[1]), ['source', 'filter', 'within', 'group', 'output'], 'a new kind of step: read the lesson again');
});

// every sentence of these lessons has its Spanish, with the same values, in usted and with no number typed into it, and nothing is left over
function inUsted(lessons) {
  for (const l of lessons) {
    const es = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', `learn_do_${l}.json`), 'utf8'));
    const js = read(`js/learn_do_${l}.js`), keys = [...js.matchAll(/\bTh?\('((?:[^'\\]|\\.)+)'/g)].map(m => m[1].replace(/\\'/g, '\''));
    assert.ok(keys.length >= 30, `${l}: ${keys.length} sentences`);
    for (const k of keys) {
      assert.strictEqual(typeof es[k], 'string', `${l}: no Spanish for: ${k}`);
      assert.deepStrictEqual((es[k].match(/\{\w+\}/g) || []).sort(), (k.match(/\{\w+\}/g) || []).sort(), `${l}: the values of: ${k}`);
      assert.ok(!/"/.test(es[k]), `«…», not straight quotes: ${es[k]}`);
      assert.ok(!/\b(tú|tu|tus|te|ti|contigo)\b/i.test(es[k]), `usted, not tú: ${es[k]}`);
      assert.ok(!/\d/.test(k.replace(/\{\w+\}|\b3D\b/g, '')), `${l}: a number typed into a sentence: ${k}`);
    }
    assert.deepStrictEqual(Object.keys(es).filter(k => k !== '_about' && !keys.includes(k)), [], `${l}: Spanish for a sentence the lesson no longer says`);
    assert.ok(!/\bTn\(/.test(js), `${l}: every sentence is a T() or Th() key`);
  }
}

test('the five lessons of Judge a map and Take it further in Spanish: every sentence has its Spanish, in usted, and no value is left unfilled', async () => {
  const t = doing('es', LAST), { els, press, choose } = t;
  await tick();
  inUsted(LAST);
  const A = DO('areasize'), C = DO('cause'), O = DO('leftout');
  press('areasize2', 'size', 'barrio'); choose('areasize2', 'pick', A.goals.hides[0]); choose('areasize2', 'pick', A.goals.even[0]);
  choose('cause2', 'pick', C.goals.stronger[0]); choose('cause2', 'pick', C.goals.weaker[0]);
  choose('leftout2', 'pick', O.goals.privacy[0]); press('leftout2', 'gap', 'income'); choose('leftout2', 'pick', O.goals.blank[0]);
  press('owndata2', 'cols', 'named'); press('owndata2', 'order', 'right'); press('owndata2', 'sign', 'minus');
  press('workflow2', 'size', '400'); press('workflow2', 'area', 'flood:all'); press('workflowP1', 'check'); press('workflowP2', 'check');
  for (const l of LAST) for (const q of ['Guess', 'Back', 'P2']) for (let i = 0; i < 3; i++) if (els[`ln${cap(l)}${q}`].innerHTML.includes('data-act="pick"')) press(l + q, 'pick', i);
  press('qgisOrder', 'check');
  for (const id of Object.keys(els)) {
    const h = els[id].innerHTML, text = h.replace(/<pre[\s\S]*?<\/pre>/g, '').replace(/<option[^>]*>[^<]*<\/option>/g, '').replace(/<[^>]+>/g, ' ');
    assert.ok(!/undefined|NaN|\{\w+\}/.test(h), `${id}: a value left unfilled`);
    assert.ok(!/&amp;(amp|lt|gt|quot);/.test(h), `${id}: a value escaped twice`);
    for (const en of ['Done.', 'Right.', 'Not quite.', ' the ', 'Choose', 'ourism places', ' and ', 'Poverty', 'Without', 'barrios are'])
      assert.ok(!text.includes(en), `${id} still says "${en}": ${text.slice(0, 200)}`);
  }
  for (const l of LAST.filter(x => x !== 'qgis')) assert.strictEqual(done(els[`ln${cap(l)}Goals`].innerHTML), 2, `${l}: the goals reached are said in Spanish too`);
});

// ---- the six lessons added in step 6 of decision 137 ----
test('Two datasets on one map, the part the visitor does: nine boxes, and the same municipios as points', async () => {
  const D = DO('pair'), t = doing('en', ['pair']), { els, press, choose, place, type, fmt } = t, W = ['low', 'middle', 'high'];
  await tick();
  assert.deepStrictEqual(fills(els.lnPairView1.innerHTML), D.box.map(b => D.grid[b]), 'each municipio has the color of its box');
  assert.strictEqual(count(els.lnPairView1.innerHTML, />\?<\/button>/g), 9, 'the counts are not given before a box is opened');
  for (let k = 0; k < 9; k++) {
    press('pair1', 'box', k);
    const h = els.lnPairView1.innerHTML, inside = D.names.filter((_, i) => D.box[i] === k);
    assert.ok(h.includes(`<b>Rent: ${W[k % 3]}. Empty homes: ${W[Math.floor(k / 3)]}.</b> Municipios in this box (${D.n[k]}): ${inside[0]}`), k);
    assert.strictEqual(inside.length, D.n[k]);
    assert.strictEqual(fills(h).filter(f => f !== '#EEF0F0').length, D.n[k], 'the map keeps the municipios of the box and no other');
  }
  assert.strictEqual(done(els.lnPairGoals.innerHTML), 0, 'the challenge counts its own controls only');
  press('pair1', 'box', 8);
  assert.strictEqual(fills(els.lnPairView1.innerHTML).filter(f => f === '#EEF0F0').length, 0, 'pressed again, the box closes');
  press('pair1', 'view', 'dots');
  assert.strictEqual(count(els.lnPairView1.innerHTML, /<circle data-i/g), 78);
  // the limits drawn on the points are those of the boxes
  D.box.forEach((b, i) => assert.strictEqual(b, D.lim.b.filter(x => D.b[i] > x).length * 3 + D.lim.a.filter(x => D.a[i] > x).length, D.names[i]));
  choose('pair2', 'pick', D.box.indexOf(0)); press('pair2', 'box', (D.goals.full + 1) % 9);
  assert.strictEqual(done(els.lnPairGoals.innerHTML), 0);
  press('pair2', 'box', D.goals.full); assert.strictEqual(done(els.lnPairGoals.innerHTML), 1);
  place('pair2', D.box.indexOf(D.goals.both)); assert.strictEqual(done(els.lnPairGoals.innerHTML), 2);
  assert.strictEqual(D.n[D.goals.full], Math.max(...D.n));
  type('pairGuess', String(D.guess.answer)); assert.ok(els.lnPairGuess.innerHTML.includes('<b>Right.</b>'));
  type('pairGuess', String(D.guess.answer * 2)); assert.ok(els.lnPairGuess.innerHTML.includes('<b>Too high.</b>'));
  tryAll(t, 'pairBack', D.back.options.length, D.back.options.indexOf(D.n[8]), 2);
  tryAll(t, 'pairP1', 3, 1, 3);
  tryAll(t, 'pairP2', 3, 0, 3);
});

test('The 3D view, the part the visitor does: the same ground at any exaggeration, and the heat of its surface', async () => {
  const D = DO('relief'), t = doing('en', ['relief']), { els, press, slide, fmt } = t;
  await tick();
  const peak = () => { const ys = [...els.lnReliefView1.innerHTML.matchAll(/L[\d.]+ ([\d.]+)/g)].map(m => +m[1]); return 78 - Math.min(...ys); };
  slide('relief1', 'ex', D.exag.min); const one = peak();
  assert.ok(Math.abs(one / 620 - D.z[D.top] / 1000 / D.km) < .001, 'at one time, up and across have one scale');
  slide('relief1', 'ex', D.exag.max); assert.ok(Math.abs(peak() / one - D.exag.max) < .02);
  const text = () => /<p class="lk-now">([^<]+)</.exec(els.lnReliefView1.innerHTML)[1];
  const before = text(); slide('relief1', 'ex', D.exag.open); assert.strictEqual(text(), before, 'the exaggeration changes no number');
  D.z.forEach((z, i) => {
    slide('relief1', 'at', i);
    assert.ok(text().includes(`the ground is ${fmt(z)} m high`) && text().includes(D.t[i] == null ? 'no heat value here' : `at ${fmt(D.t[i], 1)} °C`), i);
  });
  assert.strictEqual(done(els.lnReliefGoals.innerHTML), 0);
  press('relief1', 'color', 'heat');
  assert.ok(new Set(els.lnReliefView1.innerHTML.match(/<path d="[^"]+" fill="#\w+"/g).map(x => x.slice(-8))).size > 2, 'colored by heat');
  assert.ok(els.lnReliefView1.innerHTML.includes('21.4 °C to 45.4 °C') || els.lnReliefView1.innerHTML.includes(`${fmt(D.lo, 1)} °C to ${fmt(D.hi, 1)} °C`));
  slide('relief2', 'at', D.top); assert.strictEqual(done(els.lnReliefGoals.innerHTML), 1);
  slide('relief2', 'at', D.goals.hot[0]); assert.strictEqual(done(els.lnReliefGoals.innerHTML), 2);
  D.goals.hot.forEach(i => assert.ok(D.t[i] - D.cool >= D.goals.hotter));
  assert.ok(read('3d.html').includes(`id="exag" min="${D.exag.min}" max="${D.exag.max}" step="${D.exag.step}" value="${D.back.answer}"`), 'the answer is the 3D view\'s own');
  tryAll(t, 'reliefGuess', 3, 0, 2);
  tryAll(t, 'reliefBack', 3, 1, 3);
  tryAll(t, 'reliefP1', 3, 1, 3);
  ['ground', 'number', 'ground'].forEach((g, i) => press('reliefP2', 'put', `${i}:${g}`)); press('reliefP2', 'check');
  assert.ok(els.lnReliefP2.innerHTML.includes('2 of 3 are in the right group'));
  press('reliefP2', 'put', '2:color'); press('reliefP2', 'check'); assert.strictEqual(said(els.lnReliefP2.innerHTML)[0], 'Right.');
});

test('Side by side, the part the visitor does: every choice of conditions, counted as the map\'s own side by side counts them', async () => {
  const D = DO('conditions'), t = doing('en', ['conditions']), { els, press, choose, place } = t, C = ['', 'hi', 'lo', 'gt', 'lt'];
  await tick();
  assert.strictEqual(count(els.lnConditionsView1.innerHTML, /<figure /g), 3, 'one map for each dataset');
  place('conditions1', D.practice.dark.i);
  assert.strictEqual(count(els.lnConditionsView1.innerHTML, /pointer-events="none"><path/g), 3, 'the municipio is marked in every map');
  // the map's own rule: above the limit of the top third, up to the limit of the lowest, and above or below the island's value
  const ok = (d, c, i) => { const v = D.vals[d][i]; return c === 'hi' ? v > D.lim[d][1] : c === 'lo' ? v <= D.lim[d][0] : c === 'gt' ? v > D.pr[d] : v < D.pr[d]; };
  let few = false, none = false;
  for (const a of C) for (const b of C) for (const c of C) {
    const cs = [a, b, c]; cs.forEach((x, d) => press('conditions2', 'c' + d, x));
    const n = D.names.filter((_, i) => cs.some(Boolean) && cs.every((x, d) => !x || ok(d, x, i))).length, h = els.lnConditionsView2.innerHTML;
    assert.strictEqual(fills(h).filter(f => f === '#3B4994').length, n, cs.join(' '));
    if (cs.some(Boolean)) assert.ok(h.includes(n ? `<b>${n} of 78</b>` : '<b>No municipio</b>'), cs.join(' '));
    if (cs.every(Boolean)) { few = few || (n > 0 && n <= D.few); none = none || n === 0; }
  }
  assert.ok(few && none);
  const u = doing('en', ['conditions']); await tick();
  const set = (cs) => cs.forEach((x, d) => u.press('conditions2', 'c' + d, x));
  set(['hi', 'hi', 'hi']); assert.strictEqual(done(u.els.lnConditionsGoals.innerHTML), 0, `${D.guess.answer} are not a few`);
  u.place('conditions2', 3); assert.ok(!u.els.lnConditionsView2.innerHTML.includes('pointer-events="none"><path'), 'the result\'s map chooses nothing');
  tryAll(t, 'conditionsGuess', 4, D.guess.options.indexOf(D.guess.answer), 4);
  tryAll(t, 'conditionsBack', D.back.options.length, D.back.options.indexOf(D.back.answer), 3);
  tryAll(t, 'conditionsP1', 2, 1, 2);
  tryAll(t, 'conditionsP2', 2, 1, 2);
  choose('conditions1', 'pick', -1);
});

test('Regions and districts, the part the visitor does: the region\'s own value, and who changes side', async () => {
  const D = DO('regions'), t = doing('en', ['regions']), { els, press, choose, place, type, fmt } = t, pc = (v) => `${fmt(v, 1)}%`;
  await tick();
  D.regs.forEach((g, k) => {
    choose('regions1', 'r', k);
    for (const [by, v] of [['region', g.v], ['pr', D.pr]]) {
      press('regions1', 'by', by);
      const f = fills(els.lnRegionsView1.innerHTML);
      assert.deepStrictEqual(f, D.names.map((_, i) => (!g.ids.includes(i) ? '#EEF0F0' : D.rate[i] > v ? D.ramp[1] : D.ramp[0])), `${g.name.en}, ${by}`);
      assert.ok(els.lnRegionsView1.innerHTML.includes(`<b>${g.name.en}: ${pc(g.v)}</b>`) && els.lnRegionsView1.innerHTML.includes(`${f.filter(x => x === D.ramp[1]).length} of ${g.ids.length} municipios.`));
    }
  });
  assert.strictEqual(done(els.lnRegionsGoals.innerHTML), 0);
  const [k, i] = D.goals.low[0], [m, j] = D.goals.high[0];
  choose('regions1', 'r', k); place('regions2', D.regs[k].ids.find(x => !D.goals.low.concat(D.goals.high).some(([a, b]) => a === k && b === x)));
  assert.strictEqual(done(els.lnRegionsGoals.innerHTML), 0);
  place('regions2', i); assert.strictEqual(done(els.lnRegionsGoals.innerHTML), 1);
  choose('regions2', 'r', m); choose('regions2', 'pick', j); assert.strictEqual(done(els.lnRegionsGoals.innerHTML), 2);
  assert.ok(D.rate[i] < D.pr && D.rate[i] > D.regs[k].v && D.rate[j] > D.pr && D.rate[j] < D.regs[m].v);
  tryAll(t, 'regionsGuess', 2, 1, 2);
  tryAll(t, 'regionsBack', 3, D.back.options.findIndex(o => o.name.en === D.back.answer), 3);
  type('regionsP1', String(D.practice.pool.plain)); assert.ok(els.lnRegionsP1.innerHTML.includes('<b>Too high.</b>'), 'the plain average of the two rates is not close enough');
  type('regionsP1', String(D.practice.pool.answer)); assert.ok(els.lnRegionsP1.innerHTML.includes('<b>Right.</b>'));
  ['whole', 'split', 'split'].forEach((g, x) => press('regionsP2', 'put', `${x}:${g}`)); press('regionsP2', 'check');
  assert.strictEqual(said(els.lnRegionsP2.innerHTML)[0], 'Right.');
});

test('Change over time, the part the visitor does: each year, its average of five, and the years two windows share', async () => {
  const D = DO('years'), t = doing('en', ['years']), { els, slide, choose, type, fmt } = t, W = D.window, last = D.years.length - 1;
  await tick();
  const mean = (p, k) => { let s = 0; for (let i = k - W + 1; i <= k; i++) s += D.jobs[p][i]; return s / W; };
  for (const p of [D.pr, 0, 30]) {
    choose('years1', 'p', p);
    for (let k = W - 1; k <= last; k++) {
      slide('years1', 'a', k); const h = els.lnYearsView1.innerHTML;
      assert.ok(h.includes(`<b>${D.years[k]}:</b> ${fmt(D.jobs[p][k])} jobs`) && h.includes(`The average of ${D.years[k] - W + 1}-${D.years[k]} is ${fmt(Math.round(mean(p, k)))}`), `${D.names[p]} ${D.years[k]}`);
    }
  }
  for (let a = W - 1; a <= last; a++) for (let b = W - 1; b <= last; b++) {
    slide('years1', 'a', a); slide('years1', 'b', b);
    const s = D.years.filter((_, k) => k > a - W && k <= a && k > b - W && k <= b).length, h = els.lnYearsView1.innerHTML;
    assert.ok(h.includes(s === 0 ? 'share no year.' : s === W ? 'The two windows are the same.' : `share ${s} of their ${W} years`), `${a} ${b}`);
  }
  assert.strictEqual(done(els.lnYearsGoals.innerHTML), 0);
  choose('years1', 'p', D.pr); slide('years1', 'b', last); slide('years2', 'a', last - W + 1); assert.strictEqual(done(els.lnYearsGoals.innerHTML), 0, 'one year shared');
  slide('years2', 'a', last - W); assert.strictEqual(done(els.lnYearsGoals.innerHTML), 1);
  const ch = (a, b) => 100 * (a / b - 1);
  D.goals.both.forEach(([p, y]) => { const k = D.years.indexOf(y); assert.ok(ch(D.jobs[p][k], D.jobs[p][k - 1]) < -D.fall + .06 && mean(p, k) > mean(p, k - 1), `${D.names[p]} ${y}`); });
  const [p, y] = D.goals.both[0]; choose('years2', 'p', p); slide('years2', 'a', D.years.indexOf(y)); assert.strictEqual(done(els.lnYearsGoals.innerHTML), 2);
  tryAll(t, 'yearsGuess', 3, D.guess.options.indexOf(D.guess.answer), 3);
  tryAll(t, 'yearsBack', 3, D.back.options.indexOf(D.back.answer), 3);
  tryAll(t, 'yearsP1', 3, D.practice.apart.options.indexOf(D.practice.apart.answer), 2);
  type('yearsP2', String(W)); assert.ok(els.lnYearsP2.innerHTML.includes('<b>Right.</b>'));
  type('yearsP2', String(W - 1)); assert.ok(els.lnYearsP2.innerHTML.includes('<b>Too low.</b>'));
});

test('Where a number comes from, the part the visitor does: what a caption still lacks, and the license that requires a credit', async () => {
  const D = DO('source'), t = doing('en', ['source']), { els, press } = t;
  await tick();
  assert.ok(els.lnSourceView1.innerHTML.includes('a reader cannot know how old the numbers are and who made them.'));
  press('source1', 'part', 'period'); press('source1', 'part', 'source');
  assert.ok(els.lnSourceView1.innerHTML.includes('A reader can find this number again.'));
  assert.strictEqual(done(els.lnSourceGoals.innerHTML), 0, 'the challenge counts its own controls only');
  press('source2', 'part', 'colors'); assert.strictEqual(done(els.lnSourceGoals.innerHTML), 0, 'not the shortest');
  press('source2', 'part', 'colors'); assert.strictEqual(done(els.lnSourceGoals.innerHTML), 1);
  press('source2', 'set', 'roads');
  assert.ok(els.lnSourceView2.innerHTML.includes('a reader cannot know what the source asks of the people who use its data'));
  assert.strictEqual(done(els.lnSourceGoals.innerHTML), 1);
  press('source2', 'part', 'licence'); assert.strictEqual(done(els.lnSourceGoals.innerHTML), 2);
  const S = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'dictionary_src', 'sources.json'), 'utf8'));
  D.sets.forEach(s => assert.ok(Object.values(S).some(x => x.licence === s.licence && x.licence_url === s.url), s.key));
  tryAll(t, 'sourceGuess', 3, 1, 3);
  tryAll(t, 'sourceBack', 3, 0, 3);
  ['old', 'may', 'who'].forEach((g, i) => press('sourceP1', 'put', `${i}:${g}`)); press('sourceP1', 'check'); assert.strictEqual(said(els.lnSourceP1.innerHTML)[0], 'Right.');
  tryAll(t, 'sourceP2', 3, 1, 3);
});

test('the six lessons of step 6 in Spanish: every sentence has its Spanish, in usted, and no value is left unfilled', async () => {
  const t = doing('es', SIX), { els, press, choose, slide } = t;
  await tick();
  inUsted(SIX);
  const P = DO('pair'), L = DO('relief'), G = DO('regions'), Y = DO('years'), terms = DO('source').sets.flatMap(s => [s.licence, s.name]);   // a source's name and its license stay in their own words
  press('pair2', 'box', P.goals.full); choose('pair2', 'pick', P.box.indexOf(8));
  press('relief2', 'color', 'heat'); slide('relief2', 'at', L.top); slide('relief2', 'at', L.goals.hot[0]);
  choose('conditions1', 'pick', 3);
  for (const a of ['hi', 'lo', 'gt', 'lt']) for (const b of ['hi', 'lo', 'gt', 'lt']) for (const c of ['hi', 'lo', 'gt', 'lt']) [a, b, c].forEach((x, d) => press('conditions2', 'c' + d, x));
  for (const [k, i] of [G.goals.low[0], G.goals.high[0]]) { choose('regions2', 'r', k); choose('regions2', 'pick', i); }
  slide('years2', 'b', 4); slide('years2', 'a', 11); choose('years2', 'p', Y.goals.both[0][0]); slide('years2', 'a', Y.years.indexOf(Y.goals.both[0][1]));
  press('source2', 'part', 'period'); press('source2', 'part', 'source'); press('source2', 'set', 'roads'); press('source2', 'part', 'licence');
  for (const l of SIX) for (const q of ['Guess', 'Back', 'P1', 'P2']) for (let i = 0; i < 3; i++) if ((els[`ln${cap(l)}${q}`].innerHTML.match(/data-act="pick"/g) || []).length > i) press(l + q, 'pick', i);
  for (const id of Object.keys(els)) {
    const h = els[id].innerHTML, text = terms.reduce((x, s) => x.split(s).join(''), h).replace(/<option[^>]*>[^<]*<\/option>/g, '').replace(/<[^>]+>/g, ' ');
    assert.ok(!/undefined|NaN|\{\w+\}/.test(h), `${id}: a value left unfilled`);
    assert.ok(!/&amp;(amp|lt|gt|quot);/.test(h), `${id}: a value escaped twice`);
    for (const en of ['Done.', 'Right.', 'Not quite.', ' the ', 'Choose', ' municipios in ', 'Poverty', 'Above', 'share '])
      assert.ok(!text.includes(en), `${id} still says "${en}": ${text.slice(0, 200)}`);
  }
  for (const l of SIX) assert.strictEqual(done(els[`ln${cap(l)}Goals`].innerHTML), 2, `${l}: the goals reached are said in Spanish too`);
});

test('the sentences the six lessons add to the page have their Spanish', () => {
  const html = read('learn.html'), es = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'i18n_src', 'es', 'learn.json'), 'utf8'));
  const bare = (s) => s.replace(/<span class="ms-icon"[^>]*>[^<]*<\/span>/g, '').replace(/\s+/g, ' ').trim();
  let n = 0;
  for (const l of SIX) {
    const sec = new RegExp(`<section class="block lesson" id="lesson-${l}"[\\s\\S]*?</section>`).exec(html)[0];
    for (const m of sec.matchAll(/<(p|li|h2|h3|summary|div)((?: [a-z-]+="[^"]*")*)>((?:(?!<(?:p|li|h2|h3|summary|div)[ >])[\s\S])*?)<\/\1>/g)) {
      const t = bare(m[3]);
      for (const k of /ln-try/.test(m[2]) ? [...t.matchAll(/<a class="btn[^>]*>(.*?)<\/a>/g)].map(x => x[1]) : t ? [t] : []) { n++; assert.ok(es[k], `${l}: no Spanish for: ${k}`); }
    }
  }
  assert.ok(n > 120, `${n} sentences`);
});

// The map tools that no lesson names yet. It reports and does not block: a tool can be added to the map before its lesson (docs/learn.md, "A tool with no lesson").
test('the map tools with no lesson: a list, not a failure', (t) => {
  const tools = Array.from(read('index.html').matchAll(/class="mt-tool" data-mt="([^"]+)"/g), m => m[1]), taught = new Set(LEARN.lessons.flatMap(l => l.tools.map(x => x.mt)));
  const gap = tools.filter(x => !taught.has(x));
  t.diagnostic(gap.length ? `${gap.length} of ${tools.length} map tools have no lesson: ${gap.join(', ')}` : `every one of the ${tools.length} map tools has a lesson`);
  assert.ok(tools.length > 20);
});

test('a lesson the visitor does loads when it is opened: its scripts are not in the page', () => {
  const { asked, els } = page('en');
  const html = read('learn.html'), srcs = asked.map(s => s.src);
  const own = (id) => [`js/learn_do_${id}_data.js`, `js/learn_do_${id}.js`];
  assert.deepStrictEqual(srcs.map(s => s.replace(/\?v=\d+$/, '')), ['js/core/text.js', 'js/learn_kit.js', ...own('shapes'), 'js/core/minimap.js', ...own('attributes'), ...own('relations'),
    'js/core/classify.js', 'js/learn_map.js', ...own('classes'), ...own('rates'), ...own('sure'), ...own('stack'), ...DOING.slice(READ.length).flatMap(own)],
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
  assert.deepStrictEqual(lessons, DOING, 'every lesson of the four parts');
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
  assert.ok(bar.includes('href="#lessons"') && bar.includes('<span class="ln-where">Read a map: lesson 5 of 9</span>'), bar);
  assert.ok(bar.includes('<a class="btn" rel="prev" href="#lesson-classes" title="A4 · Colors and classes">Previous lesson</a>'), bar);
  assert.ok(bar.includes('<a class="btn" rel="next" href="#lesson-sure" title="A6 · How old, how sure">Next lesson</a>'), bar);
  assert.ok(end.includes('<a class="btn" rel="next" href="#lesson-sure">Next: A6 · How old, how sure<span aria-hidden="true"> →</span></a>'), end);
  assert.ok(end.includes('aria-pressed="false">Mark as done</button>') && end.includes('The marks are kept only in this browser. Nothing is sent.'), end);

  // the path crosses from one part to the next, and stops at its two ends
  const step = (id) => { home.go('#lesson-' + id); return [/rel="prev" href="#lesson-(\w+)"/, /rel="next" href="#lesson-(\w+)"/].map(re => (re.exec(home.els.lnBar.innerHTML) || [])[1]); };
  PATH.forEach((l, i) => assert.deepStrictEqual(step(l.id), [(PATH[i - 1] || {}).id, (PATH[i + 1] || {}).id], l.id));
  assert.deepStrictEqual([PATH[0].id, PATH[PATH.length - 1].id], ['shapes', 'workflow']);
  assert.ok(!home.els.lnEnd.innerHTML.includes('rel="next"'), 'the last lesson offers the list, not a next lesson');
  home.go('#lesson-count');
  assert.ok(home.els.lnBar.innerHTML.includes('Ask a question: lesson 1 of 9') && home.els.lnBar.innerHTML.includes('rel="prev" href="#lesson-relief"'));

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
  assert.ok(cards.includes('Read a map<span class="ln-count">1 of 9 done</span></h3>') && count(cards, /class="ln-count"/g) === 1, 'the part says how many');
  assert.ok(p.els.lnStart.innerHTML.includes('href="#lesson-shapes">Continue with A1: Layers and shapes</a>'), 'the path goes on at the first lesson without a mark');
  assert.ok(p.els.lnProgress.innerHTML.startsWith('<p>1 of ' + PATH.length + ' lessons marked as done. The marks are kept only in this browser. Nothing is sent. <button type="button" class="btn" data-ln="clear">Clear my progress</button>'));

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
  assert.ok(back.els.lnProgress.innerHTML.startsWith(`<p>2 of ${PATH.length} lessons marked as done.`), 'only lessons count');
  assert.strictEqual(back.wrote.length, 0, 'reading the marks writes nothing');
  back.go('#lesson-attributes'); back.press({ ln: 'mark' });
  assert.strictEqual(back.held.get('twin.learn'), 'shapes,attributes,classes', 'what was not a lesson is gone at the next write');
  const every = page('en', { kept: PATH.map(l => l.id).join(',') });
  assert.strictEqual(every.els.lnStart.innerHTML, '');
  assert.strictEqual(count(every.els.lnCards.innerHTML, /class="ln-done"/g), LEARN.lessons.length);
  assert.ok(every.els.lnProgress.innerHTML.includes(`${PATH.length} of ${PATH.length} lessons marked as done.`));

  // a browser that keeps nothing: the page works, and a mark lasts while the page is open
  const none = page('en', { store: false, hash: '#lesson-near' });
  assert.deepStrictEqual(none.open(), ['near']);
  none.press({ ln: 'mark' });
  assert.ok(none.els.lnEnd.innerHTML.includes('Marked as done') && count(none.els.lnCards.innerHTML, /class="ln-done"/g) === 1);
  assert.strictEqual(none.wrote.length, 0);

  // the switches of the lessons still work beside the marks
  const r = page('en', { hash: '#lesson-near' });
  r.press({ lk: 'near1', act: 'ring', v: '0' });
  assert.strictEqual(r.wrote.length, 0, 'a lesson\'s own switch stores nothing');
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
