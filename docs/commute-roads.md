# Commuters on the roads (decision 123)

Built 2026-12-05. About how many workers travel each road on their way to work on a weekday, for the whole island and for each municipio: the roads its residents take to work and the roads its workers come in by. It is the data behind the "Home and work" view, which replaces "Job centers and commuting" in the gallery.
The code is `commute_roads.py`, the tests are `tests/test_commute_roads.py`, the files are `site/data/commute_roads.geojson` and `site/data/commute_roads_municipios.json`. The model runs locally in about 10 minutes and needs `scipy` and `shapely`; `--reuse` redraws the files from `cache/commute_roads/model.npz` in seconds.

**An estimate** (decision 107 b): a road-network model, with a check and a range below. It counts **people on their way to work, not cars**: some share a car, some take the bus, and trips to school, shops and home are not in it.

## 1. Results

- 997,439 workers live and work in Puerto Rico (ACS 2016-2020); 532,691 of them work in a municipio other than their own.
- The model places **955,634** of them on the roads (96%). The rest are pairs of home and work cells too small to keep (under 0.2 workers), trips that start and end at the same road node, and trips the road graph cannot carry (from Vieques and Culebra to the main island).
- The average trip is **16.3 km** (range 17.1 km).
- The busiest stretch carries about **56,000** workers, in San Juan; PR-22 in Guaynabo carries about 53,000.
- Island file: 13,420 lines with 100 workers or more, in six classes: 5,455 under 500, 2,748 from 500 to 1,000, 2,783 from 1,000 to 2,500, 1,457 from 2,500 to 5,000, 682 from 5,000 to 10,000 and 295 with 10,000 or more.

Workers by municipio (`commute_roads_municipios.json`):

| Municipio | Live here | Work here | Leave for work | Come in for work |
|---|---|---|---|---|
| San Juan | 119,004 | 226,949 | 29,936 | 137,881 |
| Guaynabo | 34,049 | 54,694 | 20,945 | 41,590 |
| Ponce | 35,914 | 50,856 | 5,516 | 20,458 |
| … | | | | |
| Toa Baja | 26,633 | 14,430 | 20,127 | 7,924 |
| Trujillo Alto | 25,871 | 10,837 | 20,144 | 5,110 |
| Toa Alta | 26,788 | 5,998 | 23,436 | 2,646 |

"Live here" counts the residents who work anywhere in Puerto Rico, "work here" the workers who live anywhere in Puerto Rico. San Juan draws about 108,000 more workers than live there; Toa Alta sends out about 21,000 more than come in.

## 2. Method

1. **Flows.** The Census Bureau's County-to-County Commuting Flows, ACS 2016-2020, Table 1: workers by municipio of home and municipio of work, inside Puerto Rico. Those who live and work in the same municipio are counted too: they travel inside it.
2. **Where trips start.** A flow starts where its municipio's residents live: the 2020 Census blocks (`population_blocks.json`), gathered in cells of 0.02 degrees (about 2 km), each cell weighted by its residents (2,427 home cells).
3. **Where trips end.** It ends where its work municipio's business places are: the Overture places of the jobs-within-reach model (release 2026-10-21.0), gathered the same way, each place weighted alike (2,203 work cells). The Census Bureau says how many workers go from one municipio to another, not where in it.
4. **Path.** The fastest path on the road graph the map uses (`roads.bin`, OpenStreetMap), one-way streets one way, at the observatory's planning speeds (`roads.py`). Every worker of a pair of cells takes that one path (all or nothing): no traffic, no other routes, no transit.
5. **What a road carries** is the sum of the workers whose path uses it, both directions added. A municipio's "home" figures are the part of that sum its residents carry; its "work" figures, the part its workers carry.

## 3. Range and check

**Range** (`lo` and `hi` on each island line): the same model with each municipio's work ends spread over where its residents live instead of over its business places. It places 919,856 workers at 17.1 km a trip. A line's `lo` and `hi` are the lower and higher of the two figures.

**Check** (`notes.check`): the rank correlation (Spearman) between the model's workers and the cars the FHWA counted (HPMS annual average daily traffic, `traffic_roads.geojson`) on 3,827 counted stretches: **0.51** for both the central model and the range. Counted cars include every trip, not only trips to work, so the model is not expected to match them, only to rank roads in about the same order. 0.51 says it does so moderately.

## 4. Files

`commute_roads.geojson` (2.9 MB, 0.5 MB compressed; loaded when the layer is turned on): one line per run of road with the same rounded figure, 100 workers or more.
`v` the workers (two significant digits), `lo` and `hi` the range, `c` the class 1-6 (under 500, 500-1,000, 1,000-2,500, 2,500-5,000, 5,000-10,000, 10,000 or more). `notes` holds the totals, the check and the settings.

`commute_roads_municipios.json` (2.2 MB, 0.7 MB compressed; loaded when a municipio is picked): `ids`, `names`, the four counts above as lists in the order of `ids`; `floor`, the fewest workers a line carries (50); `to` and `from`, each `{municipio: [[municipio, workers], ...]}`, the eight municipios its residents work in most and the eight its workers come from most, itself left out; and `home` and `work`, each `{municipio: {v, g}}`: lines with 50 workers or more, `v` the workers of each line rounded to 1, 1.5, 2, 3, 4, 5, 6 or 8 times a power of ten (fewer steps join more road pieces into one line), `g` its points in 1/10,000 of a degree from (-68, 17), each after the first as the step from the one before.

Both files simplify lines to about 10 m. Settings measured for the municipio file (compressed size): 20 workers and 5 m, 1.4 MB; 50 workers and 5 m, 0.9 MB; 50 workers, nice steps and 10 m, 0.7 MB (chosen); 50 workers, nice steps and 20 m, 0.55 MB.

## 5. Limits

- The flows are of 2016-2020; the roads and the business places are of 2026.
- All or nothing: on a road with a parallel route of about the same time, the model puts everyone on one.
- Business places are weighted alike: a large employer counts as much as a corner shop. The range shows how much that matters.
- Vieques and Culebra: their roads carry only their own residents; the ferry is not in the road graph.

## 6. Refresh

`python commute_roads.py` (refresh unit `commute_roads`), after `python jobs_reach.py --refresh` when a new release of the flows comes out. `python commute_roads.py --check` rebuilds and exits 1 when the published files differ. `build.py` redraws from the model cache when it exists and keeps the published files when it does not.
