// Database tests for the accounts migration (supabase/migrations/). They start a real Postgres for the run, load a stand-in for the Supabase
// schemas the migration builds on (supabase_standin.sql), apply the migration, and then act as different people the way the API does for
// every request: role "authenticated" plus the session's claims. They test the rules, not the screens.
//   cd tests/accounts && npm install && npm test
import test, { before, after } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import EmbeddedPostgres from 'embedded-postgres';

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.join(here, '..', '..');
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'obs-accounts-'));
const pg = new EmbeddedPostgres({ databaseDir: dir, user: 'postgres', password: 'postgres', port: 54331, persistent: false, initdbFlags: ['--encoding=UTF8', '--locale=C'], onLog: () => {}, onError: () => {} });
let db;
const U = {};   // name -> id

const now = () => Math.floor(Date.now() / 1000);
/** Runs fn as a signed-in person. opts.aal2: passed the authenticator step; opts.mfaAge: how many seconds ago. Commits unless fn throws. */
async function as(name, fn, opts = {}) {
  const claims = name ? { sub: U[name], role: 'authenticated', aal: opts.aal2 ? 'aal2' : 'aal1', amr: [...(opts.aal2 ? [{ method: 'totp', timestamp: now() - (opts.mfaAge || 0) }] : []), { method: 'otp', timestamp: now() - 4000 }] } : { role: 'anon' };
  await db.query('begin');
  try {
    await db.query(`set local role ${name ? 'authenticated' : 'anon'}`);
    await db.query("select set_config('request.jwt.claims', $1, true)", [JSON.stringify(claims)]);
    const out = await fn((sql, args) => db.query(sql, args));
    await db.query('commit');
    return out;
  } catch (e) { await db.query('rollback'); throw e; }
}
const admin = (name, fn) => as(name, fn, { aal2: true });
const service = async (fn) => { await db.query('begin'); try { await db.query('set local role service_role'); const o = await fn((s, a) => db.query(s, a)); await db.query('commit'); return o; } catch (e) { await db.query('rollback'); throw e; } };
/** The call must fail with this SQLSTATE (PTxyz becomes HTTP xyz in the API) and, when given, this message. */
async function fails(code, message, p) {
  await assert.rejects(p, (e) => { assert.equal(e.code, code, `expected ${code} ${message || ''}, got ${e.code} ${e.message}`); if (message) assert.equal(e.message, message); return true; });
}
const one = async (q, sql, args) => (await q(sql, args)).rows[0];
const STATE = (extra = {}) => ({ schema: 1, hash: '#e=income.f&ey=2022', widgets: { key: 'income', regions: ['Sur'] }, ...extra });
async function addUser(name, meta = {}) {
  const r = await db.query('insert into auth.users (email, raw_user_meta_data) values ($1, $2) returning id', [`${name}@example.org`, meta]);
  U[name] = r.rows[0].id;
}
const makeMap = (who, key, title = 'My map', state = STATE()) => as(who, (q) => one(q, 'select public.map_create($1, $2, $3, 1) as r', [key, title, state])).then(r => r.r);

before(async () => {
  await pg.initialise(); await pg.start();
  db = pg.getPgClient(); await db.connect();
  await db.query(fs.readFileSync(path.join(here, 'supabase_standin.sql'), 'utf8'));
  for (const f of fs.readdirSync(path.join(root, 'supabase', 'migrations')).sort()) await db.query(fs.readFileSync(path.join(root, 'supabase', 'migrations', f), 'utf8'));
  for (const n of ['ana', 'beto', 'carla', 'dario', 'olga']) await addUser(n);
  // the documented bootstrap of the first owner (docs/accounts.md): a privileged statement, never the application
  await assert.rejects(db.query("select private.bootstrap_owner('nobody@example.org')"), /No account has the address/);
  await db.query("select private.bootstrap_owner(' Olga@Example.org ')");
  await assert.rejects(db.query("select private.bootstrap_owner('ana@example.org')"), /An owner already exists/);   // it works once
  await db.query("update public.profiles set role = 'admin' where id = $1", [U.carla]);
});
after(async () => { try { await db.end(); } finally { await pg.stop(); fs.rmSync(dir, { recursive: true, force: true }); } });

