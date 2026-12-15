/* PR Data Observatory: lesson A3 of the Learn page, "How shapes relate": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, move a point along a real line across the edge two barrios share and past the drawn coast, a challenge,
   a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The outlines, what holds the point at every
   stop of the line (tested with the map's own point-in-polygon code) and every right answer are in js/learn_do_relations_data.js, computed by
   learn.py (learn_src/do_read.js): nothing here is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface words are
   T() keys of the learn_do_relations scope (module 'relations'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.relations;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnRelationsFig')) return;
  const ST = D.stops, P = D.map, LAST = ST.length - 1;
  const where = (s) => ST.findIndex(x => x.s === s);
  // the figure as it starts: the point in the middle of the first barrio, between the shared edge and the coast. edge, out: the goals reached
  const S = { at: Math.round((where('edge') + where('coast')) / 2), edge: null, out: null };
  const nm = (i) => esc(D.names[i]);

  function says() {
    const s = ST[S.at];
    return s.s === 'in' ? Th('The point is <b>inside {a}</b>.', { a: nm(s.a) })
      : s.s === 'edge' ? Th('The point is <b>on the edge</b> that {ab} share. It touches both outlines.', { ab: esc(K.list([D.names[s.a], D.names[s.b]])) })
        : s.s === 'coast' ? Th('The point is <b>on the drawn coast</b>, the edge of {a}.', { a: nm(s.a) })
          : Th('The point is <b>in no barrio</b>, {m} m from the nearest outline.', { m: fmt(s.near) });
  }
  function view() {
    const s = ST[S.at], held = new Set(s.s === 'out' ? [] : s.s === 'edge' ? [s.a, s.b] : [s.a]);
    const shapes = P.d.map((d, i) => `<path d="${d}" fill="${held.has(i) ? (held.size > 1 ? '#BDE0F2' : '#8FCAE8') : '#F4F4F2'}"><title>${nm(i)}</title></path>`).join('');
    return `<figure class="ln-fig lk-sketch lk-narrow"><svg viewBox="0 0 ${P.w} ${P.h}" role="img" aria-label="${esc(T('Barrios of {m} and the sea to the north, with a point on a line from south to north', { m: D.municipality }))}">` +
      `<rect width="${P.w}" height="${P.h}" fill="#DCE9F1"/><g stroke="#2A2E2E" stroke-width="1.2" stroke-linejoin="round">${shapes}</g>` +
      `<line x1="${P.x}" y1="${ST[0].y}" x2="${P.x}" y2="${ST[LAST].y}" stroke="#2A2E2E" stroke-width="1.5" stroke-dasharray="5 4"/>` +
      `<circle cx="${P.x}" cy="${s.y}" r="8" fill="#FF4D38" stroke="#FFFFFF" stroke-width="2.5"/></svg></figure><p class="lk-now">${says()}</p>`;
  }
  const move = (n, by, label, text, off) => `<button type="button" class="lk-pm" data-lk="relations${n}" data-act="step" data-v="${by}" aria-label="${esc(label)}" aria-disabled="${off}">${text}</button>`;
  const controls = (n) => `<div class="lk-row"><span class="lk-lab">${esc(T('Move the point'))}</span>` +
    move(n, -1, T('One step south'), '−', S.at <= 0) +
    K.slider('relations' + n, 'at', { min: 0, max: LAST, step: 1, value: S.at, label: T('The point on the line, from south to north'), text: K.plain(says()) }) +
    move(n, 1, T('One step north'), '+', S.at >= LAST) + `</div>`;

  // ---- the challenge: two goals, each done once the point has been there ----
  const GOALS = [['edge', (s) => s.s === 'edge'], ['out', (s) => s.s === 'out']];
  const because = (g, s) => (g === 'edge' ? Th('The edge belongs to the outline of {a} and to the outline of {b}. A count by area needs a rule for a point that falls exactly on it.', { a: nm(s.a), b: nm(s.b) })
    : Th('The point is past the drawn coast, {m} m from the nearest outline, so no barrio holds it. A place there is still counted in its municipio.', { m: fmt(s.near) }));
  const goals = () => K.goals([
    { text: Th('Put the point exactly on the edge the two barrios share.'), done: S.edge && because('edge', S.edge) },
    { text: Th('Then move it until it is in no barrio.'), done: S.out && because('out', S.out) },
  ], Th('Inside, on the edge, outside: a point and an area relate in one of three ways.'));

  function draw(used, sliding) {
    for (const n of [1, 2]) {
      const box = $('lnRelationsCtl' + n);
      if (sliding && n === used) {   // the slider in use stays in place while it moves: only what it changed is updated
        const r = box.querySelector && box.querySelector('.lk-range');
        if (r) { r.setAttribute('aria-valuetext', K.plain(says())); box.querySelectorAll('.lk-pm').forEach(b => b.setAttribute('aria-disabled', String(+b.dataset.v < 0 ? S.at <= 0 : S.at >= LAST))); }
      }
      else box.innerHTML = controls(n);
      $('lnRelationsView' + n).innerHTML = view();
    }
    $('lnRelationsGoals').innerHTML = goals();
  }
  function act(n, what, v, control, how) {
    const to = what === 'step' ? S.at + (+v) : +v;
    if (!(to >= 0 && to <= LAST)) return;
    S.at = to;
    let said = '';
    if (n === 2) for (const [g, met] of GOALS) if (!S[g] && met(ST[S.at])) { S[g] = ST[S.at]; said = T('Done.') + ' ' + K.plain(because(g, S[g])); }
    draw(n, how === 'input');
    if (what === 'step') K.focus($('lnRelationsCtl' + n), `[data-act="step"][data-v="${v}"]`);
    K.say(said || K.plain(says()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, pl = D.places;
    K.choose($('lnRelationsGuess'), {
      id: 'relationsGuess',
      q: Th('The observatory counts {n} tourism places. To count them by barrio, it asks of each point which barrio outline it falls inside. How many points fall in no barrio?', { n: fmt(pl.counted) }),
      options: g.options.map(x => ({
        label: fmt(x), right: x === g.answer,
        why: x === g.answer ? Th('{x} points, {p}% of the places, fall in no barrio. Most stand on the shore, just past the drawn coast: half of them are {m} m or less from an outline.', { x: fmt(x), p: fmt(g.share, 1), m: fmt(pl.median_m) })
          : x === pl.no_point ? Th('{x} places have no point at all, and no barrio. Many more have a point that falls outside every outline.', { x: fmt(x) })
            : x < pl.no_point ? Th('Some do. An outline is a drawing of the coast, and some places stand just past it.')
              : Th('{x} would be one place in every ten. The outlines miss far fewer.', { x: fmt(x) }),
      })),
    });
    const b = D.back, v = { name: esc(b.name), a: fmt(b.answer), list: esc(K.list(b.list)) };
    K.choose($('lnRelationsBack'), {
      id: 'relationsBack',
      q: Th('On the map, find {name}. How many municipios share an edge with it?', v),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('{name} touches {a} municipios: {list}. Build my region can merge any of them with it and erase the edges between them.', v)
          : x < b.answer ? Th('Go all the way around its outline: {name} touches more.', v)
            : Th('{name} touches fewer. Two municipios that meet only across a third are not neighbors.', v),
      })),
    });
    const r = D.practice.region, l = D.practice.left, [p1, p2] = K.practice('Relations'), pc = (x) => T('{x}%', { x: fmt(x, 1) });
    const w = { names: esc(K.list(r.names)), rates: K.list(r.rates.map(x => fmt(x, 1) + '%')), people: K.list(r.residents.map(x => fmt(x))) };
    K.choose(p1, {
      id: 'relationsP1',
      q: Th('You merge {names} into one region. Their poverty rates are {rates}. Their residents are {people}. What is the poverty rate of the region?', w),
      options: r.options.map(x => ({
        label: pc(x), right: x === r.answer,
        why: x === r.answer ? Th('Each rate counts by its residents. {a} has most of the people, so the region stays close to its rate. Build my region estimates a rate this way.', { a: esc(r.names[0]) })
          : x === r.plain ? Th('{x} is the plain average of the three rates. It counts a small municipio as much as a large one.', { x: pc(x) })
            : Th('{x} is the highest of the three rates. The rate of a region lies between its lowest and its highest.', { x: pc(x) }),
      })),
    });
    const u = { name: esc(l.name), n: fmt(l.count), b: fmt(l.in_barrios), a: fmt(l.answer) };
    K.estimate(p2, {
      id: 'relationsP2', answer: l.answer, within: 0,
      q: Th('{name} has {n} tourism places. Its barrios hold {b} of them. How many of its places are in no barrio?', u),
      why: Th('{n} less {b} is {a}. Those places are counted in the municipio, and their points fall in no barrio outline.', u),
    });
  }

  function start() {
    $('lnRelationsFig').innerHTML =
      `<p>${Th('A real line in {m}, from south to north: it starts in {b}, crosses into {a} and ends in the sea. Move the point along it and watch which barrio holds it.', { m: esc(D.municipality), a: esc(D.first), b: esc(D.second) })}</p>` +
      `<div class="lk-ctl" id="lnRelationsCtl1"></div><div id="lnRelationsView1"></div>` +
      `<p class="ln-small">${esc(T('Tested at each stop with the map\'s own point-in-polygon code, on the barrio outlines of the map.'))}</p>`;
    $('lnRelationsGoal').innerHTML = `<div id="lnRelationsGoals"></div><div class="lk-ctl" id="lnRelationsCtl2"></div><div id="lnRelationsView2"></div>`;
    K.on('relations1', (what, v, c, how) => act(1, what, v, c, how));
    K.on('relations2', (what, v, c, how) => act(2, what, v, c, how));
    draw(0, false);
    questions();
    K.show('relations');
  }
  I18N.load('relations').catch(() => {}).then(() => K.ready).then(start);
})();
