/* PR Data Observatory: Administration (admin.html; docs/accounts.md). For FPR administrators and owners.

   This page decides nothing about access. Every figure and every action is a call that the database answers only for an active administrator
   or owner whose session passed the authenticator-app step; a person who opens this page without that sees "no access", and a person who calls
   the functions directly is refused the same way. Private map content is never requested here. */
(function () {
  'use strict';
  const A = window.Account, M = window.AccountMfa, t = A.t, esc = A.esc, root = document.getElementById('acctMain');
  const ic = (n) => `<span class="ms-icon" aria-hidden="true">${n}</span>`;
  const gate = (icon, title, text, actions) => { root.innerHTML = `<div class="acct-gate">${ic(icon)}<h2>${esc(title)}</h2><p>${esc(text)}</p><div class="acct-row is-center">${actions || ''}</div></div>`; };
  const call = (name, args) => M.withStep(() => A.rpc(name, args));
  const fn = (action, body) => M.withStep(() => A.connect().then(c => c.functions.invoke('admin', { body: Object.assign({ action }, body) })).then(async (r) => { if (r.error) { let j = null; try { j = await r.error.context.json(); } catch (e) { /* no body */ } throw A.fault(j && j.error ? { code: 'PT' + (j.status || 400), message: j.error, hint: j.hint } : r.error); } return r.data; }));
  const VIEWS = [['overview', 'Overview', 'dashboard'], ['users', 'Users', 'group'], ['maps', 'Maps & storage', 'map'], ['log', 'Activity log', 'history'], ['settings', 'Settings', 'tune']];
  const V = { view: (location.hash.replace('#', '').split('/')[0]) || 'overview', users: { q: '', status: '', role: '', page: 0 }, maps: { q: '', trash: '', page: 0 }, log: { q: '', page: 0 } }, SIZE = 25;
  const ROLE = { user: 'User', admin: 'Administrator', owner: 'Owner' }, STATUS = { active: 'Active', suspended: 'Suspended', deleting: 'Being deleted' };
  const ACTION = { 'user.suspended': 'Suspended an account', 'user.reactivated': 'Reactivated an account', 'user.role_changed': 'Changed a role', 'user.storage_limit_changed': 'Changed a storage limit', 'user.invited': 'Invited a person', 'user.sessions_revoked': 'Ended the sessions of an account', 'user.deleted': 'Deleted an account', 'user.second_step_reset': 'Reset an authenticator app', 'account.delete_requested': 'Asked to delete their own account', 'account.deleted': 'An account was removed', 'setting.changed': 'Changed a setting', 'map.trashed_by_admin': "Moved a person's map to the trash", 'map.restored_by_admin': "Restored a person's map", 'trash.emptied': 'Old maps were removed from the trash', 'owner.bootstrapped': 'The first owner was set', 'system.cleanup': 'Scheduled clean-up ran' };
  const SETTING = { registration_open: ['New accounts', 'Anyone can create an account. When off, only invited addresses can.'], default_storage_limit_bytes: ['Storage for each account (MB)', 'The most an account can hold in maps and uploaded files, unless it has a limit of its own.'], max_maps_per_user: ['Maps for each account', 'The most maps an account can hold, the trash included.'], trash_retention_days: ['Days in the trash', 'A deleted map waits this long before it is removed for good.'], support_contact: ['Support contact', 'An email address or link shown to people who need help with their account.'] };
  const pill = (kind, text) => `<span class="acct-pill is-${esc(kind)}">${esc(text)}</span>`;
  const fail = (box, e) => { const f = A.fault(e); if (f.kind === 'cancelled') return; box.innerHTML = `<div class="ws-empty-card acct-state">${ic(f.kind === 'offline' ? 'wifi_off' : 'error')}<b>${esc(t(f.kind === 'offline' ? 'You are offline' : 'This could not be loaded'))}</b><p>${esc(f.say)}</p><button type="button" class="btn" data-retry>${esc(t('Try again'))}</button></div>`; box.querySelector('[data-retry]').onclick = () => show(V.view); };
  const pager = (total, st) => { const pages = Math.max(1, Math.ceil(total / SIZE)); return `<div class="acct-pager"><span>${esc(t('{from}–{to} of {total}', { from: total ? st.page * SIZE + 1 : 0, to: Math.min(total, (st.page + 1) * SIZE), total }))}</span><button type="button" class="btn small" data-pg="-1" ${st.page <= 0 ? 'disabled' : ''}>${esc(t('Previous'))}</button><button type="button" class="btn small" data-pg="1" ${st.page >= pages - 1 ? 'disabled' : ''}>${esc(t('Next'))}</button></div>`; };
  const wirePager = (box, st, again) => box.querySelectorAll('[data-pg]').forEach(b => { b.onclick = () => { st.page += +b.dataset.pg; again(); }; });
  let typing = 0; const later = (f) => { clearTimeout(typing); typing = setTimeout(f, 300); };

  function frame() {
    document.title = t('Administration') + ' · PR Data Observatory';
    root.innerHTML = `<div class="acct-adminbar">${ic('shield')}<b>${esc(t('Administration'))}</b><span>${esc(t('You are managing the Observatory’s accounts. What you do here is recorded in the activity log.'))}</span></div>
      <div class="acct-admin"><nav class="acct-side" aria-label="${esc(t('Administration sections'))}">${VIEWS.map(([k, n, i]) => `<a href="#${k}" data-v="${k}">${ic(i)}<span>${esc(t(n))}</span></a>`).join('')}</nav><section id="adBody" class="acct-adminbody" aria-live="polite"></section></div>`;
    root.querySelectorAll('[data-v]').forEach(a => { a.onclick = (e) => { e.preventDefault(); history.replaceState(null, '', '#' + a.dataset.v); show(a.dataset.v); }; });
  }
  function show(v) {
    V.view = VIEWS.some(x => x[0] === v) ? v : 'overview';
    root.querySelectorAll('[data-v]').forEach(a => a.dataset.v === V.view ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
    const box = document.getElementById('adBody'); box.innerHTML = `<p class="ws-muted" role="status">${esc(t('Loading…'))}</p>`;
    ({ overview, users, maps, log, settings })[V.view](box).catch(e => fail(box, e));
  }

  async function overview(box) {
    const o = await call('admin_overview'), s = o.by_status || {}, r = o.by_role || {};
    const card = (n, label, sub) => `<div class="acct-stat"><b>${esc(n)}</b><span>${esc(label)}</span>${sub ? `<i>${esc(sub)}</i>` : ''}</div>`;
    const health = [[o.deletions_waiting, 'Account deletions still being cleaned up'], [o.files_waiting_cleanup, 'Deleted files still to be removed from storage'], [o.invitations_open, 'Invitations not yet accepted']];
    box.innerHTML = `<h1>${esc(t('Overview'))}</h1><p class="ws-muted">${esc(t('Counted now, from the account service. {when}', { when: A.when(o.generated_at, true) }))}</p>
      <div class="acct-stats">${card(o.users, t('Accounts'), t('{a} active · {s} suspended', { a: s.active || 0, s: s.suspended || 0 }))}${card((r.admin || 0) + (r.owner || 0), t('Administrators and owners'), t('Owners: {o}', { o: r.owner || 0 }))}${card(o.maps, t('Saved maps'), t('{n} in the trash', { n: o.maps_in_trash }))}${card(A.bytes(Number(o.map_bytes) + Number(o.file_bytes)), t('Storage used'), t('{n} uploaded files', { n: o.files }))}</div>
      <h2>${esc(t('Service'))}</h2><ul class="acct-health"><li class="is-ok">${ic('check_circle')}${esc(t('The account service answered this request.'))}</li>${health.map(([n, l]) => `<li class="${n ? 'is-warn' : 'is-ok'}">${ic(n ? 'pending' : 'check_circle')}${esc(t(l))}: <b>${esc(n)}</b></li>`).join('')}<li>${ic('info')}${esc(t('New accounts: {state}', { state: t(o.settings.registration_open ? 'open to everyone' : 'by invitation only') }))}</li><li>${ic('help')}${esc(t('Email delivery and sign-in errors are not measured here. They are in the provider’s own dashboard.'))}</li></ul>`;
  }

  async function users(box) {
    const st = V.users, rows = await call('admin_list_users', { p_search: st.q || null, p_status: st.status || null, p_role: st.role || null, p_limit: SIZE, p_offset: st.page * SIZE }), total = rows.length ? Number(rows[0].total) : 0;
    const again = () => users(box).catch(e => fail(box, e));
    box.innerHTML = `<div class="acct-head"><div><h1>${esc(t('Users'))}</h1></div><button type="button" class="btn primary" id="adInvite">${ic('person_add')}${esc(t('Invite a person'))}</button></div>
      <div class="acct-tools"><label class="ws-search">${ic('search')}<input type="search" id="adQ" value="${esc(st.q)}" placeholder="${esc(t('Search by name or email'))}" aria-label="${esc(t('Search users by name or email'))}" autocomplete="off"></label>
        <label class="ws-sort">${esc(t('Status'))} <select id="adStatus"><option value="">${esc(t('All'))}</option>${Object.keys(STATUS).map(k => `<option value="${k}" ${st.status === k ? 'selected' : ''}>${esc(t(STATUS[k]))}</option>`).join('')}</select></label>
        <label class="ws-sort">${esc(t('Role'))} <select id="adRole"><option value="">${esc(t('All'))}</option>${Object.keys(ROLE).map(k => `<option value="${k}" ${st.role === k ? 'selected' : ''}>${esc(t(ROLE[k]))}</option>`).join('')}</select></label></div>
      ${rows.length ? `<div class="ws-tblwrap"><table class="ws-tbl acct-tbl"><thead><tr><th>${esc(t('Person'))}</th><th>${esc(t('Role'))}</th><th>${esc(t('Status'))}</th><th>${esc(t('Created'))}</th><th>${esc(t('Last sign-in'))}</th><th class="is-num">${esc(t('Maps'))}</th></tr></thead><tbody>${rows.map(u => `<tr><td><button type="button" class="acct-link" data-u="${esc(u.id)}"><b>${esc(u.display_name || u.email)}</b></button>${u.display_name ? `<i>${esc(u.email)}</i>` : ''}</td><td>${pill(u.role, t(ROLE[u.role]))}</td><td>${pill(u.status, t(STATUS[u.status]))}</td><td>${esc(A.when(u.created_at))}</td><td>${esc(u.last_sign_in_at ? A.when(u.last_sign_in_at, true) : t('Never'))}</td><td class="is-num">${esc(u.map_count)}</td></tr>`).join('')}</tbody></table></div>${pager(total, st)}`
        : `<div class="ws-empty-card acct-state">${ic('person_search')}<b>${esc(t('No account matches'))}</b><p>${esc(t('Change the search or the filters.'))}</p></div>`}`;
    box.querySelector('#adQ').oninput = (e) => later(() => { st.q = e.target.value.trim(); st.page = 0; again().then(() => { const q = document.getElementById('adQ'); if (q) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); } }); });
    box.querySelector('#adStatus').onchange = (e) => { st.status = e.target.value; st.page = 0; again(); };
    box.querySelector('#adRole').onchange = (e) => { st.role = e.target.value; st.page = 0; again(); };
    box.querySelectorAll('[data-u]').forEach(b => { b.onclick = () => user(b.dataset.u, again); });
    box.querySelector('#adInvite').onclick = async () => {
      const email = await A.confirm({ title: t('Invite a person'), text: t('They receive an email from the Observatory with a link to sign in. They start as an ordinary user.'), input: t('Email address'), max: 254, action: t('Send the invitation') }); if (!email) return;
      try { await fn('invite', { email }); A.toast(t('Invitation sent to {email}.', { email: email.toLowerCase() }), 'ok'); } catch (e) { if (e.kind !== 'cancelled') A.toast(A.fault(e).say, 'error', 8000); }
    };
    wirePager(box, st, again);
  }
  /** One account: what support needs to know, and the actions this administrator may take. The database decides again on each one. */
  async function user(id, again) {
    const d = A.dialog('acct-drawer', t('Account'));
    d.innerHTML = `<div class="acct-form"><p role="status">${esc(t('Loading…'))}</p></div>`; d.showModal();
    const draw = async () => {
      let u; try { u = await call('admin_get_user', { p_id: id }); } catch (e) { d.close(); if (e.kind !== 'cancelled') A.toast(A.fault(e).say, 'error', 7000); return; }
      const me = A.profile.role, can = !u.is_self && (me === 'owner' || u.role === 'user'), kv = (k, v) => `<div><dt>${esc(k)}</dt><dd>${v}</dd></div>`;
      d.innerHTML = `<div class="acct-form"><button type="button" class="acct-x" aria-label="${esc(t('Close'))}">${A.icon('close')}</button>
        <h2>${esc(u.display_name || u.email)}</h2><p class="acct-lead">${esc(u.email)}${u.is_self ? ' · ' + esc(t('This is you')) : ''}</p>
        <dl class="acct-dl">${kv(t('Role'), pill(u.role, t(ROLE[u.role])))}${kv(t('Status'), pill(u.status, t(STATUS[u.status])))}${kv(t('Organization'), esc(u.organization || '—'))}${kv(t('Created'), esc(A.when(u.created_at, true)))}${kv(t('Last sign-in'), esc(u.last_sign_in_at ? A.when(u.last_sign_in_at, true) : t('Never')))}${kv(t('Maps'), esc(t('{maps} maps, {trash} in the trash, {files} files', { maps: u.maps, trash: u.maps_in_trash, files: u.files })))}${kv(t('Storage'), esc(t('{used} of {limit} used', { used: A.bytes(u.usage_bytes), limit: A.bytes(u.limit_bytes) })) + (u.own_limit ? ' · ' + esc(t('own limit')) : ''))}${kv(t('Authenticator app'), esc(t(u.second_step_set_up ? 'Set up' : 'Not set up')))}</dl>
        <p class="ws-muted">${esc(t('The content of this person’s maps is private and is not shown to administrators.'))}</p>
        ${can ? `<h3>${esc(t('Actions'))}</h3><div class="acct-actions">
          ${u.status === 'suspended' ? `<button type="button" class="btn" data-a="active">${ic('play_circle')}${esc(t('Reactivate'))}</button>` : u.status === 'active' ? `<button type="button" class="btn" data-a="suspended">${ic('block')}${esc(t('Suspend'))}</button>` : ''}
          <button type="button" class="btn" data-a="revoke">${ic('logout')}${esc(t('End all sessions'))}</button>
          <button type="button" class="btn" data-a="limit">${ic('database')}${esc(t('Change storage limit'))}</button>
          ${me === 'owner' ? `<label class="ws-sort">${esc(t('Role'))} <select data-a="role">${Object.keys(ROLE).map(k => `<option value="${k}" ${u.role === k ? 'selected' : ''}>${esc(t(ROLE[k]))}</option>`).join('')}</select></label>${u.second_step_set_up ? `<button type="button" class="btn" data-a="mfa">${ic('phonelink_erase')}${esc(t('Reset authenticator app'))}</button>` : ''}` : ''}
          <button type="button" class="btn is-danger" data-a="delete">${ic('delete_forever')}${esc(t('Delete account'))}</button></div>` : `<p class="acct-fine">${esc(u.is_self ? t('You cannot change your own role or status here. Another owner can.') : t('Only an owner can manage administrators and owners.'))}</p>`}</div>`;
      d.querySelector('.acct-x').onclick = () => d.close();
      const done = (msg) => { A.toast(msg, 'ok'); draw(); again(); }, bad = (e) => { if (e.kind !== 'cancelled') A.toast(A.fault(e).say, 'error', 8000); draw(); };
      d.querySelectorAll('button[data-a]').forEach(b => { b.onclick = async () => {
        const a = b.dataset.a;
        try {
          if (a === 'suspended') { const why = await A.confirm({ title: t('Suspend {email}?', { email: u.email }), text: t('They lose access to their account at once, on every device. Their maps are kept and nothing is deleted. You can reactivate the account later.'), reason: true, action: t('Suspend'), danger: true }); if (!why) return; await call('admin_set_status', { p_id: id, p_status: 'suspended', p_reason: why }); done(t('Account suspended.')); }
          else if (a === 'active') { const why = await A.confirm({ title: t('Reactivate {email}?', { email: u.email }), text: t('They can sign in and use their maps again.'), reason: 'optional', action: t('Reactivate') }); if (!why) return; await call('admin_set_status', { p_id: id, p_status: 'active', p_reason: why === true ? null : why }); done(t('Account reactivated.')); }
          else if (a === 'revoke') { const why = await A.confirm({ title: t('End all sessions of {email}?', { email: u.email }), text: t('They are signed out everywhere and must sign in again with a new code. A device that is in use can keep working for up to an hour.'), reason: true, action: t('End all sessions') }); if (!why) return; await fn('revoke_sessions', { user: id, reason: why }); done(t('Sessions ended.')); }
          else if (a === 'limit') { const mb = await A.confirm({ title: t('Storage limit for {email}', { email: u.email }), text: t('In megabytes. Type 0 to go back to the limit every account has.'), input: t('Megabytes'), value: String(Math.round(u.limit_bytes / 1048576)), max: 6, action: t('Save') }); if (mb == null) return; const n = Math.round(Number(mb)); if (!(n >= 0 && n <= 10240)) return A.toast(A.fault({ code: 'PT422', message: 'bad_value' }).say, 'error'); await call('admin_set_user_limit', { p_id: id, p_bytes: n ? n * 1048576 : null, p_reason: null }); done(t('Storage limit saved.')); }
          else if (a === 'mfa') { const why = await A.confirm({ title: t('Reset the authenticator app of {email}?', { email: u.email }), text: t('Do this only after checking, by a call or in person, that the request comes from them. They will set up the app again the next time they open Administration.'), reason: true, action: t('Reset'), danger: true }); if (!why) return; await fn('reset_second_step', { user: id, reason: why }); done(t('Authenticator app reset.')); }
          else if (a === 'delete') { const why = await A.confirm({ title: t('Delete the account of {email}?', { email: u.email }), text: t('Their profile, maps, trash and uploaded files are removed for good. This cannot be undone.'), reason: true, type: t('DELETE'), action: t('Delete account'), danger: true }); if (!why) return; const r = await fn('delete_user', { user: id, reason: why }); A.toast(t(r && r.status === 'done' ? 'Account deleted.' : 'The account is closed. The removal of its files is still being finished.'), 'ok', 7000); d.close(); again(); }
        } catch (e) { bad(e); }
      }; });
      const rs = d.querySelector('select[data-a=role]'); if (rs) rs.onchange = async () => { const to = rs.value; try { const why = await A.confirm({ title: t('Make {email} {role}?', { email: u.email, role: t(ROLE[to]).toLowerCase() }), text: t(to === 'user' ? 'They lose access to Administration at once.' : to === 'owner' ? 'An owner can manage every account, administrators and owners included, and change every setting.' : 'An administrator can manage ordinary users and the everyday settings.'), reason: true, action: t('Change role'), danger: to !== 'user' }); if (!why) return draw(); await call('admin_set_role', { p_id: id, p_role: to, p_reason: why }); done(t('Role changed.')); } catch (e) { bad(e); } };
    };
    draw();
  }

  async function maps(box) {
    const st = V.maps, rows = await call('admin_list_maps', { p_search: st.q || null, p_trash: st.trash === '' ? null : st.trash === '1', p_limit: SIZE, p_offset: st.page * SIZE }), total = rows.length ? Number(rows[0].total) : 0, owner = A.profile.role === 'owner';
    const again = () => maps(box).catch(e => fail(box, e));
    box.innerHTML = `<h1>${esc(t('Maps & storage'))}</h1><p class="ws-muted">${esc(t('Who owns each map, its size and its dates, for support. The content of a map is private and is not shown here.'))}</p>
      <div class="acct-tools"><label class="ws-search">${ic('search')}<input type="search" id="adMQ" value="${esc(st.q)}" placeholder="${esc(t('Search by map name or owner email'))}" aria-label="${esc(t('Search maps by name or owner email'))}" autocomplete="off"></label>
        <label class="ws-sort">${esc(t('Show'))} <select id="adMT"><option value="">${esc(t('All'))}</option><option value="0" ${st.trash === '0' ? 'selected' : ''}>${esc(t('Not in the trash'))}</option><option value="1" ${st.trash === '1' ? 'selected' : ''}>${esc(t('In the trash'))}</option></select></label></div>
      ${rows.length ? `<div class="ws-tblwrap"><table class="ws-tbl acct-tbl"><thead><tr><th>${esc(t('Map'))}</th><th>${esc(t('Owner'))}</th><th class="is-num">${esc(t('Size'))}</th><th class="is-num">${esc(t('Files'))}</th><th>${esc(t('Last edited'))}</th><th>${esc(t('State'))}</th>${owner ? `<th><span class="acct-sr">${esc(t('Actions'))}</span></th>` : ''}</tr></thead><tbody>${rows.map(m => `<tr><td><b>${esc(m.title)}</b></td><td>${esc(m.owner_email)}</td><td class="is-num">${esc(A.bytes(m.size_bytes))}</td><td class="is-num">${esc(m.file_count)}${Number(m.file_bytes) ? ' · ' + esc(A.bytes(m.file_bytes)) : ''}</td><td>${esc(A.when(m.updated_at, true))}</td><td>${m.deleted_at ? pill('suspended', t('In the trash since {date}', { date: A.when(m.deleted_at) })) : pill('active', t('Saved'))}</td>${owner ? `<td><button type="button" class="btn small" data-m="${esc(m.id)}" data-r="${m.deleted_at ? 1 : 0}" data-n="${esc(m.title)}">${esc(t(m.deleted_at ? 'Restore' : 'Move to trash'))}</button></td>` : ''}</tr>`).join('')}</tbody></table></div>${pager(total, st)}`
        : `<div class="ws-empty-card acct-state">${ic('map')}<b>${esc(t('No map matches'))}</b><p>${esc(t('Change the search or the filter.'))}</p></div>`}`;
    box.querySelector('#adMQ').oninput = (e) => later(() => { st.q = e.target.value.trim(); st.page = 0; again().then(() => { const q = document.getElementById('adMQ'); if (q) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); } }); });
    box.querySelector('#adMT').onchange = (e) => { st.trash = e.target.value; st.page = 0; again(); };
    box.querySelectorAll('[data-m]').forEach(b => { b.onclick = async () => { const restore = b.dataset.r === '1'; try { const why = await A.confirm({ title: t(restore ? 'Restore “{name}”?' : 'Move “{name}” to the trash?', { name: b.dataset.n }), text: t(restore ? 'The map goes back to its owner’s maps.' : 'The owner can restore it from their trash until it is removed for good.'), reason: true, action: t(restore ? 'Restore' : 'Move to trash'), danger: !restore }); if (!why) return; await call('admin_trash_map', { p_id: b.dataset.m, p_restore: restore, p_reason: why }); A.toast(t('Done.'), 'ok'); again(); } catch (e) { if (e.kind !== 'cancelled') A.toast(A.fault(e).say, 'error', 8000); } }; });
    wirePager(box, st, again);
  }

  async function log(box) {
    const st = V.log, rows = await call('admin_list_audit', { p_search: st.q || null, p_action: null, p_limit: 50, p_offset: st.page * 50 }), total = rows.length ? Number(rows[0].total) : 0;
    const again = () => log(box).catch(e => fail(box, e)), det = (r) => { const d = r.detail || {}, bits = []; if (d.from !== undefined || d.to !== undefined) bits.push(t('{from} → {to}', { from: d.from == null ? '—' : typeof d.from === 'string' ? t(ROLE[d.from] || STATUS[d.from] || d.from) : JSON.stringify(d.from), to: d.to == null ? '—' : typeof d.to === 'string' ? t(ROLE[d.to] || STATUS[d.to] || d.to) : JSON.stringify(d.to) })); if (d.maps !== undefined) bits.push(t('{n} maps', { n: d.maps })); if (r.reason) bits.push(t('Reason: {why}', { why: r.reason })); return bits.join(' · '); };
    box.innerHTML = `<h1>${esc(t('Activity log'))}</h1><p class="ws-muted">${esc(t('Written by the service when an administrator or the system acts on an account, a role or a setting. It cannot be edited or deleted, and it never holds sign-in codes or the content of a map.'))}</p>
      <div class="acct-tools"><label class="ws-search">${ic('search')}<input type="search" id="adLQ" value="${esc(st.q)}" placeholder="${esc(t('Search by person or action'))}" aria-label="${esc(t('Search the activity log'))}" autocomplete="off"></label></div>
      ${rows.length ? `<div class="ws-tblwrap"><table class="ws-tbl acct-tbl is-log"><thead><tr><th>${esc(t('When'))}</th><th>${esc(t('Who'))}</th><th>${esc(t('What'))}</th><th>${esc(t('On'))}</th><th>${esc(t('Result'))}</th><th>${esc(t('Details'))}</th></tr></thead><tbody>${rows.map(r => `<tr><td>${esc(A.when(r.at, true))}</td><td>${esc(r.actor_label === 'system' ? t('The system') : r.actor_label || '—')}</td><td>${esc(ACTION[r.action] ? t(ACTION[r.action]) : r.action)}</td><td>${esc(r.target_label || (r.target_type === 'setting' ? r.target_id : '—'))}</td><td>${pill(r.outcome === 'ok' ? 'active' : 'suspended', t(r.outcome === 'ok' ? 'Done' : r.outcome === 'denied' ? 'Refused' : 'Failed'))}</td><td class="is-wrap">${esc(det(r))}</td></tr>`).join('')}</tbody></table></div><div class="acct-pager"><span>${esc(t('{from}–{to} of {total}', { from: st.page * 50 + 1, to: Math.min(total, (st.page + 1) * 50), total }))}</span><button type="button" class="btn small" data-pg="-1" ${st.page <= 0 ? 'disabled' : ''}>${esc(t('Previous'))}</button><button type="button" class="btn small" data-pg="1" ${(st.page + 1) * 50 >= total ? 'disabled' : ''}>${esc(t('Next'))}</button></div>`
        : `<div class="ws-empty-card acct-state">${ic('history')}<b>${esc(t(st.q ? 'Nothing in the log matches' : 'Nothing has been recorded yet'))}</b><p>${esc(t('Actions on accounts, roles and settings appear here as they happen.'))}</p></div>`}`;
    box.querySelector('#adLQ').oninput = (e) => later(() => { st.q = e.target.value.trim(); st.page = 0; again().then(() => { const q = document.getElementById('adLQ'); if (q) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); } }); });
    wirePager(box, st, again);
  }

  async function settings(box) {
    const s = await call('admin_get_settings'), owner = A.profile.role === 'owner';
    const field = (k) => { const v = s[k].value, lock = s[k].owner_only && !owner, id = 'adS_' + k; const inp = k === 'registration_open' ? `<select id="${id}" ${lock ? 'disabled' : ''}><option value="true" ${v ? 'selected' : ''}>${esc(t('Open to everyone'))}</option><option value="false" ${v ? '' : 'selected'}>${esc(t('By invitation only'))}</option></select>` : k === 'support_contact' ? `<input id="${id}" type="text" maxlength="200" value="${esc(v)}" ${lock ? 'disabled' : ''}>` : `<input id="${id}" type="number" inputmode="numeric" min="1" step="1" value="${esc(k === 'default_storage_limit_bytes' ? Math.round(v / 1048576) : v)}" ${lock ? 'disabled' : ''}>`;
      return `<form class="acct-setting" data-k="${k}" novalidate><div><label for="${id}">${esc(t(SETTING[k][0]))}</label><p class="ws-muted">${esc(t(SETTING[k][1]))}${lock ? ' ' + esc(t('Only an owner can change this.')) : ''}</p></div><div class="acct-row">${inp}<button type="submit" class="btn small" ${lock ? 'disabled' : ''}>${esc(t('Save'))}</button></div></form>`; };
    box.innerHTML = `<h1>${esc(t('Settings'))}</h1><p class="ws-muted">${esc(t('Each change asks for a new code from your authenticator app if the last one is older than 15 minutes, and is recorded in the activity log. Email delivery and the service’s keys are not set here: they are in the provider’s own secure settings.'))}</p>${Object.keys(SETTING).filter(k => s[k]).map(field).join('')}`;
    box.querySelectorAll('form[data-k]').forEach(f => { f.onsubmit = async (e) => { e.preventDefault(); const k = f.dataset.k, raw = f.querySelector('input,select').value; const val = k === 'registration_open' ? raw === 'true' : k === 'support_contact' ? raw.trim() : k === 'default_storage_limit_bytes' ? Math.round(Number(raw)) * 1048576 : Math.round(Number(raw)); try { await call('admin_set_setting', { p_key: k, p_value: val }); A.toast(t('Saved: {name}', { name: t(SETTING[k][0]) }), 'ok'); } catch (x) { if (x.kind !== 'cancelled') A.toast(A.fault(x).say, 'error', 8000); settings(box).catch(() => {}); } }; });
  }

  /** The way in. Signed out: sign in, then stay on this page. Not an administrator: no access. No second step yet: ask for it. */
  async function enter() {
    if (!A.configured) return gate('cloud_off', t('Accounts are not set up here'), t('This copy of the Observatory has no account service.'), `<a class="btn primary" href="index.html">${esc(t('Open the map'))}</a>`);
    if (!A.user) { gate('lock', t('Sign in to open Administration'), t('This area is for the Observatory team at Foundation for Puerto Rico.'), `<button type="button" class="btn primary" id="adIn">${esc(t('Sign in'))}</button>`); document.getElementById('adIn').onclick = () => A.signIn({ why: t('Sign in to open Administration. You will come back to this page.') }).then(enter, () => {}); return; }
    if (!A.isAdmin) return gate('block', t('You do not have access to this page'), t('Administration is for the Observatory team. Your account and your maps are not affected.'), `<a class="btn primary" href="${esc(A.page('my-maps.html'))}">${esc(t('My maps'))}</a><a class="btn" href="index.html">${esc(t('Open the map'))}</a>`);
    let st; try { st = await M.status(); } catch (e) { return gate('error', t('Administration could not be opened'), e.say, `<button type="button" class="btn" onclick="location.reload()">${esc(t('Try again'))}</button>`); }
    if (!st.passed) {
      gate('shield', t(st.enrolled ? 'Confirm with your authenticator app' : 'Set up your authenticator app'), t(st.enrolled ? 'Administration needs a code from your authenticator app in each session.' : 'Before you can open Administration, set up an authenticator app. It takes about two minutes.'), `<button type="button" class="btn primary" id="adStep">${esc(t(st.enrolled ? 'Type the code' : 'Set up now'))}</button>`);
      const go = () => (st.enrolled ? M.challenge() : M.enroll()).then(ok => { if (ok) A.refresh().then(enter); }); document.getElementById('adStep').onclick = go; return go();
    }
    frame(); show(V.view);
  }
  window.Admin = { enter, show };
  A.on('signout', enter); A.on('signin', enter);
  A.config().then(() => { if (!A.configured || !A.hasSession()) return enter(); gate('hourglass_empty', t('Loading…'), '', ''); A.connect().then(enter, (e) => gate('error', t('Accounts are not available right now'), e.say, `<button type="button" class="btn" onclick="location.reload()">${esc(t('Try again'))}</button>`)); });
})();