test('a new identity is an ordinary user, whatever its sign-up data says', async () => {
  await addUser('eve', { role: 'owner', language: 'es', is_admin: true });
  const p = (await db.query('select role, status, language from public.profiles where id = $1', [U.eve])).rows[0];
  assert.deepEqual(p, { role: 'user', status: 'active', language: 'es' });
});

test('a visitor without a session reads the public settings and nothing else', async () => {
  await makeMap('ana', 'visitor-check-1');
  await as(null, async (q) => {
    const s = (await one(q, 'select public.public_settings() as s')).s;
    assert.equal(s.registration_open, true);
    for (const t of ['profiles', 'maps', 'map_files', 'audit_log', 'app_settings', 'invitations', 'account_deletions']) {
      await q('savepoint s'); await fails('42501', null, q(`select * from public.${t}`)); await q('rollback to s');
    }
    for (const f of ["public.my_account()", "public.map_create('aaaaaaaa', 't', '{}'::jsonb, 1)", 'public.admin_overview()', 'public.service_purge_trash()']) {
      await q('savepoint s'); await fails('42501', null, q(`select ${f}`)); await q('rollback to s');
    }
  });
});

test('saving twice with the same key makes one map', async () => {
  const a = await makeMap('ana', 'first-save-0001', 'Flood and schools');
  const b = await makeMap('ana', 'first-save-0001', 'Flood and schools');
  assert.equal(a.created, true); assert.equal(b.created, false); assert.equal(a.id, b.id);
  const n = await as('ana', (q) => one(q, "select count(*)::int n from public.maps where client_key = 'first-save-0001'"));
  assert.equal(n.n, 1);
  // the same key from another person is that person's own map
  const c = await makeMap('beto', 'first-save-0001');
  assert.notEqual(c.id, a.id); assert.equal(c.created, true);
});

test("another person cannot list, read, edit, move, delete or copy someone's map, even with its id", async () => {
  const m = await makeMap('ana', 'private-map-0001', 'Private', STATE({ note: 'only for Ana' }));
  await as('beto', async (q) => {
    assert.equal((await q('select id from public.maps where id = $1', [m.id])).rowCount, 0);
    assert.equal((await q('select id from public.maps')).rows.some(r => r.id === m.id), false);
    assert.equal((await q("update public.maps set title = 'taken' where id = $1", [m.id])).rowCount, 0);
    assert.equal((await q('delete from public.maps where id = $1', [m.id])).rowCount, 0);
    for (const [sql, args] of [
      ['select public.map_save($1, 1, $2, 1)', [m.id, STATE()]], ['select public.map_rename($1, $2)', [m.id, 'x']], ['select public.map_trash($1)', [m.id]],
      ['select public.map_purge($1)', [m.id]], ['select public.map_duplicate($1, $2, $3)', [m.id, 'copy', 'copy-key-0001']]]) {
      await q('savepoint s'); await fails('PT404', null, q(sql, args)); await q('rollback to s');
    }
    // the owner cannot be set or changed from a request
    await q('savepoint s'); await fails('42501', null, q("insert into public.maps (owner_id, title, state, schema_version) values ($1, 't', '{}', 1)", [U.ana])); await q('rollback to s');
    await q('savepoint s'); await fails('42501', null, q('update public.maps set owner_id = $1', [U.beto])); await q('rollback to s');
  });
  const still = await as('ana', (q) => one(q, 'select title, state from public.maps where id = $1', [m.id]));
  assert.equal(still.title, 'Private'); assert.equal(still.state.note, 'only for Ana');
});

