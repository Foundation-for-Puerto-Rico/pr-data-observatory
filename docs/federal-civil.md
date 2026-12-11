# Federal civil cases filed in Puerto Rico

Added 2026-12-11. One file, `site/data/federal_civil.json`, and one Knowledge Area page, `federal-civil-cases.html` (area `fedcivil`, in review).

The file has one row for each calendar year from 1988 to 2025: the civil cases filed in the U.S. District Court for the District of Puerto Rico, split two ways.

| Columns | What they are |
|---|---|
| `year`, `filed` | The calendar year of the filing date and the cases filed in it |
| `foreclosure` to `other` (14 columns) | The cases by nature of suit: the codes of the civil cover sheet (form JS 44) under the sheet's headings, with foreclosure (code 220) apart from the rest of real property |
| `us_plaintiff`, `us_defendant`, `federal_question`, `diversity`, `juris_other` | The cases by basis of jurisdiction |

Each split adds up to `filed`; the build stops if it does not.

## What it is and is not

Counts for Puerto Rico as a whole. A case filed is a claim made, not a claim proved: the counts do not say who was right or how a case ended.
Only the federal district court and only civil cases: no cases of the courts of Puerto Rico, no criminal cases, no bankruptcy cases.

## Source

Federal Judicial Center, Integrated Database (IDB), civil cases filed, terminated and pending from 1988 to the present: https://www.fjc.gov/research/idb.
The build reads the tab-delimited file https://www.fjc.gov/sites/default/files/idb/textfiles/cv88on_0.zip (333 MB zipped, about 2 GB unzipped; no key, no login).
A work of the U.S. Government. Recorded as `open` (source `fjc_idb_civil`).

## How the build reads it

`python federal_civil.py` (add `--refresh` to download the file again; `--check` compares the published file with a new build). Then `python docs/analysis/federal-civil-2026-12/make_page.py` writes the page and its Spanish, and `python i18n.py` the bundles.

- The file is read as a stream. Only the rows of district code 04 (Puerto Rico) are kept, and only seven coded columns: ORIGIN, FILEDATE, JURIS, NOS, COUNTY, TERMDATE, DISP.
- The two columns that name the parties (PLT, DEF) are never kept, and neither is the docket number. The cache, `cache/economy/fjc_civil_pr.json`, holds no name. The cache and the downloaded file are not in the repository.
- The file read was dated 2026-11-24 and held 57,946 rows for Puerto Rico: 54,166 filed from 1988 to 2025, 633 filed in 2026 (left out until the year is complete) and 3,147 filed before 1988 that were still open then (not counted).
- Every record counts, whatever its origin: new cases, cases removed from a Puerto Rico court, cases transferred in and reopened cases. A reopened case is a new record, so it counts again in the year it was reopened (2,108 records in the whole file).

## Why nothing is published by municipio

The COUNTY column is the county of residence of the first listed plaintiff, as the clerk coded it. It is not reliable for Puerto Rico:

- Adjuntas, the first municipio in code order, has one to three cases a year through 2003 and 78 to 186 a year from 2006, more than Bayamón or Ponce. That points to a default entry, not to where plaintiffs live.
- Between 8% and 59% of each year's cases have no Puerto Rico county at all.
- The file does not say where the events of a case happened, and the court sits in San Juan.

A count of cases by municipio would also label places by the claims of a few parties. The row `fjc-civil` of `site/data/wanted.json` records this.

## What was checked

- Each year's cases by nature of suit and by basis of jurisdiction add up to the year's cases (the build checks it).
- Every basis-of-jurisdiction code in the Puerto Rico rows is one of the four on the cover sheet (`juris_other` is 0 in every year).
- Not checked: the yearly counts against the tables of the Administrative Office of the U.S. Courts (Table C), which count 12-month periods their own way.

## Read but not published

- TERMDATE and DISP (when and how a case ended). The disposition codes need a careful reading before they are shown; they are still wanted.
- COUNTY (see above) and ORIGIN.

## To update

The Center replaces the file each quarter. Once a file holds a whole new calendar year: raise `LAST` in `federal_civil.py`, run `python federal_civil.py --refresh`, read the new counts, run the page generator and `python i18n.py`, then follow the checklist in `docs/adding-data.md`. The page's text is computed from the file; the generator stops if the two foreclosure years it describes stop being the largest.
