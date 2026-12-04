/* PR Data Observatory: the authenticator-app step for administrators and owners (docs/accounts.md). Used by account.html and admin.html.
   The step is the provider's own (time-based codes from an authenticator app). This file only draws its screens. Whether a session passed the
   step is decided by the service and checked again by the database on every administrator action; nothing here can grant access. */
(function () {
  'use strict';
  const A = window.Account, t = A.t, esc = A.esc;
  /** { enrolled: a verified factor exists, factorId, level: this session's level, passed: level is aal2 } */
  async function status() {
    const c = await A.connect(), f = await c.auth.mfa.listFactors(), l = await c.auth.mfa.getAuthenticatorAssuranceLevel();
    if (f.error) throw A.fault(f.error); if (l.error) throw A.fault(l.error);
    const v = (f.data.totp || []).filter(x => x.status === 'verified');
    return { enrolled: v.length > 0, factorId: v[0] && v[0].id, factors: v, level: l.data.currentLevel, passed: l.data.currentLevel === 'aal2' };
  }
  const codeField = (id) => `<label for="${id}">${esc(t('6-digit code from the app'))}</label><input id="${id}" class="acct-code" type="text" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]*" maxlength="10" required style="--n:6">`;
  const digits = (inp) => { const v = inp.value.replace(/\D/g, '').slice(0, 6); if (v !== inp.value) inp.value = v; return v; };
  /** Asks for the current code of the app and raises this session to the second level. Resolves true, or false when the person closes the dialog. */
  function challenge(why) {
    return new Promise(async (ok) => {
      let st; try { st = await status(); } catch (e) { A.toast(e.say, 'error', 7000); return ok(false); }
      if (!st.enrolled) return ok(await enroll(why));
      const d = A.dialog('acct-confirm', t('Confirm with your authenticator app')); let done = false;
      d.innerHTML = `<form class="acct-form" novalidate><div class="acct-mark">${A.icon('shield')}</div><h2>${esc(t('Confirm with your authenticator app'))}</h2><p class="acct-lead">${esc(why || t('Administration needs a second step. Open your authenticator app and type the code it shows for the PR Data Observatory.'))}</p>
        ${codeField('mfaCode')}<p class="acct-msg" role="alert" hidden></p><div class="acct-row"><button type="button" class="acct-quiet" id="mfaNo">${esc(t('Cancel'))}</button><button type="submit" class="acct-primary">${esc(t('Confirm'))}</button></div>
        <p class="acct-fine">${esc(t('Lost the device with the app? An owner of the Observatory can reset this step for you after checking who you are. There are no backup codes.'))}</p></form>`;
      const f = d.querySelector('form'), inp = d.querySelector('#mfaCode'), msg = d.querySelector('.acct-msg');
      d.addEventListener('close', () => ok(done)); d.querySelector('#mfaNo').onclick = () => d.close();
      inp.oninput = () => { if (digits(inp).length === 6) f.requestSubmit(); };
      f.onsubmit = async (e) => {
        e.preventDefault(); const code = digits(inp); if (code.length !== 6) return inp.focus();
        f.querySelector('[type=submit]').disabled = true; msg.hidden = false; msg.className = 'acct-msg'; msg.textContent = t('Checking…');
        try {
          const c = await A.connect(), ch = await c.auth.mfa.challenge({ factorId: st.factorId }); if (ch.error) throw ch.error;
          const v = await c.auth.mfa.verify({ factorId: st.factorId, challengeId: ch.data.id, code }); if (v.error) throw v.error;
          done = true; d.close();
        } catch (x) { f.querySelector('[type=submit]').disabled = false; msg.className = 'acct-msg is-error'; msg.textContent = /rate/i.test(String(x.message)) || x.status === 429 ? A.fault({ kind: 'rate' }).say : t('That code is not right. Codes change every 30 seconds: type the one the app shows now.'); inp.value = ''; inp.focus(); }
      };
      d.showModal(); inp.focus();
    });
  }
  /** First set-up: the app scans a QR code (or the person types the key), then proves it with one code. Nothing is active until that code is right. */
  function enroll(why) {
    return new Promise(async (ok) => {
      const d = A.dialog('acct-confirm acct-enroll', t('Set up your authenticator app')); let done = false, factorId = null;
      d.addEventListener('close', async () => { if (!done && factorId) { try { const c = await A.connect(); await c.auth.mfa.unenroll({ factorId }); } catch (e) { /* an unfinished set-up expires on its own */ } } ok(done); });
      d.innerHTML = `<div class="acct-form"><p class="acct-lead" role="status">${esc(t('One moment…'))}</p></div>`; d.showModal();
      try {
        const c = await A.connect(), old = await c.auth.mfa.listFactors();
        for (const f of ((old.data && old.data.all) || []).filter(x => x.factor_type === 'totp' && x.status !== 'verified')) await c.auth.mfa.unenroll({ factorId: f.id });   // an earlier set-up that was never finished
        const r = await c.auth.mfa.enroll({ factorType: 'totp', friendlyName: 'Authenticator ' + new Date().toISOString().slice(0, 10) }); if (r.error) throw r.error;
        factorId = r.data.id;
        const qr = String(r.data.totp.qr_code || ''), src = /^data:image\//.test(qr) ? qr : 'data:image/svg+xml;utf8,' + encodeURIComponent(qr);
        d.innerHTML = `<form class="acct-form" novalidate><h2>${esc(t('Set up your authenticator app'))}</h2><p class="acct-lead">${esc(why || t('Administrators confirm each session with a code from an authenticator app, such as Microsoft Authenticator or Google Authenticator.'))}</p>
          <ol class="acct-steps"><li>${esc(t('Open the app and add an account.'))}</li><li>${esc(t('Scan this code, or type the key under it.'))}<div class="acct-qr"><img src="${esc(src)}" alt="${esc(t('QR code for the authenticator app'))}" width="176" height="176"><code translate="no">${esc(r.data.totp.secret || '')}</code></div></li><li>${esc(t('Type the 6-digit code the app shows.'))}</li></ol>
          ${codeField('mfaNew')}<p class="acct-msg" role="alert" hidden></p><div class="acct-row"><button type="button" class="acct-quiet" id="mfaNo">${esc(t('Cancel'))}</button><button type="submit" class="acct-primary">${esc(t('Turn on'))}</button></div></form>`;
        const f = d.querySelector('form'), inp = d.querySelector('#mfaNew'), msg = d.querySelector('.acct-msg'); d.querySelector('#mfaNo').onclick = () => d.close(); inp.focus();
        f.onsubmit = async (e) => {
          e.preventDefault(); const code = digits(inp); if (code.length !== 6) return inp.focus();
          f.querySelector('[type=submit]').disabled = true;
          try { const ch = await c.auth.mfa.challenge({ factorId }); if (ch.error) throw ch.error; const v = await c.auth.mfa.verify({ factorId, challengeId: ch.data.id, code }); if (v.error) throw v.error; done = true; d.close(); A.toast(t('The authenticator app is set up.'), 'ok'); }
          catch (x) { f.querySelector('[type=submit]').disabled = false; msg.hidden = false; msg.className = 'acct-msg is-error'; msg.textContent = t('That code is not right. Codes change every 30 seconds: type the one the app shows now.'); inp.value = ''; inp.focus(); }
        };
      } catch (e) { const f = A.fault(e); d.innerHTML = `<div class="acct-form"><h2>${esc(t('The set-up could not start'))}</h2><p class="acct-lead">${esc(f.say)}</p><div class="acct-row"><button type="button" class="acct-primary" id="mfaOk">${esc(t('Close'))}</button></div></div>`; d.querySelector('#mfaOk').onclick = () => d.close(); }
    });
  }
  /** Runs fn; when the database answers that the second step is missing or too old, asks for it and runs fn once more. */
  async function withStep(fn, why) {
    try { return await fn(); } catch (e) { const f = A.fault(e); if (f.kind !== 'mfa_required' && f.kind !== 'reauthentication_required') throw f; if (!(await window.AccountMfa.challenge(f.kind === 'reauthentication_required' ? t('This change is sensitive. Type a new code from your authenticator app to confirm it is you.') : why))) { const c = new Error('cancelled'); c.kind = 'cancelled'; throw c; } return fn(); }
  }
  // One dialog at a time: a page that asks twice (its first load and the sign-in event arrive together) gets the answer of the one that is open.
  let open = null;
  const once = (f) => (why) => open || (open = Promise.resolve(f(why)).finally(() => { open = null; }));
  window.AccountMfa = { status, challenge: once(challenge), enroll: once(enroll), withStep };
})();
