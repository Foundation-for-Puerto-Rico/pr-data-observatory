# Subbarrios (2026-12-10, branch `data/subbarrios`)

Group C of the MiPR geodata plan (`docs/geodatos-mipr-plan.md`). The Planning Board's MiPR viewer shows subbarrios; this adds them from the Census Bureau, the agency that defines them.

`subbarrios.py` writes `subbarrios.geojson`, the map layer `subbarrios` (`lySubbarrios`), in the Reference group after Barrios, in the 2D map and the 3D view. One polygon per subbarrio, simplified to about 10 m (87 KB).

## The source

US Census Bureau, TIGERweb map service `Places_CouSub_ConCity_SubMCD`, layer 23 (Subbarrios, 2020 Census): https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Places_CouSub_ConCity_SubMCD/MapServer/23. No key.

- **License.** US Government work, public domain (sources `census_tiger` and `census_decennial`).
- **What a subbarrio is.** A subdivision of a barrio (a "subminor civil division" in the Census Bureau's terms). Only 30 of Puerto Rico's barrios have them.
- **Fields read.** `GEOID`, `BASENAME`, `COUNTY`, `COUSUB`, `POP100` (residents) and `HU100` (housing units) of the 2020 Census, `AREALAND`, `AREAWATER`.

## What it shows (2026-12-10)

- 145 subbarrios in 30 barrios of 23 municipios: 253,654 residents and 157,788 housing units in 2020.
- 72 are in eight barrios of San Juan, 40 of them in Santurce. Most of the others are in the town-center barrio of their municipio; two barrios are not (Canas Urbano in Ponce, Aguirre in Salinas).
- The densest are in Santurce: María Moczó (11,995 residents per km² of land), Minillas (11,282) and Herrera (10,522).

The map colors each subbarrio by residents per km² of land, in five classes: under 1,000; 1,000 to 2,499; 2,500 to 4,999; 5,000 to 9,999; 10,000 or more (ColorBrewer Purples). The pop-up gives the barrio, municipio, residents, housing units, land and density.

## How it is built

1. Read layer 23 with the fields above and cache the answer in `cache/subbarrios/`. Fewer than 130 subbarrios stops the build: the service changed.
2. Simplify each outline to about 10 m and round the coordinates.
3. Density: residents divided by land (`AREALAND`, in km²).

`python subbarrios.py` uses the cache; `--refresh` reads TIGERweb again; `--check` rebuilds in memory and fails if the published file would change.

## Refresh

None scheduled: the outlines and counts are those of the 2020 Census and change with the next census. Run `python subbarrios.py --refresh` when the Census Bureau publishes new subbarrios.
