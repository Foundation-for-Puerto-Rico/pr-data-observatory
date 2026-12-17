# Public schools closed since 2010 (NCES Common Core of Data) (2026-12-14, decision 136, item D2)

`closed_schools.py` writes `closed_schools.geojson`, the map layer `closedschools` (`lyClosedSchools`), in the Education group, in the 2D map and the 3D view. One point per public school that was open in a school year from 2010-11 and is not open in the newest year. About 165 KB.

## The source

NCES, Common Core of Data school directory, one request per school year, through the Urban Institute's Education Data API (no key; source `urban_ccd`, ODC Attribution License). The build reuses the directory cache of `facility_exposure.py` (the Public schools layer) and its list of open statuses, the same the school counts by municipio use (`education_series.py`: open, new, added, changed agency, reopened).

## The rule

A school is **closed** when the directory lists it as open in at least one year from 2010-11 and does not list it as open in the newest year (2024-25). It is drawn at the newest point the directory gave it, in the municipio the directory gives when the point lies in or within 1 km of it (3 schools take the municipio that holds the point).

`now` is `y` when a school that is open in the newest year stands within 100 m. A school that changed its NCES id appears as closed although it went on under the new id; `now` marks those places, and places where another school moved in. The map draws them lighter.

## What it shows (2026-12-14)

- The directory lists 1,473 open public schools in 2010-11 and 862 in 2024-25.
- 650 schools are closed by the rule; all have a point. At 48 a school is open at the place today.
- Last year open (`notes.by_last_year_open`; the directory's year 2016 is school year 2016-17): 2010-11 9, 2011-12 13, 2012-13 8, 2013-14 79, 2014-15 59, 2015-16 40, 2016-17 161, 2017-18 273, 2020-21 2, 2022-23 3, 2023-24 3. So 434 of the 650 were last open in 2016-17 or 2017-18.
- The total agrees in size with the `sch_closed` series of `education_series.json` (663 closures counted year by year, where a school that reopened and closed again counts twice).

## Limits

- The directory says where a school was, not what its building is today.
- Schools that closed before 2010-11 are not in the layer.

## Fields

`name` (as NCES writes it), `municipio` and `geoid`, `last` (the last year open), `students` and `grades` in that year, `nces` and `now`. No address or contact field.

## How it is built

`python closed_schools.py` uses the cache (`cache/facility_exposure/schools_{year}.json`); `--check` rebuilds in memory and fails if the published file would change. On a clean machine it downloads every school year, which the API often refuses: the refresh is run by a person (unit `closed_schools`, `where: local`) when the Public schools layer gains a year.
