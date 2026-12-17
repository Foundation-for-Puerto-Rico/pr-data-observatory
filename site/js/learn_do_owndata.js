/* PR Data Observatory: lesson D1 of the Learn page, "Bring your own data": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, break a small file of points and read what the tool answers, repair another one in the challenge, a question
   on the real tool and two practice questions, built with the kit (js/learn_kit.js). The files, what the tool's own reader (Core.study.points)
   makes of each, the tools' limits and every right answer are in js/learn_do_owndata_data.js, computed by learn.py (learn_src/do_judge.js):
   nothing here is a typed number. The lesson reads no file of the visitor's. Loaded when the lesson is opened (js/learn_page.js). Interface words
   are T() keys of the learn_do_owndata scope (module 'owndata'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.owndata;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnOwndataFig')) return;
  const PARTS = ['cols', 'sign', 'order'], L = D.limits;
  // the two figures have a file each: the first starts right, to be broken; the second starts broken, to be repaired
  const S = { 1: D.start.slice(), 2: D.broken.slice(), read: false, placed: false };
  const file = (n) => D.states[S[n].join(' ')];

  function now(n) {
    const f = file(n), v = { n: fmt(f.rows || 0), p: fmt(f.points || 0), o: fmt(f.outside || 0) };
    return f.error ? Th('<b>The tool cannot read it.</b> It finds no column for the latitude and none for the longitude.')
      : f.points === f.rows ? Th('<b>The tool reads {n} rows and counts {p} points in Puerto Rico.</b>', v)
        : Th('<b>The tool reads {n} rows and counts {p} points in Puerto Rico.</b> {o} fall outside it.', v);
  }
  const view = (n) => `<pre class="lk-file" tabindex="0" role="region" aria-label="${esc(T('The file, as text'))}">${esc(file(n).text)}</pre><p class="lk-now">${now(n)}</p>`;
  const controls = (n) => {
    const id = 'owndata' + n, s = S[n], row = (act, label, opts, i) => `<div class="lk-row"><span class="lk-lab">${esc(label)}</span>${K.chips(id, act, opts, s[i], label)}</div>`;
    return row('cols', T('Names of the columns'), [{ v: 'named', label: T('lat and lon') }, { v: 'other', label: T('north and east') }], 0) +
      row('sign', T('Sign of the longitude'), [{ v: 'minus', label: T('With its minus sign') }, { v: 'none', label: T('Without it') }], 1) +
      row('order', T('The two numbers'), [{ v: 'right', label: T('Each in its own column') }, { v: 'swapped', label: T('Swapped') }], 2);
  };

  // ---- the challenge: repair the file, first its columns and then its points ----
  const goals = () => K.goals([
    { text: Th('Repair the file so that the tool can read its rows.'), done: S.read && Th('The tool looks for the columns by name: lat and lon, latitude and longitude, or latitud and longitud. Other names do not tell it which is which.') },
    { text: Th('Then put all of its points in Puerto Rico.'), done: S.placed && Th('Here the latitude is positive and the longitude negative, each in its own column. With one of them wrong, a point lands far from Puerto Rico, and the tool leaves it out.') },
  ], Th('A file can be read and still be wrong. Look at how many points were counted before you use the result.'));

  function draw(which) {
    for (const n of which) { $('lnOwndataCtl' + n).innerHTML = controls(n); $('lnOwndataView' + n).innerHTML = view(n); }
    $('lnOwndataGoals').innerHTML = goals();
  }
  function act(n, kind, v) {
    S[n][PARTS.indexOf(kind)] = v;
    const f = file(n); let fresh = false;
    if (n === 2 && !f.error) {
      if (!S.read) S.read = fresh = true;
      if (!S.placed && f.points === f.rows) S.placed = fresh = true;
    }
    draw([n]);
    K.focus($('lnOwndataCtl' + n), `[data-act="${kind}"][data-v="${v}"]`);
    K.say((fresh ? T('Done.') + ' ' : '') + K.plain(now(n)));
  }

  // ---- the questions ----
  function questions() {
    const where = [
      ['server', T('To the observatory\'s server'), Th('Nothing is sent. The page reads the file where it is, on your computer.')],
      ['browser', T('Nowhere: it stays in your browser'), Th('The page reads it in your browser and counts there. Close the page and it is gone.')],
      ['map', T('To the map that everyone sees'), Th('Your points are never drawn on the shared map. You see only how many fall in each barrio.')],
    ];
    K.choose($('lnOwndataGuess'), { id: 'owndataGuess', q: Th('You load a file of your own places into Count my points. Where does it go?'), options: where.map(([key, label, why]) => ({ label, right: key === D.guess.answer, why })) });
    const b = D.back, u = { n: fmt(b.answer), mb: fmt(L.max_mb), a: fmt(L.max_areas) };
    K.choose($('lnOwndataBack'), {
      id: 'owndataBack',
      q: Th('Open Count my points and read the note under its name. How many points can a file have, at most?'),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('{n} points, in a file of up to {mb} MB.', u) : x === L.max_areas ? Th('That is the most areas that Study areas holds. Count my points reads up to {n} points.', u) : Th('The note says {n}.', u),
      })),
    });
    const f = D.practice.files, w = D.practice.few, [p1, p2] = K.practice('Owndata'), nm = Object.fromEntries(D.files.map(x => [x.key, x.name]));
    K.group(p1, {
      id: 'owndataP1', q: Th('You try these four files in Count my points. Which ones does it count?'),
      items: [
        { key: 'comma', label: T('{f}: columns nombre, latitud and longitud, with decimal commas', { f: nm.comma }) },
        { key: 'address', label: T('{f}: columns name and municipio', { f: nm.address }) },
        { key: 'points', label: T('{f}: a GeoJSON of points', { f: nm.points }) },
        { key: 'area', label: T('{f}: a GeoJSON with the outline of a project', { f: nm.area }) },
      ],
      groups: [{ key: 'yes', label: T('Counted') }, { key: 'no', label: T('Not counted') }],
      answer: f.answer,
      why: Th('A place needs a latitude and a longitude. A name and a municipio are not a point. An outline is an area, not a point: it goes in Study areas.'),
    });
    const y = { n: fmt(w.n), m: fmt(L.min_shown) };
    const few = [
      ['exact', fmt(w.n), Th('That is the true count, and the tool does not show it. A number that small can point to one home or one person.')],
      ['fewer', T('fewer than {m}', y), Th('A very small count can point to one home or one person, so the tool does not give the exact number. The observatory takes the same care with its own data.', y)],
      ['zero', fmt(0), Th('Zero would say that there are none. The tool says that there are some, and not how many.')],
    ];
    K.choose(p2, { id: 'owndataP2', q: Th('{n} of your points fall in one barrio. What does the tool show for it?', y), options: few.map(([key, label, why]) => ({ label, right: key === w.answer, why })) });
  }

  function start() {
    const v = { p: fmt(L.max_points), mb: fmt(L.max_mb), a: fmt(L.max_areas), amb: fmt(L.areas_mb) };
    $('lnOwndataFig').innerHTML =
      `<p>${Th('This small file is right. Break it, one thing at a time, and read what Count my points would answer.')}</p>` +
      `<div class="lk-ctl" id="lnOwndataCtl1"></div><div id="lnOwndataView1"></div>` +
      `<p class="ln-small">${esc(T('The answers come from the tool\'s own reader. Count my points takes up to {p} points in a file of up to {mb} MB; Study areas holds up to {a} areas, from a file of up to {amb} MB.', v))}</p>`;
    $('lnOwndataGoal').innerHTML = `<div id="lnOwndataGoals"></div><div class="lk-ctl" id="lnOwndataCtl2"></div><div id="lnOwndataView2"></div>`;
    K.on('owndata1', (kind, val) => act(1, kind, val));
    K.on('owndata2', (kind, val) => act(2, kind, val));
    draw([1, 2]);
    questions();
    K.show('owndata');
  }
  I18N.load('owndata').catch(() => {}).then(() => K.ready).then(start);
})();
