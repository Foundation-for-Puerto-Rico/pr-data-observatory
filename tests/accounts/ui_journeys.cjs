// The signed-in screens in a real browser, against a REAL development account service (docs/accounts.md). Never the public one:
// it makes and deletes test accounts (obs-test-…@example.org).
//
//   site/js/account_config.local.js points the local preview at the development project (docs/accounts.md, step 3 or 4)
//   python -m http.server 8152 --bind 127.0.0.1 --directory site
//   chrome --headless=new --remote-debugging-port=9334 --user-data-dir=<a scratch folder> about:blank
//   OBS_URL=… OBS_KEY=… OBS_SERVICE_KEY=… CDP_PORT=9334 node tests/accounts/ui_journeys.cjs [folder for screenshots]
//
// The person in the browser does everything through the page. One step is replaced: the email. Test addresses receive no mail, so the
// request that would send the code is answered locally, and the code is asked from the sign-in service with the developer's key, the
// way a developer reads it in the dashboard. The code is then typed into the page and checked by the real service.
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { createClient } = require('@supabase/supabase-js');
const { openPage } = require('../browser/cdp.js');
const { OBS_URL: URL_, OBS_KEY: KEY, OBS_SERVICE_KEY: SERVICE } = process.env;
if (!URL_ || !KEY || !SERVICE) { console.error('Set OBS_URL, OBS_KEY and OBS_SERVICE_KEY.'); process.exit(2); }
const BASE = process.env.SITE || 'http://127.0.0.1:8152', shots = process.argv[2] || null, run = crypto.randomBytes(3).toString('hex');
const svc = createClient(URL_, SERVICE, { auth: { persistSession: false, autoRefreshToken: false } });
const results = [];
const ok = (name, cond, extra) => { results.push({ name, ok: !!cond }); console.log((cond ? 'ok   ' : 'FAIL ') + name + (!cond && extra !== undefined ? '  -> ' + JSON.stringify(extra) : '')); return !!cond; };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const errors = (p) => p.logs.filter(l => l.type === 'EXCEPTION' || (l.type === 'error' && !/favicon|Failed to load resource/.test(l.text)));
async function shot(p, name) { if (!shots) return; fs.mkdirSync(shots, { recursive: true }); const r = await p.send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(path.join(shots, name + '.png'), Buffer.from(r.data, 'base64')); }
const email = `obs-test-ui-${run}@example.org`;

async function codeFor(address) {
  const made = await svc.auth.admin.createUser({ email: address, email_confirm: true });
  if (made.error && !/already|registered|exists/i.test(made.error.message)) throw made.error;
  const link = await svc.auth.admin.generateLink({ type: 'magiclink', email: address });
  if (link.error) throw link.error;
  return link.data.properties.email_otp;
}
/** Answers the one request that would send an email, so no mail is attempted to a test address. Everything else goes to the real service. */
async function noMail(p) {
  await p.send('Fetch.enable', { patterns: [{ urlPattern: '*/auth/v1/otp*' }] });
  p.on('Fetch.requestPaused', (e) => p.send('Fetch.fulfillRequest', { requestId: e.requestId, responseCode: 200, responseHeaders: [{ name: 'content-type', value: 'application/json' }, { name: 'access-control-allow-origin', value: '*' }, { name: 'access-control-allow-headers', value: '*' }], body: Buffer.from(e.request.method === 'OPTIONS' ? '' : '{}').toString('base64') }).catch(() => {}));
}
/** Types the address and the code into the sign-in dialog that is open. */
async function typeSignIn(p) {
  await p.waitFor(`document.querySelector('#acctEmail')`, 10000);
  await p.eval(`(() => { const i = document.getElementById('acctEmail'); i.value = ${JSON.stringify(email)}; i.form.requestSubmit(); })()`);
  await p.waitFor(`document.querySelector('#acctCode')`, 10000);
  const code = await codeFor(email);
  await p.eval(`(() => { const i = document.getElementById('acctCode'); i.value = ${JSON.stringify(code)}; i.dispatchEvent(new Event('input', { bubbles: true })); if (document.getElementById('acctCode')) i.form.requestSubmit(); })()`);
}
/** A real change to the map, as a person makes it: one notch of the mouse wheel over the map. */
async function zoom(p) {
  const r = await p.eval(`(() => { const b = document.getElementById('map').getBoundingClientRect(); return { x: Math.round(b.left + b.width / 2), y: Math.round(b.top + b.height / 2) }; })()`);
  await p.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: r.x, y: r.y, deltaX: 0, deltaY: -240 });
}
const mapRow = async (id) => (await svc.from('maps').select('id,title,revision,state,deleted_at,owner_id').eq('id', id).maybeSingle()).data;

