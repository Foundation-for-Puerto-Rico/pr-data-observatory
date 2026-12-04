# Optional accounts, My maps and Administration

**State (4 Dec 2026):** built on the branch `feat/accounts-personal-maps` and tested against a free development project. Not merged, not deployed to the public site, no paid resource created.
The public site ships with accounts **switched off** (`site/js/account_config.js` is empty), so merging this branch changes nothing
a visitor can see until FPR creates an account service and fills in two public values. See [What is verified](#what-is-verified-and-what-is-not).

## What a person gets

Nothing on the site needs an account. A visitor explores, builds a map, saves it on the device, copies its link and exports, as before.

An account adds one thing: **private maps that follow the person to another device.**

| Where | What |
|---|---|
| Top bar, every page | **Sign in**. After sign-in, an avatar menu: My maps, Account & settings, Administration (administrators only), Sign out |
| Map page, **Save** | A choice: *Save to my account* or *Save on this device*. Choosing the account opens sign-in over the map; the map stays as it is and is saved once sign-in ends. Cancelling changes nothing |
| Map page, project bar | A status next to the name: Saving…, Saved, Offline (kept on this device), Couldn't save (Retry), or a notice that a newer copy exists |
| `my-maps.html` | The library: grid or list, search, sort, thumbnails, a Private badge, New map, Open, Rename, Duplicate, Download, Move to trash, Trash (restore, delete for good), and the maps saved on this device with a one-time, chosen copy to the account |
| `account.html` | Profile, Preferences (language, theme), Sign-in & security (email change, sessions, authenticator app), Your data (storage used, download everything, delete the account) |
| `admin.html` | For FPR administrators: Overview, Users, Maps & storage, Activity log, Settings |

Sign-in has no password. The person types their email address, receives a 6-digit code, and types it. The same steps serve the
first visit and every later one, and the wording never says whether an address already has an account.

## How it is built

**One account system, on the canonical site.** The analytical engine, the data files and the map are untouched. Three scripts are
added to the map page only when accounts are configured, and they talk to the existing workspace through `Workspace.maps`
(`site/js/ws_map.js`).

| Part | File |
|---|---|
| Shared shell: session, top bar button and menu, sign-in dialog, error wording | `site/js/account.js` |
| Public settings of the account service (address and public key; empty = off) | `site/js/account_config.js` |
| Map page: save to account, autosave, status, conflict handling | `site/js/account_maps.js` |
| Library, account page, administration, second step | `site/js/my_maps.js`, `account_page.js`, `admin.js`, `account_mfa.js` |
| Spanish for all of the above | `site/js/account_es.js` (checked by `tests/accounts/strings.mjs`) |
| Styles for both themes | `site/css/account.css` |
| Sign-in library, served from the site itself | `site/vendor/supabase/supabase.min.js` (supabase-js 2.120.0) |
| Database: tables, rules, functions | `supabase/migrations/20261204000001_accounts.sql` |
| Server functions with the privileged key | `supabase/functions/admin`, `supabase/functions/account` |
| Service settings | `supabase/config.toml` |
| Emails, English and Spanish, sent from FPR's automated sender | `supabase/functions/send-email` (hosted), `supabase/templates/` (local mail catcher) |

**The provider is Supabase** (sign-in, Postgres, private file storage, server functions). The site itself stays static on Azure
Static Web Apps. No code of ours makes codes, stores passwords or signs sessions; Supabase Auth does.

**What a saved map is.** A saved map is its address (`docs/view-state.md`), as on the device. The account stores that address state,
the map's name, the language, the list of datasets with the data version they were saved under, and a small thumbnail. It stores
no copy of public data. Private notes or files are never put in a URL: an account map opens as `index.html?map=<id>`, and the id
gives nothing to a person who is not its owner.

### Where authority lives

The browser is never trusted. Every rule is enforced in the database or in a server function, and the pages only reflect it.

- **Privacy between people.** Row-level rules on every table: a person reads and changes only rows they own, and only while their
  account is active. Administrators' lists of maps carry owner, name, size and dates, and never content.
- **Roles.** `user`, `admin`, `owner`, stored in `profiles.role`. A person cannot write that column or `status`: the API roles are
  given write access to the name, organization, language and theme columns only. Every new account is a `user`, whatever its sign-up
  data says. No role follows from an email domain. The first registrant gets nothing special.
- **The first owner** is named by hand, once, in the database console: `select private.bootstrap_owner('person@foundationpr.org');`
  The function is unreachable through the API, refuses once an owner exists, and is logged. Later owners are named by an owner.
- **Second step.** Administrators and owners must have an authenticator app (TOTP) and must have used it in the current session:
  every administrator function checks the session's assurance level in the token. Role changes, account deletion and resets also
  need the second step within the last 15 minutes. An administrator who has not set up the app can do nothing until they do.
- **Who manages whom.** Administrators manage ordinary users. Only owners manage administrators and owners, change roles, and change
  owner-only settings. The last active owner cannot be demoted, suspended or deleted (guarded by a trigger with a lock, so two
  requests at once cannot both pass).
- **Suspension** is read from the database on every request, so it takes effect at once for sessions that are already open. The
  person's maps are kept.
- **The privileged key** (service role) exists only in the two server functions. Each request is first checked *as the caller* by a
  database function (`admin_authorize`, `admin_begin_invite`, `request_account_deletion`); only then is the key used.
- **The activity log** is append-only (no update, no delete, for anyone), records denied and failed attempts too, and holds no map
  content.
- **Saving.** `map_create` is safe to repeat (a client key makes a second attempt return the first map). `map_save` takes the
  revision the browser last saw; if the stored map is newer it refuses with a conflict, and the page offers *Keep mine as a
  separate map* or *Open the newer one*. Nothing is overwritten silently. "Saved" is shown only after the database confirms.

### Limits and retention (defaults; changeable in Administration → Settings)

| Setting | Default |
|---|---|
| Storage for one account | 50 MB |
| Maps in one account | 500 |
| Size of one map's state | 512 KB |
| Imported file | 5 MB; JSON, GeoJSON or CSV; private bucket `map-files`, one folder per person |
| Trash | 30 days, then removed by the scheduled clean-up |
| Registration | Open. An owner can close it; then only invited addresses can create an account |
| Invitations | 20 an hour for each administrator |

### Sessions and rate limits

- A code has 6 digits, works once and lasts one hour. One code per address per minute; the site shows the countdown.
- A sign-in token lasts one hour and is renewed quietly. A session ends after 30 days, or after 7 days without use.
- **End all sessions** (the person's own, in Sign-in & security; or an administrator's action) stops every renewal at once. A device
  that is in use can keep working until its current token expires, at most one hour. Supabase offers no instant revocation of an
  issued token; when a person must be stopped now, **suspend** the account, which is immediate.
- Supabase's built-in email sender allows 2 emails an hour and delivers only to members of the Supabase project. It is for trying
  things out. Real use needs FPR's own SMTP sender (see below).

### Deleting an account

The person asks in Account & settings (typing DELETE; administrators also confirm with their app). The database marks the account
`deleting`, which closes access at once, and records the request. The server function then removes the files, then the sign-in
record, which takes the profile, maps and file records with it. Each step is recorded; if one fails, the scheduled clean-up
finishes it, and Administration → Overview shows how many are waiting. Maps saved on the device are not touched.

## Running it

### 1. The site alone (works today on this laptop)

```
python -m http.server 8152 --bind 127.0.0.1 --directory site
```

With `account_config.js` empty there is no Sign in button and nothing else changes.

### 2. The checks that need no account service

```
cd tests/accounts && npm install && npm test          # 24 database tests on a real Postgres 17 (downloaded by npm; no Docker)
node tests/accounts/strings.mjs --check               # every account text has Spanish with the same placeholders
# browser states: start the site as above, then a headless Chrome, then
chrome --headless=new --remote-debugging-port=9334 --user-data-dir=<scratch folder> about:blank
CDP_PORT=9334 node tests/accounts/ui_states.cjs <folder for screenshots>
```

### 3. The checks against a real service

With `OBS_URL`, `OBS_KEY` (publishable), `OBS_SERVICE_KEY` and `SUPABASE_DB_PASSWORD` of a **development** project in the environment,
the site preview and a headless Chrome running as in step 2, and `account_config.local.js` pointing at the same project:

```
node tests/accounts/journeys.mjs                      # the service, as signed-in people (names the test owner)
CDP_PORT=9334 node tests/accounts/ui_journeys.cjs <folder for screenshots>
CDP_PORT=9334 node tests/accounts/ui_admin.cjs <folder for screenshots>
```

They create and delete test accounts. Never point them at the public project.

### 3b. A local service instead (needs a container runtime)

`supabase start` runs the real sign-in service, database, storage, a local mail catcher and the functions. It needs Docker
Desktop, Rancher Desktop or Podman. **This laptop has none, and installing one needs administrator rights**, so this step has not
been run. On a machine that has one:

```
npx supabase start                                    # prints the local address and the publishable key
cp supabase/functions/.env.example supabase/functions/.env
npx supabase functions serve --env-file supabase/functions/.env
```

Then create `site/js/account_config.local.js` (ignored by git, read only on localhost):

```js
window.OBS_ACCOUNT = Object.assign(window.OBS_ACCOUNT || {}, { url: 'http://127.0.0.1:54321', key: '<publishable key printed by supabase start>' });
```

Open the site, sign in with any address, and read the code at http://127.0.0.1:54324. To try Administration, name yourself the
first owner in the SQL editor at http://127.0.0.1:54323: `select private.bootstrap_owner('you@example.org');`

### 4. A hosted project (FPR's decision; nothing here was created)

1. Create a Supabase project in FPR's organization. Region: East US, close to the site.
2. `npx supabase link --project-ref <ref>`, `npx supabase db push` (applies the migration; does not run `seed.sql`),
   `npx supabase config push` (applies `config.toml`; on a free project it refuses the email templates and the session lengths), `npx supabase functions deploy admin account`.
3. In the dashboard: set **Site URL** and **Redirect URLs** to the public site address; set **custom SMTP** (FPR's sender; the
   password is typed there and nowhere else); confirm the four email templates and that TOTP is on and the *before user created*
   hook points to `public.hook_before_user_created`.
4. `npx supabase secrets set OBS_SITE_URL=… OBS_SITE_ORIGINS=… OBS_CRON_SECRET=…`
5. Schedule the clean-up once a day: a POST to `<project>/functions/v1/account` with the body `{"action":"cleanup"}` and the
   header `x-obs-cron: <OBS_CRON_SECRET>` (Supabase Cron, or a GitHub Actions schedule with the secret stored in GitHub).
6. Put the project address and the **publishable** key in `site/js/account_config.js`. Both are public by design; the rules above
   are what protect the data. Never put the service-role key, the SMTP password or the cron secret in `site/` or in a commit.
7. The first owner signs in on the site once, then is named with `private.bootstrap_owner` in the dashboard's SQL editor.

**Cost** (Supabase's price page, read 4 Dec 2026; check again before deciding): the Free plan is $0 with 50,000 monthly active
users, a 500 MB database and 1 GB of file storage, but a Free project is paused after one week without activity and has no
backups, so it suits a trial and not the public service. The Pro plan starts at $25 a month with 100,000 monthly active users,
an 8 GB disk, 100 GB of file storage and daily backups kept seven days. An SMTP sender may add its own cost.

**Before public use, FPR should also decide:** the privacy notice and Terms wording for accounts (the Terms page is still a draft
for legal review); who the owners are (at least two, so one lost phone does not lock Administration); the support address shown
to people; and whether backups kept seven days are enough.

**Losing an authenticator app.** Supabase has no recovery codes. A second owner resets the app in Administration → Users (logged,
with a reason, after checking the request by a call or in person). If the only owner loses theirs, whoever administers the Supabase
project removes the factor in the dashboard. This is why two owners are recommended.

## What is verified and what is not

**Verified on a laptop, with no account service**

- The database layer, on a real Postgres 17: 24 tests (`tests/accounts/db.test.mjs`). Supabase's own roles and `auth`/`storage`
  schemas are imitated by `tests/accounts/supabase_standin.sql` for these tests.
- The browser, signed out: 39 checks (`ui_states.cjs`). With accounts off, no button, no library download, Save works as before.
  With an account service named but unreachable, the map loads as usual, the sign-in dialog explains the failure and never claims
  a code was sent, cancelling leaves the map untouched, and the three new pages show a sign-in gate and nothing private.
- Every account text has Spanish (417 texts), by script.

**Verified against a real Supabase project** (a free development project, 4 Dec 2026; see below)

- The migration applies cleanly to a hosted project, and the two server functions deploy and run.
- The service, as ordinary signed-in people (`journeys.mjs`, 54 checks): a one-time code gives a session, works once, and a wrong
  one is refused; a new account is an ordinary user whatever its sign-up data says; save once, autosave revisions, conflict
  refusal; the same person on a second sign-in finds their map; another person cannot read, change, copy or trash it; file
  upload, download, links, type and size rules on real Storage; the first-owner step; the authenticator app (set-up, wrong code,
  right code); administrator functions refused without it; suspension of an open session; the last owner; closed registration
  refusing a public sign-up; the server functions refusing people without the right, calls without a sign-in and calls from
  another website; ending sessions; an owner deleting an account; a person deleting their own account, with profile, maps, file
  records and stored files gone and nobody else's touched; the activity log, including refused attempts; the scheduled clean-up.
- The signed-in screens in a real browser (`ui_journeys.cjs`, 24 checks): Save → Save to my account → sign in over the map →
  saved without leaving the page, with the map unchanged; autosave; the conflict notice and "keep mine as a separate map";
  My maps with thumbnails, rename and trash; a second device at phone width in Spanish; opening a saved map restores it;
  Account & settings; Administration refused to an ordinary user; sign out leaves nothing of the account in the browser.
- Administration in a real browser (`ui_admin.cjs`, 12 checks): the authenticator set-up is asked before any data is shown;
  Overview with real counts; Users; Maps & storage without map content; Activity log; Settings; Spanish.

In the browser tests one step is replaced: the email. Test addresses receive no mail, so the request that would send the code is
answered locally and the code is read from the sign-in service with the developer's key. The code is then checked by the real
service. Real code emails were tested separately, by hand (see *How the emails are sent*).

**Not verified**

- Invitation and address-change emails, and a line-by-line review of the delivered code emails in both languages.
- Changing an email address, "Sign out everywhere else", "Download everything", and the administrator actions that go through
  dialogs (suspend, change role, set a limit, invite, reset an authenticator app) **as clicks in the browser**. The same actions
  are verified at the service.
- An invitation that is actually delivered. On the free plan the invitation fails, and the failure is reported and logged.
- Session length (30 days, 7 days idle): a paid-plan setting, not applied to the development project.
- Screen readers and keyboard-only use were designed for, and not tested with assistive software.

**Not built**

- Attaching imported files to a map from the page. The canonical map has no imported data layers today; the database and storage
  rules for files exist and are tested, the upload screen does not.
- Opening maps from the retired experiment (`fprws.maps`). My maps recognizes them and says they cannot be opened here.
- Out of scope by the brief: sharing or publishing account maps, teams, billing, social login.

## The development project

A free Supabase project, `pr-data-observatory-dev` (ref `bzkvnyaxfvscvvoybmxb`, East US), created on 4 Dec 2026 under a personal
login for testing only. It holds test accounts (`obs-test-…@example.org`) and nothing else. The public site is not connected to it:
only a local preview with the git-ignored `site/js/account_config.local.js` is. Its keys and database password are kept outside
the repository. It can be deleted at any time; everything that defines it is in `supabase/`. One test owner
(`obs-test-owner@example.org`) stays in it, because the service never allows zero owners.

What the free plan showed, which matters for the production decision:

- **Email templates cannot be changed** on a free project that uses Supabase's built-in sender. The default email carries a
  link and not our 6-digit code, in English only. Our bilingual code emails need **custom SMTP** (FPR's own sender), on any plan.
- **Session length settings need the Pro plan.** On Free, sessions do not expire on a schedule.
- The built-in sender delivers only to members of the Supabase project, two emails an hour.
- An account created with the service key (as in the dashboard) is not asked the "registration closed" question; the public
  sign-up path is. That is the intended line: the service key is an administrator.

**How the emails are sent.** The sign-in service's *Send Email hook* hands each code and its recipient to our server function
`supabase/functions/send-email`, which writes the message in the person's language and sends it from FPR's automated sender
(`no-reply@foundationpr.org`) through Microsoft Graph, using the existing FPR-AI-Mailer app registration. The function makes and
checks no code; it accepts only requests signed by the sign-in service. This works on the free plan and needs no SMTP login and no
DNS change. On the development project the hook is on, and `OBS_MAIL_ALLOW=@foundationpr.org` limits recipients to FPR addresses,
so a test cannot write to a stranger. Verified on 4 Dec 2026: the function refuses an unsigned call, and the sign-in service
reaches it and is refused for an address outside the allow-list; two real code emails (one requested in English, one in Spanish)
were delivered to an FPR inbox and both codes were accepted by the service, each once only. The wording of the delivered emails
was not reviewed line by line, and invitation and address-change emails have not been sent.
The templates in `supabase/templates/` serve the local mail catcher only.

**For production:** create the project under an FPR-owned Supabase organization with at least two FPR owners, on the Pro plan,
with the same email hook and the mailer app's secret in that project's secret store (ask IT whether the app can send only as the
automated sender; if it can send as any mailbox, restrict it first). FPR's email filtering delayed Supabase's own sign-in emails by more than 10 minutes during this work; ask
IT to allow the sender that will carry the Observatory's codes before staff use accounts. A code lasts one hour, so a delay does
not lock anyone out, but it would feel broken.

## Design notes

- **Accounts never block.** The Sign in button sits with the language and theme controls; nothing else on the page moves. Save
  offers the account in context, where the person already is, and keeps the map through sign-in.
- **One field for the code**, numeric keyboard, one-time-code autofill, paste accepted with spaces or words around it, a visible
  countdown before *Send a new code*.
- **The library** follows the layout common to map tools such as the ones the brief names (CARTO Workspace, Felt): a card grid
  with thumbnails and a list alternative, search and sort above, actions in a per-item menu, destructive actions confirmed and
  reversible through Trash. Those products were not studied screen by screen for this work.
- **Honest states.** Loading, empty, offline, error and denied each have their own wording and a next step. No screen shows
  made-up people, charts or a "Saved" that the database did not confirm. Administration's Overview shows real counts only.
- **Accessibility.** Dialogs are native `<dialog>` elements with focus kept inside and returned on close; every control has a
  name; status changes are announced; targets are at least 44 px on phones; both themes use the site's existing color tokens.
- **Languages.** English and Spanish for every screen and email. Account texts live in `account_es.js` and not in the page
  bundles, because the shell appears on every page and must not add to each page's bundle.