test('an edit from an older copy of the map is refused, not written over the newer one', async () => {
  const m = await makeMap('ana', 'conflict-map-001');
  const s1 = (await as('ana', (q) => one(q, 'select public.map_save($1, 1, $2, 1) as r', [m.id, STATE({ tab: 'A' })]))).r;
  assert.equal(s1.revision, 2);
  await fails('PT409', 'revision_conflict', as('ana', (q) => q('select public.map_save($1, 1, $2, 1)', [m.id, STATE({ tab: 'B' })])));
  try { await as('ana', (q) => q('select public.map_save($1, 1, $2, 1)', [m.id, STATE({ tab: 'B' })])); } catch (e) { assert.equal(JSON.parse(e.detail).revision, 2); assert.equal(e.hint, 'conflict'); }
  const kept = await as('ana', (q) => one(q, 'select state, revision from public.maps where id = $1', [m.id]));
  assert.equal(kept.state.tab, 'A'); assert.equal(kept.revision, 2);
});

test('a person edits their name and preferences, never their role or status', async () => {
  await as('ana', (q) => q("update public.profiles set display_name = 'Ana R.', language = 'es', theme = 'system' where id = $1", [U.ana]));
  for (const set of ["role = 'owner'", "status = 'active'", 'storage_limit_bytes = 999999999', 'id = gen_random_uuid()']) await fails('42501', null, as('ana', (q) => q(`update public.profiles set ${set} where id = $1`, [U.ana])));
  await fails('42501', null, as('ana', (q) => q('insert into public.profiles (id) values (gen_random_uuid())')));
  assert.equal((await as('ana', (q) => q("update public.profiles set display_name = 'x' where id = $1", [U.beto]))).rowCount, 0);
  assert.equal((await as('ana', (q) => q('select * from public.profiles'))).rowCount, 1);
  const me = (await as('ana', (q) => one(q, 'select public.my_account() as a'))).a;
  assert.equal(me.role, 'user'); assert.equal(me.display_name, 'Ana R.'); assert.ok(me.limit_bytes > 0);
});

const ADMIN_CALLS = (t) => [
  ['select public.admin_overview()', []], ['select * from public.admin_list_users()', []], ['select public.admin_get_user($1)', [t]],
  ['select public.admin_set_status($1, $2, $3)', [t, 'suspended', 'test']], ['select public.admin_set_role($1, $2, $3)', [t, 'admin', 'test']],
  ['select public.admin_set_user_limit($1, 1000, null)', [t]], ['select * from public.admin_list_maps()', []], ['select * from public.admin_list_audit()', []],
  ['select public.admin_get_settings()', []], ['select public.admin_set_setting($1, $2)', ['support_contact', JSON.stringify('x')]],
  ['select public.admin_begin_invite($1)', ['new@example.org']], ['select public.admin_authorize($1, $2)', ['user.deleted', t]],
  ['select public.admin_trash_map($1, false, $2)', [t, 'test']]];

test('an ordinary user cannot call any administrator function, with or without the second step', async () => {
  for (const [sql, args] of ADMIN_CALLS(U.beto)) {
    await fails('PT403', 'not_allowed', as('ana', (q) => q(sql, args)));
    await fails('PT403', 'not_allowed', as('ana', (q) => q(sql, args), { aal2: true }));
  }
  assert.equal((await as('ana', (q) => q('select * from public.audit_log'), { aal2: true })).rowCount, 0);
});

test('an administrator without the authenticator step is refused everywhere', async () => {
  for (const [sql, args] of ADMIN_CALLS(U.beto)) await fails('PT403', 'mfa_required', as('carla', (q) => q(sql, args)));
  for (const [sql, args] of ADMIN_CALLS(U.beto)) await fails('PT403', 'mfa_required', as('olga', (q) => q(sql, args)));
  assert.equal((await as('carla', (q) => q('select * from public.audit_log'))).rowCount, 0);
  const o = (await admin('carla', (q) => one(q, 'select public.admin_overview() as o'))).o;
  assert.ok(o.users >= 5); assert.equal(o.by_role.owner, 1);
});

test('an administrator manages ordinary users only; an owner manages administrators', async () => {
  await fails('PT403', 'owner_required', admin('carla', (q) => q("select public.admin_set_status($1, 'suspended', 'x')", [U.olga])));
  await fails('PT403', 'not_on_yourself', admin('carla', (q) => q("select public.admin_set_status($1, 'suspended', 'x')", [U.carla])));
  await fails('PT403', 'owner_required', admin('carla', (q) => q("select public.admin_set_role($1, 'admin', 'x')", [U.beto])));
  await fails('PT403', 'owner_required', admin('carla', (q) => q("select public.admin_set_setting('registration_open', 'false')")));
  await fails('PT403', 'owner_required', admin('carla', (q) => q("select public.admin_trash_map(gen_random_uuid(), false, 'x')")));
});

