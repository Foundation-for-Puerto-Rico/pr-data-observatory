# Birds of Puerto Rico (decision 130, step 1)

The Knowledge Area page `birds.html`: where and when birdwatchers report birds in Puerto Rico, by municipio and calendar month over the last five full years, the birds the Endangered Species Act lists (for Puerto Rico as a whole only) and the licences of the island's bird records. It is the first step of the biodiversity proposal of 2026-12-09 (HANDOFF decision 130); the next steps add the species counts by hexagon, the species-occurrence base and the serpentine soils.

## Sources

- **eBird Observation Dataset (EOD)**, Cornell Lab of Ornithology, through GBIF (datasetKey `4fa7b334-ce0d-4e88-aaae-2e0c138d049e`, doi:10.15468/aomfnb), CC BY 4.0. The Cornell Lab sends GBIF a new edition once a year; the edition of 2026-10-01 runs to the end of 2025. In GBIF's copy `stateProvince` is the municipio (its 78 names match `municipios.geojson`), `eventID` the checklist, `locality` the eBird location and `recordedBy` the observers. Only counts are read; the location and the observers are never read into a published file.
- **GBIF occurrence search API**, keyless, for the licences of every bird record (class Aves, key 212) GBIF holds for Puerto Rico.
- **USFWS ECOS** (`ecos.fws.gov/ecp/pullreports/...`, JSON, keyless, public domain): every species or population with a current range in Puerto Rico and its status under the Endangered Species Act. On 2026-12-09: 191 taxa, 74 of them endangered, threatened or proposed, 10 of those birds.

The eBird API and the eBird Basic Dataset are not used: the API needs a key tied to a personal account, and both have non-commercial terms (`wanted.json`: `ebird-api`). GBIF's copy is CC BY 4.0.

## How it is read

`birds.py --refresh` asks GBIF's occurrence search with `limit=0` and facets only, filtered to the dataset, `country=PR` and `occurrenceStatus=PRESENT`:

| Figure | Query |
|---|---|
| Records by year | `facet=year&facetLimit=300` |
| Records by municipio, five years | `year=Y0,Y1&facet=stateProvince&facetLimit=200` |
| Species, all and by municipio | `facet=speciesKey&facetLimit=1000` (with `stateProvince=…`) |
| Checklists by municipio | `facet=eventID&facetLimit=1000&facetOffset=…`, one year and one municipio at a time (GBIF stops at an offset of 10,000) |
| Records, checklists and species by month | `facet=month`; `month=M` with the species and checklist facets |
| Licences of bird records | `taxonKey=212&year=Y0,Y1&facet=license` (all datasets) |
| Listed birds | GBIF `species/match` on each ECOS name (a subspecies is matched to its species), then `taxonKey=…&facet=eventID` per year |

About 800 requests; GBIF answers a burst with 429s, which the script retries. The answers are kept in `cache/birds/gbif.json`; `python birds.py` builds `site/data/birds.json` from it without the network.

Five years: the last full year of the edition and the four before (2021 to 2025 for the edition of 2026-10-01). Checklists a month and records a month on the page are averages a year over the five years; species in a month are those reported in that month in any of the five years.

## What is published

`site/data/birds.json` (first load of the page, 4.3 KB compressed): `edition`, `period`, `pr` (records, species, checklists), `months` (records, checklists, species by calendar month), `years` (records by year since 2000), `municipios` (GEOID, name, records, species, checklists), `licences` (bird records of Puerto Rico in GBIF by licence, and how many come from eBird), `listed` (the listed birds: English name, scientific name, status, listing date, checklists that report them in Puerto Rico as a whole) and `sensitive` (every listed taxon of Puerto Rico in ECOS with its GBIF species key).

## The privacy rule and its check

No published file carries a point, an eBird location, a checklist id or an observer, and a species the Endangered Species Act lists in Puerto Rico is never placed finer than Puerto Rico as a whole (step 4 of the proposal adds the seven tourism regions). `python birds.py --check`, which the tests run, fails the file when:

