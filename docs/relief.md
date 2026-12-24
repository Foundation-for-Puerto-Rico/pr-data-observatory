# Shape of the ground (USGS lidar)

Code: `relief.py` (the pictures, run by hand), `site/js/terrain.js` (the map layer, loaded on first use). Data: `site/data/relief.pmtiles`.

## What visitors get

**Explore › Environment and climate › Shape of the ground (lidar)** (2D map, off by default; `index.html#l=relief`): the bare ground of Puerto Rico, without trees or buildings, drawn with light and shade. It shows what an aerial photo hides: sinkholes, terraces, old roads, stream beds and landslide scars. A checkbox in the legend makes it half see-through, so the streets and names of the base map show.

The base map "Shaded relief" (USGS National Map) also shows relief, but blurred when zoomed in (compared on 2026-12-24 in Arecibo, Old San Juan and Villalba). In this layer each dot is about 4.5 m of ground.

## How it is made

1. **Elevation:** the USGS 3DEP 1-meter model of the bare ground, project `PR_PuertoRicoUSVI_D24` (lidar flown from 27 December 2023 to 20 March 2025, public domain), the same as `lowspots.py`. The build reads the file's own 4 m averages from the 193 tiles of 10 km that touch the island, Mona included.
2. **Grid:** the web map's, at zoom 15. UTM zone 19 gives the land west of 66° W and zone 20 the land east of it; each fills the other's gaps. Each lower zoom averages the heights of the one above.
3. **Shading:** slopes by Horn's method, lit from four directions 45° high (half of the light from the northwest). Slopes under 30% are strengthened, up to 2.5 times, so the plains are not a blank gray. At zooms 8 to 12 all heights are exaggerated (3 to 1.4 times).
4. **File:** 9,708 WebP pictures of 256 pixels, zooms 8 to 15, in one PMTiles file of 44 MB. The browser asks only for the pictures in view, about 5 KB each. It is not in Blob Storage: the publishing step compresses the files it sends there, and a compressed file cannot be read by parts.

`python relief.py --check` checks the published file: size, number of pictures, zooms, and a picture at Cerro de Punta, Old San Juan, Vieques and Culebra.

## Limits

- Shades, not heights. For heights, the Contour lines layer or `base_data.py` (`docs/base-data.md`).
- Under dense forest few pulses reach the ground, so the surface there is smoother than the real one.
- Each rebuild adds about 44 MB to the repository's history. Rebuild only when USGS publishes newer lidar.
- Not a survey: not for the limits of a property.

## Rebuild

```
pip install -r requirements-basedata.txt
python relief.py          # about 4 GB of requests to USGS, some minutes, on a computer with 16 GB of memory
```

## Not done here

- The 1 m detail (zooms 16 and 17). It would take several hundred MB, more than the repository can hold.
- The layer in the 3D view, whose terrain comes from coarser tiles.
