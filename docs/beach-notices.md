# Beach notices (DRNA)

`site/data/beach_notices.json` is a copy of the 12 newest notices, and `site/data/beach_notices_history.json` a copy of every notice on DRNA's list, of Puerto Rico's beach monitoring program (Programa de Monitoría de Playas y Notificación Pública, at the Departamento de Recursos Naturales y Ambientales, DRNA). `beach_notices.py` builds it.

**The copy is not the notice.** DRNA's page is: https://www.drna.pr.gov/cat/programas-y-proyectos/monitoria-de-playas/notificaciones-ambientales/

## What a notice says

After a round of samples, DRNA posts a notice ("Notificación Ambiental"). It names the beaches whose sample was above the program's Beach Action Value, 70 colonies of enterococci per 100 mL, and says they are not suitable for bathers. Each beach has a station code (RW-20A), a name and a municipio.

Some notices name no beach. They say that, by the samples of the days they give, the beaches of the program "se encuentran aptas para bañistas" (were suitable for bathers). Eight of the 114 notices read are of this kind.

## What the file holds

The notices on the first page of DRNA's list: 12 on 2026-12-22, posted from 2026-08-31 to 2026-12-21 (numbers 266 to 277). For each notice:

- `posted`: the date DRNA shows on the notice.
- `sampled`: the days of the samples the notice reports, read from its text ("muestreos del 14 y 15 de diciembre de 2026"). `sampled_words` keeps the words as written. When the build cannot read every part of the words, `sampled` is null. It is never guessed.
- `finding`: `not_suitable` when the notice names beaches above the value; `all_suitable` when it is DRNA's statement that the beaches of the program were suitable for bathers on the days sampled.
- `beaches`: the rows of the notice's table, as written. Empty for an `all_suitable` notice.
- `url`: the page of the notice.

`as_of` is the date of the newest notice. `built` is the day the copy was made.

## The history file

`beach_notices_history.json` holds every notice on DRNA's list that the build could read, in the same form: 114 notices on 2026-12-22, posted from 2024-03-15 (number 160) to 2026-12-21 (number 277). DRNA's list starts there; earlier notices are not on it.

| Year DRNA posted | Notices | Of them, naming no beach | Beaches named (rows) |
|---|---|---|---|
| 2024 (from March 15) | 37 | 2 | 160 |
| 2025 | 37 | 1 | 148 |
| 2026 (to December 21) | 40 | 5 | 103 |

- `notes.by_year`: the table above.
- `notes.by_point`: for each sampling point, how many of the notices read name it, and the first and last. A point that is not listed was named in none. That is not a finding about its water: the notices do not say which beaches were sampled, and the points are not sampled equally often.
- `notes.unread`: the notices on the list that the build could not read, with the reason. They are in no count. On 2026-12-22 there is one: notice 236 writes a station code as "RWW-28".

The counts are counts of notices. They are not days of warning: nothing in a notice says when a warning ends.

The map does not read this file. It is on the Data page and in the dictionary.

## What it does not say

- **It is not the water today.** A notice reports samples taken days before it was posted. The newest one here was posted on 2026-12-21 for samples of 2026-12-14 and 2026-12-15.
- **An `all_suitable` notice is about the days it names.** It is DRNA's statement for those samples. It says nothing about later days.
- **A beach a notice does not name is not shown to be safe.** The notice does not say which beaches were sampled that round, and it does not say the others were below the value.
- **A week with no notice is not a week with no beach above the value.** DRNA posted no notice between 2026-11-13 and 2026-12-10. Nothing in the source says why.
- **It does not say when a warning ends.** A beach named in one notice and not in the next was not named again. That is all the file shows.
- **It holds no result.** The notices give no count of colonies. The results of 2026 are not in the Water Quality Portal yet (docs/beach-water.md).

## Nothing is corrected

The build compares each row with the sampling point of the same station code in `beach_water.geojson`. When the municipio is not the same, or the station has no point there, the row is kept as DRNA wrote it and marked `differs`. It then carries no `geoid` and no `wqp`, and the map does not attach it to a point. `notes.differs` lists these rows.

In the 12 newest there is one on 2026-12-22: notice 271 (2026-10-16) gives station RW-30 as "Playa Cabullón", Ponce. RW-30 is Playa Guayanés, Yabucoa, in the sampling points and in the other notices. The history file has eight such rows. The observatory does not decide which beach DRNA meant.

One thing is read, not corrected: a station code written "Rw-30" or "RW20A" is the code RW-30 or RW-20A.

## On the map

The pop-up of the layer **Beach water sampling points (past samples)** reads the file the first time the layer is shown, in 2D and 3D (`site/js/core/facilities.js`, `beachNotice`):

- If the newest notice names the point: "DRNA notice of (date): not suitable for bathers", with the days sampled.
- If the newest notice is an `all_suitable` one: "DRNA notice of (date): the beaches of the program were suitable for bathers", with the days sampled, and "That is DRNA's statement about the days sampled. The water can change after a sample."
- Otherwise: "DRNA's notice of (date) does not name this beach. That does not show the water is safe: the notice does not say which beaches were sampled."
- When the newest notice is more than 14 days old on the day of the visit, the pop-up says how old it is and to look for a newer one on DRNA's page.
- In how many of the notices in the file the point was named, and a link to DRNA's list.

Every point keeps the same color. No point is drawn as safe or unsafe. If the file cannot be read, the pop-up shows the past samples and the link to DRNA, as before.

## Source and license

DRNA's public pages, with no key and no login. The site's `robots.txt` disallows only `/wp-admin/`. The build asks for the pages of the list and for each notice its cache does not have, one request a second. The first build read the 24 pages of the list and 115 notices; a weekly build reads the first page of the list and the one or two notices that are new. The pages state no license and no terms of use (checked 2026-12-22), so the source is recorded as "license not stated" (`dictionary_src/sources.json`, `drna_beach_notices`; `dictionary_src/licences.json`, `unstated`). The notices name beaches: no person, address or business.

EPA's BEACON system (https://beacon.epa.gov/) is not used: it refused a plain request on 2026-12-14 and again on 2026-12-22 (error 403). No way around was tried.

## Build and checks

    python beach_notices.py            build from the cache (downloads when missing)
    python beach_notices.py --refresh  read the list again, and the notices the cache does not have
    python beach_notices.py --check    compare the published file with the cache; writes nothing

The build stops, and a person must read the notice, when one of the 12 newest notices has more than one table, a row that is not three cells, a station code that is not of the form RW-20A, no date, or neither wording it knows: "no son aptas para bañistas" with "(70 colonias/100 mL)" and a table, or "se encuentran aptas para bañistas" with no table. An older notice it cannot read does not stop it: it goes to `notes.unread` of the history file.

## Keeping it current

The rebuild runs on GitHub every week (`refresh/sources.json`, unit `beachnotices`; `.github/workflows/freshness.yml` starts `.github/workflows/rebuild.yml`). When the data changed, the run opens a pull request marked for review. **A person reads each new notice against DRNA's page before merging it**: the run copies, it does not check DRNA's wording for sense. When the run fails (DRNA's site does not answer the runner, or a new notice has a wording the build does not know), nothing is published and the workflow reports the failure. A late rebuild shows as an old notice in the pop-up, never as a current one.

By hand: `python beach_notices.py --refresh`, then `python build.py`'s generators as in docs/local-rebuilds.md.

Tests: `tests/test_beach_notices.py`, `tests/facilities_beach.test.js`.
