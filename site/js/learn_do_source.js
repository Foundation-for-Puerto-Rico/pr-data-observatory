/* PR Data Observatory: lesson C4 of the Learn page, "Where a number comes from": the part the visitor does (learn.html; docs/learn.md, "Lessons you
   do"; HANDOFF decision 137, step 6). Guess first, write the caption of a map part by part and see what a reader cannot know without each, a
   challenge, a question on the data dictionary and two practice questions, built with the kit (js/learn_kit.js). The sources, their licenses, the two
   poverty rates and every right answer are in js/learn_do_source_data.js, computed by learn.py (learn_src/do_more.js): nothing here is a typed
   number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_source scope (module 'source'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.source;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnSourceFig')) return;
  const S = { set: D.sets[0].key, on: new Set(['what']), check: null, license: null };   // the map, the parts of its caption, and the caption that reached each goal
  const set = () => D.sets.find(s => s.key === S.set);
  const title = (k) => ({ poverty: T('Map of the poverty rate'), roads: T('Map of the roads'), heat: T('Map of the surface heat') }[k]);
  const part = (p) => ({ what: T('What it measures'), period: T('The years'), source: T('Who made the data'), licence: T('The license'), colors: T('The colors used') }[p]);

  function text(p) {
    const s = set();
    if (p === 'what') return { poverty: T('Share of the residents below the poverty level, by municipio.'), roads: T('Roads and streets, as mapped.'), heat: T('Temperature of the surface on clear summer mornings.') }[s.key];
    if (p === 'period') return D.period[s.key] ? T('Years: {w}.', { w: D.period[s.key] }) : T('Date: the day the copy was taken.');
    if (p === 'source') return T('Source: {name}.', { name: s.name });
    if (p === 'licence') return T('License: {l}.', { l: s.licence });
    return T('In shades of one color.');
  }
  const misses = (p) => ({ what: T('what the numbers count'), period: T('how old the numbers are'), source: T('who made them'), licence: T('what the source asks of the people who use its data') }[p]);
  const ready = () => D.parts.filter(p => D.check.includes(p) && !S.on.has(p)).length === 0;
  const left = () => D.parts.filter(p => (D.check.includes(p) || (p === 'licence' && !set().free)) && !S.on.has(p));
  function now() {
    const l = left();
    if (l.length) return Th('Without more, a reader cannot know {list}.', { list: K.list(l.map(misses)) });
    return set().free ? Th('A reader can find this number again. The data have no copyright, so the credit is good practice and not a condition.') : Th('A reader can find these data again, and the caption gives the credit that the license requires.');
  }
  const view = () => `<figure class="ln-fig lk-file" role="group" aria-label="${esc(T('The caption of the map'))}"><b>${esc(title(S.set))}</b><br>` +
    (D.parts.filter(p => S.on.has(p)).map(p => esc(text(p))).join('<br>') || esc(T('(no caption)'))) + `</figure><p class="lk-now">${now()}</p>`;
  const controls = (n) => { const id = 'source' + n, row = (label, html) => `<div class="lk-row"><span class="lk-lab">${esc(label)}</span>${html}</div>`;
    return row(T('The map'), K.chips(id, 'set', D.sets.map(s => ({ v: s.key, label: title(s.key) })), S.set, T('The map'))) +
      row(T('Parts of the caption'), K.chips(id, 'part', D.parts.map(p => ({ v: p, label: part(p) })), S.on, T('Parts of the caption'))); };

  // ---- the challenge: the shortest caption that lets someone find the number again, and the one whose license asks for a credit ----
  const because = (g) => (g === 'check' ? Th('With what it measures, the years and who made the data, anyone can look for the same number and find it. The colors are already in the legend.')
    : Th('The license of the roads, {l}, lets you use and share them if you name their source. The other two are work of the US Government, with no copyright.', { l: D.sets.find(s => s.key === D.asks).licence }));
  const goals = () => K.goals([
    { text: Th('Write the shortest caption of the map of the poverty rate that lets someone find the number again. Leave out what it does not need.'), done: S.check && because('check') },
    { text: Th('One of the three maps has a license that requires a credit. Find it, and write its whole caption with the license.'), done: S.license && because('license') },
  ], Th('A map travels without you. What is not written on it is lost.'));
  function reached() {
    const short = S.set === 'poverty' && S.on.size === D.check.length && ready();
    if (!S.check && short) { S.check = true; return 'check'; }
    if (!S.license && S.set === D.asks && ready() && S.on.has('licence')) { S.license = true; return 'license'; }
    return '';
  }

  function draw() {
    for (const n of [1, 2]) { $('lnSourceCtl' + n).innerHTML = controls(n); $('lnSourceView' + n).innerHTML = view(); }
    $('lnSourceGoals').innerHTML = goals();
  }
  function act(n, kind, v) {
    if (kind === 'set') S.set = v; else if (!S.on.delete(v)) S.on.add(v);
    const g = n === 2 ? reached() : '';
    draw();
    K.focus($('lnSourceCtl' + n), `[data-act="${kind}"][data-v="${v}"]`);
    K.say(g ? T('Done.') + ' ' + K.plain(because(g)) : K.plain(now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, pc = (v) => T('{n}%', { n: fmt(v, 1) }), v = { a: pc(g.a.v), b: pc(g.b.v), wa: g.a.w, wb: g.b.w };
    const first = [
      ['wrong', T('One of the two is wrong'), Th('Both are right. They come from the same survey: {a} is for {wa}, and {b} is for {wb}.', v)],
      ['when', T('What years each one is for'), Th('{a} is for {wa}, and {b} is for {wb}. It is the same survey and the same question, at two times. Without the years you could not tell.', v)],
      ['mean', T('The average of the two'), Th('An average of two different times describes neither. Ask first what years each is for: {a} is for {wa}, and {b} is for {wb}.', v)],
    ];
    K.choose($('lnSourceGuess'), { id: 'sourceGuess', q: Th('One report says that the poverty rate of Puerto Rico is {a}. Another says {b}. Both cite the Census Bureau. What do you look for first?', v), options: first.map(([key, label, why]) => ({ label, right: key === g.answer, why })) });
    const b = D.back;
    K.choose($('lnSourceBack'), { id: 'sourceBack', q: Th('Open the poverty rate in the data dictionary and find its source. Which license or terms does it give?'),
      options: b.options.map(k => D.sets.find(s => s.key === k)).map(s => ({ label: s.licence, right: s.key === b.answer,
        why: s.key === b.answer ? Th('The US Government does not claim copyright on its own work. The Census Bureau asks you to cite it.') : Th('Those are the terms of another source: {n}.', { n: s.name }) })) });
    const t = D.practice.tells, p = D.practice.publish, [p1, p2] = K.practice('Source');
    K.group(p1, { id: 'sourceP1', q: Th('What does each part of a caption tell you?'),
      items: [{ key: 'period', label: T('The years') }, { key: 'licence', label: T('The license') }, { key: 'source', label: T('The source') }],
      groups: [{ key: 'old', label: T('How old it is') }, { key: 'may', label: T('What you may do') }, { key: 'who', label: T('Who made it') }], answer: t.answer,
      why: Th('The three are different questions. A number can be new and have no source, or have a good source and not be yours to publish.') });
    const opts = [
      ['no', T('No, only the observatory may'), Th('The license lets anyone use the roads, the observatory included, on the same terms.')],
      ['credit', T('Yes, with the credit it requires'), Th('The license of OpenStreetMap lets you copy and share the map. In return you must name OpenStreetMap and its contributors.')],
      ['free', T('Yes, and I can leave the credit out'), Th('The credit is the condition of the license. Without it you may not publish the map.')],
    ];
    K.choose(p2, { id: 'sourceP2', q: Th('You want to print a map of the roads in your own report. The roads are from OpenStreetMap. May you?'), options: opts.map(([key, label, why]) => ({ label, right: key === p.answer, why })) });
  }

  function start() {
    $('lnSourceFig').innerHTML = `<p>${Th('Choose a map, and add the parts of its caption one by one. The line under it says what a reader still cannot know.')}</p>` +
      `<div class="lk-ctl" id="lnSourceCtl1"></div><div id="lnSourceView1"></div><p class="ln-small">${esc(T('The names of the sources and their licenses are in the words the observatory\'s list of sources gives.'))}</p>`;
    $('lnSourceGoal').innerHTML = `<div id="lnSourceGoals"></div><div class="lk-ctl" id="lnSourceCtl2"></div><div id="lnSourceView2"></div>`;
    K.on('source1', (kind, v) => act(1, kind, v));
    K.on('source2', (kind, v) => act(2, kind, v));
    draw();
    questions();
    K.show('source');
  }
  I18N.load('source').catch(() => {}).then(() => K.ready).then(start);
})();
