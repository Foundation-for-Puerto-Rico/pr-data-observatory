/* PR Data Observatory: lesson A6 of the Learn page, "How old, how sure": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, set how wide a margin of error to accept and see how many municipios and barrios remain, judge whether
   one estimate is really above another, a challenge, a question on the real map and two practice questions, built with the kit
   (js/learn_kit.js). The estimates, their margins, how many areas stay at each limit (by the map's own rule, Core.reliability) and every right
   answer are in js/learn_do_sure_data.js, computed by learn.py (learn_src/do_read.js): nothing here is a typed number. Loaded when the lesson
   is opened (js/learn_page.js). Interface words are T() keys of the learn_do_sure scope (module 'sure'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.sure;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnSureFig')) return;
  const LIM = D.limits, NM = D.names, R = D.rate, E = D.moe;
  const pc = (x) => T('{x}%', { x: fmt(x) }), pm = (i) => T('{v}% ± {m}', { v: fmt(R[i], 1), m: fmt(E[i], 1) });
  // the figure as it starts: the map's own limit, and the municipios with the highest and the lowest rate. half, same: the goals reached
  const S = { lim: LIM.findIndex(l => l.pct === D.rule), a: D.first, b: D.last, half: null, same: null };
  // is one estimate really above the other? The Census Bureau's test for two estimates: the gap beside the margin of error of the gap
  const gap = (i, j) => Math.abs(R[i] - R[j]), room = (i, j) => Math.hypot(E[i], E[j]), apart = (i, j) => gap(i, j) > room(i, j);

  const kept = () => { const l = LIM[S.lim]; return Th('With a limit of <b>{x}</b>, a map would keep <b>{a}</b> of the {n} municipios and <b>{b}</b> of the {m} barrios.', { x: pc(l.pct), a: fmt(l.muni), n: fmt(D.n.muni), b: fmt(l.barrio), m: fmt(D.n.barrio) }); };
  function tell() {
    const i = S.a, j = S.b;
    if (i < 0 || j < 0 || i === j) return Th('Choose two different municipios.');
    const v = { pair: esc(K.list([NM[i], NM[j]])), g: fmt(gap(i, j), 1), r: fmt(room(i, j), 1) };
    return apart(i, j) ? Th('{pair} are {g} points apart. The margin of error of that gap is {r} points. The gap is larger: the survey <b>can tell them apart</b>.', v)
      : Th('{pair} are {g} points apart. The margin of error of that gap is {r} points. The gap is smaller: the survey <b>cannot tell</b> which one is higher.', v);
  }
  // the two estimates with their margins, on one scale
  function pair() {
    const lo = Math.floor(Math.min(...R.map((v, i) => v - E[i])) / 10) * 10, hi = Math.ceil(Math.max(...R.map((v, i) => v + E[i])) / 10) * 10, W = 600, X = (v) => 16 + (v - lo) / (hi - lo) * (W - 32);
    const bar = (i, y) => (i < 0 ? '' : `<text x="16" y="${y}" font-size="13" font-weight="700" fill="currentColor">${esc(NM[i])}: ${esc(pm(i))}</text>` +
      `<line x1="${X(R[i] - E[i]).toFixed(1)}" y1="${y + 15}" x2="${X(R[i] + E[i]).toFixed(1)}" y2="${y + 15}" stroke="#338CB3" stroke-width="9" stroke-linecap="round" opacity=".5"/><circle cx="${X(R[i]).toFixed(1)}" cy="${y + 15}" r="5.5" fill="#205D7B" stroke="#FFFFFF" stroke-width="1.2"/>`);
    const ticks = []; for (let v = lo; v <= hi; v += 10) ticks.push(`<text x="${X(v).toFixed(1)}" y="112" font-size="11" text-anchor="middle" fill="currentColor">${esc(pc(v))}</text>`);
    return `<figure class="ln-fig ln-strip"><svg viewBox="0 0 ${W} 118" role="img" aria-label="${esc(T('The poverty rates of the two municipios, each with its margin of error, on one scale'))}">${bar(S.a, 14)}${bar(S.b, 56)}${ticks.join('')}</svg></figure>`;
  }
  function view(n) {
    if (n === 2) return `<p class="lk-now">${kept()}</p><p class="lk-now">${tell()}</p>`;
    const l = LIM[S.lim], row = (name, k, all) => `<tr><th scope="row">${esc(name)}</th><td>${fmt(all)}</td><td>${fmt(k)}</td><td>${fmt(all - k)}</td></tr>`;
    return `<table class="ln-table ln-wrap"><caption>${esc(T('Poverty rates kept with a limit of {x}', { x: pc(l.pct) }))}</caption><thead><tr><th scope="col">${esc(T('Areas'))}</th><th scope="col">${esc(T('With a rate'))}</th><th scope="col">${esc(T('Kept'))}</th><th scope="col">${esc(T('Left out'))}</th></tr></thead><tbody>` +
      row(T('Municipios'), l.muni, D.n.muni) + row(T('Barrios'), l.barrio, D.n.barrio) + `</tbody></table><p class="lk-now">${kept()}</p>`;
  }
  const limit = (n) => `<div class="lk-row"><span class="lk-lab">${esc(T('Accept a margin of error up to'))}</span>` +
    K.slider('sure' + n, 'lim', { min: 0, max: LIM.length - 1, step: 1, value: S.lim, label: T('The widest margin of error to accept, as a share of the estimate'), text: pc(LIM[S.lim].pct) }) +
    `<output class="lk-val lk-from">${esc(pc(LIM[S.lim].pct))}</output></div>`;
  const two = (n) => `<div class="lk-row"><span class="lk-lab">${esc(T('Compare two municipios'))}</span>` +
    K.picker('sure' + n, 'a', NM, S.a, { label: T('The first municipio'), none: T('No municipio') }) + K.picker('sure' + n, 'b', NM, S.b, { label: T('The second municipio'), none: T('No municipio') }) + `</div>`;

  // ---- the challenge: two goals, each done once the figure has shown it ----
  const because = (g, r) => (g === 'half' ? Th('At {x} the map would keep {b} of the {m} barrios. The map\'s own limit is {rule}: it keeps {k}.', { x: pc(r.pct), b: fmt(r.barrio), m: fmt(D.n.barrio), rule: pc(D.rule), k: fmt(LIM.find(l => l.pct === D.rule).barrio) })
    : Th('{a}: {va}. {b}: {vb}. They are {g} points apart, inside the margin of error of the gap, {r} points.', { a: esc(NM[r[0]]), va: esc(pm(r[0])), b: esc(NM[r[1]]), vb: esc(pm(r[1])), g: fmt(gap(r[0], r[1]), 1), r: fmt(room(r[0], r[1]), 1) }));
  const goals = () => K.goals([
    { text: Th('Move the limit until a map would keep more than half of the barrios.'), done: S.half && because('half', S.half) },
    { text: Th('Choose two municipios that the survey cannot tell apart.'), done: S.same && because('same', S.same) },
  ], Th('A wider limit keeps more areas and trusts each one less. The choice of the limit is part of the map.'));
  function reach() {
    const l = LIM[S.lim]; let said = '';
    if (!S.half && l.barrio > D.goal.more_than) { S.half = l; said = T('Done.') + ' ' + K.plain(because('half', l)); }
    if (!S.same && S.a >= 0 && S.b >= 0 && S.a !== S.b && !apart(S.a, S.b)) { S.same = [S.a, S.b]; said = T('Done.') + ' ' + K.plain(because('same', S.same)); }
    return said;
  }

  function draw(used, sliding) {
    for (const n of [1, 2]) {
      const box = $('lnSureLim' + n);
      if (sliding && n === used) {   // the slider in use stays in place while it moves: only what it changed is updated
        const out = box.querySelector && box.querySelector('.lk-from'), r = box.querySelector && box.querySelector('.lk-range'), x = pc(LIM[S.lim].pct);
        if (out) out.textContent = x; if (r) r.setAttribute('aria-valuetext', x);
      } else box.innerHTML = limit(n);
      $('lnSureTwo' + n).innerHTML = two(n);
      $('lnSureView' + n).innerHTML = view(n);
    }
    $('lnSurePair').innerHTML = pair() + `<p class="lk-now">${tell()}</p>`;
    $('lnSureGoals').innerHTML = goals();
  }
  function act(n, what, v, control, how) {
    if (what === 'lim') S.lim = +v; else S[what] = +v;
    const said = n === 2 ? reach() : '';
    draw(n, how === 'input');
    if (what !== 'lim') K.focus($('lnSureTwo' + n), `select[data-act="${what}"]`);   // the menu just used keeps the keyboard
    K.say(said || K.plain(what === 'lim' ? kept() : tell()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, nb = D.n.barrio;
    K.choose($('lnSureGuess'), {
      id: 'sureGuess',
      q: Th('The map marks an estimate as less reliable when its margin of error is above {r} of the estimate, or when it is exactly {h} with no margin. Of the {m} barrios with a poverty rate, how many are marked?', { r: pc(D.rule), h: pc(100), m: fmt(nb) }),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{x} of the {m} barrios: more than half. Few people live in a barrio, so few homes answer the survey and the margin is wide.', { x: fmt(x), m: fmt(nb) })
          : x === g.as_muni ? Th('{x} would be the same share as for the municipios, where the map marks {f} of the {n}. Barrios are much smaller, and many more are marked.', { x: fmt(x), f: fmt(g.muni), n: fmt(D.n.muni) })
            : x === g.quarter ? Th('{x} is a quarter of the barrios. More than half of them are marked.', { x: fmt(x) })
              : Th('Some stay under the limit: {k} barrios are not marked.', { k: fmt(nb - g.answer) }),
      })),
    });
    const b = D.back;
    K.choose($('lnSureBack'), {
      id: 'sureBack',
      q: Th('Open Poverty by municipio and read its legend. How many municipios are hatched, with a margin of error above {r} of the estimate?', { r: pc(D.rule) }),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('The legend hatches {x} of the {n} municipios. The barrio map marks {k} of its {m} barrios: the smaller the area, the wider the margin.', { x: fmt(x), n: fmt(D.n.muni), k: fmt(b.barrio), m: fmt(nb) })
          : x === b.barrio ? Th('{x} is the count on the map by barrio. The map by municipio marks far fewer.', { x: fmt(x) })
            : x === b.none ? Th('{x} is the number of barrios with no poverty rate at all. The question is about the municipios the legend hatches.', { x: fmt(x) })
              : Th('{x} is the number of barrios marked for another dataset, the median household income.', { x: fmt(x) }),
      })),
    });
    const l = D.practice.low, w = D.practice.why, [p1, p2] = K.practice('Sure');
    const v = { barrio: esc(l.barrio), m: esc(l.municipality), p: fmt(l.residents), v: fmt(l.rate, 1), e: fmt(l.moe, 1), a: fmt(l.answer, 1), h: fmt(l.high, l.high % 1 ? 1 : 0) };
    K.estimate(p1, {
      id: 'sureP1', answer: l.answer, within: l.within, d: 1,
      q: Th('{barrio}, in {m}, has {p} residents. Its poverty rate is {v}%, with a margin of error of {e} points. What is the lowest rate it probably has, in percent?', v),
      why: Th('{v} less {e} is {a}. The true rate is probably between {a}% and {h}%: too wide to rank this barrio against others.', v),
    });
    const u = { a: fmt(w.muni), b: fmt(w.barrio), w: esc(D.window) };
    const reasons = [['answers', T('More homes answer the survey'), Th('Half of the municipios have more than {a} residents. Half of the barrios have fewer than {b}. More residents give more answers, and more answers give a narrower margin.', u)],
      ['newer', T('Their figures are newer'), Th('Both come from the same survey and the same years, {w}.', u)],
      ['land', T('They cover more land'), Th('Land does not answer a survey. The margin depends on how many homes answered.', u)]];
    K.choose(p2, {
      id: 'sureP2',
      q: Th('Why do municipios have narrower margins of error than barrios?'),
      options: reasons.map(([key, label, why]) => ({ label, right: key === w.answer, why })),
    });
  }

  function start() {
    $('lnSureFig').innerHTML =
      `<p>${Th('The poverty rate of the {n} municipios and of the {m} barrios that have one, in the survey of {w}: five years of answers pooled together. Each estimate has a margin of error, except in {k} barrios with a rate of exactly {h}: everyone in a small sample was below the poverty level, the formula gives no margin, and a map leaves them out at any limit. Set how wide a margin to accept.', { n: fmt(D.n.muni), m: fmt(D.n.barrio), w: esc(D.window), k: fmt(D.n.whole), h: pc(100) })}</p>` +
      `<div class="lk-ctl" id="lnSureLim1"></div><div id="lnSureView1"></div>` +
      `<p>${Th('Two estimates can also be too close to tell apart. Compare two municipios.')}</p>` +
      `<div class="lk-ctl" id="lnSureTwo1"></div><div id="lnSurePair"></div>` +
      `<p class="ln-small">${esc(T('Margins of error as the Census Bureau publishes them. The margin of error of a gap is worked out from the two margins, as the Bureau\'s handbook for the survey shows. The map\'s own limit is {r}.', { r: pc(D.rule) }))}</p>`;
    $('lnSureGoal').innerHTML = `<div id="lnSureGoals"></div><div class="lk-ctl" id="lnSureLim2"></div><div class="lk-ctl" id="lnSureTwo2"></div><div id="lnSureView2"></div>`;
    K.on('sure1', (what, v, c, how) => act(1, what, v, c, how));
    K.on('sure2', (what, v, c, how) => act(2, what, v, c, how));
    draw(0, false);
    questions();
    K.show('sure');
  }
  I18N.load('sure').catch(() => {}).then(() => K.ready).then(start);
})();
