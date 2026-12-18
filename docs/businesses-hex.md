# Businesses by hexagon of 1 km² (2026-12-18, decision 136, item E7)

`businesses_hex.py` writes `businesses_hex.geojson`, the map layer `businesses` (`lyBusinesses`), in the Economy group, in the 2D map and the 3D view. It is off by default. A menu under the layer picks what shades the hexagons: all businesses, or one group of them.

The hexagons are the observatory's grid (`hexgrid.py`, the same cells as `site/js/core/hexbin.js` and the hexagon grid layer): every cell is 1 km², so a count per cell is a count per km².

## What is counted

The business listings of Overture Maps' Places theme (release 2026-12-16.0, downloaded 2026-12-18; the same download as the tourism places, `cache/overture_pr_places.geojson`):

| Group | Field | Overture taxonomy, first level | Businesses | In the cells drawn |
|---|---|---|---|---|
| All businesses | `b` | the five groups below | 57,602 | 55,113 |
| Food and drink | `f` | `food_and_drink` | 19,996 | 18,819 |
| Shopping | `s` | `shopping` | 13,470 | 13,048 |
| Services | `sv` | `services_and_business`, `lifestyle_services` | 15,096 | 14,481 |
| Health care | `hc` | `health_care` | 7,605 | 7,528 |
| Lodging | `lo` (in `b`, no menu item: the tourism places layer shows lodging) | `lodging` | 1,435 | 1,237 |

Of the 111,955 listings in the download, the build leaves out 35,006 that are not businesses (schools, churches, parks, government offices, monuments, transport stops, natural features), 16,593 with Overture's confidence under 0.5 (the floor of `essentials.py`), 2,753 that are homes, housing, holiday rentals or sensitive places by the rules of `places_privacy.py` (`docs/places-privacy.md`), and 1 marked closed.

## Rules

- **Counts only** (decision 136, E7). No name, point, address or contact of any listing is published.
- **A floor of 3.** A hexagon is drawn only with 3 businesses or more. One or two listings can be a business run from a home; with three, no single listing can be read off the cell. 1,900 cells with 2,489 businesses are left out; the notes count them.
- **The build stops** when a listing carries a licence other than the three of `docs/overture-licences.md`, or when fewer than 50,000 businesses come out (the download changed).

## What the layer does not say

- **A directory, not a census.** Overture's places come mostly from Meta's business pages. A business that closed may still be listed and one that opened may be missing; chains and offices list every branch. The Census Bureau's County Business Patterns count establishments by municipio with employees; this layer counts listings.
- **Duplicates** are not merged (the tourism places merge them, `build.py dedup()`), so a business listed twice counts twice.
- **Size is not in it.** A cell with a mall and a cell with a row of small shops can hold the same count.

## Classes

All businesses: 3-4, 5-9, 10-24, 25-74, 75 or more. The four groups share one set of classes, so a color means the same count in every group: none, 1-2, 3-5, 6-14, 15 or more. The busiest cells are Old San Juan (638 businesses), Hato Rey and Santurce (455) and the center of Caguas (411).

## How it is built and refreshed

`python businesses_hex.py` builds the file from the cached download (no network); `--check` rebuilds in memory and fails if the published file would change. `tests/test_businesses_hex.py` checks the published file without the cache (the floor, counts only, the notes, the grid, the map's measures) and the rules on made-up listings; the rebuild test skips without the cache. The `places` refresh unit (a new Overture release) now ends with `python businesses_hex.py`.