test('suspension takes effect for a session that is already open, and keeps the maps', async () => {
  const m = await makeMap('dario', 'dario-map-00001', 'Dario');
  await fails('PT422', 'reason_required', admin('carla', (q) => q("select public.admin_set_status($1, 'suspended', '  ')", [U.dario])));
  await admin('carla', (q) => q("select public.admin_set_status($1, 'suspended', 'Reported misuse')", [U.dario]));
  // the same claims as before: nothing was reissued
  await as('dario', async (q) => {
    assert.equal((await q('select * from public.maps')).rowCount, 0);
    assert.equal((await q("update public.maps set title = 'x' where id = $1", [m.id])).rowCount, 0);
    assert.equal((await q("update public.profiles set display_name = 'x' where id = $1", [U.dario])).rowCount, 0);
    assert.equal((await one(q, 'select status from public.profiles')).status, 'suspended');   // the page can say why
    for (const [sql, args] of [['select public.map_create($1, $2, $3, 1)', ['suspended-key-1', 't', STATE()]], ['select public.map_save($1, 1, $2, 1)', [m.id, STATE()]]]) {
      await q('savepoint s'); await fails('PT403', 'account_not_active', q(sql, args)); await q('rollback to s');
    }
    await q('savepoint s'); await fails('42501', null, q("insert into storage.objects (bucket_id, name) values ('map-files', $1)", [`${U.dario}/x/f.csv`])); await q('rollback to s');
  });
  assert.equal((await db.query('select count(*)::int n from public.maps where owner_id = $1', [U.dario])).rows[0].n, 1);
  await admin('carla', (q) => q("select public.admin_set_status($1, 'active', null)", [U.dario]));
  assert.equal((await as('dario', (q) => q('select * from public.maps'))).rowCount, 1);
});

test('only an owner changes roles, with a recent second step and a reason; a demotion applies at once', async () => {
  await fails('PT403', 'reauthentication_required', as('olga', (q) => q("select public.admin_set_role($1, 'admin', 'Joins the team')", [U.beto]), { aal2: true, mfaAge: 3600 }));
  await fails('PT422', 'reason_required', admin('olga', (q) => q("select public.admin_set_role($1, 'admin', '')", [U.beto])));
  await admin('olga', (q) => q("select public.admin_set_role($1, 'admin', 'Joins the team')", [U.beto]));
  assert.ok((await admin('beto', (q) => one(q, 'select public.admin_overview() as o'))).o);
  await admin('olga', (q) => q("select public.admin_set_role($1, 'user', 'Left the team')", [U.beto]));
  await fails('PT403', 'not_allowed', admin('beto', (q) => q('select public.admin_overview()')));   // beto's session still says aal2
});

test('the last active owner cannot be demoted, suspended or deleted', async () => {
  await fails('PT409', 'last_owner', admin('olga', (q) => q("select public.admin_set_role($1, 'user', 'stepping down')", [U.olga])));
  await fails('PT409', 'last_owner', db.query("update public.profiles set status = 'suspended' where id = $1", [U.olga]));
  await fails('PT409', 'last_owner', db.query('delete from auth.users where id = $1', [U.olga]));
  await fails('PT409', 'last_owner', as('olga', (q) => q('select public.request_account_deletion()'), { aal2: true }));
  // with a second owner, the first can step down
  await admin('olga', (q) => q("select public.admin_set_role($1, 'owner', 'Second owner')", [U.carla]));
  await admin('carla', (q) => q("select public.admin_set_role($1, 'admin', 'Hands over')", [U.olga]));
  await fails('PT409', 'last_owner', admin('carla', (q) => q("select public.admin_set_role($1, 'admin', 'x')", [U.carla])));
  await admin('carla', (q) => q("select public.admin_set_role($1, 'owner', 'Back')", [U.olga]));
  await admin('olga', (q) => q("select public.admin_set_role($1, 'admin', 'Back')", [U.carla]));
});

