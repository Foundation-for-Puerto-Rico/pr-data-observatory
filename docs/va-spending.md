# Veterans Affairs spending by municipio (GDX)

**Two series for each figure.** VA changed its categories in fiscal year 2024, so each figure has a series for 2008-2023 and another since 2024. They are never joined.

- Compensation and pensions no longer has payments to survivors. VA's guide for 2025 puts burial benefits with memorial benefits; its notes for 2024 do not say where they are, so 2024 and 2025 may not be fully comparable.
- Education no longer has adapted homes and cars.
- The total no longer has general operating expenses, and it adds memorial benefits.

Fiscal years 2006 and 2007 are left out: until then education also had the loan guaranty program.

**Units.** VA gives thousands of dollars up to fiscal year 2023 and dollars since. The file has dollars.

**Where VA takes the figures.** From the notes in its workbooks:

| Fiscal years | Compensation, pensions, education, vocational rehabilitation | Medical care |
|---|---|---|
| 2008 | the sheet names no source | the sheet names no source |
| 2009-2011 | FAADS, an older federal list of awards (the notes do not name education) | VA's Allocation Resource Center and its financial system |
| 2012-2023 | USAspending.gov | the same |
| 2024 on | VA's benefits office | the same |

**Insurance.** The 2024 total leaves out insurance, as VA's workbook does ("Insurance*"): $1,142,415 in Puerto Rico, $131,323 of it in San Juan. The 2025 total has it. The build stops when the categories of a municipio do not add up to its total, with that one exception (`NOT_IN_TOTAL` in `va_gdx.py`).

**Loan guaranty.** Through 2023 VA books all of it in Travis County, Texas, so it is 0 for Puerto Rico. Since 2024 it is given by municipio.

**Net amounts.** A category can be negative, so the totals are net. Examples: construction in San Juan in 2023 (-$2.5 million), and loan guaranty in Puerto Rico in 2025 (-$385,687).

**Direct and indirect.** They are not published apart. In 2024 the loan guaranty program is direct and adapted homes are indirect. In 2025 it is the other way around.

**Place.** Medical care is placed where the patient lives. Construction, research and operating expenses are placed where VA has its facilities (in fiscal year 2025, half of the construction money is in Morovis and half in San Juan). Most operating expenses are in San Juan from 2010 to 2021, and in Guaynabo in 2008, 2022 and 2023, so the total is not what residents receive.

**Sums.** Puerto Rico is the sum of the 78 municipios. In fiscal year 2009 VA's own total for the territory is 0.5% higher ($1,093.3 million against $1,087.7 million).

**Never add it to USAspending.** `economy.fed_prog_va_compensation` is VA's disability compensation (listing 64.109) as USAspending reports it. Money for the same program is in this report's compensation and pensions. Education and vocational rehabilitation overlap too: for 2012 to 2023 VA took both from USAspending.gov. In fiscal year 2025, USAspending has $1,348.5 million for Puerto Rico and this report has $1,397.6 million for all compensation and pensions.

**Review.** Federal money: the contract has an open Compliance review. The Spanish of its dictionary entries, source card, map labels and dataset title is held until it closes (`docs/data-management.md`, section 5; `docs/i18n.md`): the Spanish pages show the English text.
