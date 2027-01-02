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

## Trails as lines (added 2026-12-31)

`outdoor_trails.py` builds a second file, `outdoor_trails.geojson`, from two open sources. It is its own map layer, "Hiking trails: Forest Service and OpenStreetMap", off by default.

| Source | What is read | License | Count on 2026-12-31 |
|---|---|---|---|
| USDA Forest Service, National Forest System Trails | The trail lines inside Puerto Rico's box: the trails of El Yunque, with the agency's number, name, miles, trail class, surface and typical grade | A work of the U.S. government; the layer's metadata states access constraints of "None" | 15 trails, 17.5 miles |
| OpenStreetMap, through the Overpass API | Relations tagged `route=hiking` or `route=foot`, and ways tagged `highway=path` that carry a name | ODbL 1.0 | 58 routes and 198 named paths, 544.6 km as mapped |

Rules of the build:

- One Forest Service feature per trail number; the pieces of one trail are joined and their miles added. A stub with no length is left out (1 on 2026-12-31).
- From OpenStreetMap, nothing tagged `access=private` or `access=no`, no way with the tags of the Census TIGER road import, no path named as a street, no path under 100 meters, and no named path that a route already holds.
- An OpenStreetMap line with 80 percent of its points within 60 meters of a Forest Service trail is the same trail. It is not drawn twice: the Forest Service trail keeps the OpenStreetMap id as a cross-check (7 of the 15 trails).
- The Forest Service's length is the agency's figure. An OpenStreetMap length is worked out from the line, so a trail mapped in part reads shorter than it is.
- Each outdoor spot names the nearest of these lines within 300 meters of its pin (30 of 101 spots). A spot with no line that close names none.

A line does not show that a trail is open, maintained, legal to enter or safe. El Yunque closes trails after storms and landslides. The OpenStreetMap lines include town walking routes and mountain bike trails, because mappers tag them the same way, and they can cross private land that no mapper marked.

**AllTrails was not used.** Its terms of service (updated December 17, 2025, https://www.alltrails.com/terms) forbid copying its content and reading the site with automated tools, so nothing was taken from it.

## Photos (added 2026-12-31)

19 spots and 3 Forest Service trails show a photo in their pop-up. The list is `outdoor_src/photos.json`, kept by hand. A photo is in it only when all three hold:

1. It is a file of Wikimedia Commons under CC BY 4.0, CC BY-SA 4.0, CC BY 2.0, CC BY 3.0, CC BY-SA 3.0 or CC0, or in the public domain. Each of these has a record in the register of licenses (`dictionary_src/licences.json`), and each license in use has a source of its own (`commons_photos`, `commons_photos_by2`, `commons_photos_by3`, `commons_photos_bysa3`).
2. The file's own title, description or category names the place. The register keeps those words (`names`).
3. A reviewer looked at the picture and it shows what its description says (`shows`, `seen`).

A photo is never attached because it was taken close by. The search of 2026-12-31 looked on Wikimedia Commons by coordinates (within 800 meters of each pin) and by name, and the candidates were looked at one by one. Examples of what the review turned away: a photo of "Playa Escondida" in Manatí offered for the Playa Escondida of Fajardo; photos of plants, birds and road signs taken near a pin; a photo titled "La Mina Falls" whose picture does not match that waterfall; a photo whose stated license looked doubtful; and two photos of La Coca Falls in which the visitors can be recognized.

The older versions (2.0 and 3.0) were admitted on 2026-12-31 at the project lead's request, after their texts were read. They ask for the title of the work with the credit, so the pop-up gives the title of every photo. Four photos came in this way: Playa Colorá, Cueva Ventana, El Mangó and La Coca Falls (shown with the listing "El Yunque waterfalls", which names it). No photo under CC BY-SA 2.0 is in use, so that license has no record.

A third search, also on 2026-12-31, looked each spot up under the other names it goes by (the Spanish or official name, and Commons categories). It added eight spots. Left out there: a photo of a hotel pool filed as Baños de Coamo, photos whose file names suggest they were copied from an agency's website, and photos that name only the river or the municipio of a spot.

Photos kept on Flickr and other sites were not searched: Openverse, the search service that covers them, allows 10 searches a day without a key.

**Google Maps photos are not copied.** Google's terms for Google Maps (last modified January 27, 2026, https://maps.google.com/help/terms_maps/) say a user may not "copy the content", "mass download or create bulk feeds of the content", or use Google Maps "to create or augment any other mapping-related dataset". The pop-up of a spot has a link that opens the point on Google Maps instead, and says that those photos are other people's and are not checked by the Observatory.

The pop-up gives the title and the photographer of each photo, names its license and links both the license and the photo's page. A spot or trail with a photo says "(with photo)" in the label that shows on hover. The picture loads from Wikimedia's servers when the pop-up opens; the Observatory keeps no copy. `outdoor_spots.py` and `outdoor_trails.py` stop when the list names a place that is not in the file, a license outside the list above, a file that is not on Wikimedia Commons, or a photo without its credit.

## What would be better

An official file of the trails of the Commonwealth forests (DRNA): they are in the trails layer only where a volunteer mapped them in OpenStreetMap. A source that says whether a trail or a spot is open today. The wanted-data row `outdoor_spots` names this gap.

## Rebuild

`python outdoor_trails.py --refresh` reads the Forest Service and OpenStreetMap again; run it first, because `outdoor_spots.py` reads its file to name the nearest trail. `python outdoor_spots.py --refresh` reads hikepr.com, OpenStreetMap and GNIS again. `--check` on either compares the published file with the cache. No rebuild is scheduled (`refresh/sources.json`, static). From some networks hikepr.com does not pass certificate checks; the build stops there and does not skip them.
