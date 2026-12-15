/* PR Data Observatory: lesson B4 of the Learn page, "How to get there": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, set the minutes of a walk from the plaza of Ponce and compare the walk with the ring of the same
   distance, in shape and in residents, a challenge, a question on the real map and two practice questions, built with the kit
   (js/learn_kit.js). Each walk as the Walking time tool traces it, its residents, the ring beside it and every right answer are in
   js/learn_do_network_data.js, computed by learn.py (learn_src/do_ask.js): nothing here is a typed number. Loaded when the lesson is opened
   (js/learn_page.js). Interface words are T() keys of the learn_do_network scope (module 'network'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.network;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnNetworkFig')) return;
  const W = D.steps, LAST = W[W.length - 1];
  const dist = (m) => (m >= 1000 ? T('{n} km', { n: fmt(m / 1000, m % 1000 ? 1 : 0) }) : T('{n} m', { n: fmt(m) }));
  const mins = (s) => T('{n} minutes', { n: fmt(s.min) }), pct = (s) => fmt(s.residents / s.ring_residents * 100);
  const S = { i: D.start, low: false, promise: false };   // the walk now; the goals reached

  // ---- the walk as the tool traces it (rows of cells), inside the ring of the same distance; the widest ring fills the drawing ----
  const shape = W.map(s => { let d = ''; for (let k = 0; k < s.rects.length; k += 4) d += `M${s.rects[k]} ${s.rects[k + 1]}H${s.rects[k + 2]}V${s.rects[k + 3]}H${s.rects[k]}Z`; return d; });
  function picture() {
    const s = W[S.i], [cx, cy] = D.at, top = LAST.m / D.cell + 3, r = s.m / D.cell;
    return `<figure class="ln-fig lk-sketch lk-narrow"><svg viewBox="${(cx - top).toFixed(1)} ${(cy - top).toFixed(1)} ${(2 * top).toFixed(1)} ${(2 * top).toFixed(1)}" role="img" aria-label="${esc(T('The area a walk of {min} reaches along the roads, inside the ring of {d}', { min: mins(s), d: dist(s.m) }))}">` +
      `<rect x="${(cx - top).toFixed(1)}" y="${(cy - top).toFixed(1)}" width="${(2 * top).toFixed(1)}" height="${(2 * top).toFixed(1)}" fill="#F4F4F2"/>` +
      `<circle cx="${cx}" cy="${cy}" r="${r.toFixed(1)}" fill="#BDE0F2" fill-opacity=".6" stroke="#338CB3" stroke-width=".8"/><path d="${shape[S.i]}" fill="#205D7B"/>` +
      `<circle cx="${cx}" cy="${cy}" r="2.2" fill="#FF4D38" stroke="#FFFFFF" stroke-width=".8"/></svg></figure>`;
  }
  const now = () => { const s = W[S.i]; return Th('In <b>{min}</b> ({d}) the walk along mapped roads reaches about <b>{r}</b> residents. The ring of {d} holds {rr}. The walk reaches <b>{pct}%</b> of them.', { min: esc(mins(s)), d: dist(s.m), r: fmt(s.residents), rr: fmt(s.ring_residents), pct: pct(s) }); };
  function view(n) {
    const s = W[S.i];
    const pair = (a, b, d) => `<li class="ln-row ln-b"><span class="ln-name">${esc(T('Ring'))}</span><span class="ln-track"><span class="ln-bar" style="width:100%"></span></span><span class="ln-num">${fmt(a, d)}</span></li>` +
      `<li class="ln-row ln-a"><span class="ln-name">${esc(T('Walk'))}</span><span class="ln-track"><span class="ln-bar" style="width:${Math.max(1, Math.round(b / a * 100))}%"></span></span><span class="ln-num">${fmt(b, d)}</span></li>`;
    const tr = (x, i) => `<tr${i === S.i ? ' class="ln-on"' : ''}><th scope="row">${esc(mins(x))}</th><td>${esc(dist(x.m))}</td><td>${fmt(x.residents)}</td><td>${fmt(x.ring_residents)}</td><td>${fmt(x.km2, 1)}</td><td>${fmt(x.ring_km2, 1)}</td></tr>`;
    return picture() + `<p class="lk-now">${now()}</p>` + (n === 1 ?
      `<p class="ln-cap">${esc(T('Residents'))}</p><ol class="ln-bars ln-pair">${pair(s.ring_residents, s.residents, 0)}</ol><p class="ln-cap">${esc(T('Area, km²'))}</p><ol class="ln-bars ln-pair">${pair(s.ring_km2, s.km2, 1)}</ol>` +
      `<table class="ln-table"><caption>${esc(T('Every walk, beside the ring of the same distance'))}</caption>` +
      `<thead><tr><th scope="col">${esc(T('Walk'))}</th><th scope="col">${esc(T('Distance'))}</th><th scope="col">${esc(T('Residents, walk'))}</th><th scope="col">${esc(T('Residents, ring'))}</th><th scope="col">${esc(T('km², walk'))}</th><th scope="col">${esc(T('km², ring'))}</th></tr></thead>` +
      `<tbody>${W.map(tr).join('')}</tbody></table>` : '');
  }
  const controls = (n) => `<div class="lk-row"><span class="lk-lab">${esc(T('Minutes of the walk'))}</span>${K.chips('network' + n, 'walk', W.map((s, i) => ({ v: String(i), label: mins(s) })), String(S.i), T('Minutes of the walk'))}</div>`;

  // ---- the challenge: two goals, each done once the figure has shown it ----
  function because(g) {
    const s = W[D.goals[g]], b = W[D.start];
    const v = { min: esc(mins(s)), pct: pct(s), k: fmt(W.length), r: fmt(s.residents), rr: fmt(s.ring_residents), d0: dist(b.m), rr0: fmt(b.ring_residents), min0: esc(mins(b)) };
    return g === 'low' ? Th('In {min} the walk reaches {r} of the {rr} residents of its ring: {pct}%, the smallest share of the {k} walks.', v)
      : Th('It takes {min}: the walk reaches {r} residents. In a straight line, {rr0} live within {d0}, the distance of a walk of {min0}.', v);
  }
  const goals = () => { const b = W[D.start]; return K.goals([
    { text: Th('Find the walk that reaches the smallest share of the residents of its ring.'), done: S.low && because('low') },
    { text: Th('The ring of {d} holds {rr} residents. Find the shortest walk that reaches at least as many.', { d: dist(b.m), rr: fmt(b.ring_residents) }), done: S.promise && because('promise') },
  ], Th('A ring says who lives near. A walk says who can arrive. Along the roads, the same distance reaches fewer people.')); };

  function draw() {
    for (const n of [1, 2]) { $('lnNetworkCtl' + n).innerHTML = controls(n); $('lnNetworkView' + n).innerHTML = view(n); }
    $('lnNetworkGoals').innerHTML = goals();
  }
  function act(n, v) {
    S.i = +v;
    let said = '';
    if (n === 2) for (const g of ['low', 'promise']) if (!S[g] && S.i === D.goals[g]) { S[g] = true; said = T('Done.') + ' ' + K.plain(because(g)); }
    draw();
    K.focus($('lnNetworkCtl' + n), `[data-v="${S.i}"]`);
    K.say(said || K.plain(now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, s = W[g.i], v = { d: dist(s.m), min: esc(mins(s)), r: fmt(s.residents), rr: fmt(s.ring_residents), pct: pct(s) };
    K.choose($('lnNetworkGuess'), {
      id: 'networkGuess',
      q: Th('The ring of {d} around the plaza of {muni} holds {rr} residents. A person walks {d} in {min}. How many residents does a walk of {min} along the roads reach?', { ...v, muni: esc(D.municipality) }),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{r}: {pct}% of the residents of the ring. Streets turn, so {d} along the roads ends before the edge of the ring.', v)
          : x === s.ring_residents ? Th('Only if every street ran straight out from the plaza. The walk reaches {r}.', v) : Th('More than that: the walk reaches {r}, {pct}% of the residents of the ring.', v),
      })),
    });
    const b = D.back, o = W[b.i], u = { min: esc(mins(o)), d: dist(o.m), r: fmt(o.residents) };
    K.choose($('lnNetworkBack'), {
      id: 'networkBack',
      q: Th('Open Walking time, choose {min} and press "Use the center of the map". Which number is the residents of the summary closest to?', u),
      options: b.options.map(x => {
        const w = W.find(y => y.residents === x);
        return { label: fmt(x), right: x === b.answer,
          why: x === b.answer ? Th('About {r}. The summary can differ by several percent: a walk changes when its start moves a few meters.', u)
            : w ? Th('That is the walk of {mx}. The walk of {min} reaches about {r}.', { ...u, mx: esc(mins(w)) }) : Th('That is the ring of {d}, in a straight line. The walk reaches about {r}.', u) };
      }),
    });
    const l = $('lnWalkTry'); if (l) l.href = `index.html#c=${D.lat},${D.lng},15&mt=b:study:saWalkH`;
    const p = D.practice.share, q = D.practice.larger, ps = W[p.i], [p1, p2] = K.practice('Network');
    const w = { min: esc(mins(ps)), r: fmt(ps.residents), rr: fmt(ps.ring_residents), p: fmt(p.answer) };
    K.estimate(p1, {
      id: 'networkP1', answer: p.answer, within: p.within,
      q: Th('A walk of {min} reaches {r} residents. The ring of the same distance holds {rr}. About what percent of the ring\'s residents does the walk reach?', w),
      why: Th('{r} divided by {rr} is about {p}%.', w),
    });
    const z = { min: esc(mins(LAST)), a: fmt(LAST.km2, 1), b: fmt(LAST.ring_km2, 1), k: fmt(W.length) };
    const ways = [['streets', T('Yes, where there are many streets'), Th('More streets fill the ring better and never pass it. Here the walk of {min} covers {a} km² of a ring of {b} km².', z)],
      ['no', T('No, never'), Th('A straight line is the shortest way, so every point a walk reaches is inside the ring. Each of the {k} walks of this lesson covers less land than its ring.', z)],
      ['flat', T('Yes, on flat land'), Th('Flat or steep, a walk cannot go farther than a straight line of the same length.', z)]];
    K.choose(p2, {
      id: 'networkP2',
      q: Th('Can the area a walk reaches be larger than the ring of the same distance?'),
      options: ways.map(([key, label, why]) => ({ label, right: key === q.answer, why })),
    });
  }

  function start() {
    $('lnNetworkFig').innerHTML =
      `<p>${Th('A walk from <b>{place}</b>, in {muni}, at {kmh} km an hour. The dark shape is what the walk reaches along the roads. The circle is the ring of the same distance.', { place: esc(D.place), muni: esc(D.municipality), kmh: fmt(D.mpm * 60 / 1000, 1) })}</p>` +
      `<div class="lk-ctl" id="lnNetworkCtl1"></div><div id="lnNetworkView1"></div>` +
      `<p class="ln-small">${esc(T('Traced as the Walking time tool traces it, on the mapped roads, in cells of {c} m; residents of the {y} Census blocks whose point falls inside.', { c: fmt(D.cell), y: D.census }))}</p>`;
    $('lnNetworkGoal').innerHTML = `<div id="lnNetworkGoals"></div><div class="lk-ctl" id="lnNetworkCtl2"></div><div id="lnNetworkView2"></div>`;
    K.on('network1', (what, v) => act(1, v));
    K.on('network2', (what, v) => act(2, v));
    draw();
    questions();
    K.show('network');
  }
  I18N.load('network').catch(() => {}).then(() => K.ready).then(start);
})();
