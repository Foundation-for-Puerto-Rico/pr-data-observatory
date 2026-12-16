/* PR Data Observatory: lesson C1 of the Learn page, "The size of the area changes the answer": the part the visitor does (learn.html; docs/learn.md,
   "Lessons you do"; HANDOFF decision 137). Guess first, draw the same survey figure by municipio and by barrio and follow one municipio, see the
   fullest area for tourism places change with the size, a challenge, a question on the real map and two practice questions, built with the kit
   (js/learn_kit.js). The rates, the fullest areas and every right answer are in js/learn_do_areasize_data.js, computed by learn.py
   (learn_src/do_judge.js): nothing here is a typed number. No barrio is named with its poverty rate. Loaded when the lesson is opened
   (js/learn_page.js). Interface words are T() keys of the learn_do_areasize scope (module 'areasize'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.areasize;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnAreasizeFig')) return;
  const NM = D.names, pc = (v) => T('{n}%', { n: fmt(v, 1) }), km = T('{a} km²', { a: fmt(D.hex) });
  // what is measured, the size of the area and the municipio followed, as the figure starts; hides, even: the municipio that reached each goal
  const S = { what: 'poverty', size: 'muni', pick: -1, hides: null, even: null };
  const sizes = () => [{ v: 'muni', label: T('Municipios') }, { v: 'barrio', label: T('Barrios') }, { v: 'hex', label: T('Hexagons of {a}', { a: km }) }];

  // ---- the poverty rate: one dot for each area, stacked over a scale of 0 to 100% ----
  const W = 620, X = (v) => 14 + v * 5.8, STEP = 2, FLOOR = 178;
  function dots() {
    const rows = S.size === 'muni' ? D.rates.map((v, i) => [v, i]) : D.by.flatMap((a, i) => a.map(v => [v, i]));
    const stack = {}, mark = (i) => i === S.pick, bin = (v) => Math.min(100 / STEP - 1, Math.floor(v / STEP)), tall = {};
    for (const [v] of rows) tall[bin(v)] = (tall[bin(v)] || 0) + 1;
    const gap = Math.min(6.2, (FLOOR - 4) / Math.max(...Object.values(tall)));   // the tallest stack fits the figure
    // the followed municipio's dots lie at the foot of each stack, so they are easy to find
    const all = rows.slice().sort((p, q) => mark(q[1]) - mark(p[1]) || p[0] - q[0]).map(([v, i]) => {
      const b = bin(v), k = stack[b] = (stack[b] || 0) + 1;
      return `<circle cx="${X(b * STEP + STEP / 2).toFixed(1)}" cy="${(FLOOR - (k - .5) * gap).toFixed(1)}" r="${mark(i) ? 3.2 : 2.6}" fill="${mark(i) ? '#B82415' : '#338CB3'}"/>`;
    }).join('');
    const axis = [0, 20, 40, 60, 80, 100].map(v => `<text x="${X(v)}" y="${FLOOR + 18}" font-size="12" text-anchor="middle" fill="currentColor">${esc(T('{n}%', { n: fmt(v) }))}</text><line x1="${X(v)}" y1="${FLOOR}" x2="${X(v)}" y2="${FLOOR + 5}" stroke="currentColor"/>`).join('');
    const at = S.pick >= 0 ? X(D.rates[S.pick]).toFixed(1) : 0;
    const line = S.size === 'barrio' && S.pick >= 0 ? `<line x1="${at}" y1="8" x2="${at}" y2="${FLOOR}" stroke="#B82415" stroke-width="1.6" stroke-dasharray="5 4"/>` : '';
    const label = S.size === 'muni' ? T('The poverty rate of each municipio, one dot for each, on a scale from zero to one hundred percent') : T('The poverty rate of each barrio, one dot for each, on a scale from zero to one hundred percent');
    return `<figure class="ln-fig ln-strip"><svg viewBox="0 0 ${W} ${FLOOR + 24}" role="img" aria-label="${esc(label)}">${line}${all}<line x1="${X(0)}" y1="${FLOOR}" x2="${X(100)}" y2="${FLOOR}" stroke="currentColor"/>${axis}</svg></figure>`;
  }
  // ---- the tourism places for each km²: the fullest areas of the size ----
  const named = (t) => (S.size === 'muni' ? t.name : S.size === 'barrio' ? T('{b}, in {m}', { b: t.name, m: t.of }) : T('A hexagon in {m}', { m: t.of }));
  function fullest() {
    const t = D.tops[S.size];
    return `<div class="ln-scroll"><table class="ln-table ln-wrap"><caption>${esc(T('The {k} areas with the most tourism places for each km²', { k: fmt(t.length) }))}</caption>` +
      `<thead><tr><th scope="col">${esc(T('Area'))}</th><th scope="col" class="num">${esc(T('Places'))}</th><th scope="col" class="num">${esc(T('Places for each km²'))}</th></tr></thead><tbody>` +
      t.map(x => `<tr><th scope="row">${esc(named(x))}</th><td class="num">${fmt(x.n)}</td><td class="num">${fmt(x.v, 1)}</td></tr>`).join('') + `</tbody></table></div>`;
  }
  function now() {
    if (S.what === 'places') { const t = D.tops[S.size][0]; return Th('The highest at this size: <b>{a}</b>, with {v} places for each km².', { a: esc(named(t)), v: fmt(t.v, 1) }); }
    if (S.size === 'hex') return Th('There is nothing to draw. The survey publishes no poverty rate for a hexagon: a figure exists only for the areas its source gives.');
    return S.size === 'muni' ? Th('By municipio, the poverty rate runs from <b>{a}</b> to <b>{b}</b>.', { a: pc(D.lo), b: pc(D.hi) })
      : Th('By barrio, it runs from <b>{a}</b> to <b>{b}</b>: {n} barrios are above the highest municipio, and {m} below the lowest.', { a: pc(D.low), b: pc(D.high), n: fmt(D.above), m: fmt(D.below) });
  }
  function follow() {
    const i = S.pick; if (i < 0 || S.what !== 'poverty' || S.size === 'hex') return '';
    const b = D.by[i], v = { name: esc(NM[i]), r: pc(D.rates[i]), k: fmt(b.length), lo: b.length ? pc(b[0]) : '', hi: b.length ? pc(b[b.length - 1]) : '' };
    const s = S.size === 'muni' ? Th('<b>{name}</b>, in red: {r}.', v)
      : !b.length ? Th('<b>{name}</b> has a rate of {r}, the dashed line. None of its barrios has a rate sure enough to draw.', v)
        : b.length === 1 ? Th('<b>{name}</b> has a rate of {r}, the dashed line. One of its barrios is drawn, in red: {lo}.', v)
          : Th('<b>{name}</b> has a rate of {r}, the dashed line. Its {k} barrios drawn, in red, run from {lo} to {hi}.', v);
    return `<p class="lk-follow">${s}</p>`;
  }
  const view = () => (S.what === 'places' ? fullest() : S.size === 'hex' ? '' : dots()) + follow() + `<p class="lk-now">${now()}</p>`;
  const controls = (n) => {
    const id = 'areasize' + n, row = (label, html) => `<div class="lk-row"><span class="lk-lab">${esc(label)}</span>${html}</div>`;
    return row(T('What is measured'), K.chips(id, 'what', [{ v: 'poverty', label: T('Poverty rate') }, { v: 'places', label: T('Tourism places for each km²') }], S.what, T('What is measured'))) +
      row(T('Size of the area'), K.chips(id, 'size', sizes(), S.size, T('Size of the area'))) +
      (S.what === 'poverty' ? row(T('Follow a municipio'), K.picker(id, 'pick', NM, S.pick, { label: T('Follow a municipio'), none: T('No municipio') })) : '');
  };

  // ---- the challenge: two municipios to find, one whose rate hides a very high barrio and one whose barrios are alike ----
  function because(g, i) {
    const b = D.by[i], v = { name: esc(NM[i]), r: pc(D.rates[i]), mid: pc(D.middle), lo: pc(b[0]), hi: pc(b[b.length - 1]), d: fmt(b[b.length - 1] - b[0], 1) };
    return g === 'hides' ? Th('{name} has a rate of {r}, below the middle municipio, {mid}. One of its barrios has {hi}, above every municipio. The average hides it.', v)
      : Th('In {name}, the barrios drawn run from {lo} to {hi}: {d} points apart. Here the municipio\'s rate, {r}, says nearly the same as its barrios.', v);
  }
  const goals = () => K.goals([
    { text: Th('Find a municipio with a poverty rate below the middle one, {mid}, that has a barrio above the highest municipio, {top}.', { mid: pc(D.middle), top: pc(D.hi) }), done: S.hides != null && because('hides', S.hides) },
    { text: Th('Find one with at least {k} barrios drawn, all within {d} points of each other.', { k: fmt(D.even_n), d: fmt(D.even) }), done: S.even != null && because('even', S.even) },
  ], Th('The same kind of figure hides a lot in one municipio and little in another. Only the smaller areas show which is which.'));

  function draw() {
    for (const n of [1, 2]) { $('lnAreasizeCtl' + n).innerHTML = controls(n); $('lnAreasizeView' + n).innerHTML = view(); }
    $('lnAreasizeGoals').innerHTML = goals();
  }
  function act(n, kind, v) {
    if (kind === 'pick') S.pick = +v; else S[kind] = v;
    let said = '';
    if (n === 2 && S.what === 'poverty' && S.size === 'barrio') for (const g of ['hides', 'even']) if (S[g] == null && D.goals[g].includes(S.pick)) { S[g] = S.pick; said = T('Done.') + ' ' + K.plain(because(g, S.pick)); }
    draw();
    K.focus($('lnAreasizeCtl' + n), kind === 'pick' ? 'select' : `[data-act="${kind}"][data-v="${v}"]`);
    K.say(said || K.plain(kind === 'pick' && follow() ? follow() : now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, v = { hi: pc(D.hi), n: fmt(g.answer), k: fmt(D.kept) };
    K.choose($('lnAreasizeGuess'), {
      id: 'areasizeGuess',
      q: Th('The municipio with the highest poverty rate has {hi}. Of the {k} barrios with a rate sure enough to draw, how many are above that?', v),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{n} barrios are above the highest municipio. A municipio\'s rate averages its barrios, so it can never show its extremes.', v)
          : x === 0 ? Th('That would be so if every barrio were like its municipio. {n} barrios are above it.', v)
            : x < g.answer ? Th('More than that: {n}.', v) : Th('Fewer than that: {n}.', v),
      })),
    });
    const b = D.back, where = (k) => (k === 0 ? T('The lightest color') : k === b.classes - 1 ? T('The darkest color') : T('Color {c} of {n}, from the lightest', { c: fmt(k + 1), n: fmt(b.classes) }));
    const own = D.by[b.i], u = { name: esc(NM[b.i]), r: pc(D.rates[b.i]), hi: pc(own[own.length - 1]), cls: esc(where(b.answer).toLowerCase()) };
    K.choose($('lnAreasizeBack'), {
      id: 'areasizeBack',
      q: Th('Open "Poverty by municipio" and find {name}. Which color does it have?', u),
      options: Array.from({ length: b.classes }, (_, k) => ({
        label: where(k), right: k === b.answer,
        why: k === b.answer ? Th('With a rate of {r}, {name} gets {cls}. One of its barrios has {hi}: open "Poverty by barrio" and look again.', u)
          : k > b.answer ? Th('It is lighter than that. Its rate is {r}.', u) : Th('It is darker than that. Its rate is {r}.', u),
      })),
    });
    const m = D.practice.mean, f = D.practice.fit, [p1, p2] = K.practice('Areasize'), whole = (x) => T('{n}%', { n: fmt(x) });
    const w = { a: fmt(m.people[0]), b: fmt(m.people[1]), ra: whole(m.rates[0]), rb: whole(m.rates[1]), x: whole(m.answer), plain: whole(m.plain) };
    K.estimate(p1, {
      id: 'areasizeP1', answer: m.answer, within: m.within,
      q: Th('Suppose a municipio has two barrios. One has {a} residents and a poverty rate of {ra}; the other has {b} and {rb}. What is the municipio\'s rate, in percent?', w),
      why: Th('{x}, not {plain}. The barrio with more residents weighs more, and the rate of {rb} disappears inside the average.', w),
    });
    const opts = [
      ['muni', T('The rate of the municipio'), Th('It is one number for the whole municipio. It cannot say that one part is different from another.')],
      ['barrio', T('The rates of its barrios, with their margins of error'), Th('The question is about parts of a municipio, so the areas must be smaller than a municipio. The margins say which differences are sure.')],
      ['island', T('The rate of Puerto Rico'), Th('That area is larger still. It tells how the municipio compares, not what is inside it.')],
    ];
    K.choose(p2, {
      id: 'areasizeP2', q: Th('You want to know which parts of a municipio have the most poverty. Which figures fit the question?'),
      options: opts.map(([key, label, why]) => ({ label, right: key === f.answer, why })),
    });
  }

  function start() {
    $('lnAreasizeFig').innerHTML =
      `<p>${Th('Each dot is one area. Change the size of the area and watch the range. Then change what is measured, and see which area comes first.')}</p>` +
      `<div class="lk-ctl" id="lnAreasizeCtl1"></div><div id="lnAreasizeView1"></div>` +
      `<p class="ln-small">${esc(T('Poverty rate: American Community Survey, {w}. A barrio is drawn only where the margin of error is within the limit the map uses, so a gap is not the noise of a small sample: {k} of the {n} barrios.', { w: D.window, k: fmt(D.kept), n: fmt(D.kept + D.blank) }))}</p>`;
    $('lnAreasizeGoal').innerHTML = `<div id="lnAreasizeGoals"></div><div class="lk-ctl" id="lnAreasizeCtl2"></div><div id="lnAreasizeView2"></div>`;
    K.on('areasize1', (kind, v) => act(1, kind, v));
    K.on('areasize2', (kind, v) => act(2, kind, v));
    draw();
    questions();
    K.show('areasize');
  }
  I18N.load('areasize').catch(() => {}).then(() => K.ready).then(start);
})();
