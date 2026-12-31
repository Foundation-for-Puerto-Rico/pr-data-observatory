# Tide gauges, air quality monitors, antenna towers and wind turbines (roadmap DX-4, 2026-12-19)

Four rows of the wanted-data list (`site/data/wanted.json`) that were `checked` (source and license tested) are now map layers. Each one has its own script, its own published file, a switch on the 2D map and in the 3D view, a legend, a pop-up, a dictionary entry and a freshness check. The scripts follow `dams.py`: `python <script>.py` builds from the cache in `cache/`, `--refresh` reads the source again and `--check` rebuilds in memory and fails if the published file would change.

| Layer (key) | Script and file | Source | Points on 2026-12-19 |
|---|---|---|---|
| Tide gauges (`tides`, Hazards) | `tide_gauges.py`, `tide_gauges.geojson` (3 KB) | NOAA CO-OPS metadata API (`noaa_coops`) | 13 stations, 7 with tide predictions |
| Air quality monitors (`air`, Hazards, also Health) | `air_quality.py`, `air_monitors.geojson` (4 KB) | EPA AirData yearly files (`epa_airdata`) | 16 sites in 12 municipios that reported in 2021-2025 |
| Antenna towers (`towers`, Infrastructure > Communications) | `antenna_towers.py`, `antenna_towers.geojson` (165 KB) | FCC Antenna Structure Registration, weekly extract (`fcc_asr`) | 768 constructed structures |
| Wind turbines (`turbines`, Infrastructure > Energy) | `wind_turbines.py`, `wind_turbines.geojson` (22 KB) | US Wind Turbine Database API (`usgs_uswtdb`) | 63 turbines in 5 projects, 128.5 MW |

Each point carries its municipio (the 2020 Census outline that holds it, or the nearest one for a point at sea) and the municipio's 5-digit GEOID, so the counts by municipio and the Places table work with no more code.

## Tide gauges

- **Source.** `https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations.json?type=waterlevels`, and each station's `details.json` for the day it was established. No key. CO-OPS states that the data on its servers are in the public domain (`https://tidesandcurrents.noaa.gov/disclaimers.html`, read 2026-12-19).
- **Fields.** `id`, `name`, `municipio`, `geoid`, `k` (T: NOAA predicts tides there; W: water level only) and `est` (year established).
- **What the map does.** It shows where the gauges are and links each one to NOAA's station page, with the water level now and the tide predictions. The readings are not copied into the observatory.
- **Open.** NOAA's sea-level trends API (`dpapi/.../sealvltrends.json`) answered with the same station (Sandy Hook, NJ, or The Battery, NY) whatever station was asked for on 2026-12-19, and the old trends CSV now redirects to a page. So no sea-level trend is published yet; the wanted row says so in `gap`.

## Air quality monitors

