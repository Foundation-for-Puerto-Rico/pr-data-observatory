# Sargassum risk on the coast by municipio (`sargassum.py`)

Built on 2026-12-21 on branch `data/sargassum-risk`.

`sargassum.py` writes `sargassum_series.json`: four datasets for the 78 municipios and Puerto Rico, in the Analysis tab's group "Environment · Sargassum (NOAA CoastWatch)". **No line is published.** The file holds only figures by municipio.

## The source

NOAA's **Sargassum Inundation Risk** (SIR, version 1.5) is an experimental daily product of NOAA's Atlantic Oceanographic and Meteorological Laboratory (AOML), NOAA CoastWatch and the University of South Florida (USF). Each day it draws the coastline of the Caribbean and the Gulf of Mexico as short lines. Each line is coloured by the risk that sargassum seen by satellite near it, in about the last week, washes ashore there. **It is not a forecast.**

- One file a day, public, no key: `https://cwcgom.aoml.noaa.gov/SIR/KMZ/sargassum_risk_YYYYMMDD.kmz`, a KMZ holding a KML of LineStrings, each with an integer `risk` and its `date`.
- The archive starts on **2025-07-01** (2025-06-15 and earlier answer 404).
- Licence: **CC0 1.0** (public domain), as the SIR page says. Credit asked: **"Data courtesy of NOAA/AOML, NOAA CoastWatch, and USF"**. The data may not be used to state or imply NOAA endorsement or affiliation, and modified data may not be called original NOAA data.

Risk codes, read from the colours of the KML: 0 low (light cyan), 1 warning (yellow), 2 medium (orange), 3 high (red).

## How it is made

- **Which lines.** Only the lines inside the Puerto Rico box (-67.95, 17.85, -65.2, 18.55): Puerto Rico, Vieques, Culebra and the cays. The cache keeps only these lines, one small JSON file a day in `cache/sargassum/`.
- **Places.** Each line is cut at its points. Each piece belongs to the municipio of the barrio that holds its middle, or of the nearest barrio within about 3 km, because NOAA's coastline is coarse and often a little out at sea. On average 26 km a day of NOAA's coastline is farther than that and left out.
- **Which days.** A day counts for a municipio when at least one of its pieces is at high risk (or, for the second count, at medium or high). Days are the days NOAA published a map.
- **Municipios with no coast** have no value, with the reason "No coast: the municipio does not touch the sea". 43 municipios have a stretch of NOAA's coastline.
- **Missing and partial maps.** Three days have no map (2026-07-03, 2026-08-31, 2026-09-06). The maps of 2025-10-26 and 2025-10-27 cover only 314 and 396 km of coastline in the box (a whole map covers about 1,100 to 1,150 km), so they are left out like a day with no map.

## The figures (build of 2026-12-21, maps 2025-07-01 to 2026-12-20)

| | July to December 2025 | 2026 (to December 20) |
|---|---|---|
| Days with a map | 182 | 351 |
| Puerto Rico: days with high risk somewhere on the coast | 171 (94.0%) | 290 (82.6%) |
| Puerto Rico: days with medium or high risk | 182 | 341 |
| Most days at high risk | Mayagüez 157 | Mayagüez 273, Cabo Rojo 252, Rincón 231 |
| Fewest days at high risk | Guaynabo 63 | Barceloneta 72, Vega Alta 87, Manatí 88, Vega Baja 88 |

- **The east in 2026:** Vieques 178 days at high risk, Culebra 173, Maunabo 167, Fajardo 166, Patillas 166, Ceiba 159, Yabucoa 159.
- **Medium or high tells the municipios apart less:** in 2026 every coastal municipio had 249 (Vega Baja) to 315 (Mayagüez) days. Days at high risk are the main figure.
- **Latest map (2026-12-20):** 875 of 1,122 km of coastline (78%) at medium or high risk. The north and east coasts were at 100% in most municipios; the south coast from Ponce to Maunabo at 0%.

## Checks that stop the build

- No map has more than 1,600 km of coastline in the box.
- At most 2% of the maps cover less than 800 km (only part of the coast).
- At least 40 coastal municipios are reached.
- There are maps for at least 90% of the days since 2025-07-01.

`python sargassum.py --check` rebuilds from `cache/sargassum/` without the network. `tests/test_sargassum.py` checks the KML reader, the placement, the cache, and that the published file has 78 municipios and Puerto Rico, a blank with its reason for every municipio with no coast, shares that follow from the counts, the credit line, and no line.

## Limits

- **A risk, not an observation.** The map says sargassum seen by satellite is near and could arrive. It does not say sargassum is on the beach, or how much.
- **Clouds.** Satellites do not see sargassum under clouds, so a cloudy week can lower the risk shown.
- **Experimental.** NOAA may change the method or the files; the version read is 1.5.
- **Coarse coastline.** A stretch near a municipal line can fall in the neighbour.
- **Half a year in 2025.** Compare years with the share of days, not the count.
- **The risk codes come from the colours** of the KML and the SIR legend; NOAA's files do not name them. Worth confirming with the product's contacts at NOAA/AOML.

## Refresh and running it

- **Refresh unit `sargassum`** (`.github/workflows/rebuild.yml`, which keeps `cache/sargassum/` between runs). The source `noaa_sir` is checked every week (calendar rule `week`), and a person reviews each rebuild.
- `python sargassum.py --refresh` downloads the days missing from the cache and the last 14 days again. A first run with an empty cache downloads about 540 files of about 1.5 MB each, which takes about 20 minutes.
