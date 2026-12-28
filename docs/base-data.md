# The base data library

Code: `base_data.py`. Sources: `base_src/sources.json`. Nothing here is published on the site.

**What it is for.** The map shows finished layers. New analysis needs the raw maps under them: heights, trees, land cover, rain, soils. The library lists those sources, each one tried, and reads any of them for any municipio or barrio on one grid, so they can be compared cell by cell.

**Where the data are.** At their publishers. The library keeps the address and the way to read each source, and brings only the place asked for. The lidar model alone is tens of GB, so a copy of everything would cost money and go out of date. No account or key is needed.

## Use it

```
pip install -r requirements-basedata.txt
python base_data.py list
python base_data.py get ground rain100 landcover --place Utuado
python base_data.py get all --place "Utuado/Caguana" --cell 5
python base_data.py points --place Culebra
```

`get` writes to `cache/base/<place>_<cell>m/`: one GeoTIFF for each source, all with the same cells (EPSG:32161, meters); `summary.csv`, with the figures of each barrio; and `manifest.json`, with the source, license, dates and what was read. The files open in QGIS and ArcGIS. `--cell` is the size of the cells in meters (10 by default).

## What there is (tried on 2026-12-24)

| Source | What it is | Its own cells | Dates |
|---|---|---|---|
| `ground` | height of the bare ground, lidar (USGS) | 1 m | 2023 to 2025 |
| `height_after` | height of trees and buildings after María, lidar (USGS) | 2 m | 2018 to 2019 |
| `height_before` | the same before María | 2 m | 2016 to 2017 |
| `seabed` | land and sea floor near the coast (NOAA) | about 3 m | 2022 version |
| `photo` | aerial photo with infrared (USDA NAIP); none of Culebra | 0.3 to 0.6 m | 2021 to 2022 |
| `green` | greenness, Sentinel-2 | 10 m | last 12 months |
| `surface_heat` | surface temperature in the morning, Landsat | 30 m | last two summers |
| `radar` | radar echo, which sees through clouds, Sentinel-1 | 10 m | last 90 days |
| `landcover` | land cover, 9 classes (Impact Observatory) | 10 m | 2023 |
| `landcover_esa` | land cover, 11 classes (ESA) | 10 m | 2021 |
| `rain` | rain of the newest 12 months (CHIRPS) | about 5 km | monthly since 1981 |
| `rain100` | rain of a 100-year storm in 24 hours (NOAA Atlas 14) | about 90 m | 2006 study |
| `soil_water`, `soil_carbon` | what the top 30 cm of soil hold (USDA) | 10 m | 2020 |
| `tree_loss` | year the trees were lost (Hansen) | about 28 m | 2001 to 2025 |
| `open_water` | how often water was seen (JRC) | about 28 m | 1984 to 2021 |

`points` lists the files of the raw lidar points of 2023 to 2025 (squares of 1 km), for work that needs trees, buildings or power lines as they are now.

Already on the site, as shapes and tables to cross with these: barrios and municipios, census blocks with residents, roads, flood zones, soils by unit, streams and catchments, low spots (`site/data/`, listed in `registry.json`).

## Read before using a figure

- **Look at `covered_pct`.** Clouds, flight gaps and city soils leave holes. Two sources compare fairly only over the cells that both have.
- **Smaller cells add no detail.** Rain has cells of 5 km: a barrio gets the figure of its surroundings.
- **Do not subtract the two height maps.** The later flight fired about four times as many pulses, and against the raw laser points the difference of the two maps overstates the loss by about twice. `tree_height.py` compares the flights another way and corrects the result (`docs/tree-height.md`).
- **Each source's `cautions`** (English and Spanish) are in `base_src/sources.json`.
- **A figure from here is raw material.** To publish it, follow `docs/adding-data.md`: source, license, dictionary entry and checks. Findings about one home are never published.

## Checks

`python base_data.py check` reads every source around known places (El Yunque, Santurce, Cerro de Punta, Lago Dos Bocas, the Lajas Valley, San Juan Bay) and compares the median with what is expected there. On 2026-12-24 all passed. Run it before a new analysis: it says when a publisher moved or changed a file. `check --offline` checks only the library's own file; the tests run it.

## Add a source

Add a record to `base_src/sources.json`: `reader` says how it is read (`files` for fixed addresses, `newest` for a Planetary Computer collection, or a new function in `READERS`), `resample` how its cells are put on the grid (`smooth` for a surface, `mean` for a measure, `class` for classes, which are never averaged), and `expect` where to check it. Then run `check`. Only open data that need no account.
