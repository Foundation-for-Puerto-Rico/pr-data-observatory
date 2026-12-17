/* PR Data Observatory: lesson B1 of the Learn page, "How many, how much": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, leave the largest barrios out one at a time and watch the mean fall while the median stays, a challenge,
   a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The barrios' counts, the mean and the median
   at every step and every right answer are in js/learn_do_count_data.js, computed by learn.py (learn_src/do_ask.js): nothing here is a typed
   number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_count scope (module 'count'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.count;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnCountFig')) return;
  const MAX = D.largest.length, mean = (k) => fmt(D.means[k], 1), med = (k) => fmt(D.medians[k], D.medians[k] % 1 ? 1 : 0);
  const S = { k: 0, one: false, moves: false };   // k: the largest barrios left out. one, moves: the goals reached
  // the chart with the k largest barrios left out: each leaves the class it was in
  const hist = (k) => { const h = D.hist.slice(); for (const x of D.largest.slice(0, k)) { let i = D.bins.length - 1; while (x < D.bins[i]) i--; h[i]--; } return h; };
  const label = (i) => (i === 0 ? T('none') : i === D.bins.length - 1 ? T('{n} or more', { n: fmt(D.bins[i]) }) : T('{a} to {b}', { a: fmt(D.bins[i]), b: fmt(D.bins[i + 1] - 1) }));

  // ---- the two numbers on one line: where each stands now, and where it stood with every barrio ----
  function strip() {
    const W = 600, top = Math.ceil(D.means[0] / 10) * 10, X = (v) => 30 + v / top * (W - 60), a = D.means[S.k], m = D.medians[S.k];
    const ticks = []; for (let v = 0; v <= top; v += 10) ticks.push(`<line x1="${X(v)}" y1="60" x2="${X(v)}" y2="66" stroke="currentColor"/><text x="${X(v)}" y="80" font-size="11" text-anchor="middle" fill="currentColor">${fmt(v)}</text>`);
    const was = S.k ? `<circle cx="${X(D.means[0]).toFixed(1)}" cy="60" r="7" fill="none" stroke="#205D7B" stroke-width="1.5" stroke-dasharray="3 2"/><rect x="${(X(D.medians[0]) - 6).toFixed(1)}" y="54" width="12" height="12" fill="none" stroke="#B8500C" stroke-width="1.5" stroke-dasharray="3 2"/>` : '';
    return `<figure class="ln-fig ln-strip"><svg viewBox="0 0 ${W} 86" role="img" aria-label="${esc(T('The mean and the median of the barrios on one scale of tourism places a barrio'))}">` +
      `<line x1="30" y1="60" x2="${W - 30}" y2="60" stroke="currentColor" stroke-width="1"/>${ticks.join('')}${was}` +
      `<rect x="${(X(m) - 6).toFixed(1)}" y="54" width="12" height="12" fill="#B8500C" stroke="#FFFFFF" stroke-width="1.2"/><text x="${X(m).toFixed(1)}" y="46" font-size="12" font-weight="700" text-anchor="middle" fill="currentColor">${esc(T('Median {m}', { m: med(S.k) }))}</text>` +
      `<circle cx="${X(a).toFixed(1)}" cy="60" r="7" fill="#205D7B" stroke="#FFFFFF" stroke-width="1.2"/><text x="${X(a).toFixed(1)}" y="22" font-size="12" font-weight="700" text-anchor="middle" fill="currentColor">${esc(T('Mean {a}', { a: mean(S.k) }))}</text>` +
      `</svg></figure>`;
  }
  function now() {
    const v = { n: fmt(D.n), k: fmt(S.k), a: mean(S.k), a0: mean(0), m: med(S.k), m0: med(0), below: fmt(D.below), name: esc(D.top.barrio) };
    if (!S.k) return Th('With all {n} barrios, the mean is <b>{a}</b> tourism places a barrio and the median is <b>{m}</b>. {below} of the {n} barrios are below the mean.', v);
    const still = D.medians[S.k] === D.medians[0];
    return S.k === 1 ? Th('Without the largest barrio, {name}, the mean is <b>{a}</b>: it was {a0}. The median is still <b>{m}</b>.', v)
      : still ? Th('Without the {k} largest barrios, the mean is <b>{a}</b>: it was {a0}. The median is still <b>{m}</b>.', v)
        : Th('Without the {k} largest barrios, the mean is <b>{a}</b>: it was {a0}. The median is now <b>{m}</b>: it was {m0}.', v);
  }
  function bars() {
    const h = hist(S.k), max = Math.max(...D.hist);
    return `<p class="ln-cap">${esc(T('Barrios by the number of tourism places they hold'))}</p><ol class="ln-bars ln-hist">` + h.map((n, i) => `<li class="ln-row"><span class="ln-name">${esc(label(i))}</span>` +
      `<span class="ln-track"><span class="ln-bar" style="width:${Math.max(1, Math.round(n / max * 100))}%"></span></span><span class="ln-num">${fmt(n)}</span></li>`).join('') + `</ol>`;
  }
  const view = (n) => strip() + `<p class="lk-now">${now()}</p>` + (n === 1 ? bars() : '');
  const step = (n) => K.stepper('count' + n, 'step', { value: S.k, min: 0, max: MAX, label: T('Largest barrios left out'), less: T('Leave out one barrio fewer'), more: T('Leave out one barrio more') });
  const range = () => K.slider('count1', 'drop', { min: 0, max: MAX, step: 1, value: S.k, label: T('Largest barrios left out'), text: fmt(S.k) });

  // ---- the challenge: two goals, each done once the figure has shown it ----
  function because(g) {
    const k = D.goals[g], v = { name: esc(D.top.barrio), muni: esc(D.top.municipality), c: fmt(D.top.count), n: fmt(D.n), k: fmt(k), a0: mean(0), a1: mean(k), m0: med(0), m1: med(k) };
    return g === 'one' ? Th('Without {name}, in {muni}, and its {c} tourism places, the mean falls from {a0} to {a1}. The median stays at {m0}. One barrio of {n} moved the mean.', v)
      : Th('It takes the {k} largest barrios to move the median, from {m0} to {m1}. On the way the mean fell from {a0} to {a1}.', v);
  }
  const goals = () => K.goals([
    { text: Th('Leave out only the largest barrio.'), done: S.one && because('one') },
    { text: Th('Leave out the fewest barrios that make the median move.'), done: S.moves && because('moves') },
  ], Th('The mean follows the few largest barrios. The median describes the barrio in the middle of the line.'));

  function draw(sliding) {
    $('lnCountStep1').innerHTML = step(1); $('lnCountStep2').innerHTML = step(2);
    const box = $('lnCountRange');
    if (sliding) { const r = box.querySelector && box.querySelector('.lk-range'); if (r) r.setAttribute('aria-valuetext', fmt(S.k)); } else box.innerHTML = range();   // the slider in use stays in place while it moves
    for (const n of [1, 2]) $('lnCountView' + n).innerHTML = view(n);
    $('lnCountGoals').innerHTML = goals();
  }
  function act(n, what, v, control, how) {
    S.k = Math.max(0, Math.min(MAX, what === 'step' ? S.k + +v : +v));
    let said = '';
    if (n === 2) for (const g of ['one', 'moves']) if (!S[g] && S.k === D.goals[g]) { S[g] = true; said = T('Done.') + ' ' + K.plain(because(g)); }
    draw(how === 'input');
    if (what === 'step') K.focus($('lnCountStep' + n), `[data-v="${v}"]`);
    K.say(said || K.plain(now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, v = { n: fmt(D.n), a: mean(0), m: med(0), below: fmt(D.below) };
    K.choose($('lnCountGuess'), {
      id: 'countGuess',
      q: Th('Line up the {n} barrios by their number of tourism places. The mean, the total divided by the number of barrios, is {a}. How many places does the barrio in the middle of the line have?', v),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('The barrio in the middle has {m}. {below} of the {n} barrios are below the mean of {a}: a few very large barrios pull it up.', v)
          : x === Math.round(D.means[0]) ? Th('That is the mean. Most barrios have fewer: {below} of the {n} are below it.', v)
            : x < g.answer ? Th('More than that: half of the barrios have {m} or more.', v) : Th('Fewer than that: half of the barrios have {m} or fewer.', v),
      })),
    });
    const b = D.back, u = { name: esc(b.barrio), muni: esc(b.municipality), c: fmt(b.answer), top: esc(D.top.barrio), tc: fmt(D.top.count), third: fmt(b.third) };
    K.choose($('lnCountBack'), {
      id: 'countBack',
      q: Th('Open the barrios and click {name}, in {muni}: the barrio with the second most tourism places. How many does the box that opens give?', u),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('{name} has {c} tourism places. Only {top}, with {tc}, has more.', u)
          : x === D.top.count ? Th('That is {top}, the barrio with the most.', u)
            : x === b.third ? Th('That is the third barrio. {name} has {c}.', u) : Th('That is how far {name} is behind {top}. {name} has {c}.', u),
      })),
    });
    const a = $('lnCountTry'); if (a && b.at) a.href = `index.html#c=${b.at[0]},${b.at[1]},13&l=barrios`;
    const l = D.practice.list, o = D.practice.border, [p1, p2] = K.practice('Count');
    const w = { name: esc(l.name), k: fmt(l.values.length), list: esc(K.list(l.values.map(x => fmt(x)))), x: fmt(l.mid[0]), y: fmt(l.mid[1]), a: fmt(l.answer, 1), mean: fmt(l.mean, 1), reach: fmt(l.reach) };
    K.estimate(p1, {
      id: 'countP1', answer: l.answer, within: 0, d: 1,
      q: Th('{name} has {k} barrios. Their tourism places: {list}. What is the median?', w),
      why: Th('With an even number of barrios, the median is halfway between the two in the middle: {x} and {y} give {a}. The mean is {mean}. Barrios at or above the mean: {reach} of {k}.', w),
    });
    const z = { t: fmt(o.in_barrios), c: fmt(o.counted) };
    const ways = [['both', T('Count it in both barrios'), Th('Then the barrios would add up to more than the total. Here they add up to {t} places, of the {c} the observatory counts: no place is counted twice.', z)],
      ['one', T('Count it in one barrio, by a fixed rule'), Th('One place, one barrio. The build puts each place in one barrio at most, so the barrios never add up to more than the places: {t} in a barrio, of {c} counted.', z)],
      ['none', T('Leave it out of the count'), Th('Then a place would go missing because of where a line was drawn. A fixed rule keeps it, in one barrio.', z)]];
    K.choose(p2, {
      id: 'countP2',
      q: Th('A place sits exactly on the line between two barrios. What should a count by barrio do with it?'),
      options: ways.map(([key, lab, why]) => ({ label: lab, right: key === o.answer, why })),
    });
  }

  function start() {
    $('lnCountFig').innerHTML =
      `<p>${Th('Tourism places are counted in <b>{b}</b> barrios: {t} in all. {name}, in {muni}, has {c}. Leave the largest barrios out, one at a time, and watch the two numbers.', { b: fmt(D.n), t: fmt(D.total), name: esc(D.top.barrio), muni: esc(D.top.municipality), c: fmt(D.top.count) })}</p>` +
      `<div class="lk-ctl"><div class="lk-row"><span class="lk-lab">${esc(T('Largest barrios left out'))}</span><span id="lnCountStep1"></span><span class="lk-wide" id="lnCountRange"></span></div></div><div id="lnCountView1"></div>` +
      `<p class="ln-small">${esc(T('Tourism places as the observatory counts them, by the barrio each one falls in. {none} barrios have none.', { none: fmt(D.none) }))}</p>`;
    $('lnCountGoal').innerHTML = `<div id="lnCountGoals"></div><div class="lk-ctl"><div class="lk-row"><span class="lk-lab">${esc(T('Largest barrios left out'))}</span><span id="lnCountStep2"></span></div></div><div id="lnCountView2"></div>`;
    K.on('count1', (what, v, c, how) => act(1, what, v, c, how));
    K.on('count2', (what, v, c, how) => act(2, what, v, c, how));
    draw();
    questions();
    K.show('count');
  }
  I18N.load('count').catch(() => {}).then(() => K.ready).then(start);
})();