test('privileged actions are in the log; the log cannot be written, changed or emptied; it holds no map content', async () => {
  const rows = (await admin('carla', (q) => q('select * from public.admin_list_audit(null, null, 200, 0)'))).rows;
  const acts = rows.map(r => r.action);
  for (const a of ['user.suspended', 'user.reactivated', 'user.role_changed']) assert.ok(acts.includes(a), a);
  const s = rows.find(r => r.action === 'user.suspended');
  assert.equal(s.actor_label, 'carla@example.org'); assert.equal(s.target_label, 'dario@example.org'); assert.equal(s.reason, 'Reported misuse'); assert.equal(s.outcome, 'ok'); assert.ok(s.at);
  assert.equal(/only for Ana|"hash"|widgets/.test(JSON.stringify(rows)), false);
  for (const who of ['ana', 'carla']) {
    await fails('42501', null, as(who, (q) => q("insert into public.audit_log (action) values ('forged')"), { aal2: true }));
    await fails('42501', null, as(who, (q) => q("update public.audit_log set action = 'x'"), { aal2: true }));
    await fails('42501', null, as(who, (q) => q('delete from public.audit_log'), { aal2: true }));
  }
  await fails('PT403', 'audit_log_is_append_only', db.query("update public.audit_log set action = 'x'"));   // even the database owner
  await fails('PT403', 'audit_log_is_append_only', db.query('delete from public.audit_log'));
  await fails('PT403', 'audit_log_is_append_only', db.query('truncate public.audit_log'));
});

test("the administrators' list of maps has ownership and sizes, and no content", async () => {
  const r = await admin('carla', (q) => q("select * from public.admin_list_maps('ana@', null, 50, 0)"));
  assert.ok(r.rowCount >= 3);
  assert.deepEqual(Object.keys(r.rows[0]).sort(), ['created_at', 'deleted_at', 'file_bytes', 'file_count', 'id', 'owner_email', 'owner_id', 'size_bytes', 'title', 'total', 'updated_at']);
  await fails('42501', null, admin('carla', (q) => q('select state from public.maps where owner_id = $1', [U.ana])).then(x => { if (x.rowCount === 0) { const e = new Error('hidden by row rules'); e.code = '42501'; throw e; } }));
});

test('trash, restore and delete for good', async () => {
  const m = await makeMap('ana', 'trash-map-00001', 'To trash');
  await fails('PT404', 'not_in_trash', as('ana', (q) => q('select public.map_purge($1)', [m.id])));
  const before = await as('ana', (q) => one(q, 'select updated_at from public.maps where id = $1', [m.id]));
  await as('ana', (q) => q('select public.map_trash($1)', [m.id]));
  await fails('PT409', 'in_trash', as('ana', (q) => q('select public.map_save($1, 2, $2, 1)', [m.id, STATE()])));
  await as('ana', (q) => q('select public.map_trash($1, true)', [m.id]));
  const back = await as('ana', (q) => one(q, 'select deleted_at, updated_at, revision from public.maps where id = $1', [m.id]));
  assert.equal(back.deleted_at, null); assert.equal(+back.updated_at, +before.updated_at); assert.equal(back.revision, 3);
  await as('ana', (q) => q('select public.map_trash($1)', [m.id]));
  // the daily clean-up removes only what is older than the retention setting
  assert.equal((await service((q) => one(q, 'select public.service_purge_trash() as n'))).n, 0);
  await db.query("alter table public.maps disable trigger maps_guard; update public.maps set deleted_at = now() - interval '31 days' where id = $1; alter table public.maps enable trigger maps_guard", [m.id]).catch(async () => {
    await db.query('alter table public.maps disable trigger maps_guard'); await db.query("update public.maps set deleted_at = now() - interval '31 days' where id = $1", [m.id]); await db.query('alter table public.maps enable trigger maps_guard');
  });
  assert.equal((await service((q) => one(q, 'select public.service_purge_trash() as n'))).n, 1);
  assert.equal((await db.query('select 1 from public.maps where id = $1', [m.id])).rowCount, 0);
});

