-- PR Data Observatory: optional accounts, personal maps and administration (docs/accounts.md).
--
-- What this file creates
--   profiles          one row per account: display name, preferences, and the role and status that only the server can change
--   maps              a person's saved maps: versioned JSON state, a revision number for conflict checks, a trash date
--   map_files         files a person imported into a saved map (the bytes are in the private storage bucket "map-files")
--   app_settings      the few settings administrators can change
--   invitations       invitations sent by administrators
--   audit_log         what administrators and the system did. Rows are added by the server and can never be changed
--   account_deletions the progress of each account deletion, so a failed clean-up can be retried
--
-- Rules that hold everywhere
--   * Identity always comes from the session (auth.uid()). Nothing trusts an owner or a role sent in a request.
--   * A suspended account loses access at once: every rule asks the profile's status, not the role inside an old token.
--   * Administrator and owner actions need a second sign-in step (the token's aal is "aal2"), checked here, in the database.
--   * Helper functions live in the schema "private", which the API does not expose.

create schema if not exists private;
grant usage on schema private to authenticated, service_role;

-- ── Tables ────────────────────────────────────────────────────────────────────────────────────────────────────────────

create table public.profiles (
  id                  uuid primary key references auth.users (id) on delete cascade,
  display_name        text check (display_name is null or char_length(display_name) between 1 and 80),
  organization        text check (organization is null or char_length(organization) between 1 and 120),
  language            text check (language in ('en', 'es')),
  theme               text check (theme in ('light', 'dark', 'system')),
  role                text not null default 'user' check (role in ('user', 'admin', 'owner')),
  status              text not null default 'active' check (status in ('active', 'suspended', 'deleting')),
  storage_limit_bytes bigint check (storage_limit_bytes is null or storage_limit_bytes between 0 and 10737418240),
  created_at          timestamptz not null default now(),
  updated_at          timestamptz not null default now()
);
comment on table public.profiles is 'One row per account. role and status are changed only by the admin functions; a person can edit display_name, organization, language and theme.';

create table public.maps (
  id             uuid primary key default gen_random_uuid(),
  owner_id       uuid not null default auth.uid() references auth.users (id) on delete cascade,
  client_key     text check (client_key is null or char_length(client_key) between 8 and 80),
  title          text not null check (char_length(btrim(title)) between 1 and 120),
  state          jsonb not null check (jsonb_typeof(state) = 'object'),
  schema_version integer not null check (schema_version between 1 and 1000),
  sources        jsonb not null default '[]'::jsonb check (jsonb_typeof(sources) = 'array'),
  thumbnail      text check (thumbnail is null or (char_length(thumbnail) <= 150000 and thumbnail ~ '^data:image/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$')),
  revision       integer not null default 1,
  size_bytes     integer not null default 0,
  created_at     timestamptz not null default now(),
  updated_at     timestamptz not null default now(),
  deleted_at     timestamptz,
  unique (owner_id, client_key)
);
comment on column public.maps.client_key is 'Chosen by the browser for one save attempt or one copied device map. A retry with the same key returns the map already made, so nothing is saved twice.';
comment on column public.maps.sources is 'The datasets and layers the map reads, with the published version each had when the map was saved. A reference, not a copy of the data.';
create index maps_owner_updated on public.maps (owner_id, updated_at desc);
create index maps_trash on public.maps (deleted_at) where deleted_at is not null;

create table public.map_files (
  id          uuid primary key default gen_random_uuid(),
  map_id      uuid not null references public.maps (id) on delete cascade,
  owner_id    uuid not null default auth.uid() references auth.users (id) on delete cascade,
  object_path text not null unique check (char_length(object_path) <= 300),
  name        text not null check (char_length(name) between 1 and 160),
  mime        text not null check (mime in ('application/json', 'application/geo+json', 'text/csv')),
  size_bytes  bigint not null check (size_bytes between 1 and 5242880),
  layer_ref   text check (layer_ref is null or char_length(layer_ref) <= 120),
  created_at  timestamptz not null default now()
);
create index map_files_owner on public.map_files (owner_id);
create index map_files_map on public.map_files (map_id);

create table public.app_settings (
  key        text primary key,
  value      jsonb not null,
  is_public  boolean not null default false,
  owner_only boolean not null default false,
  updated_at timestamptz not null default now(),
  updated_by uuid
);
insert into public.app_settings (key, value, is_public, owner_only) values
  ('registration_open',           'true'::jsonb,      true,  true),
  ('default_storage_limit_bytes', '52428800'::jsonb,  true,  true),   -- 50 MB for each account
  ('max_maps_per_user',           '500'::jsonb,       true,  true),
  ('trash_retention_days',        '30'::jsonb,        true,  false),
  ('support_contact',             '""'::jsonb,        true,  false);

create table public.invitations (
  id         uuid primary key default gen_random_uuid(),
  email      text not null check (email = lower(email) and email ~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' and char_length(email) <= 254),
  invited_by uuid not null,
  status     text not null default 'pending' check (status in ('pending', 'sent', 'failed', 'accepted', 'revoked')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);
create unique index invitations_open on public.invitations (email) where status in ('pending', 'sent');
create index invitations_by on public.invitations (invited_by, created_at desc);

create table public.audit_log (
  id           bigint generated always as identity primary key,
  at           timestamptz not null default now(),
  actor_id     uuid,
  actor_label  text,
  action       text not null,
  target_type  text,
  target_id    text,
  target_label text,
  outcome      text not null default 'ok' check (outcome in ('ok', 'denied', 'failed')),
  reason       text check (reason is null or char_length(reason) <= 500),
  detail       jsonb not null default '{}'::jsonb
);
comment on table public.audit_log is 'Append-only. It never holds sign-in codes, secrets or the content of a map.';
create index audit_at on public.audit_log (at desc);

create table public.account_deletions (
  user_id      uuid primary key,
  requested_at timestamptz not null default now(),
  requested_by uuid,
  status       text not null default 'pending' check (status in ('pending', 'files_removed', 'done', 'failed')),
  attempts     integer not null default 0,
  last_error   text,
  completed_at timestamptz
);

create table private.storage_cleanup (
  object_path text primary key,
  queued_at   timestamptz not null default now(),
  attempts    integer not null default 0,
  last_error  text
);

-- ── Who is asking ─────────────────────────────────────────────────────────────────────────────────────────────────────

create function private.setting(p_key text) returns jsonb language sql stable security definer set search_path = '' as $$
  select value from public.app_settings where key = p_key
$$;

/** The caller's role, or null when there is no session or the account is not active. Read from the profile on every call, never from the token. */
create function private.my_role() returns text language sql stable security definer set search_path = '' as $$
  select p.role from public.profiles p where p.id = (select auth.uid()) and p.status = 'active'
$$;

create function private.is_active() returns boolean language sql stable security definer set search_path = '' as $$
  select private.my_role() is not null
$$;

/** True once this session passed the authenticator-app step. */
create function private.aal2() returns boolean language sql stable set search_path = '' as $$
  select coalesce((select auth.jwt()) ->> 'aal', '') = 'aal2'
$$;

create function private.is_admin() returns boolean language sql stable security definer set search_path = '' as $$
  select coalesce(private.my_role() in ('admin', 'owner'), false) and private.aal2()
$$;

/** True when the authenticator-app step of this session is at most p_seconds old (the token's amr list carries the time of each step). */
create function private.recent_mfa(p_seconds integer) returns boolean language sql stable set search_path = '' as $$
  select exists (
    select 1 from jsonb_array_elements(coalesce((select auth.jwt()) -> 'amr', '[]'::jsonb)) a
    where a ->> 'method' in ('totp', 'mfa/totp') and (a ->> 'timestamp')::bigint >= extract(epoch from now())::bigint - p_seconds
  )
$$;

create function private.audit(p_action text, p_target_type text, p_target_id text, p_target_label text, p_outcome text default 'ok', p_reason text default null, p_detail jsonb default '{}'::jsonb)
returns void language plpgsql security definer set search_path = '' as $$
declare v_actor uuid := (select auth.uid()); v_label text;
begin
  if v_actor is not null then select u.email into v_label from auth.users u where u.id = v_actor; end if;
  insert into public.audit_log (actor_id, actor_label, action, target_type, target_id, target_label, outcome, reason, detail)
  values (v_actor, coalesce(v_label, case when v_actor is null then 'system' end), p_action, p_target_type, p_target_id, p_target_label, p_outcome, nullif(btrim(p_reason), ''), coalesce(p_detail, '{}'::jsonb));
end $$;

/** Stops unless the caller is an active administrator or owner who passed the second step. PT403 makes the API answer 403. */
create function private.require_admin() returns text language plpgsql stable security definer set search_path = '' as $$
declare v_role text := private.my_role();
begin
  if (select auth.uid()) is null then raise exception 'not_signed_in' using errcode = 'PT401'; end if;
  if v_role is null or v_role not in ('admin', 'owner') then raise exception 'not_allowed' using errcode = 'PT403'; end if;
  if not private.aal2() then raise exception 'mfa_required' using errcode = 'PT403', hint = 'mfa'; end if;
  return v_role;
end $$;

create function private.require_owner() returns void language plpgsql stable security definer set search_path = '' as $$
begin
  if private.require_admin() <> 'owner' then raise exception 'owner_required' using errcode = 'PT403'; end if;
end $$;

/** Sensitive changes need the authenticator-app step again if it is older than 15 minutes. */
create function private.require_recent_mfa() returns void language plpgsql stable set search_path = '' as $$
begin
  if not private.recent_mfa(900) then raise exception 'reauthentication_required' using errcode = 'PT403', hint = 'reauth'; end if;
end $$;

create function private.usage_bytes(p_user uuid) returns bigint language sql stable security definer set search_path = '' as $$
  select coalesce((select sum(m.size_bytes + coalesce(char_length(m.thumbnail), 0)) from public.maps m where m.owner_id = p_user), 0)
       + coalesce((select sum(f.size_bytes) from public.map_files f where f.owner_id = p_user), 0)
$$;

create function private.limit_bytes(p_user uuid) returns bigint language sql stable security definer set search_path = '' as $$
  select coalesce((select p.storage_limit_bytes from public.profiles p where p.id = p_user), (private.setting('default_storage_limit_bytes') #>> '{}')::bigint, 52428800)
$$;

-- ── Triggers ──────────────────────────────────────────────────────────────────────────────────────────────────────────

/** A new sign-in identity always starts as an ordinary user. The language chosen on the sign-in screen is kept. */
create function private.on_user_created() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  insert into public.profiles (id, language)
  values (new.id, case when new.raw_user_meta_data ->> 'language' in ('en', 'es') then new.raw_user_meta_data ->> 'language' end)
  on conflict (id) do nothing;
  update public.invitations set status = 'accepted', updated_at = now() where email = lower(new.email) and status in ('pending', 'sent');
  return new;
end $$;
create trigger observatory_user_created after insert on auth.users for each row execute function private.on_user_created();

create function private.profiles_guard() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if tg_op = 'UPDATE' then new.id := old.id; new.created_at := old.created_at; new.updated_at := now(); end if;
  -- the last active owner cannot be removed, suspended or demoted, whoever asks (an administrator, the owner, or a deletion of the identity)
  if old.role = 'owner' and old.status = 'active' and (tg_op = 'DELETE' or new.role <> 'owner' or new.status <> 'active') then
    perform pg_advisory_xact_lock(hashtext('observatory.owners'));
    if not exists (select 1 from public.profiles p where p.role = 'owner' and p.status = 'active' and p.id <> old.id) then
      raise exception 'last_owner' using errcode = 'PT409', hint = 'last_owner';
    end if;
  end if;
  if tg_op = 'DELETE' then return old; end if;
  return new;
end $$;
create trigger profiles_guard before update or delete on public.profiles for each row execute function private.profiles_guard();

create function private.maps_guard() returns trigger language plpgsql security definer set search_path = '' as $$
declare v_max integer; v_count integer; v_used bigint; v_limit bigint;
begin
  new.title := btrim(new.title);
  new.size_bytes := octet_length(new.state::text) + octet_length(new.sources::text);
  if new.size_bytes > 524288 then raise exception 'map_too_large' using errcode = 'PT413'; end if;
  if tg_op = 'INSERT' then
    new.revision := 1; new.created_at := now(); new.updated_at := now(); new.deleted_at := null;
    v_max := coalesce((private.setting('max_maps_per_user') #>> '{}')::integer, 500);
    select count(*) into v_count from public.maps m where m.owner_id = new.owner_id;
    if v_count >= v_max then raise exception 'too_many_maps' using errcode = 'PT413', hint = 'max_maps'; end if;
  else
    new.id := old.id; new.owner_id := old.owner_id; new.created_at := old.created_at; new.client_key := old.client_key;
    new.revision := old.revision + 1;
    -- moving to the trash or back is not an edit: the date people see as "last edited" stays
    if new.deleted_at is not distinct from old.deleted_at then new.updated_at := now(); else new.updated_at := old.updated_at; end if;
  end if;
  if tg_op = 'INSERT' or new.size_bytes > old.size_bytes or coalesce(char_length(new.thumbnail), 0) > coalesce(char_length(old.thumbnail), 0) then
    v_used := private.usage_bytes(new.owner_id) - case when tg_op = 'UPDATE' then old.size_bytes + coalesce(char_length(old.thumbnail), 0) else 0 end;
    v_limit := private.limit_bytes(new.owner_id);
    if v_used + new.size_bytes + coalesce(char_length(new.thumbnail), 0) > v_limit then raise exception 'storage_full' using errcode = 'PT413', hint = 'storage'; end if;
  end if;
  return new;
end $$;
create trigger maps_guard before insert or update on public.maps for each row execute function private.maps_guard();

create function private.map_files_guard() returns trigger language plpgsql security definer set search_path = '' as $$
begin
  if tg_op = 'DELETE' then
    insert into private.storage_cleanup (object_path) values (old.object_path) on conflict do nothing;
    return old;
  end if;
  if new.object_path not like new.owner_id::text || '/%' or new.object_path like '%..%' then raise exception 'bad_path' using errcode = 'PT422'; end if;
  if not exists (select 1 from public.maps m where m.id = new.map_id and m.owner_id = new.owner_id) then raise exception 'not_found' using errcode = 'PT404'; end if;
  if private.usage_bytes(new.owner_id) + new.size_bytes > private.limit_bytes(new.owner_id) then raise exception 'storage_full' using errcode = 'PT413', hint = 'storage'; end if;
  return new;
end $$;
create trigger map_files_guard before insert or delete on public.map_files for each row execute function private.map_files_guard();

create function private.audit_frozen() returns trigger language plpgsql set search_path = '' as $$
begin
  raise exception 'audit_log_is_append_only' using errcode = 'PT403';
end $$;
create trigger audit_frozen before update or delete on public.audit_log for each row execute function private.audit_frozen();
create trigger audit_frozen_truncate before truncate on public.audit_log for each statement execute function private.audit_frozen();

-- ── Row-level security ────────────────────────────────────────────────────────────────────────────────────────────────

alter table public.profiles          enable row level security;
alter table public.maps              enable row level security;
alter table public.map_files         enable row level security;
alter table public.app_settings      enable row level security;
alter table public.invitations       enable row level security;
alter table public.audit_log         enable row level security;
alter table public.account_deletions enable row level security;
alter table private.storage_cleanup  enable row level security;

-- Supabase gives the API roles every privilege on new tables in "public". Take them back, then grant only what each rule below needs.
revoke all on public.profiles, public.maps, public.map_files, public.app_settings, public.invitations, public.audit_log, public.account_deletions from anon, authenticated;
revoke all on private.storage_cleanup from anon, authenticated;

-- A person reads their own profile (also when suspended, so the page can say so) and edits four columns of it. Role and status are not among them.
grant select on public.profiles to authenticated;
grant update (display_name, organization, language, theme) on public.profiles to authenticated;
create policy profiles_read_own on public.profiles for select to authenticated using (id = (select auth.uid()));
create policy profiles_edit_own on public.profiles for update to authenticated using (id = (select auth.uid()) and (select private.is_active())) with check (id = (select auth.uid()));

-- A person's maps are theirs alone. The owner column is never taken from the request: it defaults to the session and cannot be updated.
grant select, delete on public.maps to authenticated;
grant insert (client_key, title, state, schema_version, sources, thumbnail) on public.maps to authenticated;
grant update (title, state, schema_version, sources, thumbnail, deleted_at) on public.maps to authenticated;
create policy maps_read_own   on public.maps for select to authenticated using (owner_id = (select auth.uid()) and (select private.is_active()));
create policy maps_add_own    on public.maps for insert to authenticated with check (owner_id = (select auth.uid()) and (select private.is_active()));
create policy maps_edit_own   on public.maps for update to authenticated using (owner_id = (select auth.uid()) and (select private.is_active())) with check (owner_id = (select auth.uid()));
create policy maps_delete_own on public.maps for delete to authenticated using (owner_id = (select auth.uid()) and (select private.is_active()));

grant select, delete on public.map_files to authenticated;
grant insert (map_id, object_path, name, mime, size_bytes, layer_ref) on public.map_files to authenticated;
create policy files_read_own   on public.map_files for select to authenticated using (owner_id = (select auth.uid()) and (select private.is_active()));
create policy files_add_own    on public.map_files for insert to authenticated with check (owner_id = (select auth.uid()) and (select private.is_active()));
create policy files_delete_own on public.map_files for delete to authenticated using (owner_id = (select auth.uid()) and (select private.is_active()));

-- The log is read by administrators who passed the second step. Nobody has a rule to add, change or remove a row: only the functions below write.
grant select on public.audit_log to authenticated;
create policy audit_read_admin on public.audit_log for select to authenticated using ((select private.is_admin()));

-- app_settings, invitations and account_deletions have no rule for the API roles: they are reached only through the functions below.

-- ── The private file bucket ───────────────────────────────────────────────────────────────────────────────────────────

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('map-files', 'map-files', false, 5242880, array['application/json', 'application/geo+json', 'text/csv'])
on conflict (id) do update set public = false, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

-- A file's path starts with its owner's id: <user id>/<map id>/<file id>.<ext>. A person reaches only paths under their own id.
create policy map_files_read   on storage.objects for select to authenticated using (bucket_id = 'map-files' and (storage.foldername(name))[1] = (select auth.uid())::text and (select private.is_active()));
create policy map_files_add    on storage.objects for insert to authenticated with check (bucket_id = 'map-files' and (storage.foldername(name))[1] = (select auth.uid())::text and (select private.is_active()));
create policy map_files_remove on storage.objects for delete to authenticated using (bucket_id = 'map-files' and (storage.foldername(name))[1] = (select auth.uid())::text and (select private.is_active()));

-- ── Functions for a signed-in person ──────────────────────────────────────────────────────────────────────────────────

/** What the sign-in screen needs before anyone is signed in. No secrets. */
create function public.public_settings() returns jsonb language sql stable security definer set search_path = '' as $$
  select coalesce(jsonb_object_agg(key, value), '{}'::jsonb) from public.app_settings where is_public
$$;

/** The account page in one call: the profile, what is used, the limits. */
create function public.my_account() returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare v_id uuid := (select auth.uid()); v_out jsonb;
begin
  if v_id is null then raise exception 'not_signed_in' using errcode = 'PT401'; end if;
  select jsonb_build_object(
    'id', p.id, 'display_name', p.display_name, 'organization', p.organization, 'language', p.language, 'theme', p.theme,
    'role', p.role, 'status', p.status, 'created_at', p.created_at,
    'mfa_verified', private.aal2(),
    'usage_bytes', private.usage_bytes(p.id), 'limit_bytes', private.limit_bytes(p.id),
    'maps', (select count(*) from public.maps m where m.owner_id = p.id and m.deleted_at is null),
    'trash', (select count(*) from public.maps m where m.owner_id = p.id and m.deleted_at is not null),
    'files', (select count(*) from public.map_files f where f.owner_id = p.id),
    'settings', public.public_settings())
  into v_out from public.profiles p where p.id = v_id;
  if v_out is null then raise exception 'no_profile' using errcode = 'PT404'; end if;
  return v_out;
end $$;

/** Saves a new map once. The same client_key from the same person returns the map already made ("created": false), so a retry adds nothing. */
create function public.map_create(p_client_key text, p_title text, p_state jsonb, p_schema_version integer, p_sources jsonb default '[]'::jsonb, p_thumbnail text default null)
returns jsonb language plpgsql security invoker set search_path = '' as $$
declare v_row public.maps; v_made boolean := true;
begin
  if (select auth.uid()) is null then raise exception 'not_signed_in' using errcode = 'PT401'; end if;
  if not private.is_active() then raise exception 'account_not_active' using errcode = 'PT403', hint = 'suspended'; end if;
  insert into public.maps (client_key, title, state, schema_version, sources, thumbnail)
  values (p_client_key, p_title, p_state, p_schema_version, coalesce(p_sources, '[]'::jsonb), p_thumbnail)
  on conflict (owner_id, client_key) do nothing
  returning * into v_row;
  if v_row.id is null then
    v_made := false;
    select * into v_row from public.maps m where m.owner_id = (select auth.uid()) and m.client_key = p_client_key;
  end if;
  return jsonb_build_object('id', v_row.id, 'revision', v_row.revision, 'title', v_row.title, 'updated_at', v_row.updated_at, 'created', v_made);
end $$;

/** Saves an edit only if the map is still at the revision this browser last saw. Otherwise PT409, with the newer revision in the detail. */
create function public.map_save(p_id uuid, p_expected_revision integer, p_state jsonb, p_schema_version integer, p_sources jsonb default null, p_thumbnail text default null, p_title text default null)
returns jsonb language plpgsql security invoker set search_path = '' as $$
declare v_row public.maps; v_now public.maps;
begin
  if (select auth.uid()) is null then raise exception 'not_signed_in' using errcode = 'PT401'; end if;
  if not private.is_active() then raise exception 'account_not_active' using errcode = 'PT403', hint = 'suspended'; end if;
  update public.maps m set state = p_state, schema_version = p_schema_version, sources = coalesce(p_sources, m.sources),
         thumbnail = coalesce(p_thumbnail, m.thumbnail), title = coalesce(p_title, m.title)
   where m.id = p_id and m.revision = p_expected_revision and m.deleted_at is null
  returning * into v_row;
  if v_row.id is null then
    select * into v_now from public.maps m where m.id = p_id;   -- row-level security hides another person's map: it reads as not found
    if v_now.id is null then raise exception 'not_found' using errcode = 'PT404'; end if;
    if v_now.deleted_at is not null then raise exception 'in_trash' using errcode = 'PT409', hint = 'trash'; end if;
    raise exception 'revision_conflict' using errcode = 'PT409', hint = 'conflict', detail = jsonb_build_object('revision', v_now.revision, 'updated_at', v_now.updated_at)::text;
  end if;
  return jsonb_build_object('id', v_row.id, 'revision', v_row.revision, 'title', v_row.title, 'updated_at', v_row.updated_at);
end $$;

create function public.map_rename(p_id uuid, p_title text) returns jsonb language plpgsql security invoker set search_path = '' as $$
declare v_row public.maps;
begin
  update public.maps m set title = p_title where m.id = p_id returning * into v_row;
  if v_row.id is null then raise exception 'not_found' using errcode = 'PT404'; end if;
  return jsonb_build_object('id', v_row.id, 'revision', v_row.revision, 'title', v_row.title, 'updated_at', v_row.updated_at);
end $$;

create function public.map_trash(p_id uuid, p_restore boolean default false) returns jsonb language plpgsql security invoker set search_path = '' as $$
declare v_row public.maps;
begin
  update public.maps m set deleted_at = case when p_restore then null else now() end where m.id = p_id returning * into v_row;
  if v_row.id is null then raise exception 'not_found' using errcode = 'PT404'; end if;
  return jsonb_build_object('id', v_row.id, 'revision', v_row.revision, 'deleted_at', v_row.deleted_at);
end $$;

/** Removes a map for good. Only from the trash, so one click can never lose a map. */
create function public.map_purge(p_id uuid) returns void language plpgsql security invoker set search_path = '' as $$
declare v_id uuid;
begin
  delete from public.maps m where m.id = p_id and m.deleted_at is not null returning m.id into v_id;
  if v_id is null then raise exception 'not_in_trash' using errcode = 'PT404'; end if;
end $$;

/** A copy of one of the caller's maps. Imported files are copied by the browser afterwards, through storage, so their rules apply. */
create function public.map_duplicate(p_id uuid, p_title text, p_client_key text) returns jsonb language plpgsql security invoker set search_path = '' as $$
declare v_src public.maps;
begin
  select * into v_src from public.maps m where m.id = p_id and m.deleted_at is null;
  if v_src.id is null then raise exception 'not_found' using errcode = 'PT404'; end if;
  return public.map_create(p_client_key, p_title, v_src.state, v_src.schema_version, v_src.sources, v_src.thumbnail);
end $$;

/** Starts the deletion of the caller's own account. The clean-up of files and of the sign-in identity is done by the server function "account" and can be retried. */
create function public.request_account_deletion() returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_id uuid := (select auth.uid());
begin
  if v_id is null then raise exception 'not_signed_in' using errcode = 'PT401'; end if;
  if not private.recent_mfa(900) and exists (select 1 from public.profiles p where p.id = v_id and p.role in ('admin', 'owner')) then
    raise exception 'reauthentication_required' using errcode = 'PT403', hint = 'reauth';
  end if;
  update public.profiles set status = 'deleting' where id = v_id;   -- stops here with last_owner when the caller is the only owner
  insert into public.account_deletions (user_id, requested_by) values (v_id, v_id) on conflict (user_id) do update set status = 'pending', last_error = null;
  perform private.audit('account.delete_requested', 'user', v_id::text, null, 'ok', 'requested by the account holder');
  return jsonb_build_object('status', 'pending');
end $$;

-- ── Functions for administrators ──────────────────────────────────────────────────────────────────────────────────────

create function public.admin_overview() returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  perform private.require_admin();
  return jsonb_build_object(
    'generated_at', now(),
    'users', (select count(*) from public.profiles),
    'by_status', (select coalesce(jsonb_object_agg(status, n), '{}'::jsonb) from (select status, count(*) n from public.profiles group by status) s),
    'by_role', (select coalesce(jsonb_object_agg(role, n), '{}'::jsonb) from (select role, count(*) n from public.profiles group by role) s),
    'maps', (select count(*) from public.maps where deleted_at is null),
    'maps_in_trash', (select count(*) from public.maps where deleted_at is not null),
    'map_bytes', (select coalesce(sum(size_bytes), 0) from public.maps),
    'files', (select count(*) from public.map_files),
    'file_bytes', (select coalesce(sum(size_bytes), 0) from public.map_files),
    'invitations_open', (select count(*) from public.invitations where status in ('pending', 'sent')),
    'deletions_waiting', (select count(*) from public.account_deletions where status in ('pending', 'files_removed', 'failed')),
    'files_waiting_cleanup', (select count(*) from private.storage_cleanup),
    'settings', public.public_settings());
end $$;

create function public.admin_list_users(p_search text default null, p_status text default null, p_role text default null, p_limit integer default 25, p_offset integer default 0)
returns table (id uuid, email text, display_name text, organization text, role text, status text, created_at timestamptz, last_sign_in_at timestamptz, map_count bigint, total bigint)
language plpgsql stable security definer set search_path = '' as $$
declare v_q text := nullif(btrim(coalesce(p_search, '')), '');
begin
  perform private.require_admin();
  return query
    select p.id, u.email::text, p.display_name, p.organization, p.role, p.status, p.created_at, u.last_sign_in_at,
           (select count(*) from public.maps m where m.owner_id = p.id and m.deleted_at is null), count(*) over ()
      from public.profiles p join auth.users u on u.id = p.id
     where (v_q is null or position(lower(v_q) in lower(u.email::text)) > 0 or position(lower(v_q) in lower(coalesce(p.display_name, ''))) > 0)
       and (p_status is null or p.status = p_status) and (p_role is null or p.role = p_role)
     order by p.created_at desc, p.id
     limit least(greatest(coalesce(p_limit, 25), 1), 100) offset greatest(coalesce(p_offset, 0), 0);
end $$;

create function public.admin_get_user(p_id uuid) returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare v_out jsonb;
begin
  perform private.require_admin();
  select jsonb_build_object(
    'id', p.id, 'email', u.email, 'display_name', p.display_name, 'organization', p.organization, 'role', p.role, 'status', p.status,
    'language', p.language, 'created_at', p.created_at, 'last_sign_in_at', u.last_sign_in_at,
    'maps', (select count(*) from public.maps m where m.owner_id = p.id and m.deleted_at is null),
    'maps_in_trash', (select count(*) from public.maps m where m.owner_id = p.id and m.deleted_at is not null),
    'files', (select count(*) from public.map_files f where f.owner_id = p.id),
    'usage_bytes', private.usage_bytes(p.id), 'limit_bytes', private.limit_bytes(p.id), 'own_limit', p.storage_limit_bytes is not null,
    'second_step_set_up', exists (select 1 from auth.mfa_factors f where f.user_id = p.id and f.status = 'verified'),
    'is_self', p.id = (select auth.uid()))
  into v_out from public.profiles p join auth.users u on u.id = p.id where p.id = p_id;
  if v_out is null then raise exception 'not_found' using errcode = 'PT404'; end if;
  return v_out;
end $$;

/** May the caller act on this account? An administrator acts on ordinary users only; an owner on anyone but themselves. */
create function private.require_can_manage(p_target uuid) returns public.profiles language plpgsql stable security definer set search_path = '' as $$
declare v_me text := private.require_admin(); v_t public.profiles;
begin
  select * into v_t from public.profiles p where p.id = p_target;
  if v_t.id is null then raise exception 'not_found' using errcode = 'PT404'; end if;
  if v_t.id = (select auth.uid()) then raise exception 'not_on_yourself' using errcode = 'PT403', hint = 'self'; end if;
  if v_me <> 'owner' and v_t.role <> 'user' then raise exception 'owner_required' using errcode = 'PT403'; end if;
  return v_t;
end $$;

create function public.admin_set_status(p_id uuid, p_status text, p_reason text default null) returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_t public.profiles; v_label text;
begin
  v_t := private.require_can_manage(p_id);
  if p_status not in ('active', 'suspended') then raise exception 'bad_status' using errcode = 'PT422'; end if;
  if p_status = 'suspended' and nullif(btrim(coalesce(p_reason, '')), '') is null then raise exception 'reason_required' using errcode = 'PT422', hint = 'reason'; end if;
  if v_t.status = 'deleting' then raise exception 'being_deleted' using errcode = 'PT409'; end if;
  select u.email into v_label from auth.users u where u.id = p_id;
  update public.profiles set status = p_status where id = p_id;
  perform private.audit(case when p_status = 'suspended' then 'user.suspended' else 'user.reactivated' end, 'user', p_id::text, v_label, 'ok', p_reason, jsonb_build_object('from', v_t.status, 'to', p_status));
  return jsonb_build_object('id', p_id, 'status', p_status);
end $$;

create function public.admin_set_role(p_id uuid, p_role text, p_reason text default null) returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_t public.profiles; v_label text;
begin
  perform private.require_owner();
  perform private.require_recent_mfa();
  if p_role not in ('user', 'admin', 'owner') then raise exception 'bad_role' using errcode = 'PT422'; end if;
  select * into v_t from public.profiles p where p.id = p_id;
  if v_t.id is null then raise exception 'not_found' using errcode = 'PT404'; end if;
  if nullif(btrim(coalesce(p_reason, '')), '') is null then raise exception 'reason_required' using errcode = 'PT422', hint = 'reason'; end if;
  select u.email into v_label from auth.users u where u.id = p_id;
  update public.profiles set role = p_role where id = p_id;   -- the trigger stops the demotion of the last active owner
  perform private.audit('user.role_changed', 'user', p_id::text, v_label, 'ok', p_reason, jsonb_build_object('from', v_t.role, 'to', p_role));
  return jsonb_build_object('id', p_id, 'role', p_role);
end $$;

create function public.admin_set_user_limit(p_id uuid, p_bytes bigint, p_reason text default null) returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_t public.profiles; v_label text;
begin
  v_t := private.require_can_manage(p_id);
  if p_bytes is not null and (p_bytes < 0 or p_bytes > 10737418240) then raise exception 'bad_value' using errcode = 'PT422'; end if;
  select u.email into v_label from auth.users u where u.id = p_id;
  update public.profiles set storage_limit_bytes = p_bytes where id = p_id;
  perform private.audit('user.storage_limit_changed', 'user', p_id::text, v_label, 'ok', p_reason, jsonb_build_object('from', v_t.storage_limit_bytes, 'to', p_bytes));
  return jsonb_build_object('id', p_id, 'storage_limit_bytes', p_bytes);
end $$;

/** Maps for support: who owns each, its size and dates. Never the content. */
create function public.admin_list_maps(p_search text default null, p_trash boolean default null, p_limit integer default 25, p_offset integer default 0)
returns table (id uuid, title text, owner_id uuid, owner_email text, size_bytes integer, file_count bigint, file_bytes bigint, created_at timestamptz, updated_at timestamptz, deleted_at timestamptz, total bigint)
language plpgsql stable security definer set search_path = '' as $$
declare v_q text := nullif(btrim(coalesce(p_search, '')), '');
begin
  perform private.require_admin();
  return query
    select m.id, m.title, m.owner_id, u.email::text, m.size_bytes,
           (select count(*) from public.map_files f where f.map_id = m.id), (select coalesce(sum(f.size_bytes), 0)::bigint from public.map_files f where f.map_id = m.id),
           m.created_at, m.updated_at, m.deleted_at, count(*) over ()
      from public.maps m join auth.users u on u.id = m.owner_id
     where (v_q is null or position(lower(v_q) in lower(u.email::text)) > 0 or position(lower(v_q) in lower(m.title)) > 0)
       and (p_trash is null or (m.deleted_at is not null) = p_trash)
     order by m.updated_at desc, m.id
     limit least(greatest(coalesce(p_limit, 25), 1), 100) offset greatest(coalesce(p_offset, 0), 0);
end $$;

/** Moves someone's map to the trash, or back. Owners only, with a reason, and logged. The map's content is not read. */
create function public.admin_trash_map(p_id uuid, p_restore boolean, p_reason text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_m public.maps; v_label text;
begin
  perform private.require_owner();
  if nullif(btrim(coalesce(p_reason, '')), '') is null then raise exception 'reason_required' using errcode = 'PT422', hint = 'reason'; end if;
  select * into v_m from public.maps m where m.id = p_id;
  if v_m.id is null then raise exception 'not_found' using errcode = 'PT404'; end if;
  select u.email into v_label from auth.users u where u.id = v_m.owner_id;
  update public.maps set deleted_at = case when p_restore then null else now() end where id = p_id;
  perform private.audit(case when p_restore then 'map.restored_by_admin' else 'map.trashed_by_admin' end, 'map', p_id::text, v_label, 'ok', p_reason, jsonb_build_object('title', v_m.title));
  return jsonb_build_object('id', p_id, 'restored', p_restore);
end $$;

create function public.admin_list_audit(p_search text default null, p_action text default null, p_limit integer default 50, p_offset integer default 0)
returns table (id bigint, at timestamptz, actor_label text, action text, target_type text, target_id text, target_label text, outcome text, reason text, detail jsonb, total bigint)
language plpgsql stable security definer set search_path = '' as $$
declare v_q text := nullif(btrim(coalesce(p_search, '')), '');
begin
  perform private.require_admin();
  return query
    select a.id, a.at, a.actor_label, a.action, a.target_type, a.target_id, a.target_label, a.outcome, a.reason, a.detail, count(*) over ()
      from public.audit_log a
     where (v_q is null or position(lower(v_q) in lower(coalesce(a.actor_label, '') || ' ' || coalesce(a.target_label, '') || ' ' || a.action)) > 0)
       and (p_action is null or a.action = p_action)
     order by a.at desc, a.id desc
     limit least(greatest(coalesce(p_limit, 50), 1), 200) offset greatest(coalesce(p_offset, 0), 0);
end $$;

create function public.admin_get_settings() returns jsonb language plpgsql stable security definer set search_path = '' as $$
begin
  perform private.require_admin();
  return (select jsonb_object_agg(s.key, jsonb_build_object('value', s.value, 'owner_only', s.owner_only, 'updated_at', s.updated_at)) from public.app_settings s);
end $$;

create function public.admin_set_setting(p_key text, p_value jsonb) returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_me text := private.require_admin(); v_s public.app_settings; v_n numeric;
begin
  perform private.require_recent_mfa();
  select * into v_s from public.app_settings s where s.key = p_key;
  if v_s.key is null then raise exception 'unknown_setting' using errcode = 'PT404'; end if;
  if v_s.owner_only and v_me <> 'owner' then raise exception 'owner_required' using errcode = 'PT403'; end if;
  if p_key = 'registration_open' then
    if jsonb_typeof(p_value) <> 'boolean' then raise exception 'bad_value' using errcode = 'PT422'; end if;
  elsif p_key in ('default_storage_limit_bytes', 'max_maps_per_user', 'trash_retention_days') then
    if jsonb_typeof(p_value) <> 'number' then raise exception 'bad_value' using errcode = 'PT422'; end if;
    v_n := (p_value #>> '{}')::numeric;
    if v_n <> trunc(v_n) or (p_key = 'default_storage_limit_bytes' and v_n not between 1048576 and 10737418240)
       or (p_key = 'max_maps_per_user' and v_n not between 1 and 5000) or (p_key = 'trash_retention_days' and v_n not between 1 and 365) then
      raise exception 'bad_value' using errcode = 'PT422';
    end if;
  elsif p_key = 'support_contact' then
    if jsonb_typeof(p_value) <> 'string' or char_length(p_value #>> '{}') > 200 then raise exception 'bad_value' using errcode = 'PT422'; end if;
  end if;
  update public.app_settings set value = p_value, updated_at = now(), updated_by = (select auth.uid()) where key = p_key;
  perform private.audit('setting.changed', 'setting', p_key, p_key, 'ok', null, jsonb_build_object('from', v_s.value, 'to', p_value));
  return jsonb_build_object('key', p_key, 'value', p_value);
end $$;

/** Step 1 of an invitation: the permission check, the hourly limit and the record. The server function "admin" then sends the email with the provider. */
create function public.admin_begin_invite(p_email text) returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_email text := lower(btrim(coalesce(p_email, ''))); v_id uuid; v_recent integer;
begin
  perform private.require_admin();
  if v_email !~ '^[^@\s]+@[^@\s]+\.[^@\s]+$' or char_length(v_email) > 254 then raise exception 'bad_email' using errcode = 'PT422'; end if;
  if exists (select 1 from auth.users u where lower(u.email::text) = v_email) then raise exception 'already_registered' using errcode = 'PT409', hint = 'exists'; end if;
  select count(*) into v_recent from public.invitations i where i.invited_by = (select auth.uid()) and i.created_at > now() - interval '1 hour';
  if v_recent >= 20 then
    perform private.audit('user.invited', 'invitation', null, v_email, 'denied', 'hourly limit reached');
    raise exception 'invite_limit' using errcode = 'PT429', hint = 'limit';
  end if;
  update public.invitations set status = 'revoked', updated_at = now() where email = v_email and status in ('pending', 'sent', 'failed');
  insert into public.invitations (email, invited_by) values (v_email, (select auth.uid())) returning id into v_id;
  return jsonb_build_object('id', v_id, 'email', v_email);
end $$;

/** The permission check the server function "admin" makes, as the calling administrator, before it uses its own privileged key. */
create function public.admin_authorize(p_action text, p_target uuid) returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_t public.profiles; v_label text;
begin
  if p_action not in ('user.sessions_revoked', 'user.deleted', 'user.second_step_reset') then raise exception 'unknown_action' using errcode = 'PT422'; end if;
  v_t := private.require_can_manage(p_target);
  if p_action in ('user.deleted', 'user.second_step_reset') then perform private.require_recent_mfa(); end if;
  if p_action = 'user.second_step_reset' then perform private.require_owner(); end if;
  select u.email into v_label from auth.users u where u.id = p_target;
  return jsonb_build_object('ok', true, 'actor', (select auth.uid()), 'target', p_target, 'target_label', v_label, 'target_role', v_t.role);
end $$;

-- ── The first owner ───────────────────────────────────────────────────────────────────────────────────────────────────
/**
 * Makes one existing account the first owner. It is the only way an owner comes to exist without another owner, and it is closed
 * to the API: it is in a schema the API does not expose and no API role may run it, so it is run by hand in the database console
 * by whoever administers the Supabase project (docs/accounts.md). It refuses once any owner exists, and it is logged.
 */
create function private.bootstrap_owner(p_email text) returns text language plpgsql security definer set search_path = '' as $$
declare v_id uuid; v_email text := lower(btrim(coalesce(p_email, '')));
begin
  if session_user in ('authenticator', 'anon', 'authenticated', 'service_role') then raise exception 'not_allowed' using errcode = 'PT403'; end if;
  perform pg_advisory_xact_lock(hashtext('obs.owner'));
  if exists (select 1 from public.profiles where role = 'owner') then raise exception 'An owner already exists. Owners are named by another owner, in Administration.'; end if;
  select u.id into v_id from auth.users u where lower(u.email::text) = v_email;
  if v_id is null then raise exception 'No account has the address %. That person signs in to the site once first.', v_email; end if;
  if not exists (select 1 from public.profiles where id = v_id and status = 'active') then raise exception 'That account is not active.'; end if;
  update public.profiles set role = 'owner' where id = v_id;
  insert into public.audit_log (actor_id, actor_label, action, target_type, target_id, target_label, outcome, reason)
  values (null, 'database console', 'owner.bootstrapped', 'user', v_id::text, v_email, 'ok', 'first owner set by hand');
  return 'The first owner is ' || v_email || '. They set up an authenticator app the first time they open Administration.';
end $$;

-- ── Functions for the server only (the privileged key) ────────────────────────────────────────────────────────────────

create function public.service_audit(p_actor uuid, p_action text, p_target_type text, p_target_id text, p_target_label text, p_outcome text, p_reason text default null, p_detail jsonb default '{}'::jsonb)
returns void language plpgsql security definer set search_path = '' as $$
declare v_label text;
begin
  if p_actor is not null then select u.email into v_label from auth.users u where u.id = p_actor; end if;
  insert into public.audit_log (actor_id, actor_label, action, target_type, target_id, target_label, outcome, reason, detail)
  values (p_actor, coalesce(v_label, 'system'), p_action, p_target_type, p_target_id, p_target_label, p_outcome, nullif(btrim(p_reason), ''), coalesce(p_detail, '{}'::jsonb));
end $$;

create function public.service_invitation_result(p_id uuid, p_sent boolean) returns void language sql security definer set search_path = '' as $$
  update public.invitations set status = case when p_sent then 'sent' else 'failed' end, updated_at = now() where id = p_id and status = 'pending'
$$;

/** Marks an account for deletion on an administrator's request. The trigger stops it for the last owner. */
create function public.service_mark_deleting(p_user uuid, p_by uuid) returns void language plpgsql security definer set search_path = '' as $$
begin
  update public.profiles set status = 'deleting' where id = p_user;
  insert into public.account_deletions (user_id, requested_by) values (p_user, p_by) on conflict (user_id) do update set status = 'pending', last_error = null;
end $$;

create function public.service_deletion_step(p_user uuid, p_status text, p_error text default null) returns void language sql security definer set search_path = '' as $$
  update public.account_deletions set status = p_status, attempts = attempts + 1, last_error = left(p_error, 500), completed_at = case when p_status = 'done' then now() end where user_id = p_user
$$;

create function public.service_pending_deletions() returns table (user_id uuid, status text, attempts integer) language sql stable security definer set search_path = '' as $$
  select d.user_id, d.status, d.attempts from public.account_deletions d where d.status in ('pending', 'files_removed', 'failed') order by d.requested_at limit 50
$$;

/** The state of one account's deletion, or null when none was asked for. The server functions delete nothing without it. */
create function public.service_deletion_state(p_user uuid) returns text language sql stable security definer set search_path = '' as $$
  select d.status from public.account_deletions d where d.user_id = p_user
$$;

/** Ends every session of one account: no session can be renewed after this. A token already issued lasts until it expires (an hour at most). */
create function public.service_end_sessions(p_user uuid) returns integer language plpgsql security definer set search_path = '' as $$
declare v_n integer;
begin
  with gone as (delete from auth.sessions s where s.user_id = p_user returning 1) select count(*) into v_n from gone;
  return v_n;
end $$;

create function public.service_user_file_paths(p_user uuid) returns setof text language sql stable security definer set search_path = '' as $$
  select f.object_path from public.map_files f where f.owner_id = p_user
$$;

create function public.service_cleanup_queue(p_limit integer default 200) returns setof text language sql stable security definer set search_path = '' as $$
  select c.object_path from private.storage_cleanup c order by c.queued_at limit least(greatest(p_limit, 1), 1000)
$$;

create function public.service_cleanup_done(p_paths text[], p_error text default null) returns void language plpgsql security definer set search_path = '' as $$
begin
  if p_error is null then delete from private.storage_cleanup where object_path = any (p_paths);
  else update private.storage_cleanup set attempts = attempts + 1, last_error = left(p_error, 500) where object_path = any (p_paths); end if;
end $$;

/** Empties the trash of maps older than the retention setting. Run every day by the scheduler (docs/accounts.md). Returns how many were removed. */
create function public.service_purge_trash() returns integer language plpgsql security definer set search_path = '' as $$
declare v_days integer := coalesce((private.setting('trash_retention_days') #>> '{}')::integer, 30); v_n integer;
begin
  with gone as (delete from public.maps m where m.deleted_at is not null and m.deleted_at < now() - make_interval(days => v_days) returning 1)
  select count(*) into v_n from gone;
  if v_n > 0 then perform private.audit('trash.emptied', 'system', null, null, 'ok', null, jsonb_build_object('maps', v_n, 'older_than_days', v_days)); end if;
  return v_n;
end $$;

/** Auth hook "before user created": with registration closed, only an invited address can become an account. */
create function public.hook_before_user_created(event jsonb) returns jsonb language plpgsql security definer set search_path = '' as $$
declare v_email text := lower(coalesce(event -> 'user' ->> 'email', ''));
begin
  if coalesce((private.setting('registration_open') #>> '{}')::boolean, true) then return '{}'::jsonb; end if;
  if exists (select 1 from public.invitations i where i.email = v_email and i.status in ('pending', 'sent')) then return '{}'::jsonb; end if;
  return jsonb_build_object('error', jsonb_build_object('http_code', 403, 'message', 'registration_closed'));
end $$;

-- ── Who may call what ─────────────────────────────────────────────────────────────────────────────────────────────────
-- Functions are callable by everyone unless that is taken back. Take it back for all of them, then grant by name.

do $$
declare f record;
begin
  for f in select p.oid::regprocedure as sig from pg_proc p join pg_namespace n on n.oid = p.pronamespace
            where n.nspname in ('public', 'private') and (p.proname ~ '^(map_|admin_|service_|hook_|my_account|public_settings|request_account_deletion)' or n.nspname = 'private')
  loop
    execute format('revoke all on function %s from public, anon, authenticated', f.sig);
  end loop;
end $$;

grant execute on function public.public_settings() to anon, authenticated, service_role;
grant execute on function public.my_account(), public.request_account_deletion() to authenticated;
grant execute on function public.map_create(text, text, jsonb, integer, jsonb, text), public.map_save(uuid, integer, jsonb, integer, jsonb, text, text), public.map_rename(uuid, text),
  public.map_trash(uuid, boolean), public.map_purge(uuid), public.map_duplicate(uuid, text, text) to authenticated;
grant execute on function public.admin_overview(), public.admin_list_users(text, text, text, integer, integer), public.admin_get_user(uuid), public.admin_set_status(uuid, text, text),
  public.admin_set_role(uuid, text, text), public.admin_set_user_limit(uuid, bigint, text), public.admin_list_maps(text, boolean, integer, integer), public.admin_trash_map(uuid, boolean, text),
  public.admin_list_audit(text, text, integer, integer), public.admin_get_settings(), public.admin_set_setting(text, jsonb), public.admin_begin_invite(text), public.admin_authorize(text, uuid) to authenticated;
grant execute on function public.service_audit(uuid, text, text, text, text, text, text, jsonb), public.service_invitation_result(uuid, boolean), public.service_mark_deleting(uuid, uuid),
  public.service_deletion_step(uuid, text, text), public.service_deletion_state(uuid), public.service_end_sessions(uuid), public.service_pending_deletions(), public.service_user_file_paths(uuid), public.service_cleanup_queue(integer),
  public.service_cleanup_done(text[], text), public.service_purge_trash() to service_role;
grant usage on schema public to supabase_auth_admin;
grant execute on function public.hook_before_user_created(jsonb) to supabase_auth_admin;
-- the helpers that the row-level rules and the invoker functions call as the signed-in person
grant execute on function private.my_role(), private.is_active(), private.aal2(), private.is_admin(), private.recent_mfa(integer) to authenticated, service_role;
