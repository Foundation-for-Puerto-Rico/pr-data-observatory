/* PR Data Observatory: lesson A4 of the Learn page, "Colors and classes": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, change the classes, a challenge, a question on the real map and two practice questions, built with the kit
   (js/learn_kit.js). The classes are cut here, as the visitor changes them, by the map's own code (Core.classify, as the Analysis tab shades a
   layer) on the values of js/learn_do_classes_data.js. Every right answer is in that file, computed by learn.py (learn_src/figures.js): nothing
   here is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_classes scope
   (module 'classes'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.classes, M = window.LEARN_MAP, C = window.Core && window.Core.classify;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !M || !C || !$('lnClassesFig')) return;
  const pool = D.values.filter(v => v != null).sort((a, b) => a - b), lo = pool[0], hi = pool[pool.length - 1], N = pool.length;
  // the figure as it starts: the map's own five classes, in quantiles. edges: the limits once the visitor has moved one. few, many: the goals reached
  const FIVE = D.ramp.length;   // the classes of the observatory's maps: one for each color of a layer
  const S = { m: 'quantile', k: FIVE, edges: null, pick: -1, few: null, many: null };
  const pct = (v) => fmt(+(+v).toFixed(1), 1);   // a limit rounded as the map's legend rounds it
  const tenth = (v, up) => (up ? Math.ceil(v * 10 - 1e-9) : Math.floor(v * 10 + 1e-9)) / 10;
  const methods = () => [{ v: 'quantile', label: T('Quantiles') }, { v: 'equal', label: T('Equal intervals') }, { v: 'jenks', label: T('Natural breaks') }];

  /** The classes of the values, cut by the map's own code: by a method, or with the limits the visitor moved. */
  function cut(m, k, edges) {
    const b = C.make(pool, edges ? { method: 'manual', k, edges } : { method: m, k }), cls = D.values.map(v => (v == null ? -1 : C.classOf(b, v, k)));
    return { e: b.edges, cls, counts: Array.from({ length: k }, (_, c) => cls.filter(x => x === c).length) };
  }
  const now = () => cut(S.m, S.k, S.edges);
  // the layer's own five colors (D.ramp, from Core.palettes); for another number of classes, colors at equal steps along the same ramp
  const mix = (a, b, t) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - t) + parseInt(b.slice(i, i + 2), 16) * t).toString(16).padStart(2, '0')).join('').toUpperCase();
  const ramp = (k) => (k === D.ramp.length ? D.ramp : Array.from({ length: k }, (_, i) => { const x = i / (k - 1) * (D.ramp.length - 1), j = Math.min(D.ramp.length - 2, Math.floor(x)); return mix(D.ramp[j], D.ramp[j + 1], x - j); }));

  // ---- the controls: the method, the number of classes, and the limit where the darkest class starts ----
  function controls(n, c) {
    const from = c.e[S.k - 1];
    return `<div class="lk-row"><span class="lk-lab">${esc(T('Method'))}</span>${K.chips('classes' + n, 'm', methods(), S.edges ? '' : S.m, T('Method of the classes'))}</div>` +
      `<div class="lk-row"><span class="lk-lab">${esc(T('Classes'))}</span>${K.stepper('classes' + n, 'k', { value: S.k, min: D.k_min, max: D.k_max, label: T('Number of classes'), less: T('One class fewer'), more: T('One class more') })}</div>` +
      `<div class="lk-row"><span class="lk-lab">${esc(T('The darkest class starts at'))}</span>` +
      K.slider('classes' + n, 'limit', { min: tenth(c.e[S.k - 2], true), max: tenth(hi, false), step: 0.1, value: Math.max(tenth(c.e[S.k - 2], true), Math.min(tenth(hi, false), Math.round(from * 10) / 10)), label: T('Where the darkest class starts, in percent'), text: T('{x}%', { x: pct(from) }) }) +
      `<output class="lk-val lk-from">${esc(T('{x}%', { x: pct(from) }))}</output></div>`;
  }

  // ---- what the classes look like: the small map, the values on a scale, the count of each class ----
  function strip(c, colors) {
    const W = 600, X = (v) => 20 + (v - lo) / (hi - lo) * (W - 40), e = c.e, lastX = [];
    // one dot for each municipio along the scale of values, stacked where values are close; a band of color for each class under it
    const dots = D.values.map((v, i) => [v, i]).filter(x => x[0] != null).sort((p, q) => p[0] - q[0]).map(([v, i]) => {
      const x = X(v); let row = 0;
      while (lastX[row] != null && x - lastX[row] < 9) row++;
      lastX[row] = x;
      return `<circle cx="${x.toFixed(1)}" cy="${(84 - row * 9).toFixed(1)}" r="${i === S.pick ? 5.5 : 4}" fill="${colors[c.cls[i]]}" stroke="#2A2E2E" stroke-width="${i === S.pick ? 2.2 : .6}"><title>${esc(D.names[i])}: ${esc(fmt(v, 1))}%</title></circle>`;
    }).join('');
    const bands = e.slice(0, -1).map((a, k) => `<rect x="${X(a).toFixed(1)}" y="96" width="${Math.max(1, X(e[k + 1]) - X(a)).toFixed(1)}" height="14" fill="${colors[k]}"/>`).join('');
    const ticks = e.map(v => `<line x1="${X(v).toFixed(1)}" y1="92" x2="${X(v).toFixed(1)}" y2="114" stroke="currentColor" stroke-width="1"/><text x="${X(v).toFixed(1)}" y="128" font-size="11" text-anchor="middle" fill="currentColor">${esc(pct(v))}</text>`).join('');
    return `<figure class="ln-fig ln-strip"><svg viewBox="0 0 ${W} 136" role="img" aria-label="${esc(T('The poverty rate of the {n} municipios on a scale, colored by class; the limits of the classes below', { n: fmt(N) }))}">${dots}${bands}${ticks}</svg></figure>`;
  }
  const holds = (c) => Th('The darkest class holds <b>{n}</b> of the {m} municipios. It starts at <b>{x}%</b>.', { n: fmt(c.counts[S.k - 1]), m: fmt(N), x: pct(c.e[S.k - 1]) });
  function view(n, c) {
    const colors = ramp(S.k);
    const titles = D.names.map((nm, i) => (D.values[i] == null ? nm : T('{name}: {v}%, class {c} of {k}', { name: nm, v: fmt(D.values[i], 1), c: fmt(c.cls[i] + 1), k: fmt(S.k) })));
    const small = K.map('classes' + n, M, D.values.map((v, i) => (c.cls[i] < 0 ? '' : colors[c.cls[i]])), { label: T('The {n} municipios, shaded by the class of their poverty rate', { n: fmt(N) }), titles, picked: S.pick });
    if (n === 2) return small + `<p class="lk-now">${holds(c)}</p>`;
    const rows = c.counts.map((x, k) => `<tr><th scope="row"><span class="ln-sw" style="background:${colors[k]}"></span>${esc(T('{a} to {b}%', { a: pct(c.e[k]), b: pct(c.e[k + 1]) }))}</th><td>${fmt(x)}</td></tr>`).join('');
    return small + strip(c, colors) +
      `<table class="ln-table"><caption>${esc(T('Municipios in each class'))}</caption><thead><tr><th scope="col">${esc(T('Class'))}</th><th scope="col">${esc(T('Municipios'))}</th></tr></thead><tbody>${rows}</tbody></table>` +
      `<p class="lk-now">${holds(c)}</p>`;
  }
  /** The municipio the visitor follows: its class by each method, with the number of classes as it stands. */
  function follow() {
    const i = S.pick; if (i < 0 || D.values[i] == null) return '';
    const of = (m) => fmt(cut(m, S.k, null).cls[i] + 1);
    return `<p class="lk-follow">${Th('<b>{name}</b>, {v}%: class {q} of {k} in quantiles, class {e} in equal intervals and class {j} in natural breaks. Class {k} is the darkest.',
      { name: esc(D.names[i]), v: fmt(D.values[i], 1), k: fmt(S.k), q: of('quantile'), e: of('equal'), j: of('jenks') })}</p>`;
  }

  // ---- the challenge: two goals, each done once the figure has shown it ----
  const GOALS = [['few', (x) => x < D.goals.few], ['many', (x) => x > D.goals.many]];
  function because(g, r) {
    const v = { n: fmt(r.n), m: fmt(N), k: fmt(r.k), x: pct(r.from) };
    return r.how === 'limit' ? (g === 'few' ? Th('You moved the limit up to {x}%. The darkest class now holds {n} of the {m} municipios.', v) : Th('You moved the limit down to {x}%. The darkest class now holds {n} of the {m} municipios.', v))
      : r.how === 'equal' ? Th('Equal intervals cut the range of values into {k} equal steps. The top step holds {n} of the {m} municipios.', v)
        : r.how === 'jenks' ? Th('Natural breaks put similar values together. With {k} classes, the top group holds {n} of the {m} municipios.', v)
          : Th('Quantiles put about the same number in each class. With {k} classes, the darkest holds {n} of the {m} municipios.', v);
  }
  function goals() {
    const text = { few: Th('Leave fewer than <b>{n}</b> municipios in the darkest class.', { n: fmt(D.goals.few) }), many: Th('Then put more than <b>{n}</b> in it.', { n: fmt(D.goals.many) }) };
    return `<ol class="lk-goals">` + GOALS.map(([g]) => `<li class="${S[g] ? 'lk-done' : ''}">${text[g]}${S[g] ? ` <span class="lk-say lk-yes"><b>${esc(T('Done.'))}</b> ${because(g, S[g])}</span>` : ''}</li>`).join('') + `</ol>` +
      (S.few && S.many ? `<p class="lk-say lk-yes">${Th('The values did not change. The darkest class went from {a} to {b} municipios because the classes changed.', { a: fmt(S.few.n), b: fmt(S.many.n) })}</p>` : '');
  }
  /** After a change made with the challenge's own controls: a goal the figure now meets is done, and stays done. Returns what to read aloud. */
  function reach(c) {
    const x = c.counts[S.k - 1]; let said = '';
    for (const [g, met] of GOALS) if (!S[g] && met(x)) { S[g] = { n: x, k: S.k, from: c.e[S.k - 1], how: S.edges ? 'limit' : S.m }; said = T('Done.') + ' ' + K.plain(because(g, S[g])); }
    return said;
  }

  // ---- drawing: both sets of controls show the same classes ----
  function draw(used, sliding) {
    const c = now();
    for (const n of [1, 2]) {
      const box = $('lnClassesCtl' + n);
      if (sliding && n === used) {   // the slider in use stays in place while it moves: only what it changed is updated
        if (box.querySelectorAll) box.querySelectorAll('[data-act="m"]').forEach(b => b.setAttribute('aria-pressed', 'false'));
        const out = box.querySelector && box.querySelector('.lk-from'), r = box.querySelector && box.querySelector('.lk-range'), x = T('{x}%', { x: pct(c.e[S.k - 1]) });
        if (out) out.textContent = x; if (r) r.setAttribute('aria-valuetext', x);
      } else box.innerHTML = controls(n, c);
      $('lnClassesView' + n).innerHTML = view(n, c);
    }
    $('lnClassesGoals').innerHTML = goals();
    $('lnClassesFollow').innerHTML = follow();
    const pk = $('lnClassesPick'); if (pk && 'value' in pk) pk.value = String(S.pick);
  }
  function act(n, what, v, control, how) {
    if (what === 'm') { S.m = v; S.edges = null; }
    else if (what === 'k') { const k = S.k + (+v); if (k < D.k_min || k > D.k_max) return; S.k = k; S.edges = null; }
    else if (what === 'limit') { const c = now(); S.edges = c.e.slice(1, S.k - 1).concat(+v); }
    else if (what === 'pick') { S.pick = +v; draw(0, false); if (S.pick >= 0) K.say(K.plain(follow())); return; }
    const c = now(), done = n === 2 ? reach(c) : '';
    draw(n, how === 'input');
    if (what === 'limit') { if (done) K.say(done); return; }   // the slider says its own value as it moves
    K.focus($('lnClassesCtl' + n), what === 'm' ? `[data-act="m"][data-v="${v}"]` : `[data-act="k"][data-v="${v}"]`);
    K.say(done || K.plain(holds(c)));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, share = (x) => fmt(x / N * 100);
    K.choose($('lnClassesGuess'), {
      id: 'classesGuess',
      q: Th('A map sorts the {m} municipios into five classes, with about the same number in each. How many municipios are in the darkest class?', { m: fmt(N) }),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{m} municipios in five classes of the same size is {a} or {b} in each. This way of cutting classes is called quantiles. It gives this count whatever the values are.', { m: fmt(N), a: fmt(g.per[0]), b: fmt(g.per[1]) })
          : x === g.equal ? Th('{x} is the count when the classes are equal steps of the value. Here each class has about the same number of municipios.', { x: fmt(x) })
            : Th('{x} would be {p}% of the municipios. Five classes of the same size hold about {f}% each.', { x: fmt(x), p: share(x), f: fmt(100 / FIVE) }),
      })),
    });
    const b = D.back, where = { [b.by.quantile]: T('Quantiles'), [b.by.equal]: T('Equal intervals'), [b.by.jenks]: T('Natural breaks') };
    K.choose($('lnClassesBack'), {
      id: 'classesBack',
      q: Th('Open the map in equal intervals and read its legend. Where does the darkest class start?'),
      options: b.options.map(x => ({
        label: T('{x}%', { x: fmt(x, 1) }), right: x === b.answer,
        why: x === b.answer ? Th('In equal intervals the darkest class starts at {x}%. In quantiles it starts at {q}%, so more municipios are dark.', { x: fmt(x, 1), q: fmt(b.by.quantile, 1) })
          : Th('{x}% is where it starts in {method}.', { x: fmt(x, 1), method: esc(where[x].toLowerCase()) }),
      })),
    });
    const f = D.practice.fifth, s = D.practice.skew, check = $('lnClassesCheck');
    if (check.setAttribute) check.setAttribute('data-t', 'skip');   // from here its words are T() keys: the questions written into the page are replaced
    check.innerHTML = `<div id="lnClassesP1"></div><div id="lnClassesP2"></div>`;
    K.estimate($('lnClassesP1'), {
      id: 'classesP1', answer: f.answer, within: f.within,
      q: Th('Puerto Rico has {n} barrios. A map shades them in quantiles of five classes. About how many barrios are in the darkest class?', { n: fmt(f.n) }),
      why: Th('{n} divided by {k} is about {a}. Quantiles fill every class equally, whatever the values are.', { n: fmt(f.n), k: fmt(FIVE), a: fmt(f.answer) }),
    });
    const v = { name: esc(s.name), max: fmt(s.max), next_name: esc(s.next_name), next: fmt(s.next), n: fmt(s.n), step: fmt(s.step), q: fmt(s.by.quantile), e: fmt(s.by.equal), j: fmt(s.by.jenks) };
    const whyOf = {
      quantile: Th('Quantiles put about the same number in every class: {q} in the lightest. Equal intervals leave {e} there.', v),
      equal: Th('The one high value stretches the range, so each step is {step} places wide. {e} of the {n} municipios fall in the first step.', v),
      jenks: Th('Natural breaks leave {j} municipios in the lightest class. Equal intervals leave {e}.', v),
    };
    K.choose($('lnClassesP2'), {
      id: 'classesP2',
      q: Th('Tourism places by municipio: {name} has {max}. The next, {next_name}, has {next}. With five classes, which method leaves the most municipios in the lightest class?', v),
      options: methods().map(o => ({ label: o.label, right: o.v === s.answer, why: whyOf[o.v] })),
    });
  }

  function start() {
    $('lnClassesFig').innerHTML =
      `<p>${Th('The share of residents below the poverty level, for the {n} municipios, in the survey that ends in {y}. Change how the classes are cut, and watch the municipios change color.', { n: fmt(N), y: D.year })}</p>` +
      `<div class="lk-ctl" id="lnClassesCtl1"></div>` +
      `<div class="lk-row"><span class="lk-lab">${esc(T('Follow a municipio'))}</span><span id="lnClassesPickBox"></span></div><div id="lnClassesFollow"></div>` +
      `<div id="lnClassesView1"></div>` +
      `<p class="ln-small">${esc(T('Classes made by the map\'s own code, as the Analysis tab makes them. The observatory\'s maps use five classes. On the map, the "My own limits" choice lets you type the limits.'))}</p>`;
    $('lnClassesPickBox').innerHTML = K.picker('classes1', 'pick', D.names, S.pick, { label: T('Follow a municipio'), none: T('No municipio') }).replace('<select ', '<select id="lnClassesPick" ');
    $('lnClassesGoal').innerHTML = `<div id="lnClassesGoals"></div><div class="lk-ctl" id="lnClassesCtl2"></div><div id="lnClassesView2"></div>`;
    K.on('classes1', (what, v, c, how) => act(1, what, v, c, how));
    K.on('classes2', (what, v, c, how) => act(2, what, v, c, how));
    draw(0, false);
    questions();
    if (document.querySelectorAll) document.querySelectorAll('#lesson-classes .ln-part[hidden]').forEach(p => { p.hidden = false; });
  }
  I18N.load('classes').catch(() => {}).then(() => K.ready).then(start);
})();
