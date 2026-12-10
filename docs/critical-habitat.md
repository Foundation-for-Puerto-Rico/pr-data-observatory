# Critical habitat (USFWS) by barrio and municipio, and its map layer (2026-12-10, branch `data/critical-habitat`)

Group A of the MiPR geodata plan (`docs/geodatos-mipr-plan.md`). The Planning Board's MiPR viewer shows the US Fish and Wildlife Service's critical habitat; this adds it to the observatory from the federal source, not from the Board's copy.

`critical_habitat.py` writes three files:

- `critical_habitat.geojson`: the map layer. One feature per species with a final designation (12 on 2026-12-10), simplified to 15 m, about 150 KB.
- `critical_habitat_series.json`: three datasets for the 78 municipios and Puerto Rico, in the shape of `landslide_series.json` (one snapshot): `ch_land_km2` (land in critical habitat), `ch_land_pct` (its share of the land) and `ch_species` (species with at least 0.01 km² in the area).
- `critical_habitat_barrio.json`: the same three datasets for the 901 barrios (`barrioFile`).

## The source

US Fish and Wildlife Service, *Critical Habitat for Threatened and Endangered Species*, the feature service behind the ECOS critical habitat mapper: https://services.arcgis.com/QVENGdaPbd4LUkLV/arcgis/rest/services/USFWS_Critical_Habitat/FeatureServer. Layer 0 holds the final designations, with species, listing status, the date and the Federal Register citation of the final rule. Layer 2 holds proposals.

- **License.** US federal government data, public domain. Recorded as `usfws_critical_habitat` in `dictionary_src/sources.json` (class `open`).
- **What it is.** The areas the USFWS has designated under the Endangered Species Act as essential to a listed species' conservation. The legal boundary is the one in the final rule; the service is the agency's digital copy.
- **What it is not.** A reserve. A designation limits only actions that need a federal permit, federal money or another federal action (section 7 of the Act). It does not close land to the public.
- **Not included.** Proposed designations (4 on 2026-12-10: Puerto Rican skink, Culebra skink, West Indian manatee, green sea turtle) are counted in the notes but not drawn: their outlines are not final, and the manatee's and turtle's are mostly sea (layer 2 for Puerto Rico weighs over 100 MB). Critical habitat designated by NOAA Fisheries (corals) is in a different service and is not here.

## How it is built

1. Read layer 0 inside the box `-68.1,17.8,-65.2,18.6` (Isla de Mona to Culebra) and layer 2 without outlines. Both are cached in `cache/critical_habitat/`.
2. Group the parts by species; put each species in one of six kinds by the first letter of its USFWS species code (amphibians, reptiles, sea turtles, birds, insects, plants).
3. Project to the Puerto Rico State Plane (EPSG:32161), merge all species into one outline and cut it by the 2020 Census barrios. A municipio's and Puerto Rico's values are the sums of their barrios.
4. Check: the barrios' sum must match the merged outline's land area within 0.5 km² or 0.1%. Slivers between barrio outlines account for the small gap (536.68 against 536.75 km² on 2026-12-10).
5. Count a species in a barrio only when it has at least 0.01 km² there, so border slivers do not count.

`python critical_habitat.py` uses the cache; `--refresh` reads the service again; `--check` rebuilds in memory and fails if a published file would change.

## What it shows (2026-12-10)

- 12 species with final critical habitat: 3 amphibians (three coquís), 3 reptiles (Culebra giant anole, Mona iguana, Mona boa), 1 sea turtle (hawksbill), 2 birds (yellow-shouldered blackbird, elfin-woods warbler), 1 insect (Puerto Rican harlequin butterfly) and 2 plants (*Gonocalyx concolor*, *Varronia rupicola*).
- 844.64 km² in all, 536.75 km² of it land: 6.01% of Puerto Rico's land, in 35 municipios.
- Most land: Cabo Rojo (77.15 km²), Lajas (65.04), Mayagüez (55.09, nearly all Isla de Mona), Arecibo (43.03). Highest share: Lajas (41.77%), Cabo Rojo (41.26%), Ceiba (41.11%), Guánica (30.96%).

## On the map

The layer `habitat` (`lyHabitat`) is in the Environment and climate group, under Soil and protected areas, in the 2D map and the 3D view (`core/facilities.js`, `LAYERS.habitat`). It is colored by kind of species, with a legend. The pop-up gives the species (scientific and common names), status, date and Federal Register citation of the rule, area and municipios.

## Open questions

- Spanish common names are from the project's own list (`SPANISH` in the script). The Spanish name of *Atlantea tulita* ("mariposa arlequín de Puerto Rico") follows the English one; no Spanish source confirms it. The two plants have no common name in the service.
- The 15 m simplification is for drawing only. A user deciding about a site should go to the service or the rule.

## Refresh

Unit `critical_habitat` in `refresh/sources.json`: every 30 days, the freshness check reads the layer's `editingInfo.dataLastEditDate`; a change asks a person to run `python critical_habitat.py --refresh` and review the diff.
