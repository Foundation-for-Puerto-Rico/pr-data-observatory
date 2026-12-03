# 15 minutes from here (`reach-15.html`)

A Knowledge Area page: from one point of the San Juan metro area, the street area reached in 15 minutes on a typical weekday at 5:00 p.m. by six ways of moving (walking, public transit, e-scooter, bicycle, car at rush hour and car on empty streets). It grew from the San Juan prototype of pull request 10 (`docs/analysis/sj-reach-2026-11/`, removed here: this page replaces it).

## Files

| File | What it does |
|---|---|
| `reach15.py` | Writes `site/data/reach15.json`: the timetable window, the metro outline and the state of each metro municipio's bus system. `--check` compares the published file with a rebuild (the date aside). |
| `site/js/reach15.js` | The engine, shared with the tests: one Dijkstra per mode over `roads.bin`, and a connection scan over the window for public transit. |
| `site/js/reach15_page.js` | The page: the Leaflet map, the canvas that grows each area, the bar chart and the rush-hour slider. Keeps the point and the factor in the address (`#p=<lat>,<lng>&r=<factor>`). |
| `docs/analysis/reach15-2026-12/make_page.py` | Writes `site/reach-15.html` and its Spanish (`i18n_src/es/reach15.json`). Run `python i18n.py` after it. |
| `tests/test_reach15.py`, `tests/reach15.test.js` | The window and the metro area; the order of the six modes from five metro points. |

## The timetable follows the nightly refresh

`reach15.py` downloads nothing. It cuts the window from three files that `refresh_network.py` rewrites every night from the ATI and municipal GTFS feeds:

- `trips.json`: the weekday trips of every operator with the time at each stop. A "typical weekday" is the Wednesday of each feed, or the first weekday it serves (`network.parse_gtfs`), the same day the rest of the Observatory uses.
- `transport.json`: the position of each stop.
- `operators.json`: each feed's end date. Only operators whose timetable has not ended count (`access.feed_current`, the rule of the exposure series and of the transit by barrio page).

`refresh_network.py` calls `reach15.main()` on every run, after the trips are written. The file is written only when its content changes, so a new date alone does not open a nightly pull request. A timetable that ends leaves the window the next night. `build.py` runs it too.

The prototype read the raw ATI feed for one fixed Tuesday (2026-11-24) and had no municipal systems. Reading the published trips instead picks up every municipal feed the Observatory already downloads, with no second download and no fixed date.

## The metro area

The page lets a visitor start in ten municipios: San Juan, Bayamón, Carolina, Guaynabo, Cataño, Trujillo Alto, Toa Baja, Loíza, Canóvanas and Caguas. They are the municipios where the ATI's buses or Tren Urbano stop (`transport.json`, 2026-12-02), without the island ferry terminals (Ceiba, Vieques, Culebra). That is the area the public timetable serves, which is what the page compares.

Not chosen:

- The Census Bureau's San Juan-Bayamón-Caguas metropolitan statistical area (41 municipios): most of it has no timetabled route, so public transit would equal walking almost everywhere.
- The whole island: the same problem, and the car areas from a highway node reach about 200 km², which is slower to draw.

The list is `reach15.METRO`. Trips can end outside the area: the timetable keeps every hop in Puerto Rico that leaves in the window.

## Speeds

| Mode | Speed | Source |
|---|---|---|
| Walking | 4.8 km/h | Common planning value |
| Bicycle | 14.5 km/h | Vienna map (estimate) |
| E-scooter | 12 km/h | Vienna map (estimate) |
| Car, empty streets | Free-flow speed by road class | `roads.py` `SPEED_KMH` |
| Car, rush hour | Free-flow speed × 0.55 (slider, 0.3 to 1) | Vienna's TomTom ratio, 16.5 ÷ 29.2 km/h (estimate) |

No Puerto Rico source was found for the three Vienna values. The page says so in a caution note above the map, marks the three modes with an asterisk and a striped bar, and repeats "estimate from Vienna" under each one. To replace a value, change `SPEED` in `site/js/reach15.js`, the note in `make_page.py`, and the test that pins the values (`tests/reach15.test.js`).

## Performance

In Node, in the cloud container where it was built, the six modes take 0.05 to 0.7 s per point (Bayamón centre is the slowest: the car on empty streets reaches about 200 km²). The page loads `roads.bin` (6.4 MB, about 3.4 MB compressed) and `reach15.json` (65 KB) before it draws; `dictionary_src/routes.json` budgets the page at 5,000 KB of data for that reason.
