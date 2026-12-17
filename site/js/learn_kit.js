/* PR Data Observatory: the kit of the Learn page's lessons that the visitor does (learn.html; docs/learn.md, "Lessons you do"; HANDOFF decision 137).
   Six kinds of interaction, the same in every lesson:
     LearnKit.choose(el, spec)     choose one answer: every option has its reason, right or wrong
     LearnKit.estimate(el, spec)   type a number: the lesson says whether it is low, high or close enough
     LearnKit.order(el, spec)      put things in order, with an "Up" and a "Down" button for each
     LearnKit.group(el, spec)      put each thing in a group, with a button for each group
     LearnKit.chips, stepper, slider   the controls of a figure (a switch, a stepper, a slider), as HTML
     LearnKit.picker, map              pick a place: a menu of the places and the small map of the municipios, as HTML
     LearnKit.goals, practice, show    the list of a challenge's goals; the place of the two practice questions; the parts a lesson drew, into sight
   LearnKit.on(id, fn) hears the controls of a figure: fn(what, value, the control). LearnKit.say(text) reads a result to a screen reader.
   LearnKit.list(names) joins names as a sentence does.

   It loads with a lesson when the lesson is opened (js/learn_page.js), never with the page. A right answer is never typed here or in a lesson's
   script: learn.py computes each from the published data (js/learn_do_<lesson>_data.js). Every control is a button, a native slider or a native
   menu, so each works with a keyboard and on a phone; nothing needs dragging and nothing has a time limit. Nothing is stored and nothing is sent.
   A question prints with its answer and the reason (css/learn.css). Interface words are T() keys of the learn_kit scope (module 'kit'). */
