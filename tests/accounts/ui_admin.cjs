// Administration in a real browser, against a REAL development account service (docs/accounts.md). Run it after journeys.mjs, which names
// the test owner (obs-test-owner@example.org). Same set-up and same rule about the email as ui_journeys.cjs.
//
//   OBS_URL=… OBS_KEY=… OBS_SERVICE_KEY=… CDP_PORT=9334 node tests/accounts/ui_admin.cjs [folder for screenshots]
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
const OWNER = 'obs-test-owner@example.org', person = `obs-test-adm-${run}@example.org`;
function totp(secret, at = Date.now()) {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'; let bits = '';
  for (const c of secret.replace(/=+$/, '').toUpperCase()) bits += A.indexOf(c).toString(2).padStart(5, '0');
  const k = Buffer.from(bits.match(/.{8}/g).map(b => parseInt(b, 2))), msg = Buffer.alloc(8); msg.writeBigUInt64BE(BigInt(Math.floor(at / 30000)));
  const h = crypto.createHmac('sha1', k).update(msg).digest(), o = h[h.length - 1] & 15;
  return String(((h[o] & 127) << 24 | h[o + 1] << 16 | h[o + 2] << 8 | h[o + 3]) % 1e6).padStart(6, '0');
}
async function codeFor(address) {
  const made = await svc.auth.admin.createUser({ email: address, email_confirm: true });
  if (made.error && !/already|registered|exists/i.test(made.error.message)) throw made.error;
  const link = await svc.auth.admin.generateLink({ type: 'magiclink', email: address }); if (link.error) throw link.error;
  return link.data.properties.email_otp;
}
const type = (p, sel, v) => p.eval(`(() => { const i = document.querySelector(${JSON.stringify(sel)}); i.value = ${JSON.stringify(v)}; i.dispatchEvent(new Event('input', { bubbles: true })); return 1; })()`);

