/* PR Data Observatory: optional accounts (docs/accounts.md). Loaded on every page by js/i18n.js, after the top bar is in place.

   What this file is: the Sign in button and the account menu in the top bar, the email-code sign-in dialog, and the calls the other account
   scripts share (js/account_maps.js on the map, my-maps.html, account.html, admin.html).

   What it must never do: get in the way of a visitor. Nothing here is needed to see the site. The sign-in library (vendor/supabase) is loaded only
   when a person asks to sign in or already has a session in this browser, and when the service cannot be reached the pages work as before.

   Its texts are in English here and in Spanish in js/account_es.js (loaded only in Spanish), not in the page bundles of i18n.py: this script runs
   on every page, and a text in every page's bundle would be downloaded by every visitor. */
(function () {
  'use strict';
  if (window.Account) return;
  const me = document.currentScript, at = (p) => new URL(p, me ? me.src : location.href).href, ver = me ? (/\?.*$/.exec(me.getAttribute('src') || '') || [''])[0] : '';
  const KEY = 'obs.auth', MINE = 'obs.acct.';   // the session, and everything else this browser keeps for the signed-in person
  const lang = () => (window.I18N && I18N.lang === 'es' ? 'es' : 'en');
  const ES = (window.ACCOUNT_ES = window.ACCOUNT_ES || {});
  /** English in, the page's language out. {name} placeholders. A text with no Spanish yet stays English and is listed in Account.missed. */
  const missed = new Set();
  function t(s, v) { let o = s; if (lang() === 'es') { if (ES[s]) o = ES[s]; else missed.add(s); } if (v) for (const k in v) o = o.split('{' + k + '}').join(String(v[k])); return o; }
  const esc = (s) => s == null ? '' : String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  // Icons drawn here: each page loads only the icon names it lists, so the icon font cannot be counted on in the top bar of every page.
  const PATH = {
    user: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm0 2c-4 0-8 2-8 5v1h16v-1c0-3-4-5-8-5Z', maps: 'M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Zm0 2.1 6 2v9.8l-6-2V6.1Z',
    shield: 'M12 2 4 5v6c0 5 3.4 9.4 8 11 4.6-1.6 8-6 8-11V5l-8-3Zm-1 14-4-4 1.4-1.4L11 13.2l4.6-4.6L17 10l-6 6Z', out: 'M10 4H5v16h5v-2H7V6h3V4Zm6 4-1.4 1.4 1.6 1.6H9v2h7.2l-1.6 1.6L16 16l4-4-4-4Z',
    close: 'M6.4 5 5 6.4 10.6 12 5 17.6 6.4 19l5.6-5.6 5.6 5.6 1.4-1.4-5.6-5.6L19 6.4 17.6 5 12 10.6 6.4 5Z', mail: 'M4 5h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Zm8 7.3L5.4 7H18.6L12 12.3ZM5 8.6V17h14V8.6l-7 5.6-7-5.6Z',
    cloud: 'M7 18a5 5 0 0 1-.6-9.96A6 6 0 0 1 18 9.5a4.25 4.25 0 0 1-.5 8.5H7Z', warn: 'M12 3 2 20h20L12 3Zm-1 6h2v6h-2V9Zm0 8h2v2h-2v-2Z', check: 'M9.5 16.2 5.3 12l-1.4 1.4 5.6 5.6 11-11-1.4-1.4-9.6 9.6Z',
  };
  PATH.settings = 'M19.4 13a7.6 7.6 0 0 0 0-2l2-1.6-2-3.4-2.4 1a7.4 7.4 0 0 0-1.7-1L15 3.5h-4l-.3 2.5a7.4 7.4 0 0 0-1.7 1l-2.4-1-2 3.4 2 1.6a7.6 7.6 0 0 0 0 2l-2 1.6 2 3.4 2.4-1c.5.4 1.1.7 1.7 1l.3 2.5h4l.3-2.5c.6-.3 1.2-.6 1.7-1l2.4 1 2-3.4-2-1.6ZM13 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7Z';
  const icon = (n) => `<svg class="acct-ic" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><path fill="currentColor" d="${PATH[n] || ''}"/></svg>`;

  // ── State ────────────────────────────────────────────────────────────────────────────────────────────────────────────
  const CFG = { url: '', key: '', otpLength: 6, resendSeconds: 60 };
  const S = { client: null, user: null, profile: null, settings: null, state: 'idle', error: null };   // state: idle | loading | ready | unavailable
  const hear = {};
  const on = (ev, fn) => { (hear[ev] = hear[ev] || []).push(fn); return () => { hear[ev] = hear[ev].filter(f => f !== fn); }; };
  const emit = (ev, d) => (hear[ev] || []).slice().forEach(fn => { try { fn(d); } catch (e) { console.error(e); } });
  const ls = {
    get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } },
    del(k) { try { localStorage.removeItem(k); } catch (e) { /* nothing was kept */ } },
    keys(prefix) { const out = []; try { for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k && k.indexOf(prefix) === 0) out.push(k); } } catch (e) { /* no storage */ } return out; },
  };
  const hasSession = () => { try { return !!localStorage.getItem(KEY); } catch (e) { return false; } };
  const configured = () => !!(CFG.url && CFG.key);
  /** Everything this browser kept for the signed-in person: unsent edits, the map the page is tied to, cached lists. Removed on sign-out and when another person signs in. */
  function forget() { ls.keys(MINE).forEach(ls.del); try { ls.keys('twin.ws.cloud').forEach(ls.del); sessionStorage.removeItem(MINE + 'open'); } catch (e) { /* no storage */ } emit('forget'); }

  function script(src) { return new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => { s.remove(); no(new Error('load ' + src)); }; document.head.appendChild(s); }); }
  let cfgP = null;
  /** The address and the public key of the account service (js/account_config.js). On a developer's computer, account_config.local.js may replace them. */
  function loadConfig() {
    if (cfgP) return cfgP;
    const local = /^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname);
    cfgP = script(at('account_config.js') + ver).catch(() => null)
      .then(() => local ? script(at('account_config.local.js')).catch(() => null) : null)
      .then(() => { Object.assign(CFG, window.OBS_ACCOUNT || {}); if (lang() === 'es' && !ES.__loaded) return script(at('account_es.js') + ver).catch(() => null); })
      .then(() => CFG);
    return cfgP;
  }
  let libP = null;
  /** The sign-in library and the session, on first need. Rejects with code "unavailable" when the service or the library cannot be reached. */
  function connect() {
    if (libP) return libP;
    S.state = 'loading';
    libP = loadConfig().then(() => {
      if (!configured()) { const e = new Error('not configured'); e.kind = 'unconfigured'; throw e; }
      return window.supabase && window.supabase.createClient ? null : script(at('../vendor/supabase/supabase.min.js') + ver);
    }).then(() => {
      // The session is kept in this browser (obs.auth) and renewed in the background, so a person is not asked for a code on every visit.
      // detectSessionInUrl is off: sign-in is by a typed code, and the address of a map must never be read as a sign-in answer.
      S.client = window.supabase.createClient(CFG.url, CFG.key, { auth: { storageKey: KEY, persistSession: true, autoRefreshToken: true, detectSessionInUrl: false, flowType: 'pkce' } });
      S.client.auth.onAuthStateChange((ev, session) => { setTimeout(() => authChanged(ev, session), 0); });   // never call the client inside its own callback
      return S.client.auth.getSession();
    }).then(async (r) => {
      if (r.error) throw r.error;
      await adopt(r.data.session, true);
      S.state = 'ready'; emit('ready', S); render();
      return S.client;
    }).catch((e) => { libP = null; S.state = e.kind === 'unconfigured' ? 'idle' : 'unavailable'; S.error = e; render(); throw fault(e); });
    return libP;
  }
  async function adopt(session, first) {
    const was = S.user && S.user.id, now = session && session.user ? session.user : null;
    if (now && ls.get(MINE + 'uid', null) && ls.get(MINE + 'uid', null) !== now.id) forget();   // another person signed in on this browser
    S.user = now;
    if (now) { ls.set(MINE + 'uid', now.id); if (was !== now.id || first) await loadProfile(); }
    else { S.profile = null; }
  }
  async function loadProfile() {
    if (!S.user) return null;
    const r = await S.client.rpc('my_account');
    if (r.error) { S.profile = null; S.profileError = fault(r.error); return null; }
    S.profile = r.data; S.settings = r.data.settings || S.settings; S.profileError = null;
    syncPrefs();
    return S.profile;
  }
  /** Language and theme follow the account, without overriding a choice already made in this browser the first time they meet. */
  function syncPrefs() {
    const p = S.profile; if (!p || !window.I18N) return;
    const patch = {}, storedLang = (() => { try { return localStorage.getItem('twin.lang'); } catch (e) { return null; } })(), storedTheme = (() => { try { return localStorage.getItem('twin.theme'); } catch (e) { return null; } })();
    if (!p.language) patch.language = lang();
    if (!p.theme && storedTheme) patch.theme = storedTheme;
    if (Object.keys(patch).length) { S.client.from('profiles').update(patch).eq('id', p.id).then(() => Object.assign(p, patch)); return; }
    if (p.theme && p.theme !== 'system' && !storedTheme && I18N.setTheme) I18N.setTheme(p.theme);
    if (p.language && !storedLang && p.language !== lang() && I18N.source !== 'url') I18N.set(p.language);
  }
  async function authChanged(ev, session) {
    if (ev === 'INITIAL_SESSION') return;
    const was = S.user && S.user.id;
    if (ev === 'SIGNED_OUT' || !session) { if (was) { S.user = null; S.profile = null; forget(); ls.del(MINE + 'uid'); render(); emit('signout'); } return; }
    await adopt(session);
    render();
    if (ev === 'SIGNED_IN' && was !== S.user.id) emit('signin', S.user);
    if (ev === 'MFA_CHALLENGE_VERIFIED' || ev === 'TOKEN_REFRESHED' || ev === 'USER_UPDATED') { if (ev !== 'TOKEN_REFRESHED') await loadProfile(); emit('session', S); render(); }
  }

  // ── Errors, in words a person can act on ─────────────────────────────────────────────────────────────────────────────
  const WORDS = {
    offline: 'The account service could not be reached. Check the connection and try again. Your map is still here.',
    unavailable: 'Accounts are not available right now. Everything else on the site works, and your map is still in this browser.',
    unconfigured: 'Accounts are not set up on this copy of the site.',
    session: 'Your session ended. Sign in again to continue; your map is still here.',
    invite_failed: 'The invitation could not be sent. Nothing was changed; try again in a few minutes.', email_rate_limit: 'Too many emails were sent in a short time. Wait a few minutes and try again.',
    unknown_action: 'This action is not available.', unexpected: 'Something went wrong on our side. Nothing was changed; try again.',
    not_signed_in: 'Sign in to continue.', not_allowed: 'Your account does not have access to this.', owner_required: 'Only an owner can do this.',
    mfa_required: 'Confirm with your authenticator app to continue.', reauthentication_required: 'For this change, confirm with your authenticator app again.',
    account_not_active: 'This account is suspended, so it cannot save or open maps. Contact the Observatory team.',
    revision_conflict: 'This map was changed somewhere else since you opened it.', in_trash: 'This map is in the trash. Restore it to keep working on it.',
    not_found: 'That was not found, or it belongs to another account.', not_in_trash: 'Move the map to the trash first.',
    map_too_large: 'This map is too large to save to an account.', storage_full: 'Your account storage is full. Delete maps you no longer need, then try again.',
    too_many_maps: 'Your account has reached its number of maps. Delete maps you no longer need, then try again.',
    last_owner: 'There must always be one active owner. Make another person an owner first.', not_on_yourself: 'You cannot do this to your own account.',
    reason_required: 'Write the reason for this action.', bad_value: 'That value is not accepted.', bad_email: 'That does not look like an email address.',
    already_registered: 'That address already has an account.', invite_limit: 'You have sent the most invitations allowed in one hour. Try again later.',
    being_deleted: 'This account is being deleted.', rate: 'Too many tries. Wait a few minutes and try again.',
    code: 'That code is not right or has expired. Check it, or send a new one.', email: 'Write a full email address, like name@example.org.',
    unknown: 'Something went wrong. Nothing was changed. Try again.',
  };
  /** Any failure → { kind, message, detail }. kind is one of the keys of WORDS. */
  function fault(e) {
    if (e && e.kind && e.say) return e;
    const out = new Error(''), msg = String((e && (e.message || e.error_description || e.msg)) || ''), code = String((e && (e.code || e.error_code)) || ''), status = e && e.status;
    let kind = 'unknown';
    if (e && e.kind) kind = e.kind;
    else if (WORDS[msg] && /^PT\d{3}$/.test(code)) kind = msg;
    else if (/Failed to fetch|NetworkError|Load failed|network|load .*supabase/i.test(msg) || (e && e.name === 'AuthRetryableFetchError') || status === 0) kind = (typeof navigator !== 'undefined' && navigator.onLine === false) || S.client ? 'offline' : 'unavailable';
    else if (code === 'PGRST301' || code === 'PGRST303' || /JWT expired|session_not_found|refresh_token_not_found|Auth session missing/i.test(msg + code) || status === 401) kind = 'session';
    else if (code === 'otp_expired' || /Token has expired or is invalid|invalid.*otp/i.test(msg)) kind = 'code';
    else if (status === 429 || /rate_limit|rate limit|only request this after/i.test(msg + code)) kind = 'rate';
    else if (code === 'validation_failed' || code === 'email_address_invalid') kind = 'email';
    else if (code === 'insufficient_aal') kind = 'mfa_required';
    else if (code === '42501') kind = 'not_allowed';
    out.kind = kind; out.say = t(WORDS[kind]); out.message = out.say; out.raw = e;
    try { out.detail = e && e.details ? JSON.parse(e.details) : null; } catch (x) { out.detail = null; }
    out.hint = e && e.hint;
    return out;
  }
  /** One call to the database through the API, as the signed-in person. Throws a fault(). */
  async function rpc(name, args) { const c = await connect(), r = await c.rpc(name, args || {}); if (r.error) throw fault(r.error); return r.data; }
  async function q(build) { const c = await connect(), r = await build(c); if (r.error) throw fault(r.error); return r.data; }

  // ── Maps: the calls the map and My maps share ────────────────────────────────────────────────────────────────────────
  const COLS = 'id,title,thumbnail,revision,size_bytes,created_at,updated_at,deleted_at';
  const newKey = () => (crypto.randomUUID ? crypto.randomUUID() : 'k' + Date.now().toString(36) + Math.random().toString(36).slice(2, 12));
  const maps = {
    list: (trash) => q(c => { const s = c.from('maps').select(COLS).order('updated_at', { ascending: false }).limit(500); return trash ? s.not('deleted_at', 'is', null) : s.is('deleted_at', null); }),
    get: (id) => q(c => c.from('maps').select(COLS + ',state,schema_version,sources').eq('id', id).maybeSingle()).then(m => { if (!m) throw fault({ code: 'PT404', message: 'not_found' }); return m; }),
    create: (m) => rpc('map_create', { p_client_key: m.key || newKey(), p_title: m.title, p_state: m.state, p_schema_version: m.schema || 1, p_sources: m.sources || [], p_thumbnail: m.thumbnail || null }),
    save: (id, rev, m) => rpc('map_save', { p_id: id, p_expected_revision: rev, p_state: m.state, p_schema_version: m.schema || 1, p_sources: m.sources || null, p_thumbnail: m.thumbnail || null, p_title: m.title || null }),
    rename: (id, title) => rpc('map_rename', { p_id: id, p_title: title }),
    trash: (id) => rpc('map_trash', { p_id: id, p_restore: false }), restore: (id) => rpc('map_trash', { p_id: id, p_restore: true }),
    purge: (id) => rpc('map_purge', { p_id: id }),
    duplicate: (id, title) => rpc('map_duplicate', { p_id: id, p_title: title, p_client_key: newKey() }),
    newKey,
  };

  // ── The top bar: Sign in, or the account menu ────────────────────────────────────────────────────────────────────────
  const initials = () => { const n = (S.profile && S.profile.display_name) || (S.user && S.user.email) || '?', p = n.trim().split(/[\s.@_-]+/).filter(Boolean); return ((p[0] || '?')[0] + (S.profile && S.profile.display_name && p[1] ? p[1][0] : '')).toUpperCase(); };
  const isAdmin = () => !!(S.profile && S.profile.status === 'active' && (S.profile.role === 'admin' || S.profile.role === 'owner'));
  let slot = null, menuOpen = false;
  function mount() {
    const bar = document.querySelector('header.topbar'); if (!bar || slot) return;
    if (!document.getElementById('acctCss')) { const l = document.createElement('link'); l.rel = 'stylesheet'; l.id = 'acctCss'; l.href = at('../css/account.css') + ver; document.head.appendChild(l); }
    slot = document.createElement('div'); slot.className = 'acct-slot'; slot.setAttribute('translate', 'no'); slot.dataset.t = 'skip';
    const before = bar.querySelector('.theme-btn') || bar.querySelector('.lang-switch') || bar.querySelector('.snapshot');
    before ? bar.insertBefore(slot, before) : bar.appendChild(slot);
    document.addEventListener('click', (e) => { if (menuOpen && !slot.contains(e.target)) closeMenu(); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && menuOpen) { closeMenu(); const b = slot.querySelector('.acct-avatar'); if (b) b.focus(); } });
    render();
  }
  function closeMenu() { menuOpen = false; const m = slot && slot.querySelector('.acct-menu'), b = slot && slot.querySelector('.acct-avatar'); if (m) m.hidden = true; if (b) b.setAttribute('aria-expanded', 'false'); }
  function render() {
    if (!slot) return;
    if (!configured()) { slot.innerHTML = ''; slot.hidden = true; return; }   // no account service on this copy of the site: no button that would lead nowhere
    slot.hidden = false;
    if (!S.user) {
      slot.innerHTML = `<button type="button" class="acct-signin" id="acctSignIn">${icon('user')}<span>${esc(t('Sign in'))}</span></button>`;
      slot.firstChild.onclick = () => signIn().catch(() => {});
      return;
    }
    const name = (S.profile && S.profile.display_name) || S.user.email, suspended = S.profile && S.profile.status !== 'active';
    slot.innerHTML = `<button type="button" class="acct-avatar${suspended ? ' is-warn' : ''}" aria-haspopup="menu" aria-expanded="false" aria-controls="acctMenu" aria-label="${esc(t('Account menu for {name}', { name }))}" title="${esc(name)}"><span aria-hidden="true">${esc(initials())}</span></button>
      <div class="acct-menu" id="acctMenu" role="menu" hidden>
        <div class="acct-who"><b>${esc((S.profile && S.profile.display_name) || t('Signed in'))}</b><span>${esc(S.user.email)}</span>${suspended ? `<em>${icon('warn')}${esc(t('Account suspended'))}</em>` : ''}</div>
        <a role="menuitem" href="${esc(page('my-maps.html'))}">${icon('maps')}${esc(t('My maps'))}</a>
        <a role="menuitem" href="${esc(page('account.html'))}">${icon('settings')}${esc(t('Account & settings'))}</a>
        ${isAdmin() ? `<a role="menuitem" class="acct-admin" href="${esc(page('admin.html'))}">${icon('shield')}${esc(t('Administration'))}</a>` : ''}
        <button type="button" role="menuitem" id="acctOut">${icon('out')}${esc(t('Sign out'))}</button>
      </div>`;
    const b = slot.querySelector('.acct-avatar'), m = slot.querySelector('.acct-menu'), items = () => [...m.querySelectorAll('[role=menuitem]')];
    b.onclick = () => { menuOpen = !menuOpen; m.hidden = !menuOpen; b.setAttribute('aria-expanded', String(menuOpen)); if (menuOpen) items()[0].focus(); };
    m.onkeydown = (e) => { const it = items(), i = it.indexOf(document.activeElement); if (e.key === 'ArrowDown') { e.preventDefault(); it[(i + 1) % it.length].focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); it[(i - 1 + it.length) % it.length].focus(); } else if (e.key === 'Home') { e.preventDefault(); it[0].focus(); } else if (e.key === 'End') { e.preventDefault(); it[it.length - 1].focus(); } else if (e.key === 'Tab') closeMenu(); };
    slot.querySelector('#acctOut').onclick = () => signOut();
  }
  /** The address of an account page, in the page's language. */
  const page = (file) => new URL('../' + file, me ? me.src : location.href).pathname + (lang() === 'es' || /[?&]lang=/.test(location.search) ? '?lang=' + lang() : '');

  // ── Sign in: an email address, then the code sent to it ──────────────────────────────────────────────────────────────
  let dlg = null, pendingSignIn = null;
  function dialog(cls, label) {
    const d = document.createElement('dialog'); d.className = 'acct-dlg ' + (cls || ''); d.setAttribute('aria-label', label); d.setAttribute('translate', 'no'); d.dataset.t = 'skip';
    document.body.appendChild(d); d.addEventListener('close', () => d.remove());
    return d;
  }
  /** Opens the sign-in dialog. opts.why: one sentence on what happens after ("to save this map to your account"). Resolves with the user, or rejects with kind "cancelled".
      The page is never left: whatever the person was doing is exactly as it was when the dialog closes. */
  function signIn(opts) {
    opts = opts || {};
    if (S.user) return Promise.resolve(S.user);
    if (pendingSignIn) return pendingSignIn;
    pendingSignIn = new Promise((ok, no) => {
      dlg = dialog('acct-signin-dlg', t('Sign in'));
      let email = '', timer = 0, left = 0, done = false, busy = false;
      const cancel = () => { const e = new Error('cancelled'); e.kind = 'cancelled'; no(e); };
      dlg.addEventListener('close', () => { clearInterval(timer); pendingSignIn = null; dlg = null; if (!done) cancel(); });
      const shell = (body) => { dlg.innerHTML = `<button type="button" class="acct-x" aria-label="${esc(t('Close'))}">${icon('close')}</button>${body}`; dlg.querySelector('.acct-x').onclick = () => dlg.close(); };
      const say = (msg, kind) => { const n = dlg.querySelector('.acct-msg'); if (n) { n.textContent = msg || ''; n.className = 'acct-msg' + (kind ? ' is-' + kind : ''); n.hidden = !msg; } };
      const stepEmail = (note) => {
        shell(`<form class="acct-form" novalidate>
          <div class="acct-mark">${icon('user')}</div><h2>${esc(t('Sign in or create an account'))}</h2>
          <p class="acct-lead">${esc(opts.why || t('An account is optional. It keeps your maps private and lets you open them on another device.'))}</p>
          <label for="acctEmail">${esc(t('Email address'))}</label>
          <input id="acctEmail" type="email" name="email" autocomplete="email" inputmode="email" autocapitalize="none" spellcheck="false" required value="${esc(email)}" placeholder="name@example.org">
          <p class="acct-msg" role="alert" hidden></p>
          <button type="submit" class="acct-primary">${esc(t('Send me a code'))}</button>
          <p class="acct-fine">${esc(t('We send a 6-digit code to this address. There is no password to remember. The same steps work the first time and every time after.'))}</p>
        </form>`);
        const f = dlg.querySelector('form'), inp = dlg.querySelector('#acctEmail'); if (note) say(note, 'error'); inp.focus();
        f.onsubmit = async (e) => {
          e.preventDefault(); if (busy) return;
          email = inp.value.trim().toLowerCase();
          if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) { say(t(WORDS.email), 'error'); inp.focus(); return; }
          busy = true; f.querySelector('button[type=submit]').disabled = true; say(t('Sending…'));
          const err = await send(); busy = false;
          if (err && err.kind !== 'quiet') { f.querySelector('button[type=submit]').disabled = false; say(err.say, 'error'); return; }
          stepCode();
        };
      };
      /** Asks the provider to email a code. A closed registration answers exactly like an open one, so the screen never tells whether an address has an account. */
      const send = async () => {
        try {
          const c = await connect(), r = await c.auth.signInWithOtp({ email, options: { shouldCreateUser: true, data: { language: lang() } } });
          if (r.error) { const f = fault(r.error); if (/registration_closed/.test(String(r.error.message)) || r.error.status === 403) return { kind: 'quiet' }; return f; }
          return null;
        } catch (e) { return fault(e); }
      };
      const cool = () => {
        left = CFG.resendSeconds; clearInterval(timer);
        const tick = () => { const b = dlg && dlg.querySelector('#acctResend'); if (!b) return clearInterval(timer); b.disabled = left > 0; b.textContent = left > 0 ? t('Send a new code in {n} s', { n: left }) : t('Send a new code'); if (left-- <= 0) clearInterval(timer); };
        tick(); timer = setInterval(tick, 1000);
      };
      const stepCode = () => {
        const n = CFG.otpLength;
        shell(`<form class="acct-form" novalidate>
          <div class="acct-mark">${icon('mail')}</div><h2>${esc(t('Check your email'))}</h2>
          <p class="acct-lead">${esc(t('If {email} can sign in, a code is on its way. It can take a minute, and it may be in the spam folder.', { email }))} <button type="button" class="acct-link" id="acctEdit">${esc(t('Change the address'))}</button></p>
          <label for="acctCode">${esc(t('{n}-digit code', { n }))}</label>
          <input id="acctCode" class="acct-code" type="text" name="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]*" maxlength="${n + 4}" aria-describedby="acctCodeHelp" required style="--n:${n}">
          <p class="acct-fine" id="acctCodeHelp">${esc(t('Type or paste the code. It works once and stops working after an hour.'))}</p>
          <p class="acct-msg" role="alert" hidden></p>
          <button type="submit" class="acct-primary">${esc(t('Sign in'))}</button>
          <button type="button" class="acct-quiet" id="acctResend" disabled></button>
        </form>`);
        const f = dlg.querySelector('form'), inp = dlg.querySelector('#acctCode'), go = f.querySelector('button[type=submit]'); inp.focus(); cool();
        dlg.querySelector('#acctEdit').onclick = () => { clearInterval(timer); stepEmail(); };
        dlg.querySelector('#acctResend').onclick = async () => { say(t('Sending…')); const err = await send(); if (err && err.kind !== 'quiet') say(err.say, 'error'); else { say(t('A new code is on its way. Only the newest code works.'), 'ok'); inp.value = ''; inp.focus(); } cool(); };
        const clean = () => { const v = inp.value.replace(/\D/g, '').slice(0, n); if (v !== inp.value) inp.value = v; return v; };
        inp.oninput = () => { if (clean().length === n && !busy) f.requestSubmit(); };   // a pasted "123 456" or "Code: 123456" is accepted
        f.onsubmit = async (e) => {
          e.preventDefault(); if (busy) return;
          const code = clean(); if (code.length !== n) { say(t('The code has {n} digits.', { n }), 'error'); inp.focus(); return; }
          busy = true; go.disabled = true; say(t('Checking…'));
          try {
            const c = await connect(), r = await c.auth.verifyOtp({ email, token: code, type: 'email' });
            if (r.error) throw r.error;
            await adopt(r.data.session, true); render();
            done = true; dlg.close(); emit('signin', S.user); ok(S.user);
          } catch (x) { busy = false; go.disabled = false; const fl = fault(x); say(fl.say, 'error'); inp.select(); }
        };
      };
      dlg.showModal();
      shell(`<div class="acct-form"><p class="acct-lead" role="status">${esc(t('One moment…'))}</p></div>`);
      connect().then(() => { if (S.user) { done = true; dlg.close(); ok(S.user); } else stepEmail(); },
        (e) => { shell(`<div class="acct-form"><div class="acct-mark is-warn">${icon('warn')}</div><h2>${esc(t('Sign-in is not available right now'))}</h2><p class="acct-lead">${esc(e.say)}</p><button type="button" class="acct-primary" id="acctOk">${esc(t('Close'))}</button></div>`); dlg.querySelector('#acctOk').onclick = () => dlg.close(); });
    });
    return pendingSignIn;
  }
  /** Signs out of this browser only, and removes what it kept for the account, so the next person at this computer cannot reopen a private map. */
  async function signOut(scope) {
    closeMenu();
    try { const c = await connect(); await c.auth.signOut({ scope: scope || 'local' }); } catch (e) { ls.del(KEY); }
    if (scope === 'others') return;
    S.user = null; S.profile = null; forget(); ls.del(MINE + 'uid'); render(); emit('signout');
  }
  /** A short message at the foot of the page, announced to screen readers. */
  let toastT = 0;
  function toast(msg, kind, ms) {
    let n = document.getElementById('acctToast');
    if (!n) { n = document.createElement('div'); n.id = 'acctToast'; n.className = 'acct-toast'; n.setAttribute('role', 'status'); n.setAttribute('aria-live', 'polite'); n.setAttribute('translate', 'no'); n.dataset.t = 'skip'; document.body.appendChild(n); }
    n.textContent = msg; n.className = 'acct-toast is-on' + (kind ? ' is-' + kind : ''); clearTimeout(toastT); toastT = setTimeout(() => { n.className = 'acct-toast'; }, ms || 4500);
  }
  /** "Are you sure?" with the words of the action on the button. opts: title, text, action, danger, reason (asks for one), type (a word the person must type). Resolves true, the reason, or null. */
  function confirmBox(o) {
    return new Promise((ok) => {
      const d = dialog('acct-confirm', o.title); let out = null;
      d.innerHTML = `<form class="acct-form" method="dialog" novalidate><h2>${esc(o.title)}</h2><p class="acct-lead">${esc(o.text || '')}</p>
        ${o.reason ? `<label for="acctWhy">${esc(o.reasonLabel || t('Reason (kept in the activity log)'))}</label><textarea id="acctWhy" rows="2" maxlength="400" ${o.reason === 'optional' ? '' : 'required'}></textarea>` : ''}
        ${o.type ? `<label for="acctType">${esc(t('Type {word} to confirm', { word: o.type }))}</label><input id="acctType" type="text" autocomplete="off" autocapitalize="none" spellcheck="false">` : ''}
        ${o.input ? `<label for="acctIn">${esc(o.input)}</label><input id="acctIn" type="text" maxlength="${o.max || 120}" value="${esc(o.value || '')}" autocomplete="off">` : ''}
        <p class="acct-msg is-error" role="alert" hidden></p>
        <div class="acct-row"><button type="button" class="acct-quiet" id="acctNo">${esc(t('Cancel'))}</button><button type="submit" class="acct-primary${o.danger ? ' is-danger' : ''}">${esc(o.action)}</button></div></form>`;
      d.addEventListener('close', () => ok(out));
      d.querySelector('#acctNo').onclick = () => d.close();
      d.querySelector('form').onsubmit = (e) => {
        e.preventDefault(); const why = d.querySelector('#acctWhy'), ty = d.querySelector('#acctType'), inn = d.querySelector('#acctIn'), msg = d.querySelector('.acct-msg');
        if (ty && ty.value.trim().toLowerCase() !== String(o.type).toLowerCase()) { msg.textContent = t('Type {word} to confirm', { word: o.type }); msg.hidden = false; ty.focus(); return; }
        if (why && o.reason !== 'optional' && !why.value.trim()) { msg.textContent = t(WORDS.reason_required); msg.hidden = false; why.focus(); return; }
        if (inn && !inn.value.trim()) { inn.focus(); return; }
        out = inn ? inn.value.trim() : why ? (why.value.trim() || true) : true; d.close();
      };
      d.showModal(); const first = d.querySelector('input,textarea'); if (first) { first.focus(); if (first.select) first.select(); }
    });
  }
  const bytes = (n) => { n = Number(n) || 0; const u = n >= 1048576 ? [n / 1048576, 'MB'] : n >= 1024 ? [n / 1024, 'KB'] : [n, 'bytes']; return (u[1] === 'bytes' ? String(u[0]) : u[0].toFixed(u[0] >= 100 ? 0 : 1)) + ' ' + u[1]; };
  const when = (d, long) => { try { return new Intl.DateTimeFormat(lang() === 'es' ? 'es-PR' : 'en-US', long ? { dateStyle: 'medium', timeStyle: 'short' } : { dateStyle: 'medium' }).format(new Date(d)); } catch (e) { return String(d).slice(0, 10); } };

  window.Account = {
    get user() { return S.user; }, get profile() { return S.profile; }, get settings() { return S.settings; }, get state() { return S.state; }, get client() { return S.client; },
    get configured() { return configured(); }, get missed() { return [...missed]; }, get isAdmin() { return isAdmin(); }, get profileError() { return S.profileError; },
    config: loadConfig, connect, signIn, signOut, on, rpc, q, maps, fault, t, esc, icon, toast, confirm: confirmBox, dialog, bytes, when, lang, page, store: ls, MINE, refresh: () => loadProfile().then((p) => { render(); return p; }), hasSession,
  };
  // The top bar is in the page before this script runs (i18n.js loads it from its own mount). A session kept in this browser is picked up at once;
  // without one, nothing more is loaded until the person asks to sign in.
  loadConfig().then(() => {
    document.querySelectorAll('[data-acct-only]').forEach(e => { e.hidden = !configured(); });   // text about accounts shows only where accounts exist
    mount(); if (configured() && hasSession()) connect().catch(() => {}); emit('config', CFG);
    if (configured() && document.getElementById('wsBar') && !window.AccountMaps) script(at('account_maps.js') + ver).catch(() => {});   // the map page: Save to my account
  });
})();
