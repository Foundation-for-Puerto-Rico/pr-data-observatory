/* PR Data Observatory: lesson B9 of the Learn page, "Change over time": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137, step 6). Guess first, compare the jobs of one year with the average of five, choose two windows and see the years they share, a
   challenge, a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The jobs of every year (BLS QCEW) and
   every right answer are in js/learn_do_years_data.js, computed by learn.py (learn_src/do_more.js): nothing here is a typed number; the average of five
   years is worked out from those values. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_years
   scope (module 'years'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.years;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnYearsFig')) return;
  const NM = D.names, Y = D.years, W = D.window, last = Y.length - 1, first = W - 1, A = '#E0803A', B = '#8B6BBE';   // the two windows' colors
  const S = { p: D.pr, a: D.start[0], b: D.start[1], apart: null, both: null };   // the place, the last year of each window (as an index), and what reached each goal
  const at = (k) => D.jobs[S.p][k], mean = (p, k) => (k < first ? null : D.jobs[p].slice(k - W + 1, k + 1).reduce((t, v) => t + v, 0) / W);
  const change = (now, was) => +(100 * (now / was - 1)).toFixed(1), span = (k) => `${Y[k - W + 1]}-${Y[k]}`, shared = () => Math.max(0, W - Math.abs(S.a - S.b));
  const moved = (v) => (v < 0 ? T('{n}% fewer', { n: fmt(-v, 1) }) : T('{n}% more', { n: fmt(v, 1) })), pct = (v) => (v > 0 ? '+' : v < 0 ? '−' : '') + T('{n}%', { n: fmt(Math.abs(v), 1) });

  function reads(k) {
    const v = { y: Y[k], j: fmt(at(k)), w: span(k), m: fmt(Math.round(mean(S.p, k))) };
    if (k === first) return Th('<b>{y}:</b> {j} jobs. The average of {w} is {m}.', v);
    return Th('<b>{y}:</b> {j} jobs ({c} in a year). The average of {w} is {m} ({d} from the window before).', { ...v, c: pct(change(at(k), at(k - 1))), d: pct(change(mean(S.p, k), mean(S.p, k - 1))) });
  }
  function overlap() {
    const s = shared(), a = Math.min(S.a, S.b), b = Math.max(S.a, S.b);
    if (!s) return Th('{a} and {b} share no year. Their difference is change.', { a: span(a), b: span(b) });
    if (s === W) return Th('The two windows are the same.');
    return Th('{a} and {b} share {s} of their {w} years ({y}). Much of what they say is the same.', { a: span(a), b: span(b), s: fmt(s), w: fmt(W), y: K.list(Y.slice(b - W + 1, a + 1).map(String)) });
  }
  function view() {
    const js = D.jobs[S.p], lo = Math.min(...js), hi = Math.max(...js), pad = (hi - lo) * .12 || 1, X = (k) => 66 + k / last * 420, P = (v) => 196 - (v - lo + pad) / (hi - lo + 2 * pad) * 172;
    const line = (pts, style) => `<polyline points="${pts.map(([k, v]) => `${X(k).toFixed(1)},${P(v).toFixed(1)}`).join(' ')}" fill="none" ${style}/>`;
    const bar = (k, y, c) => `<rect x="${(X(k - W + 1) - 8).toFixed(1)}" y="${y}" width="${(X(k) - X(k - W + 1) + 16).toFixed(1)}" height="12" rx="3" fill="${c}"/>`;
    const avg = Y.map((_, k) => [k, mean(S.p, k)]).filter(x => x[1] != null);
    return `<figure class="ln-fig ln-strip"><svg viewBox="0 0 500 262" role="img" aria-label="${esc(T('{name}: jobs each year, and the average of the five years that end in each year. Under the chart, the years of the two windows.', { name: NM[S.p] }))}">` +
      `<g stroke="currentColor"><line x1="58" y1="200" x2="494" y2="200"/></g>${line(js.map((v, k) => [k, v]), 'stroke="var(--color-primary-dark)" stroke-width="2.5"')}${line(avg, 'stroke="var(--tint-red-fg)" stroke-width="2.5" stroke-dasharray="6 4"')}` +
      js.map((v, k) => `<circle cx="${X(k).toFixed(1)}" cy="${P(v).toFixed(1)}" r="3.4" fill="var(--color-primary-dark)"><title>${esc(T('{y}: {n} jobs', { y: Y[k], n: fmt(v) }))}</title></circle>`).join('') + avg.map(([k, v]) => `<circle cx="${X(k).toFixed(1)}" cy="${P(v).toFixed(1)}" r="3" fill="var(--tint-red-fg)"/>`).join('') +
      `<g font-size="11.5" fill="currentColor"><text x="54" y="${(P(hi) + 4).toFixed(1)}" text-anchor="end">${fmt(hi)}</text><text x="54" y="${(P(lo) + 4).toFixed(1)}" text-anchor="end">${fmt(lo)}</text>` + Y.map((y, k) => `<text x="${X(k).toFixed(1)}" y="216" text-anchor="middle">${y}</text>`).join('') + `</g>${bar(S.a, 224, A)}${bar(S.b, 242, B)}</svg></figure>` +
      `<p class="ln-small"><span class="ln-sw" style="background:var(--color-primary-dark)"></span>${esc(T('Each year'))} <span class="ln-sw" style="background:var(--tint-red-fg)"></span>${esc(T('Average of the five years that end in it'))} <span class="ln-sw" style="background:${A}"></span>${esc(T('First window'))} <span class="ln-sw" style="background:${B}"></span>${esc(T('Second window'))}</p>` +
      `<p class="lk-now">${reads(S.a)}</p><p class="lk-now">${overlap()}</p>`;
  }
  const text = (k) => T('{w}, ends in {y}', { w: span(k), y: Y[k] });
  const controls = (n) => { const id = 'years' + n, row = (label, html) => `<div class="lk-row"><span class="lk-lab">${esc(label)}</span>${html}</div>`;
    const slide = (act, k, label) => row(label, K.slider(id, act, { min: first, max: last, step: 1, value: k, label, text: text(k) }) + `<output class="lk-val lk-${act}">${esc(span(k))}</output>`);
    return row(T('Place'), K.picker(id, 'p', NM, S.p, { label: T('Place') })) + slide('a', S.a, T('First window')) + slide('b', S.b, T('Second window')); };

  // ---- the challenge: two windows with no year in common, and a year that fell while its window rose ----
  function because(g, x) {
    if (g === 'apart') return Th('{a} and {b} have no year in common. Two windows that end one year apart share all their years but one, so most of their answers are the same.', { a: span(x[0]), b: span(x[1]) });
    const [p, k] = x, v = { name: NM[p], y: Y[k], c: pct(change(D.jobs[p][k], D.jobs[p][k - 1])), d: pct(change(mean(p, k), mean(p, k - 1))) };
    return Th('{name}, {y}: the jobs changed {c} in the year, and {d} in the average of five. The window is slow to show what is new.', v);
  }
  const goals = () => K.goals([
    { text: Th('Set two windows that share no year.'), done: S.apart && because('apart', S.apart) },
    { text: Th('Find a place and a year where the jobs fell by {f}% or more while the average of five years went up. Choose the place, and move the first window.', { f: fmt(D.fall) }), done: S.both && because('both', S.both) },
  ], Th('One year is quick to show a change, and easy to misread. Five years are steady, and late.'));

  function draw(sliding) {
    for (const n of [1, 2]) {
      const box = $('lnYearsCtl' + n), q = (s) => (box.querySelector ? box.querySelector(s) : null);
      if (sliding === n) for (const k of ['a', 'b']) { const o = q('.lk-' + k), r = q(`[data-act="${k}"]`); if (o) o.textContent = span(S[k]); if (r) r.setAttribute('aria-valuetext', text(S[k])); }   // the slider in the hand is not drawn again
      else box.innerHTML = controls(n);
      $('lnYearsView' + n).innerHTML = view();
    }
    $('lnYearsGoals').innerHTML = goals();
  }
  function act(n, kind, v, control, how) {
    S[kind] = +v;
    const said = [];
    if (n === 2 && !S.apart && shared() === 0) { S.apart = [Math.min(S.a, S.b), Math.max(S.a, S.b)]; said.push(because('apart', S.apart)); }
    if (n === 2 && !S.both && D.goals.both.some(([p, y]) => p === S.p && y === Y[S.a])) { S.both = [S.p, S.a]; said.push(because('both', S.both)); }
    draw(how === 'input' ? n : 0);
    if (control && control.tagName === 'SELECT') K.focus($('lnYearsCtl' + n), 'select');
    if (said.length) K.say(T('Done.') + ' ' + said.map(K.plain).join(' ')); else if (how !== 'input') K.say(K.plain(reads(S.a)));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, v = { y: g.year, f: moved(g.fell), a: moved(g.answer) };
    K.choose($('lnYearsGuess'), { id: 'yearsGuess',
      q: Th('In {y}, Puerto Rico had {f} jobs than the year before. Now take the average of the five years that end in {y}, and compare it with the average of the five years that end one year earlier. How does it change?', v),
      options: g.options.map(x => ({ label: moved(x), right: x === g.answer,
        why: x === g.answer ? Th('{a}. Four of the five years are the same in both averages, so one bad year moves the average little.', v)
          : x < g.answer ? Th('That is the change of the year alone. The average moves less: {a}.', v) : Th('It does go down, but little: {a}.', v) })) });
    const b = D.back, u = { a: b.answer, x: b.ends[0], y: b.ends[1] };
    K.choose($('lnYearsBack'), { id: 'yearsBack',
      q: Th('The real map has two datasets: jobs, and the poverty rate. Look at the timeline under the map. Which year does it show for both?'),
      options: b.options.map(x => ({ label: String(x), right: x === b.answer,
        why: x === b.answer ? Th('{a}. The jobs run to {x} and the poverty rate to {y}. The map shows the last year that both have, so it never puts two different years under one label.', u)
          : x > b.answer ? Th('Only the jobs have that year. The poverty rate ends in {y}, so the map shows {a}.', u) : Th('Both have that year, but it is not the last one: {a}.', u) })) });
    const p = D.practice.apart, s = D.practice.shock, [p1, p2] = K.practice('Years'), w = { of: p.of, a: p.answer, w: fmt(W) };
    K.choose(p1, { id: 'yearsP1', q: Th('You want to know if the poverty rate changed. The newest survey window is {of}. Which window should you compare it with?', w),
      options: p.options.map(x => ({ label: x, right: x === p.answer,
        why: x === p.answer ? Th('{a} shares no year with {of}. It is the newest window that does not.', w) : Th('It shares years with {of}, so part of the two answers is the same. Use {a}.', w) })) });
    K.estimate(p2, { id: 'yearsP2', answer: s.answer, within: s.within, q: Th('A storm closes many businesses for one year, and they all open again the next. How many of the windows of {w} years include the year of the storm?', w),
      why: Th('{w}. The year enters the windows as their last year, and leaves after it has been their first. A single event stays in the averages for {w} windows.', w) });
  }

  function start() {
    $('lnYearsFig').innerHTML = `<p>${Th('The solid line is the jobs of each year. The dashed line is the average of the five years that end in it, as a survey window works. Move the two windows, or choose another place.')}</p>` +
      `<div class="lk-ctl" id="lnYearsCtl1"></div><div id="lnYearsView1"></div>` +
      `<p class="ln-small">${esc(T('Source: US Bureau of Labor Statistics, Quarterly Census of Employment and Wages: jobs by the municipio of the workplace, average of each year. The chart does not start at zero, so that small changes can be seen.'))}</p>`;
    $('lnYearsGoal').innerHTML = `<div id="lnYearsGoals"></div><div class="lk-ctl" id="lnYearsCtl2"></div><div id="lnYearsView2"></div>`;
    K.on('years1', (kind, v, c, how) => act(1, kind, v, c, how));
    K.on('years2', (kind, v, c, how) => act(2, kind, v, c, how));
    draw(0);
    questions();
    K.show('years');
  }
  I18N.load('years').catch(() => {}).then(() => K.ready).then(start);
})();