async function main() {
  // a person for the owner to manage, with one map
  await codeFor(person);
  const them = createClient(URL_, KEY, { auth: { persistSession: false, autoRefreshToken: false } });
  const v = await them.auth.verifyOtp({ email: person, token: await codeFor(person), type: 'email' }); if (v.error) throw v.error;
  await them.rpc('map_create', { p_client_key: 'admin-ui-' + run, p_title: 'A private map', p_state: { schema: 1, hash: '#c=18.2,-66.4,9&l=', secret_note: 'never shown to administrators' }, p_schema_version: 1 });
  // the owner starts with no authenticator app, as on their first visit
  const o = (await svc.auth.admin.listUsers({ perPage: 200 })).data.users.find(u => u.email === OWNER);
  if (!o) throw new Error('Run journeys.mjs first: it names the test owner.');
  for (const f of ((await svc.auth.admin.mfa.listFactors({ userId: o.id })).data?.factors ?? [])) await svc.auth.admin.mfa.deleteFactor({ id: f.id, userId: o.id });

  let p = await openPage(BASE + '/404.html', { width: 1280, height: 900 });
  await p.eval(`(localStorage.clear(), sessionStorage.clear(), 1)`); await p.close();
  p = await openPage(BASE + '/admin.html?lang=en', { width: 1280, height: 900, noCache: true });
  await p.send('Fetch.enable', { patterns: [{ urlPattern: '*/auth/v1/otp*' }] });
  p.on('Fetch.requestPaused', (e) => p.send('Fetch.fulfillRequest', { requestId: e.requestId, responseCode: 200, responseHeaders: [{ name: 'content-type', value: 'application/json' }, { name: 'access-control-allow-origin', value: '*' }, { name: 'access-control-allow-headers', value: '*' }], body: Buffer.from(e.request.method === 'OPTIONS' ? '' : '{}').toString('base64') }).catch(() => {}));
  await p.waitFor(`document.getElementById('adIn')`, 20000);
  await p.eval(`document.getElementById('adIn').click()`); await p.waitFor(`document.querySelector('#acctEmail')`, 10000);
  await p.eval(`(() => { const i = document.getElementById('acctEmail'); i.value = ${JSON.stringify(OWNER)}; i.form.requestSubmit(); })()`);
  await p.waitFor(`document.querySelector('#acctCode')`, 10000);
  const code = await codeFor(OWNER);
  await p.eval(`(() => { const i = document.getElementById('acctCode'); i.value = ${JSON.stringify(code)}; i.dispatchEvent(new Event('input', { bubbles: true })); if (document.getElementById('acctCode')) i.form.requestSubmit(); })()`);

  // ── the second step is asked before anything is shown ──
  const setup = await p.waitFor(`document.querySelector('dialog[open] .acct-qr code') && document.querySelector('#mfaNew')`, 25000);
  ok('an owner without an authenticator app is asked to set one up, and sees no data before that', setup && await p.eval(`!document.querySelector('.acct-side, .acct-stats, .acct-tbl')`), await p.eval(`document.body.textContent.slice(0, 300)`));
  await shot(p, '20-admin-set-up-authenticator');
  const secret = await p.eval(`document.querySelector('dialog[open] .acct-qr code').textContent.trim()`);
  await type(p, '#mfaNew', '000000'); await p.eval(`document.querySelector('dialog[open] form').requestSubmit()`);
  ok('a wrong authenticator code is refused, in plain words', await p.waitFor(`/not right/.test((document.querySelector('dialog[open] .acct-msg.is-error') || {}).textContent || '')`, 10000));
  await type(p, '#mfaNew', totp(secret)); await p.eval(`document.querySelector('dialog[open] form').requestSubmit()`);
  const inside = await p.waitFor(`document.querySelector('.acct-side') && document.querySelector('#adBody') && !/Loading/.test(document.getElementById('adBody').textContent)`, 25000);
  ok('with the right code, Administration opens on the overview', inside, await p.eval(`document.body.textContent.slice(0, 400)`));
  await sleep(2500);
  ok('after the set-up, no dialog is left open', await p.eval(`!document.querySelector('dialog[open]')`), await p.eval(`(document.querySelector('dialog[open]') || {}).textContent`));
  ok('the avatar menu now has Administration', await p.eval(`[...document.querySelectorAll('.acct-menu [role=menuitem]')].some(a => /admin\\.html/.test(a.getAttribute('href') || ''))`));
  await sleep(600); await shot(p, '21-admin-overview-dark');
  const counts = await p.eval(`document.getElementById('adBody').textContent`);
  const real = (await svc.from('profiles').select('id', { count: 'exact', head: true })).count;
  ok('overview: the number of accounts is the real one', counts.includes(real + 'Accounts'), { real, text: counts.slice(0, 300) });

  const open = async (v) => { await p.eval(`document.querySelector('.acct-side [data-v=${v}]').click()`); await p.waitFor(`!/^\\s*Loading/.test(document.getElementById('adBody').textContent) && document.getElementById('adBody').children.length > 0`, 20000); await sleep(500); };
  await open('users');
  ok('users: the list has the person and the owner, with roles', await p.eval(`document.getElementById('adBody').textContent.includes(${JSON.stringify(person)}) && document.getElementById('adBody').textContent.includes(${JSON.stringify(OWNER)})`), await p.eval(`document.getElementById('adBody').textContent.slice(0, 400)`));
  await shot(p, '22-admin-users-dark');
  await open('maps');
  const mapsText = await p.eval(`document.getElementById('adBody').textContent`);
  ok("maps & storage: the person's map is listed by name and owner, and its content is not on the page", mapsText.includes('A private map') && mapsText.includes(person) && !(await p.eval(`document.documentElement.innerHTML.includes('never shown to administrators')`)), mapsText.slice(0, 300));
  await shot(p, '23-admin-maps-dark');
  await open('log');
  ok('activity log: shows recorded actions', await p.eval(`document.querySelectorAll('#adBody tbody tr').length > 0`), await p.eval(`document.getElementById('adBody').textContent.slice(0, 300)`));
  await shot(p, '24-admin-log-dark');
  await open('settings');
  ok('settings: shows the registration and storage settings, and no password or key field', await p.eval(`/New accounts/.test(document.getElementById('adBody').textContent) && /Storage for each account/.test(document.getElementById('adBody').textContent) && !document.querySelector('#adBody input[type=password]')`), await p.eval(`document.getElementById('adBody').textContent.slice(0, 400)`));
  await shot(p, '25-admin-settings-dark');
  await p.eval(`I18N.setTheme('light')`); await open('overview'); await shot(p, '26-admin-overview-light'); await p.eval(`I18N.setTheme('dark')`);
  await p.eval(`I18N.set('es')`); await sleep(1200);
  await p.waitFor(`document.querySelector('.acct-side')`, 20000); await sleep(1500);
  ok('Spanish: Administration has no text left without Spanish', (await p.eval(`Account.missed.length`)) === 0, await p.eval('Account.missed'));
  await shot(p, '27-admin-overview-es');
  ok('Administration had no script error', errors(p).length === 0, errors(p).slice(0, 3));
  await p.close();
}
main().catch((e) => { console.error(e); results.push({ name: 'the run stopped: ' + (e.message || e), ok: false }); }).finally(async () => {
  try { const all = await svc.auth.admin.listUsers({ perPage: 200 }); for (const u of all.data.users) if (u.email === person) await svc.auth.admin.deleteUser(u.id); } catch (e) { console.error('clean-up:', e.message); }
  const bad = results.filter(r => !r.ok);
  console.log(`\n${results.length - bad.length} of ${results.length} checks passed`);
  process.exit(bad.length ? 1 : 0);
});
