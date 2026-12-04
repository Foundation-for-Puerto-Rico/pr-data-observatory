/* PR Data Observatory: My maps (my-maps.html; docs/accounts.md). A person's private library: the maps saved to their account, the trash,
   and, apart from them, the maps kept in this browser ("On this device"), which can be copied to the account when the person chooses to.
   The ready-made maps are in the Map Gallery (explore.html), never here. */
(function () {
  'use strict';
  const A = window.Account, t = A.t, esc = A.esc, root = document.getElementById('acctMain');
  const ic = (n) => `<span class="ms-icon" aria-hidden="true">${n}</span>`;
  const V = { maps: null, trash: null, tab: 'maps', q: '', sort: A.store.get('obs.maps.sort', 'edited'), view: A.store.get('obs.maps.view', 'grid'), error: null, busy: false };
  const mapUrl = (m) => 'index.html?map=' + encodeURIComponent(m.id) + (A.lang() === 'es' ? '&lang=es' : '');
  const device = () => { const all = A.store.get('twin.maps', {}); return Object.keys(all || {}).map(n => ({ name: n, saved: all[n] && all[n].saved, hash: all[n] && all[n].hash })).sort((a, b) => String(b.saved).localeCompare(String(a.saved))); };
  const okHash = (h) => typeof h === 'string' && /^#[\w\-.,~%=&:+ ]*$/.test(h) && h.length < 4000;
  async function stableKey(text) { try { const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)); return 'dev-' + [...new Uint8Array(b)].slice(0, 16).map(x => x.toString(16).padStart(2, '0')).join(''); } catch (e) { let h = 2166136261; for (let i = 0; i < text.length; i++) { h ^= text.charCodeAt(i); h = Math.imul(h, 16777619); } return 'dev-' + (h >>> 0).toString(16).padStart(8, '0') + '-' + text.length; } }

  function gate(icon, title, text, actions) { root.innerHTML = `<div class="acct-gate">${ic(icon)}<h2>${esc(title)}</h2><p>${esc(text)}</p><div class="acct-row is-center">${actions || ''}</div></div>`; }
  function shell() {
    document.title = t('My maps') + ' · PR Data Observatory';
    if (!A.configured) return gate('cloud_off', t('Accounts are not set up here'), t('This copy of the Observatory has no account service. Maps you save are kept in this browser, on the map page.'), `<a class="btn primary" href="index.html">${esc(t('Open the map'))}</a>`);
    if (!A.user) return gate('lock', t('Sign in to see your maps'), t('My maps holds the maps you saved to your account. They are private: only you can open them.'), `<button type="button" class="btn primary" id="mmIn">${esc(t('Sign in'))}</button><a class="btn" href="explore.html">${esc(t('Browse Map Gallery'))}</a>`), (document.getElementById('mmIn').onclick = () => A.signIn().then(load, () => {}));
    if (A.profile && A.profile.status !== 'active') return gate('block', t('Account suspended'), A.fault({ kind: 'account_not_active' }).say, '');
    root.innerHTML = `<div class="ws-head acct-head"><div><h1>${esc(t('My maps'))}</h1><p>${esc(t('Maps saved to your account. Private: only you can open them.'))}</p></div><a class="btn primary" href="index.html">${ic('add')}${esc(t('New map'))}</a></div>
      <div class="acct-tabs" role="tablist"><button type="button" role="tab" data-tab="maps" aria-selected="true">${esc(t('Maps'))} <span id="mmN1"></span></button><button type="button" role="tab" data-tab="trash" aria-selected="false">${esc(t('Trash'))} <span id="mmN2"></span></button></div>
      <div class="acct-tools"><label class="ws-search">${ic('search')}<input type="search" id="mmQ" placeholder="${esc(t('Search by name'))}" aria-label="${esc(t('Search my maps by name'))}" autocomplete="off"></label>
        <label class="ws-sort">${esc(t('Sort by'))} <select id="mmSort"><option value="edited">${esc(t('Last edited'))}</option><option value="created">${esc(t('Date created'))}</option><option value="name">${esc(t('Name'))}</option></select></label>
        <div class="acct-seg" role="group" aria-label="${esc(t('View'))}"><button type="button" data-view="grid" aria-label="${esc(t('Grid'))}" title="${esc(t('Grid'))}">${ic('grid_view')}</button><button type="button" data-view="list" aria-label="${esc(t('List'))}" title="${esc(t('List'))}">${ic('view_list')}</button></div></div>
      <div id="mmBody" aria-live="polite"></div>
      <section class="ws-sec acct-device" id="mmDevice" aria-labelledby="mmDevH"></section>`;
    root.querySelector('#mmSort').value = V.sort;
    root.querySelector('#mmQ').oninput = (e) => { V.q = e.target.value; body(); };
    root.querySelector('#mmSort').onchange = (e) => { V.sort = e.target.value; A.store.set('obs.maps.sort', V.sort); body(); };
    root.querySelectorAll('[data-view]').forEach(b => { b.onclick = () => { V.view = b.dataset.view; A.store.set('obs.maps.view', V.view); body(); }; });
    root.querySelectorAll('[data-tab]').forEach(b => { b.onclick = () => { V.tab = b.dataset.tab; root.querySelectorAll('[data-tab]').forEach(x => x.setAttribute('aria-selected', String(x === b))); body(); }; });
    body(); deviceSection();
  }
  const thumb = (m) => m.thumbnail && /^data:image\/(png|jpeg|webp);base64,/.test(m.thumbnail) ? `<img src="${esc(m.thumbnail)}" alt="" loading="lazy">` : `<span class="acct-nothumb" aria-hidden="true">${ic('map')}</span>`;
  function body() {
    const box = document.getElementById('mmBody'); if (!box) return;
    root.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === V.view)));
    if (V.error) { box.innerHTML = `<div class="ws-empty-card acct-state">${ic(V.error.kind === 'offline' ? 'wifi_off' : 'error')}<b>${esc(t(V.error.kind === 'offline' ? 'You are offline' : 'Your maps could not be loaded'))}</b><p>${esc(V.error.say)}</p><button type="button" class="btn" id="mmRetry">${esc(t('Try again'))}</button></div>`; box.querySelector('#mmRetry').onclick = load; return; }
    if (!V.maps) { box.innerHTML = `<div class="ws-grid acct-grid" aria-busy="true">${'<div class="acct-card is-skel"><div class="acct-thumb"></div><div class="acct-meta"><i></i><i></i></div></div>'.repeat(4)}</div><p class="acct-sr" role="status">${esc(t('Loading your maps…'))}</p>`; return; }
    document.getElementById('mmN1').textContent = V.maps.length ? '(' + V.maps.length + ')' : ''; document.getElementById('mmN2').textContent = V.trash.length ? '(' + V.trash.length + ')' : '';
    const inTrash = V.tab === 'trash', all = inTrash ? V.trash : V.maps, q = V.q.trim().toLowerCase();
    const list = all.filter(m => !q || m.title.toLowerCase().includes(q)).sort((a, b) => V.sort === 'name' ? a.title.localeCompare(b.title, A.lang()) : String(b[V.sort === 'created' ? 'created_at' : 'updated_at']).localeCompare(String(a[V.sort === 'created' ? 'created_at' : 'updated_at'])));
    if (!all.length) {
      box.innerHTML = inTrash ? `<div class="ws-empty-card acct-state">${ic('delete')}<b>${esc(t('The trash is empty'))}</b><p>${esc(t('Maps you delete wait here for {n} days, then are removed for good.', { n: days() }))}</p></div>`
        : `<div class="ws-empty-card acct-state">${ic('map')}<b>${esc(t('No maps in your account yet'))}</b><p>${esc(t('Build a map, then choose Save. It will be here on every device where you sign in.'))}</p><div class="acct-row is-center"><a class="btn primary" href="index.html">${esc(t('Create a map'))}</a><a class="btn" href="explore.html">${esc(t('Browse Map Gallery'))}</a></div></div>`;
      return;
    }
    if (!list.length) { box.innerHTML = `<div class="ws-empty-card acct-state">${ic('search_off')}<b>${esc(t('No map has that name'))}</b><p>${esc(t('Nothing in {where} matches “{q}”.', { where: t(inTrash ? 'the trash' : 'your maps'), q: V.q.trim() }))}</p></div>`; return; }
    const menu = (m) => inTrash ? `<button type="button" role="menuitem" data-a="restore">${ic('restore_from_trash')}${esc(t('Restore'))}</button><button type="button" role="menuitem" class="is-danger" data-a="purge">${ic('delete_forever')}${esc(t('Delete for good'))}</button>`
      : `<a role="menuitem" href="${esc(mapUrl(m))}">${ic('open_in_new')}${esc(t('Open'))}</a><button type="button" role="menuitem" data-a="rename">${ic('edit')}${esc(t('Rename'))}</button><button type="button" role="menuitem" data-a="duplicate">${ic('content_copy')}${esc(t('Duplicate'))}</button><button type="button" role="menuitem" data-a="download">${ic('download')}${esc(t('Download'))}</button><button type="button" role="menuitem" class="is-danger" data-a="trash">${ic('delete')}${esc(t('Move to trash'))}</button>`;
    const title = (m) => inTrash ? `<span class="acct-title">${esc(m.title)}</span>` : `<a class="acct-title" href="${esc(mapUrl(m))}">${esc(m.title)}</a>`;
    const date = (m) => inTrash ? t('Deleted {date}', { date: A.when(m.deleted_at) }) : t('Edited {date}', { date: A.when(m.updated_at) });
    const more = (m) => `<div class="acct-more"><button type="button" class="icon-btn small" aria-haspopup="menu" aria-expanded="false" aria-label="${esc(t('Actions for {name}', { name: m.title }))}">${ic('more_vert')}</button><div class="acct-menu" role="menu" hidden>${menu(m)}</div></div>`;
    const badge = `<span class="acct-badge">${ic('lock')}${esc(t('Private'))}</span>`;
    box.innerHTML = V.view === 'list'
      ? `<div class="ws-tblwrap"><table class="ws-tbl acct-tbl"><thead><tr><th>${esc(t('Name'))}</th><th>${esc(t(inTrash ? 'Deleted' : 'Last edited'))}</th><th>${esc(t('Created'))}</th><th>${esc(t('Access'))}</th><th><span class="acct-sr">${esc(t('Actions'))}</span></th></tr></thead><tbody>${list.map(m => `<tr data-id="${esc(m.id)}"><td>${title(m)}</td><td>${esc(A.when(inTrash ? m.deleted_at : m.updated_at, true))}</td><td>${esc(A.when(m.created_at))}</td><td>${badge}</td><td>${more(m)}</td></tr>`).join('')}</tbody></table></div>`
      : `<div class="ws-grid acct-grid">${list.map(m => `<article class="acct-card" data-id="${esc(m.id)}">${inTrash ? `<div class="acct-thumb">${thumb(m)}</div>` : `<a class="acct-thumb" href="${esc(mapUrl(m))}" tabindex="-1" aria-hidden="true">${thumb(m)}</a>`}<div class="acct-meta"><div>${title(m)}<span class="acct-date">${esc(date(m))}</span>${badge}</div>${more(m)}</div></article>`).join('')}</div>`;
    box.querySelectorAll('.acct-more').forEach(w => {
      const b = w.querySelector('button'), mn = w.querySelector('.acct-menu'), id = w.closest('[data-id]').dataset.id, m = all.find(x => x.id === id), items = () => [...mn.querySelectorAll('[role=menuitem]')];
      const shut = () => { mn.hidden = true; b.setAttribute('aria-expanded', 'false'); };
      b.onclick = (e) => { e.stopPropagation(); const o = mn.hidden; box.querySelectorAll('.acct-menu').forEach(x => { x.hidden = true; }); mn.hidden = !o; b.setAttribute('aria-expanded', String(o)); if (o) items()[0].focus(); };
      mn.onkeydown = (e) => { const it = items(), i = it.indexOf(document.activeElement); if (e.key === 'ArrowDown') { e.preventDefault(); it[(i + 1) % it.length].focus(); } else if (e.key === 'ArrowUp') { e.preventDefault(); it[(i - 1 + it.length) % it.length].focus(); } else if (e.key === 'Escape') { shut(); b.focus(); } else if (e.key === 'Tab') shut(); };
      mn.querySelectorAll('[data-a]').forEach(x => { x.onclick = () => { shut(); act(x.dataset.a, m); }; });
    });
  }
  document.addEventListener('click', () => document.querySelectorAll('#mmBody .acct-menu').forEach(x => { x.hidden = true; }));
  const days = () => (A.settings && A.settings.trash_retention_days) || 30;
  async function act(a, m) {
    try {
      if (a === 'rename') { const n = await A.confirm({ title: t('Rename this map'), input: t('Name of the map'), value: m.title, action: t('Rename') }); if (!n || n === m.title) return; await A.maps.rename(m.id, n); A.toast(t('Renamed to {name}', { name: n }), 'ok'); }
      else if (a === 'duplicate') { const r = await A.maps.duplicate(m.id, t('{name} (copy)', { name: m.title }).slice(0, 120)); A.toast(t('Copy made: {name}', { name: r.title }), 'ok'); }
      else if (a === 'download') { const full = await A.maps.get(m.id); download(fileOf([full]), slug(m.title) + '.observatory-map.json'); return; }
      else if (a === 'trash') { await A.maps.trash(m.id); A.toast(t('“{name}” is in the trash. It stays there for {n} days.', { name: m.title, n: days() }), 'ok'); }
      else if (a === 'restore') { await A.maps.restore(m.id); A.toast(t('Restored: {name}', { name: m.title }), 'ok'); }
      else if (a === 'purge') { const ok = await A.confirm({ title: t('Delete “{name}” for good?', { name: m.title }), text: t('This cannot be undone. The map is removed from your account.'), action: t('Delete for good'), danger: true }); if (!ok) return; await A.maps.purge(m.id); A.toast(t('Deleted for good: {name}', { name: m.title }), 'ok'); }
      await load(true);
    } catch (e) { A.toast(A.fault(e).say, 'error', 7000); }
  }
  const slug = (s) => String(s).normalize('NFKD').replace(/[^\w\s-]/g, '').trim().replace(/\s+/g, '-').slice(0, 60).toLowerCase() || 'map';
  const fileOf = (maps) => ({ app: 'PR Data Observatory', kind: 'account maps', format: 1, exported: new Date().toISOString(), maps: maps.map(m => ({ title: m.title, created_at: m.created_at, updated_at: m.updated_at, schema_version: m.schema_version, state: m.state, sources: m.sources })) });
  function download(obj, name) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 1)], { type: 'application/json' })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }

  // ── On this device ───────────────────────────────────────────────────────────────────────────────────────────────────
  /** Maps kept in this browser are listed apart and are never uploaded on their own. The person picks which to copy; the originals stay.
      Each copy has a key made from its name and address, so pressing the button twice, or again after a failure, adds nothing twice. */
  function deviceSection() {
    const sec = document.getElementById('mmDevice'); if (!sec) return; const dev = device();
    sec.innerHTML = `<h2 id="mmDevH">${esc(t('On this device'))}</h2>
      <p class="ws-muted">${esc(t('Maps saved in this browser, on this computer. They are not in your account and are not sent anywhere unless you copy them. A browser keeps them for this site address only: to bring maps from another computer or another address, download them there (Save › Maps on this device › Download my maps) and open the file here.'))}</p>
      ${dev.length ? `<ul class="acct-dev">${dev.map((d, i) => `<li><label><input type="checkbox" data-i="${i}" ${okHash(d.hash) ? 'checked' : 'disabled'}><span><b>${esc(d.name)}</b><i>${esc(okHash(d.hash) ? t('Saved {date}', { date: A.when(d.saved) }) : t('Cannot be copied: this entry is not a map address.'))}</i></span></label></li>`).join('')}</ul>
        <div class="acct-row"><button type="button" class="btn primary" id="mmCopy">${ic('cloud_upload')}${esc(t('Copy the selected maps to my account'))}</button></div>` : `<p class="ws-none">${esc(t('No maps are saved in this browser.'))}</p>`}
      <div class="acct-row"><label class="btn small">${ic('upload_file')}${esc(t('Copy maps from a file'))}<input type="file" id="mmFile" accept="application/json,.json" hidden></label></div><div id="mmReport" role="status" aria-live="polite"></div>`;
    const go = sec.querySelector('#mmCopy'); if (go) go.onclick = () => copyIn([...sec.querySelectorAll('input[type=checkbox]:checked')].map(c => dev[+c.dataset.i]), go);
    sec.querySelector('#mmFile').onchange = async (e) => {
      const f = e.target.files[0]; if (!f) return; e.target.value = '';
      try {
        if (f.size > 2e6) throw new Error('size');
        const o = JSON.parse(await f.text()); let items = [], skipped = [];
        if (o && o.kind === 'saved maps' && o.maps && typeof o.maps === 'object') items = Object.entries(o.maps).map(([name, m]) => ({ name: String(name).slice(0, 120), saved: m && m.saved, hash: m && (m.hash && m.hash[0] !== '#' ? '#' + m.hash : m.hash) }));
        else if (o && o.kind === 'account maps' && Array.isArray(o.maps)) items = o.maps.map(m => ({ name: String(m.title || '').slice(0, 120), saved: m.updated_at, hash: m.state && m.state.hash, state: m.state, sources: m.sources }));
        else if (o && (o.schema === 1 || o.app === 'fprws' || o.layers)) skipped.push(t('This file is from the workspace trial, which keeps a map in another form. The Observatory map cannot open it yet.'));
        else throw new Error('shape');
        if (skipped.length && !items.length) return report([], [], skipped);
        copyIn(items, null);
      } catch (x) { report([], [], [t('That file is not a maps file of the Observatory.')]); }
    };
  }
  async function copyIn(items, btn) {
    if (!items.length || V.busy) return; V.busy = true; if (btn) btn.disabled = true;
    const done = [], had = [], bad = [];
    for (const d of items) {
      if (!d.name || !okHash(d.hash)) { bad.push(t('“{name}”: not a map address, left out.', { name: d.name || '?' })); continue; }
      try {
        const state = Object.assign({ schema: 1, app: 'pr-data-observatory', page: 'map', filters: null, language: A.lang() }, d.state || {}, { hash: d.hash, name: d.name, copied_from: 'device' });
        const r = await A.maps.create({ key: await stableKey(d.name + '|' + d.hash), title: d.name, state, sources: d.sources || [], schema: 1 });
        (r.created ? done : had).push(d.name);
      } catch (e) { const f = A.fault(e); bad.push(t('“{name}”: {why}', { name: d.name, why: f.say })); if (f.kind === 'offline' || f.kind === 'session' || f.kind === 'storage_full' || f.kind === 'too_many_maps') break; }
    }
    V.busy = false; if (btn) btn.disabled = false;
    report(done, had, bad); if (done.length) load(true);
  }
  function report(done, had, bad) {
    const r = document.getElementById('mmReport'); if (!r) return;
    r.innerHTML = `<div class="acct-report">${done.length ? `<p class="is-ok">${ic('check_circle')}${esc(t('Copied to your account: {list}. The originals are still on this device.', { list: done.join(', ') }))}</p>` : ''}${had.length ? `<p>${ic('info')}${esc(t('Already in your account, not copied again: {list}.', { list: had.join(', ') }))}</p>` : ''}${bad.map(b => `<p class="is-bad">${ic('error')}${esc(b)}</p>`).join('')}</div>`;
  }

  async function load(quiet) {
    if (!A.user) return shell();
    if (!quiet) { V.maps = null; V.error = null; shell(); }
    try { const [a, b] = await Promise.all([A.maps.list(false), A.maps.list(true)]); V.maps = a; V.trash = b; V.error = null; }
    catch (e) { V.error = A.fault(e); if (V.error.kind === 'session') { V.maps = null; } }
    if (!document.getElementById('mmBody')) shell(); else body();
  }
  window.MyMaps = { load, state: V };
  A.on('signin', () => load()); A.on('signout', () => { V.maps = V.trash = null; shell(); });
  window.addEventListener('online', () => { if (V.error) load(); });
  A.config().then(() => { if (!A.configured || !A.hasSession()) return shell(); gate('hourglass_empty', t('Loading your maps…'), '', ''); A.connect().then(() => load(), (e) => { V.error = e; shell(); if (A.user) body(); else gate('error', t('Accounts are not available right now'), e.say, `<button type="button" class="btn" onclick="location.reload()">${esc(t('Try again'))}</button>`); }); });
})();
