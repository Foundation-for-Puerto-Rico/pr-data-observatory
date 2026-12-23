# Low spots where rain can pool (USGS lidar)

Code: `lowspots.py` (the data, run by hand), `site/js/terrain.js` (the map layer, loaded on first use). Data: `site/data/low_spots.geojson`.

## What visitors get

**Explore › Hazards › Low spots where rain can pool** (2D map, off by default): the hollows of the ground that have no way out over the surface. The legend colors them by **depth** or by the **runoff that fills them**. Sinkholes that USGS geologists checked have their own color. A click gives the greatest depth, the area, the water it can hold and the runoff that fills it.

**What it is not:** a flood zone or a forecast. It shows where the shape of the ground can hold water, not where or when it will flood. River floods and storm surge are not in it. The official flood zones are FEMA's (`flood.geojson`).

## How it is made

1. **Elevation:** USGS 3DEP 1-meter model of the bare ground, project `PR_PuertoRicoUSVI_D24`: lidar flown from 27 December 2023 to 20 March 2025, published on 24 June 2026, public domain. The build averages it to cells of 2.5 m (146 tiles of 10 km).
2. **Low spots:** [lidar-rs](https://github.com/opengeos/lidar-rs) 0.8.0 (Wu and others) fills each hollow to the level where it would spill over. The depth is that level minus the ground. Kept: 0.3 m deep or more and 1,000 m² or larger. A hollow nested in a larger one counts as the larger one.
3. **Windows:** each 10 km tile is worked with 2.5 km of its neighbors around it, and gives the low spots whose own point is inside it. UTM zone 19 gives the land west of 66° W, zone 20 the land east of it.
4. **Lakes and ponds left out:** lidar tiles draw standing water dead flat. A low spot at least half dead flat is water already (132 of them). One that is partly water stays.
5. **Runoff to fill (mm):** the volume divided by the land that drains straight to the low spot. Runoff is the rain that does not soak in, so the rain needed is always more. Water that arrives from another low spot that spills over, or from a river, is not counted. There is no figure for sinkholes, which drain underground, or where that land reaches the edge of the window (67 low spots).
6. **Sinkholes:** a low spot is marked as one when at least a tenth of it lies in the USGS inventory of the northwest karst (Doctor, Smith and Cox, [doi 10.5066/P9FEGQZG](https://doi.org/10.5066/P9FEGQZG)): 41,677 outlines from lidar of 2018, checked by a geologist. Elsewhere, a sinkhole can be drawn as an ordinary low spot.
7. **Outlines** are simplified to about 7.5 m, without the dry patches under 500 m² inside them. The figures are computed before that.

## Results (2026-12-23)

| | |
|---|---|
| Low spots | 36,617 (527 km² in all) |
| Of them, sinkholes in the USGS inventory | 9,432 |
| With a runoff figure | 27,118; half of them fill with 26 mm of runoff or less |
| File | 16.9 MB, 3.6 MB compressed, loaded only when the layer is switched on |

Many of the low spots that fill with a few millimeters are dips in the beds of streams.

## Checks

- **Against the USGS sinkholes:** of the 13,417 outlines of 1,000 m² or more, 99.5% have at least half of their area inside a low spot found here. The inventory used other lidar (2018), another method and a geologist's review. The build stops under 90%.
- **The land that drains to each low spot** was computed again with a separate program (a priority flood written for the check) in two windows, one of 3.5 by 3.5 km and one of 3 by 3 km, with 102 low spots. The total area agreed within 0.1%, and the middle 90% of the low spots within 1.5%.
- **Not checked:** the layer has not been compared with records of streets or homes that flooded. That is the next step before anyone uses it to choose sites.

## Limits

- Lidar sees the shape of the ground, not storm drains, culverts or pumps. A low spot behind a road may empty through a pipe.
- Mona is not included.
- No low spot under 1,000 m² is drawn, so street corners and yards that pond are missing.

## Rebuild

```
pip install -r requirements-lowspots.txt
python lowspots.py            # reads about 146 tiles, then about 15 minutes on 4 cores with 16 GB of memory
python lowspots.py --check    # the published file keeps its rules (no network)
```

lidar-rs is GPL-3.0. It is used as a tool on the computer that builds the data; none of its code is in this repository or on the site. Rebuild only if USGS publishes newer lidar: it would be a new project, named in `PROJECT`.

## Not done here

- How water spills from one low spot to the next in a storm (lidar-rs can simulate it).
- Residents, homes or roads inside low spots, by barrio.
- The layer in the 3D view.