test('imported files: only under your own folder, only on your own map', async () => {
  const m = await makeMap('ana', 'files-map-00001', 'With a file'), mb = await makeMap('beto', 'files-map-00002', 'Beto');
  const p = `${U.ana}/${m.id}/schools.csv`;
  await as('ana', async (q) => {
    await q("insert into storage.objects (bucket_id, name) values ('map-files', $1)", [p]);
    await q("insert into public.map_files (map_id, object_path, name, mime, size_bytes, layer_ref) values ($1, $2, 'schools.csv', 'text/csv', 2048, 'imp1')", [m.id, p]);
  });
  await as('beto', async (q) => {
    assert.equal((await q("select * from storage.objects where bucket_id = 'map-files'")).rowCount, 0);
    assert.equal((await q('select * from public.map_files')).rowCount, 0);
    assert.equal((await q('delete from storage.objects where name = $1', [p])).rowCount, 0);
    const tries = [
      ["insert into storage.objects (bucket_id, name) values ('map-files', $1)", [`${U.ana}/${m.id}/evil.csv`], '42501'],
      ["insert into public.map_files (map_id, object_path, name, mime, size_bytes) values ($1, $2, 'a.csv', 'text/csv', 10)", [m.id, `${U.beto}/x/a.csv`], 'PT404'],     // Ana's map
      ["insert into public.map_files (map_id, object_path, name, mime, size_bytes) values ($1, $2, 'a.csv', 'text/csv', 10)", [mb.id, `${U.ana}/x/a.csv`], 'PT422'],    // Ana's folder
      ["insert into public.map_files (map_id, object_path, name, mime, size_bytes) values ($1, $2, 'a.exe', 'application/x-msdownload', 10)", [mb.id, `${U.beto}/x/a.exe`], '23514'],
      ["insert into public.map_files (map_id, object_path, name, mime, size_bytes) values ($1, $2, 'big.csv', 'text/csv', 6000000)", [mb.id, `${U.beto}/x/big.csv`], '23514'],
      ["insert into public.map_files (map_id, owner_id, object_path, name, mime, size_bytes) values ($1, $2, $3, 'a.csv', 'text/csv', 10)", [mb.id, U.ana, `${U.ana}/x/b.csv`], '42501']];
    for (const [sql, args, code] of tries) { await q('savepoint s'); await fails(code, null, q(sql, args)); await q('rollback to s'); }
  });
  // deleting the map queues its file for removal from storage
  await as('ana', async (q) => { await q('select public.map_trash($1)', [m.id]); await q('select public.map_purge($1)', [m.id]); });
  assert.deepEqual((await service((q) => q('select * from public.service_cleanup_queue()'))).rows.map(r => r.service_cleanup_queue), [p]);
  await service((q) => q('select public.service_cleanup_done($1)', [[p]]));
  assert.equal((await service((q) => q('select * from public.service_cleanup_queue()'))).rowCount, 0);
});

test('limits: one map, the number of maps, the storage of an account', async () => {
  await fails('PT413', 'map_too_large', makeMap('beto', 'too-large-00001', 'Big', STATE({ blob: 'x'.repeat(600000) })));
  await fails('23514', null, makeMap('beto', 'bad-title-00001', '   '));
  await fails('23514', null, as('beto', (q) => q("select public.map_create('bad-state-0001', 't', '[1]'::jsonb, 1)")));
  await fails('23514', null, as('beto', (q) => q("select public.map_create('bad-thumb-0001', 't', '{}'::jsonb, 1, '[]'::jsonb, 'javascript:alert(1)')")));
  await admin('carla', (q) => q('select public.admin_set_user_limit($1, 300000, $2)', [U.beto, 'test']));
  await makeMap('beto', 'quota-map-00001', 'Fits', STATE({ blob: 'x'.repeat(200000) }));
  await fails('PT413', 'storage_full', makeMap('beto', 'quota-map-00002', 'Does not fit', STATE({ blob: 'x'.repeat(200000) })));
  await admin('carla', (q) => q('select public.admin_set_user_limit($1, null, null)', [U.beto]));
  await makeMap('beto', 'quota-map-00002', 'Fits now', STATE({ blob: 'x'.repeat(200000) }));
  await as('olga', (q) => q("select public.admin_set_setting('max_maps_per_user', '1')"), { aal2: true });
  await fails('PT413', 'too_many_maps', makeMap('beto', 'quota-map-00003'));
  await admin('olga', (q) => q("select public.admin_set_setting('max_maps_per_user', '500')"));
});

