/* PR Data Observatory: lesson D3 of the Learn page, "Steps that give a result": the part the visitor does (learn.html; docs/learn.md, "Lessons you do";
   HANDOFF decision 138). Guess first, change one step of a list of five and see which ones are worked out again, two goals with a second list, a question
   on the Workflows page and two practice questions, built with the kit (js/learn_kit.js). What every step gives and every right answer are in
   js/learn_do_workflow_data.js, computed by learn.py (learn_src/do_flow.js) with the Workflows page's own code: nothing here is a typed number.
   Loaded when the lesson is opened (js/learn_page.js). Interface words are T() keys of the learn_do_workflow scope (module 'workflow'). */
(function () {
  'use strict';
  const K = window.LearnKit, D = window.LEARN_DO && window.LEARN_DO.workflow;
  const $ = (id) => document.getElementById(id);
  if (!K || !D || !$('lnWorkflowFig')) return;
  const fresh = () => ({ size: D.start.size, area: D.start.area, from: -1 });   // from: the step changed last, counted from zero
  const S = { 1: fresh(), 2: fresh(), few: false, more: false };   // the list of the figure, the list of the challenge, and its two goals
  const at = (size, area) => D.states[size + ' ' + area];
  const P = { p: fmt(D.pct[0]), q: fmt(D.pct[1], 1) };
  const areaName = (a) => (a === D.areas[0] ? T('FEMA\'s {p}% flood area', P) : T('FEMA\'s {p}% or {q}% flood area', P));

  // ---- the list of steps, with what each one gives ----
  function steps(n) {
    const { size, area } = S[n], s = at(size, area), v = { a: fmt(s.all), k: fmt(s.kept), i: fmt(s.inside), m: fmt(s.municipios), x: fmt(size), w: areaName(area) };
    const table = `<table class="ln-table"><thead><tr><th scope="col">${esc(T('Municipio'))}</th><th scope="col">${esc(T('Places'))}</th><th scope="col">${esc(T('Inside'))}</th></tr></thead><tbody>` +
      s.top.map(([name, all, inside]) => `<tr><th scope="row">${esc(name)}</th><td>${fmt(all)}</td><td>${fmt(inside)}</td></tr>`).join('') + `</tbody></table>`;
    return [
      [T('Source: a set of places'), T('Public schools'), T('{a} schools.', v)],
      [T('Keep the rows where'), T('students is greater than {x}', v), T('{k} of {a} schools kept.', v)],
      [T('Mark the ones that lie inside'), v.w, T('{i} of {k} schools lie inside.', v)],
      [T('Summarize by municipio'), T('count only'), T('{m} municipios have at least one of these schools. The ones with the most inside:', v), table],
      [T('Output: a table to download'), T('Schools in the flood area'), T('A table with {m} rows, one for each municipio.', v)],
    ];
  }
  const view = (n) => `<p class="lk-now">${now(n)}</p><ol class="lk-steps">` + steps(n).map(([op, set, gives, more], i) => {
    const from = S[n].from, again = from >= 0 && i >= from;
    return `<li class="${again ? 'lk-again' : ''}"><b>${esc(op)}</b> <span class="lk-set">${esc(set)}</span>${from < 0 ? '' : ` <span class="lk-tag">${esc(again ? T('Worked out again') : T('As before'))}</span>`}<p>${esc(gives)}</p>${more || ''}</li>`;
  }).join('') + `</ol>`;
  const now = (n) => (S[n].from < 0 ? Th('Read what each step gives. Then use the buttons to change one.')
    : S[n].from === 1 ? Th('<b>You changed the second step.</b> The first gives what it gave before. The second, and every step after it, were worked out again.')
      : Th('<b>You changed the third step.</b> The first two give what they gave before. The third, and the steps after it, were worked out again.'));
  const controls = (n) =>
    `<div class="lk-row"><span class="lk-lab">${esc(T('Second step: more students than'))}</span>${K.chips('workflow' + n, 'size', D.sizes.map(x => ({ v: String(x), label: fmt(x) })), String(S[n].size), T('Second step: more students than'))}</div>` +
    `<div class="lk-row"><span class="lk-lab">${esc(T('Third step: the area'))}</span>${K.chips('workflow' + n, 'area', D.areas.map(a => ({ v: a, label: areaName(a) })), S[n].area, T('Third step: the area'))}</div>`;

  // ---- the challenge, with a list of its own ----
  const goals = () => {
    const v = { a: fmt(at(S[2].size, S[2].area).all) };
    return K.goals([
      { text: Th('Change the second step so that fewer than half of the {a} schools stay on the list.', v), done: S.few && Th('The second step decides who stays. Every step after it works only with the schools that are left.') },
      { text: Th('Then make more schools lie inside, without changing how many stay on the list.'), done: S.more && Th('You changed the third step and nothing before it. The list is the same, and a larger area holds more of its schools.') },
    ], Th('You asked several questions with the same list of steps. That is what a workflow is for.'));
  };
  function draw(which) {
    for (const n of which) { $('lnWorkflowCtl' + n).innerHTML = controls(n); $('lnWorkflowView' + n).innerHTML = view(n); }
    $('lnWorkflowGoals').innerHTML = goals();
  }
  function act(n, kind, v) {
    const me = S[n], was = at(me.size, me.area); let reached = false;
    if (String(me[kind]) !== v) {
      me[kind] = kind === 'size' ? +v : v; me.from = kind === 'size' ? 1 : 2;
      const s = at(me.size, me.area);
      if (n === 2 && s.kept < D.half) {
        if (!S.few) S.few = reached = true;
        if (!S.more && s.kept === was.kept && s.inside > was.inside) S.more = reached = true;
      }
    }
    draw([n]);
    K.focus($('lnWorkflowCtl' + n), `[data-act="${kind}"][data-v="${v}"]`);
    const s = at(me.size, me.area);
    K.say((reached ? T('Done.') + ' ' : '') + K.plain(now(n)) + ' ' + T('{k} of {a} schools kept.', { k: fmt(s.kept), a: fmt(s.all) }) + ' ' + T('{i} of {k} schools lie inside.', { i: fmt(s.inside), k: fmt(s.kept) }));
  }

  // ---- the questions ----
  function questions() {
    const change = [
      ['one', T('Only the second'), Th('The third step works with the list that the second one leaves. With another list, it gives another result, and so do the ones after it.')],
      ['after', T('The second and the ones after it'), Th('Each step takes what the step before it gave. The first does not depend on the second, so it stays as it was.')],
      ['all', T('All of them'), Th('The first step comes before the change. It still gives the same places.')],
    ];
    K.choose($('lnWorkflowGuess'), { id: 'workflowGuess', q: Th('A list of steps turns a file into a table. You change the second step. Which results can change?'), options: change.map(([key, label, why]) => ({ label, right: key === D.guess.answer, why })) });
    const b = D.back, u = { m: esc(b.municipality), f: esc(b.first), n: fmt(b.answer), a: fmt(b.all) };
    K.choose($('lnWorkflowBack'), {
      id: 'workflowBack',
      q: Th('Open the schools example and read the table under "Summarize by municipio". How many schools of {m} lie inside the flood area?', u),
      options: b.options.map(x => ({
        label: fmt(x), right: x === b.answer,
        why: x === b.answer ? Th('{n} of its {a} schools. The column "Places" counts them all, and the column "Inside" counts the ones that were marked.', u)
          : x === b.all ? Th('That is the column "Places": all the schools of {m}. The column "Inside" gives {n}.', u) : Th('That is another row of the table. The row of {m} gives {n}.', u),
      })),
    });
    const o = D.practice.order, c = D.practice.can, [p1, p2] = K.practice('Workflow');
    const label = { source: T('Source: the historic places'), within: T('Mark the ones that lie inside the flood area'), group: T('Summarize by municipio'), output: T('Output: a table to download') };
    K.order(p1, {
      id: 'workflowP1', q: Th('You want to know how many historic places of each municipio lie inside the flood area. Put the steps in order.'),
      items: o.start.map(key => ({ key, label: label[key] })), answer: o.answer,
      why: Th('The places come first. They need their mark before you count them: a table made earlier would not say how many lie inside. The output comes last, because it needs the table.'),
    });
    K.group(p2, {
      id: 'workflowP2', q: Th('Which of these questions can you answer on the Workflows page?'),
      items: [
        { key: 'libraries', label: T('How many public libraries does each municipio have?') },
        { key: 'distance', label: T('How far is each school from a fire station?') },
        { key: 'historic', label: T('How many historic places lie inside a protected area?') },
        { key: 'flooded', label: T('Which schools have flooded before?') },
      ],
      groups: [{ key: 'yes', label: T('Yes') }, { key: 'no', label: T('No') }],
      answer: c.answer,
      why: Th('The steps keep, mark and count places by municipio. None of them measures a distance. A flood area says where the ground could flood, not which building did.'),
    });
  }

  function start() {
    $('lnWorkflowFig').innerHTML =
      `<p>${Th('This list asks how many of the larger public schools of each municipio stand in a flood area. Change the second or the third step, and see which results follow.')}</p>` +
      `<div class="lk-ctl" id="lnWorkflowCtl1"></div><div id="lnWorkflowView1"></div>`;
    $('lnWorkflowGoal').innerHTML = `<div id="lnWorkflowGoals"></div><div class="lk-ctl" id="lnWorkflowCtl2"></div><div id="lnWorkflowView2"></div>`;
    K.on('workflow1', (kind, v) => act(1, kind, v));
    K.on('workflow2', (kind, v) => act(2, kind, v));
    draw([1, 2]);
    questions();
    K.show('workflow');
  }
  I18N.load('workflow').catch(() => {}).then(() => K.ready).then(start);
})();
