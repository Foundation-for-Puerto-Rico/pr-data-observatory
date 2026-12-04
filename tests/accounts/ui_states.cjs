// Browser check of the account screens that need no account service (docs/accounts.md): the site with accounts not set up, and the site with
// an account service named but out of reach. It proves the promise that matters most to visitors: nothing about accounts gets in the way.
// The signed-in journeys need the real local service and are in tests/accounts/journeys.js.
//
//   python -m http.server 8152 --bind 127.0.0.1 --directory site
//   chrome --headless=new --remote-debugging-port=9334 --user-data-dir=<a scratch folder> about:blank
//   CDP_PORT=9334 node tests/accounts/ui_states.cjs [folder for screenshots]
const fs = require('fs');
const path = require('path');
const { openPage } = require('../browser/cdp.js');
const BASE = process.env.SITE || 'http://127.0.0.1:8152', shots = process.argv[2] || null;
const local = path.join(__dirname, '..', '..', 'site', 'js', 'account_config.local.js');
const results = [];
const ok = (name, cond, extra) => { results.push({ name, ok: !!cond }); console.log((cond ? 'ok   ' : 'FAIL ') + name + (extra && !cond ? '  -> ' + JSON.stringify(extra) : '')); };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const errors = (p) => p.logs.filter(l => l.type === 'EXCEPTION' || (l.type === 'error' && !/favicon|ERR_CONNECTION_REFUSED|Failed to load resource/.test(l.text)));
async function shot(p, name) { if (!shots) return; fs.mkdirSync(shots, { recursive: true }); const r = await p.send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(path.join(shots, name + '.png'), Buffer.from(r.data, 'base64')); }
const theme = (p, t) => p.eval(`I18N.setTheme(${JSON.stringify(t)})`);

async function notSetUp() {
  if (fs.existsSync(local)) fs.unlinkSync(local);
  let p = await openPage(BASE + '/index.html?lang=en', { width: 1280, height: 860, noCache: true });
  await p.waitFor(`window.Account && document.querySelector('.acct-slot')`, 20000);
  await sleep(1500);
  ok('not set up: the map has no Sign in button', await p.eval(`document.querySelector('.acct-slot').hidden && !document.querySelector('.acct-signin')`));
  ok('not set up: the sign-in library is not downloaded', await p.eval(`!window.supabase && !performance.getEntriesByType('resource').some(r => /vendor\\/supabase/.test(r.name))`));
  ok('not set up: Save still opens the device dialog', await p.eval(`(document.getElementById('wsSave').click(), document.getElementById('wsMaps').open)`));
  ok('not set up: no script error on the map', errors(p).length === 0, errors(p));
  await p.close();
  for (const [file, text] of [['my-maps.html', 'Accounts are not set up here'], ['account.html', 'Accounts are not set up here'], ['admin.html', 'Accounts are not set up here']]) {
    p = await openPage(BASE + '/' + file + '?lang=en', { width: 1280, height: 860, noCache: true });
    await p.waitFor(`document.querySelector('.acct-gate h2')`, 15000);
    ok(`not set up: ${file} says so`, (await p.eval(`document.querySelector('.acct-gate h2').textContent`)) === text);
    ok(`not set up: ${file} has no script error`, errors(p).length === 0, errors(p));
    await p.close();
  }
}

