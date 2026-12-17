/* PR Data Observatory: the Learn page (learn.html; docs/learn.md, HANDOFF decisions 106 and 137). It draws the lesson list: the path through the
   four parts, with one card for every built lesson of the Learn registry (js/learn_items.js, written by learn.py). Titles and terms of the
   lessons are { en, es } (data-t="skip"); interface words are T() keys of the learn scope. The lessons' own text is static HTML in learn.html.
   One lesson is open at a time (decision 137, step 2): the address says which, and learn.html?view=all is the whole page as before. A lesson the
   visitor marks as done gets a check mark, kept in this browser only.
   What a lesson draws is not part of the page's first load: every lesson is one the visitor does (decision 137), and its kit, script and values
   are added when it is opened (the end of this file). */
(function () {
  'use strict';
  const L = window.LEARN, cards = document.getElementById('lnCards');
  if (!L || !cards) return;
  const lang = () => (window.I18N && I18N.lang === 'es' ? 'es' : 'en');
  const tx = (o) => (o && (o[lang()] || o.en)) || '';
  const parts = Object.fromEntries(L.parts.map(p => [p.id, p]));
  const byCode = (a, b) => (a < b ? -1 : a > b ? 1 : 0);   // code-point order, as learn.py sorts

  // ---- what the visitor marked as done (decision 137, choice b): the ids of those lessons under one name in this browser, with no date,
  // score or answer. Nothing is sent. Where the browser keeps nothing, the marks last while the page is open. ----
  const KEY = 'twin.learn', $ = (id) => document.getElementById(id);
  const order = L.parts.map(p => p.id);
  const path = L.lessons.slice().sort((a, b) => order.indexOf(a.part) - order.indexOf(b.part) || byCode(a.code, b.code));   // the lessons in the order of the path
  const store = (() => { try { return window.localStorage; } catch (e) { return null; } })();
  let done = new Set(), asking = false;
  try { done = new Set(((store && store.getItem(KEY)) || '').split(',').filter(id => path.some(l => l.id === id))); } catch (e) { /* no marks */ }
  const keep = () => { try { if (done.size) store.setItem(KEY, path.filter(l => done.has(l.id)).map(l => l.id).join(',')); else store.removeItem(KEY); } catch (e) { /* kept while the page is open */ } };
  const named = (l) => ({ code: l.code, title: tx(l.title) });

  // ---- the lesson list: the path through the four parts, one card for each built lesson, a check mark on the ones marked as done ----
  function drawCards() {
    cards.innerHTML = L.parts.map(p => {
      const ls = path.filter(l => l.part === p.id), n = ls.filter(l => done.has(l.id)).length;
      return `<div class="ln-stage"><h3 id="part-${esc(p.id)}"><span class="ln-letter">${esc(p.letter)}</span>${esc(tx(p.name))}` +
        (n ? `<span class="ln-count">${esc(T('{n} of {m} done', { n: fmt(n), m: fmt(ls.length) }))}</span>` : '') + `</h3>` +
        `<p>${esc(tx(p.goal))}</p><ol class="ln-cards">` + ls.map(l => {
          const tools = l.tools.map(tx).filter(Boolean);
          return `<li><a class="ln-card" href="#lesson-${esc(l.id)}">` +
            `<svg viewBox="0 0 272 76" aria-hidden="true" focusable="false"><use href="#lg-${esc(l.id)}"/></svg>` +
            `<span class="ln-code">${esc(l.code)}` + (done.has(l.id) ? `<span class="ln-done"><span aria-hidden="true">✓ </span>${esc(T('Marked as done'))}</span>` : '') + `</span>` +
            `<b>${esc(tx(l.title))}</b>` +
            `<span class="ln-term">${esc(T('GIS term: {term}', { term: tx(l.term) }))}</span>` +
            (tools.length ? `<span class="ln-uses">${esc(T('Map tools: {tools}', { tools: tools.join('; ') }))}</span>` : '') +
            `</a></li>`;
        }).join('') + `</ol></div>`;
    }).join('');
    const more = $('lnMore');
    if (more) more.textContent = L.planned ? Tn(L.planned, '{n} more lesson is planned.', '{n} more lessons are planned.') : '';
    const next = path.find(l => !done.has(l.id));   // where the path goes on
    $('lnStart').innerHTML = !next ? '' : `<a class="btn primary" href="#lesson-${esc(next.id)}">` +
      esc(done.size ? T('Continue with {code}: {title}', named(next)) : T('Start with {code}: {title}', named(next))) + `</a>`;
    $('lnProgress').innerHTML = asking ? `<p>${esc(Tn(done.size, 'Clear the {n} mark?', 'Clear the {n} marks?'))} <button type="button" class="btn" data-ln="yes">${esc(T('Yes, clear them'))}</button> <button type="button" class="btn" data-ln="no">${esc(T('No, keep them'))}</button></p>`
      : done.size ? `<p>${esc(T('{n} of {m} lessons marked as done. The marks are kept only in this browser. Nothing is sent.', { n: fmt(done.size), m: fmt(path.length) }))} <button type="button" class="btn" data-ln="clear">${esc(T('Clear my progress'))}</button></p>`
        : `<p>${esc(T('A lesson you mark as done gets a check mark here. The marks are kept only in this browser. Nothing is sent.'))}</p>`;
  }

  // the workshop guide prints alone: the page is marked while the browser prints, so learn.css hides everything else
  const printBtn = document.getElementById('lnPrintGuide');
  if (printBtn && printBtn.addEventListener) printBtn.addEventListener('click', () => {
    document.body.classList.add('ln-print-guide');
    const done = () => { document.body.classList.remove('ln-print-guide'); window.removeEventListener('afterprint', done); };
    window.addEventListener('afterprint', done);
    window.print();
  });

  // ---- one lesson at a time (decision 137, choice c). The address says what is open: #lesson-<id> is that lesson alone, #guide the workshop
  // guide, and the list otherwise. learn.html?view=all is the whole page as before, for reading or printing. The page's own HTML starts as
  // the list (data-view="home" on <main>; learn.css), so nothing jumps when this script runs. ----
  const asked = {};
  const addJs = (src) => asked[src] || (asked[src] = new Promise((ok, fail) => { const s = document.createElement('script'); s.src = src; s.async = false; s.onload = ok; s.onerror = () => { s.remove(); delete asked[src]; fail(new Error(src)); }; document.head.appendChild(s); }));
  const main = $('lnMain'), ALL = /(^|[?&])view=all(&|$)/.test(location.search || '');
  let at = null;   // the lesson that is open
  function drawOpen(view) {
    const i = path.indexOf(at), prev = path[i - 1], next = path[i + 1];
    const link = (l, key, rel) => (l ? `<a class="btn" rel="${rel}" href="#lesson-${esc(l.id)}" title="${esc(l.code + ' · ' + tx(l.title))}">${esc(key)}</a>` : '');
    const back = `<a class="btn" href="#lessons"><span aria-hidden="true">← </span>${esc(T('All lessons'))}</a>`;
    const bar = $('lnBar'), end = $('lnEnd');
    bar.hidden = view !== 'lesson' && view !== 'guide'; end.hidden = view !== 'lesson';
    if (view !== 'lesson') { bar.innerHTML = view === 'guide' ? back : ''; end.innerHTML = ''; return; }
    const part = parts[at.part], ls = path.filter(l => l.part === at.part);
    bar.innerHTML = back + `<span class="ln-where">${esc(T('{part}: lesson {i} of {n}', { part: tx(part.name), i: fmt(ls.indexOf(at) + 1), n: fmt(ls.length) }))}</span>` +
      link(prev, T('Previous lesson'), 'prev') + link(next, T('Next lesson'), 'next');
    const is = done.has(at.id);
    end.innerHTML = `<button type="button" class="btn${is ? '' : ' primary'}" id="lnMark" data-ln="mark" aria-pressed="${is}">` +
      (is ? `<span aria-hidden="true">✓ </span>${esc(T('Marked as done'))}` : esc(T('Mark as done'))) + `</button>` +
      (next ? `<a class="btn${is ? ' primary' : ''}" rel="next" href="#lesson-${esc(next.id)}">${esc(T('Next: {code} · {title}', named(next)))}<span aria-hidden="true"> →</span></a>` : '') + back +
      `<p class="ln-small">${esc(T('The marks are kept only in this browser. Nothing is sent.'))}</p>`;
  }
  function show(moved) {
    const h = (location.hash || '').slice(1), l = path.find(x => 'lesson-' + x.id === h), from = at;
    if (!ALL && !l && h !== 'guide' && !/^(lessons|about|part-[a-z]+)?$/.test(h)) return;   // any other address (the skip link) leaves open what is open
    const view = ALL ? 'all' : l ? 'lesson' : h === 'guide' ? 'guide' : 'home', list = view === 'home' || view === 'all';
    at = view === 'lesson' ? l : null;
    main.dataset.view = view;
    for (const x of path) $('lesson-' + x.id).hidden = !(view === 'all' || x === at);
    for (const id of ['lnHero', 'lessons', 'about']) $(id).hidden = !list;
    $('guide').hidden = view !== 'guide' && view !== 'all';
    drawOpen(view);
    if (!moved || ALL) return;
    // what opened starts at the top of the screen and takes the keyboard; back on the list, the visitor is at the lesson just left
    const card = view === 'home' && from && cards.querySelector && cards.querySelector(`a[href="#lesson-${from.id}"]`);
    const to = card || (at ? $('lesson-' + at.id) : $(h) || main), hd = card || (to.querySelector && to.querySelector('h2')) || to;   // a part of the list is its own heading
    if (to.scrollIntoView) to.scrollIntoView({ block: card ? 'center' : 'start' });
    if (hd && hd.focus) { if (!card) hd.tabIndex = -1; hd.focus({ preventScroll: true }); }
  }
  window.addEventListener('hashchange', () => show(true));
  // the choice between the two ways to read the page
  const q = new URLSearchParams(location.search || '');
  if (ALL) q.delete('view'); else q.set('view', 'all');
  const other = 'learn.html' + (String(q) ? '?' + q : '');   // Th() escapes it
  $('lnBar').setAttribute('aria-label', T('Lesson navigation'));
  $('lnAll').innerHTML = ALL ? Th('<a href="{u}">One lesson at a time</a>', { u: other }) : Th('<a href="{u}">All lessons on one page</a>, for reading or printing.', { u: other });
  if (!ALL) for (const p of L.parts) { const a = $('lnToc-' + p.id); if (a) a.href = '#part-' + p.id; }   // the bar's part names open the list at that part; in the whole page they go to the part's first lesson

  // a mark is set, taken back or cleared
  document.addEventListener('click', (e) => {
    const m = e.target.closest('[data-ln]'), act = m && m.dataset.ln;
    if (act === 'mark' && at) { if (!done.delete(at.id)) done.add(at.id); }
    else if (act === 'yes') done.clear();
    else if (act !== 'clear' && act !== 'no') return;
    asking = act === 'clear';
    keep(); drawCards(); drawOpen(main.dataset.view);
    const f = act === 'mark' ? $('lnMark') : $('lnProgress');   // the pressed button was drawn again: the keyboard stays on it, or on the line that changed
    if (f && f.focus) { if (act !== 'mark') f.tabIndex = -1; f.focus(); }
  });

  drawCards(); show(false);

  // ---- the lessons the visitor does (docs/learn.md, "Lessons you do"; decision 137): the kit, the lesson's own script and its values are not part
  // of the page. They are added when the lesson comes near the screen, or when a link opens it, in this order; each lesson then draws itself. ----
  const KIT = ['js/core/text.js?v=2', 'js/learn_kit.js?v=3'];
  const MINI = 'js/core/minimap.js?v=2', MAP = 'js/learn_map.js?v=1';   // the small map's code, and the outlines of the 78 municipios
  const DO = {   // each lesson: what it needs, then its values, then its script. Each file is named with its own version, so one can change alone
    shapes: ['js/learn_do_shapes_data.js?v=1', 'js/learn_do_shapes.js?v=1'],
    attributes: [MINI, 'js/learn_do_attributes_data.js?v=1', 'js/learn_do_attributes.js?v=1'],
    relations: ['js/learn_do_relations_data.js?v=1', 'js/learn_do_relations.js?v=1'],
    classes: ['js/core/classify.js?v=2', MINI, MAP, 'js/learn_do_classes_data.js?v=1', 'js/learn_do_classes.js?v=1'],
    rates: [MINI, MAP, 'js/learn_do_rates_data.js?v=1', 'js/learn_do_rates.js?v=1'],
    sure: ['js/learn_do_sure_data.js?v=2', 'js/learn_do_sure.js?v=2'],
    stack: [MINI, MAP, 'js/learn_do_stack_data.js?v=1', 'js/learn_do_stack.js?v=1'],
    pair: [MINI, MAP, 'js/learn_do_pair_data.js?v=1', 'js/learn_do_pair.js?v=1'],
    relief: ['js/learn_do_relief_data.js?v=1', 'js/learn_do_relief.js?v=1'],
    count: ['js/learn_do_count_data.js?v=1', 'js/learn_do_count.js?v=1'],
    overlay: ['js/learn_do_overlay_data.js?v=1', 'js/learn_do_overlay.js?v=1'],
    near: ['js/learn_do_near_data.js?v=1', 'js/learn_do_near.js?v=1'],
    network: ['js/learn_do_network_data.js?v=1', 'js/learn_do_network.js?v=1'],
    between: [MINI, MAP, 'js/learn_do_between_data.js?v=1', 'js/learn_do_between.js?v=1'],
    concentrate: ['js/learn_do_concentrate_data.js?v=1', 'js/learn_do_concentrate.js?v=1'],
    conditions: [MINI, MAP, 'js/learn_do_conditions_data.js?v=1', 'js/learn_do_conditions.js?v=1'],
    regions: [MINI, MAP, 'js/learn_do_regions_data.js?v=1', 'js/learn_do_regions.js?v=1'],
    years: ['js/learn_do_years_data.js?v=1', 'js/learn_do_years.js?v=1'],
    areasize: ['js/learn_do_areasize_data.js?v=1', 'js/learn_do_areasize.js?v=1'],
    cause: ['js/learn_do_cause_data.js?v=1', 'js/learn_do_cause.js?v=1'],
    leftout: [MINI, MAP, 'js/learn_do_leftout_data.js?v=1', 'js/learn_do_leftout.js?v=1'],
    source: ['js/learn_do_source_data.js?v=1', 'js/learn_do_source.js?v=1'],
    owndata: ['js/learn_do_owndata_data.js?v=1', 'js/learn_do_owndata.js?v=1'],
    qgis: ['js/learn_do_qgis_data.js?v=1', 'js/learn_do_qgis.js?v=1'],
    workflow: ['js/learn_do_workflow_data.js?v=1', 'js/learn_do_workflow.js?v=1'],
  };
  const open = (id) => Promise.all(KIT.concat(DO[id]).map(addJs)).catch((e) => console.error(e));   // a lesson that cannot load keeps its text, its map links and its questions
  for (const l of L.lessons) {
    const sec = l.do && DO[l.id] && document.getElementById('lesson-' + l.id);
    if (!sec) continue;
    if (typeof IntersectionObserver === 'function') { const io = new IntersectionObserver((es) => { if (es.some(e => e.isIntersecting)) { io.disconnect(); open(l.id); } }, { rootMargin: '600px' }); io.observe(sec); }
    else open(l.id);
    const to = () => { if (location.hash === '#lesson-' + l.id) open(l.id); };
    window.addEventListener('hashchange', to); to();
  }
})();
