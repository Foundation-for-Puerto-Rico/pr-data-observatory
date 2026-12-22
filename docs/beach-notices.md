# Beach notices (DRNA)

`site/data/beach_notices.json` is a copy of the newest notices of Puerto Rico's beach monitoring program (Programa de Monitoría de Playas y Notificación Pública, at the Departamento de Recursos Naturales y Ambientales, DRNA). `beach_notices.py` builds it.

**The copy is not the notice.** DRNA's page is: https://www.drna.pr.gov/cat/programas-y-proyectos/monitoria-de-playas/notificaciones-ambientales/

## What a notice says

After a round of samples, DRNA posts a notice ("Notificación Ambiental"). It names the beaches whose sample was above the program's Beach Action Value, 70 colonies of enterococci per 100 mL, and says they are not suitable for bathers. Each beach has a station code (RW-20A), a name and a municipio.

## What the file holds

The notices on the first page of DRNA's list: 12 on 2026-12-22, posted from 2026-08-31 to 2026-12-21 (numbers 266 to 277). For each notice:

- `posted`: the date DRNA shows on the notice.
- `sampled`: the days of the samples the notice reports, read from its text ("muestreos del 14 y 15 de diciembre de 2026"). `sampled_words` keeps the words as written. When the build cannot read every part of the words, `sampled` is null. It is never guessed.
- `beaches`: the rows of the notice's table, as written.
- `url`: the page of the notice.

`as_of` is the date of the newest notice. `built` is the day the copy was made.

## What it does not say

- **It is not the water today.** A notice reports samples taken days before it was posted. The newest one here was posted on 2026-12-21 for samples of 2026-12-14 and 2026-12-15.
- **A beach a notice does not name is not shown to be safe.** The notice does not say which beaches were sampled that round, and it does not say the others were below the value.
- **A week with no notice is not a week with no beach above the value.** DRNA posted no notice between 2026-11-13 and 2026-12-10. Nothing in the source says why.
- **It does not say when a warning ends.** A beach named in one notice and not in the next was not named again. That is all the file shows.
- **It holds no result.** The notices give no count of colonies. The results of 2026 are not in the Water Quality Portal yet (docs/beach-water.md).

## Nothing is corrected

The build compares each row with the sampling point of the same station code in `beach_water.geojson`. When the municipio is not the same, or the station has no point there, the row is kept as DRNA wrote it and marked `differs`. It then carries no `geoid` and no `wqp`, and the map does not attach it to a point. `notes.differs` lists these rows.

On 2026-12-22 there is one: notice 271 (2026-10-16) gives station RW-30 as "Playa Cabullón", Ponce. RW-30 is Playa Guayanés, Yabucoa, in the sampling points and in the other notices. The observatory does not decide which beach DRNA meant.

## On the map

The pop-up of the layer **Beach water sampling points (past samples)** reads the file the first time the layer is shown, in 2D and 3D (`site/js/core/facilities.js`, `beachNotice`):

- If the newest notice names the point: "DRNA notice of (date): not suitable for bathers", with the days sampled.
- If it does not: "DRNA's notice of (date) does not name this beach. That does not show the water is safe: the notice does not say which beaches were sampled."
- When the newest notice is more than 14 days old on the day of the visit, the pop-up says how old it is and to look for a newer one on DRNA's page.
- In how many of the notices in the file the point was named, and a link to DRNA's list.

Every point keeps the same color. No point is drawn as safe or unsafe. If the file cannot be read, the pop-up shows the past samples and the link to DRNA, as before.

## Source and license

DRNA's public pages, with no key and no login. The site's `robots.txt` disallows only `/wp-admin/`. The build asks for the list and for each notice its cache does not have, one request a second. The pages state no license and no terms of use (checked 2026-12-22), so the source is recorded as "license not stated" (`dictionary_src/sources.json`, `drna_beach_notices`; `dictionary_src/licences.json`, `unstated`). The notices name beaches: no person, address or business.

EPA's BEACON system (https://beacon.epa.gov/) is not used: it refused a plain request on 2026-12-14 and again on 2026-12-22 (error 403). No way around was tried.

## Build and checks

    python beach_notices.py            build from the cache (downloads when missing)
    python beach_notices.py --refresh  read the list again, and the notices the cache does not have
    python beach_notices.py --check    compare the published file with the cache; writes nothing

The build stops, and a person must read the notice, when a notice has no table or more than one, a row that is not three cells, a station code that is not of the form RW-20A, no date, or not the wording "no son aptas para bañistas" with "(70 colonias/100 mL)". A notice that names no beach would stop it too: none of the 12 read is like that, so its wording is not known.

The rebuild is due every week and is done by hand (`refresh/sources.json`, unit `beachnotices`): a person runs it and reads each new notice against DRNA's page. It is not on the scheduled rebuilds of GitHub; turning that on means adding the unit to `.github/workflows/rebuild.yml`, which FPR has not decided. A late rebuild shows in the pop-up as an old notice, never as a current one.

Tests: `tests/test_beach_notices.py`, `tests/facilities_beach.test.js`.
