// Scrolling in Administration, in a real browser against a REAL development account service (docs/accounts.md). The fault it guards against: the account pages
// load twin.css, which locks the page for the map (body { overflow: hidden }), and nothing unlocked it, so the rows of the Activity log below the first screen
// could not be reached. Run it after journeys.mjs (it names the test owner and fills the log). Same set-up as ui_admin.cjs.
//
//   OBS_URL=… OBS_KEY=… OBS_SERVICE_KEY=… CDP_PORT=9334 node tests/accounts/ui_admin_scroll.cjs [folder for screenshots]
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const { createClient } = require('@supabase/supabase-js');
const { openPage } = require('../browser/cdp.js');
const { OBS_URL: URL_, OBS_KEY: KEY, OBS_SERVICE_KEY: SERVICE } = process.env;
if (!URL_ || !KEY || !SERVICE) { console.error('Set OBS_URL, OBS_KEY and OBS_SERVICE_KEY.'); process.exit(2); }
const BASE = process.env.SITE || 'http://127.0.0.1:8152', shots = process.argv[2] || null;
const svc = createClient(URL_, SERVICE, { auth: { persistSession: false, autoRefreshToken: false } });
const results = [];
const ok = (name, cond, extra) => { results.push({ name, ok: !!cond }); console.log((cond ? 'ok   ' : 'FAIL ') + name + (!cond && extra !== undefined ? '  -> ' + JSON.stringify(extra) : '')); return !!cond; };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
async function shot(p, name) { if (!shots) return; fs.mkdirSync(shots, { recursive: true }); const r = await p.send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(path.join(shots, name + '.png'), Buffer.from(r.data, 'base64')); }
const OWNER = 'obs-test-owner@example.org';
function totp(secret, at = Date.now()) {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'; let bits = '';
  for (const c of secret.replace(/=+$/, '').toUpperCase()) bits += A.indexOf(c).toString(2).padStart(5, '0');
  const k = Buffer.from(bits.match(/.{8}/g).map(b => parseInt(b, 2))), msg = Buffer.alloc(8); msg.writeBigUInt64BE(BigInt(Math.floor(at / 30000)));
  const h = crypto.createHmac('sha1', k).update(msg).digest(), o = h[h.length - 1] & 15;
  return String(((h[o] & 127) << 24 | h[o + 1] << 16 | h[o + 2] << 8 | h[o + 3]) % 1e6).padStart(6, '0');
}
async function codeFor(address) { const link = await svc.auth.admin.generateLink({ type: 'magiclink', email: address }); if (link.error) throw link.error; return link.data.properties.email_otp; }
const type = (p, sel, v) => p.eval(`(() => { const i = document.querySelector(${JSON.stringify(sel)}); i.value = ${JSON.stringify(v)}; i.dispatchEvent(new Event('input', { bubbles: true })); return 1; })()`);

// What the page says about its scrolling: the window's position and reach, the fixed parts, the last thing of the section, and any other box that scrolls up and down.
const STATE = `(() => {
  const se = document.scrollingElement, body = document.getElementById('adBody'), bar = document.querySelector('.topbar'), nav = document.querySelector('.topbar .views'), side = document.querySelector('.acct-side');
  const last = body && (body.querySelector('.acct-pager') || [...body.querySelectorAll('tbody tr')].pop() || body.lastElementChild), lr = last && last.getBoundingClientRect();
  const rect = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), w: Math.round(r.width), h: Math.round(r.height) }; };
  const inner = [...document.querySelectorAll('#acctMain *')].filter(e => { const o = getComputedStyle(e).overflowY; return (o === 'auto' || o === 'scroll') && e.scrollHeight > e.clientHeight + 1; }).map(e => e.className || e.tagName);
  const at = lr ? document.elementFromPoint(Math.min(innerWidth - 2, Math.max(2, lr.left + Math.min(lr.width, innerWidth) / 2)), lr.top + lr.height / 2) : null;
  return { y: Math.round(se.scrollTop), max: Math.round(se.scrollHeight - innerHeight), vh: innerHeight, vw: innerWidth, bodyOverflow: getComputedStyle(document.body).overflowY, inline: document.body.style.overflow + '|' + document.documentElement.style.overflow,
    bar: rect(bar), nav: rect(nav), side: rect(side), sidePos: side ? getComputedStyle(side).position : '', last: rect(last), lastTag: last ? (last.className || last.tagName) : '', lastSeen: !!(last && at && (last === at || last.contains(at))), rows: body ? body.querySelectorAll('tbody tr').length : 0, inner, wide: se.scrollWidth - innerWidth };
})()`;
const top = (p) => p.eval('(window.scrollTo(0, 0), 1)');

