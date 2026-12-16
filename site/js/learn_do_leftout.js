/* PR Data Observatory: lesson C3 of the Learn page, "What a map leaves out, and why": the part the visitor does (learn.html; docs/learn.md, "Lessons
   you do"; HANDOFF decision 137). Guess first, shade the municipios by what the map does not draw (tourism places counted and not drawn, barrios
   with no published income), a challenge, a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The counts
   by municipio and every right answer are in js/learn_do_leftout_data.js, computed by learn.py (learn_src/do_judge.js): nothing here is a typed
   number. No place is named or located, and a small count is not given (docs/places-privacy.md). Loaded when the lesson is opened
   (js/learn_page.js). Interface words are T() keys of the learn_do_leftout scope (module 'leftout'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.leftout, M = window.LEARN_MAP;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !M || !$('lnLeftoutFig')) return;
  const NM = D.names, A = D.all, NONE = '#D9DCDC', least = fmt(D.least);
  const S = { gap: 'places', pick: -1, privacy: null, blank: null };   // the gap shown, the municipio chosen, and the one that reached each goal
  const gaps = () => [{ v: 'places', label: T('Tourism places never drawn') }, { v: 'income', label: T('Barrios with no published income') }];

  /** What one municipio leaves out, as a sentence. */
  function says(i) {
    if (S.gap === 'income') {
      const v = { name: NM[i], n: fmt(D.none[i]), b: fmt(D.barrios[i]) };
      return D.none[i] ? T('{name}: barrios with no published income, {n} of {b}.', v) : T('{name}: every barrio has a published income.', v);
    }
    const o = D.off[i], v = { name: NM[i], c: fmt(D.total[i]), d: fmt(D.total[i] - o), o: fmt(o), m: least };
    return o === 0 ? T('{name}: {c} tourism places counted, and all of them drawn.', v)
      : o < 0 ? T('{name}: {c} tourism places counted. Fewer than {m} of them are never drawn.', v)
        : T('{name}: {c} tourism places counted, {d} drawn as points and {o} never drawn.', v);
  }
  function now() {
    return S.gap === 'income' ? Th('<b>{n}</b> of the {b} barrios have no published estimate of median household income. The map shows them as "no data".', { n: fmt(A.none), b: fmt(A.barrios) })
      : Th('The map counts <b>{c}</b> tourism places and draws no point for <b>{o}</b> of them. In {w} municipios every place counted is drawn.', { c: fmt(A.counted), o: fmt(A.off), w: fmt(A.whole) });
  }
  function view(n) {
    const cls = D.cls[S.gap], fills = NM.map((_, i) => (cls[i] === '0' ? NONE : D.ramp[+cls[i]]));
    const label = S.gap === 'income' ? T('The municipios by the share of their barrios with no published income: the darker, the larger. Gray: none. Choose one to read it.')
      : T('The municipios by the share of their tourism places that are never drawn: the darker, the larger. Gray: none. Choose one to read it.');
    return K.map('leftout' + n, M, fills, { label, titles: NM.map((_, i) => says(i)), picked: S.pick }) +
      (S.pick >= 0 ? `<p class="lk-follow">${esc(says(S.pick))}</p>` : '') + `<p class="lk-now">${now()}</p>`;
  }
  const controls = (n) =>
    `<div class="lk-row"><span class="lk-lab">${esc(T('What is left out'))}</span>${K.chips('leftout' + n, 'gap', gaps(), S.gap, T('What is left out'))}</div>` +
    `<div class="lk-row"><span class="lk-lab">${esc(T('Choose a municipio'))}</span>${K.picker('leftout' + n, 'pick', NM, S.pick, { label: T('Choose a municipio'), none: T('No municipio') })}</div>`;

  // ---- the challenge: one municipio for each kind of gap ----
  const NEEDS = { privacy: 'places', blank: 'income' };
  function because(g, i) {
    const v = { name: esc(NM[i]), c: fmt(D.total[i]), o: fmt(D.off[i]), n: fmt(D.none[i]), b: fmt(D.barrios[i]) };
    return g === 'privacy' ? Th('{name} counts {c} tourism places and draws no point for {o}. Most are holiday rentals, which are usually someone\'s home. Count the points alone and you would miss them.', v)
      : Th('In {name}, {n} of the {b} barrios have no published income. A map of income says nothing about them, and it should look that way.', v);
  }
  const goals = () => K.goals([
    { text: Th('Find a municipio where at least one in {k} of the tourism places counted is never drawn.', { k: fmt(D.goals.one_in_places) }), done: S.privacy != null && because('privacy', S.privacy) },
    { text: Th('Find one where at least one in {k} barrios has no published income.', { k: fmt(D.goals.one_in_barrios) }), done: S.blank != null && because('blank', S.blank) },
  ], Th('Two gaps, two reasons: one protects the people of a home, the other holds back a figure that would not be sure. A careful map says which is which.'));

  function draw() {
    for (const n of [1, 2]) { $('lnLeftoutCtl' + n).innerHTML = controls(n); $('lnLeftoutView' + n).innerHTML = view(n); }
    $('lnLeftoutGoals').innerHTML = goals();
  }
  function act(n, kind, v, control) {
    if (kind === 'gap') S.gap = v; else S.pick = +v;
    let said = '';
    if (n === 2) for (const g of ['privacy', 'blank']) if (S[g] == null && S.gap === NEEDS[g] && D.goals[g].includes(S.pick)) { S[g] = S.pick; said = T('Done.') + ' ' + K.plain(because(g, S.pick)); }
    draw();
    if (kind === 'gap' || (control && control.tagName === 'SELECT')) K.focus($('lnLeftoutCtl' + n), kind === 'gap' ? `[data-act="gap"][data-v="${v}"]` : 'select');
    K.say(said || (kind === 'pick' && S.pick >= 0 ? says(S.pick) : K.plain(now())));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, v = { n: fmt(g.answer), h: fmt(A.rentals), a: fmt(A.address) };
    K.choose($('lnLeftoutGuess'), {
      id: 'leftoutGuess',
      q: Th('The observatory\'s file of tourism places has listings with no name and no point, kept only to be counted. How many?'),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{n}: {h} holiday rentals, and {a} rented units whose name is a street address. They count in their barrio and municipio, and no one can find them on the map.', v)
          : x < g.answer ? Th('More than that: {n}.', v) : Th('Fewer than that: {n}.', v),
      })),
    });
    const b = D.back, u = { name: esc(NM[b.i]), d: fmt(b.points), c: fmt(D.total[b.i]), o: fmt(b.answer) };
    K.choose($('lnLeftoutBack'), {
      id: 'leftoutBack',
      q: Th('On the map of tourism places, click {name}. Its panel gives its tourism places. The map draws {d} of them as points. How many are counted and not drawn?', u),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('The panel says {c} and {d} are points: {o} are counted and not drawn.', u)
          : x === 0 ? Th('The panel says {c}, more than the {d} points. The difference is {o}.', u)
            : x === b.points ? Th('Those are the ones drawn. Take them from the {c} in the panel: {o}.', u) : Th('Those are all the places counted. {d} of them are points, so {o} are not.', u),
      })),
    });
    const w = D.practice.why, e = D.practice.blank, [p1, p2] = K.practice('Leftout');
    K.group(p1, {
      id: 'leftoutP1', q: Th('Three things are missing from the map. Why is each one left out?'),
      items: [{ key: 'rental', label: T('The point of a holiday rental') }, { key: 'income', label: T('The income of a barrio where few homes answered the survey') }, { key: 'parcels', label: T('The land parcels, which the map links to and does not copy') }],
      groups: [{ key: 'privacy', label: T('Privacy') }, { key: 'suppression', label: T('Suppression') }, { key: 'license', label: T('License') }],
      answer: w.answer,
      why: Th('The point would show someone\'s home. The estimate would be too unsure, so the source holds it back. The parcels can be looked at where they are published, but not published again.'),
    });
    const opts = [
      ['poorest', T('With the color of the lowest income'), Th('No one measured that. The barrio may have any income at all.')],
      ['near', T('With the average of the barrios around it'), Th('That would draw a guess as if it were a figure. The barrios around it can be very different.')],
      ['blank', T('Left blank, and marked "no data"'), Th('A blank says what is true: there is no figure. It does not say that the income is zero, or that no one lives there.')],
    ];
    K.choose(p2, { id: 'leftoutP2', q: Th('A barrio has no published income. How should a map of income show it?'), options: opts.map(([key, label, why]) => ({ label, right: key === e.answer, why })) });
  }

  function start() {
    $('lnLeftoutFig').innerHTML =
      `<p>${Th('This map shows what other maps leave out. Change the kind of gap, and choose a municipio to read its own.')}</p>` +
      `<div class="lk-ctl" id="lnLeftoutCtl1"></div><div id="lnLeftoutView1"></div>` +
      `<p class="ln-small">${esc(T('Tourism places as the map counts them: confidence of one half or more, no places of worship. That leaves {o} of the {t} listings kept only to be counted. Income: American Community Survey, {w}. A count under {m} is not given as a number, because it could point to one home.', { w: D.window, m: least, o: fmt(A.off), t: fmt(A.withheld) }))}</p>`;
    $('lnLeftoutGoal').innerHTML = `<div id="lnLeftoutGoals"></div><div class="lk-ctl" id="lnLeftoutCtl2"></div><div id="lnLeftoutView2"></div>`;
    K.on('leftout1', (kind, v, c) => act(1, kind, v, c));
    K.on('leftout2', (kind, v, c) => act(2, kind, v, c));
    draw();
    questions();
    K.show('leftout');
  }
  I18N.load('leftout').catch(() => {}).then(() => K.ready).then(start);
})();
