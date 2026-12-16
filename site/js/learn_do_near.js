/* PR Data Observatory: lesson B3 of the Learn page, "What is near": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, move the distance of a ring around the plaza of Ponce and watch what it holds, a challenge, a question
   on the real map and two practice questions, built with the kit (js/learn_kit.js). The places around the plaza, what the ring of each
   distance holds, counted as the Area around a point tool counts, and every right answer are in js/learn_do_near_data.js, computed by learn.py
   (learn_src/do_ask.js): nothing here is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys
   of the learn_do_near scope (module 'near'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.near;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnNearFig')) return;
  const R = D.rings, LAST = R[R.length - 1], C = D.w / 2;
  const dist = (m) => (m >= 1000 ? T('{n} km', { n: fmt(m / 1000, m % 1000 ? 1 : 0) }) : T('{n} m', { n: fmt(m) }));
  const S = { i: D.start, places: false, residents: false };   // the ring now; the goals reached
  // each place's distance from the plaza, in units of the drawing: what is inside the ring is drawn stronger
  const far = []; for (let k = 0; k < D.pts.length; k += 2) far.push(Math.hypot(D.pts[k] - C, D.pts[k + 1] - C));

  function now() {
    const r = R[S.i], b = R[D.start], t = r.m / b.m, x = t * t, dec = (n) => (Number.isInteger(n) ? 0 : Number.isInteger(n * 10) ? 1 : 2);   // the area of a ring grows with the square of its distance
    const v = { d: dist(r.m), p: fmt(r.places), r: fmt(r.residents), a: fmt(r.km2, 1), b: dist(b.m), t: fmt(t, dec(t)), x: fmt(x, dec(x)) };
    return S.i === D.start ? Th('Within <b>{d}</b> of the plaza: <b>{p}</b> tourism places and about <b>{r}</b> residents, on {a} km².', v)
      : Th('Within <b>{d}</b> of the plaza: <b>{p}</b> tourism places and about <b>{r}</b> residents, on {a} km². The distance is {t} times that of the {b} ring, and the area {x} times.', v);
  }
  function view(n) {
    const r = R[S.i], rad = r.m * D.u; let inside = '', outside = '';
    for (let k = 0; k < far.length; k++) { const c = `<circle cx="${D.pts[2 * k]}" cy="${D.pts[2 * k + 1]}" r="2.2"/>`; if (far[k] <= rad) inside += c; else outside += c; }
    const svg = `<figure class="ln-fig lk-sketch lk-narrow"><svg viewBox="0 0 ${D.w} ${D.w}" role="img" aria-label="${esc(T('The tourism places around the plaza, with a ring of {d}', { d: dist(r.m) }))}">` +
      `<rect width="${D.w}" height="${D.w}" fill="#F4F4F2"/><circle cx="${C}" cy="${C}" r="${(LAST.m * D.u).toFixed(1)}" fill="none" stroke="#2A2E2E" stroke-opacity=".35" stroke-dasharray="4 4"/>` +
      `<circle cx="${C}" cy="${C}" r="${rad.toFixed(1)}" fill="#BDE0F2" fill-opacity=".7" stroke="#338CB3" stroke-width="2"/>` +
      `<g fill="#2A2E2E" fill-opacity=".3">${outside}</g><g fill="#205D7B">${inside}</g>` +
      `<line x1="${C}" y1="${C}" x2="${(C + rad).toFixed(1)}" y2="${C}" stroke="#205D7B" stroke-width="1.5"/><circle cx="${C}" cy="${C}" r="5.5" fill="#FF4D38" stroke="#FFFFFF" stroke-width="2"/></svg></figure>`;
    const tr = (x, i) => `<tr${i === S.i ? ' class="ln-on"' : ''}><th scope="row">${esc(dist(x.m))}</th><td>${fmt(x.places)}</td><td>${fmt(x.residents)}</td><td>${fmt(x.km2, 1)}</td></tr>`;
    return svg + `<p class="lk-now">${now()}</p>` + (n === 1 ? `<table class="ln-table"><caption>${esc(T('Every distance, in a straight line from the plaza'))}</caption>` +
      `<thead><tr><th scope="col">${esc(T('Distance'))}</th><th scope="col">${esc(T('Tourism places'))}</th><th scope="col">${esc(T('Residents'))}</th><th scope="col">${esc(T('Area, km²'))}</th></tr></thead><tbody>${R.map(tr).join('')}</tbody></table>` : '');
  }
  const range = () => `<div class="lk-row"><span class="lk-lab">${esc(T('Distance of the ring'))}</span>` +
    K.slider('near1', 'ring', { min: 0, max: R.length - 1, step: 1, value: S.i, label: T('Distance of the ring'), text: dist(R[S.i].m) }) + `<output class="lk-val lk-from">${esc(dist(R[S.i].m))}</output></div>`;
  const chips = () => `<div class="lk-row"><span class="lk-lab">${esc(T('Distance of the ring'))}</span>${K.chips('near2', 'ring', R.map((r, i) => ({ v: String(i), label: dist(r.m) })), String(S.i), T('Distance of the ring'))}</div>`;

  // ---- the challenge: two goals, each done once the figure has shown it ----
  function because(g) {
    const r = R[D.goals[g]], v = { d: dist(r.m), max: dist(LAST.m), p: fmt(r.places), P: fmt(LAST.places), r: fmt(r.residents), R: fmt(LAST.residents), pa: fmt(r.km2 / LAST.km2 * 100) };
    return g === 'places' ? Th('At {d} the ring holds {p} of the {P} tourism places within {max}: more than half of them, on {pa}% of the area.', v)
      : Th('At {d} the ring holds {r} of the {R} residents within {max}: more than half, on {pa}% of the area. The places gather around the plaza. The residents live farther out.', v);
  }
  const goals = () => K.goals([
    { text: Th('Find the shortest distance that holds more than half of the tourism places within {max}.', { max: dist(LAST.m) }), done: S.places && because('places') },
    { text: Th('Find the shortest distance that holds more than half of the residents within {max}.', { max: dist(LAST.m) }), done: S.residents && because('residents') },
  ], Th('The same ring answers two questions differently. What is near depends on what you count.'));

  function draw(sliding) {
    const box = $('lnNearCtl1');
    if (sliding) { const out = box.querySelector && box.querySelector('.lk-from'), r = box.querySelector && box.querySelector('.lk-range'), x = dist(R[S.i].m); if (out) out.textContent = x; if (r) r.setAttribute('aria-valuetext', x); }   // the slider in use stays in place
    else box.innerHTML = range();
    $('lnNearCtl2').innerHTML = chips();
    for (const n of [1, 2]) $('lnNearView' + n).innerHTML = view(n);
    $('lnNearGoals').innerHTML = goals();
  }
  function act(n, v, how) {
    S.i = +v;
    let said = '';
    if (n === 2) for (const g of ['places', 'residents']) if (!S[g] && S.i === D.goals[g]) { S[g] = true; said = T('Done.') + ' ' + K.plain(because(g)); }
    draw(how === 'input');
    if (n === 2) K.focus($('lnNearCtl2'), `[data-v="${S.i}"]`);
    K.say(said || K.plain(now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, a = R[g.a], b = R[g.b], t = b.m / a.m;
    const v = { a: dist(a.m), b: dist(b.m), ka: fmt(a.km2, 1), kb: fmt(b.km2, 1), x: fmt(g.answer), t: fmt(t), muni: esc(D.municipality) };
    K.choose($('lnNearGuess'), {
      id: 'nearGuess',
      q: Th('A ring of {a} around the plaza of {muni} covers {ka} km². A ring of {b}, {t} times as far, covers how many times that area?', v),
      options: g.options.map(x => ({
        label: T('{x} times', { x: fmt(x) }), right: x === g.answer,
        why: x === g.answer ? Th('{x} times: {kb} km² against {ka}. The area grows with the square of the distance: {t} times {t}.', v)
          : x < g.answer ? Th('More than that. The ring grows in every direction at once, so the area grows faster than the distance.', v) : Th('Not that fast. The area grows with the square of the distance: {t} times {t}.', v),
      })),
    });
    const k = D.back, r = R[k.i], u = { d: dist(r.m), r: fmt(r.residents), y: D.census };
    K.choose($('lnNearBack'), {
      id: 'nearBack',
      q: Th('Open Area around a point, press "Use the center of the map" and choose {d}. How many residents does the summary give?', u),
      options: k.options.map(x => {
        const o = R[D.tool.find(i => R[i].residents === x)];
        return { label: fmt(x), right: x === k.answer,
          why: x === k.answer ? Th('The ring of {d} holds {r} residents. The tool counts the {y} Census blocks whose point is inside the ring, as this lesson does.', u)
            : Th('That is the ring of {dx}. The ring of {d} holds {r}.', { ...u, dx: dist(o.m) }) };
      }),
    });
    const at = `c=${D.lat},${D.lng},16`, l1 = $('lnNearTry'), l2 = $('lnNearRings');
    if (l1) l1.href = `index.html#${at}&l=places&mt=b:study:saAroundH`;
    if (l2) l2.href = `index.html#${at}&l=stops,rings`;
    const p = D.practice.triple, q = D.practice.bridge, [p1, p2] = K.practice('Near');
    const pa = R[p.a], pb = R[p.b], n = pb.m / pa.m, w = { a: dist(pa.m), b: dist(pb.m), ka: fmt(pa.km2, 1), kb: fmt(p.answer, 1), t: fmt(n), tt: fmt(n * n) };
    K.estimate(p1, {
      id: 'nearP1', answer: p.answer, within: p.within, d: 1,
      q: Th('A ring of {a} covers {ka} km². About how many km² does a ring of {b}, {t} times as far, cover?', w),
      why: Th('{t} times the distance gives {tt} times the area: {kb} km².', w),
    });
    const z = { d: dist(R[q.i].m), ring: fmt(q.ring), walk: fmt(q.walk), min: fmt(q.minutes), y: D.census };
    const ways = [['line', T('Roads are longer than a straight line'), Th('A ring measures in a straight line. Along the roads, {d} ends sooner: the walk reaches {walk} of the {ring} residents of the ring.', z)],
      ['other', T('The walk counts other residents'), Th('Both count the same {y} Census blocks, each by its point. Only the area changes.', z)],
      ['twice', T('The ring counts some residents twice'), Th('Each block is counted once, by its point. The ring holds more because it covers more land.', z)]];
    K.choose(p2, {
      id: 'nearP2',
      q: Th('The ring of {d} around the plaza holds {ring} residents. A walk of {min} minutes, the same {d} along the roads, reaches {walk}. Why fewer?', z),
      options: ways.map(([key, label, why]) => ({ label, right: key === q.answer, why })),
    });
  }

  function start() {
    $('lnNearFig').innerHTML =
      `<p>${Th('Around <b>{place}</b>, in {muni}. Each point is a tourism place. Move the distance of the ring.', { place: esc(D.place), muni: esc(D.municipality) })}</p>` +
      `<div class="lk-ctl" id="lnNearCtl1"></div><div id="lnNearView1"></div>` +
      `<p class="ln-small">${esc(T('Counted as the Area around a point tool counts them: every listed tourism place that has a point, and the residents of the {y} Census blocks whose point falls inside the ring.', { y: D.census }))}</p>`;
    $('lnNearGoal').innerHTML = `<div id="lnNearGoals"></div><div class="lk-ctl" id="lnNearCtl2"></div><div id="lnNearView2"></div>`;
    K.on('near1', (what, v, c, how) => act(1, v, how));
    K.on('near2', (what, v) => act(2, v));
    draw();
    questions();
    K.show('near');
  }
  I18N.load('near').catch(() => {}).then(() => K.ready).then(start);
})();
