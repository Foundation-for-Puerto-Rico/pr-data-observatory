/* PR Data Observatory: lesson B7 of the Learn page, "Side by side, and where all conditions hold": the part the visitor does (learn.html;
   docs/learn.md, "Lessons you do"; HANDOFF decision 137, step 6). Guess first, read one municipio in three maps, give each map a condition and see
   where all hold, a challenge, a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The values, the limits
   of low and high as the map cuts them and every right answer are in js/learn_do_conditions_data.js, computed by learn.py (learn_src/do_more.js):
   nothing here is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_conditions
   scope (module 'conditions'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.conditions, M = window.LEARN_MAP;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !M || !$('lnConditionsFig')) return;
  const NM = D.names, N = NM.length, NK = D.keys.length, MET = '#3B4994', NOT = '#D5DADF';   // the colors of the map's own side by side
  const S = { pick: -1, c: D.keys.map(() => ''), few: null, none: null };   // the municipio chosen, the condition of each dataset, and the count that reached each goal
  const name = (d) => ({ poverty_pct: T('Poverty rate'), vacancy_pct: T('Homes that are empty'), median_age: T('Median age') }[D.keys[d]]);
  const val = (d, v) => (D.keys[d] === 'median_age' ? T('{n} years', { n: fmt(v, D.d[d]) }) : T('{n}%', { n: fmt(v, D.d[d]) }));
  const ok = (d, c, i) => (c === 'hi' ? D.third[d][i] === String(D.lim[d].length) : c === 'lo' ? D.third[d][i] === '0' : c === 'gt' ? D.vals[d][i] > D.pr[d] : D.vals[d][i] < D.pr[d]);
  const on = () => S.c.map((c, d) => [d, c]).filter(x => x[1]);
  const met = () => { const a = on(); return a.length ? NM.map((_, i) => i).filter(i => a.every(([d, c]) => ok(d, c, i))) : []; };
  const limit = (d, c) => { const v = { v: val(d, c === 'hi' ? D.lim[d][1] : c === 'lo' ? D.lim[d][0] : D.pr[d]) }; return c === 'hi' ? T('high: above {v}', v) : c === 'lo' ? T('low: up to {v}', v) : c === 'gt' ? T('above Puerto Rico: {v}', v) : T('below Puerto Rico: {v}', v); };
  const reads = (i) => T('{name}: {list}.', { name: NM[i], list: K.list(D.keys.map((_, d) => name(d) + ' ' + val(d, D.vals[d][i]))) });

  const trio = () => `<div class="lk-trio">` + D.keys.map((_, d) => `<div><b>${esc(name(d))}</b>` +
    K.map('conditions1', M, NM.map((_, i) => D.ramps[d][+D.cls[d][i]]), { label: T('{name} by municipio: the darker, the higher. Choose a municipio to mark it in every map.', { name: name(d) }), titles: NM.map((n, i) => n + ': ' + val(d, D.vals[d][i])), picked: S.pick }) +
    (S.pick >= 0 ? `<p class="ln-small">${esc(NM[S.pick])}: <b>${esc(val(d, D.vals[d][S.pick]))}</b></p>` : '') + `</div>`).join('') + `</div>`;
  const now1 = () => (S.pick < 0 ? Th('Choose a municipio in any of the three maps. It is marked in all of them.') : Th('{says} The three maps have their own colors and their own limits.', { says: reads(S.pick) }));

  function now2() {
    const a = on(), m = met();
    if (!a.length) return Th('Give a dataset a condition. The map then shades only the municipios that meet it.');
    const v = { c: K.list(a.map(([d, c]) => `${name(d)} (${limit(d, c)})`)), k: fmt(m.length), n: fmt(N), list: K.list(m.map(i => NM[i])) };
    return m.length ? Th('{c}. <b>{k} of {n}</b> municipios: {list}.', v) : Th('{c}. <b>No municipio</b> meets them all.', v);
  }
  const result = () => { const m = new Set(met()); return K.map('conditions2', M, NM.map((_, i) => (m.has(i) ? MET : NOT)), { label: T('The municipios that meet every condition, in dark blue'), titles: NM.map((_, i) => reads(i)), picked: -1 }) + `<p class="lk-now">${now2()}</p>`; };
  const conds = () => D.keys.map((_, d) => `<div class="lk-row"><span class="lk-lab">${esc(name(d))}</span>` +
    K.chips('conditions2', 'c' + d, [{ v: '', label: T('None') }, { v: 'hi', label: T('High') }, { v: 'lo', label: T('Low') }, { v: 'gt', label: T('Above Puerto Rico') }, { v: 'lt', label: T('Below Puerto Rico') }], S.c[d], T('Condition on {name}', { name: name(d) })) + `</div>`).join('');
  const picks = () => `<div class="lk-row"><span class="lk-lab">${esc(T('Choose a municipio'))}</span>${K.picker('conditions1', 'pick', NM, S.pick, { label: T('Choose a municipio'), none: T('No municipio') })}</div>`;

  // ---- the challenge: three conditions that very few meet, and three that none meets ----
  const because = (g, x) => (g === 'few' ? Th('{c}: {list}. Three conditions leave a short list that you can look at one by one.', { c: x.c, list: x.list })
    : Th('{c}: no municipio. An empty answer is an answer too. It says that the three do not happen together at this size of area.', { c: x.c }));
  const goals = () => K.goals([
    { text: Th('Give each of the three datasets a condition, so that at least one municipio meets them all, and no more than {n} do.', { n: fmt(D.few) }), done: S.few && because('few', S.few) },
    { text: Th('Give each a condition, so that no municipio meets them all.'), done: S.none && because('none', S.none) },
  ], Th('Every condition is a question with a yes or a no. The map keeps the places that answer yes to all.'));

  function draw() {
    $('lnConditionsCtl1').innerHTML = picks(); $('lnConditionsView1').innerHTML = trio() + `<p class="lk-now">${now1()}</p>`;
    $('lnConditionsCtl2').innerHTML = conds(); $('lnConditionsView2').innerHTML = result();
    $('lnConditionsGoals').innerHTML = goals();
  }
  function act(n, kind, v, control) {
    let said = '';
    if (n === 1) { if (kind === 'pick') S.pick = +v; }
    else if (/^c\d$/.test(kind)) {
      S.c[+kind.slice(1)] = v;
      const m = met(), x = { c: K.list(on().map(([d, c]) => `${name(d)} (${limit(d, c)})`)), list: K.list(m.map(i => NM[i])) };
      if (on().length === NK) { const g = !m.length ? 'none' : m.length <= D.few ? 'few' : ''; if (g && !S[g]) { S[g] = x; said = T('Done.') + ' ' + K.plain(because(g, x)); } }
    } else return;   // a click on the result's map chooses nothing
    draw();
    if (n === 2) K.focus($('lnConditionsCtl2'), `[data-act="${kind}"][data-v="${v}"]`); else if (control && control.tagName === 'SELECT') K.focus($('lnConditionsCtl1'), 'select');
    K.say(said || K.plain(n === 1 ? now1() : now2()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, v = { t: fmt(g.third), n: fmt(N), a: fmt(g.answer) };
    K.choose($('lnConditionsGuess'), { id: 'conditionsGuess',
      q: Th('The poverty rate is high in {t} of the {n} municipios: the top third. The share of empty homes is high in about as many, and so is the median age. In how many are all three high?', v),
      options: g.options.map(x => ({ label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{a}. Each condition leaves some out, and only {a} municipios pass all three.', v) : x === 0 ? Th('Some pass all three: {a}.', v)
          : x > g.third ? Th('It cannot be more than the {t} that pass the first condition. The answer is {a}.', v) : Th('That would need the same municipios to be high in all three. Many are high in one and not in another: {a} pass all three.', v) })) });
    const b = D.back, u = { a: fmt(b.answer) };
    K.choose($('lnConditionsBack'), { id: 'conditionsBack',
      q: Th('On the real map, give each of the three maps the condition "Above Puerto Rico". How many municipios meet all three?'),
      options: b.options.map(x => ({ label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('{a}. The map names them under the result. Above Puerto Rico is an easier condition than high: more municipios pass it.', u) : x < b.answer ? Th('More than that: {a}. That is the count when all three are high.', u) : Th('Fewer than that: {a}. That is the count before every map has its condition.', u) })) });
    const m = D.practice.more, d = D.practice.dark, [p1, p2] = K.practice('Conditions');
    const opts = [
      ['often', T('Yes, if the new condition is an easy one'), Th('An easy condition may leave everyone in, but it brings no one back. A municipio must also pass the ones before.')],
      ['never', T('No, never'), Th('A municipio has to pass every condition. One more can leave some out, or none. It cannot let one in.')],
    ];
    K.choose(p1, { id: 'conditionsP1', q: Th('You have two conditions and you add a third. Can the list of municipios get longer?'), options: opts.map(([key, label, why]) => ({ label, right: key === m.answer, why })) });
    const w = { name: NM[d.i], a: name(0), b: name(1), x: val(0, D.vals[0][d.i]), y: val(1, D.vals[1][d.i]) };
    const two = [
      ['same', T('Yes: the darkest color is the same number'), Th('The darkest color is the top fifth of each map, and each map has its own numbers: {x} in one and {y} in the other.', w)],
      ['own', T('No: each map has its own numbers'), Th('{x} in one and {y} in the other. Side by side, compare where each is high or low. Do not compare the colors of one map with those of another.', w)],
    ];
    K.choose(p2, { id: 'conditionsP2', q: Th('{name} has the darkest color in two of the maps: "{a}" and "{b}". Is its number the same in both?', w), options: two.map(([key, label, why]) => ({ label, right: key === d.answer, why })) });
  }

  function start() {
    $('lnConditionsFig').innerHTML = `<p>${Th('One map can shade two datasets. For three or more, put the maps side by side, each with its own colors.')}</p>` +
      `<div class="lk-ctl" id="lnConditionsCtl1"></div><div id="lnConditionsView1"></div><p class="ln-small">${esc(T('Source: American Community Survey, {w}. Each map has five colors, with about the same number of municipios in each.', { w: D.window }))}</p>`;
    $('lnConditionsGoal').innerHTML = `<div id="lnConditionsGoals"></div><div class="lk-ctl" id="lnConditionsCtl2"></div><div id="lnConditionsView2"></div>`;
    K.on('conditions1', (kind, v, c) => act(1, kind, v, c));
    K.on('conditions2', (kind, v, c) => act(2, kind, v, c));
    draw();
    questions();
    K.show('conditions');
  }
  I18N.load('conditions').catch(() => {}).then(() => K.ready).then(start);
})();
