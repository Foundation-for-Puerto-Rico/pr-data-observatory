/* PR Data Observatory: lesson A9 of the Learn page, "The 3D view": the part the visitor does (learn.html; docs/learn.md, "Lessons you do"; HANDOFF
   decision 137, step 6). Guess first, stretch the height of a real line of ground from coast to coast and color it with the heat of its surface, a
   challenge, a question on the real 3D view and two practice questions, built with the kit (js/learn_kit.js). The heights (USGS 3DEP), the heat
   (the observatory's Surface heat layer) and every right answer are in js/learn_do_relief_data.js, computed by learn.py (learn_src/do_more.js):
   nothing here is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_relief scope
   (module 'relief'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.relief;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnReliefFig')) return;
  const X = D.exag, last = D.z.length - 1, S = { ex: X.open, at: Math.round(last / 4), color: 'one', top: null, hot: null };   // the exaggeration, the point of the line, the coloring, and the point that reached each goal
  const times = (v) => T('{n}×', { n: fmt(v, 1) }), km = (i) => T('{n} km', { n: fmt(i * D.step_km, 1) }), m = (v) => T('{n} m', { n: fmt(v) }), deg = (v) => T('{n} °C', { n: fmt(v, 1) });
  const shade = (t) => (t == null ? '#D9DCDC' : D.colors[Math.max(0, Math.min(D.colors.length - 1, Math.floor((t - D.lo) / (D.hi - D.lo) * D.colors.length)))]);

  function says() {
    const v = { x: km(S.at), z: m(D.z[S.at]), t: D.t[S.at] == null ? '' : deg(D.t[S.at]) };
    return D.t[S.at] == null ? T('{x} from the south coast: the ground is {z} high. The satellite has no heat value here.', v) : T('{x} from the south coast: the ground is {z} high, and its surface is at {t} on a summer morning.', v);
  }
  function view() {
    const W = 620, x0 = 10, base = 78, u = W / D.km, Px = (i) => x0 + i * D.step_km * u, Py = (z) => base - z / 1000 * u * S.ex;   // one scale for the two directions, times the exaggeration
    let ground = '', from = 0;
    for (let i = 1; i <= last; i++) {   // a piece of ground for each run of one color
      const c = S.color === 'heat' ? shade(D.t[i - 1]) : '#79901E', next = i < last ? (S.color === 'heat' ? shade(D.t[i]) : '#79901E') : null;
      if (next !== c) { let d = `M${Px(from).toFixed(1)} ${base}`; for (let k = from; k <= i; k++) d += `L${Px(k).toFixed(1)} ${Py(D.z[k]).toFixed(1)}`; ground += `<path d="${d}L${Px(i).toFixed(1)} ${base}Z" fill="${c}"/>`; from = i; }
    }
    const x = Px(S.at).toFixed(1), y = Py(D.z[S.at]);
    const key = S.color === 'heat' ? `<p class="ln-small">${D.colors.map((c, k) => `<span class="ln-sw" style="background:${c}"></span>` + (k === 0 ? esc(T('cooler')) + ' ' : k === D.colors.length - 1 ? esc(T('hotter')) : '')).join('')} (${esc(T('{a} to {b}', { a: deg(D.lo), b: deg(D.hi) }))})</p>` : '';
    return `<figure class="ln-fig ln-strip"><svg viewBox="0 0 640 100" role="img" aria-label="${esc(T('The ground from the south coast to the north coast, seen from the side, drawn {x} as high as it is', { x: times(S.ex) }))}">` +
      `<line x1="0" y1="${base}" x2="640" y2="${base}" stroke="#338CB3" stroke-width="1.5"/>${ground}` +
      `<line x1="${x}" y1="${(y - 22).toFixed(1)}" x2="${x}" y2="${(y - 3).toFixed(1)}" stroke="var(--tint-red-fg)" stroke-width="2"/><circle cx="${x}" cy="${y.toFixed(1)}" r="3.4" fill="var(--tint-red-fg)"/>` +
      `<g font-size="12" fill="currentColor"><text x="10" y="95">${esc(T('South coast'))}</text><text x="630" y="95" text-anchor="end">${esc(T('North coast'))}</text></g></svg></figure>${key}<p class="lk-now">${esc(says())}</p>`;
  }
  const controls = (n) => {
    const id = 'relief' + n, row = (label, html) => `<div class="lk-row"><span class="lk-lab">${esc(label)}</span>${html}</div>`;
    return row(T('Exaggeration of the height'), K.slider(id, 'ex', { min: X.min, max: X.max, step: X.step, value: S.ex, label: T('Exaggeration of the height'), text: times(S.ex) }) + `<output class="lk-val lk-ex">${esc(times(S.ex))}</output>`) +
      row(T('Point of the line'), K.slider(id, 'at', { min: 0, max: last, step: 1, value: S.at, label: T('Point of the line'), text: says() }) + `<output class="lk-val lk-at">${esc(km(S.at))}</output>`) +
      row(T('Color of the ground'), K.chips(id, 'color', [{ v: 'one', label: T('One color') }, { v: 'heat', label: T('Surface heat') }], S.color, T('Color of the ground')));
  };

  // ---- the challenge: the highest ground of the line, and a point much hotter than it ----
  const because = (g, i) => (g === 'top' ? Th('At {x} from the south coast the ground is {z} high. It is closer to the south coast than to the north, so on this line the land falls faster to the south.', { x: km(i), z: m(D.z[i]) })
    : Th('{t} here, {z} high. By the highest point the surface is at {c}. The drawing says both things at once: the height tells you where the mountain is, and the color how hot the surface is.', { t: deg(D.t[i]), z: m(D.z[i]), c: deg(D.cool) }));
  const goals = () => K.goals([
    { text: Th('Move the point to the highest ground of the line.'), done: S.top != null && because('top', S.top) },
    { text: Th('Find ground whose surface is at least {d} hotter than by the highest point. The color helps.', { d: T('{n} °C', { n: fmt(D.goals.hotter) }) }), done: S.hot != null && because('hot', S.hot) },
  ], Th('Height and color can tell two things at once. The height here is the ground, and the color is a measure on top of it.'));

  function draw(sliding) {
    for (const n of [1, 2]) {
      const box = $('lnReliefCtl' + n), set = (sel, what, text) => { const e = box.querySelector && box.querySelector(sel); if (e) { if (what) e.setAttribute(what, text); else e.textContent = text; } };
      if (sliding === n) { set('.lk-ex', null, times(S.ex)); set('.lk-at', null, km(S.at)); set('[data-act="ex"]', 'aria-valuetext', times(S.ex)); set('[data-act="at"]', 'aria-valuetext', says()); }   // the slider in the hand is not drawn again
      else box.innerHTML = controls(n);
      $('lnReliefView' + n).innerHTML = view();
    }
    $('lnReliefGoals').innerHTML = goals();
  }
  function act(n, kind, v, how) {
    if (kind === 'color') S.color = v; else S[kind] = +v;
    let said = '';
    if (n === 2 && kind === 'at') for (const g of ['top', 'hot']) if (S[g] == null && D.goals[g].includes(S.at)) { S[g] = S.at; said = T('Done.') + ' ' + K.plain(because(g, S.at)); }
    draw(how === 'input' ? n : 0);
    if (kind === 'color') K.focus($('lnReliefCtl' + n), `[data-act="color"][data-v="${v}"]`);
    if (said || kind === 'color') K.say(said || says());
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, cm = (v) => T('{n} cm', { n: fmt(v, 1) }), v = { km: T('{n} km', { n: fmt(D.km, 1) }), w: T('{n} cm', { n: fmt(g.wide) }), z: m(D.z[D.top]), a: cm(g.answer) };
    K.choose($('lnReliefGuess'), { id: 'reliefGuess',
      q: Th('From the south coast to the north coast, over the highest mountains, there are {km}. The highest ground on the way is at {z}. Draw that line {w} wide, with the same scale up and across. How high is the mountain in the drawing?', v),
      options: g.options.map(x => ({ label: cm(x), right: x === g.answer,
        why: x === g.answer ? Th('{a}. The island is far wider than it is high. That is why a 3D view often draws the ground higher than it is.', v) : Th('Less than that: {a}. From the road the mountains look high, but the island is far wider than it is high.', v) })) });
    const b = D.back, u = { a: times(b.answer) };
    K.choose($('lnReliefBack'), { id: 'reliefBack',
      q: Th('Open the 3D view. In its list of layers, open "3D scene" and look for "Terrain exaggeration". How many times higher than the truth is the ground when the view opens?'),
      options: b.options.map(x => ({ label: times(x), right: x === b.answer,
        why: x === b.answer ? Th('{a}. Enough to see the shape of the land, and close to the truth. Move the control all the way to the left to see the true height.', u)
          : x < b.answer ? Th('That is the true height. The view opens at {a}.', u) : Th('That is the most the control gives. The view opens at {a}.', u) })) });
    const h = D.practice.hill, e = D.practice.means, w = { h: m(h.m), t: times(h.times) }, [p1, p2] = K.practice('Relief');
    K.choose(p1, { id: 'reliefP1', q: Th('A hill is {h} high. You set the exaggeration to {t}. How high is the hill?', w),
      options: h.options.map(x => ({ label: m(x), right: x === h.answer,
        why: x === h.answer ? Th('{h}, as before. The exaggeration changes the drawing and never the data. Read the height in the number, not in the picture.', w)
          : x > h.answer ? Th('It is drawn that high, but the hill did not grow. It is still {h}.', w) : Th('The exaggeration does not change the hill. It is {h}.', w) })) });
    K.group(p2, { id: 'reliefP2', q: Th('In the 3D view, what tells you each of these?'),
      items: [{ key: 'terrain', label: T('How steep the land is around Jayuya') }, { key: 'columns', label: T('A number of each municipio, drawn as a column') }, { key: 'heat', label: T('The surface heat of a town center') }],
      groups: [{ key: 'ground', label: T('Height of the ground') }, { key: 'number', label: T('Height of a column') }, { key: 'color', label: T('Color') }],
      answer: e.answer, why: Th('A tall column is a large number, and not high ground. Before you read a height, ask what it stands for.') });
  }

  function start() {
    $('lnReliefFig').innerHTML = `<p>${Th('This is a real line of ground, from the sea to the sea, through the highest mountain of Puerto Rico. Stretch its height, move the point along it, and color it with the heat of its surface.')}</p>` +
      `<div class="lk-ctl" id="lnReliefCtl1"></div><div id="lnReliefView1"></div>` +
      `<p class="ln-small">${esc(T('Heights: USGS 3D Elevation Program, a point every {s} m. Heat: the observatory\'s Surface heat layer (Landsat, clear summer mornings of {a} to {b}). It is the heat of the surface, and not of the air.', { s: fmt(D.step_km * 1000), a: D.summers[0], b: D.summers[1] }))}</p>`;
    $('lnReliefGoal').innerHTML = `<div id="lnReliefGoals"></div><div class="lk-ctl" id="lnReliefCtl2"></div><div id="lnReliefView2"></div>`;
    K.on('relief1', (kind, v, c, how) => act(1, kind, v, how));
    K.on('relief2', (kind, v, c, how) => act(2, kind, v, how));
    draw(0);
    questions();
    K.show('relief');
  }
  I18N.load('relief').catch(() => {}).then(() => K.ready).then(start);
})();
