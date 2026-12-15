/* PR Data Observatory: lesson B5 of the Learn page, "Between measurements": the part the visitor does (learn.html; docs/learn.md, "Lessons you
   do"; HANDOFF decision 137). Guess first, pick a municipio and see the rain gauges nearest to its middle and how far they are, a challenge, a
   question on the real map and two practice questions, built with the kit (js/learn_kit.js). No surface is drawn between the gauges
   (HANDOFF decision 93 (c)): the gauges are points, and a municipio shows only its nearest ones.
   This is the one lesson whose answers are not all in its data file. The rain gauges are a file that an automated rebuild writes
   (data/rain_gauges.geojson), so a figure built ahead would go stale: this script reads the layer's own file when the lesson is opened and
   works out the distances here, by the rules js/learn_do_between_data.js gives it (learn_src/do_ask.js). Nothing here is a typed number.
   Nothing is stored and nothing is sent. Interface words are T() keys of the learn_do_between scope (module 'between'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.between, M = window.LEARN_MAP;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !M || !$('lnBetweenFig')) return;
  const NM = D.names, N = NM.length, km1 = (x) => fmt(x, 1);
  const flat = (a, b) => Math.hypot((a[0] - b[0]) * 111.32 * Math.cos(a[1] * Math.PI / 180), (a[1] - b[1]) * 110.574);   // km, on the flat projection of the map's tools
  const S = { pick: -1, far: null, close: null };   // the municipio followed; the goals reached (the municipio that reached each)
  let G = [], NEAR = [], RANK = [], ORDER = [], stats = null;   // the gauges; each municipio's nearest gauges; its place by the distance to the nearest (1 = farthest)

  function read(fc) {
    G = fc.features.map(f => ({ at: f.geometry && f.geometry.coordinates, name: (f.properties && f.properties.name) || '' })).filter(g => Array.isArray(g.at) && isFinite(g.at[0]) && isFinite(g.at[1]));
    if (G.length <= D.nearest) throw new Error('too few rain gauges');
    NEAR = D.mid.map(m => G.map((g, j) => [flat(m, g.at), j]).sort((p, q) => p[0] - q[0]).slice(0, D.nearest));
    ORDER = NM.map((_, i) => i).sort((p, q) => NEAR[q][0][0] - NEAR[p][0][0] || (NM[p] < NM[q] ? -1 : 1));
    ORDER.forEach((i, k) => { RANK[i] = k + 1; });
    const apart = G.map((a, i) => Math.min(...G.filter((_, j) => j !== i).map(b => flat(a.at, b.at)))).sort((x, y) => x - y);
    stats = { n: G.length, per: D.land_km2 / G.length, median: apart.length % 2 ? apart[(apart.length - 1) / 2] : (apart[apart.length / 2 - 1] + apart[apart.length / 2]) / 2, max: apart[apart.length - 1] };
  }
  const gauge = (i, k) => G[NEAR[i][k][1]];

  // ---- the small map: the municipios, the gauges as points and, for the municipio followed, a line to each of its nearest gauges ----
  function view(n) {
    const P = D.proj, xy = (c) => Core.minimap.point(P, c[1], c[0]).map(v => v.toFixed(1)), i = S.pick;
    const lines = i < 0 ? '' : `<g stroke="#B82415" stroke-width="1.4" fill="none">${NEAR[i].map(([, j]) => { const a = xy(D.mid[i]), b = xy(G[j].at); return `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}"/>`; }).join('')}</g>`;
    const dots = `<g fill="#205D7B" stroke="#FFFFFF">${G.map(g => { const p = xy(g.at); return `<circle cx="${p[0]}" cy="${p[1]}" r="1.5"/>`; }).join('')}</g>`;
    const map = K.map('between' + n, M, NM.map((_, k) => (k === i ? '#F6C9A8' : '#E3E6E6')), { label: T('The municipios of Puerto Rico with the {n} rain gauges as points. Choose a municipio to see the gauges nearest to its middle.', { n: fmt(G.length) }), titles: NM, picked: i })
      .replace('</svg>', lines + dots + '</svg>');
    const rows = i < 0 ? '' : `<table class="ln-table"><caption>${esc(T('The {k} rain gauges nearest to the middle of {name}', { k: fmt(D.nearest), name: NM[i] }))}</caption>` +
      `<thead><tr><th scope="col">${esc(T('Rain gauge'))}</th><th scope="col">${esc(T('Distance, km'))}</th></tr></thead><tbody>` +
      NEAR[i].map(([d, j]) => `<tr><th scope="row">${esc(G[j].name)}</th><td>${km1(d)}</td></tr>`).join('') + `</tbody></table>`;
    return map + `<p class="lk-now">${now()}</p>` + (n === 1 ? rows : '');
  }
  function now() {
    const i = S.pick;
    if (i < 0) return Th('<b>{n}</b> rain gauges for {km2} km² of land: one for every <b>{per}</b> km². From a gauge, the nearest other gauge is {med} km away (the median). The most isolated gauge is {max} km from any other.',
      { n: fmt(stats.n), km2: fmt(D.land_km2), per: fmt(stats.per), med: km1(stats.median), max: km1(stats.max) });
    return Th('<b>{name}</b>: the gauge nearest to its middle is {g}, <b>{km} km</b> away. Of the {n} municipios it is number {r}, counted from the one farthest from a gauge.',
      { name: esc(NM[i]), g: esc(gauge(i, 0).name), km: km1(NEAR[i][0][0]), n: fmt(N), r: fmt(RANK[i]) });
  }
  const controls = (n) => `<div class="lk-row"><span class="lk-lab">${esc(T('Choose a municipio'))}</span>${K.picker('between' + n, 'pick', NM, S.pick, { label: T('Choose a municipio'), none: T('No municipio') })}</div>`;

  // ---- the challenge: two municipios to find, one far from every gauge and one with a gauge close by ----
  const GOALS = [['far', (i) => RANK[i] <= D.far], ['close', (i) => RANK[i] > N - D.far]];
  function because(g, i) {
    const v = { name: esc(NM[i]), g: esc(gauge(i, 0).name), km: km1(NEAR[i][0][0]), g2: esc(gauge(i, 1).name), km2: km1(NEAR[i][1][0]), r: fmt(RANK[i]), n: fmt(N) };
    return g === 'far' ? Th('{name}: the nearest gauge, {g}, is {km} km from its middle. It is number {r} of the {n} municipios, counted from the farthest. A rainfall value for {name} would come from far away.', v)
      : Th('{name}: {g} is {km} km from its middle. The next gauge, {g2}, is {km2} km away. Even here, one gauge speaks for the land around it.', v);
  }
  const goals = () => K.goals([
    { text: Th('Find one of the {f} municipios whose middle is farthest from any rain gauge.', { f: fmt(D.far) }), done: S.far != null && because('far', S.far) },
    { text: Th('Find one of the {f} municipios whose middle is nearest to a rain gauge.', { f: fmt(D.far) }), done: S.close != null && because('close', S.close) },
  ], Th('Between two gauges nobody measured. The observatory draws its gauges as points and paints no surface between them.'));

  function draw() {
    for (const n of [1, 2]) { $('lnBetweenCtl' + n).innerHTML = controls(n); $('lnBetweenView' + n).innerHTML = view(n); }
    $('lnBetweenGoals').innerHTML = goals();
  }
  function act(n, v, control) {
    S.pick = +v;
    let said = '';
    if (n === 2 && S.pick >= 0) for (const [g, met] of GOALS) if (S[g] == null && met(S.pick)) { S[g] = S.pick; said = T('Done.') + ' ' + K.plain(because(g, S.pick)); }
    draw();
    if (control && control.tagName === 'SELECT') K.focus($('lnBetweenCtl' + n), 'select');   // a choice made in the menu keeps the keyboard there
    K.say(said || K.plain(now()));
  }

  // ---- the questions that need the gauges ----
  function asked() {
    const far = ORDER[0], near = ORDER[N - 1], mid = ORDER[Math.floor(N / 2)];
    const v = (i) => ({ name: esc(NM[i]), g: esc(gauge(i, 0).name), km: km1(NEAR[i][0][0]), n: fmt(N), far: esc(NM[far]), fkm: km1(NEAR[far][0][0]) });
    K.choose($('lnBetweenGuess'), {
      id: 'betweenGuess',
      q: Th('The map has {k} rain gauges. In which of these municipios is the middle farthest from any gauge?', { k: fmt(G.length) }),
      options: [far, mid, near].sort((p, q) => (NM[p] < NM[q] ? -1 : 1)).map(i => ({
        label: NM[i], right: i === far,
        why: i === far ? Th('{name}: the gauge nearest to its middle, {g}, is {km} km away. No other of the {n} municipios is farther from a gauge.', v(i))
          : Th('{name} has a gauge, {g}, {km} km from its middle. In {far} the nearest is {fkm} km away.', v(i)),
      })),
    });
    K.choose($('lnBetweenBack'), {
      id: 'betweenBack',
      q: Th('On the map, turn on the stations and then Slope. Zoom in on the land between two gauges. Which layer has a value there?'),
      options: [['rain', T('The rain gauges'), Th('A gauge has a value only where it stands. There are {k} of them, and the land between two has none.', { k: fmt(G.length) })],
        ['slope', T('Slope'), Th('Slope is worked out from heights measured in every cell, so it has a value everywhere. The {k} gauges have values only where they stand.', { k: fmt(G.length) })],
        ['both', T('Both'), Th('Only Slope. Between two gauges the map shows nothing for rain, because nobody measured there.')]].map(([key, label, why]) => ({ label, right: key === D.back.answer, why })),
    });
  }
  // ---- the two practice questions, which need only what the build knows ----
  function practice() {
    const c = D.practice.cells, t = D.practice.trust, [p1, p2] = K.practice('Between');
    const w = { m: fmt(D.cell_m), mm: fmt(1e6), c: fmt(D.cell_m * D.cell_m), a: fmt(c.answer) };
    K.estimate(p1, {
      id: 'betweenP1', answer: c.answer, within: c.within,
      q: Th('Surface heat has a measured value in every cell of {m} m. About how many cells cover one km²?', w),
      why: Th('One km² is {mm} m². A cell of {m} m covers {c} m². {mm} divided by {c} is about {a}.', w),
    });
    const z = { cells: fmt(t.cells) };
    const ways = [['every', T('The height was measured in every small cell'), Th('A contour only joins measured heights. Surface heat is a layer of the same kind: {cells} cells, each with its own measurement. A rainfall surface would fill the space between a few gauges.', z)],
      ['thin', T('Contour lines are drawn thinner'), Th('How a line is drawn does not change what was measured under it.', z)],
      ['change', T('Rain changes and height does not'), Th('True, and still not the reason. A surface is weak where few measurements lie under it, whatever it shows.', z)]];
    K.choose(p2, {
      id: 'betweenP2',
      q: Th('Why can contour lines be trusted more than a rainfall surface?'),
      options: ways.map(([key, label, why]) => ({ label, right: key === t.answer, why })),
    });
  }

  function start() {
    const fig = $('lnBetweenFig');
    fig.innerHTML = `<p class="ln-small">${esc(T('Reading the rain gauges…'))}</p>`;
    practice();
    K.show('between');
    return fetchJson('data/rain_gauges.geojson').then((fc) => {   // common.js: tried again once when a download fails
      read(fc);
      fig.innerHTML =
        `<p>${Th('Each point is a rain gauge. Choose a municipio, on the map or in the menu, to see the {k} gauges nearest to its middle.', { k: fmt(D.nearest) })}</p>` +
        `<div class="lk-ctl" id="lnBetweenCtl1"></div><div id="lnBetweenView1"></div>` +
        `<p class="ln-small">${esc(T('The gauges are read from the layer\'s own file as you open this lesson, so the count is today\'s. The middle of a municipio is the center of the box around its outline. Distances are in a straight line.'))}</p>`;
      $('lnBetweenGoal').innerHTML = `<div id="lnBetweenGoals"></div><div class="lk-ctl" id="lnBetweenCtl2"></div><div id="lnBetweenView2"></div>`;
      K.on('between1', (what, v, c) => act(1, v, c));
      K.on('between2', (what, v, c) => act(2, v, c));
      draw();
      asked();
    }).catch(() => {   // without the gauges the lesson keeps its text, its map links and its practice questions
      fig.innerHTML = `<p class="ln-small">${esc(T('The rain gauges could not be read. Check your connection and open the lesson again.'))}</p>`;
      for (const id of ['lnBetweenGuess', 'lnBetweenGoal', 'lnBetweenBack']) { const p = $(id) && $(id).closest ? $(id).closest('.ln-part') : null; if (p) p.hidden = true; }
    });
  }
  I18N.load('between').catch(() => {}).then(() => K.ready).then(start);
})();