async function size(p, w, h, mobile) { await p.send('Emulation.setDeviceMetricsOverride', { width: w, height: h, deviceScaleFactor: 1, mobile: !!mobile }); await p.send('Emulation.setTouchEmulationEnabled', { enabled: !!mobile }); await sleep(500); }

async function main() {
  const o = (await svc.auth.admin.listUsers({ perPage: 200 })).data.users.find(u => u.email === OWNER);
  if (!o) throw new Error('Run journeys.mjs first: it names the test owner.');
  for (const f of ((await svc.auth.admin.mfa.listFactors({ userId: o.id })).data?.factors ?? [])) await svc.auth.admin.mfa.deleteFactor({ id: f.id, userId: o.id });
  const logged = (await svc.from('audit_log').select('id', { count: 'exact', head: true })).count;
  ok(`the development log is long enough to need scrolling (${logged} records)`, logged >= 40, logged);

  let p = await openPage(BASE + '/404.html', { width: 1280, height: 800 });
  await p.eval(`(localStorage.clear(), sessionStorage.clear(), 1)`); await p.close();
  p = await openPage(BASE + '/admin.html?lang=en', { width: 1280, height: 800, noCache: true });
  await p.send('Fetch.enable', { patterns: [{ urlPattern: '*/auth/v1/otp*' }] });
  p.on('Fetch.requestPaused', (e) => p.send('Fetch.fulfillRequest', { requestId: e.requestId, responseCode: 200, responseHeaders: [{ name: 'content-type', value: 'application/json' }, { name: 'access-control-allow-origin', value: '*' }, { name: 'access-control-allow-headers', value: '*' }], body: Buffer.from('{}').toString('base64') }));
  await p.waitFor(`document.getElementById('adIn')`, 20000);
  await p.eval(`document.getElementById('adIn').click()`); await p.waitFor(`document.querySelector('#acctEmail')`, 10000);
  await p.eval(`(() => { const i = document.getElementById('acctEmail'); i.value = ${JSON.stringify(OWNER)}; i.form.requestSubmit(); })()`);
  await p.waitFor(`document.querySelector('#acctCode')`, 10000);
  const code = await codeFor(OWNER);
  await p.eval(`(() => { const i = document.getElementById('acctCode'); i.value = ${JSON.stringify(code)}; i.dispatchEvent(new Event('input', { bubbles: true })); if (document.getElementById('acctCode')) i.form.requestSubmit(); })()`);
  await p.waitFor(`document.querySelector('dialog[open] .acct-qr code') && document.querySelector('#mfaNew')`, 25000);
  const secret = await p.eval(`document.querySelector('dialog[open] .acct-qr code').textContent.trim()`);
  await type(p, '#mfaNew', totp(secret)); await p.eval(`document.querySelector('dialog[open] form').requestSubmit()`);
  const inside = await p.waitFor(`document.querySelector('.acct-side') && document.querySelector('#adBody') && !/Loading/.test(document.getElementById('adBody').textContent)`, 25000);
  if (!ok('signed in as the test owner, Administration is open', inside)) return;
  await sleep(2500);
  const open = async (v) => { await p.eval(`document.querySelector('.acct-side [data-v=${v}]').click()`); await p.waitFor(`!/^\\s*Loading/.test(document.getElementById('adBody').textContent) && document.getElementById('adBody').children.length > 0`, 20000); await sleep(700); };
  const wheel = async (dy, x = 700, y = 450) => { await p.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x, y, deltaX: 0, deltaY: dy }); await sleep(500); };
  const key = async (k, code, vk) => { await p.send('Input.dispatchKeyEvent', { type: k === ' ' ? 'keyDown' : 'rawKeyDown', key: k, code, windowsVirtualKeyCode: vk, ...(k === ' ' ? { text: ' ' } : {}) }); await p.send('Input.dispatchKeyEvent', { type: 'keyUp', key: k, code, windowsVirtualKeyCode: vk }); await sleep(700); };
  // a finger on the screen: down, moved up the page in steps, lifted
  const drag = async (x, y0, y1) => { const pt = (y) => [{ x, y, id: 1 }]; await p.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: pt(y0) }); for (let i = 1; i <= 12; i++) { await p.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: pt(y0 + (y1 - y0) * i / 12) }); await sleep(25); } await p.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await sleep(900); };

  for (const [name, w, h, mobile] of [['desktop 1280×800', 1280, 800, false], ['phone 390×780', 390, 780, true]]) {
    await size(p, w, h, mobile);
    // ── the Activity log: more rows than the screen holds ──
    await open('log'); await top(p);
    let s = await p.eval(STATE);
    ok(`${name} · log: the page is longer than the screen and the window scrolls it (${s.rows} rows, ${s.max} px below)`, s.rows >= 40 && s.max > 300 && s.bodyOverflow !== 'hidden', s);
    ok(`${name} · log: one scrolling area: no box inside the page scrolls up and down by itself`, s.inner.length === 0, s.inner);
    if (!mobile) {
      await wheel(600); s = await p.eval(STATE);
      ok(`${name} · log: the mouse wheel (a trackpad sends the same event) moves the page`, s.y > 300, s.y);
      await top(p); await p.eval(`(document.activeElement && document.activeElement.blur(), 1)`);
      await key('PageDown', 'PageDown', 34); s = await p.eval(STATE);
      ok(`${name} · log: Page Down moves the page`, s.y > 200, s.y);
      await key(' ', 'Space', 32); const y2 = (await p.eval(STATE)).y;
      ok(`${name} · log: the space bar moves it further`, y2 > s.y, [s.y, y2]);
      await key('End', 'End', 35); s = await p.eval(STATE);
      ok(`${name} · log: End reaches the bottom`, s.max - s.y <= 2, [s.y, s.max]);
      await key('Home', 'Home', 36); ok(`${name} · log: Home returns to the top`, (await p.eval(STATE)).y === 0);
    } else {
      await drag(195, 620, 120); s = await p.eval(STATE);
      ok(`${name} · log: a finger drag moves the page`, s.y > 300, s.y);
    }
    await p.eval('(window.scrollTo(0, document.scrollingElement.scrollHeight), 1)'); await sleep(500); s = await p.eval(STATE);
    const footTop = s.nav && s.nav.top > s.vh / 2 ? s.nav.top : s.vh;   // on a phone the navigation is a bar at the bottom
    ok(`${name} · log: at the bottom, the last thing (${s.lastTag}) is on the screen, above the navigation, and not covered`, s.last && s.last.bottom <= footTop + 1 && s.last.top >= s.bar.bottom && s.lastSeen, s);
    ok(`${name} · log: the last row of the table is on the screen too`, await p.eval(`(() => { const r = [...document.querySelectorAll('#adBody tbody tr')].pop().getBoundingClientRect(); return r.bottom <= ${footTop} + 1 && r.top >= 0; })()`));
    ok(`${name} · log: the top bar stays at the top and the navigation stays in reach while the page is scrolled`, s.bar.top === 0 && s.nav && s.nav.top >= 0 && s.nav.bottom <= s.vh + 1 && s.nav.h > 0, { bar: s.bar, nav: s.nav });
    if (!mobile) ok(`${name} · log: Administration's own menu stays on the screen (sticky)`, s.sidePos === 'sticky' && s.side.top >= s.bar.bottom && s.side.bottom <= s.vh, s.side);
    ok(`${name} · log: the page does not scroll sideways`, s.wide <= 1, s.wide);
    await shot(p, `30-admin-log-bottom-${mobile ? 'phone' : 'desktop'}`);
    if (await p.eval(`!!document.querySelector('#adBody .acct-pager button:not([disabled])')`)) {
      await p.eval(`[...document.querySelectorAll('#adBody .acct-pager button:not([disabled])')].pop().click()`); await sleep(1500); s = await p.eval(STATE);
      ok(`${name} · log: the pager's button works from the bottom and the next page scrolls too`, s.rows > 0 && s.bodyOverflow !== 'hidden', s.rows);
    }

    // ── every section: its end can be reached ──
    for (const v of ['overview', 'users', 'maps', 'log', 'settings']) {
      await open(v); await top(p);
      await p.eval('(window.scrollTo(0, document.scrollingElement.scrollHeight), 1)'); await sleep(400); s = await p.eval(STATE);
      const foot = s.nav && s.nav.top > s.vh / 2 ? s.nav.top : s.vh;
      ok(`${name} · ${v}: the end of the section is reachable (${s.max} px to scroll) and nothing inside scrolls by itself`, s.max - s.y <= 2 && s.last && s.last.bottom <= foot + 1 && s.inner.length === 0 && s.bodyOverflow !== 'hidden', { y: s.y, max: s.max, last: s.last, foot, inner: s.inner });
    }

    // ── a dialog: the page behind is still while it is open, and scrolls again once it is closed ──
    await open('users'); await top(p);
    await p.eval(`document.getElementById('adInvite').click()`);
    const opened = await p.waitFor(`document.querySelector('dialog[open]')`, 8000);
    ok(`${name} · dialog: "Invite" opens a dialog`, opened);
    await p.eval(`(() => { const d = document.querySelector('dialog[open]'); (d.querySelector('.acct-x') || d.querySelector('button')).click(); })()`); await sleep(600);
    if (await p.eval(`!!document.querySelector('dialog[open]')`)) { await key('Escape', 'Escape', 27); }
    s = await p.eval(STATE);
    ok(`${name} · dialog: closed, it leaves no lock on the page`, !(await p.eval(`!!document.querySelector('dialog[open]')`)) && s.bodyOverflow !== 'hidden' && s.inline === '|', s.inline + ' ' + s.bodyOverflow);
    await open('log'); await top(p);
    if (!mobile) await wheel(600); else await drag(195, 620, 120);
    ok(`${name} · dialog: after it, the log scrolls as before`, (await p.eval(STATE)).y > 300);
  }

  // ── the other account pages share the rule; the map keeps its own ──
  await size(p, 1280, 800, false);
  for (const page of ['my-maps.html', 'account.html']) {
    const q = await openPage(`${BASE}/${page}?lang=en`, { width: 1280, height: 500 }); await sleep(3500);
    const s = await q.eval(`({ o: getComputedStyle(document.body).overflowY, max: document.scrollingElement.scrollHeight - innerHeight })`);
    await q.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: 640, y: 300, deltaX: 0, deltaY: 400 }); await sleep(500);
    const y = await q.eval('Math.round(document.scrollingElement.scrollTop)');
    ok(`${page}: the page scrolls when it is longer than the screen (${s.max} px below)`, s.o !== 'hidden' && (s.max <= 0 || y > 0), { ...s, y });
    await q.close();
  }
  const m = await openPage(`${BASE}/index.html?lang=en`, { width: 1280, height: 800 }); await sleep(4000);
  const ms = await m.eval(`({ o: getComputedStyle(document.body).overflowY, y0: document.scrollingElement.scrollTop, acct: document.body.classList.contains('acct-page') })`);
  await m.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: 900, y: 450, deltaX: 0, deltaY: 400 }); await sleep(600);
  ok('the map page is as it was: the page itself does not scroll (the wheel zooms the map)', ms.o === 'hidden' && !ms.acct && (await m.eval('document.scrollingElement.scrollTop')) === 0, ms);
  await m.close();
  await p.close();
}
main().catch((e) => { console.error(e); results.push({ name: 'the run stopped: ' + (e.message || e), ok: false }); }).finally(() => {
  const bad = results.filter(r => !r.ok);
  console.log(`\n${results.length - bad.length} of ${results.length} checks passed`);
  process.exit(bad.length ? 1 : 0);
});
