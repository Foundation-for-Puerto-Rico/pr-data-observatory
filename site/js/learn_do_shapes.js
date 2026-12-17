/* PR Data Observatory: lesson A1 of the Learn page, "Layers and shapes": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 137). Guess first, turn four real layers on and off over a real piece of the map and change the order they are drawn in, a
   challenge, a question on the real map and two practice questions, built with the kit (js/learn_kit.js). The piece of the map, the kind and
   size of every layer, the map's drawing order and every right answer are in js/learn_do_shapes_data.js, computed by learn.py
   (learn_src/do_read.js) from the layers' own files: nothing here is a typed number. Loaded when the lesson is opened (js/learn_page.js).
   Interface words are T() keys of the learn_do_shapes scope (module 'shapes'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.shapes;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnShapesFig')) return;
  const P = D.map, G = P.grid, BY = Object.fromEntries(D.layers.map(l => [l.key, l]));
  const name = () => ({ places: T('Tourism places'), streams: T('Streams'), barrios: T('Barrios'), surfheat: T('Surface heat') });
  const kinds = () => ({ point: T('Points'), line: T('Lines'), area: T('Areas'), grid: T('Grid') });
  const pieces = (l) => ({ point: T('{n} points', { n: fmt(l.n) }), line: T('{n} lines', { n: fmt(l.n) }), area: T('{n} areas', { n: fmt(l.n) }), grid: T('{n} cells', { n: fmt(l.n) }) })[l.kind];
  const GRID = D.layers.filter(l => l.kind === 'grid').map(l => l.key), VECTOR = D.layers.filter(l => l.kind !== 'grid').map(l => l.key);
  // the figure as it starts: the four layers on, in the map's own order (D.order, bottom first). vector, under: the goals reached
  const S = { on: new Set(D.order), flip: false, vector: false, under: false };
  const order = () => (S.flip ? D.order.slice().reverse() : D.order).filter(k => S.on.has(k));

  // ---- the piece of the map: each layer as the map draws it, one over the other ----
  let cells = '';   // the cells of the grid are many: written once
  const part = {
    surfheat: () => {
      if (!cells) for (let r = 0; r < G.rows; r++) for (let c = 0; c < G.cols; c++) { const k = G.cls[r * G.cols + c]; if (k !== '.') cells += `<rect x="${(G.x + c * G.cw).toFixed(1)}" y="${(G.y + r * G.ch).toFixed(1)}" width="${G.cw}" height="${G.ch}" fill="${G.colors[+k]}"/>`; }
      return `<g stroke="#FFFFFF" stroke-width=".6">${cells}</g>`;
    },
    barrios: () => `<g fill="#205D7B" fill-opacity=".14" stroke="#2A2E2E" stroke-width="1.8" stroke-linejoin="round">${P.areas.map(a => `<path d="${a[0]}"><title>${esc(a[1])}</title></path>`).join('')}</g>`,
    streams: () => `<g fill="none" stroke-linecap="round" stroke-linejoin="round">${P.lines.map(d => `<path d="${d}" stroke="#FFFFFF" stroke-width="7"/><path d="${d}" stroke="#338CB3" stroke-width="4"/>`).join('')}</g>`,
    places: () => `<g fill="#FF4D38" stroke="#FFFFFF" stroke-width="1.2">${P.points.map(p => `<circle cx="${p[0]}" cy="${p[1]}" r="4.5"/>`).join('')}</g>`,
  };
  const now = () => { const o = order(); return o.length ? Th('Drawn from the bottom up: <b>{list}</b>.', { list: o.map(k => esc(name()[k])).join(', ') }) : Th('No layer is on.'); };
  const view = () => `<figure class="ln-fig lk-sketch"><svg viewBox="0 0 ${P.w} ${P.h}" role="img" aria-label="${esc(T('A piece of the map: the layers that are on, drawn one over the other'))}">` +
    `<rect width="${P.w}" height="${P.h}" fill="#F4F4F2"/>${order().map(k => part[k]()).join('')}</svg></figure><p class="lk-now">${now()}</p>`;
  const controls = (n) =>
    `<div class="lk-row"><span class="lk-lab">${esc(T('Layers'))}</span>${K.chips('shapes' + n, 'layer', D.layers.map(l => ({ v: l.key, label: name()[l.key] })), S.on, T('Layers on the map'))}</div>` +
    `<div class="lk-row"><span class="lk-lab">${esc(T('Drawing order'))}</span>${K.chips('shapes' + n, 'order', [{ v: 'map', label: T('As the map draws them') }, { v: 'flip', label: T('Upside down') }], S.flip ? 'flip' : 'map', T('Drawing order'))}</div>`;

  // ---- the challenge: two goals, each done once the figure has shown it ----
  const GOALS = [['vector', () => GRID.every(k => !S.on.has(k)) && VECTOR.every(k => S.on.has(k))], ['under', () => S.flip && D.order.every(k => S.on.has(k))]];
  const because = (g) => (g === 'vector' ? Th('Points, lines and areas are left. Each is a shape with its own outline, so it stays sharp at any zoom. The grid is the only layer made of cells.')
    : Th('{g} is now on top. It has a value in every cell, so it hides the other layers. The map draws it first, at the bottom.', { g: esc(name()[D.order[0]]) }));
  const goals = () => K.goals([
    { text: Th('Leave on only the vector layers: the points, the lines and the areas.'), done: S.vector && because('vector') },
    { text: Th('Then turn the four layers on and draw them upside down.'), done: S.under && because('under') },
  ], Th('The order is part of the map: what is drawn last covers what was drawn before.'));

  function draw() {
    for (const n of [1, 2]) { $('lnShapesCtl' + n).innerHTML = controls(n); $('lnShapesView' + n).innerHTML = view(); }
    $('lnShapesGoals').innerHTML = goals();
  }
  function act(n, what, v) {
    if (what === 'layer') { if (!S.on.delete(v)) S.on.add(v); } else S.flip = v === 'flip';
    let said = '';
    if (n === 2) for (const [g, met] of GOALS) if (!S[g] && met()) { S[g] = true; said = T('Done.') + ' ' + K.plain(because(g)); }
    draw();
    K.focus($('lnShapesCtl' + n), `[data-act="${what}"][data-v="${v}"]`);
    K.say(said || K.plain(now()));
  }

  // ---- the questions ----
  function questions() {
    const g = D.guess, most = BY[g.answer];
    K.choose($('lnShapesGuess'), {
      id: 'shapesGuess',
      q: Th('The map can draw these four layers together. Which one holds the most pieces?'),
      options: D.layers.map(l => ({
        label: name()[l.key], right: l.key === g.answer,
        why: l.key === g.answer ? Th('{layer} is a grid: it gives a value to every cell of {m} m of land, {n} in all. That is about {t} times the points of Tourism places.', { layer: esc(name()[l.key]), m: fmt(D.cells.m), n: esc(pieces(l)), t: fmt(g.times) })
          : Th('{layer} holds {n}. {other} holds many more: {m}.', { layer: esc(name()[l.key]), n: esc(pieces(l)), other: esc(name()[most.key]), m: esc(pieces(most)) }),
      })),
    });
    const b = D.back;
    K.choose($('lnShapesBack'), {
      id: 'shapesBack',
      q: Th('Open the four layers on the map. Which layer is drawn under all the others?'),
      options: D.layers.map(l => ({
        label: name()[l.key], right: l.key === b.answer,
        why: l.key === b.answer ? Th('{layer} is under the others. A grid covers the land without gaps, so the map draws it first and the shapes over it.', { layer: esc(name()[l.key]) })
          : Th('{layer} is drawn over {under}: you can see its shapes on top of the colored cells.', { layer: esc(name()[l.key]), under: esc(name()[b.answer]) }),
      })),
    });
    const s = D.practice.sort, r = D.practice.river, [p1, p2] = K.practice('Shapes');
    const other = { schools: T('Public schools'), transit: T('Transit routes'), power: T('Transmission lines'), flood: T('Flood zones'), protected: T('Protected areas'), landcover: T('Land cover') };
    const kk = kinds(), groups = Object.keys(kk).map(k => ({ key: k, label: kk[k] }));
    K.group(p1, {
      id: 'shapesP1', answer: s.answer,
      q: Th('Other layers of the observatory. How does each one draw its things?'),
      items: s.items.map(k => ({ key: k, label: other[k] })), groups,
      why: groups.map(gr => esc(gr.label + ': ' + s.items.filter(k => s.answer[k] === gr.key).map(k => other[k]).join(', '))).join('. ') + '. ' + Th('A layer keeps to one kind. Each kind here is read from the layer\'s own file.'),
    });
    const whyOf = {
      point: Th('A point marks something small at the scale of the map. A river is long.'),
      line: Th('A line. The observatory\'s streams are {n}. On a map zoomed in to one bridge, the same river could be an area with two banks.', { n: esc(pieces(BY.streams)) }),
      area: Th('On a map of the whole island a river is too narrow to show its two banks. Zoomed in to one bridge, it could be an area.'),
      grid: Th('A grid gives a value to every cell of land. A river is one thing with a path.'),
    };
    K.choose(p2, {
      id: 'shapesP2',
      q: Th('On a map of all of Puerto Rico, how is a river drawn?'),
      options: groups.map(gr => ({ label: gr.label, right: gr.key === r.answer, why: whyOf[gr.key] })),
    });
  }

  function start() {
    const rows = D.layers.map(l => `<tr><th scope="row">${esc(name()[l.key])}</th><td>${esc(kinds()[l.kind])}</td><td>${esc(pieces(l))}</td></tr>`).join('');
    $('lnShapesFig').innerHTML =
      `<p>${Th('A real piece of the map, {km} km across, around {place} in {m}. Turn the layers off and on, and change the order they are drawn in.', { km: fmt(P.km, 1), place: esc(D.at.place), m: esc(D.at.municipality) })}</p>` +
      `<div class="lk-ctl" id="lnShapesCtl1"></div><div id="lnShapesView1"></div>` +
      `<table class="ln-table ln-wrap"><caption>${esc(T('The four layers, in all of Puerto Rico'))}</caption><thead><tr><th scope="col">${esc(T('Layer'))}</th><th scope="col">${esc(T('Drawn as'))}</th><th scope="col">${esc(T('It holds'))}</th></tr></thead><tbody>${rows}</tbody></table>` +
      `<p class="ln-small">${esc(T('Surface heat is a grid of {a} cells across and {d} down, each {m} m wide. Only the cells on land have a value. The colors here run from the coolest cell of this piece to the warmest.', { a: fmt(D.cells.across), d: fmt(D.cells.down), m: fmt(D.cells.m) }))}</p>`;
    $('lnShapesGoal').innerHTML = `<div id="lnShapesGoals"></div><div class="lk-ctl" id="lnShapesCtl2"></div><div id="lnShapesView2"></div>`;
    const a = $('lnShapesTry');   // the four layers open over the same piece of the map
    if (a) a.href = `index.html#c=${D.at.lat},${D.at.lng},14&l=places,watersheds,barrios,surfheat`;
    K.on('shapes1', (what, v) => act(1, what, v));
    K.on('shapes2', (what, v) => act(2, what, v));
    draw();
    questions();
    K.show('shapes');
  }
  I18N.load('shapes').catch(() => {}).then(() => K.ready).then(start);
})();