async function outOfReach() {
  // an account service is named, and nothing answers at its address: what a visitor sees when the provider is down
  fs.writeFileSync(local, "window.OBS_ACCOUNT = Object.assign(window.OBS_ACCOUNT || {}, { url: 'http://127.0.0.1:54399', key: 'sb_publishable_test_only' });\n");
  let p = await openPage(BASE + '/index.html?lang=en', { width: 1280, height: 860, noCache: true });
  await p.waitFor(`document.querySelector('.acct-signin')`, 20000);
  await p.waitFor(`window.AccountMaps && window.ECON`, 30000); await sleep(2500);
  const hash0 = await p.eval('location.hash');
  ok('service down: the Sign in button is in the top bar', await p.eval(`!!document.querySelector('header.topbar .acct-signin') && document.querySelector('.acct-signin').getBoundingClientRect().width > 30`));
  ok('service down: the map and its dataset loaded as usual', await p.eval(`!!document.querySelector('#map canvas, #map .leaflet-pane') && /c=/.test(location.hash)`));
  ok('service down: nothing was requested from the account service before a click', await p.eval(`!performance.getEntriesByType('resource').some(r => /54399/.test(r.name))`));
  await shot(p, '01-map-signed-out-dark');
  await p.eval(`document.getElementById('wsSave').click()`); await p.waitFor(`document.querySelector('dialog.acct-confirm[open]')`, 5000);
  ok('Save, signed out: offers the account and this device', await p.eval(`[...document.querySelectorAll('dialog[open] .acct-choice b')].map(b => b.textContent).join('|')`) === 'Save to my account|Save on this device');
  await shot(p, '02-save-choice-dark');
  await p.eval(`document.querySelector('dialog[open] [data-a=account]').click()`); await p.waitFor(`document.querySelector('#acctEmail')`, 8000);
  ok('sign-in: the email step has a labeled email field', await p.eval(`(() => { const i = document.getElementById('acctEmail'); return i.type === 'email' && i.autocomplete === 'email' && !!document.querySelector('label[for=acctEmail]') && document.activeElement === i; })()`));
  await shot(p, '03-sign-in-email-dark');
  await p.eval(`(() => { const i = document.getElementById('acctEmail'); i.value = 'not-an-email'; i.form.requestSubmit(); })()`); await sleep(300);
  ok('sign-in: a wrong address is explained, not sent', (await p.eval(`document.querySelector('dialog[open] .acct-msg').textContent`)) === 'Write a full email address, like name@example.org.');
  await p.eval(`(() => { const i = document.getElementById('acctEmail'); i.value = 'ana@example.org'; i.form.requestSubmit(); })()`);
  await p.waitFor(`/could not be reached|not available/.test((document.querySelector('dialog[open] .acct-msg.is-error') || {}).textContent || '')`, 15000);
  ok('sign-in: with the service down it says so and never claims a code was sent', await p.eval(`!!document.getElementById('acctEmail') && !document.getElementById('acctCode')`), await p.eval(`document.querySelector('dialog[open]').textContent.slice(0, 300)`));
  await shot(p, '04-sign-in-service-down-dark');
  await p.eval(`document.querySelector('dialog[open] .acct-x').click()`); await sleep(400);
  ok('cancelled sign-in: the map is unchanged and not marked as saved', (await p.eval('location.hash')) === hash0 && await p.eval(`!document.querySelector('dialog[open]') && document.getElementById('acctSave').hidden && !/[?&]map=/.test(location.search)`));
  ok('service down: no script error on the map', errors(p).length === 0, errors(p));
  // the code step, drawn without a service by stopping the one request it makes
  await p.send('Fetch.enable', { patterns: [{ urlPattern: '*127.0.0.1:54399/auth/v1/otp*' }] });
  p.on('Fetch.requestPaused', (e) => p.send('Fetch.fulfillRequest', { requestId: e.requestId, responseCode: 200, responseHeaders: [{ name: 'content-type', value: 'application/json' }, { name: 'access-control-allow-origin', value: '*' }, { name: 'access-control-allow-headers', value: '*' }], body: Buffer.from(e.request.method === 'OPTIONS' ? '' : '{}').toString('base64') }).catch(() => {}));
  await p.eval(`(Account.signIn().catch(() => {}), 1)`); await p.waitFor(`document.querySelector('#acctEmail')`, 8000);
  await p.eval(`(() => { const i = document.getElementById('acctEmail'); i.value = 'ana@example.org'; i.form.requestSubmit(); })()`);
  const code = await p.waitFor(`document.querySelector('#acctCode')`, 10000);
  ok('sign-in: the code step appears after the provider accepted the request', code);
  if (code) {
    ok('code step: shows the address, lets it be changed, and has a resend countdown', await p.eval(`/ana@example.org/.test(document.querySelector('dialog[open] .acct-lead').textContent) && !!document.getElementById('acctEdit') && document.getElementById('acctResend').disabled && /\\d+ s/.test(document.getElementById('acctResend').textContent)`));
    ok('code step: one field, numeric keyboard, one-time-code autofill', await p.eval(`(() => { const i = document.getElementById('acctCode'); return i.inputMode === 'numeric' && i.autocomplete === 'one-time-code' && document.querySelectorAll('dialog[open] input').length === 1; })()`));
    await p.send('Fetch.disable');
    await p.eval(`(() => { const i = document.getElementById('acctCode'); i.value = 'Code: 123 4'; i.dispatchEvent(new Event('input', { bubbles: true })); })()`);
    ok('code step: a pasted text keeps its digits only', (await p.eval(`document.getElementById('acctCode').value`)) === '1234');
    await shot(p, '05-sign-in-code-dark');
    await theme(p, 'light'); await sleep(300); await shot(p, '06-sign-in-code-light'); await theme(p, 'dark');
    await p.eval(`document.getElementById('acctEdit').click()`); await sleep(200);
    ok('code step: "Change the address" goes back with the address kept', (await p.eval(`(document.getElementById('acctEmail') || {}).value`)) === 'ana@example.org');
  }
  await p.close();

  // Spanish, and a phone
  p = await openPage(BASE + '/index.html?lang=es', { width: 390, height: 780, mobile: true, noCache: true });
  await p.waitFor(`document.querySelector('.acct-signin') && window.AccountMaps`, 30000); await sleep(2000);
  ok('phone: the Sign in button fits in the top bar', await p.eval(`(() => { const r = document.querySelector('.acct-signin').getBoundingClientRect(); return r.right <= innerWidth + 1 && r.width >= 30 && document.documentElement.scrollWidth <= innerWidth + 1; })()`), await p.eval(`JSON.stringify(document.querySelector('.acct-signin').getBoundingClientRect())`));
  await p.eval(`(Account.signIn().catch(() => {}), 1)`); await p.waitFor(`document.querySelector('#acctEmail')`, 8000);
  ok('Spanish: the sign-in dialog is in Spanish', (await p.eval(`document.querySelector('dialog[open] h2').textContent`)) === 'Iniciar sesión o crear una cuenta');
  ok('Spanish: no text of the dialog is left without Spanish', (await p.eval(`Account.missed.length`)) === 0, await p.eval('Account.missed'));
  ok('phone: the dialog fits the screen', await p.eval(`(() => { const r = document.querySelector('dialog[open]').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && document.querySelector('.acct-primary').getBoundingClientRect().height >= 44; })()`));
  await shot(p, '07-sign-in-phone-es');
  await p.close();

  for (const [file, h2, es] of [['my-maps.html', 'Sign in to see your maps', 'Inicie sesión para ver sus mapas'], ['account.html', 'Sign in to see your account', 'Inicie sesión para ver su cuenta'], ['admin.html', 'Sign in to open Administration', 'Inicie sesión para abrir Administración']]) {
    p = await openPage(BASE + '/' + file + '?lang=en', { width: 1280, height: 860, noCache: true });
    await p.waitFor(`document.querySelector('.acct-gate h2') && document.querySelector('.acct-gate button')`, 15000);
    ok(`signed out: ${file} asks to sign in and shows nothing private`, (await p.eval(`document.querySelector('.acct-gate h2').textContent`)) === h2 && await p.eval(`!document.querySelector('.acct-card, .acct-tbl, .acct-panel, .acct-side')`));
    ok(`signed out: ${file} has no script error`, errors(p).length === 0, errors(p));
    await shot(p, '08-' + file.replace('.html', '') + '-signed-out-dark');
    await p.close();
    p = await openPage(BASE + '/' + file + '?lang=es', { width: 390, height: 780, mobile: true, noCache: true });
    await p.waitFor(`document.querySelector('.acct-gate h2') && document.querySelector('.acct-gate button')`, 15000);
    ok(`Spanish, phone: ${file}`, (await p.eval(`document.querySelector('.acct-gate h2').textContent`)) === es && await p.eval(`document.documentElement.scrollWidth <= innerWidth + 1`));
    await p.close();
  }
  // a private map's address, opened by someone who is not signed in: no content, a way to sign in
  p = await openPage(BASE + '/index.html?lang=en&map=11111111-2222-4333-8444-555555555555', { width: 1280, height: 860, noCache: true });
  await p.waitFor(`document.querySelector('#acctEmail, #acctNote, dialog[open] .acct-lead')`, 30000);
  ok("a private map's address, signed out: asks to sign in", /private map/.test(await p.eval(`(document.querySelector('dialog[open]') || document.getElementById('acctNote')).textContent`)));
  await p.eval(`(() => { const x = document.querySelector('dialog[open] .acct-x'); if (x) x.click(); })()`); await p.waitFor(`document.getElementById('acctNote')`, 5000);
  ok("a private map's address, sign-in cancelled: a note stays, the map page still works", await p.eval(`/private map/.test(document.getElementById('acctNote').textContent) && !!document.getElementById('wsBar')`));
  await shot(p, '09-private-map-signed-out');
  await p.close();
}

(async () => {
  try { await notSetUp(); await outOfReach(); }
  finally { if (fs.existsSync(local)) fs.unlinkSync(local); }
  const bad = results.filter(r => !r.ok);
  console.log(`\n${results.length - bad.length} of ${results.length} checks passed`);
  process.exit(bad.length ? 1 : 0);
})().catch((e) => { try { if (fs.existsSync(local)) fs.unlinkSync(local); } catch (x) { /* nothing to remove */ } console.error(e); process.exit(2); });