(function () {
  'use strict';
  const doc = document, heard = {};
  const on = (id, fn) => { heard[id] = fn; };
  const at = (e, sel) => (e.target && e.target.closest ? e.target.closest(sel) : null);
  const tell = (c, what, value, how) => { const fn = c && heard[c.dataset.lk]; if (fn) fn(what === undefined ? c.dataset.act : what, value === undefined ? c.dataset.v : value, c, how); return !!fn; };

  // one listener of each kind for every lesson: a control names its widget (data-lk), what it does (data-act) and its value (data-v)
  doc.addEventListener('click', (e) => {
    const b = at(e, 'button[data-lk]');
    if (b) { if (b.getAttribute && b.getAttribute('aria-disabled') === 'true') return; tell(b); return; }
    const p = at(e, '[data-i]'), m = p && at(e, '[data-lk-map]');   // a place of the small map
    if (m && heard[m.dataset.lkMap]) heard[m.dataset.lkMap]('pick', p.dataset.i, m);
  });
  doc.addEventListener('input', (e) => { const c = at(e, 'input[type="range"][data-lk]'); if (c) tell(c, undefined, c.value, 'input'); });   // a slider, as it moves
  doc.addEventListener('change', (e) => { const c = at(e, 'select[data-lk]'); if (c) tell(c, undefined, c.value); });
  doc.addEventListener('submit', (e) => {   // a typed number: the Check button, or Enter
    const f = at(e, 'form[data-lk]'); if (!f) return;
    if (e.preventDefault) e.preventDefault();
    const box = f.querySelector ? f.querySelector('input') : null;
    tell(f, 'check', box ? box.value : '');
  });

  // a result read aloud without moving the focus: one polite live region for the page, so a widget can redraw itself freely
  let live = null;
  const plain = (html) => String(html == null ? '' : html).replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, "'");
  function say(html) {
    if (!live && doc.body && doc.createElement) { live = doc.createElement('div'); live.className = 'lk-live'; live.setAttribute('role', 'status'); live.setAttribute('aria-live', 'polite'); doc.body.appendChild(live); }
    if (live) live.textContent = plain(html);
  }
  /** Names in a sentence, joined as the page's language joins them: "a, b and c". */
  const list = (names) => { try { return new Intl.ListFormat(window.I18N && I18N.lang === 'es' ? 'es' : 'en', { type: 'conjunction' }).format(names); } catch (e) { return names.join(', '); } };
  const focus = (el, sel) => { const f = el.querySelector ? el.querySelector(sel) : null; if (f && f.focus) f.focus(); };
  const answerLine = (label, why) => `<p class="lk-print"><b>${esc(T('Answer: {a}.', { a: label }))}</b> ${why || ''}</p>`;   // on paper only
  const verdict = (ok, why) => `<p class="lk-say ${ok ? 'lk-yes' : 'lk-no'}"><b>${esc(ok ? T('Right.') : T('Not quite.'))}</b> ${why || ''}</p>`;

  /** Choose one. spec: { id, q, options: [{ label, right, why }], done(i, right) }. q and why are HTML written by the lesson; a label is text.
      Any option can be tried, in any order and as often as wanted: each says why it is right or not. */
  function choose(el, spec) {
    let picked = -1; const tried = new Set(), right = spec.options.find(o => o.right);
    const draw = () => {
      const o = spec.options[picked];
      el.innerHTML = `<fieldset class="lk-ask"><legend class="lk-q">${spec.q}</legend><div class="lk-opts">` +
        spec.options.map((x, i) => `<button type="button" class="lk-opt${tried.has(i) ? (x.right ? ' lk-yes' : ' lk-no') : ''}" data-lk="${esc(spec.id)}" data-act="pick" data-v="${i}" aria-pressed="${i === picked}">${esc(x.label)}</button>`).join('') +
        `</div>${o ? verdict(o.right, o.why) : ''}${right ? answerLine(right.label, right.why) : ''}</fieldset>`;
    };
    on(spec.id, (what, v) => {
      picked = +v; tried.add(picked); draw(); focus(el, `[data-v="${picked}"]`);
      const o = spec.options[picked]; say((o.right ? T('Right.') : T('Not quite.')) + ' ' + plain(o.why));
      if (spec.done) spec.done(picked, !!o.right);
    });
    draw();
  }

  /** How a typed number stands against the answer: 'none', 'exact', 'close' (within the share `within` of the answer), 'low' or 'high'. */
  function judge(text, answer, within) {
    const v = String(text == null ? '' : text).trim() === '' ? NaN : Number(text);
    return !isFinite(v) ? 'none' : v === answer ? 'exact' : Math.abs(v - answer) <= Math.abs(answer) * (within || 0) ? 'close' : v < answer ? 'low' : 'high';
  }
  /** Estimate a number. spec: { id, q, answer, within, d, why, done(result) }: a number within the share `within` of the answer counts as close enough;
      d is the decimals the answer is written with (none unless given). The answer can be asked for at any time, so no one is left without it. */
  function estimate(el, spec) {
    let text = '', res = '', shown = false;
    const id = esc(spec.id), a = fmt(spec.answer, spec.d || 0);
    const says = () => (shown ? `<p class="lk-say lk-yes"><b>${esc(T('Answer: {a}.', { a }))}</b> ${spec.why || ''}</p>`
      : res === 'exact' ? verdict(true, spec.why)
        : res === 'close' ? `<p class="lk-say lk-yes"><b>${esc(T('Close enough.'))}</b> ${esc(T('The answer is {a}.', { a }))} ${spec.why || ''}</p>`
          : res === 'low' ? `<p class="lk-say lk-no"><b>${esc(T('Too low.'))}</b> ${esc(T('Try a higher number.'))}</p>`
            : res === 'high' ? `<p class="lk-say lk-no"><b>${esc(T('Too high.'))}</b> ${esc(T('Try a lower number.'))}</p>`
              : res === 'none' ? `<p class="lk-say lk-no">${esc(T('Type a number first.'))}</p>` : '');
    const draw = () => {
      el.innerHTML = `<form class="lk-ask" data-lk="${id}" novalidate><label class="lk-q" for="lk-${id}">${spec.q}</label><div class="lk-opts">` +
        `<input type="number" inputmode="${spec.d ? 'decimal' : 'numeric'}" class="lk-num" id="lk-${id}" value="${esc(text)}" step="${spec.d ? 'any' : '1'}">` +
        `<button type="submit" class="btn primary">${esc(T('Check my answer'))}</button>` +
        `<button type="button" class="btn" data-lk="${id}" data-act="show">${esc(T('Show the answer'))}</button></div>` +
        `${says()}${answerLine(a, spec.why)}</form>`;
    };
    on(spec.id, (what, v) => {
      if (what === 'show') { shown = true; draw(); focus(el, '[data-act="show"]'); }
      else { text = String(v == null ? '' : v); res = judge(text, spec.answer, spec.within); shown = false; draw(); focus(el, '.lk-num'); }
      say(says());
      if (spec.done) spec.done(shown ? 'shown' : res);
    });
    draw();
  }

  /** Put things in order. spec: { id, q, items: [{ key, label }] as they start, answer: [keys in the right order], why, done(ok) }. */
  function order(el, spec) {
    let now = spec.items.map(x => x.key), res = null;
    const label = Object.fromEntries(spec.items.map(x => [x.key, x.label])), id = esc(spec.id);
    const good = () => now.filter((k, i) => k === spec.answer[i]).length;
    const says = () => (res == null ? '' : res === now.length ? verdict(true, spec.why) : `<p class="lk-say lk-no"><b>${esc(T('Not quite.'))}</b> ${esc(T('{n} of {m} are in the right place.', { n: fmt(res), m: fmt(now.length) }))}</p>`);
    const move = (i, name, text, off) => `<button type="button" class="lk-move" data-lk="${id}" data-act="${name}" data-v="${i}" aria-label="${esc(name === 'up' ? T('Move up: {x}', { x: label[now[i]] }) : T('Move down: {x}', { x: label[now[i]] }))}" aria-disabled="${off}">${esc(text)}</button>`;
    const draw = () => {
      el.innerHTML = `<fieldset class="lk-ask"><legend class="lk-q">${spec.q}</legend><ol class="lk-order">` +
        now.map((k, i) => `<li><span>${esc(label[k])}</span>${move(i, 'up', T('Up'), i === 0)}${move(i, 'down', T('Down'), i === now.length - 1)}</li>`).join('') +
        `</ol><div class="lk-opts"><button type="button" class="btn primary" data-lk="${id}" data-act="check">${esc(T('Check my answer'))}</button></div>${says()}` +
        answerLine(spec.answer.map(k => label[k]).join(', '), spec.why) + `</fieldset>`;
    };
    on(spec.id, (what, v) => {
      if (what === 'check') { res = good(); draw(); focus(el, '[data-act="check"]'); say(says()); if (spec.done) spec.done(res === now.length); return; }
      const i = +v, j = what === 'up' ? i - 1 : i + 1; if (j < 0 || j >= now.length) return;
      [now[i], now[j]] = [now[j], now[i]]; res = null; draw();
      focus(el, `[data-act="${j === 0 ? 'down' : j === now.length - 1 ? 'up' : what}"][data-v="${j}"]`);   // the same thing keeps the focus; at an end, its other button
      say(T('{x}: place {i} of {m}', { x: label[now[j]], i: fmt(j + 1), m: fmt(now.length) }));
    });
    draw();
  }

  /** Put each thing in a group. spec: { id, q, items: [{ key, label }], groups: [{ key, label }], answer: { item key: group key }, why, done(ok) }. */
  function group(el, spec) {
    const put = {}, id = esc(spec.id); let res = null;
    const name = Object.fromEntries(spec.groups.map(g => [g.key, g.label]));
    const says = () => (res == null ? '' : res === -1 ? `<p class="lk-say lk-no">${esc(T('Choose a group for each one first.'))}</p>`
      : res === spec.items.length ? verdict(true, spec.why) : `<p class="lk-say lk-no"><b>${esc(T('Not quite.'))}</b> ${esc(T('{n} of {m} are in the right group.', { n: fmt(res), m: fmt(spec.items.length) }))}</p>`);
    const draw = () => {
      el.innerHTML = `<fieldset class="lk-ask"><legend class="lk-q">${spec.q}</legend><ul class="lk-groups">` +
        spec.items.map((x, i) => `<li><span id="lk-${id}-${i}">${esc(x.label)}</span><span class="ln-switch" role="group" aria-labelledby="lk-${id}-${i}">` +
          spec.groups.map(g => `<button type="button" class="ln-chip" data-lk="${id}" data-act="put" data-v="${i}:${esc(g.key)}" aria-pressed="${put[x.key] === g.key}">${esc(g.label)}</button>`).join('') + `</span></li>`).join('') +
        `</ul><div class="lk-opts"><button type="button" class="btn primary" data-lk="${id}" data-act="check">${esc(T('Check my answer'))}</button></div>${says()}` +
        answerLine(spec.items.map(x => x.label + ': ' + name[spec.answer[x.key]]).join('; '), spec.why) + `</fieldset>`;
    };
    on(spec.id, (what, v) => {
      if (what === 'check') {
        res = spec.items.some(x => put[x.key] == null) ? -1 : spec.items.filter(x => put[x.key] === spec.answer[x.key]).length;
        draw(); focus(el, '[data-act="check"]'); say(says()); if (spec.done && res !== -1) spec.done(res === spec.items.length); return;
      }
      const cut = String(v).indexOf(':'), i = +String(v).slice(0, cut);
      put[spec.items[i].key] = String(v).slice(cut + 1); res = null; draw(); focus(el, `[data-act="put"][data-v="${v}"]`);
    });
    draw();
  }

  // ---- the controls of a figure, as HTML: the lesson places them and hears them with on(id, fn) ----
  /** A switch: one of a few choices. options: [{ v, label }]. With a Set as the value, each choice is on or off on its own. */
  const chips = (id, act, options, value, label) => `<span class="ln-switch" role="group" aria-label="${esc(label)}">` +
    options.map(o => `<button type="button" class="ln-chip" data-lk="${esc(id)}" data-act="${esc(act)}" data-v="${esc(o.v)}" aria-pressed="${value && value.has ? value.has(o.v) : o.v === value}">${esc(o.label)}</button>`).join('') + `</span>`;
  /** A stepper: one less, the value, one more. o: { value, min, max, label, less, more }. At an end the button stays in place and says so (aria-disabled). */
  const stepper = (id, act, o) => `<span class="lk-step" role="group" aria-label="${esc(o.label)}">` +
    `<button type="button" class="lk-pm" data-lk="${esc(id)}" data-act="${esc(act)}" data-v="-1" aria-label="${esc(o.less)}" aria-disabled="${o.value <= o.min}">−</button>` +
    `<output class="lk-val">${esc(fmt(o.value))}</output>` +
    `<button type="button" class="lk-pm" data-lk="${esc(id)}" data-act="${esc(act)}" data-v="1" aria-label="${esc(o.more)}" aria-disabled="${o.value >= o.max}">+</button></span>`;
  /** A slider: the browser's own, so the arrow keys move it. o: { min, max, step, value, label, text (what a screen reader says for the value) }. */
  const slider = (id, act, o) => `<input type="range" class="lk-range" data-lk="${esc(id)}" data-act="${esc(act)}" min="${o.min}" max="${o.max}" step="${o.step}" value="${o.value}" aria-label="${esc(o.label)}" aria-valuetext="${esc(o.text)}">`;
  /** Pick a place from a menu, in the order of the alphabet: what a keyboard and a screen reader use in place of the small map. */
  const picker = (id, act, names, value, o) => {
    const by = names.map((n, i) => [n, i]).sort((a, b) => a[0].localeCompare(b[0], window.I18N && I18N.lang === 'es' ? 'es' : 'en'));
    return `<select class="lk-pick" data-lk="${esc(id)}" data-act="${esc(act)}" aria-label="${esc(o.label)}">` + (o.none ? `<option value="-1">${esc(o.none)}</option>` : '') +
      by.map(([n, i]) => `<option value="${i}"${i === value ? ' selected' : ''}>${esc(n)}</option>`).join('') + `</select>`;
  };
  /** The small map of the municipios, drawn by the map's own code (Core.minimap.svg) on the outlines of js/learn_map.js. A click on a place picks it. */
  const map = (id, M, fills, o) => `<figure class="ln-fig lk-map" data-lk-map="${esc(id)}">` +
    Core.minimap.svg(M, fills, { cls: 'mm', id: esc(id), label: o.label, titles: o.titles, strong: new Set(o.picked >= 0 ? [o.picked] : []), thin: true }) + `</figure>`;

  /** The goals of a challenge. list: [{ text, done }]: done is the reason, as HTML, once the figure has shown the goal. all: the line under them once every goal is reached. */
  const goals = (list, all) => `<ol class="lk-goals">` + list.map(g => `<li class="${g.done ? 'lk-done' : ''}">${g.text}${g.done ? ` <span class="lk-say lk-yes"><b>${esc(T('Done.'))}</b> ${g.done}</span>` : ''}</li>`).join('') + `</ol>` +
    (all && list.every(g => g.done) ? `<p class="lk-say lk-yes">${all}</p>` : '');
  /** The two practice questions of lesson `Id` (as in id="ln<Id>Check") take the place of the two written into the page: the two elements to draw them in. */
  const practice = (Id) => {
    const c = doc.getElementById(`ln${Id}Check`);
    if (c.setAttribute) c.setAttribute('data-t', 'skip');   // from here its words are T() keys
    c.innerHTML = `<div id="ln${Id}P1"></div><div id="ln${Id}P2"></div>`;
    return [doc.getElementById(`ln${Id}P1`), doc.getElementById(`ln${Id}P2`)];
  };
  /** The parts of a lesson that its script drew come into sight. */
  const show = (lesson) => { if (doc.querySelectorAll) doc.querySelectorAll(`#lesson-${lesson} .ln-part[hidden]`).forEach(p => { p.hidden = false; }); };

  // the Spanish of these words (module 'kit') is in before a lesson draws: a lesson waits for LearnKit.ready
  const ready = I18N.load('kit').catch(() => {});
  window.LearnKit = { on, say, plain, list, focus, choose, estimate, judge, order, group, chips, stepper, slider, picker, map, goals, practice, show, ready };
})();
