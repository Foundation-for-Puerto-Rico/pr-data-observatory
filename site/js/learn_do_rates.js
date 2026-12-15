/* PR Data Observatory: lesson A5 of the Learn page, "Counts and rates": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, switch the same places between a count, a rate per residents and a rate per km² and watch the top ten
   reorder, a challenge, a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The count, the residents,
   the land, the two rates as the map's own layer works them out, the classes of each map and every right answer are in
   js/learn_do_rates_data.js, computed by learn.py (learn_src/do_read.js): nothing here is a typed number. Loaded when the lesson is opened
   (js/learn_page.js). Interface words are T() keys of the learn_do_rates scope (module 'rates'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.rates, M = window.LEARN_MAP;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !M || !$('lnRatesFig')) return;
  const NM = D.names, N = NM.length, ROWS = D.rows, TOP = D.top, per = fmt(D.per);
  const COL = { count: 0, per1000: 2, perkm2: 4 }, DEC = { count: 0, per1000: 1, perkm2: 1 };
  // each municipio's place in each order, first the highest (ties by name, as the build breaks them)
  const RANK = {};
  for (const m of Object.keys(COL)) {
    const o = NM.map((_, i) => i).sort((p, q) => ROWS[q][COL[m]] - ROWS[p][COL[m]] || (NM[p] < NM[q] ? -1 : 1)), r = [];
    o.forEach((i, k) => { r[i] = k + 1; });
    RANK[m] = { o, r };
  }
  const val = (i, m) => fmt(ROWS[i][COL[m]], DEC[m]);
  // the figure as it starts: the count, no municipio followed. down, up: the goals reached (the municipio that reached each)
  const S = { mode: 'count', pick: -1, down: null, up: null };
  const modes = () => [{ v: 'count', label: T('A count') }, { v: 'per1000', label: T('Per {k} residents', { k: per }) }, { v: 'perkm2', label: T('Per km²') }];
  const what = () => ({ count: T('Tourism places by municipio'), per1000: T('Tourism places per {k} residents, by municipio', { k: per }), perkm2: T('Tourism places per km² of land, by municipio') })[S.mode];

  function follow() {
    const i = S.pick; if (i < 0) return '';
    return `<p class="lk-follow">${Th('<b>{name}</b>, with {c} tourism places and {p} residents: number {a} by count, number {b} per {k} residents and number {d} per km².',
      { name: esc(NM[i]), c: val(i, 'count'), p: fmt(ROWS[i][1]), k: per, a: fmt(RANK.count.r[i]), b: fmt(RANK.per1000.r[i]), d: fmt(RANK.perkm2.r[i]) })}</p>`;
  }
  const first = () => { const i = RANK[S.mode].o[0]; return Th('First of the {n} municipios: <b>{name}</b>, with {v}.', { n: fmt(N), name: esc(NM[i]), v: val(i, S.mode) }); };
  function bars() {
    const o = RANK[S.mode].o, max = ROWS[o[0]][COL[S.mode]], shown = o.slice(0, TOP).concat(S.pick >= 0 && RANK[S.mode].r[S.pick] > TOP ? [S.pick] : []);
    const li = (i) => (RANK[S.mode].r[i] > TOP ? '<li class="ln-gap" aria-hidden="true">…</li>' : '') +
      `<li class="ln-row${i === S.pick ? ' ln-a' : ''}"><span class="ln-rank">${fmt(RANK[S.mode].r[i])}</span><span class="ln-name">${esc(NM[i])}</span>` +
      `<span class="ln-track"><span class="ln-bar" style="width:${Math.max(1, Math.round(ROWS[i][COL[S.mode]] / max * 100))}%"></span></span><span class="ln-num">${val(i, S.mode)}</span></li>`;
    return `<p class="ln-cap">${esc(T('{what}: the {k} highest', { what: what(), k: fmt(TOP) }))}</p><ol class="ln-bars">${shown.map(li).join('')}</ol>`;
  }
  function view(n) {
    const cls = D.cls[S.mode], titles = NM.map((nm, i) => T('{name}: {v}', { name: nm, v: val(i, S.mode) }));
    const map = K.map('rates' + n, M, NM.map((_, i) => D.ramp[+cls[i]]), { label: T('{what}, in {c} classes with about the same number of municipios in each. Choose a municipio to follow it.', { what: what(), c: fmt(D.ramp.length) }), titles, picked: S.pick });
    return map + (n === 1 ? bars() : '') + `<p class="lk-now">${first()}</p>`;
  }
  const controls = (n) =>
    `<div class="lk-row"><span class="lk-lab">${esc(T('Show tourism places as'))}</span>${K.chips('rates' + n, 'mode', modes(), S.mode, T('Show tourism places as'))}</div>` +
    `<div class="lk-row"><span class="lk-lab">${esc(T('Follow a municipio'))}</span>${K.picker('rates' + n, 'pick', NM, S.pick, { label: T('Follow a municipio'), none: T('No municipio') })}</div>`;

  // ---- the challenge: two municipios to find, one that leaves the top of the count and one that enters the top of the rate ----
  const GOALS = [['down', (i) => RANK.count.r[i] <= TOP && RANK.per1000.r[i] > TOP], ['up', (i) => RANK.per1000.r[i] <= TOP && RANK.count.r[i] > TOP]];
  function because(g, i) {
    const v = { name: esc(NM[i]), c: val(i, 'count'), p: fmt(ROWS[i][1]), r: val(i, 'per1000'), k: per, a: fmt(RANK.count.r[i]), b: fmt(RANK.per1000.r[i]) };
    return g === 'down' ? Th('{name} is number {a} by count and number {b} per {k} residents. It has {c} places because {p} people live there.', v)
      : Th('{name} is number {b} per {k} residents and number {a} by count: {c} places for {p} residents. Where few people live, a few places make a high rate.', v);
  }
  const goals = () => K.goals([
    { text: Th('Find a municipio that is in the top {t} by count and not in the top {t} per {k} residents.', { t: fmt(TOP), k: per }), done: S.down != null && because('down', S.down) },
    { text: Th('Find one that is in the top {t} per {k} residents and not in the top {t} by count.', { t: fmt(TOP), k: per }), done: S.up != null && because('up', S.up) },
  ], Th('The places did not change. The order changed because the question changed: where is the most, or where is it most common.'));

  function draw() {
    for (const n of [1, 2]) { $('lnRatesCtl' + n).innerHTML = controls(n); $('lnRatesView' + n).innerHTML = view(n); $('lnRatesFollow' + n).innerHTML = follow(); }
    $('lnRatesGoals').innerHTML = goals();
  }
  function act(n, kind, v, control) {
    if (kind === 'mode') S.mode = v; else S.pick = +v;
    let said = '';
    if (n === 2 && S.pick >= 0) for (const [g, met] of GOALS) if (S[g] == null && met(S.pick)) { S[g] = S.pick; said = T('Done.') + ' ' + K.plain(because(g, S.pick)); }
    draw();
    if (kind === 'mode' || (control && control.tagName === 'SELECT')) K.focus($('lnRatesCtl' + n), kind === 'mode' ? `[data-act="mode"][data-v="${v}"]` : 'select');   // a choice made in the menu keeps the keyboard there
    K.say(said || K.plain(kind === 'pick' && S.pick >= 0 ? follow() : first()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, top = RANK.count.o[0];
    const v = (i) => ({ name: esc(NM[i]), c: val(i, 'count'), p: fmt(ROWS[i][1]), r: val(i, 'per1000'), k: per, rank: fmt(RANK.per1000.r[i]) });
    K.choose($('lnRatesGuess'), {
      id: 'ratesGuess',
      q: Th('{name} has the most tourism places of the {n} municipios: {c}. Which municipio has the most for each {k} residents?', { ...v(top), n: fmt(N) }),
      options: g.options.map(i => ({
        label: NM[i], right: i === g.answer,
        why: i === g.answer ? Th('{name} has {c} tourism places and {p} residents: {r} for each {k} residents, the highest rate of all.', v(i))
          : i === top ? Th('{name} has the most places and also the most residents. Per {k} residents it has {r}: number {rank}.', v(i))
            : Th('{name} has {r} for each {k} residents: number {rank}.', v(i)),
      })),
    });
    const b = D.back, where = (k) => (k === 0 ? T('The lightest class') : k === b.classes - 1 ? T('The darkest class') : T('Class {c} of {n}', { c: fmt(k + 1), n: fmt(b.classes) }));
    const u = { ...v(b.i), a: fmt(RANK.count.r[b.i]), n: fmt(N), m: fmt(b.classes), cls: esc(where(b.answer).toLowerCase()) };
    K.choose($('lnRatesBack'), {
      id: 'ratesBack',
      q: Th('Open the map per {k} residents and find {name}. By count it is number {a} of the {n} municipios. Which of the {m} classes of this map is it in?', u),
      options: Array.from({ length: b.classes }, (_, k) => ({
        label: where(k), right: k === b.answer,
        why: k === b.answer ? Th('{name} has {c} tourism places for {p} residents: {r} per {k} residents, number {rank} of {n}. Its class on this map: {cls}.', u)
          : k > b.answer ? Th('On the map per {k} residents, {name} is lighter than that.', u) : Th('On the map per {k} residents, {name} is darker than that.', u),
      })),
    });
    const w = D.practice.work, o = D.practice.older, [p1, p2] = K.practice('Rates');
    const x = { ...v(w.i), a: fmt(w.answer, 1) };
    K.estimate(p1, {
      id: 'ratesP1', answer: w.answer, within: w.within, d: 1,
      q: Th('{name} has {c} tourism places and {p} residents. How many places is that for each {k} residents?', x),
      why: Th('{c} divided by {p}, times {k}, is {a}.', x),
    });
    const y = { age: fmt(o.age), t: fmt(TOP), a: fmt(o.with_people), b: fmt(o.with_share), c: fmt(o.with_land) };
    const maps = [['people', T('A map of all residents'), Th('Its {t} highest municipios that are also among the {t} with the most residents: {a}. A count of people mostly shows where people live.', y)],
      ['share', T('A map of the share of residents aged {age} and over', y), Th('Its {t} highest municipios that are also among the {t} with the highest share: {b}. Among the {t} with the most residents: {a}.', y)],
      ['land', T('A map of the land of each municipio'), Th('Its {t} highest municipios that are also among the {t} with the most land: {c}. Among the {t} with the most residents: {a}.', y)]];
    K.choose(p2, {
      id: 'ratesP2',
      q: Th('A map shades each municipio by its number of residents aged {age} and over. Which map does it look most like?', y),
      options: maps.map(([key, label, why]) => ({ label, right: key === o.answer, why })),
    });
  }

  function start() {
    $('lnRatesFig').innerHTML =
      `<p>${Th('The tourism places of the {n} municipios, shown in three ways. Switch between them, and watch the map and the top {t} change.', { n: fmt(N), t: fmt(TOP) })}</p>` +
      `<div class="lk-ctl" id="lnRatesCtl1"></div><div id="lnRatesFollow1"></div><div id="lnRatesView1"></div>` +
      `<p class="ln-small">${esc(T('Tourism places as the observatory counts them. Residents: the estimate for {y}, the one the map divides by. Land: the km² of each municipio without its water.', { y: D.residents_year }))}</p>`;
    $('lnRatesGoal').innerHTML = `<div id="lnRatesGoals"></div><div class="lk-ctl" id="lnRatesCtl2"></div><div id="lnRatesFollow2"></div><div id="lnRatesView2"></div>`;
    K.on('rates1', (kind, v, c) => act(1, kind, v, c));
    K.on('rates2', (kind, v, c) => act(2, kind, v, c));
    draw();
    questions();
    K.show('rates');
  }
  I18N.load('rates').catch(() => {}).then(() => K.ready).then(start);
})();
