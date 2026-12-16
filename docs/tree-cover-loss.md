# Tree cover loss, every year since 2001

Where Puerto Rico lost trees, and in which year: a share for every municipio and barrio, and a layer on the 2D map. GeoAI sources plan, step B (decision 91, `docs/geoai-sources-proposal-2026-11.md`).

**In one paragraph.** Puerto Rico lost 10.7% of the tree cover it had in 2000 in one year, 2017, the year of Hurricane María. No other year from 2001 to 2025 passed 0.25%. Most of that land still reads as trees in the land cover maps: the loss was damage to standing forest more than a change of land use. So the new trees of the land cover change map are not regrowth after María, which that map's legend had left open.

## The source

[Hansen Global Forest Change 2000-2025, version 1.13](https://storage.googleapis.com/earthenginepartners-hansen/GFC-2025-v1.13/download.html) (University of Maryland, with Google, USGS and NASA; March 2026), from Landsat images. License CC BY 4.0. Credit: "Source: Hansen/UMD/Google/USGS/NASA". Paper: [Hansen et al. 2013, Science 342: 850-853](https://doi.org/10.1126/science.1244693).

Three layers of tile 20N_070W are read, in pixels of 0.00025 degrees (about 30 m): canopy cover in 2000 (trees taller than 5 m, 0 to 100%), the year of loss, and land or water.

**What the publisher warns, and what we did about it**

| The publisher says | Here |
|---|---|
| Counts of pixels must not be used as a definitive estimate of area; the maps are a relative indicator of trends. | The published figures are shares of the tree cover of 2000, never hectares. |
| Years before 2011 have not been made again with the newer method. | 2001-2010 has its own color in the legend, and the texts say it. |
| An average of three years helps to read a trend. | Said in the dictionary. |
| Loss is a "stand-replacement disturbance", by any cause. | Never called deforestation: hurricane damage, fire and clearing all count. |

## How it is made (`treeloss.py`)

1. **Reading the file.** The GeoTIFF is in strips of one row, not tiles. `raster.strip_window` reads the header, then downloads only the rows over Puerto Rico in one request per layer.
2. **Tree cover in 2000** is the land pixels with 30% canopy or more, the cut-off Global Forest Watch uses: 59.1% of the land. Loss is counted only on them.
3. **Areas.** A pixel belongs to the 60 m cell of the observatory's grid that holds its center, and so to that cell's barrio. Municipios and Puerto Rico pool their barrios.
4. **The figure** (`tcl_year_pct`): pixels lost in the year, divided by pixels with tree cover in 2000. A barrio with less than 25 hectares of tree cover in 2000 has none (77 of 901).
5. **The image**: the cells where half of the land pixels or more lost their tree cover, with one color per year. The page reads the year back from the color, draws four periods and gives the exact year in the pop-up. Zoomed out it draws squares of 180 or 300 m, fainter where fewer of their cells lost tree cover: with every square in full color, one lost cell filled 25, and half of the island looked lost.
6. **Checks that stop the build**: tree cover in 2000 between 45% and 70% of the land; 2017 the peak, 5% to 20%; every other year under 1%; Río Grande and Jayuya lose at least ten times the share of Lajas and Guánica in 2017.

`python treeloss.py --check` rebuilds from `cache/treeloss/` and compares with the published files.

**A fix to the reader.** On five of the 2,640 rows of the canopy layer the decoder stopped with an error after every pixel was out: the file writes its end mark one bit narrower than the TIFF specification says. `raster.lzw_decode` now stops when the row is full (`tests/test_raster.py`).

## Results (2026-12-16)

| Period | Share of the tree cover of 2000 lost |
|---|---|
| 2001-2010 (older method) | 2.1% |
| 2011-2016 | 0.9% |
| 2017 | 10.7% |
| 2018-2025 | 1.1% |

In 2017 the losses follow the storm: Loíza 36.4%, Río Grande 33.8%, Jayuya 30.7%, Patillas 28.6% and Luquillo 28.4%, against 0.0% in Culebra, 0.1% in Lajas and 0.2% in Guánica. Hurricane Irma passed north of the island the same month, so 2017 holds both storms; the maps give a year, not a storm.

## Against the land cover maps

`python treeloss.py --landcover` compares the loss with the maps of `landcover.py`, two sources made from different satellites by different methods (`docs/analysis/treeloss-2026-12/landcover.json`).

**Land that lost its tree cover in 2017** reads as trees in 96.6% of its cells in the 2017 map, 94.8% in 2018, 96.3% in 2019 and 97.5% in 2024. A forest that lost its leaves and branches, or grew back as young trees, still reads as trees at 10 m. So a land cover map does not show María's damage.

**Share of the land that lost its tree cover, by what the change map says of it:**

| Land cover change | 2001-2016 | 2017 | 2018-2025 |
|---|---|---|---|
| Trees in both periods | 1.7% | 11.5% | 0.6% |
| Rangeland in both periods | 1.7% | 0.1% | 0.3% |
| Built area in both periods | 1.3% | 0.2% | 0.1% |
| Rangeland to trees | 4.6% | 0.8% | 0.3% |
| Built area to trees | 2.9% | 1.6% | 0.1% |
| Trees to rangeland | 3.8% | 1.0% | 16.3% |
| Trees to built area | 4.6% | 1.7% | 8.3% |

- **The new trees are not regrowth after María.** Only 0.8% of the land that went from rangeland to trees lost tree cover in 2017. The change map's legend had said part of them "may be regrowth"; it is corrected.
- **Part of the lost trees has a second witness.** Land that went from trees to rangeland, or from trees to built area, lost tree cover after 2017 far more often (16.3% and 8.3%) than land that stayed trees (0.6%). Most of those cells still have no loss in the Hansen maps, so they stay places to check.

## Not done here

- **Tree cover gain.** Hansen gives gain for 2000-2012 only, as one layer without years.
- **3D view:** no layer yet.
- The **"How the land changed" page** of section B.
