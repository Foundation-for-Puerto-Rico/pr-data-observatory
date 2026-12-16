/* PR Data Observatory: lesson A8 of the Learn page, "Two datasets on one map": the part the visitor does (learn.html; docs/learn.md, "Lessons you
   do"; HANDOFF decision 137, step 6). Guess first, choose a box of the nine-box legend and see its municipios on the map or as points, a challenge, a
   question on the real map and two practice questions, built with the kit (js/learn_kit.js). The box of each municipio, as the map cuts them, and every
   right answer are in js/learn_do_pair_data.js, computed by learn.py (learn_src/do_more.js): nothing here is a typed number. Loaded when the lesson is
   opened (js/learn_page.js). Interface words are T() keys of the learn_do_pair scope (module 'pair'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.pair, M = window.LEARN_MAP;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !M || !$('lnPairFig')) return;
  const NM = D.names, N = NM.length, G = D.side, usd = (v) => T('${n}', { n: fmt(v) }), pc = (v) => T('{n}%', { n: fmt(v, 1) });
  const S = { view: 'map', box: -1, pick: -1, seen: new Set(), full: null, both: null };   // the drawing, the box and the municipio chosen, the boxes opened, and what reached each goal
  const level = () => [T('low'), T('middle'), T('high')];
  const words = (k) => T('Rent: {a}. Empty homes: {b}.', { a: level()[k % G], b: level()[Math.floor(k / G)] });
  const members = (k) => NM.filter((_, i) => D.box[i] === k);
  const says = (i) => T('{name}: median rent {a}, {b} of the homes empty.', { name: NM[i], a: usd(D.a[i]), b: pc(D.b[i]) });
  const dark = (c) => { const [r, g, b] = [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)); return r * .299 + g * .587 + b * .114 < 140; };
  const shown = (i) => S.box < 0 || D.box[i] === S.box;

  function legend(n) {
    const cell = (k) => { const c = D.grid[k], open = S.seen.has(k); return `<button type="button" class="lk-box" data-lk="pair${n}" data-act="box" data-v="${k}" style="background:${c};color:${dark(c) ? '#FFFFFF' : '#2A2E2E'}" aria-pressed="${S.box === k}" aria-label="${esc(words(k))}">${open ? fmt(D.n[k]) : '?'}</button>`; };
    let rows = '';
    for (let b = G - 1; b >= 0; b--) rows += `<span class="lk-side">${esc(level()[b])}</span>` + Array.from({ length: G }, (_, a) => cell(b * G + a)).join('');
    return `<div class="lk-legend"><div><p class="ln-small">${esc(T('Across: the median rent. Up: the share of homes that are empty.'))}</p>` +
      `<div class="lk-grid" style="grid-template-columns:auto repeat(${G},56px)" role="group" aria-label="${esc(T('The legend of the two datasets: a box for each pair of groups'))}">${rows}<span></span>${level().map(l => `<span class="lk-foot">${esc(l)}</span>`).join('')}</div></div>` +
      `<p class="lk-now">${now()}</p></div>`;
  }
  function now() {
    if (S.box < 0) return Th('Select a box to see how many municipios it holds, and which.');
    const list = members(S.box);
    return Th('<b>{words}</b> Municipios in this box ({n}): {list}.', { words: words(S.box), n: fmt(list.length), list: K.list(list) });
  }
  function dots(n) {
    const lo = Math.floor(Math.min(...D.a) / 100) * 100, hi = Math.ceil(Math.max(...D.a) / 100) * 100, top = Math.ceil(Math.max(...D.b) / 10) * 10;
    const X = (v) => 46 + (v - lo) / (hi - lo) * 440, Y = (v) => 250 - v / top * 222, steps = (a, b, s) => Array.from({ length: Math.round((b - a) / s) + 1 }, (_, i) => a + i * s);
    const line = (x1, y1, x2, y2) => `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}"/>`;
    return `<figure class="ln-fig ln-strip lk-dots" data-lk-map="pair${n}"><svg viewBox="0 0 500 292" role="img" aria-label="${esc(T('The {n} municipios as points: the median rent across, the share of empty homes up. The dashed lines are the limits of the three groups of each.', { n: fmt(N) }))}">` +
      `<g stroke="currentColor">${line(46, 250, 486, 250)}${line(46, 250, 46, 28)}</g><g stroke="currentColor" stroke-dasharray="4 3" opacity=".6">` +
      D.lim.a.map(v => line(X(v), 28, X(v), 250)).join('') + D.lim.b.map(v => line(46, Y(v), 486, Y(v))).join('') + `</g>` +
      NM.map((_, i) => `<circle data-i="${i}" cx="${X(D.a[i]).toFixed(1)}" cy="${Y(D.b[i]).toFixed(1)}" r="5.5" fill="${D.grid[D.box[i]]}" stroke="${i === S.pick ? '#B82415' : '#2A2E2E'}" stroke-width="${i === S.pick ? 2.5 : .8}" opacity="${shown(i) ? 1 : .18}"><title>${esc(says(i))}</title></circle>`).join('') +
      `<g font-size="12" fill="currentColor">` + steps(lo, hi, 100).map(v => `<text x="${X(v).toFixed(1)}" y="267" text-anchor="middle">${esc(usd(v))}</text>`).join('') + steps(0, top, 20).map(v => `<text x="41" y="${(Y(v) + 4).toFixed(1)}" text-anchor="end">${esc(T('{n}%', { n: fmt(v) }))}</text>`).join('') +
      `<text x="266" y="286" text-anchor="middle">${esc(T('Median rent'))}</text><text x="4" y="14">${esc(T('Homes that are empty'))}</text></g></svg></figure>`;
  }
  function view(n) {
    const drawn = S.view === 'dots' ? dots(n) : K.map('pair' + n, M, NM.map((_, i) => (shown(i) ? D.grid[D.box[i]] : '#EEF0F0')), {
      label: T('The municipios shaded by two datasets: the color of the box each is in. Choose one to read it.'), titles: NM.map((_, i) => says(i)), picked: S.pick });
    return drawn + (S.pick >= 0 ? `<p class="lk-follow">${esc(says(S.pick))} ${esc(words(D.box[S.pick]))}</p>` : '') + legend(n);
  }
  const controls = (n) => { const id = 'pair' + n, row = (label, html) => `<div class="lk-row"><span class="lk-lab">${esc(label)}</span>${html}</div>`;
    return row(T('Show the municipios as'), K.chips(id, 'view', [{ v: 'map', label: T('A map') }, { v: 'dots', label: T('Points') }], S.view, T('Show the municipios as'))) +
      row(T('Choose a municipio'), K.picker(id, 'pick', NM, S.pick, { label: T('Choose a municipio'), none: T('No municipio') })); };

  // ---- the challenge: the fullest box, and a municipio high in both ----
  const because = (g, x) => (g === 'full' ? Th('{words} It holds {n} municipios, more than any other box. The dots of this box are at one corner of the cloud of points.', { words: words(x), n: fmt(D.n[x]) })
    : Th('{name} is in the highest third of both: median rent {a}, {b} of the homes empty.', { name: NM[x], a: usd(D.a[x]), b: pc(D.b[x]) }));
  const goals = () => K.goals([
    { text: Th('Find the box that holds the most municipios.'), done: S.full != null && because('full', S.full) },
    { text: Th('Find a municipio where both the rent and the share of empty homes are high. Choose it on the map or in the menu.'), done: S.both != null && because('both', S.both) },
  ], Th('The legend is a small table. Read it by its corners first: high in both, low in both, and high in only one.'));

  function draw() {
    for (const n of [1, 2]) { $('lnPairCtl' + n).innerHTML = controls(n); $('lnPairView' + n).innerHTML = view(n); }
    $('lnPairGoals').innerHTML = goals();
  }
  function act(n, kind, v, control) {
    if (kind === 'view') S.view = v; else if (kind === 'box') { S.box = S.box === +v ? -1 : +v; S.seen.add(+v); } else S.pick = +v;
    let said = '';
    if (n === 2 && S.full == null && kind === 'box' && S.box === D.goals.full) { S.full = S.box; said = T('Done.') + ' ' + K.plain(because('full', S.box)); }
    if (n === 2 && S.both == null && kind === 'pick' && S.pick >= 0 && D.box[S.pick] === D.goals.both) { S.both = S.pick; said = T('Done.') + ' ' + K.plain(because('both', S.pick)); }
    draw();
    if (kind === 'box') K.focus($('lnPairView' + n), `[data-act="box"][data-v="${v}"]`);
    else if (kind === 'view' || (control && control.tagName === 'SELECT')) K.focus($('lnPairCtl' + n), kind === 'view' ? `[data-act="view"][data-v="${v}"]` : 'select');
    K.say(said || (kind === 'pick' && S.pick >= 0 ? says(S.pick) + ' ' + words(D.box[S.pick]) : K.plain(now())));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, w = { n: fmt(N), k: fmt(G * G), x: fmt(g.answer) };
    K.estimate($('lnPairGuess'), { id: 'pairGuess', answer: g.answer, within: g.within,
      q: Th('The map cuts the rent into low, middle and high, with about the same number of municipios in each, and does the same with empty homes. If the two had nothing to do with each other, about how many of the {n} municipios would you expect in each of the {k} boxes?', w),
      why: Th('{n} municipios in {k} boxes: about {x} in each. A box with many more, or many fewer, is the sign that the two go together.', w) });
    const b = D.back, u = { k: fmt(b.answer) };
    K.choose($('lnPairBack'), { id: 'pairBack',
      q: Th('On the real map, look at the legend. How many municipios are in the box that is high in both?'),
      options: b.options.map(x => ({ label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('{k}. It is the darkest box, at the top right of the legend. Select it on the map to see their names.', u) : Th('That is the count of another corner. The box high in both is at the top right, and it has {k}.', u) })) });
    const d = D.practice.dots, r = D.practice.raise, [p1, p2] = K.practice('Pair');
    const opts = [
      ['up', T('A cloud that rises to the right'), Th('That is what you would see if the fullest boxes were low in both and high in both. Here they are the other two corners.')],
      ['down', T('A cloud that falls to the right'), Th('Yes. Many municipios with a high rent have few empty homes, and the reverse. The cloud falls, but loosely: r = {r}. Every box has some municipios in it.', { r: fmt(D.r, 2) })],
      ['flat', T('A cloud with no direction'), Th('Then the boxes would hold about the same number each. Two opposite corners hold more than the others.')],
    ];
    K.choose(p1, { id: 'pairP1', q: Th('The two fullest boxes are high rent with few empty homes, and low rent with many. Now think of the same municipios as points, with the rent across and the empty homes up. What do you see?'),
      options: opts.map(([key, label, why]) => ({ label, right: key === d.answer, why })) });
    const more = [
      ['none', T('Not one municipio'), Th('Not one. Each limit rises by the same {x}, so every municipio keeps its place in the order. "High" means high among the municipios, and not high for the people who pay.', { x: usd(r.by) })],
      ['some', T('Only those near a limit'), Th('The limits are not fixed amounts. They rise with the rents, by the same {x}.', { x: usd(r.by) })],
      ['all', T('All of them'), Th('The boxes compare the municipios with each other. If all rise the same, the comparison does not change.')],
    ];
    K.choose(p2, { id: 'pairP2', q: Th('Suppose that the median rent rises by {x} in every municipio. How many municipios change box?', { x: usd(r.by) }), options: more.map(([key, label, why]) => ({ label, right: key === r.answer, why })) });
  }

  function start() {
    $('lnPairFig').innerHTML = `<p>${Th('Each municipio has one color, for two numbers at once. Select a box of the legend: the map keeps only its municipios. Then show them as points: each box is a piece of the same drawing.')}</p>` +
      `<div class="lk-ctl" id="lnPairCtl1"></div><div id="lnPairView1"></div>` +
      `<p class="ln-small">${esc(T('Source: American Community Survey, {w}. The rent includes the basic utilities. An empty home can be for rent, for sale, for vacations or left unused. The limits are the ones the map uses.', { w: D.window }))}</p>`;
    $('lnPairGoal').innerHTML = `<div id="lnPairGoals"></div><div class="lk-ctl" id="lnPairCtl2"></div><div id="lnPairView2"></div>`;
    K.on('pair1', (kind, v, c) => act(1, kind, v, c));
    K.on('pair2', (kind, v, c) => act(2, kind, v, c));
    draw();
    questions();
    K.show('pair');
  }
  I18N.load('pair').catch(() => {}).then(() => K.ready).then(start);
})();