async function main() {
  // ── 1. a visitor builds a map, chooses "Save to my account", signs in over the map ──
  let p = await openPage(BASE + '/404.html', { width: 1280, height: 860 });
  await p.eval(`(localStorage.clear(), sessionStorage.clear(), 1)`); await p.close();   // a browser nobody has used
  p = await openPage(BASE + '/index.html?lang=en', { width: 1280, height: 860, noCache: true });
  await noMail(p);
  await p.waitFor(`document.querySelector('.acct-signin') && window.AccountMaps && window.Workspace`, 30000); await sleep(3000);
  await zoom(p); await sleep(1500);
  const hash0 = await p.eval('location.hash');
  await p.eval(`document.getElementById('wsSave').click()`); await p.waitFor(`document.querySelector('dialog[open] [data-a=account]')`, 5000);
  await p.eval(`document.querySelector('dialog[open] [data-a=account]').click()`);
  await typeSignIn(p);
  const signed = await p.waitFor(`document.querySelector('header.topbar .acct-avatar')`, 20000);
  ok('sign in from Save: the avatar replaces the Sign in button', signed, await p.eval(`(document.querySelector('dialog[open]') || document.body).textContent.slice(0, 300)`));
  // the save continues by itself, or asks for a name first
  await sleep(800);
  if (await p.eval(`!!document.querySelector('dialog[open] input[type=text], dialog[open] #acctSaveName')`)) await p.eval(`(() => { const d = document.querySelector('dialog[open]'); const i = d.querySelector('input[type=text], #acctSaveName'); if (i && !i.value) i.value = 'My first map'; (d.querySelector('form') || {}).requestSubmit && d.querySelector('form').requestSubmit(); })()`);
  const saved = await p.waitFor(`/[?&]map=[0-9a-f-]{36}/.test(location.search) && (document.getElementById('acctSave') || {}).dataset && document.getElementById('acctSave').dataset.status === 'saved'`, 25000);
  ok('sign in from Save: the map is saved to the account without leaving the page', saved, await p.eval(`JSON.stringify({ search: location.search, chip: (document.getElementById('acctSave') || {}).textContent, dialog: (document.querySelector('dialog[open]') || {}).textContent, st: window.AccountMaps && AccountMaps.state })`));
  ok('sign in from Save: the map on screen is the one the visitor built', (await p.eval('location.hash')) === hash0, { before: hash0, after: await p.eval('location.hash') });
  const id = (await p.eval(`new URLSearchParams(location.search).get('map')`)) || '';
  const row1 = await mapRow(id);
  ok('the service holds the map: its state is the address that was on screen', !!row1 && row1.state && row1.state.hash === hash0, row1 && row1.state);
  ok('the status says Saved only after the service confirmed', (await p.eval(`document.getElementById('acctSave').textContent`)).trim().startsWith('Saved') && !!row1);
  await shot(p, '10-map-saved-to-account-dark');

  // ── 2. autosave ──
  await zoom(p);
  const went = await p.waitFor(`['dirty', 'saving'].includes(document.getElementById('acctSave').dataset.status)`, 6000);
  const back = await p.waitFor(`document.getElementById('acctSave').dataset.status === 'saved' && AccountMaps.state.revision > ${row1 ? row1.revision : 0}`, 20000);
  const row2 = await mapRow(id), hash2 = await p.eval('location.hash');
  ok('autosave: a change is saved by itself and the status goes back to Saved', went && back && row2.revision > row1.revision && row2.state.hash === hash2, { went, back, rev: [row1 && row1.revision, row2 && row2.revision], chip: await p.eval(`document.getElementById('acctSave').dataset.status`) });

  // ── 3. a change made elsewhere: the conflict is noticed, nothing is overwritten ──
  const other = createClient(URL_, KEY, { auth: { persistSession: false, autoRefreshToken: false } });
  await other.auth.verifyOtp({ email, token: await codeFor(email), type: 'email' });
  const elsewhere = await other.rpc('map_save', { p_id: id, p_expected_revision: row2.revision, p_state: { ...row2.state, hash: '#c=18.0,-66.6,11&l=', note: 'other device' }, p_schema_version: 1 });
  await zoom(p);
  const conflict = await p.waitFor(`document.getElementById('acctSave').dataset.status === 'conflict'`, 25000);
  const row3 = await mapRow(id);
  ok('conflict: an edit on top of a newer copy is noticed and the newer copy is kept', !elsewhere.error && conflict && row3.state.note === 'other device', { elsewhere: elsewhere.error && elsewhere.error.message, chip: await p.eval(`document.getElementById('acctSave').dataset.status`), note: row3.state.note });
  await shot(p, '11-map-conflict-dark');
  const dlg = await p.waitFor(`document.querySelector('#acctConflict[open]')`, 5000);
  ok('conflict: the person is offered to keep their version as a separate map or open the newer one', dlg && await p.eval(`document.querySelectorAll('dialog[open] button').length >= 2`), await p.eval(`(document.querySelector('dialog[open]') || {}).textContent`));
  await shot(p, '12-map-conflict-choice-dark');
  await p.eval(`document.querySelector('#acctConflict [data-a=copy]').click()`);
  const forked = await p.waitFor(`document.getElementById('acctSave').dataset.status === 'saved' && new URLSearchParams(location.search).get('map') !== ${JSON.stringify(id)}`, 25000);
  const mine = await svc.from('maps').select('id,title').eq('owner_id', row1.owner_id);
  ok('conflict: "keep mine" makes a second map and loses neither', forked && (mine.data || []).length === 2, { forked, maps: mine.data, search: await p.eval('location.search') });
  ok('the map page had no script error through all of this', errors(p).length === 0, errors(p).slice(0, 3));
  await p.close();

  // ── 4. My maps ──
  p = await openPage(BASE + '/my-maps.html?lang=en', { width: 1280, height: 860, noCache: true });
  const lib = await p.waitFor(`document.querySelectorAll('.acct-card[data-id]').length === 2`, 25000);
  ok('My maps: both maps are listed, each marked Private', lib && await p.eval(`[...document.querySelectorAll('.acct-card[data-id]')].every(c => /Private/.test(c.textContent))`), await p.eval(`document.querySelector('main, body').textContent.slice(0, 400)`));
  ok('My maps: the cards have thumbnails made from the map', await p.eval(`[...document.querySelectorAll('.acct-card[data-id] .acct-thumb img')].length >= 1`), await p.eval(`document.querySelector('.acct-card .acct-thumb').innerHTML.slice(0, 200)`));
  await shot(p, '13-my-maps-dark');
  await p.eval(`I18N.setTheme('light')`); await sleep(400); await shot(p, '14-my-maps-light'); await p.eval(`I18N.setTheme('dark')`);
  // rename, through the card's menu
  await p.eval(`document.querySelector('.acct-card[data-id="${id}"] .acct-more, .acct-card[data-id="${id}"] button[aria-haspopup]').click()`); await sleep(200);
  await p.eval(`document.querySelector('.acct-card[data-id="${id}"] [data-a=rename]').click()`); await p.waitFor(`document.querySelector('dialog[open] input')`, 5000);
  await p.eval(`(() => { const d = document.querySelector('dialog[open]'), i = d.querySelector('input'); i.value = 'Renamed in the library'; i.dispatchEvent(new Event('input', { bubbles: true })); d.querySelector('form').requestSubmit(); })()`);
  const renamed = await p.waitFor(`/Renamed in the library/.test((document.querySelector('.acct-card[data-id="${id}"]') || {}).textContent || '')`, 15000);
  ok('My maps: rename', renamed && (await mapRow(id)).title === 'Renamed in the library', (await mapRow(id)).title);
  // move to trash, then restore
  await p.eval(`document.querySelector('.acct-card[data-id="${id}"] .acct-more, .acct-card[data-id="${id}"] button[aria-haspopup]').click()`); await sleep(200);
  await p.eval(`document.querySelector('.acct-card[data-id="${id}"] [data-a=trash]').click()`); await sleep(600);
  if (await p.eval(`!!document.querySelector('dialog[open]')`)) await p.eval(`(() => { const d = document.querySelector('dialog[open]'); (d.querySelector('.acct-primary, .is-danger, button[type=submit]') || {}).click && d.querySelector('.acct-primary, .is-danger, button[type=submit]').click(); })()`);
  const trashed = await p.waitFor(`!document.querySelector('.acct-card[data-id="${id}"]')`, 15000);
  ok('My maps: move to trash takes the map out of the list and keeps it in the trash', trashed && !!(await mapRow(id)).deleted_at, (await mapRow(id)));
  await shot(p, '15-my-maps-after-trash');
  ok('My maps had no script error', errors(p).length === 0, errors(p).slice(0, 3));
  await p.close();

  // ── 5. another device: nothing but the sign-in carries over ──
  p = await openPage(BASE + '/my-maps.html?lang=es', { width: 390, height: 780, mobile: true, noCache: true });
  await p.eval(`(localStorage.clear(), sessionStorage.clear(), 1)`); await p.close();
  p = await openPage(BASE + '/my-maps.html?lang=es', { width: 390, height: 780, mobile: true, noCache: true });
  await noMail(p);
  await p.waitFor(`document.querySelector('.acct-gate button')`, 20000);
  ok('another device: signed out, My maps shows nothing private', await p.eval(`!document.querySelector('.acct-card[data-id]')`));
  await p.eval(`document.querySelector('.acct-gate button').click()`);
  await typeSignIn(p);
  const lib2 = await p.waitFor(`document.querySelectorAll('.acct-card[data-id]').length === 1`, 25000);
  ok('another device: after signing in, the maps are there (phone width, Spanish)', lib2 && await p.eval(`document.documentElement.scrollWidth <= innerWidth + 1`), await p.eval(`document.body.textContent.slice(0, 300)`));
  ok('Spanish: no account text was left without Spanish', (await p.eval(`Account.missed.length`)) === 0, await p.eval('Account.missed'));
  await shot(p, '16-my-maps-phone-es');
  const openUrl = await p.eval(`document.querySelector('.acct-card[data-id] a[href*="map="]').href`);
  await p.close();
  p = await openPage(openUrl, { width: 1280, height: 860, noCache: true });
  const restored = await p.waitFor(`window.AccountMaps && AccountMaps.state.status === 'saved' && location.hash.length > 3`, 30000);
  const want = (await svc.from('maps').select('state').eq('id', new URL(openUrl).searchParams.get('map')).single()).data.state.hash;
  ok('another device: opening the map restores it as it was saved', restored && (await p.eval('location.hash')) === want, { want, got: await p.eval('location.hash') });
  await p.close();

  // ── 6. Account & settings, and Administration for an ordinary user ──
  p = await openPage(BASE + '/account.html?lang=en', { width: 1280, height: 860, noCache: true });
  const acc = await p.waitFor(`document.querySelector('.acct-panel')`, 25000);
  ok('Account & settings: shows the profile of the signed-in person', acc && await p.eval(`document.body.textContent.includes(${JSON.stringify(email)})`), await p.eval(`document.body.textContent.slice(0, 300)`));
  await shot(p, '17-account-dark');
  ok('Account & settings had no script error', errors(p).length === 0, errors(p).slice(0, 3));
  await p.close();
  p = await openPage(BASE + '/admin.html?lang=en', { width: 1280, height: 860, noCache: true });
  await p.waitFor(`document.querySelector('.acct-gate h2')`, 25000);
  ok('Administration: an ordinary user is told they have no access, and sees no data', await p.eval(`!document.querySelector('.acct-tbl, .acct-stats, .acct-side') && !!document.querySelector('.acct-gate')`), await p.eval(`document.body.textContent.slice(0, 200)`));
  ok('the avatar menu has no Administration entry for an ordinary user', await p.eval(`(() => { const b = document.querySelector('.acct-avatar'); b.click(); return ![...document.querySelectorAll('.acct-menu [role=menuitem]')].some(a => /admin/i.test(a.getAttribute('href') || '')); })()`));
  await shot(p, '18-admin-denied-dark');

  // ── 7. sign out ──
  await p.eval(`(() => { const b = [...document.querySelectorAll('.acct-menu [role=menuitem]')].find(x => /Sign out/.test(x.textContent)); b.click(); })()`);
  const out = await p.waitFor(`document.querySelector('.acct-signin') && !document.querySelector('.acct-avatar')`, 15000);
  ok('sign out: the Sign in button is back and nothing of the account stays in the browser', out && await p.eval(`Object.keys(localStorage).filter(k => k.startsWith('obs.acct.') || k === 'obs.auth').length === 0`), await p.eval(`Object.keys(localStorage)`));
  await p.close();
}

main().catch((e) => { console.error(e); results.push({ name: 'the run stopped: ' + (e.message || e), ok: false }); }).finally(async () => {
  try { const all = await svc.auth.admin.listUsers({ perPage: 200 }); for (const u of all.data.users) if (u.email === email) await svc.auth.admin.deleteUser(u.id); } catch (e) { console.error('clean-up:', e.message); }
  const bad = results.filter(r => !r.ok);
  console.log(`\n${results.length - bad.length} of ${results.length} checks passed`);
  process.exit(bad.length ? 1 : 0);
});
