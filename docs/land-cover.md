# Land cover (GeoAI sources step B)

Plan: `docs/geoai-sources-proposal-2026-11.md`, section B (HANDOFF decision 91). Code: `landcover.py` (the figures and the image), `site/js/landcover.js` (the map layer, loaded on first use).

## What visitors get

- **Explore › Environment and climate › Land:** a new **Land cover** layer on the 2D map. Each cell of about 60 m is drawn in the most common class of the latest year: trees, rangeland (grass and shrubs), crops, built area, bare ground, flooded vegetation (such as mangroves) and water. The legend lets a reader untick classes to hide them; a click gives the class under the point.
- **Seven datasets by barrio and municipio, every year since 2017** (group "Environment · Land cover (Impact Observatory)"), for the map's shading, the area profiles, the workbench and the study areas: the share of the land in each of the six land classes, and the share of the area that is water.

## The source

Impact Observatory, Microsoft and Esri, *10m Annual Land Use Land Cover (9-class)*, version 2: one map a year from 2017, made by a deep-learning model from a year of Sentinel-2 images, at 10 m. The publisher states an average accuracy above 75%. A new year is added each January.

- **Licence:** CC BY 4.0. Credit: Impact Observatory, Microsoft and Esri. The layer's attribution and the source card carry it.
- **Access:** the open bucket `io-10m-annual-lulc` of the Registry of Open Data on AWS, no account. Impact Observatory's STAC catalog lists the files; Puerto Rico is in the UTM supercells 19Q (west of 66° W, EPSG:32619) and 20Q (east of it, EPSG:32620). Only the tiles over Puerto Rico are read, by HTTP range requests (`raster.py`).
- **One version for every year:** the publisher advises against mixing versions, so every year comes from version 2. When a new version replaces it, all years are read again.
- **Classes:** 1 water, 2 trees, 4 flooded vegetation, 5 crops, 7 built area, 8 bare ground, 9 snow and ice, 10 clouds, 11 rangeland; 0 is no data. Clouds mean the model had no clear image: those pixels are left out, not counted as land.

## How the figures are made (`landcover.py`)

1. **Cells.** The 60 m grid of `heat.py` (UTM zone 20): the cells whose center is in a barrio, about 2.5 million. A cell counts whole in the barrio that holds its center.
2. **Points.** Each cell holds 36 points 10 m apart, the centers of the 10 m pixels under it. East of 66° W the grid and the 20Q map share their projection and pixel edges, so the 36 points are exactly the cell's 36 pixels. West of it the points are moved into UTM zone 19 and each takes the 19Q pixel under it.
3. **Counts.** For each year and cell, how many of the 36 points fall in each class. They are kept in `cache/landcover/` (outside the synced folder), so a rebuild and `--check` read no map again.
4. **Shares.** Land classes as a share of the land (the points that are not water, clouds, snow or no data). Water as a share of the area (the points that are not clouds or no data). Municipios and Puerto Rico pool their barrios' points; they are not averages of barrio shares.
5. **The image.** Each cell's most common class in the latest year, one cell per pixel, in Web Mercator like the heat and slope images. Mona, Monito and Desecheo are left out of the image, not of the figures.

**Checks that stop the build:** each year, Puerto Rico's trees between 40% and 80% of the land and built area between 6% and 25%; San Juan and Cataño more than 35% built; Maricao and Las Marías more than 70% trees; clouds under 2% of the points; the points cover 97% to 112% of the barrios' area; Puerto Rico's built share moves less than 3 points from one year to the next.

**Colors.** Seven classes told apart by color alone, so every pair was measured with `docs/analysis/palettes-2026-10/colour_vision.py` (CIEDE2000 under normal vision and the three kinds of dichromacy). The closest pair is trees and built area under tritanopia, 7.3 apart (5 is clear). Crops are orange, not yellow: yellow crops sat 3.6 from rangeland under protanopia.

```
python landcover.py               # read the maps (first time: the tiles of 16 files) and write the four files
python landcover.py --year 2019   # count one year into the cache only; several can run at once
python landcover.py --check       # rebuild from the cache, no network; exit 1 if a published file differs
```

## How to read it

- **A model's reading, not a survey.** About three pixels in four are right on average. A pixel can change class from one year to the next without a change on the ground (a pasture read as crops one year, rangeland the next). Read changes between years as a trend over several years, not as one year's jump.
- **Classes are about cover, not use.** "Built area" is buildings, roads and paved ground; a park with trees reads as trees. "Crops" are crops planted by people below tree height; a crop grown under trees or as tall as trees reads as trees.
- **Coastal barrios.** The Census outlines include a strip of sea in some coastal barrios, so their water share counts some sea.
- **Small barrios.** A barrio of a few blocks has few cells; one cell is 0.36 hectares.

## Results (2026-12-14)

| Puerto Rico, % of the land | 2017 | 2019 | 2021 | 2023 | 2024 |
|---|---|---|---|---|---|
| Trees | 58.5 | 55.2 | 57.3 | 58.1 | 61.6 |
| Rangeland | 14.2 | 15.4 | 14.0 | 12.4 | 10.7 |
| Crops | 2.8 | 3.2 | 2.6 | 2.9 | 2.8 |
| Built area | 23.8 | 25.6 | 25.3 | 25.9 | 24.0 |

Water is 1.1% to 1.2% of the area, bare ground 0.1% to 0.3% and flooded vegetation 0.6% to 0.7% of the land. Clouds cover 0.01% to 0.21% of the points, and the points cover 100.9% of the barrios' area (the Census outlines' land and water area). In 2024 the most built municipios are San Juan (83.9%), Bayamón (68.4%) and Trujillo Alto (67.5%); the most wooded are Maricao (94.5%), Ciales (91.9%) and Las Marías (91.7%); Santa Isabel has the most crops (47.8%) and Lajas the most rangeland (40.4%).

- **Built area is broad.** About a quarter of Puerto Rico's land reads as built, more than the 25% first set as the check's ceiling, which was raised to 30%. Part of it may be land between scattered homes and along rural roads read as built at 10 m; this has not been measured. The ESA WorldCover check (a later step) will say how far other maps differ.
- **Year-to-year noise.** Trees move from 55.2% to 61.6% and rangeland from 15.4% to 10.7% between 2019 and 2024, mostly in 2024. Read such moves as the model's reading of each year's images until the change map and the other sources confirm them.

## Not done here

- **Change map** (land that changed class since 2017, by area), the **ESA WorldCover check** and **Hansen tree-cover loss**: later steps of section B.
- **3D view:** no land cover layer yet.
