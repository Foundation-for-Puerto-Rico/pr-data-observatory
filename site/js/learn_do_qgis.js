/* PR Data Observatory: lesson D2 of the Learn page, "From the observatory to QGIS": the part the visitor does (learn.html; docs/learn.md, "Lessons
   you do"; HANDOFF decision 137). Guess first, read a barrio's code part by part, put the steps of a small job in order, a question on the real map
   and two practice questions, built with the kit (js/learn_kit.js). The codes, the counts and every right answer are in js/learn_do_qgis_data.js,
   computed by learn.py (learn_src/do_judge.js): nothing here is a typed number. Loaded when the lesson is opened (js/learn_page.js). Interface
   words are T() keys of the learn_do_qgis scope (module 'qgis'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.qgis;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnQgisFig')) return;
  const NM = D.names, [ST, CO, ALL] = D.digits;   // the digits of a state, of a municipio and of a barrio
  const S = { pick: D.start, digits: ALL };

  function now() {
    const [barrio, id, n] = D.barrios[S.pick], v = { c: esc(id.slice(0, S.digits)), b: esc(barrio), m: esc(NM[S.pick]), n: fmt(n), all: fmt(D.all) };
    return S.digits === ST ? Th('<b>{c}</b> is Puerto Rico. The codes of all {all} barrios start with it.', v)
      : S.digits === CO ? (n === 1 ? Th('<b>{c}</b> is {m}. The code of its only barrio starts with it.', v) : Th('<b>{c}</b> is {m}. The codes of its {n} barrios start with it.', v))
        : Th('<b>{c}</b> is {b}, in {m}. No other barrio has it.', v);
  }
  function view() {
    const [barrio, id] = D.barrios[S.pick];
    const part = (from, to, label) => `<span class="ln-geoid${to > S.digits ? ' ln-off' : ''}"><b>${esc(id.slice(from, to))}</b><small>${esc(label)}</small></span>`;
    return `<p>${Th('The code of {b}, in {m}:', { b: esc(barrio), m: esc(NM[S.pick]) })}</p>` +
      `<p class="ln-geoids">${part(0, ST, T('Puerto Rico'))}${part(ST, CO, T('municipio'))}${part(CO, ALL, T('barrio'))}</p><p class="lk-now">${now()}</p>`;
  }
  const controls = () =>
    `<div class="lk-row"><span class="lk-lab">${esc(T('Choose a municipio'))}</span>${K.picker('qgis1', 'pick', NM, S.pick, { label: T('Choose a municipio') })}</div>` +
    `<div class="lk-row"><span class="lk-lab">${esc(T('Read the first'))}</span>${K.chips('qgis1', 'digits', D.digits.map(d => ({ v: String(d), label: T('{n} digits', { n: fmt(d) }) })), String(S.digits), T('Read the first'))}</div>`;
  function draw() { $('lnQgisCtl1').innerHTML = controls(); $('lnQgisView1').innerHTML = view(); }
  function act(kind, v) {
    S[kind] = +v;
    draw();
    K.focus($('lnQgisCtl1'), kind === 'pick' ? 'select' : `[data-act="digits"][data-v="${v}"]`);
    K.say(K.plain(now()));
  }

  // ---- the challenge: the steps of a small job, in order ----
  function challenge() {
    const label = {
      download: T('Download the barrios from the Data dictionary'), open: T('Open the file in QGIS'), project: T('Reproject the layer to a projection in meters'),
      area: T('Work out the area of each barrio'), divide: T('Divide the tourism places of each barrio by its area'),
    };
    const s = D.steps;
    K.order($('lnQgisGoal'), {
      id: 'qgisOrder', q: Th('You want the tourism places of each barrio for each km², worked out in QGIS. Put the steps in order.'),
      items: s.start.map(key => ({ key, label: label[key] })), answer: s.answer,
      why: Th('Each step needs the one before it. The projection is easy to forget: the file is in degrees, and an area in square degrees means nothing. For Puerto Rico, choose {crs} (EPSG:{e}).', { crs: esc(D.crs), e: String(D.epsg) }),
    });
  }

  // ---- the questions ----
  function questions() {
    const unit = [
      ['degrees', T('In degrees of longitude and latitude'), Th('Degrees. It is how GeoJSON files store a place, so any program can open them.')],
      ['meters', T('In meters'), Th('Not yet. The file is in degrees. You choose a projection in meters after you open it.')],
      ['pixels', T('In pixels of the screen'), Th('A pixel depends on the screen and the zoom. A file needs positions on the ground: degrees of longitude and latitude.')],
    ];
    K.choose($('lnQgisGuess'), { id: 'qgisGuess', q: Th('You download the file of the barrios. In what does it store where each outline is?'), options: unit.map(([key, label, why]) => ({ label, right: key === D.guess.answer, why })) });
    const b = D.back, u = { b: esc(b.barrio), m: esc(b.municipality), n: fmt(b.answer) };
    K.choose($('lnQgisBack'), {
      id: 'qgisBack',
      q: Th('On the map, click the barrio {b}, in {m}. Its box gives its tourism places. In QGIS, the same number is in the column "assets" of the attribute table. What is it?', u),
      options: b.options.map(x => ({ label: fmt(x), right: x === b.answer, why: x === b.answer ? Th('{n}, on the map and in the file. The map draws the same file you download.', u) : Th('That is another number. The box of {b} gives {n}.', u) })),
    });
    const g = D.practice.degree, j = D.practice.join, [p1, p2] = K.practice('Qgis'), w = { a: fmt(g.lat, 1), o: fmt(g.lng, 1) };
    const deg = [['shorter', T('Shorter')], ['same', T('The same')], ['longer', T('Longer')]];
    K.choose(p1, {
      id: 'qgisP1', q: Th('In Puerto Rico a degree of latitude is about {a} km on the ground. How long is a degree of longitude?', w),
      options: deg.map(([key, label]) => ({
        label, right: key === g.answer,
        why: key === g.answer ? Th('About {o} km. The lines of longitude come together toward the poles, so a shape measured in degrees is stretched one way. That is why you reproject before you measure.', w) : Th('It is not: about {o} km, against {a} km.', w),
      })),
    });
    const y = { d: fmt(j.digits), f: fmt(ALL), n: fmt(D.all) };
    K.choose(p2, {
      id: 'qgisP2', q: Th('Your table has the codes of the municipios, with {d} digits. You join it to the {n} barrios, whose codes have {f}. How many barrios find a row?', y),
      options: j.options.map(x => ({
        label: fmt(x), right: x === j.answer,
        why: x === j.answer ? Th('None. A join looks for the whole code, and a code of {d} digits never equals one of {f}. First give the barrios a column with the first {d} digits of their code, then join by that column.', y)
          : Th('A join does not compare the start of a code. It needs the two codes to be equal, so no barrio finds a row.'),
      })),
    });
  }

  function start() {
    $('lnQgisFig').innerHTML =
      `<p>${Th('To join your own table to the barrios, you need their code, the GEOID. It is made of parts. Read more or fewer of its digits, and see what they name.')}</p>` +
      `<div class="lk-ctl" id="lnQgisCtl1"></div><div id="lnQgisView1"></div>`;
    K.on('qgis1', act);
    draw();
    challenge();
    questions();
    K.show('qgis');
  }
  I18N.load('qgis').catch(() => {}).then(() => K.ready).then(start);
})();
