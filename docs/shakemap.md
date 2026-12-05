# Shaking of the strongest earthquakes (decision 121)

The **Shaking of the strongest earthquakes** layer of the 2D map and the 3D view (Layers tab, Hazards): how hard the ground shook, by Modified Mercalli intensity, for each earthquake of magnitude 5 or more around Puerto Rico that has a USGS ShakeMap. One earthquake is drawn at a time; the picker under the layer chooses it. The first choice is the magnitude 6.4 of 2020-01-07.

## Source

USGS **ShakeMap**, listed by the ComCat event web service (`https://earthquake.usgs.gov/fdsnws/event/1/`, `producttype=shakemap`). No key. US Government work, public domain.

On 2026-12-04, 21 earthquakes of magnitude 5 or more in the box of `environment_series.py` have a ShakeMap. Eighteen are from 2010 to 2020; 15 of them are from the 2019-2020 southwest sequence. The 1918, 1920 and 1943 earthquakes come from USGS's **ShakeMap Atlas**, rebuilt from historical accounts and a model.

## Method

`shakemap.py` reads each earthquake's preferred ShakeMap. It prefers a ShakeMap 4 product when one exists; the 2010-12-24 earthquake has only a ShakeMap 3. From that product it reads:

- the intensity contours: `cont_mmi.json`, or `cont_mi.json` for ShakeMap 3;
- the grid: `coverage_mmi_medium_res.covjson`, or `grid.xml` for ShakeMap 3.

The contours at the half steps (3.5, 4.5 … 8.5) and the edge of the grid are turned into polygons (shapely's `polygonize`). The intensity of each polygon comes from the contours around it:

- A polygon between two contours takes the intensity between them: between 5.5 and 6.5, VI.
- A polygon beside a single contour (the strongest band, or the weakest) takes the side the grid's value at its inner point is on. The contours and the grid disagree slightly near the edges, so the contours decide whenever they can.

Bands below IV are left out. IX and above form one band. Each band is simplified to about 400 m (0.004 degrees), finer than the grid (about 1.8 km).

`--refresh` reads the list again and each event's preferred product. The cache keeps each version under its own name, so a revised ShakeMap is read anew. It runs in the refresh unit `environment`.

## What is published

`site/data/shakemap.geojson`, 79 KB (18 KB compressed; it loads only when the layer is switched on):

- `features`: polygons with `e` (USGS's event id) and `c` (the intensity, 4 to 9; 9 is IX or more). The bands of one earthquake go from the weakest to the strongest, so the strongest is drawn on top.
- `events`: one row per earthquake, newest first: `id`, `m` (magnitude), `t` (UTC date), `mx` (the strongest band), `a` (1 for a ShakeMap Atlas map) and `v` (the ShakeMap's version).
- `notes.default`: the map's first choice.

## On the map

`core/facilities.js`, layer `shaking`, an area layer with `area.events`. The legend's picker (`data-fac-measure`) sets `area.pick`.

- 2D: Leaflet redraws the layer through its `filter` (`areaKeep`).
- 3D: MapLibre sets a layer filter (`areaFilter`).

The colors are USGS's own for intensity IV to IX, the scale readers know from its maps. The pop-up gives the intensity and the words for it (from light to violent), the earthquake, whether USGS estimated the map from recordings or rebuilt it in its Atlas (from recordings, or from historical reports for 1918, 1920 and 1943), and a link to the ShakeMap at USGS.

## Checks

- 2026-12-04: 21 earthquakes, 66 bands. The M6.4 of 2020-01-07 reaches VIII; the 1918 earthquake reaches IX or more.
- `tests/test_shakemap.py`: the bands of a made-up circular earthquake (one per intensity, in the right ring, not overlapping) and the published file.
- `tests/facilities_shaking.test.js`: the picker, the filter, the classes, the legend, the pop-up and the note.

## Limits

- Intensity is an estimate from seismic stations, people's reports and a model, more certain near stations.
- The 1918, 1920 and 1943 maps are rebuilt from history. USGS's Atlas also holds newer maps (most of the 2020 ones), rebuilt from recordings; the pop-up says which.
- Intensity below IV is not drawn.
- A past earthquake's shaking is not a forecast.
- PAGER loss estimates and Did You Feel It? reports are not used (decision 121).

## Rebuild

```
python shakemap.py --refresh
python shakemap.py --check
```
