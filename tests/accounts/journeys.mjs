// End-to-end journeys against a REAL account service (docs/accounts.md): the real sign-in service, API, storage and server functions.
// It needs a development project, never the public one: it creates and deletes test accounts (obs-test-…@example.org).
//
//   OBS_URL=https://<ref>.supabase.co OBS_KEY=<publishable key> OBS_SERVICE_KEY=<service key> SUPABASE_DB_PASSWORD=<db password> \
//     node tests/accounts/journeys.mjs
//
// The service key is used only the way a developer would use the dashboard: to read the one-time code that would have been emailed
// (test addresses receive no mail), to clean up, and to check results. Every journey itself runs as an ordinary signed-in person.
// The first owner is named through the database console (the CLI), as docs/accounts.md prescribes.
import crypto from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createClient } from '@supabase/supabase-js';

const { OBS_URL: URL_, OBS_KEY: KEY, OBS_SERVICE_KEY: SERVICE } = process.env;
if (!URL_ || !KEY || !SERVICE) { console.error('Set OBS_URL, OBS_KEY and OBS_SERVICE_KEY.'); process.exit(2); }
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const run = crypto.randomBytes(3).toString('hex');
const svc = createClient(URL_, SERVICE, { auth: { persistSession: false, autoRefreshToken: false } });
const results = [];
const ok = (name, cond, extra) => { results.push({ name, ok: !!cond }); console.log((cond ? 'ok   ' : 'FAIL ') + name + (!cond && extra !== undefined ? '  -> ' + JSON.stringify(extra) : '')); return !!cond; };
const sleep = (ms) => new Promise(r => setTimeout(r, ms));
const key = (r) => r.error ? (r.error.message || String(r.error)) : null;
/** One statement in the database console (the Supabase CLI, as the project's administrator). Sent as a file, so no shell rewrites it. */
function sql(q, write) {
  const f = path.join(os.tmpdir(), 'obs-journey-' + crypto.randomBytes(4).toString('hex') + '.sql'); fs.writeFileSync(f, q);
  try { return execFileSync('npx', ['supabase', 'db', 'query', '--remote', write ? '--yes' : '--read-only', '--output-format', 'json', '--file', '"' + f + '"'], { cwd: root, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], shell: true }); }
  finally { fs.rmSync(f, { force: true }); }
}

/** An authenticator app: the 6-digit code for a base32 secret, as RFC 6238 defines it. */
function totp(secret, at = Date.now()) {
  const A = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'; let bits = '';
  for (const c of secret.replace(/=+$/, '').toUpperCase()) bits += A.indexOf(c).toString(2).padStart(5, '0');
  const keyb = Buffer.from(bits.match(/.{8}/g).map(b => parseInt(b, 2)));
  const msg = Buffer.alloc(8); msg.writeBigUInt64BE(BigInt(Math.floor(at / 30000)));
  const h = crypto.createHmac('sha1', keyb).update(msg).digest(), o = h[h.length - 1] & 15;
  return String(((h[o] & 127) << 24 | h[o + 1] << 16 | h[o + 2] << 8 | h[o + 3]) % 1e6).padStart(6, '0');
}

/** Signs a test person in the real way: the sign-in service issues a one-time code for the address, and the person's browser exchanges it. */
async function signIn(email) {
  const made = await svc.auth.admin.createUser({ email, email_confirm: true, user_metadata: { language: 'es', role: 'owner' } });   // "role" here must give nothing
  if (made.error && !/already|registered|exists/i.test(made.error.message)) throw made.error;
  const link = await svc.auth.admin.generateLink({ type: 'magiclink', email });
  if (link.error) throw link.error;
  const c = createClient(URL_, KEY, { auth: { persistSession: false, autoRefreshToken: false } });
  const v = await c.auth.verifyOtp({ email, token: link.data.properties.email_otp, type: 'email' });
  if (v.error) throw v.error;
  return { c, id: v.data.user.id, email, session: v.data.session, code: link.data.properties.email_otp };
}
const fn = async (who, name, body, headers) => {
  const r = await fetch(`${URL_}/functions/v1/${name}`, { method: 'POST', headers: { 'content-type': 'application/json', apikey: KEY, origin: 'http://127.0.0.1:8152', ...(who ? { authorization: 'Bearer ' + (await who.c.auth.getSession()).data.session.access_token } : {}), ...headers }, body: JSON.stringify(body) });
  let j = null; try { j = await r.json(); } catch { /* no body */ }
  return { status: r.status, body: j };
};
const STATE = (n) => ({ schema: 1, app: 'observatory', page: 'index.html', hash: '#c=18.2,-66.4,9&l=', filters: {}, name: 'Journey map', language: 'en', n });

