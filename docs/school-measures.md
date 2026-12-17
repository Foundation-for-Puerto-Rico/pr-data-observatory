# Public schools by a measure (NCES Common Core of Data) (2026-12-16, decision 136, item D4)

`school_measures.py` writes `school_measures.geojson`, the map layer `schoolmeasures` (`lySchoolMeasures`), in the Education group, in the 2D map and the 3D view. One point per public school open now, colored by the measure chosen under the layer. It starts off. The Public schools layer does not change. About 250 KB.

## The source

NCES, Common Core of Data school directory, through the Urban Institute's Education Data API (no key; source `urban_ccd`, ODC Attribution License). The schools and their points are those of `public_schools.geojson` (`facility_exposure.py`). This script reads the directory again for two years, because the cached copy of that script keeps no teachers.

## The measures

| Measure | What it is | Schools with it (2024-25) |
|---|---|---|
| `students` | Students enrolled in the fall | 854 of 862 |
| `ratio` | Students divided by teachers, in full-time equivalents | 854; 9.7 over all of them |
| `change` | Change in students since 2019-20, in percent | 598 |

**Students per teacher is not class size.** NCES says that its pupil/teacher ratio includes the teachers of students with disabilities and other special teachers, whom class size generally leaves out ([Fast Facts, teacher characteristics and trends](https://nces.ed.gov/fastfacts/display.asp?id=28)). The special education schools have the lowest figures.

## Why five years, and why only the same grades

The plan asked for the change since 2010-11. Of the 820 schools with students in 2010-11 and 2024-25, only 22 teach the same lowest and highest grade in both: the school system moved its grades (sixth grade from elementary to middle schools, ninth to high schools, and prekindergarten into many schools). A school that loses a grade loses students for that reason alone, so a change since 2010-11 would mostly draw the reorganization.

With five years, 598 of the 862 schools teach the same grades. They had 220,170 students in 2019-20 and have 172,390 in 2024-25, 21.7% fewer. The other 264 say why they have no change (`why`): 222 `g` other grades, 13 `u` no grades given (special education schools, code 15 in 2019-20), 20 `n` not open in 2019-20, 9 `s` no student count in one of the years. They are gray, never zero.

## The points

Tested on 2026-12-16 against the Overture Maps places of the same tidied name (release 2026-11-18.0), for the test only: 431 schools matched, half within 0.03 km of the Overture place and 402 within 500 m. No two schools share a point.

## Classes

Five classes of round numbers for each measure. `change` uses the orange and purple scale of the other layers that go both ways, with the break at zero.

## Limits

- Eight schools of music and fine arts have teachers and no student count: the directory gives none.
- A small school can show a large percentage for a few students.
- The figures are what the schools report to NCES. They have no margin of error, and they say nothing about quality.
- School test results stay at the municipio: the school file stops in 2018 and gives ranges for small schools.

## How it is built

`python school_measures.py` uses `cache/school_measures/directory_{year}.json`; `--refresh` reads both years again; `--check` rebuilds in memory and fails if the published file would change. The build stops when a school of the Public schools layer is missing from the directory or has another student count, so the two layers always show the same reading. A person runs it after `facility_exposure.py` (unit `school_measures`, `where: local`).
