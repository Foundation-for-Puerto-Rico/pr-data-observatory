# Puerto Rico topography rollout

## 1. Map preview
Explore > Environment and climate > Land > Contour lines. At zoom 9 or closer, enable Color by elevation or click for an approximate height. Retain existing slope, shaded relief, contours and 3D controls. Use the same AWS Terrain Tiles as contours. Heights vary by zoom. Zero and negative values are suppressed because the tiles include ocean depths. Low coastal land can be omitted. No hazard or parcel decisions.

Before releasing, check Spanish and English on mobile and desktop, toggle during zoom, test missing tiles, and check memory after repeated pans. Test the legend against both light and dark maps. Decide whether to promote the preview to a standalone layer with shareable state.

## 2. Validate local ground data
Start with the [USGS post-Maria DEM](https://www.fisheries.noaa.gov/inport/item/60105). Inventory tiles, acquisition dates, units, vertical datum, voids and coverage including smaller islands. Pilot San Juan, Jayuya and Vieques. Compare against existing terrain at matched scales. Record bias, median absolute differences, outliers, download sizes and tile hosting costs. Keep gaps explicit. Use an independently checked land mask before displaying low or negative elevations. Publish derived tiles with source metadata only after review.

## 3. Evaluate surface comparison
Check [GEM-15 v1.1](https://developers.google.com/earth-engine/datasets/catalog/projects_climate-and-sustainability_assets_gem-15_v1_1) coverage, license, attribution and quality in those areas. Use matched GEM ground and surface grids for the swipe preview. Align vertical references, dates and grid spacing before comparing with lidar. Check urban, forest and shoreline artifacts. Label the difference as estimated above-ground height. Retain existing 3D terrain until performance and coverage pass review.

## 4. Analysis
After validation, add elevation profiles and area summaries with coverage percentages. Reuse existing slope indicators. Review uncertainty and population allocation before publishing exposure estimates.
