# Election turnout by municipio (decision 118)

Built 2026-12-04 (row `cee-election-turnout` of the wanted-data list). For every municipio and the general elections of 2016, 2020, 2024: registered voters, ballots cast for governor, turnout of registered voters, and ballots for each 100 residents aged 18 and over.
The code is `turnout.py`, the tests are `tests/test_turnout.py` and a test in `tests/core.test.js`, and the file is `site/data/turnout_series.json` (4 series). It shows in the Analysis tab of the map (group "Communities · Election turnout") and in the area profiles.

## 1. Turnout and registration only

The project lead decided on 2026-12-04 that the observatory publishes **turnout and registration only**. The source files also hold the votes of each party and candidate. The build does not read them into its cache, and a test checks that the published file names no party and no candidate.

## 2. Results for Puerto Rico

| Election | Registered voters | Ballots for governor | Turnout of registered voters | Residents aged 18 and over | Registered per 100 adults | Ballots per 100 adults |
|---|---|---|---|---|---|---|
| 2016 | 2,867,557 | 1,589,991 | 55.4% | 2,781,530 | 103.1 | 57.2 |
| 2020 | 2,355,894 | 1,296,169 | 55.0% | 2,726,305 | 86.4 | 47.5 |
| 2024 | 1,987,317 | 1,283,402 | 64.6% | 2,732,139 | 72.7 | 47.0 |

**Read the two rates together.** The turnout of registered voters rose from 55.4% in 2016 to 64.6% in 2024. In the same years the ballots fell by 306,589. The rate rose because the list of registered voters shrank by 880,240, while the residents aged 18 and over fell by 49,391. In 2016 the list held more registered voters than the island had adult residents.

To compare one election with another, use the ballots for each 100 adults.

In 2024, ballots per 100 adults, highest: Maricao (94.1), Culebra (74.0), Villalba (70.8), Maunabo (68.1), Guayanilla (66.2). Lowest: Fajardo (37.3), Carolina (39.7), Canóvanas (41.3), Toa Baja (41.4), Manatí (41.6).

## 3. Source

The results sites of the Comisión Estatal de Elecciones (CEE), general canvass ("Escrutinio General") of each general election: [2016](https://elecciones2016.ceepur.org/Escrutinio_General_77/index.html), [2020](https://elecciones2020.ceepur.org/Escrutinio_General_93/index.html), [2024](https://elecciones2024.ceepur.org/Escrutinio_General_123/index.html). For the governor's ballot each site serves one XML file for Puerto Rico and one for each municipio, with no key.

- **Certificates.** The certificates of `elecciones2016.ceepur.org` and `elecciones2020.ceepur.org` have expired. Both names point to Azure addresses (`elecciones-2016.azurewebsites.net`, `elecciones-2020.azurewebsites.net`) that serve the same files with a valid certificate. The build reads those. No check is switched off.
- **Earlier elections.** The sites of 2012 and earlier did not answer on 2026-12-04, so the series starts in 2016.
- **License.** The sites state none. The canvass is a public record of the Government of Puerto Rico. Class "unstated", as for other government sources with no stated license.
- **Population.** US Census Bureau, residents aged 18 and over by municipio on 1 July: intercensal estimates for 2016, Vintage 2025 for 2020 and 2024.

## 4. Method

1. For each election, read the list of the 78 municipio files, then each file and the island's.
2. Keep three figures from each: registered voters in the voting places that reported ("Inscritos en colegios reportados"), total ballots ("Total de papeletas") and the turnout the commission states ("Participación").
3. Recompute the turnout as ballots over registered voters. The build stops if it is not the commission's own to two decimals.
4. Divide the ballots by the residents aged 18 and over.

The 78 municipios add up to the island's figures to the voter, in the three elections. A test checks it.

## 5. Reading notes

- **The voter list changes between elections.** The commission's own note says its participation figures refer to active voters. The file does not say how many voters left the list, or why.
- **Registered is not resident.** A voter is counted where they are registered. In 2024, Maricao has 94.1 ballots for each 100 adult residents.
- **Adults are not eligible voters.** Residents aged 18 and over include people who cannot vote, so the ballots per 100 adults is below the share of eligible people who voted.
- **The governor's ballot of the general election only.** Primaries, plebiscites and special elections are not included.
- **The commission also publishes a count it calls "Participación electoral"** (in 2024, larger than the ballots for governor). The observatory does not use it: it uses the total ballots and the rate labeled "Participación".

## 6. Rebuilding

`python turnout.py --refresh` reads the files (79 for each election) and the two population files into `cache/turnout/` and builds; `python turnout.py` rebuilds from the cache; `--check` compares the published file with a rebuild. Local; refresh unit `turnout`. The source is listed as static in `refresh/sources.json`: a canvass does not change once certified. After the general election of November 2028, add its canvass to `EVENTS` and its population year to `POP`.
