/* PR Data Observatory: lesson B6 of the Learn page, "Where things concentrate": the part the visitor does (learn.html; docs/learn.md, "Lessons
   you do"; HANDOFF decision 137). Guess first, change the size of the hexagons the tourism places are counted in and mark the fullest ones
   that hold half of the places, a challenge, a question on the real map and two practice questions, built with the kit (js/learn_kit.js).
   The hexagons of each size the map offers, counted and classed by the map's own code, and every right answer are in
   js/learn_do_concentrate_data.js, computed by learn.py (learn_src/do_ask.js): nothing here is a typed number. Loaded when the lesson is opened
   (js/learn_page.js). Interface words are T() keys of the learn_do_concentrate scope (module 'concentrate'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.concentrate;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnConcentrateFig')) return;
  const Z = D.sizes, C = D.ramp.length, km = (s) => T('{a} km²', { a: fmt(s.km2) }), share = (s) => fmt(s.half / s.cells * 100, 1);
  const S = { i: D.start, mark: new Set(), tight: false, alone: false };   // the size now; whether the fullest hexagons that hold half of the places are marked; the goals reached

  // ---- the hexagons of one size, as the map lays them (pointy-topped, rows from the north): one path for each class, written once ----
  const drawn = {};
  function hexes(i) {
    if (drawn[i]) return drawn[i];
    const z = Z[i], s = z.s, dx = s * Math.sqrt(3), f = (v) => +v.toFixed(2);
    const rel = `l${f(dx / 2)} ${f(s / 2)}v${f(s)}l${f(-dx / 2)} ${f(s / 2)}l${f(-dx / 2)} ${f(-s / 2)}v${f(-s)}z`, d = Array.from({ length: 2 * C }, () => '');
    let x0 = Infinity, x1 = -Infinity;
    z.rows.forEach((row, k) => {
      const r = z.r1 - k, odd = r & 1, y = -1.5 * s * r;
      for (let j = 0; j < row.length; j++) { if (row[j] === '.') continue; const x = dx * (j + z.c0 + odd / 2); d[+row[j]] += `M${f(x)} ${f(y - s)}${rel}`; if (x < x0) x0 = x; if (x > x1) x1 = x; }
    });
    return (drawn[i] = { d, box: [x0 - dx, -1.5 * s * z.r1 - 2 * s, x1 - x0 + 2 * dx, 1.5 * s * (z.rows.length - 1) + 4 * s] });
  }
  function picture() {
    const h = hexes(S.i), on = S.mark.has('half'), w = Z[S.i].s / 6;
    const g = (k, top) => (h.d[k] ? `<path d="${h.d[k]}" fill="${top ? '#B82415' : D.ramp[k % C]}"${!top && on ? ' fill-opacity=".5"' : ''}/>` : '');
    return `<figure class="ln-fig lk-sketch"><svg viewBox="${h.box.map(v => v.toFixed(1)).join(' ')}" role="img" aria-label="${esc(T('Puerto Rico in hexagons of {a}: the darker a hexagon, the more tourism places it holds', { a: km(Z[S.i]) }))}">` +
      `<g stroke="#FFFFFF" stroke-width="${w.toFixed(2)}" stroke-linejoin="round">${Array.from({ length: C }, (_, k) => g(k, false)).join('')}${Array.from({ length: C }, (_, k) => g(k + C, on)).join('')}</g></svg></figure>`;
  }
  function now() {
    const z = Z[S.i], v = { p: fmt(z.places), c: fmt(z.cells), a: km(z), max: fmt(z.max), one: fmt(z.one), h: fmt(z.half), pct: share(z) };
    return Th('The <b>{p}</b> tourism places on the map fall in <b>{c}</b> hexagons of {a}. The fullest holds <b>{max}</b>, and {one} hold a single place.', v) +
      (S.mark.has('half') ? ' ' + Th('Half of the places are in the <b>{h}</b> fullest hexagons, shown in red: {pct}% of the hexagons.', v) : '');
  }
  const view = () => picture() + `<p class="lk-now">${now()}</p>`;
  const controls = (n) =>
    `<div class="lk-row"><span class="lk-lab">${esc(T('Size of a hexagon'))}</span>${K.chips('concentrate' + n, 'size', Z.map((z, i) => ({ v: String(i), label: km(z) })), String(S.i), T('Size of a hexagon'))}</div>` +
    `<div class="lk-row"><span class="lk-lab">${esc(T('Show in red'))}</span>${K.chips('concentrate' + n, 'mark', [{ v: 'half', label: T('The fullest hexagons that hold half of the places') }], S.mark, T('Show in red'))}</div>`;

  // ---- the challenge: two goals, each done once the figure has shown it ----
  function because(g) {
    const z = Z[D.goals[g]], b = Z[D.start];
    const v = { a: km(z), h: fmt(z.half), c: fmt(z.cells), pct: share(z), max: fmt(z.max), second: fmt(z.second), a0: km(b), m0: fmt(b.max), s0: fmt(b.second),
      others: esc(K.list(Z.filter(x => x !== z).map(x => T('{pct}% with {a}', { pct: share(x), a: km(x) })))) };
    return g === 'tight' ? Th('With hexagons of {a}, half of the places are in {h} of the {c} hexagons: {pct}%. The other sizes give {others}.', v)
      : Th('With hexagons of {a}, the fullest holds {max} places and the next {second}. With {a0}, the two fullest hold {m0} and {s0}.', v);
  }
  const goals = () => K.goals([
    { text: Th('Find the size where half of the places sit in the smallest share of the hexagons.'), done: S.tight && because('tight') },
    { text: Th('Find the size where the fullest hexagon holds at least {t} times the places of the next one.', { t: fmt(D.times) }), done: S.alone && because('alone') },
  ], Th('The places did not move. The size of the cell is a choice, and the pattern changes with it: say the size with every map of concentration.'));

  function draw() {
    for (const n of [1, 2]) { $('lnConcentrateCtl' + n).innerHTML = controls(n); $('lnConcentrateView' + n).innerHTML = view(); }
    $('lnConcentrateGoals').innerHTML = goals();
  }
  function act(n, what, v) {
    if (what === 'size') S.i = +v; else if (S.mark.has(v)) S.mark.delete(v); else S.mark.add(v);
    let said = '';
    if (n === 2) for (const g of ['tight', 'alone']) if (!S[g] && S.i === D.goals[g]) { S[g] = true; said = T('Done.') + ' ' + K.plain(because(g)); }
    draw();
    K.focus($('lnConcentrateCtl' + n), `[data-act="${what}"][data-v="${v}"]`);
    K.say(said || K.plain(now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, z = Z[D.start], v = { p: fmt(z.places), c: fmt(z.cells), a: km(z), h: fmt(z.half), pct: share(z) };
    K.choose($('lnConcentrateGuess'), {
      id: 'concentrateGuess',
      q: Th('The map counts {p} tourism places in {c} hexagons of {a}. Line the hexagons up from the fullest. How many of them hold half of all the places?', v),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{h} of the {c} hexagons, {pct}%, hold half of the places.', v)
          : x === Math.round(z.cells / 2) ? Th('That would be so if every hexagon held the same number of places. They do not: {h} hexagons hold half.', v)
            : x < g.answer ? Th('A few more than that: {h}.', v) : Th('Fewer than that: {h}, {pct}% of the hexagons.', v),
      })),
    });
    const b = D.back, o = Z[b.i], u = { a: km(o), c: fmt(o.cells), p: fmt(o.places), h: fmt(o.half) };
    K.choose($('lnConcentrateBack'), {
      id: 'concentrateBack',
      q: Th('On the map, set "Show places as" to hexagons of {a}. The note under the legend says how many hexagons hold the places. How many?', u),
      options: b.options.map(x => {
        const w = Z.find(y => y.cells === x);
        return { label: fmt(x), right: x === b.answer,
          why: x === b.answer ? Th('{c} hexagons of {a} hold the {p} places. The map and this lesson count with the same code.', u)
            : w ? Th('That is the number of hexagons of {ax}. With {a} there are {c}.', { ...u, ax: km(w) }) : Th('That many hexagons of {a} hold half of the places. All the places are in {c}.', u) };
      }),
    });
    const p = D.practice.density, q = D.practice.people, big = Z[q.i], low = Z[q.low], [p1, p2] = K.practice('Concentrate');
    const w = { a: km(z), n: fmt(z.km2), max: fmt(z.max), x: fmt(p.answer, 1) };
    K.estimate(p1, {
      id: 'concentrateP1', answer: p.answer, within: p.within, d: 1,
      q: Th('The fullest hexagon of {a} holds {max} tourism places. How many is that for each km²?', w),
      why: Th('{max} divided by {n} is {x} for each km². Every hexagon has the same area, so the fullest hexagon is also the densest.', w),
    });
    const y = { a: km(big), t: fmt(D.top), k: fmt(q.answer), a0: km(low), k0: fmt(low.people) };
    K.choose(p2, {
      id: 'concentrateP2',
      q: Th('Take the {t} hexagons of {a} with the most tourism places. How many of them are also among the {t} with the most residents?', y),
      options: q.options.map(x => ({
        label: fmt(x), right: x === q.answer,
        why: x === q.answer ? Th('{k} of the {t}. At this size the map of tourism places mostly shows where people live. With hexagons of {a0}, {k0} of the {t} are the same.', y)
          : x === low.people ? Th('That is the answer for hexagons of {a0}. With {a}, it is {k} of the {t}.', y)
            : x < q.answer ? Th('More than that: {k} of the {t}.', y) : Th('Fewer than that: {k} of the {t}.', y),
      })),
    });
  }

  function start() {
    $('lnConcentrateFig').innerHTML =
      `<p>${Th('The same tourism places, counted in hexagons of {k} sizes: the ones the map offers. Change the size and watch the pattern.', { k: fmt(Z.length) })}</p>` +
      `<div class="lk-ctl" id="lnConcentrateCtl1"></div><div id="lnConcentrateView1"></div>` +
      `<p class="ln-small">${esc(T('Counted as "Places in hexagons" counts them on the map, and shaded in the map\'s own {c} classes, each with about the same number of hexagons. Residents: the {y} Census blocks, counted in the same hexagons.', { c: fmt(C), y: D.census }))}</p>`;
    $('lnConcentrateGoal').innerHTML = `<div id="lnConcentrateGoals"></div><div class="lk-ctl" id="lnConcentrateCtl2"></div><div id="lnConcentrateView2"></div>`;
    K.on('concentrate1', (what, v) => act(1, what, v));
    K.on('concentrate2', (what, v) => act(2, what, v));
    draw();
    questions();
    K.show('concentrate');
  }
  I18N.load('concentrate').catch(() => {}).then(() => K.ready).then(start);
})();
