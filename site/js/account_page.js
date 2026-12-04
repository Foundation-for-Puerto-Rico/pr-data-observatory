/* PR Data Observatory: Account & settings (account.html; docs/accounts.md). Four sections: Profile, Preferences, Sign-in & security, Your data.
   It shows only what exists: no password fields (there are no passwords), no list of devices (the service does not give one). */
(function () {
  'use strict';
  const A = window.Account, t = A.t, esc = A.esc, root = document.getElementById('acctMain');
  const ic = (n) => `<span class="ms-icon" aria-hidden="true">${n}</span>`;
  const gate = (icon, title, text, actions) => { root.innerHTML = `<div class="acct-gate">${ic(icon)}<h2>${esc(title)}</h2><p>${esc(text)}</p><div class="acct-row is-center">${actions || ''}</div></div>`; };
  const fn = (name, body) => A.connect().then(c => c.functions.invoke(name, { body })).then(async (r) => { if (r.error) { let j = null; try { j = await r.error.context.json(); } catch (e) { /* no body */ } throw A.fault(j && j.error ? { code: 'PT' + (j.status || 400), message: j.error } : r.error); } return r.data; });
  const sys = () => (window.matchMedia && matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark');

  function render() {
    document.title = t('Account & settings') + ' · PR Data Observatory';
    if (!A.configured) return gate('cloud_off', t('Accounts are not set up here'), t('This copy of the Observatory has no account service.'), `<a class="btn primary" href="index.html">${esc(t('Open the map'))}</a>`);
    if (!A.user) { gate('lock', t('Sign in to see your account'), t('Your profile, preferences and data are shown here after you sign in.'), `<button type="button" class="btn primary" id="apIn">${esc(t('Sign in'))}</button>`); document.getElementById('apIn').onclick = () => A.signIn().then(render, () => {}); return; }
    const p = A.profile;
    if (!p) return gate('error', t('Your account could not be loaded'), (A.profileError || A.fault({})).say, `<button type="button" class="btn" onclick="location.reload()">${esc(t('Try again'))}</button>`);
    const staff = p.role === 'admin' || p.role === 'owner', pct = Math.min(100, Math.round(100 * p.usage_bytes / Math.max(1, p.limit_bytes))), suspended = p.status !== 'active';
    root.innerHTML = `<div class="ws-head"><h1>${esc(t('Account & settings'))}</h1><p>${esc(A.user.email)}${staff ? ` · <span class="acct-badge is-role">${ic('shield')}${esc(t(p.role === 'owner' ? 'Owner' : 'Administrator'))}</span>` : ''}</p></div>
      ${suspended ? `<div class="acct-banner is-warn" role="alert">${ic('block')}<p>${esc(A.fault({ kind: 'account_not_active' }).say)}</p></div>` : ''}
      <nav class="acct-anchors" aria-label="${esc(t('Sections'))}"><a href="#profile">${esc(t('Profile'))}</a><a href="#preferences">${esc(t('Preferences'))}</a><a href="#security">${esc(t('Sign-in & security'))}</a><a href="#data">${esc(t('Your data'))}</a></nav>

      <section class="acct-panel" id="profile" aria-labelledby="apH1"><h2 id="apH1">${esc(t('Profile'))}</h2>
        <form id="apProfile" class="acct-fields" novalidate>
          <div><label for="apName">${esc(t('Display name'))} <i>${esc(t('optional'))}</i></label><input id="apName" type="text" maxlength="80" autocomplete="name" value="${esc(p.display_name || '')}"></div>
          <div><label for="apOrg">${esc(t('Organization'))} <i>${esc(t('optional'))}</i></label><input id="apOrg" type="text" maxlength="120" autocomplete="organization" value="${esc(p.organization || '')}"></div>
          <div class="acct-row"><button type="submit" class="btn primary" ${suspended ? 'disabled' : ''}>${esc(t('Save profile'))}</button></div></form>
        <div class="acct-kv"><span>${esc(t('Email address'))}</span><b>${esc(A.user.email)} <span class="acct-badge is-ok">${ic('verified')}${esc(t('Verified'))}</span></b><button type="button" class="btn small" id="apEmail" ${suspended ? 'disabled' : ''}>${esc(t('Change'))}</button></div>
      </section>

      <section class="acct-panel" id="preferences" aria-labelledby="apH2"><h2 id="apH2">${esc(t('Preferences'))}</h2><p class="ws-muted">${esc(t('Kept with your account, so they follow you to other devices.'))}</p>
        <div class="acct-fields"><div><label for="apLang">${esc(t('Language'))}</label><select id="apLang"><option value="es">Español</option><option value="en">English</option></select></div>
        <div><label for="apTheme">${esc(t('Appearance'))}</label><select id="apTheme"><option value="dark">${esc(t('Dark'))}</option><option value="light">${esc(t('Light'))}</option><option value="system">${esc(t("Follow this device's setting"))}</option></select></div></div>
      </section>

      <section class="acct-panel" id="security" aria-labelledby="apH3"><h2 id="apH3">${esc(t('Sign-in & security'))}</h2>
        <p>${esc(t('You sign in with a code sent to your email address. There is no password. A code works once and stops working after an hour. This browser stays signed in until you sign out, or until it has not been used for a long time.'))}</p>
        ${staff ? `<div class="acct-kv" id="apMfa"><span>${esc(t('Authenticator app'))}</span><b role="status">${esc(t('Checking…'))}</b></div><p class="ws-muted">${esc(t('Administrators and owners confirm each session with a code from an authenticator app. If you lose the device, an owner can reset this step after checking who you are. There are no backup codes.'))}</p>` : ''}
        <div class="acct-row"><button type="button" class="btn" id="apOut">${ic('logout')}${esc(t('Sign out'))}</button><button type="button" class="btn" id="apOthers">${ic('devices')}${esc(t('Sign out everywhere else'))}</button></div>
        <p class="ws-muted">${esc(t('“Sign out everywhere else” ends your sessions in other browsers and devices. This one stays signed in. Another device can keep working for up to an hour before it is asked to sign in again.'))}</p>
      </section>

      <section class="acct-panel" id="data" aria-labelledby="apH4"><h2 id="apH4">${esc(t('Your data'))}</h2>
        <div class="acct-meter" role="img" aria-label="${esc(t('{used} of {limit} used', { used: A.bytes(p.usage_bytes), limit: A.bytes(p.limit_bytes) }))}"><i style="width:${pct}%"${pct > 90 ? ' class="is-full"' : ''}></i></div>
        <p><b>${esc(t('{used} of {limit} used', { used: A.bytes(p.usage_bytes), limit: A.bytes(p.limit_bytes) }))}</b> · ${esc(t('{maps} maps, {trash} in the trash, {files} files', { maps: p.maps, trash: p.trash, files: p.files }))}</p>
        <p class="ws-muted">${esc(t('Your account holds your maps (their layers, styles, filters and position) and files you chose to upload with a map. It does not hold a copy of the public datasets. Maps saved “on this device” are in this browser, not in your account, and are not counted here.'))}</p>
        <div class="acct-row"><button type="button" class="btn" id="apExport">${ic('download')}${esc(t('Download all my maps'))}</button><a class="btn" href="${esc(A.page('my-maps.html'))}">${ic('map')}${esc(t('My maps'))}</a></div>
        <div class="acct-danger"><h3>${esc(t('Delete my account'))}</h3><p>${esc(t('This removes your profile, every map in your account, the trash and your uploaded files, and signs you out. It cannot be undone. Maps saved on this device stay in this browser. Copies in routine backups of the service are removed as those backups expire, not at once.'))}</p><button type="button" class="btn is-danger" id="apDelete">${esc(t('Delete my account'))}</button></div>
      </section>`;
    const $ = (id) => document.getElementById(id);
    $('apLang').value = p.language || A.lang(); $('apTheme').value = p.theme || (window.I18N ? I18N.theme() : 'dark');
    const patch = (o) => A.q(c => c.from('profiles').update(o).eq('id', p.id).select('id')).then((r) => { if (!r || !r.length) throw A.fault({ kind: 'account_not_active' }); Object.assign(p, o); });
    $('apProfile').onsubmit = async (e) => { e.preventDefault(); try { await patch({ display_name: $('apName').value.trim() || null, organization: $('apOrg').value.trim() || null }); await A.refresh(); A.toast(t('Profile saved.'), 'ok'); } catch (x) { A.toast(A.fault(x).say, 'error', 7000); } };
    $('apLang').onchange = async (e) => { const v = e.target.value; try { await patch({ language: v }); A.connect().then(c => c.auth.updateUser({ data: { language: v } })).catch(() => {}); /* the language of the emails; it carries no permission */ if (window.I18N && v !== A.lang()) I18N.set(v); } catch (x) { A.toast(A.fault(x).say, 'error', 7000); } };
    $('apTheme').onchange = async (e) => { const v = e.target.value; try { await patch({ theme: v }); if (window.I18N) I18N.setTheme(v === 'system' ? sys() : v); A.toast(t('Appearance saved.'), 'ok'); } catch (x) { A.toast(A.fault(x).say, 'error', 7000); } };
    $('apOut').onclick = () => A.signOut();
    $('apOthers').onclick = async () => { try { await A.signOut('others'); A.toast(t('Signed out everywhere else.'), 'ok'); } catch (x) { A.toast(A.fault(x).say, 'error', 7000); } };
    $('apEmail').onclick = changeEmail;
    $('apExport').onclick = async () => { try { const list = await A.maps.list(false), full = []; for (const m of list) full.push(await A.maps.get(m.id)); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify({ app: 'PR Data Observatory', kind: 'account maps', format: 1, exported: new Date().toISOString(), maps: full.map(m => ({ title: m.title, created_at: m.created_at, updated_at: m.updated_at, schema_version: m.schema_version, state: m.state, sources: m.sources })) }, null, 1)], { type: 'application/json' })); a.download = 'observatory-account-maps.json'; document.body.appendChild(a); a.click(); a.remove(); A.toast(t('{n} maps downloaded.', { n: full.length }), 'ok'); } catch (x) { A.toast(A.fault(x).say, 'error', 7000); } };
    $('apDelete').onclick = deleteAccount;
    if (staff && window.AccountMfa) AccountMfa.status().then(s => { const b = $('apMfa'); if (!b) return; b.innerHTML = `<span>${esc(t('Authenticator app'))}</span><b>${s.enrolled ? `<span class="acct-badge is-ok">${ic('verified')}${esc(t('Set up'))}</span> ${esc(s.passed ? t('Confirmed in this session') : t('Not confirmed in this session'))}` : `<span class="acct-badge is-warn">${ic('warning')}${esc(t('Not set up'))}</span>`}</b><button type="button" class="btn small" id="apMfaGo">${esc(t(s.enrolled ? (s.passed ? 'Confirmed' : 'Confirm now') : 'Set up'))}</button>`; const g = $('apMfaGo'); g.disabled = s.enrolled && s.passed; g.onclick = () => (s.enrolled ? AccountMfa.challenge() : AccountMfa.enroll()).then(ok => { if (ok) A.refresh().then(render); }); }, (e) => { const b = $('apMfa'); if (b) b.querySelector('b').textContent = e.say; });
    if (location.hash && document.querySelector(location.hash)) document.querySelector(location.hash).scrollIntoView();
  }
  /** A new address takes effect only after the links sent to the old and the new address are both opened. Before that, the person proves again that the current address is theirs. */
  async function changeEmail() {
    const next = await A.confirm({ title: t('Change your email address'), text: t('We first send a code to {email} to confirm it is you. Then we send a confirmation link to the old and the new address. The change takes effect when both are opened.', { email: A.user.email }), input: t('New email address'), max: 254, action: t('Continue') });
    if (!next) return; const email = next.toLowerCase();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email) || email === A.user.email) return A.toast(A.fault({ kind: 'email' }).say, 'error', 6000);
    try {
      const c = await A.connect(), s = await c.auth.signInWithOtp({ email: A.user.email, options: { shouldCreateUser: false } }); if (s.error) throw s.error;
      const code = await A.confirm({ title: t('Check your email'), text: t('Type the code we sent to {email}.', { email: A.user.email }), input: t('6-digit code'), max: 10, action: t('Confirm') }); if (!code) return;
      const v = await c.auth.verifyOtp({ email: A.user.email, token: code.replace(/\D/g, ''), type: 'email' }); if (v.error) throw v.error;
      const u = await c.auth.updateUser({ email }); if (u.error) throw u.error;
      A.toast(t('Confirmation links were sent to both addresses. Your address changes when both are opened.'), 'ok', 9000);
    } catch (x) { A.toast(A.fault(x).say, 'error', 8000); }
  }
  async function deleteAccount() {
    const p = A.profile, ok = await A.confirm({ title: t('Delete your account?'), text: t('{maps} maps, {trash} in the trash and {files} files will be removed for good. Download your maps first if you want to keep them.', { maps: p.maps, trash: p.trash, files: p.files }), type: t('DELETE'), action: t('Delete my account'), danger: true });
    if (!ok) return;
    const run = () => A.rpc('request_account_deletion');
    try {
      if (window.AccountMfa && (p.role === 'admin' || p.role === 'owner')) await AccountMfa.withStep(run); else await run();
      gate('hourglass_empty', t('Deleting your account…'), t('Your maps and files are being removed.'), '');
      let res = null; try { res = await fn('account', { action: 'delete' }); } catch (e) { res = { status: 'pending', error: e }; }
      await A.signOut();
      if (res && res.status === 'done') gate('check_circle', t('Your account was deleted'), t('Your profile, maps and files were removed. Maps saved on this device are still in this browser.'), `<a class="btn primary" href="index.html">${esc(t('Open the map'))}</a>`);
      else gate('schedule', t('Your account is closed and is being removed'), t('You are signed out and the account can no longer be used. The removal of its files did not finish yet; the service keeps trying until it is done.'), `<a class="btn primary" href="index.html">${esc(t('Open the map'))}</a>`);
    } catch (x) { if (x.kind !== 'cancelled') A.toast(A.fault(x).say, 'error', 9000); }
  }
  window.AccountPage = { render, fn };
  A.on('signin', render); A.on('signout', () => { if (!document.querySelector('.acct-gate')) render(); });
  A.config().then(() => { if (!A.configured || !A.hasSession()) return render(); gate('hourglass_empty', t('Loading your account…'), '', ''); A.connect().then(render, (e) => gate('error', t('Accounts are not available right now'), e.say, `<button type="button" class="btn" onclick="location.reload()">${esc(t('Try again'))}</button>`)); });
})();