- **Source.** `https://aqs.epa.gov/aqsweb/airdata/download_files.html`: `annual_conc_by_monitor_YYYY.zip` and `annual_aqi_by_county_YYYY.zip` for the last five whole years (2021-2025; the current year's file covers only the months so far). No key. EPA Standard Open Data License (public domain). The monitors are run by the Departamento de Recursos Naturales y Ambientales.
- **What is read.** Puerto Rico rows of the criteria pollutants (PM2.5 88101 and 88502, PM10, SO2, ozone, CO, NO2, lead), without exceptional events or with them excluded. For PM2.5 the yearly mean by the 2024 annual standard (9.0 µg/m³); for SO2 the 99th percentile of the daily highest hour by the 2010 one-hour standard (75 ppb). The latest year wins, and within a year a complete monitor wins over an incomplete one.
- **Fields.** `id` (AQS site id), `municipio`, `geoid`, `pol` (pollutants in the site's last year), `last`, `c` (pm25, so2 or other: the map's color), `pm25`/`pm25y`/`pm25ok`, `so2`/`so2y`/`so2ok`, and the municipio's AQI days of its latest year: `aqiy`, `days`, `good`, `mod`, `usg` (unhealthy for sensitive groups or worse). EPA's site names are often a street or "residential area", so the map names the municipio.
- **Limits.** Only 12 of 78 municipios had a monitor in 2021-2025: no point is no measurement, not clean air. Daily and hourly readings are not published (AirNow and the AQS API need keys); the pop-up links to AirNow's Puerto Rico page.

## Antenna towers

- **Source.** `https://data.fcc.gov/download/pub/uls/complete/r_tower.zip` (37.9 MB, file of 2026-12-13). No key. US Government work.
- **What is read.** Only `RA.dat` (registrations) and `CO.dat` (coordinates). The build keeps current records (`RA` field 15 = C) whose site is in Puerto Rico (field 25), whose status is Constructed (field 8 = C) and that have no dismantled date. Coordinates are the structure's own (`CO` type T).
- **Personal data.** `EN.dat`, which holds owners' and contacts' names, phones and emails, is never opened. `RA.dat` also holds the name and title of the person who signed the application and the site's street address: the build blanks those fields before it caches anything. Nothing of them is published.
- **Classes.** The FCC's structure codes are grouped into monopole (MTOWER), lattice (LTOWER), guyed (GTOWER), tower (TOWER, kind not given), on a building (B, BANT, BTWR, BMAST, BPIPE, BPOLE) and other (poles, masts, towers of an array and the rest). The list is registered in `dictionary_src/classifications.json` (`fcc_asr_structure_types`).
- **Fields.** `reg`, `municipio`, `geoid`, `type`, `code`, `h` (overall height above the ground, m), `elev` (ground elevation, m) and `built` (year).
- **Limits.** Only structures taller than 200 feet (61 m), or near an airport, must be registered. A tower is not coverage. The line-of-sight idea of `docs/terrain-climate-proposal-2026-11.md` is not built.

## Wind turbines

- **Source.** `https://energy.usgs.gov/api/uswtdb/v1/turbines?t_state=eq.PR` (release V9_1_20260928). No key. The USWTDB page states the data are "free and in the public domain" and asks for an acknowledgment, which is the source's credit line.
- **Fields.** `id`, `project` (blank when USWTDB does not know it), `municipio`, `geoid`, `year`, `kw`, `hh`, `rd`, `th`, `maker`, `model`, `ptn`, `pmw`, `loc` (location confidence, 1 to 3), `img` (date of the image checked), `retro` and `retro_yr`.
- **What it shows.** Santa Isabel (44 turbines, 101.2 MW), Punta Lima in Naguabo (13, 26 MW, repowered 2024), Fort Buchanan in Guaynabo (3), Bacardí in Cataño (2) and one turbine in San Juan with no known project.

## Municipal bus stops without a timetable (`ntm_stops.py`, wanted row `ntm-stops`)

- **Source.** The Bureau of Transportation Statistics' National Transit Map stops layer (NTAD feature service, no key; source `bts_ntm`, public domain). It gathers the stops of the timetable files that transit agencies give the Federal Transit Administration.
- **Which stops.** Only those of the municipal operators that `site/data/operators.json` (network.py) lists with no feed of their own (`feed.status` `none`). The observatory already draws and counts the stops of every operator with a feed, so no stop is drawn twice. Boarding points only (GTFS `location_type` 0, blank or the text `Null`).
- **What it shows (stops downloaded 2026-09-23).** On 2026-12-28: 1,050 stops of 8 services: Carolina 449, Barceloneta 190, Camuy 136, Toa Baja 134, Gurabo 66, Cayey 31, Añasco 22, Hormigueros 22. 221 say whether a wheelchair can board. 13 lie outside the municipio that runs the service. Dorado's 88 stops, counted when the row was checked, are not here: Dorado publishes its own feed. Nor, since 2026-12-28, are those of Aguada, Cataño, Mayagüez and Yauco (on 2026-12-19 the layer had 1,554 stops of 12 services): they began to publish feeds, and the nightly transit refresh now rebuilds this layer (refresh_network.py, refresh_ntm), so a service leaves it the night its feed appears.
- **Not counted in the access measures.** There are no timetables, and a service may have changed or stopped since its file was given to the FTA. The pop-up says so. The National Transit Map's route lines are not drawn (`gap`).
- **Fields.** `id` (the stop's id in its feed), `name`, `op` (the municipio whose service it is), `municipio` and `geoid` (where the point lies), `wc` (1 wheelchair boarding possible, 2 not possible).

## Refresh

Units `tide_gauges`, `air_quality`, `antenna_towers`, `wind_turbines` and `ntm_stops` in `refresh/sources.json`, all rebuilt in CI and reviewed by a person: the turbine list and AirData's 'As of' dates are read every 30 days, the FCC file's date and NOAA's station count every 90 days.