- any key names a point, a location, a checklist or an observer (`lat`, `lon`, `coordinates`, `geometry`, `locality`, `eventID`, `recordedBy`…), or any value looks like an eBird id (`L…`, `S…`, `obsr…`), or a pair of numbers falls in Puerto Rico's latitude and longitude;
- a section by place (`municipios`, `regions`, `hexagons`, `places`) carries anything but totals (ids, names, records, species, checklists);
- a listed bird carries anything but Puerto Rico's totals;
- the sensitive list is missing or short.

`tests/test_birds.py` puts each of these into a copy of the file and checks that the rule catches it. A later step that publishes species by place extends the check so that no species key of the sensitive list can appear in it.

## Checks (2026-12-09)

- 2021 to 2025: 997,092 records, 294 species, 103,448 checklists, all 78 municipios; the municipios add up to the island (no record without a municipio).
- 2025 alone: 23,906 checklists by the month facets, the same as in a pull of all 222,354 records of 2025; 23,900 of them have a record named to species (the proposal's hexagon test).
- Cabo Rojo, 2025: 1,266 checklists by the facet and by the records.
- Licences of bird records of Puerto Rico, 2021 to 2025: 1,031,392 in all; CC BY 4.0 1,009,483, CC BY-NC 4.0 21,062, CC0 847; 997,092 from eBird.
- The Puerto Rican parrot has no record in the dataset: eBird withholds it.

## Limits

- Counts follow observation effort: busy birding spots (the San Juan coast, Cabo Rojo, El Yunque) raise their municipio's counts, and a municipio with few checklists may have many birds nobody reported. The page says so.
- eBird grew fast, so records of older years are not comparable with recent ones.
- A listed subspecies (the broad-winged and sharp-shinned hawks, the plain pigeon, the roseate tern) is counted with its species, as eBird records it.
- The state list of the DRNA (Reglamento 6766) cannot be read by a script today (`wanted.json`: `drna-reglamento-6766`); the federal list is the sensitive list meanwhile.

## Rebuild

```
python birds.py --refresh
python docs/analysis/birds-2026-12/make_page.py
python i18n.py
```

# Birds reported by hexagon (decision 130, step 2)

A 2D map layer, **Birds reported (eBird, hexagons of 1 km²)** (`#l=birds`), built by `birds_hex.py` into `site/data/birds_hex.geojson`. It is not in the 3D view.

## How it is built

- Every eBird record of Puerto Rico of 2021 to 2025 from GBIF's occurrence search (eBird Observation Dataset, keyless; month by month, because an offset stops at 100,000). For each record the local cache keeps the species key, the point, the eBird location code and the checklist code, one gzip file per month under `cache/birds/points/` (outside the published data).
- Each point falls in one cell of the observatory's grid of 1 km² (`hexgrid.py`, the same projection and ids as `js/core/hexbin.js`).
- A cell is published only when its records come from at least three distinct eBird locations, because a personal location can be a home. Each published hexagon has `id` (the cell), `sp` (species reported, named to species), `cl` (checklists) and `sites` (a class: 3-4, 5-9 or 10+). It has no points, codes, dates or observers.
- The species that the Endangered Species Act lists in Puerto Rico (the sensitive list in `birds.json`) are never counted in a hexagon.
- The legend breaks (species 15, 25, 35, 50; checklists 5, 10, 20, 50) are rounded quintiles of the 2021-2025 file.

## Checks (2026-12-10)

- 997,092 records in 5,249 cells; 2,576 cells published, holding 94,375 of 103,448 checklists (91.2%); 285 species; 5,132 records of listed species left out. eBird edition of 2026-10-01.
- `python birds_hex.py --check` fails the file on any field other than id, sp, cl and sites, a sites class that is not one of the three, a count that is not whole, an outline that is not the grid cell's, any point or location field, or any eBird code (`L…`, `S…`, `obsr…`). `tests/test_birds_hex.py` tests each failure and the assembly on a made-up cache.

## Rebuild

```
python birds_hex.py --refresh
python birds_hex.py --check
```

`--refresh` pulls the months again (about 2.5 seconds per page of 300 records; the five years take a few hours) and rebuilds the file; without it the file is rebuilt from the cache.
