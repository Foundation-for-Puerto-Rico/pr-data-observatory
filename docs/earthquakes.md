# Earthquakes map layer (decision 121)

The **Earthquakes** layer of the 2D map and the 3D view (Layers tab, Hazards): every earthquake of magnitude 2.5 or more since 2000 around Puerto Rico, with the last 30 days read live from USGS when the layer is switched on.

## Source

USGS **ComCat** earthquake catalog, FDSN event web service (`https://earthquake.usgs.gov/fdsnws/event/1/`). No key. US Government work, public domain. ComCat carries the Puerto Rico Seismic Network's locations: 2,005 of the 2,013 events of 2025 are network `pr`, so no separate PRSN source is read.

`earthquakes.py` asks for each year (magnitude 2.5 or more, event type earthquake, the box of `environment_series.py`: 17.4 to 19.0 N, 68.4 to 64.9 W) and keeps `cache/earthquakes/comcat_<year>.json`. `--refresh` reads the last two years again. It runs in the refresh unit `environment`, with the yearly counts of `hazard_series.json`, from the same catalog.

## What is published

`site/data/earthquakes.geojson`: one point per event, largest first (drawn underneath). Properties:

- `id`: USGS's event id (the pop-up links to `earthquake.usgs.gov/earthquakes/eventpage/<id>`).
- `m`: magnitude, one decimal; `mt`: its type (`md` duration, `ml` local, `mb` body wave, `mw` moment).
- `d`: depth, km.
- `t`: time, UTC, to the minute.
- `mu`: the municipio that holds the epicenter or, offshore, the nearest within 25 km (as `hazard_series.json` places them); empty farther out.
- `w`: `seq` for the southwest sequence (2019-12-28 to 2020-12-31), only on those events.

Epicenters are kept to 3 decimals (about 100 m), well inside a location's uncertainty. About 4.3 MB, 0.5 MB compressed; it loads only when the layer is switched on.

## On the map

`core/facilities.js`, layer `quakes`. Before the layer is drawn (`GAUGE.quakes.first`), the browser asks ComCat for the last 30 days (one request, magnitude 2.5 or more, the same box, at most every ten minutes). An event the file does not have is added; one it has takes the catalog's newest magnitude and depth. Every event of the last 30 days is drawn red; the 2019-2020 sequence orange; the other years blue (ColorBrewer RdYlBu). The radius is 1.5 + 2.2 × (magnitude − 2.5)^1.25 pixels. If USGS does not answer, the file stands and the note says so.

**Minimum magnitude (2026-12-14).** A picker in the layer's legend, "Magnitude shown", draws all the earthquakes (2.5 and above, the default) or only those of magnitude 3, 4, 5 or 6 and above. The map, the note's counts ("N earthquakes of magnitude X or more since 2000; M in the last 30 days"), the periods in the legend and the size circles follow the choice, in the 2D map (Leaflet filter, `areaKeep`) and in the 3D view (MapLibre filter, `pointFilter`). The choice is in the address as `qm=3`, `qm=4`, `qm=5` or `qm=6` while the layer is on (`docs/view-state.md`); all magnitudes write no key. In the file of 2026-12-04: 24,962 events at 2.5+, 9,821 at 3+, 299 at 4+, 22 at 5+ and 1 at 6+ (the M6.4 of 2020-01-07); the live events of the last 30 days add to these.

## Checks

- 2026-12-04: 24,962 events since 2000, 17,237 placed in a municipio, 6,600 in the 2019-2020 sequence; strongest M6.4 on 2020-01-07 (`pr2020007007`).
- `tests/test_earthquakes.py`: the events placed in a municipio, by year, equal the island values of `quakes_m25` in `hazard_series.json` for every year.
- `tests/facilities_quakes.test.js`: the live read, the failure, the colors, the radius, the pop-up and the legend; the counts at each minimum magnitude against the file, and the note, legend and 3D filter that follow it.
- `tests/viewstate.test.js`: `qm=` read, written, kept by the other view and taken out for all; the wiring in both views.

## Limits

- Magnitude is the size of the earthquake, not the shaking at a place.
- Magnitudes and locations are revised for days after an event.
- Smaller earthquakes (below 2.5) are not drawn.
- Did You Feel It? reports are not used: they are people's answers, and most places have fewer than 10 (decision 121).

## Rebuild

```
python earthquakes.py --refresh
```
