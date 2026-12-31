# Outdoor spots: waterfalls, river pools and trails

Added 2026-12-31. `site/data/outdoor_spots.geojson`, built by `outdoor_spots.py`. Map layer `outdoor` (Environment, also Visitor economy), off by default, in both views.

**This layer is a draft. It copies a private website's list, and FPR has not reviewed its use.** The dataset record carries an open license review (`dictionary_src/datasets.json`, owner role `legal-reviewer`). FPR has not adopted a position on the source. A pin does not show that a place is open, legal to enter or safe.

## What it holds

One point for each of the 101 spots that the website hikepr.com listed on December 31, 2026, in 48 municipios: 33 waterfalls, 35 river pools or swimming holes (charcos), 10 caves, eight spots on the coast, two petroglyph sites and 13 trails, peaks and others.

From the site, kept as written:

| Field | What it is |
|---|---|
| `id`, `name` | The site's own id and name for the spot |
| `area` | The site's words for where the spot is |
| `level` | `easy` (28), `moderate` (27), `challenging` (11), or `unrated` (35) when the site calls the spot not yet scouted: a pin from a shared map with no trip report |
| `tags` | The site's tags, in English |
| `water_pin` | True (22 spots) when the site says the pin marks the water and not the parking |

Worked out by the observatory from its own layers and from two open sources:

| Field | What it is | Source |
|---|---|---|
| `kind` | The first of waterfall, swimming hole, cave, petroglyphs and coast that the tags name, else other | the site's tags |
| `municipio`, `geoid` | The municipio whose outline holds the pin; the nearest one for the four pins that fall off the generalized coast | Census 2020 outlines |
| `prot`, `prot_access` | The protected area that holds the point (30 spots) | PAD-US and DRNA protected areas |
| `flood_zone` | The FEMA special flood hazard zone that holds the point (13 spots: six VE, four A, three AE). Zone X is not written: it holds nearly every other point and says nothing | FEMA National Flood Hazard Layer |
| `gauge`, `gauge_name`, `gauge_km` | The nearest USGS river gauge in a straight line, 0.2 to 23.7 km away. It may be on another river | USGS Water Data |
| `osm`, `osm_name`, `osm_kind`, `osm_m` | The nearest OpenStreetMap feature of the cross-check within 300 m (31 spots) | OpenStreetMap, Overpass API |
| `gnis`, `gnis_name`, `gnis_class`, `gnis_m` | The nearest feature of the federal list of place names within 500 m, of a class one point can stand for (19 spots) | USGS Geographic Names Information System |

## What the site says about itself

Read through Firecrawl on 2026-12-31. The site is one page; its data is one file, `spots.js`. Its footer says: "Spot details come from local hiking groups and public maps. Places on private land are left off." It carries this warning, which the layer repeats in every pop-up and in its notes: "Rivers rise fast after rain. Stay out of the water when it turns brown or starts rising, even if the sky above you is clear."

The site states no license, no terms of use, no copyright line and no operator. Its robots.txt allows every path.

## The cross-check

The request was to cross-check the list with other data online. Two open sources were used:

- **OpenStreetMap** (ODbL): waterfalls, cave entrances, bathing places, swimming areas, trailheads, archaeological sites, and features whose name starts with Charco, Cascada, Salto, Chorro, Cueva, Poza or Cañón, 169 in Puerto Rico on 2026-12-31. A feature within 300 m of a pin is named in the pop-up with its distance.
- **USGS GNIS** (public domain): the 5,818 domestic names of Puerto Rico. Only classes that one point can stand for are used (falls, summit, spring, lake, cliff, beach, cape, island, arch, pillar, rapids), within 500 m.

A match shows that another source has a feature close by, not that it is the same place. No match does not show that a spot is wrong: neither source has many of Puerto Rico's river pools.

**Not used:** commercial hiking websites and apps (AllTrails, for example) and travel blogs. Their trail descriptions, ratings, photos and reviews are their own licensed content, and the repository takes open data only (docs/adding-data.md). Nothing was copied from them.

## Limits

- **Nobody at the observatory visited a spot or checked a pin on the ground.**
- **A pin is not permission.** The site says it leaves off places on private land. The observatory did not check that. A point inside a protected area may still be closed.
- **People drown in river pools.** Flash floods reach a pool from rain that fell upstream. The gauge named in the pop-up is the nearest in a straight line; it may be on another river and says nothing about the water at the spot.
- **35 spots are unscouted.** The site itself says so. The place may not be where the pin is.
- **16 spots are tagged cave or petroglyphs.** Exact locations of archaeological sites can invite damage. The open review asks whether they should be drawn.
- **The site's drive times are not read.** They depend on a starting point the site picks.
- **A place with no pin** is only a place the site does not list.

## Open decisions (the license review)

1. Whether FPR may republish the list of a website that states no license.
2. Whether to publish pins of river pools and cliff jumps at all, given the risk of drowning and flash floods.
3. Whether the cave and petroglyph sites should be drawn.

Until a person at FPR decides, the pull request stays a draft and nothing is merged.

## What would be better

An official list of trails with a public manager and a stated status: the trails of El Yunque National Forest (USDA Forest Service) and of the Commonwealth forests (DRNA). The wanted-data row `outdoor_spots` names this gap.

## Rebuild

`python outdoor_spots.py --refresh` reads the three sources again; `python outdoor_spots.py --check` compares the published file with the cache. No rebuild is scheduled (`refresh/sources.json`, static). From some networks hikepr.com does not pass certificate checks; the build stops there and does not skip them.
