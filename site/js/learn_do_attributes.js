/* PR Data Observatory: lesson A2 of the Learn page, "What a shape knows": the part the visitor does (learn.html; docs/learn.md, "Lessons you
   do"; HANDOFF decision 137). Guess first, pick a barrio and read its row, join the survey to it by name and by GEOID, a challenge, a question
   on the real map and two practice questions, built with the kit (js/learn_kit.js). The rows of the barrios, how many barrios share each name
   and every right answer are in js/learn_do_attributes_data.js, computed by learn.py (learn_src/do_read.js) from the barrios layer and the
   survey file: nothing here is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the
   learn_do_attributes scope (module 'attributes'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.attributes;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !window.Core || !Core.minimap || !$('lnAttributesFig')) return;
  const R = D.rows, names = R.map(r => r.name), N = D.barrios;
  // the figure as it starts: the barrio with the most tourism places, joined by its GEOID. shared, one: the goals reached (the row that reached them)
  const S = { pick: names.indexOf(D.top), join: 'geoid', shared: null, one: null };
  const joins = () => [{ v: 'name', label: T('By name') }, { v: 'geoid', label: T('By GEOID') }];
  const all = (r) => K.list([D.municipality].concat(r.where));   // the municipios that have a barrio of this name

  // ---- what the join finds for the barrio picked ----
  function says() {
    const r = R[S.pick];
    if (!r) return Th('Choose a barrio to read its row.');
    if (S.join === 'geoid') return Th('Joined by GEOID: the code {g} finds <b>one row</b> of the survey. {name} gains its columns: {p} residents, and more.', { g: esc(r.geoid), name: esc(r.name), p: fmt(r.residents) });
    return r.same > 1 ? Th('Joined by name: the name {name} finds <b>{k} rows</b> of the survey, one for a barrio of each of these municipios: {list}. The join cannot tell which row is this barrio\'s.', { name: esc(r.name), k: fmt(r.same), list: esc(all(r)) })
      : Th('Joined by name: the name {name} finds <b>one row</b> of the survey. No other barrio has this name, so the join works here.', { name: esc(r.name) });
  }
  function view(n) {
    const byName = S.join === 'name';
    const fills = R.map((r, i) => (i === S.pick ? '#338CB3' : byName && r.same > 1 ? '#FF8270' : '#BDE0F2'));
    const titles = R.map(r => (byName && r.same > 1 ? T('{name}: a name that {k} barrios have', { name: r.name, k: fmt(r.same) }) : r.name));
    const map = K.map('attributes' + n, D.map, fills, { label: T('The barrios of {m}. Choose one to read its row.', { m: D.municipality }), titles, picked: S.pick }).replace('class="ln-fig lk-map"', 'class="ln-fig lk-map lk-narrow"');
    const key = byName ? `<p class="ln-small"><span class="ln-sw" style="background:#FF8270"></span>${esc(T('A name that a barrio of another municipio also has'))}</p>` : '';
    const r = R[S.pick];
    if (n === 2 || !r) return map + key + `<p class="lk-now">${says()}</p>`;
    const tr = (k, v) => `<tr><th scope="row">${esc(k)}</th><td>${v}</td></tr>`;
    return map + key +
      `<table class="ln-table ln-wrap"><caption>${esc(T('The row of {name} in the Barrios layer', { name: r.name }))}</caption><tbody>` +
      tr(T('Municipio'), esc(D.municipality)) + tr(T('GEOID'), esc(r.geoid)) + tr(T('Area, km²'), fmt(r.km2, 1)) + tr(T('Tourism places'), fmt(r.assets)) +
      tr(T('Places in the flood hazard area'), fmt(r.sfha)) + tr(T('Places to stay'), fmt(r.lodging)) + `</tbody></table>` +
      `<p class="lk-now">${says()}</p>`;
  }
  const controls = (n) =>
    `<div class="lk-row"><span class="lk-lab">${esc(T('Barrio'))}</span>${K.picker('attributes' + n, 'pick', names, S.pick, { label: T('Choose a barrio of {m}', { m: D.municipality }), none: T('No barrio') })}</div>` +
    `<div class="lk-row"><span class="lk-lab">${esc(T('Join the survey'))}</span>${K.chips('attributes' + n, 'join', joins(), S.join, T('How the survey table is joined to the barrios'))}</div>`;

  // ---- the challenge: two goals, the second on the barrio that reached the first ----
  const because = (g, r) => (g === 'shared' ? Th('{name} is also the name of a barrio in {where}. By name, its survey row could be any of them.', { name: esc(r.name), where: esc(K.list(r.where)) })
    : Th('The code {g} belongs to {name} of {m} and to no other barrio: the {n} barrios have {n} different codes.', { g: esc(r.geoid), name: esc(r.name), m: esc(D.municipality), n: fmt(N) }));
  const goals = () => K.goals([
    { text: Th('Join by name. Then find a barrio whose name finds more than one row.'), done: S.shared && because('shared', S.shared) },
    { text: Th('Change the join so that the same barrio finds one row.'), done: S.one && because('one', S.one) },
  ], Th('A name is what people call a place. A code says which row is which.'));
  function reach() {
    const r = R[S.pick]; if (!r || r.same < 2) return '';
    if (!S.shared && S.join === 'name') { S.shared = r; return T('Done.') + ' ' + K.plain(because('shared', r)); }
    if (S.shared && !S.one && S.join === 'geoid') { S.one = r; return T('Done.') + ' ' + K.plain(because('one', r)); }
    return '';
  }

  function draw() {
    for (const n of [1, 2]) { $('lnAttributesCtl' + n).innerHTML = controls(n); $('lnAttributesView' + n).innerHTML = view(n); }
    $('lnAttributesGoals').innerHTML = goals();
  }
  const menu = (c) => !!c && c.tagName === 'SELECT';   // a choice made in the menu keeps the keyboard there; a place clicked on the small map does not move it
  function act(n, what, v, control) {
    if (what === 'pick') S.pick = +v; else S.join = v;
    const said = n === 2 ? reach() : '';
    draw();
    if (what === 'join' || menu(control)) K.focus($('lnAttributesCtl' + n), what === 'join' ? `[data-act="join"][data-v="${v}"]` : 'select');
    K.say(said || K.plain(says()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, nm = D.names;
    K.choose($('lnAttributesGuess'), {
      id: 'attributesGuess',
      q: Th('Puerto Rico has {n} barrios. How many barrio names are used by more than one barrio?', { n: fmt(N) }),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{a} names are shared, by {b} barrios in all. The name {top} alone belongs to {k} barrios.', { a: fmt(x), b: fmt(nm.barrios), top: esc(nm.top), k: fmt(nm.top_n) })
          : x === nm.top_n ? Th('{x} is the number of barrios with the most used name, {top}. Many more names are shared.', { x: fmt(x), top: esc(nm.top) })
            : x === nm.municipios ? Th('{x} is the number of municipios. More names than that are shared.', { x: fmt(x) })
              : Th('{x} is the number of barrios that share their name with another. Between them they share {a} names.', { x: fmt(x), a: fmt(g.answer) }),
      })),
    });
    const b = D.back, v = { name: esc(D.top), m: esc(D.municipality) };
    K.choose($('lnAttributesBack'), {
      id: 'attributesBack',
      q: Th('Open the barrios and click {name}, in {m}. The box that opens is its row. How many of its tourism places are in the flood hazard area?', v),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('The box says that {x} of its tourism places are in the flood hazard area: one column of its row.', { x: fmt(x) })
          : x === b.assets ? Th('{x} is the count of all its tourism places. Another column says how many of them are in the flood hazard area.', { x: fmt(x) })
            : x === b.lodging ? Th('{x} is its places to stay. That column is in the row, and the box does not show it: a box shows some columns, not all.', { x: fmt(x) })
              : Th('{x} is its tourism places per km², rounded: another column of the same row.', { x: fmt(x) }),
      })),
    });
    const a = $('lnAttributesTry');   // the barrios open over that barrio
    if (a) a.href = `index.html#c=${b.lat},${b.lng},13&l=barrios`;
    const k = D.practice.key, j = D.practice.rows, [p1, p2] = K.practice('Attributes'), d = (c) => ({ d: fmt(k.different[c]), n: fmt(N) });
    const cols = [['barrio', T('The name of the barrio'), Th('The {n} barrios have {d} different names, so some rows would land on the wrong barrio.', d('barrio'))],
      ['municipality', T('The name of its municipio'), Th('There are {d} municipios for {n} barrios: one municipio names many barrios at once.', d('municipality'))],
      ['geoid', T('Its GEOID'), Th('The {n} barrios have {d} different codes. It is the one column of the four that names one barrio only.', d('geoid'))],
      ['km2', T('Its area in km²'), Th('The {n} barrios have {d} different areas: two barrios can measure the same. An area is a measure, not a name.', d('km2'))]];
    K.choose(p1, {
      id: 'attributesP1',
      q: Th('You have a table with one row for each barrio. Which of its columns can join it safely to the map?'),
      options: cols.map(([c, label, why]) => ({ label, right: c === k.answer, why })),
    });
    const w = { n: fmt(j.answer), f: fmt(j.fields), a: fmt(j.acs), c: fmt(j.columns), s: fmt(j.stacked) };
    K.choose(p2, {
      id: 'attributesP2',
      q: Th('The Barrios layer has {n} rows and {f} columns. You join the survey table, with {a} columns, by GEOID. How many rows does the result have?', w),
      options: j.options.map(x => ({
        label: fmt(x), right: x === j.answer,
        why: x === j.answer ? Th('A join adds columns, not rows. The result still has {n} rows, one for each barrio, now with {c} columns.', w)
          : x === j.columns ? Th('{c} is the number of columns after the join: {f} and {a}. The rows stay one for each barrio.', w)
            : Th('{s} would be the two tables put one after the other. A join puts each survey row beside its barrio.', w),
      })),
    });
  }

  function start() {
    $('lnAttributesFig').innerHTML =
      `<p>${Th('The {n} barrios of {m}. Choose one, on the map or in the menu, and read its row. Then join the survey of {w} to it in two ways.', { n: fmt(R.length), m: esc(D.municipality), w: esc(D.window) })}</p>` +
      `<div class="lk-ctl" id="lnAttributesCtl1"></div><div id="lnAttributesView1"></div>` +
      `<p class="ln-small">${esc(T('The survey file has a row for each of the {n} barrios, with the same codes as the map.', { n: fmt(N) }))}</p>`;
    $('lnAttributesGoal').innerHTML = `<div id="lnAttributesGoals"></div><div class="lk-ctl" id="lnAttributesCtl2"></div><div id="lnAttributesView2"></div>`;
    K.on('attributes1', (what, v, c) => act(1, what, v, c));
    K.on('attributes2', (what, v, c) => act(2, what, v, c));
    draw();
    questions();
    K.show('attributes');
  }
  I18N.load('attributes').catch(() => {}).then(() => K.ready).then(start);
})();