test('settings: validated, split between administrator and owner, and logged', async () => {
  await admin('carla', (q) => q("select public.admin_set_setting('support_contact', $1)", [JSON.stringify('observatory@example.org')]));
  await fails('PT403', 'reauthentication_required', as('carla', (q) => q("select public.admin_set_setting('support_contact', '\"x\"')"), { aal2: true, mfaAge: 1000 }));
  for (const [k, v] of [['registration_open', '"yes"'], ['trash_retention_days', '0'], ['trash_retention_days', '1.5'], ['default_storage_limit_bytes', '10'], ['support_contact', '5']]) await fails('PT422', 'bad_value', admin('olga', (q) => q('select public.admin_set_setting($1, $2)', [k, v])));
  await fails('PT404', 'unknown_setting', admin('olga', (q) => q("select public.admin_set_setting('smtp_password', '\"x\"')")));
  assert.equal((await as(null, (q) => one(q, 'select public.public_settings() as s'))).s.support_contact, 'observatory@example.org');
  const log = (await admin('carla', (q) => q("select * from public.admin_list_audit(null, 'setting.changed', 10, 0)"))).rows;
  assert.ok(log.some(r => r.target_id === 'support_contact' && r.detail.to === 'observatory@example.org'));
});

test('with registration closed, only an invited address can become an account', async () => {
  const hook = (email) => db.query('select public.hook_before_user_created($1) as r', [{ metadata: { name: 'before-user-created' }, user: { email } }]).then(r => r.rows[0].r);
  assert.deepEqual(await hook('anyone@example.org'), {});
  await admin('olga', (q) => q("select public.admin_set_setting('registration_open', 'false')"));
  assert.equal((await hook('anyone@example.org')).error.http_code, 403);
  const inv = (await admin('carla', (q) => one(q, "select public.admin_begin_invite(' Invited@Example.org ') as r"))).r;
  assert.equal(inv.email, 'invited@example.org');
  assert.deepEqual(await hook('Invited@example.org'), {});
  await service((q) => q('select public.service_invitation_result($1, true)', [inv.id]));
  await addUser('invited');
  assert.equal((await db.query('select status from public.invitations where id = $1', [inv.id])).rows[0].status, 'accepted');
  await fails('PT409', 'already_registered', admin('carla', (q) => q("select public.admin_begin_invite('ana@example.org')")));
  await fails('PT422', 'bad_email', admin('carla', (q) => q("select public.admin_begin_invite('not an email')")));
  await admin('olga', (q) => q("select public.admin_set_setting('registration_open', 'true')"));
});

test('invitations are limited to 20 an hour for each administrator', async () => {
  for (let i = 0; i < 19; i++) await admin('carla', (q) => q('select public.admin_begin_invite($1)', [`guest${i}@example.org`]));
  await fails('PT429', 'invite_limit', admin('carla', (q) => q("select public.admin_begin_invite('guest99@example.org')")));
});

test('the server-only functions are closed to signed-in people, administrators included', async () => {
  for (const sql of ["select public.service_audit(null, 'forged', null, null, null, 'ok')", 'select public.service_purge_trash()', 'select * from public.service_cleanup_queue()', 'select * from public.service_pending_deletions()',
    `select public.service_mark_deleting('${U.ana}', null)`, "select private.bootstrap_owner('ana@example.org')", `select public.service_end_sessions('${U.ana}')`, `select public.service_deletion_state('${U.ana}')`, `select * from public.service_user_file_paths('${U.ana}')`, "select public.hook_before_user_created('{}'::jsonb)", "select private.audit('forged', null, null, null)", "select private.setting('support_contact')"]) {
    await fails('42501', null, as('ana', (q) => q(sql)));
    await fails('42501', null, admin('olga', (q) => q(sql)));
  }
});

