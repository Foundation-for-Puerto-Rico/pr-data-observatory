/* PR Data Observatory: saving the map to an account (docs/accounts.md). Loaded on the map page by js/account.js, only where accounts are set up.

   Two kinds of saved map, never mixed:
     "On this device"         the saves the map always had (twin.maps in this browser; js/ws_map.js). Untouched by this file.
     "Saved to your account"  one private row in the account service. The address of the page then carries ?map=<id>. The id is a name for the
                              map, not a key to it: the service checks on every request that the map belongs to the signed-in person.

   What is saved: the map's own address (every layer, style, filter, year, base map and position is in it: docs/view-state.md), the Insights
   filters, the name, and the datasets it reads with the version of the published data. Never the data itself.

   The status beside the name tells the truth: "Saved" only after the service answered; "Offline" and "Couldn't save" keep the edit in this
   browser and offer Retry; an edit made from an older copy (another tab, another device) is never written over the newer one. */
(function () {
  'use strict';
  const A = window.Account; if (!A || !document.getElementById('wsBar') || window.AccountMaps) return;
  const t = A.t, esc = A.esc, el = (id) => document.getElementById(id), WS = () => window.Workspace;
  const SCHEMA = 1, WAIT = 2500, PEND = A.MINE + 'pending.';
  // status: none (not an account map) | loading | saved | dirty | saving | offline | error | conflict | locked (signed out or suspended)
  const M = { id: null, revision: 0, title: '', sig: '', status: 'none', error: null, timer: 0, poll: 0, saving: false, again: false, dataVersion: null, key: null };

  const idInUrl = () => { const v = new URLSearchParams(location.search).get('map'); return v && /^[0-9a-f-]{36}$/i.test(v) ? v.toLowerCase() : null; };
  function setUrl(id) { const u = new URL(location.href); if (id) u.searchParams.set('map', id); else u.searchParams.delete('map'); history.replaceState(null, '', u.pathname + u.search + u.hash); }
  const filters = () => { const W = WS() && WS().filters; return W ? { key: W.key || null, regions: [...(W.regions || [])], range: W.range || null, view: !!W.view } : null; };
  const sigNow = () => location.hash + '|' + JSON.stringify(filters()) + '|' + (WS() ? WS().maps.name() : '');
  /** The datasets and layers the address names, with the version of the published data, so a later reader knows what the map was made from. */
  function sources(hash) {
    const p = new URLSearchParams(String(hash).replace(/^#/, '')), out = [];
    (p.get('e') || '').split(',').filter(Boolean).forEach(x => out.push({ kind: 'dataset', key: x.split('.')[0], data_version: M.dataVersion }));
    (p.get('l') || '').split(',').filter(Boolean).forEach(x => out.push({ kind: 'layer', key: x, data_version: M.dataVersion }));
    return out.slice(0, 200);
  }
  async function capture() {
    const hash = await WS().maps.here();
    return { state: { schema: SCHEMA, app: 'pr-data-observatory', page: 'map', hash, filters: filters(), name: WS().maps.name(), language: A.lang(), saved_with: (document.querySelector('script[src*="ws_map.js"]') || {}).src ? 'ws_map' : 'map' }, sources: sources(hash), schema: SCHEMA };
  }
  /** A small picture of the map as it is on screen, drawn in the browser from the map's own canvases. Null when the browser will not let it be read. */
  function thumbnail() {
    try {
      const box = el('map'); if (!box) return null;
      const R = box.getBoundingClientRect(), W = 480, H = Math.max(180, Math.min(360, Math.round(W * R.height / Math.max(1, R.width)))), cv = document.createElement('canvas'), g = cv.getContext('2d'), k = W / R.width;
      cv.width = W; cv.height = H; g.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--ws-bg') || '#11161B'; g.fillRect(0, 0, W, H);
      let drawn = 0;
      box.querySelectorAll('canvas, img.leaflet-image-layer').forEach(c => { const r = c.getBoundingClientRect(); if (!r.width || !r.height || getComputedStyle(c).visibility === 'hidden') return; try { g.drawImage(c, (r.left - R.left) * k, (r.top - R.top) * k, r.width * k, r.height * k); drawn++; } catch (e) { /* an image this page may not read: left out */ } });
      if (!drawn) return null;
      for (const qv of [0.72, 0.55, 0.4]) { const u = cv.toDataURL('image/jpeg', qv); if (u.length <= 140000 && /^data:image\/jpeg;base64,/.test(u)) return u; }
      return null;
    } catch (e) { return null; }
  }

  // ── The status beside the map's name ─────────────────────────────────────────────────────────────────────────────────
  const LABEL = { loading: 'Opening…', saved: 'Saved to your account', dirty: 'Unsaved changes', saving: 'Saving…', offline: 'Offline: changes kept on this device', error: "Couldn't save", conflict: 'Changed somewhere else', locked: 'Not saving' };
  function chip() {
    let c = el('acctSave');
    if (!c) { c = document.createElement('span'); c.id = 'acctSave'; c.className = 'acct-save'; c.setAttribute('role', 'status'); c.setAttribute('aria-live', 'polite'); c.setAttribute('translate', 'no'); c.dataset.t = 'skip'; const n = el('wsName'); n.parentNode.insertBefore(c, n.nextSibling); }
    if (M.status === 'none') { c.hidden = true; c.innerHTML = ''; return; }
    c.hidden = false; c.dataset.status = M.status;
    const act = M.status === 'offline' || M.status === 'error' ? `<button type="button" data-a="retry">${esc(t('Retry'))}</button>` : M.status === 'conflict' ? `<button type="button" data-a="resolve">${esc(t('Choose what to keep'))}</button>` : M.status === 'locked' && !A.user ? `<button type="button" data-a="signin">${esc(t('Sign in'))}</button>` : '';
    c.innerHTML = `<i class="acct-dot" aria-hidden="true"></i><span>${esc(t(LABEL[M.status]))}</span>${act}`;
    c.title = M.error ? M.error.say : M.status === 'saved' ? t('Private. Only you can open this map.') : '';
    const b = c.querySelector('button'); if (b) b.onclick = () => (b.dataset.a === 'retry' ? save(true) : b.dataset.a === 'resolve' ? resolve() : A.signIn({ why: t('Sign in again to keep saving this map to your account.') }).then(() => save(true), () => {}));
    const sv = el('wsSave'); if (sv) { const l = sv.querySelector('.lbl'); if (l) l.textContent = t(M.id ? 'Save now' : 'Save'); }
  }
  const set = (status, error) => { M.status = status; M.error = error || null; chip(); };

  // ── Saving ───────────────────────────────────────────────────────────────────────────────────────────────────────────
  /** The edit is written in this browser first, so a closed tab, a lost connection or an expired session cannot lose it. */
  function keepLocal() { if (M.id) A.store.set(PEND + M.id, { hash: location.hash, filters: filters(), name: WS().maps.name(), base: M.revision, at: Date.now() }); }
  function changed() {
    if (!M.id || M.status === 'loading' || M.status === 'conflict') return;
    const s = sigNow(); if (s === M.sig) { M.seen = s; return; }
    if (s === M.seen && M.status !== 'saved') return;   // the same unsaved edit as at the last look: the countdown to save it is already running
    M.seen = s;
    keepLocal();
    if (M.status !== 'locked') set(M.status === 'offline' || M.status === 'error' ? M.status : 'dirty');
    clearTimeout(M.timer); M.timer = setTimeout(() => save(false), WAIT);
  }
  async function save(byHand) {
    if (!M.id) return;
    if (M.saving) { M.again = true; return; }
    if (!A.user) { set('locked', A.fault({ kind: 'session' })); return; }
    M.saving = true; M.again = false; clearTimeout(M.timer); set('saving');
    try {
      const c = await capture(), sent = sigNow();
      const r = await A.maps.save(M.id, M.revision, { state: c.state, sources: c.sources, schema: c.schema, thumbnail: thumbnail(), title: c.state.name || M.title });
      M.revision = r.revision; M.title = r.title; M.sig = sent;
      if (sigNow() === sent) { A.store.del(PEND + M.id); set('saved'); } else { keepLocal(); set('dirty'); M.again = true; }   // "Saved" only for what the service has
      if (byHand) A.toast(t('Saved to your account: {name}', { name: r.title }), 'ok');
    } catch (e) {
      const f = A.fault(e);
      if (f.kind === 'revision_conflict') { set('conflict', f); resolve(); }
      else if (f.kind === 'offline' || f.kind === 'unavailable') set('offline', f);
      else if (f.kind === 'session' || f.kind === 'not_signed_in' || f.kind === 'account_not_active') set('locked', f);
      else if (f.kind === 'not_found' || f.kind === 'in_trash') { set('error', f); gone(f); }
      else set('error', f);
      if (byHand || f.kind === 'storage_full' || f.kind === 'map_too_large') A.toast(f.say, 'error', 7000);
    } finally { M.saving = false; if (M.again && (M.status === 'saved' || M.status === 'dirty')) { M.again = false; clearTimeout(M.timer); M.timer = setTimeout(() => save(false), 600); } }
  }
  /** The map was changed elsewhere since this tab opened it. Nothing is overwritten: the person keeps their version as a separate map, or loads the newer one. */
  async function resolve() {
    if (el('acctConflict')) return;
    const d = A.dialog('acct-confirm', t('This map was changed somewhere else')); d.id = 'acctConflict';
    d.innerHTML = `<div class="acct-form"><h2>${esc(t('This map was changed somewhere else'))}</h2>
      <p class="acct-lead">${esc(t('Another tab or device saved a newer version of “{name}” after this one was opened. Your changes here are safe in this browser. Choose what to keep.', { name: M.title }))}</p>
      <button type="button" class="acct-choice" data-a="copy"><b>${esc(t('Keep my version as a separate map'))}</b><span>${esc(t('Saves what is on screen as a new private map. The newer version stays as it is.'))}</span></button>
      <button type="button" class="acct-choice" data-a="theirs"><b>${esc(t('Open the newer version'))}</b><span>${esc(t('Replaces what is on screen with the version saved elsewhere. Your changes in this tab are dropped.'))}</span></button>
      <div class="acct-row"><button type="button" class="acct-quiet" data-a="later">${esc(t('Decide later'))}</button></div></div>`;
    d.querySelectorAll('[data-a]').forEach(b => { b.onclick = async () => {
      const a = b.dataset.a; if (a === 'later') return d.close();
      d.querySelectorAll('button').forEach(x => { x.disabled = true; });
      try {
        if (a === 'copy') {
          const c = await capture(), title = t('{name} (my copy)', { name: M.title }).slice(0, 120), was = M.id;
          const r = await A.maps.create({ key: M.key || (M.key = A.maps.newKey()), title, state: Object.assign(c.state, { name: title }), sources: c.sources, schema: c.schema, thumbnail: thumbnail() });
          A.store.del(PEND + was); bind(r.id, r.revision, r.title); M.key = null; d.close(); A.toast(t('Saved as a new map: {name}', { name: r.title }), 'ok');
        } else { A.store.del(PEND + M.id); d.close(); open(M.id, true); }
      } catch (e) { d.querySelectorAll('button').forEach(x => { x.disabled = false; }); A.toast(A.fault(e).say, 'error', 7000); }
    }; });
    d.showModal();
  }
  /** The map is no longer in the account (deleted or in the trash, from another tab). What is on screen stays, as an unsaved map. */
  function gone(f) { const name = M.title; unbind(); A.toast(t('“{name}” is no longer in your account ({why}) What is on screen was kept; save it again to keep it.', { name, why: f.say }), 'error', 9000); }
  function bind(id, revision, title) {
    M.id = id; M.revision = revision; M.title = title; M.sig = sigNow(); setUrl(id);
    if (WS().maps.name() !== title) { WS().maps.name(title); M.sig = sigNow(); }
    set('saved'); clearInterval(M.poll); M.poll = setInterval(changed, 1000);   // the address is the map: when it or the filters change, the map changed
  }
  function unbind() { clearInterval(M.poll); clearTimeout(M.timer); M.id = null; M.revision = 0; M.title = ''; setUrl(null); set('none'); }

  /** First save to the account: a name, and where it goes. The key made when the dialog opens is reused by every retry, so one map is made, once. */
  async function saveNew() {
    const key = A.maps.newKey();
    const d = A.dialog('acct-confirm', t('Save to my account'));
    d.innerHTML = `<form class="acct-form" novalidate><h2>${esc(t('Save to my account'))}</h2>
      <label for="acctMapName">${esc(t('Name of the map'))}</label><input id="acctMapName" type="text" maxlength="120" required autocomplete="off" value="${esc(WS().maps.name())}">
      <ul class="acct-facts"><li>${A.icon('cloud')}<span>${esc(t('Kept in your account, under My maps. You can open it on another device.'))}</span></li><li>${A.icon('shield')}<span>${esc(t('Private. Only you can open it.'))}</span></li><li>${A.icon('check')}<span>${esc(t('After this, your changes to this map are saved as you work.'))}</span></li></ul>
      <p class="acct-msg" role="alert" hidden></p>
      <div class="acct-row"><button type="button" class="acct-quiet" id="acctSaveNo">${esc(t('Cancel'))}</button><button type="submit" class="acct-primary">${esc(t('Save'))}</button></div></form>`;
    const f = d.querySelector('form'), inp = d.querySelector('#acctMapName'), msg = d.querySelector('.acct-msg'), go = f.querySelector('button[type=submit]');
    d.querySelector('#acctSaveNo').onclick = () => d.close();
    f.onsubmit = async (e) => {
      e.preventDefault(); const title = inp.value.trim(); if (!title) { inp.focus(); return; }
      go.disabled = true; msg.hidden = false; msg.className = 'acct-msg'; msg.textContent = t('Saving…');
      try {
        WS().maps.name(title);
        const c = await capture(), r = await A.maps.create({ key, title, state: c.state, sources: c.sources, schema: c.schema, thumbnail: thumbnail() });
        bind(r.id, r.revision, r.title); d.close(); A.toast(t('Saved to your account: {name}', { name: r.title }), 'ok');
      } catch (x) { const fl = A.fault(x); go.disabled = false; msg.className = 'acct-msg is-error'; msg.textContent = fl.say + ' ' + t('Nothing was lost: the map is still on screen.'); }
    };
    d.showModal(); inp.focus(); inp.select();
  }
  /** Save: signed out, the choice between the account and this device; signed in, straight to the account. */
  function saveClick() {
    if (M.id) return save(true);
    if (A.user) return A.profile && A.profile.status !== 'active' ? A.toast(A.fault({ kind: 'account_not_active' }).say, 'error', 7000) : saveNew();
    const d = A.dialog('acct-confirm', t('Save this map'));
    d.innerHTML = `<div class="acct-form"><h2>${esc(t('Save this map'))}</h2>
      <button type="button" class="acct-choice" data-a="account">${A.icon('cloud')}<b>${esc(t('Save to my account'))}</b><span>${esc(t('Private, and there when you sign in on another device. Sign in with a code sent to your email; no password.'))}</span></button>
      <button type="button" class="acct-choice" data-a="device">${A.icon('maps')}<b>${esc(t('Save on this device'))}</b><span>${esc(t('Kept in this browser only. No account needed. Nothing is sent anywhere.'))}</span></button>
      <div class="acct-row"><button type="button" class="acct-quiet" data-a="no">${esc(t('Cancel'))}</button></div></div>`;
    d.querySelectorAll('[data-a]').forEach(b => { b.onclick = () => { const a = b.dataset.a; d.close(); if (a === 'device') deviceDialog(); else if (a === 'account') A.signIn({ why: t('Sign in to save this map to your account. The map stays exactly as it is while you do.') }).then(() => saveClick(), () => {}); }; });
    d.showModal();
  }
  function deviceDialog() { WS().maps.dialog(); const h = el('wsMapsTitle'); if (h) h.textContent = t('Maps on this device'); }

  // ── Opening an account map ───────────────────────────────────────────────────────────────────────────────────────────
  /** ?map=<id>: reads the map from the account and puts it on screen. An edit this browser kept and never got to the service wins over the saved
      version only when it was made from that same version; otherwise the person chooses. A source that is missing does not change what is stored. */
  async function open(id, force) {
    set('loading');
    try {
      if (!A.user) { if (!A.hasSession()) await A.signIn({ why: t('This is a private map. Sign in to open it.') }); else await A.connect(); }
      if (!A.user) throw A.fault({ kind: 'not_signed_in' });
      const m = await A.maps.get(id), st = m.state || {}, pend = A.store.get(PEND + id, null);
      if (m.deleted_at) throw A.fault({ code: 'PT409', message: 'in_trash' });
      const want = pend && !force && pend.base === m.revision ? pend : null, stale = pend && !force && pend.base !== m.revision;
      const hash = (want ? want.hash : st.hash) || '', f = want ? want.filters : st.filters, flag = A.MINE + 'open';
      if (typeof hash === 'string' && /^#[\w\-.,~%=&:+ ]*$/.test(hash) && hash !== location.hash && sessionStorage.getItem(flag) !== id + ':' + m.revision) {
        sessionStorage.setItem(flag, id + ':' + m.revision);   // once: every part of the map reads the address when it starts, as the device maps do
        WS().maps.name(m.title); location.hash = hash; location.reload(); return;
      }
      sessionStorage.removeItem(flag);
      const W = WS().filters; if (f && W) { W.key = f.key || null; W.regions = new Set(f.regions || []); W.range = f.range || null; W.view = !!f.view; if (WS().widgets) WS().widgets(); }
      bind(m.id, m.revision, m.title);
      if (st.schema > SCHEMA) A.toast(t('This map was saved by a newer version of the Observatory. Some of it may not be shown here; it will not be changed unless you edit it.'), 'error', 9000);
      if (want) { M.sig = ''; changed(); } else if (stale) { M.sig = ''; set('conflict', A.fault({ code: 'PT409', message: 'revision_conflict' })); resolve(); }
    } catch (e) {
      const f = e.kind === 'cancelled' ? null : A.fault(e); unbind();
      note(f ? (f.kind === 'not_found' ? t('This map was not found in your account. It may belong to another account, or it was deleted.') : f.kind === 'in_trash' ? t('This map is in the trash. Restore it from My maps to open it.') : f.say) : t('This is a private map. Sign in to open it.'), !f || f.kind === 'session' || f.kind === 'not_signed_in' ? () => { setUrl(id); open(id); } : null);
    }
  }
  /** A message over the map that stays until it is closed: the map could not be opened, and why. */
  function note(text, retry) {
    let n = el('acctNote'); if (n) n.remove();
    n = document.createElement('div'); n.id = 'acctNote'; n.className = 'acct-note'; n.setAttribute('role', 'alert'); n.setAttribute('translate', 'no'); n.dataset.t = 'skip';
    n.innerHTML = `${A.icon('warn')}<p>${esc(text)}</p>${retry ? `<button type="button" class="acct-primary" data-a="go">${esc(t('Sign in'))}</button>` : `<a class="acct-primary" href="${esc(A.page('my-maps.html'))}">${esc(t('My maps'))}</a>`}<button type="button" class="acct-x" aria-label="${esc(t('Close'))}">${A.icon('close')}</button>`;
    document.body.appendChild(n); n.querySelector('.acct-x').onclick = () => n.remove(); const g = n.querySelector('[data-a=go]'); if (g) g.onclick = () => { n.remove(); retry(); };
  }

  function start() {
    if (!WS() || !WS().maps) return;
    (typeof fetchJson === 'function' ? fetchJson('data/meta.json') : Promise.resolve(null)).then(j => { M.dataVersion = j && (j.built || j.snapshot || j.date || j.updated) || null; }).catch(() => {});
    el('wsSave').onclick = saveClick;
    el('wsOpen').onclick = () => { if (A.user) location.href = A.page('my-maps.html'); else deviceDialog(); };
    el('wsName').onclick = () => { if (!M.id) return saveClick(); A.confirm({ title: t('Rename this map'), input: t('Name of the map'), value: M.title, action: t('Rename') }).then(n => { if (n && n !== M.title) { WS().maps.name(n); changed(); } }); };
    A.on('signout', () => { if (M.id) { unbind(); try { localStorage.removeItem('twin.ws.last'); localStorage.removeItem('twin.ws.name'); } catch (e) { /* no storage */ } location.replace(location.pathname + (A.lang() === 'es' ? '?lang=es' : '')); } });   // a private map does not stay on screen, or in "continue where you left off", after sign-out
    A.on('signin', () => { if (M.id && M.status === 'locked') save(false); });
    A.on('session', () => { if (M.id && A.profile && A.profile.status !== 'active') set('locked', A.fault({ kind: 'account_not_active' })); });
    window.addEventListener('online', () => { if (M.id && M.status === 'offline') save(false); });
    window.addEventListener('beforeunload', (e) => { if (M.id && M.status !== 'saved' && M.status !== 'none' && M.status !== 'loading') { keepLocal(); e.preventDefault(); e.returnValue = ''; } });
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden' && M.id && M.status === 'dirty') save(false); });
    const id = idInUrl(); if (id) open(id); else chip();
  }
  window.AccountMaps = { get state() { return { id: M.id, revision: M.revision, status: M.status, title: M.title }; }, save: () => save(true), saveNew, open, capture, thumbnail, _changed: changed };
  // the map's own script starts on DOMContentLoaded; this file arrives later, so the bar is already wired
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