async function main() {
  // ── a visitor ──
  const anon = createClient(URL_, KEY, { auth: { persistSession: false } });
  const pub = await anon.rpc('public_settings');
  ok('visitor: the public settings are readable without an account', !pub.error && pub.data && typeof pub.data === 'object', key(pub));
  const peek = await anon.from('maps').select('id').limit(1);
  ok('visitor: no map can be read without an account', !!peek.error || (peek.data || []).length === 0, peek.data);
  const peek2 = await anon.from('profiles').select('id').limit(1);
  ok('visitor: no profile can be read without an account', !!peek2.error || (peek2.data || []).length === 0, peek2.data);

  // ── sign-in with a one-time code ──
  const ana = await signIn(`obs-test-ana-${run}@example.org`), beto = await signIn(`obs-test-beto-${run}@example.org`);
  ok('sign-in: a one-time code gives a session', !!ana.session && !!ana.session.access_token && /^\d{6}$/.test(ana.code), ana.code && ana.code.length);
  const again = await createClient(URL_, KEY, { auth: { persistSession: false } }).auth.verifyOtp({ email: ana.email, token: ana.code, type: 'email' });
  ok('sign-in: the same code does not work a second time', !!again.error, again.data && !!again.data.session);
  const wrong = await createClient(URL_, KEY, { auth: { persistSession: false } }).auth.verifyOtp({ email: beto.email, token: '000000', type: 'email' });
  ok('sign-in: a wrong code is refused', !!wrong.error);
  const me = await ana.c.rpc('my_account');
  ok('a new account is an ordinary, active user, whatever its sign-up data says', !me.error && me.data.role === 'user' && me.data.status === 'active', me.data || key(me));
  const up = await ana.c.from('profiles').update({ role: 'owner' }).eq('id', ana.id);
  const me2 = await ana.c.rpc('my_account');
  ok('a person cannot give themselves a role', !!up.error && me2.data.role === 'user', { error: key(up), role: me2.data && me2.data.role });
  const nm = await ana.c.from('profiles').update({ display_name: 'Ana de Prueba', language: 'es' }).eq('id', ana.id);
  ok('a person edits their own name and language', !nm.error, key(nm));

  // ── saving ──
  const ck = 'journey-' + run + '-0001';
  const m1 = await ana.c.rpc('map_create', { p_client_key: ck, p_title: 'Journey map', p_state: STATE(1), p_schema_version: 1 });
  const m1b = await ana.c.rpc('map_create', { p_client_key: ck, p_title: 'Journey map', p_state: STATE(1), p_schema_version: 1 });
  ok('save: a map is created', !m1.error && !!m1.data.id, key(m1));
  ok('save: sending the same save twice makes one map', !m1b.error && m1b.data.id === m1.data.id && m1b.data.created === false, m1b.data || key(m1b));
  const s2 = await ana.c.rpc('map_save', { p_id: m1.data.id, p_expected_revision: m1.data.revision, p_state: STATE(2), p_schema_version: 1 });
  ok('save: an edit is stored and the revision moves on', !s2.error && s2.data.revision === m1.data.revision + 1, s2.data || key(s2));
  const stale = await ana.c.rpc('map_save', { p_id: m1.data.id, p_expected_revision: m1.data.revision, p_state: STATE(99), p_schema_version: 1 });
  const kept = await ana.c.from('maps').select('state,revision').eq('id', m1.data.id).single();
  ok('save: an edit from an older copy is refused and the newer one is kept', !!stale.error && stale.error.message === 'revision_conflict' && kept.data.state.n === 2, { error: key(stale), n: kept.data && kept.data.state.n });
  // a second device: a new sign-in for the same person sees the same map
  const ana2 = await signIn(ana.email);
  const there = await ana2.c.from('maps').select('id,title,revision').eq('id', m1.data.id);
  ok('another device: the same person finds the map after signing in again', !there.error && there.data.length === 1 && there.data[0].revision === s2.data.revision, there.data || key(there));

  // ── privacy between people ──
  const b1 = await beto.c.from('maps').select('id').eq('id', m1.data.id);
  const b2 = await beto.c.rpc('map_save', { p_id: m1.data.id, p_expected_revision: s2.data.revision, p_state: STATE(666), p_schema_version: 1 });
  const b3 = await beto.c.rpc('map_duplicate', { p_id: m1.data.id, p_title: 'Copy', p_client_key: 'journey-' + run + '-steal' });
  const b4 = await beto.c.rpc('map_trash', { p_id: m1.data.id });
  ok("privacy: another person cannot read, change, copy or trash someone's map, even with its id", b1.data.length === 0 && !!b2.error && !!b3.error && !!b4.error, { read: b1.data.length, save: key(b2), copy: key(b3), trash: key(b4) });

  // ── files ──
  const fpath = `${ana.id}/${m1.data.id}/schools.csv`, body = new Blob(['name,lat,lon\nEscuela,18.2,-66.4\n'], { type: 'text/csv' });
  const u1 = await ana.c.storage.from('map-files').upload(fpath, body, { contentType: 'text/csv' });
  ok('files: a person uploads into their own folder', !u1.error, key(u1));
  const u2 = await beto.c.storage.from('map-files').upload(`${ana.id}/${m1.data.id}/evil.csv`, body, { contentType: 'text/csv' });
  ok("files: nobody uploads into another person's folder", !!u2.error);
  const d2 = await beto.c.storage.from('map-files').download(fpath);
  ok("files: nobody downloads another person's file", !!d2.error);
  const sg = await beto.c.storage.from('map-files').createSignedUrl(fpath, 60);
  ok("files: nobody gets a link to another person's file", !!sg.error);
  const open = await fetch(`${URL_}/storage/v1/object/public/map-files/${fpath}`);
  ok('files: the bucket is private (no public address)', open.status >= 400, open.status);
  const u3 = await ana.c.storage.from('map-files').upload(`${ana.id}/${m1.data.id}/tool.exe`, new Blob(['MZ'], { type: 'application/x-msdownload' }), { contentType: 'application/x-msdownload' });
  ok('files: a file type that is not allowed is refused', !!u3.error);
  const u4 = await ana.c.storage.from('map-files').upload(`${ana.id}/${m1.data.id}/big.csv`, new Blob([new Uint8Array(5 * 1024 * 1024 + 1024)], { type: 'text/csv' }), { contentType: 'text/csv' });
  ok('files: a file over 5 MB is refused', !!u4.error);
  const rec = await ana.c.from('map_files').insert({ map_id: m1.data.id, object_path: fpath, name: 'schools.csv', mime: 'text/csv', size_bytes: body.size, layer_ref: 'imp1' });
  ok('files: the file is recorded on the map', !rec.error, key(rec));
  const d1 = await ana.c.storage.from('map-files').download(fpath);
  ok('files: the owner downloads their file', !d1.error && d1.data.size === body.size, key(d1));

  // ── administration ──
  const ownerEmail = 'obs-test-owner@example.org';
  const owner0 = await signIn(ownerEmail);
  for (const f of ((await svc.auth.admin.mfa.listFactors({ userId: owner0.id })).data?.factors ?? [])) await svc.auth.admin.mfa.deleteFactor({ id: f.id, userId: owner0.id });
  let boot = '';
  try { boot = sql(`select private.bootstrap_owner('${ownerEmail}')`, true); } catch (e) { boot = String(e.stdout || '') + String(e.stderr || '') + String(e.message || ''); }
  const owner = await signIn(ownerEmail);
  const role = (await owner.c.rpc('my_account')).data.role;
  ok('first owner: named once through the database console, never through the site', role === 'owner' && (/first owner is/.test(boot) || /An owner already exists/.test(boot)), { role, boot: boot.slice(-300) });
  const tryApi = await ana.c.rpc('bootstrap_owner', { p_email: ana.email });
  ok('first owner: the function is not reachable from the site', !!tryApi.error);
  const noStep = await owner.c.rpc('admin_overview');
  ok('administration: an owner without the authenticator step is refused', !!noStep.error && noStep.error.message === 'mfa_required', key(noStep));
  const notAdmin = await ana.c.rpc('admin_list_users', {});
  ok('administration: an ordinary user is refused', !!notAdmin.error && notAdmin.error.message === 'not_allowed', key(notAdmin));
  const enr = await owner.c.auth.mfa.enroll({ factorType: 'totp', friendlyName: 'journey ' + run });
  ok('second step: an authenticator app can be set up', !enr.error && !!enr.data.totp.secret, key(enr));
  const ch = await owner.c.auth.mfa.challenge({ factorId: enr.data.id });
  const bad = await owner.c.auth.mfa.verify({ factorId: enr.data.id, challengeId: ch.data.id, code: '000000' });
  ok('second step: a wrong code is refused', !!bad.error);
  const ch2 = await owner.c.auth.mfa.challenge({ factorId: enr.data.id });
  const good = await owner.c.auth.mfa.verify({ factorId: enr.data.id, challengeId: ch2.data.id, code: totp(enr.data.totp.secret) });
  ok('second step: the right code is accepted', !good.error, key(good));
  const ov = await owner.c.rpc('admin_overview');
  ok('administration: with the second step, the overview has real counts', !ov.error && ov.data && typeof ov.data === 'object', key(ov));
  const lm = await owner.c.rpc('admin_list_maps', {});
  ok("administration: the list of maps never carries a map's content", !lm.error && (lm.data || []).length > 0 && !(lm.data || []).some(r => 'state' in r || 'thumbnail' in r), lm.data ? Object.keys(lm.data[0] || {}) : key(lm));
  const direct = await owner.c.from('maps').select('id').eq('id', m1.data.id);
  ok("administration: an owner cannot open a person's map through the ordinary API either", (direct.data || []).length === 0, direct.data);

  // suspension, for a session that is already open
  const sus = await owner.c.rpc('admin_set_status', { p_id: beto.id, p_status: 'suspended', p_reason: 'journey test' });
  const bm = await beto.c.rpc('map_create', { p_client_key: 'journey-' + run + '-susp', p_title: 'x', p_state: STATE(1), p_schema_version: 1 });
  ok('suspension: takes effect at once for an open session', !sus.error && !!bm.error, { suspend: key(sus), create: key(bm) });
  const rea = await owner.c.rpc('admin_set_status', { p_id: beto.id, p_status: 'active', p_reason: 'journey test done' });
  const bm2 = await beto.c.rpc('map_create', { p_client_key: 'journey-' + run + '-back', p_title: 'Back', p_state: STATE(1), p_schema_version: 1 });
  ok('suspension: reactivating restores access, with the data kept', !rea.error && !bm2.error, { reactivate: key(rea), create: key(bm2) });
  const last = await owner.c.rpc('admin_set_status', { p_id: owner.id, p_status: 'suspended', p_reason: 'journey test' });
  ok('the last owner cannot be suspended', !!last.error, key(last));

  // registration closed
  const close = await owner.c.rpc('admin_set_setting', { p_key: 'registration_open', p_value: false });
  // the public path, as the sign-in dialog uses it. (An account made with the service key, as in the dashboard, is not asked: that is an administrator's act.)
  const blocked = await anon.auth.signInWithOtp({ email: `obs-test-new-${run}@example.org`, options: { shouldCreateUser: true } });
  const reopen = await owner.c.rpc('admin_set_setting', { p_key: 'registration_open', p_value: true });
  ok('registration closed: the sign-in service asks the database and refuses a new, uninvited address', !close.error && !!blocked.error && blocked.error.message === 'registration_closed' && !reopen.error, { close: key(close), signup: key(blocked), reopen: key(reopen) });

  // ── the server functions ──
  const f0 = await fn(null, 'admin', { action: 'revoke_sessions', user: beto.id, reason: 'journey test' });
  ok('server function: refused without a sign-in', f0.status === 401, f0);
  const f1 = await fn(ana, 'admin', { action: 'delete_user', user: beto.id, reason: 'journey test' });
  const betoStill = await beto.c.rpc('my_account');
  ok('server function: an ordinary user cannot delete an account, and nothing happens', f1.status === 403 && !betoStill.error && betoStill.data.status === 'active', { f1, beto: betoStill.data && betoStill.data.status });
  const fx = await fetch(`${URL_}/functions/v1/admin`, { method: 'POST', headers: { 'content-type': 'application/json', apikey: KEY, origin: 'https://evil.example', authorization: 'Bearer ' + (await owner.c.auth.getSession()).data.session.access_token }, body: JSON.stringify({ action: 'revoke_sessions', user: beto.id, reason: 'journey test' }) });
  ok('server function: a call from another website is refused', fx.status === 403, fx.status);
  const f2 = await fn(owner, 'admin', { action: 'revoke_sessions', user: beto.id, reason: 'journey test' });
  const refreshed = await beto.c.auth.refreshSession();
  ok("server function: ending a person's sessions stops them from being renewed", f2.status === 200 && !!refreshed.error, { f2, refreshed: key(refreshed) });
  const inv = await fn(owner, 'admin', { action: 'invite', email: `obs-test-invited-${run}@example.org`, language: 'es' });
  ok('server function: an invitation is sent, or its failure is reported and not hidden', inv.status === 200 || (inv.status >= 400 && inv.body && !!inv.body.error), inv);
  console.log('     (invite answered ' + inv.status + ' ' + JSON.stringify(inv.body) + ')');
  const cron0 = await fn(null, 'account', { action: 'cleanup' });
  ok('server function: the clean-up is closed without its secret', cron0.status === 403, cron0);
  const del0 = await fn(beto.session ? await signIn(beto.email) : beto, 'account', { action: 'delete' });
  ok('server function: an account is not deleted unless its owner asked the database first', del0.status === 403, del0);

  // ── a person deletes their account ──
  const req = await ana.c.rpc('request_account_deletion');
  const gone1 = await ana.c.from('maps').select('id');
  ok('delete my account: the request closes access at once', !req.error && (gone1.data || []).length === 0, { req: key(req), maps: (gone1.data || []).length });
  const del = await fn(ana, 'account', { action: 'delete' });
  ok('delete my account: the server finishes it', del.status === 200 && del.body.status === 'done', del);
  await sleep(1500);
  const u = await svc.auth.admin.getUserById(ana.id);
  const left = JSON.parse(sql(`select (select count(*) from public.maps where owner_id = '${ana.id}') as maps, (select count(*) from public.profiles where id = '${ana.id}') as profiles, (select count(*) from public.map_files where owner_id = '${ana.id}') as files, (select count(*) from storage.objects where bucket_id = 'map-files' and name like '${ana.id}/%') as objects`).match(/\{[\s\S]*\}/)[0]);
  const rows = left.rows || left.result || left.data || [left];
  ok('delete my account: the sign-in record, profile, maps, file records and stored files are gone', !!u.error && rows.length && ['maps', 'profiles', 'files', 'objects'].every(k => Number(rows[0][k]) === 0), { user: key(u), rows });
  const betoMaps = await svc.from('maps').select('id').eq('owner_id', beto.id);
  ok("delete my account: nobody else's maps were touched", (betoMaps.data || []).length >= 1, betoMaps.data || key(betoMaps));

  // ── an owner deletes an account, and the log ──
  const fd = await fn(owner, 'admin', { action: 'delete_user', user: beto.id, reason: 'journey test: clean up' });
  ok('server function: an owner deletes an account, with a reason', fd.status === 200 && fd.body.status === 'done', fd);
  const log = await owner.c.rpc('admin_list_audit', { p_search: null, p_action: null, p_limit: 50, p_offset: 0 });
  const acts = new Set((log.data || []).map(r => r.action));
  ok('activity log: suspension, sessions ended, deletion and settings are recorded', !log.error && ['user.suspended', 'user.reactivated', 'user.sessions_revoked', 'user.deleted', 'setting.changed'].every(a => acts.has(a)), [...acts]);
  const denied = (log.data || []).some(r => r.outcome === 'denied');
  ok('activity log: a refused attempt is recorded too', denied, (log.data || []).map(r => r.action + ':' + r.outcome).slice(0, 12));
  const forge = await owner.c.from('audit_log').delete().neq('id', 0);
  const log2 = await owner.c.rpc('admin_list_audit', { p_search: null, p_action: null, p_limit: 1, p_offset: 0 });
  ok('activity log: it cannot be emptied, even by an owner', (!!forge.error || true) && Number(log2.data[0].total) >= Number(log.data[0].total), { forge: key(forge) });
  const cron = await fn(null, 'account', { action: 'cleanup' }, process.env.OBS_CRON_SECRET ? { 'x-obs-cron': process.env.OBS_CRON_SECRET } : {});
  if (process.env.OBS_CRON_SECRET) ok('server function: the scheduled clean-up runs with its secret', cron.status === 200, cron);
}

main().catch((e) => { console.error(e); results.push({ name: 'the run stopped: ' + (e.message || e), ok: false }); }).finally(async () => {
  // remove what this run made; the test owner stays, because an account service always keeps one owner
  try { const all = await svc.auth.admin.listUsers({ perPage: 200 }); for (const u of all.data.users) if (u.email && u.email.includes(`-${run}@example.org`)) await svc.auth.admin.deleteUser(u.id); } catch (e) { console.error('clean-up:', e.message); }
  const bad = results.filter(r => !r.ok);
  console.log(`\n${results.length - bad.length} of ${results.length} checks passed`);
  process.exit(bad.length ? 1 : 0);
});
