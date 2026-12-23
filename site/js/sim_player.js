/* PR Data Observatory: the play control of the Simulations page (simulations.html; docs/simulations.md). One row of numbered steps and a Play button, for any
   simulation that moves through a few steps: the page says what a step is and draws it. Nothing starts on its own.

     const p = SimPlayer.create(el, { steps: ['1', '2'], names: ['Category 1', …], group: 'Hurricane category', ms: 1800, start: 0, on: (i, playing) => … });
     p.go(i)  p.play()  p.stop()  p.at

   The steps are radio buttons, so the arrow keys move between them and a screen reader says which one is on. Play starts again from the first step when it is
   on the last one, and stops at the end. */
(function (root) {
  'use strict';
  /** The step after i while playing: null at the end. */
  const next = (i, n) => (i + 1 < n ? i + 1 : null);

  function create(el, o) {
    const doc = el.ownerDocument, tr = root.T || ((s) => s), esc_ = root.esc || ((s) => String(s));
    const n = o.steps.length, name = 'sim-' + (create.k = (create.k || 0) + 1);
    let at = o.start || 0, timer = null;
    el.classList.add('sim-player');
    el.innerHTML = `<button type="button" class="btn sim-play"></button><fieldset class="sim-steps"><legend>${esc_(o.group)}</legend>${o.steps.map((s, i) =>
      `<label title="${esc_(o.names[i])}"><input type="radio" name="${name}" value="${i}" aria-label="${esc_(o.names[i])}"${i === at ? ' checked' : ''}><span>${esc_(s)}</span></label>`).join('')}</fieldset>`;
    const btn = el.querySelector('.sim-play'), radios = [...el.querySelectorAll('input')];
    const face = () => { btn.innerHTML = `<span class="ms-icon" aria-hidden="true">${timer ? 'pause' : 'play_arrow'}</span>${esc_(tr(timer ? 'Pause' : 'Play'))}`; };
    function set(i) { at = i; radios[i].checked = true; o.on(i, !!timer); }
    function stop() { if (timer) { root.clearTimeout(timer); timer = null; face(); } }
    function tick() { const k = next(at, n); if (k == null) { stop(); return; } timer = root.setTimeout(tick, o.ms || 1800); set(k); if (next(k, n) == null) stop(); }
    function play() { if (timer) return; timer = root.setTimeout(tick, o.ms || 1800); face(); if (next(at, n) == null) set(0); }
    btn.addEventListener('click', () => (timer ? stop() : play()));
    radios.forEach((r, i) => r.addEventListener('change', () => { stop(); set(i); }));
    doc.addEventListener('visibilitychange', () => { if (doc.hidden) stop(); });
    face();
    return { go(i) { stop(); set(i); }, play, stop, get at() { return at; } };
  }
  root.SimPlayer = { create, next };
})(typeof window !== 'undefined' ? window : globalThis);
