/* PR Data Observatory: lesson A7 of the Learn page, "Several layers at once": the part the visitor does (learn.html; docs/learn.md, "Lessons
   you do"; HANDOFF decision 137). Guess first, add three datasets to one map one at a time (a color, a second color that makes the grid of
   nine, circles), click a box of the nine-box legend to see its municipios, a challenge, a question on the real map and two practice
   questions, built with the kit (js/learn_kit.js). The values, the groups of each dataset (cut as the map cuts a grid), the map's own colors,
   the count of every box and every right answer are in js/learn_do_stack_data.js, computed by learn.py (learn_src/do_read.js): nothing here
   is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_stack scope (module
   'stack'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.stack, M = window.LEARN_MAP;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !M || !$('lnStackFig')) return;
  const NM = D.names, N = NM.length, G = D.grid.length, A = (i) => +D.a[i], B = (i) => +D.b[i];
  // the figure as it starts: one color. box: the box of the legend picked, as 'b:a'. solid: the circles filled. full, empty: the goals reached
  const S = { on: new Set(['pov']), box: '', solid: false, full: null, empty: null };
  const both = () => S.on.has('pov') && S.on.has('deg');
  const level = () => [T('low'), T('middle'), T('high')];
  const words = (b, a) => T('Degrees: {b} group. Poverty: {a} group.', { b: level()[b], a: level()[a] });
  const inBox = (key) => { const [b, a] = key.split(':').map(Number); return NM.map((_, i) => i).filter(i => B(i) === b && A(i) === a); };
  const dark = (hex) => (parseInt(hex.slice(1, 3), 16) * 299 + parseInt(hex.slice(3, 5), 16) * 587 + parseInt(hex.slice(5, 7), 16) * 114) / 1000 < 140;

  function fills() {
    if (both()) { const set = S.box ? new Set(inBox(S.box)) : null; return NM.map((_, i) => (set && !set.has(i) ? '#EDEDED' : D.grid[B(i)][A(i)])); }
    if (S.on.has('pov')) return NM.map((_, i) => D.ramp[+D.cls5[i]]);
    if (S.on.has('deg')) return NM.map((_, i) => D.ramp_b[+D.cls5b[i]]);
    return NM.map(() => '');
  }
  const says = () => {
    const marks = [S.on.has('pov') || S.on.has('deg') ? (both() ? T('two datasets in one grid of {n} colors', { n: fmt(G * G) }) : T('one dataset in {n} shades of one color', { n: fmt(D.ramp.length) })) : '', S.on.has('res') ? T('one dataset in circles') : ''].filter(Boolean);
    return marks.length ? Th('This map carries <b>{list}</b>.', { list: esc(K.list(marks)) }) : Th('No dataset is on the map.');
  };
  function legend(n) {
    if (!both()) return '';
    const cell = (b, a) => { const c = D.grid[b][a], k = b + ':' + a; return `<button type="button" class="lk-box" data-lk="stack${n}" data-act="box" data-v="${k}" style="background:${c};color:${dark(c) ? '#FFFFFF' : '#2A2E2E'}" aria-pressed="${S.box === k}" aria-label="${esc(T('{words} Municipios: {n}.', { words: words(b, a), n: fmt(D.counts[b][a]) }))}">${fmt(D.counts[b][a])}</button>`; };
    let rows = '';
    for (let b = G - 1; b >= 0; b--) rows += `<span class="lk-side">${esc(level()[b])}</span>` + Array.from({ length: G }, (_, a) => cell(b, a)).join('');
    const picked = S.box ? inBox(S.box) : null, [pb, pa] = S.box ? S.box.split(':').map(Number) : [];
    return `<div class="lk-legend"><div><p class="ln-small">${esc(T('Up: the share with a degree. Across: the poverty rate. Each box counts its municipios.'))}</p>` +
      `<div class="lk-grid" style="grid-template-columns:auto repeat(${G},56px)" role="group" aria-label="${esc(T('The legend of the two datasets: a box for each pair of groups'))}">${rows}<span></span>${level().map(l => `<span class="lk-foot">${esc(l)}</span>`).join('')}</div></div>` +
      `<p class="lk-now">${picked ? Th('<b>{words}</b> Municipios in this box ({n}): {list}.', { words: esc(words(pb, pa)), n: fmt(picked.length), list: esc(picked.map(i => NM[i]).join(', ')) }) : Th('Select a box to see its municipios.')}</p></div>`;
  }
  function view(n) {
    const titles = NM.map((nm, i) => T('{name}: poverty {p}%, with a degree {d}%, {r} residents', { name: nm, p: fmt(D.poverty[i], 1), d: fmt(D.degrees[i], 1), r: fmt(D.residents[i]) }));
    const circles = !S.on.has('res') ? '' : `<g fill="${S.solid ? D.circle : 'none'}" stroke="${D.circle}" stroke-width=".6" pointer-events="none">${D.xy.map((p, i) => `<circle cx="${p[0]}" cy="${p[1]}" r="${D.r[i]}"/>`).join('')}</g>`;
    const map = K.map('stack' + n, M, fills(), { label: T('The {n} municipios, with the datasets that are on', { n: fmt(N) }), titles, picked: -1 }).replace('</svg>', circles + '</svg>');
    return map + legend(n) + `<p class="lk-now">${says()}</p>`;
  }
  const sets = () => [{ v: 'pov', label: T('Poverty rate, as a color') }, { v: 'deg', label: T('Share with a degree, as a color') }, { v: 'res', label: T('Residents, as circles') }];
  const controls = (n) => `<div class="lk-row"><span class="lk-lab">${esc(T('Datasets on the map'))}</span>${K.chips('stack' + n, 'set', sets(), S.on, T('Datasets on the map'))}</div>` +
    (S.on.has('res') ? `<div class="lk-row"><span class="lk-lab">${esc(T('Circles'))}</span>${K.chips('stack' + n, 'solid', [{ v: 'no', label: T('Hollow') }, { v: 'yes', label: T('Filled') }], S.solid ? 'yes' : 'no', T('How the circles are drawn'))}</div>` : '');

  // ---- the challenge: the fullest box and an almost empty one ----
  const count = (key) => { const [b, a] = key.split(':').map(Number); return D.counts[b][a]; };
  const because = (g, key) => { const [b, a] = key.split(':').map(Number), list = inBox(key), v = { words: esc(words(b, a)), n: fmt(list.length), k: fmt(G * G), list: esc(list.map(i => NM[i]).join(', ')) };
    return g === 'full' ? Th('{words} This box holds {n} municipios, the most of the {k} boxes.', v) : Th('{words} This box holds {n}: {list}.', v); };
  const goals = () => K.goals([
    { text: Th('Turn on the two colors. Then select the box of the legend that holds the most municipios.'), done: S.full && because('full', S.full) },
    { text: Th('Now select a box that holds the fewest.'), done: S.empty && because('empty', S.empty) },
  ], Th('If the two datasets had nothing to do with each other, every box would hold about the same number. Here two corners are full and two are almost empty: where one is high, the other is mostly low. The map shows that they go together. It does not say why.'));

  function draw() {
    for (const n of [1, 2]) { $('lnStackCtl' + n).innerHTML = controls(n); $('lnStackView' + n).innerHTML = view(n); }
    $('lnStackGoals').innerHTML = goals();
  }
  function act(n, what, v) {
    if (what === 'set') { if (!S.on.delete(v)) S.on.add(v); if (!both()) S.box = ''; }
    else if (what === 'solid') S.solid = v === 'yes';
    else if (what === 'box') S.box = S.box === v ? '' : v;
    else return;   // a municipio of the small map: nothing to pick here
    let said = '';
    if (n === 2 && what === 'box' && S.box) {
      if (!S.full && count(S.box) === D.max) { S.full = S.box; said = T('Done.') + ' ' + K.plain(because('full', S.box)); }
      else if (!S.empty && count(S.box) === D.min) { S.empty = S.box; said = T('Done.') + ' ' + K.plain(because('empty', S.box)); }
    }
    draw();
    K.focus($(what === 'box' ? 'lnStackView' + n : 'lnStackCtl' + n), `[data-act="${what}"][data-v="${v}"]`);
    K.say(said || K.plain(what === 'box' && S.box ? because('empty', S.box) : says()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, v = { g: fmt(g.groups), a: fmt(g.answer), c: fmt(g.classes) };
    K.choose($('lnStackGuess'), {
      id: 'stackGuess',
      q: Th('A map shades two datasets at once. Each one is cut into {g} groups: low, middle and high. How many colors does its legend need?', v),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('Each of the {g} groups of one dataset meets each of the {g} groups of the other: {a} pairs, so {a} colors, laid out as a grid.', v)
          : x === g.groups ? Th('{x} colors are enough for one dataset in {g} groups. With two datasets, each pair of groups needs its own color.', { ...v, x: fmt(x) })
            : x === g.groups + g.groups ? Th('{x} is {g} and {g} added. Each group of one dataset meets each group of the other, so the groups multiply.', { ...v, x: fmt(x) })
              : Th('{x} would be two datasets in {c} classes each. That is too many colors to tell apart, so the map cuts each dataset into {g} groups.', { ...v, x: fmt(x) }),
      })),
    });
    const b = D.back, c = b.counts;
    K.choose($('lnStackBack'), {
      id: 'stackBack',
      q: Th('Open "Poverty and degrees together" and read its legend. How many municipios are low in degrees and high in poverty?'),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('The box at the bottom right of the legend: {x} municipios, low in degrees and high in poverty. Select it and the map shows only them.', { x: fmt(x) })
          : x === c.rich_many ? Th('{x} is the opposite corner: high in degrees and low in poverty.', { x: fmt(x) })
            : Th('{x} is one of the two corners that are almost empty: high in both, or low in both.', { x: fmt(x) }),
      })),
    });
    const f = D.practice.ninth, h = D.practice.hollow, [p1, p2] = K.practice('Stack');
    const u = { g: fmt(G), n: fmt(N), k: fmt(G * G), a: fmt(f.answer), min: fmt(D.min), max: fmt(D.max) };
    K.estimate(p1, {
      id: 'stackP1', answer: f.answer, within: f.within,
      q: Th('Each dataset is cut into {g} groups with about the same number of municipios. If the two datasets had nothing to do with each other, about how many of the {n} municipios would each of the {k} boxes hold?', u),
      why: Th('{n} divided by {k} is about {a}. The real boxes hold from {min} to {max}: the two datasets go together.', u),
    });
    const w = { h: fmt(h.hidden), n: fmt(N), name: esc(NM[h.worst]) };
    const reasons = [['cover', T('A filled circle would hide the color under it'), Th('On this small map, a filled circle would cover more than half of {h} of the {n} municipios, {name} most of all. Hollow, it lets their color show.', w)],
      ['none', T('It makes no difference'), Th('It does. Filled, the circles would cover more than half of {h} of the {n} municipios on this small map.', w)],
      ['missing', T('A hollow circle means there is no data'), Th('No. The size of the circle carries the value, hollow or filled. It is hollow so that the color under it shows.', w)]];
    K.choose(p2, {
      id: 'stackP2',
      q: Th('Why does the map draw the circles hollow over a shaded map?'),
      options: reasons.map(([key, label, why]) => ({ label, right: key === h.answer, why })),
    });
  }

  function start() {
    $('lnStackFig').innerHTML =
      `<p>${Th('Three datasets for the {n} municipios: the share of residents below the poverty level and the share of adults aged {age} and over with a bachelor\'s degree or higher, both from the survey that ends in {y}, and the residents of the {c} Census. Add them to the map one at a time.', { n: fmt(N), age: fmt(D.adults), y: D.year, c: D.census })}</p>` +
      `<div class="lk-ctl" id="lnStackCtl1"></div><div id="lnStackView1"></div>` +
      `<p class="ln-small">${esc(T('The groups are cut by the map\'s own code, and the colors are the map\'s own. The area of a circle grows with the residents.'))}</p>`;
    $('lnStackGoal').innerHTML = `<div id="lnStackGoals"></div><div class="lk-ctl" id="lnStackCtl2"></div><div id="lnStackView2"></div>`;
    K.on('stack1', (what, v) => act(1, what, v));
    K.on('stack2', (what, v) => act(2, what, v));
    draw();
    questions();
    K.show('stack');
  }
  I18N.load('stack').catch(() => {}).then(() => K.ready).then(start);
})();
