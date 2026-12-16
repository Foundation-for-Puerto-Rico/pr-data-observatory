/* PR Data Observatory: lesson B8 of the Learn page, "Regions and districts": the part the visitor does (learn.html; docs/learn.md, "Lessons you
   do"; HANDOFF decision 137, step 6). Guess first, choose a region and compare its municipios with the region's value or with Puerto Rico's, a
   challenge, a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The pooled share of each region and
   every right answer are in js/learn_do_regions_data.js, computed by learn.py (learn_src/do_more.js): nothing here is a typed number. Loaded when
   the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_regions scope (module 'regions'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.regions, M = window.LEARN_MAP;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !M || !$('lnRegionsFig')) return;
  const NM = D.names, es = I18N.lang === 'es', tx = (o) => (es ? o.es : o.en), RN = D.regs.map(g => tx(g.name)), pc = (v) => T('{n}%', { n: fmt(v, 1) }), OUT = '#EEF0F0';
  const S = { r: D.start, by: 'region', pick: -1, low: null, high: null };   // the region, what its municipios are compared with, the municipio chosen, and the [region, municipio] that reached each goal
  const R = () => D.regs[S.r], than = () => (S.by === 'region' ? R().v : D.pr), side = (i, v) => (D.rate[i] > v ? T('above') : D.rate[i] < v ? T('below') : T('equal to'));

  function says(i) {
    if (!R().ids.includes(i)) return T('{name} is not in {region}. Its share of empty homes is {x}.', { name: NM[i], region: RN[S.r], x: pc(D.rate[i]) });
    return T('{name}: {x} of its homes are empty. That is {a} Puerto Rico ({p}) and {b} {region} ({v}).', { name: NM[i], x: pc(D.rate[i]), a: side(i, D.pr), p: pc(D.pr), b: side(i, R().v), region: RN[S.r], v: pc(R().v) });
  }
  function now() {
    const g = R(), n = g.ids.filter(i => D.rate[i] > than()).length, v = { region: RN[S.r], u: fmt(g.u), t: fmt(g.t), v: pc(g.v), k: fmt(n), n: fmt(g.ids.length), p: pc(D.pr) };
    return Th('<b>{region}: {v}</b>. It has {u} empty homes out of {t}, counted in its {n} municipios together.', v) + ' ' +
      (S.by === 'region' ? Th('Above the region: {k} of {n} municipios.', v) : Th('Above Puerto Rico ({p}): {k} of {n} municipios.', v));
  }
  function view(n) {
    const own = new Set(R().ids), fills = NM.map((_, i) => (!own.has(i) ? OUT : D.ramp[D.rate[i] > than() ? 1 : 0]));
    return K.map('regions' + n, M, fills, { label: T('{region}: the municipios above and below the value compared. The rest of Puerto Rico is pale. Choose one to read it.', { region: RN[S.r] }), titles: NM.map((_, i) => says(i)), picked: S.pick }) +
      `<p class="ln-small"><span class="ln-sw" style="background:${D.ramp[1]}"></span>${esc(T('Above'))} <span class="ln-sw" style="background:${D.ramp[0]}"></span>${esc(T('Below'))} <span class="ln-sw" style="background:${OUT}"></span>${esc(T('Outside the region'))}</p>` +
      (S.pick >= 0 ? `<p class="lk-follow">${esc(says(S.pick))}</p>` : '') + `<p class="lk-now">${now()}</p>`;
  }
  const controls = (n) => { const id = 'regions' + n, row = (label, html) => `<div class="lk-row"><span class="lk-lab">${esc(label)}</span>${html}</div>`;
    return row(T('Region'), K.picker(id, 'r', RN, S.r, { label: T('Region') })) +
      row(T('Compare with'), K.chips(id, 'by', [{ v: 'region', label: T('The region') }, { v: 'pr', label: T('Puerto Rico') }], S.by, T('Compare with'))) +
      row(T('Choose a municipio'), K.picker(id, 'pick', NM, S.pick, { label: T('Choose a municipio'), none: T('No municipio') })); };

  // ---- the challenge: the two ways a municipio changes side when the comparison changes ----
  function because(g, [k, i]) {
    const v = { name: NM[i], x: pc(D.rate[i]), p: pc(D.pr), region: tx(D.regs[k].name), v: pc(D.regs[k].v) };
    return g === 'low' ? Th('{name} has {x}. That is below Puerto Rico ({p}) and above {region} ({v}).', v) : Th('{name} has {x}. That is above Puerto Rico ({p}) and below {region} ({v}).', v);
  }
  const goals = () => K.goals([
    { text: Th('Find a municipio that is below Puerto Rico and above its own region.'), done: S.low && because('low', S.low) },
    { text: Th('Find one that is above Puerto Rico and below its own region. You will need another region.'), done: S.high && because('high', S.high) },
  ], Th('The municipio did not change. What changed is what you compare it with. Always say which comparison you made.'));

  function draw() {
    for (const n of [1, 2]) { $('lnRegionsCtl' + n).innerHTML = controls(n); $('lnRegionsView' + n).innerHTML = view(n); }
    $('lnRegionsGoals').innerHTML = goals();
  }
  function act(n, kind, v, control) {
    if (kind === 'by') S.by = v; else S[kind] = +v;
    let said = '';
    if (n === 2 && S.pick >= 0) for (const g of ['low', 'high']) if (!S[g] && D.goals[g].some(([k, i]) => k === S.r && i === S.pick)) { S[g] = [S.r, S.pick]; said = T('Done.') + ' ' + K.plain(because(g, S[g])); }
    draw();
    if (kind === 'by' || (control && control.tagName === 'SELECT')) K.focus($('lnRegionsCtl' + n), kind === 'by' ? `[data-act="by"][data-v="${v}"]` : `select[data-act="${kind}"]`);
    K.say(said || (kind === 'pick' && S.pick >= 0 ? says(S.pick) : K.plain(now())));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, v = { name: NM[g.i], x: pc(D.rate[g.i]), p: pc(D.pr), region: RN[g.k], v: pc(D.regs[g.k].v) };
    const first = [
      ['yes', T('Yes'), Th('A region has its own value. {name} has {x}: above Puerto Rico ({p}), and below {region} ({v}).', v)],
      ['no', T('No'), Th('{name} has {x} of its homes empty: above Puerto Rico ({p}), and below {region} ({v}). It depends on what you compare with.', v)],
    ];
    K.choose($('lnRegionsGuess'), { id: 'regionsGuess', q: Th('A municipio has a larger share of empty homes than Puerto Rico as a whole. Does it always have a larger share than its own region too?'), options: first.map(([key, label, why]) => ({ label, right: key === g.answer, why })) });
    const b = D.back, top = b.options.find(o => o.name.en === b.answer), u = { r: tx(top.name), v: pc(top.v) };
    K.choose($('lnRegionsBack'), { id: 'regionsBack',
      q: Th('The map by tourism region gives one value to each region. The legend lists them in order. Which region has the largest share of empty homes?'),
      options: b.options.map(o => ({ label: tx(o.name), right: o.name.en === b.answer,
        why: o.name.en === b.answer ? Th('{r}, with {v}. The value is the empty homes of all its municipios over all their homes.', u) : Th('{o} has {w}. The largest is {r}, with {v}.', { ...u, o: tx(o.name), w: pc(o.v) }) })) });
    const p = D.practice.pool, c = D.practice.kinds, [p1, p2] = K.practice('Regions');
    const w = { h1: fmt(p.homes[0]), e1: fmt(p.empty[0]), h2: fmt(p.homes[1]), e2: fmt(p.empty[1]), a: pc(p.each[0]), b: pc(p.each[1]), m: pc(p.plain), x: pc(p.answer), e: fmt(p.empty[0] + p.empty[1]), h: fmt(p.homes[0] + p.homes[1]) };
    K.estimate(p1, { id: 'regionsP1', answer: p.answer, within: p.within, d: 1,
      q: Th('A region has two municipios. One has {h1} homes, {e1} of them empty ({a}). The other has {h2} homes, {e2} of them empty ({b}). What percent of the homes of the region are empty?', w),
      why: Th('Add first, then divide: {e} empty homes out of {h} are {x}. The average of the two percentages, {m}, gives the small municipio as much weight as the large one.', w) });
    K.group(p2, { id: 'regionsP2', q: Th('Which areas are made of whole municipios, and which split some of them?'),
      items: [{ key: 'tourism', label: T('Tourism regions') }, { key: 'senate', label: T('Senatorial districts') }, { key: 'house', label: T('Representative districts') }],
      groups: [{ key: 'whole', label: T('Whole municipios') }, { key: 'split', label: T('Split some') }], answer: c.answer,
      why: Th('A district can take one part of a municipio and leave the rest. The map then counts the municipio by the share of its residents who live in the district, and marks the value as an estimate.') });
  }

  function start() {
    $('lnRegionsFig').innerHTML = `<p>${Th('A region is a group of municipios, and it has a value of its own. Choose a region, and compare its municipios first with the region and then with Puerto Rico. Watch which ones change color.')}</p>` +
      `<div class="lk-ctl" id="lnRegionsCtl1"></div><div id="lnRegionsView1"></div>` +
      `<p class="ln-small">${esc(T('Source: American Community Survey, {w}. An empty home can be for rent, for sale, for vacations or left unused. Regions: the tourism regions of the Puerto Rico Tourism Company, and the Eastern Region of the Eastern Region Strategic Vision.', { w: D.window }))}</p>`;
    $('lnRegionsGoal').innerHTML = `<div id="lnRegionsGoals"></div><div class="lk-ctl" id="lnRegionsCtl2"></div><div id="lnRegionsView2"></div>`;
    K.on('regions1', (kind, v, c) => act(1, kind, v, c));
    K.on('regions2', (kind, v, c) => act(2, kind, v, c));
    draw();
    questions();
    K.show('regions');
  }
  I18N.load('regions').catch(() => {}).then(() => K.ready).then(start);
})();
