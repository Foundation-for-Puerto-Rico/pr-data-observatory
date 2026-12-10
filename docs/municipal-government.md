# Municipal government finances and staff (Comptroller's municipal statistics)

Added 2026-12-09. Six series by fiscal year in `site/data/economy_series.json`, group "Public money · Municipal government":

| Key | What it is | Fiscal years |
|---|---|---|
| `muni_budget_income` | Total income in the approved budget | 2006 to 2023 |
| `muni_budget_patentes` | Budgeted income from patentes (the municipal license tax businesses pay) | 2006 to 2023 |
| `muni_budget_property_tax` | Budgeted income from the property tax | 2006 to 2023 |
| `muni_year_result` | Surplus or deficit of the fiscal year, from audited statements | 2006 to 2022 |
| `muni_accumulated_result` | Accumulated surplus or deficit at year end, from audited statements | 2006 to 2022 |
| `muni_employees` | Municipal employees, as the municipio certified | 2013 to 2023 |

A fiscal year runs July to June and is shown by the year it ends: 2022-23 is 2023.

## Source

Oficina del Contralor de Puerto Rico, Estadísticas Municipales: https://www.ocpr.pr.gov/prensa/estadisticas-municipales.
The build reads the workbook https://docs.ocpr.pr.gov/portal/Estadisticas_Municipales/Banco-Central-Municipios-1.xls (no key, no login).
Definitions: https://docs.ocpr.pr.gov/portal/Estadisticas_Municipales/Definiciones-de-Indicadores-Municipios-Rev.-Ago-23.pdf.
The Comptroller's legal notice (https://www.ocpr.pr.gov/aviso-legal) allows the information to be shared freely and asks for credit.

The Comptroller's page warns that the statistics are the data each municipio certified as complete and correct, which the Comptroller may examine in its audits.

## How the build reads it

`municipal_indicators.py`; `python economy_series.py --muni` writes the series (add `--refresh` to download the workbook again).

- Sheets "Gob Municipal" and "Recursos humanos". Each block of fiscal years is found by its heading; the build stops if a heading or one of the 78 municipios is missing.
- N/D, N/A, an error cell, an empty cell and a staff count of zero are "not reported".
- Puerto Rico is the sum of the 78 municipios, only for years in which all 78 reported.
- The sheet with the mayor's monthly salary is not read.

## What was checked

- The three budgeted incomes (patentes, property tax, other) add up to the approved budget in 1,396 of 1,404 cells. The eight that do not are Dorado, Fajardo, Florida and Las Marías in 2005-06 and 2006-07.
- Total employees equal the four classes of post in all 795 cells that have both.
- Against the Comptroller's own sheet for Aguada (PDF, revised March 2025): budget income, patentes, both audited results and employees agree for 2020-21 to 2022-23. Property tax for 2020-21 differs ($3,139,588 in the sheet, $3,082,588 in the workbook).
- Not checked: any figure against a municipio's own budget or audited statements.

## Read but not published

- "Gastos Corrientes": from 2006-07 on it equals the approved budget less the payroll in every cell. The Comptroller's definition says current expenses include payroll, so the column is not what the definition describes.
- "Nómina": the Comptroller's sheet for Aguada gives $8,121,273 for 2020-21 with fringe benefits; the workbook gives $5,490,397. The two are not the same measure across years.

## Not read

Federal funds received and IVU (many blanks, no published definition), the debt sheet (AAFAF's figures), the legislature's budget, the count of computers, and the population and labor sheets, which the observatory already has from their first sources.

## Things to know when reading

- A budget is a plan, not what was collected.
- The workbook does not say which funds the audited results cover.
- San Juan's accumulated result goes from -$191.0 million in 2020 to $0.6 million in 2021. Published as given; not checked against the statements.
- Some staff counts change sharply (Adjuntas: 239 in 2022, 827 in 2023). Published as certified.
- A deficit is not a finding of wrongdoing.
