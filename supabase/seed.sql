-- LOCAL DEVELOPMENT ONLY. `supabase db reset` runs this file on the machine of a developer; it is never applied to a hosted project
-- (`supabase db push` does not run seeds unless asked with --include-seed: do not ask).
--
-- It creates no account. Accounts on a developer's machine are made the real way: sign in on the local site with any address and
-- read the code in the local mail catcher (http://127.0.0.1:54324). To try Administration, make that account the first owner:
--
--   select private.bootstrap_owner('you@example.org');
--
-- The one thing set here keeps a local copy from refusing sign-ups after someone tested the "registration closed" setting.
update public.app_settings set value = 'true'::jsonb where key = 'registration_open';
