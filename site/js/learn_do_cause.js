/* PR Data Observatory: lesson C2 of the Learn page, "Two patterns that match are not a cause": the part the visitor does (learn.html; docs/learn.md,
   "Lessons you do"; HANDOFF decision 137). Guess how strong a relation is, leave one municipio out and see the correlation move, switch to the
   barrios, a challenge, a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The values, the correlation
   with each municipio left out, as the map's workbench computes it, and every right answer are in js/learn_do_cause_data.js, computed by learn.py
   (learn_src/do_judge.js): nothing here is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of
   the learn_do_cause scope (module 'cause'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.cause;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnCauseFig')) return;
  const NM = D.names, N = NM.length, r2 = (v) => fmt(v, 2), pc = (v) => T('{n}%', { n: fmt(v, 1) });
  const S = { size: 'muni', pick: -1, stronger: null, weaker: null };   // the size of the areas, the municipio left out, and the one that reached each goal

  function picture(n) {
    const muni = S.size === 'muni', p = D.barrio.pts;
    const pts = muni ? D.deg.map((x, i) => [x, D.pov[i]]) : Array.from({ length: p.length / 2 }, (_, i) => [p[2 * i], p[2 * i + 1]]);
    const top = (k) => Math.ceil(Math.max(...pts.map(q => q[k])) / 20) * 20, xm = top(0), ym = top(1);
    const X = (v) => 46 + v / xm * 440, Y = (v) => 250 - v / ym * 226, ticks = (m) => Array.from({ length: m / 20 + 1 }, (_, i) => i * 20);
    const dot = (q, i) => (muni ? `<circle data-i="${i}" cx="${X(q[0]).toFixed(1)}" cy="${Y(q[1]).toFixed(1)}" r="5" fill="${i === S.pick ? 'transparent' : '#338CB3'}" fill-opacity=".75"${i === S.pick ? ' stroke="#B82415" stroke-width="2" stroke-dasharray="3 2"' : ''}><title>${esc(T('{name}: {d} with a degree, poverty rate {p}', { name: NM[i], d: pc(q[0]), p: pc(q[1]) }))}</title></circle>`
      : `<circle cx="${X(q[0]).toFixed(1)}" cy="${Y(q[1]).toFixed(1)}" r="2.6" fill="#338CB3" fill-opacity=".45"/>`);
    const label = muni ? T('The {n} municipios by their share of adults with a bachelor\'s degree and their poverty rate. Choose a point to leave it out.', { n: fmt(N) })
      : T('{n} barrios by their share of adults with a bachelor\'s degree and their poverty rate', { n: fmt(pts.length) });
    const num = (v) => esc(T('{n}%', { n: fmt(v) }));
    return `<figure class="ln-fig ln-strip lk-dots"${muni ? ` data-lk-map="cause${n}"` : ''}><svg viewBox="0 0 500 292" role="img" aria-label="${esc(label)}">` +
      `<g stroke="currentColor"><line x1="46" y1="250" x2="486" y2="250"/><line x1="46" y1="250" x2="46" y2="24"/></g>` + pts.map(dot).join('') +
      `<g font-size="12" fill="currentColor">` + ticks(xm).map(v => `<text x="${X(v).toFixed(1)}" y="267" text-anchor="middle">${num(v)}</text>`).join('') +
      ticks(ym).map(v => `<text x="41" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${num(v)}</text>`).join('') +
      `<text x="266" y="286" text-anchor="middle">${esc(T('Adults with a bachelor\'s degree'))}</text><text x="4" y="14">${esc(T('Poverty rate'))}</text></g></svg></figure>`;
  }
  function now() {
    if (S.size === 'barrio') return Th('Across {n} barrios, <b>r = {r}</b>. The direction is the same as across the municipios, r = {m}, but the match is looser.', { n: fmt(D.barrio.n), r: r2(D.barrio.r), m: r2(D.r) });
    const i = S.pick;
    return i < 0 ? Th('Across the {n} municipios, <b>r = {r}</b>.', { n: fmt(D.n), r: r2(D.r) })
      : Th('Without <b>{name}</b> ({d} with a degree, poverty rate {p}), <b>r = {w}</b>. With all {n} municipios, r = {r}.', { name: esc(NM[i]), d: pc(D.deg[i]), p: pc(D.pov[i]), w: r2(D.without[i]), n: fmt(D.n), r: r2(D.r) });
  }
  const controls = (n) => {
    const id = 'cause' + n, row = (label, html) => `<div class="lk-row"><span class="lk-lab">${esc(label)}</span>${html}</div>`;
    return row(T('Size of the area'), K.chips(id, 'size', [{ v: 'muni', label: T('Municipios') }, { v: 'barrio', label: T('Barrios') }], S.size, T('Size of the area'))) +
      (S.size === 'muni' ? row(T('Leave one out'), K.picker(id, 'pick', NM, S.pick, { label: T('Leave one out'), none: T('No municipio') })) : '');
  };

  // ---- the challenge: the municipio whose absence makes the match tighter, and one whose absence makes it looser ----
  function because(g, i) {
    const v = { name: esc(NM[i]), d: pc(D.deg[i]), p: pc(D.pov[i]), w: r2(D.without[i]), r: r2(D.r) };
    return g === 'stronger' ? Th('Without {name}, r goes from {r} to {w}. With {d} of its adults with a degree and a poverty rate of {p}, it lies away from the line of the others.', v)
      : Th('Without {name}, r goes from {r} to {w}. With {d} of its adults with a degree and a poverty rate of {p}, it lies at one end of the line and pulls r toward it.', v);
  }
  const goals = () => K.goals([
    { text: Th('Leave out one municipio so that the match gets tighter: r moves away from zero by {m} or more.', { m: r2(D.moves) }), done: S.stronger != null && because('stronger', S.stronger) },
    { text: Th('Leave out one so that the match gets looser: r moves toward zero by {m} or more.', { m: r2(D.moves) }), done: S.weaker != null && because('weaker', S.weaker) },
  ], Th('One place out of {n} can move the number. Look at the points before you trust an r, and look for the ones that stand apart.', { n: fmt(N) }));

  function draw() {
    for (const n of [1, 2]) { $('lnCauseCtl' + n).innerHTML = controls(n); $('lnCauseView' + n).innerHTML = picture(n) + `<p class="lk-now">${now()}</p>`; }
    $('lnCauseGoals').innerHTML = goals();
  }
  function act(n, kind, v, control) {
    if (kind === 'size') S.size = v; else S.pick = +v;
    let said = '';
    if (n === 2 && S.size === 'muni') for (const g of ['stronger', 'weaker']) if (S[g] == null && D.goals[g].includes(S.pick)) { S[g] = S.pick; said = T('Done.') + ' ' + K.plain(because(g, S.pick)); }
    draw();
    if (kind === 'size' || (control && control.tagName === 'SELECT')) K.focus($('lnCauseCtl' + n), kind === 'size' ? `[data-act="size"][data-v="${v}"]` : 'select');
    K.say(said || K.plain(now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, v = { r: r2(g.answer), n: fmt(D.n) };
    K.choose($('lnCauseGuess'), {
      id: 'causeGuess',
      q: Th('Take the {n} municipios: their share of adults with a bachelor\'s degree, and their poverty rate. Which r do the two have?', v),
      options: g.options.map(x => ({
        label: T('r = {r}', { r: r2(x) }), right: x === g.answer,
        why: x === g.answer ? Th('r = {r}. Where more adults have a degree, the poverty rate tends to be lower, and the points lie fairly close to a line.', v)
          : x === 0 ? Th('Zero would mean that one says nothing about the other. Here they move together: r = {r}.', v)
            : Th('That would mean that poverty is higher where more adults have a degree. It is the other way: r = {r}.', v),
      })),
    });
    const b = D.back, u = { k: fmt(b.answer), c: fmt(b.corner) };
    K.choose($('lnCauseBack'), {
      id: 'causeBack',
      q: Th('On the two-color map, find the box of the legend for municipios in the highest third of both poverty and degrees. How many municipios are in it?'),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('{k}. The box with high poverty and few degrees has {c}. A pattern can be clear and still have exceptions.', u)
          : x < b.answer ? Th('There are more in that box: {k}.', u) : Th('That is the count of another box. The box high in both has {k}.', u),
      })),
    });
    const h = D.practice.third, q = D.practice.people, [p1, p2] = K.practice('Cause');
    const opts = [
      ['ice', T('Ice cream causes drownings'), Th('Nothing in the match says so. Selling less ice cream would not make the water safer.')],
      ['heat', T('Hot weather brings more of both'), Th('On hot days more people buy ice cream, and more people swim. A third thing drives both, and they match without one causing the other.')],
      ['chance', T('It can only be chance'), Th('A match that comes back every summer has a reason. Here the reason is neither of the two.')],
    ];
    K.choose(p1, { id: 'causeP1', q: Th('Suppose that in the months when more ice cream is sold, more people drown, every year. What explains it best?'), options: opts.map(([key, label, why]) => ({ label, right: key === h.answer, why })) });
    const w = { name: esc(NM[q.i]), r: pc(q.rate), x: fmt(q.answer) };
    K.estimate(p2, {
      id: 'causeP2', answer: q.answer, within: q.within,
      q: Th('{name} has the highest poverty rate of the municipios: {r}. Of every hundred residents, about how many are not poor?', w),
      why: Th('About {x} of every hundred. The rate describes the municipio, not each person in it. To read it as true of everyone who lives there is the ecological fallacy.', w),
    });
  }

  function start() {
    $('lnCauseFig').innerHTML =
      `<p>${Th('Each point is a municipio. Choose one, in the figure or in the menu, to leave it out, and watch r. Then change the size of the area.')}</p>` +
      `<div class="lk-ctl" id="lnCauseCtl1"></div><div id="lnCauseView1"></div>` +
      `<p>${Th('None of these numbers says that a degree lowers poverty, or that poverty keeps people from a degree. Both can come from something else, such as where the jobs are.')}</p>` +
      `<p class="ln-small">${esc(T('The correlation is the one the map\'s own workbench computes, on the American Community Survey that ends in {y}. The barrios are drawn to the nearest percent.', { y: D.year }))}</p>`;
    $('lnCauseGoal').innerHTML = `<div id="lnCauseGoals"></div><div class="lk-ctl" id="lnCauseCtl2"></div><div id="lnCauseView2"></div>`;
    K.on('cause1', (kind, v, c) => act(1, kind, v, c));
    K.on('cause2', (kind, v, c) => act(2, kind, v, c));
    draw();
    questions();
    K.show('cause');
  }
  I18N.load('cause').catch(() => {}).then(() => K.ready).then(start);
})();
