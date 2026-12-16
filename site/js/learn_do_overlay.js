/* PR Data Observatory: lesson B2 of the Learn page, "What overlaps": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, put the flood hazard area and the protected areas over the tourism places of a real piece of the map and
   count the places inside one, either or both, a challenge, a question on the real map and two practice questions, built with the kit
   (js/learn_kit.js). The piece, its outlines, its places with the layers each one is inside, and every right answer are in
   js/learn_do_overlay_data.js, computed by learn.py (learn_src/do_ask.js) with the map's own point-in-polygon test: nothing here is a typed
   number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_overlay scope (module 'overlay'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.overlay;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnOverlayFig')) return;
  const I = D.inside, N = D.n, pc = (k, of) => fmt(k / of * 100, 1);
  const S = { on: new Set(), mode: 'either', both: false, either: false };   // the layers that are on; how two layers count; the goals reached
  const name = () => ({ flood: T('Flood hazard area'), prot: T('Protected areas') });
  const two = () => S.on.has('flood') && S.on.has('prot');
  // which of the four groups of places are inside what is on
  const hit = () => ({ none: false, flood: S.on.has('flood') && !(two() && S.mode === 'both'), prot: S.on.has('prot') && !(two() && S.mode === 'both'), both: S.on.size > 0 });
  const count = () => (two() ? (S.mode === 'both' ? I.both : I.either) : S.on.has('flood') ? I.flood : S.on.has('prot') ? I.prot : 0);

  function now() {
    const v = { n: fmt(N), k: fmt(count()), p: pc(count(), N), a: fmt(I.flood), b: fmt(I.prot), c: fmt(I.both), muni: esc(D.at.municipality), km: fmt(D.at.km, 1) };
    if (!S.on.size) return Th('This piece of {muni} is {km} km wide and holds <b>{n}</b> tourism places. Turn a layer on to see which ones it holds.', v);
    if (!two()) return S.on.has('flood') ? Th('<b>{k}</b> of the {n} places are inside the flood hazard area: {p}%.', v) : Th('<b>{k}</b> of the {n} places are inside a protected area: {p}%.', v);
    return S.mode === 'both' ? Th('<b>{k}</b> of the {n} places are inside both layers at once: {p}%.', v)
      : Th('<b>{k}</b> of the {n} places are inside at least one of the two layers: {p}%. That is fewer than {a} plus {b}, because {c} places are inside both.', v);
  }
  let dots = null;   // the places are many: each group is written once
  function view() {
    if (!dots) dots = Object.fromEntries(Object.keys(D.pts).map(g => { const p = D.pts[g]; let s = ''; for (let i = 0; i < p.length; i += 2) s += `<circle cx="${p[i]}" cy="${p[i + 1]}" r="2.6"/>`; return [g, s]; }));
    const h = hit(), any = S.on.size > 0;
    const group = (g) => `<g ${h[g] ? 'fill="#B82415" stroke="#FFFFFF" stroke-width=".7"' : `fill="#2A2E2E" fill-opacity="${any ? '.28' : '.6'}"`}>${dots[g]}</g>`;
    return `<figure class="ln-fig lk-sketch"><svg viewBox="0 0 ${D.w} ${D.h}" role="img" aria-label="${esc(T('A piece of the map of {muni}: its tourism places as points, with the layers that are on drawn under them', { muni: D.at.municipality }))}">` +
      `<rect width="${D.w}" height="${D.h}" fill="#F4F4F2"/>` +
      (S.on.has('flood') ? `<path d="${D.d.flood}" fill="#1F5F8B" fill-opacity=".38" stroke="#1F5F8B" stroke-width=".8" fill-rule="evenodd"/>` : '') +
      (S.on.has('prot') ? `<path d="${D.d.prot}" fill="#3D8B37" fill-opacity=".34" stroke="#2C6B28" stroke-width=".8" fill-rule="evenodd"/>` : '') +
      ['none', 'flood', 'prot', 'both'].filter(g => !h[g]).map(group).join('') + ['flood', 'prot', 'both'].filter(g => h[g]).map(group).join('') +
      `</svg></figure><p class="lk-now">${now()}</p>`;
  }
  const controls = (n) =>
    `<div class="lk-row"><span class="lk-lab">${esc(T('Layers over the places'))}</span>${K.chips('overlay' + n, 'layer', ['flood', 'prot'].map(k => ({ v: k, label: name()[k] })), S.on, T('Layers over the places'))}</div>` +
    (two() ? `<div class="lk-row"><span class="lk-lab">${esc(T('Count the places inside'))}</span>${K.chips('overlay' + n, 'mode', [{ v: 'either', label: T('At least one layer') }, { v: 'both', label: T('Both layers') }], S.mode, T('Count the places inside'))}</div>` : '');

  // ---- the challenge: two goals, each done once the figure has shown it ----
  const because = (g) => {
    const v = { a: fmt(I.flood), b: fmt(I.prot), c: fmt(I.both), e: fmt(I.either), n: fmt(N) };
    return g === 'both' ? Th('{c} of the {n} places are inside the two layers at once. Each of them is counted in the {a} of the flood hazard area and again in the {b} of the protected areas.', v)
      : Th('{e} places: {a} in the flood hazard area plus {b} in a protected area, less the {c} that both hold. Added without that step, {c} places would be counted twice.', v);
  };
  const goals = () => K.goals([
    { text: Th('Turn both layers on and count the places inside both at once.'), done: S.both && because('both') },
    { text: Th('Then count the places inside at least one of the two.'), done: S.either && because('either') },
  ], Th('"Inside both" and "inside at least one" are two questions with two counts. An overlay answers the one you ask.'));

  function draw() {
    for (const n of [1, 2]) { $('lnOverlayCtl' + n).innerHTML = controls(n); $('lnOverlayView' + n).innerHTML = view(); }
    $('lnOverlayGoals').innerHTML = goals();
  }
  function act(n, what, v) {
    if (what === 'layer') { if (S.on.has(v)) S.on.delete(v); else S.on.add(v); } else S.mode = v;
    let said = '';
    if (n === 2 && two()) { const g = S.mode; if (!S[g] && (g === 'both' || S.both)) { S[g] = true; said = T('Done.') + ' ' + K.plain(because(g)); } }
    draw();
    K.focus($('lnOverlayCtl' + n), `[data-act="${what}"][data-v="${v}"]`);
    K.say(said || K.plain(now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, L = D.island, v = { n: fmt(N), k: fmt(I.flood), p: pc(I.flood, N), ip: fmt(L.pct, 1), muni: esc(D.at.municipality), km: fmt(D.at.km, 1) };
    K.choose($('lnOverlayGuess'), {
      id: 'overlayGuess',
      q: Th('A piece of {muni}, {km} km wide, holds {n} tourism places. How many are inside the flood hazard area that FEMA maps?', v),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{k} of the {n} places: {p}%. In all of Puerto Rico the share is {ip}%.', v)
          : x < g.answer ? Th('More than that. Turn the layer on in the figure below and see the count.', v) : Th('Fewer than that. Turn the layer on in the figure below and see the count.', v),
      })),
    });
    const b = D.back, u = { name: esc(b.barrio), muni: esc(b.municipality), t: fmt(b.places), k: fmt(b.inside), o: fmt(b.answer) };
    K.choose($('lnOverlayBack'), {
      id: 'overlayBack',
      q: Th('On the map, click the barrio {name}, in {muni}, on land the flood layer does not cover. Its box gives its tourism places and how many are in the flood hazard area. How many are outside it?', u),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('The box gives {t} tourism places and {k} in the flood hazard area: {o} are outside. Outside the line does not mean out of danger.', u)
          : x === b.places ? Th('That is every tourism place of {name}. {k} of them are inside.', u)
            : x === b.inside ? Th('Those are the places inside. The rest of the {t} are outside.', u) : Th('That is the count of the piece in the figure. The box of {name} gives {t} places and {k} inside.', u),
      })),
    });
    const a = $('lnOverlayTry'); if (a && b.at) a.href = `index.html#c=${b.at[0]},${b.at[1]},14&l=places,flood,barrios`;
    const s = D.practice.share, t = D.practice.two, [p1, p2] = K.practice('Overlay');
    const w = { name: esc(s.name), a: fmt(s.inside), b: fmt(s.places), p: fmt(s.answer) };
    K.estimate(p1, {
      id: 'overlayP1', answer: s.answer, within: s.within,
      q: Th('{name} has {a} of its {b} tourism places inside the flood hazard area. About what percent is that?', w),
      why: Th('{a} divided by {b} is about {p}%: the largest share of any municipio.', w),
    });
    const y = { a: esc(t.a.name), ai: fmt(t.a.inside), ap: fmt(t.a.places), apct: fmt(t.a.pct, 1), b: esc(t.b.name), bi: fmt(t.b.inside), bp: fmt(t.b.places), bpct: fmt(t.b.pct, 1) };
    const ways = [['a', t.a.name, Th('By share, yes: {apct}% against {bpct}%. By count, {b} has more places inside: {bi} against {ai}.', y)],
      ['b', t.b.name, Th('By count, yes: {bi} places against {ai}. By share, {a} is ahead: {apct}% against {bpct}%.', y)],
      ['each', T('Each one, in a different way'), Th('{a} has the larger share, {apct}% against {bpct}%. {b} has more places inside, {bi} against {ai}. Read the share and the count together.', y)]];
    K.choose(p2, {
      id: 'overlayP2',
      q: Th('{a} has {ai} of its {ap} tourism places in the flood hazard area. {b} has {bi} of its {bp}. Which has more of its tourism in the flood hazard area?', y),
      options: ways.map(([key, label, why]) => ({ label, right: key === t.answer, why })),
    });
  }

  function start() {
    const L = D.island;
    $('lnOverlayFig').innerHTML =
      `<p>${Th('A real piece of {muni}, with its tourism places as points. Put a layer under them: the places inside turn red.', { muni: esc(D.at.municipality) })}</p>` +
      `<div class="lk-ctl" id="lnOverlayCtl1"></div><div id="lnOverlayView1"></div>` +
      `<p class="ln-small">${esc(T('Each place is a point, and the test is the map\'s own: is the point inside the outline? Flood hazard area: FEMA\'s Special Flood Hazard Area. Protected areas: the ones the observatory counts places in, without their buffer zones. The build counts with FEMA\'s full outlines and the map draws them simplified: across Puerto Rico, {m} of {d} places change sides between the two.', { m: fmt(L.moved), d: fmt(L.drawn) }))}</p>`;
    $('lnOverlayGoal').innerHTML = `<div id="lnOverlayGoals"></div><div class="lk-ctl" id="lnOverlayCtl2"></div><div id="lnOverlayView2"></div>`;
    K.on('overlay1', (what, v) => act(1, what, v));
    K.on('overlay2', (what, v) => act(2, what, v));
    draw();
    questions();
    K.show('overlay');
  }
  I18N.load('overlay').catch(() => {}).then(() => K.ready).then(start);
})();
