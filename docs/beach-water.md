# Beach water sampling points

Added 2026-12-14. `site/data/beach_water.geojson`, built by `beach_water.py`.

**This file is a record of past samples. It is not a notice about the water today.** The newest sample in it is dated 2025-12-16. For current notices, see the beach monitoring program of the Department of Natural and Environmental Resources (DRNA): https://www.drna.pr.gov/programas-y-proyectos/monitoria-de-playas/programa-de-monitoria-de-playas/

## What it holds

One point for each of the 35 places where Puerto Rico's beach monitoring program sampled the water in 2024 or 2025, in 25 municipios. For each point:

| Field | What it is |
|---|---|
| `name` | The name the program gives the sampling point, as written in the source |
| `municipio`, `geoid` | The municipio the point is in, and its Census code |
| `wqp` | The point's identifier in the Water Quality Portal |
| `results` | Enterococci results in the period |
| `first`, `last` | Dates of the first and the last sample in the period |
| `last_value` | The result of the last sample, in colonies per 100 mL (the highest, when the day has more than one) |
| `highest` | The highest result in the period |
| `above` | Results above 70 colonies per 100 mL |
| `unquantified` | Results the laboratory reported with no number (left out when there are none) |

The file's `vintage` and `as_of` are the date of the newest sample. `notes.period` gives the period, `notes.left_out` the 14 sampling points of the source with no result in the period (their last samples are from 2012, 2015 and 2017).

In the period the file has 2,008 results; 390 were above 70.

## The value of 70

The program judges the water by its enterococci, bacteria that show contamination by feces. When a sample is above the Beach Action Value of 70 colonies per 100 mL, the authorities must warn the public. Source: Instituto de Estadísticas de Puerto Rico, inventory entry "Beach monitoring and public notification" (Junta de Calidad Ambiental): https://www.estadisticas.pr.gov/en-us/productos/monitoria-de-playas-y-notificacion-publica

The observatory counts the results above that value. It does not issue or repeat notices, and it does not say that a beach is safe or unsafe.

## How to read it

- A sample describes the water at one place on one day. Water at a beach can change within hours, above all after rain.
- A point with no result above 70, or with few, is not a beach that is safe today. The newest sample here is a year old.
- A beach with no point in this file was not sampled by the program in the period. That says nothing about its water.
- Compare points with care: some were sampled more often than others (50 to 85 results in the period), and the program may sample again after a high result.

## Source

The program reports its results to the Water Quality Exchange of the US Environmental Protection Agency (EPA). The Water Quality Portal, a service of the US Geological Survey and EPA, serves them as organization `PR_BEACH_WQX` ("Puerto Rico Environmental Quality Board (BEACH)"), with no key and no login:

- Sampling points: https://www.waterqualitydata.us/data/Station/search?organization=PR_BEACH_WQX&mimeType=csv&zip=no
- Results: https://www.waterqualitydata.us/data/Result/search?organization=PR_BEACH_WQX&characteristicName=Enterococcus&mimeType=csv&zip=no&dataProfile=narrowResult

Checked on 2026-12-14: 49 sampling points; 14,049 enterococci results from 2008-01-08 to 2025-12-16; no result from 2026.

**License.** The portal says that organizations "submit data to the WQX in order to make their data publicly accessible" (https://www.waterqualitydata.us/wqp_description/). Neither the portal nor DRNA states a license for these results, so the observatory records the license as not stated.

## What was not used

- **EPA BEACON** (https://beacon.epa.gov/), EPA's system of beach notices: it did not answer a plain request on 2026-12-14. No way around was tried. The notices (which days each beach was under a warning) are therefore not in the observatory. Checked again on 2026-12-21: the site answers, and its application page (`/ords/beacon2/r/beacon_apex/beacon2/`) says "This application is currently unavailable at this time." Still blocked; no way around was tried.
- **DRNA's own notices** are not in this file. Since 2026-12-22 they are copied in `beach_notices.json` (docs/beach-notices.md), and the pop-up of the layer shows the newest one beside the past samples.
- **Years before 2024.** The source has results since 2008, but 3,123 of the older ones have no number (the laboratory reported only "below" or "above" what it could count). They need the laboratory's limits to be read well, and are not in this file. Looked at again on 2026-12-21, in the copy downloaded on 2026-12-14: all 3,123 are from 2008 to 2019, and every result of 2020 to 2023 (3,423 results) has a number. The file could therefore go back to 2020 with no result left unread; the years before 2020 still need the laboratory's limits, which are in another profile of the portal. Neither was built on 2026-12-21, because the portal answered that day with a certificate that did not match its name, and the build does not skip that check.
- **Samples after 2025-12-16.** Checked on 2026-12-21: the Water Quality Portal returns no enterococci result of `PR_BEACH_WQX` dated 2025-12-17 or later. The file is therefore rebuilt by hand, not on a schedule (`refresh/sources.json`, `wqp_pr_beach`): a scheduled rebuild would find nothing new. Check again each quarter.

## Where it is

The map, Layers tab, under Environment: "Beach water sampling points (past samples)" (`beachwater`, off by default, in the 2D and 3D views). Also the Data page (download) and the data dictionary ("Beach water sampling points").

The layer follows two rules. Every point has the same color, so no point is drawn as safe or unsafe. The pop-up leads with the date of the point's last sample and ends with "A record of past samples, not a notice about the water today." A count the file does not hold is left out of the pop-up; it is never shown as 0.

## Build and checks

```
python beach_water.py            # build from the cache (downloads when the cache is empty)
python beach_water.py --refresh  # download again
python beach_water.py --check    # no network: does the file match the cache?
```

The build stops when a result is in a unit it does not know, when a result names a point that is not in the list of points, when a point is in no municipio, or when fewer than 20 points have a result. Tests: `tests/test_beach_water.py`.