test('the server asks the database before a privileged action on an account', async () => {
  const ok = (await admin('carla', (q) => one(q, "select public.admin_authorize('user.deleted', $1) as r", [U.dario]))).r;
  assert.equal(ok.target_label, 'dario@example.org'); assert.equal(ok.actor, U.carla);
  await fails('PT403', 'owner_required', admin('carla', (q) => q("select public.admin_authorize('user.deleted', $1)", [U.olga])));
  await fails('PT403', 'owner_required', admin('carla', (q) => q("select public.admin_authorize('user.second_step_reset', $1)", [U.dario])));
  await fails('PT403', 'reauthentication_required', as('carla', (q) => q("select public.admin_authorize('user.deleted', $1)", [U.dario]), { aal2: true, mfaAge: 2000 }));
  await fails('PT422', 'unknown_action', admin('carla', (q) => q("select public.admin_authorize('user.impersonate', $1)", [U.dario])));
});

test("deleting an account removes its maps and files and nobody else's", async () => {
  const m = await makeMap('dario', 'delete-me-00001', 'Mine'), p = `${U.dario}/${m.id}/a.csv`;
  await as('dario', (q) => q("insert into public.map_files (map_id, object_path, name, mime, size_bytes) values ($1, $2, 'a.csv', 'text/csv', 100)", [m.id, p]));
  const anaBefore = (await db.query('select count(*)::int n from public.maps where owner_id = $1', [U.ana])).rows[0].n;
  assert.equal((await as('dario', (q) => one(q, 'select public.request_account_deletion() as r'))).r.status, 'pending');
  assert.equal((await as('dario', (q) => q('select * from public.maps'))).rowCount, 0);   // access ends when the deletion starts
  assert.deepEqual((await service((q) => q('select * from public.service_pending_deletions()'))).rows.map(r => r.user_id), [U.dario]);
  assert.equal((await service((q) => one(q, 'select public.service_deletion_state($1) as r', [U.dario]))).r, 'pending');
  assert.equal((await service((q) => one(q, 'select public.service_deletion_state($1) as r', [U.ana]))).r, null);   // no request on record: the server deletes nothing
  assert.deepEqual((await service((q) => q('select * from public.service_user_file_paths($1)', [U.dario]))).rows.map(r => r.service_user_file_paths), [p]);
  // what the server function does next: remove the files, then the identity; each step is recorded so a failure can be retried
  await service((q) => q("select public.service_deletion_step($1, 'failed', 'storage timed out')", [U.dario]));
  assert.equal((await service((q) => q('select * from public.service_pending_deletions()'))).rows[0].attempts, 1);
  await service((q) => q("select public.service_deletion_step($1, 'files_removed')", [U.dario]));
  await db.query('delete from auth.users where id = $1', [U.dario]);
  await service((q) => q("select public.service_deletion_step($1, 'done')", [U.dario]));
  for (const t of ['profiles where id', 'maps where owner_id', 'map_files where owner_id']) assert.equal((await db.query(`select 1 from public.${t} = $1`, [U.dario])).rowCount, 0, t);
  assert.equal((await db.query('select count(*)::int n from public.maps where owner_id = $1', [U.ana])).rows[0].n, anaBefore);
  assert.equal((await db.query("select status from public.account_deletions where user_id = $1", [U.dario])).rows[0].status, 'done');
  const log = (await admin('carla', (q) => q("select * from public.admin_list_audit(null, 'account.delete_requested', 5, 0)"))).rows;
  assert.equal(log.length, 1);
});

test("ending an account's sessions removes that account's sessions only", async () => {
  await db.query('insert into auth.sessions (user_id) values ($1), ($1), ($2)', [U.ana, U.carla]);
  assert.equal((await service((q) => one(q, 'select public.service_end_sessions($1) as r', [U.ana]))).r, 2);
  assert.equal((await db.query('select count(*)::int n from auth.sessions where user_id = $1', [U.ana])).rows[0].n, 0);
  assert.equal((await db.query('select count(*)::int n from auth.sessions where user_id = $1', [U.carla])).rows[0].n, 1);
});
