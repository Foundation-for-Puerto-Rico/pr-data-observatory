# Air travel (decision 120)

The Knowledge Area page `air-travel.html`: passengers, seats, flights, freight and mail on every non-stop flight into and out of Puerto Rico, by airport and month since 1990, and by route each year.

## Source

US Bureau of Transportation Statistics (BTS), TranStats, Air Carrier Statistics (Form 41 Traffic) - All Carriers, table **T-100 Segment (All Carriers)** (`gnoyr_VQ=FMG`). The monthly reports of U.S. airlines and of foreign airlines that fly to the United States, one row for each airline, pair of airports, aircraft type, service class and month. US Government work, public domain.

The download page is an ASP.NET form. `air_travel.py --refresh` gets the page, posts it once a year with the fields of `FIELDS`, Geography = Puerto Rico and every month, and keeps the CSV of the zip in `cache/air_travel/t100_<year>.csv`. The filter returns the rows whose origin or destination is in Puerto Rico. No key or account. A closed year is read once; the last two years are read again on every refresh, and every year when BTS's latest month changes. The page's line "Latest Available Data: August 2026" gives the last month (`read.json`).

Tested 2026-12-04: 1990-01 to 2026-08, about 1 second and 40 to 80 KB a year. Not tried from GitHub's servers, so the refresh is local (`refresh/sources.json`, unit `air_travel`).

## What is published

- `site/data/air_travel.json` (first load of the page): `months`; `airports` (BTS code, name, municipio, first month with passengers, `recent` = passengers in the last five years); `monthly.ALL` with `in`, `out`, `seats_in`, `seats_out`, `flights_in`, `flights_out`, `cargo_in`, `cargo_out` (freight + mail, pounds) and `island`; `monthly.<airport>` with `in`, `out`, `island`.
- `site/data/air_routes.json` (loaded just after): `years`, `regions`, `places` (outside airport → city, US state or country, region), `routes.<Puerto Rico airport>` = rows `[other, year index, in, out, seats both ways, flights both ways, airlines]`. Routes with cargo only are left out.

Definitions:

- **In / out**: rows that land in Puerto Rico from an airport outside it / leave for one. **Island**: rows between two Puerto Rico airports, counted once, at the destination. They are not in `in`, `out` or the routes.
- **Passengers** are counted on each non-stop segment: a connection counts arriving and leaving, a round trip twice.
- **Seats filled** on the page = passengers ÷ seats. On one route that is BTS's load factor; for a year or a group of routes it is not weighted by distance as BTS's load factor is.
- **Airlines** = how many airlines carried passengers on the route that year. No airline is named (decision 120: airline detail only on the project lead's yes).
- **Regions**: United States (mainland, with Alaska and Hawaii), US Virgin Islands, rest of the Caribbean, Latin America, Canada, Europe, other (`CARIBBEAN`, `LATIN`, `EUROPE` in the script).

## Checks

- Against the Visitor economy page's `visitor_air.json` (the VEP model's copy of the same table, decision 120): 351 airport-months of 2014, 2019, 2025 and 2026 compared, 346 equal to the passenger, once this page's `island` passengers are added back to `in` (the model counts Vieques and Culebra flights as an origin of San Juan). The 5 that differ are October to December 2025 (SJU +634, +250, +18; SIG +113, +403): BTS revised them after the model's copy.
- 2025: 7,101,472 passengers in, 7,091,918 out, 132,403 within Puerto Rico; 373 million pounds of freight and mail in, 217 million out.
- `tests/test_air_travel.py`: the sums on a made-up year, the island equal to the sum of its airports, the routes equal to the months, no airline named. `tests/air_travel_page.test.js`: the page's arithmetic.

## Limits

- Small commuter airlines (Vieques, Culebra) report from October 2002; their earlier flights are not counted.
- A month appears about three months after it ends; airlines correct months later.
- The combined table leaves out the last 3 months of U.S. airlines' domestic reports until the foreign airlines' are in, so every month covers both.
- Private planes and air taxis that do not report are not counted. Goods by sea are not counted.
- Arrivals minus departures is not migration (the page says so).

## Rebuild

```
python air_travel.py --refresh
python docs/analysis/air-travel-2026-12/make_page.py
python i18n.py
```
