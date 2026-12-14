# What we pay for electricity (¿Qué pagamos por la luz?)

A Knowledge Area page (`site/electricity-bill.html`, area `electricbill`, under Infrastructure and Economy) that takes the electricity bill of Puerto Rico apart, for readers with no background in utility rates. Requested by FPR staff on 2026-12-10 as an educational page; drafted with Claude (AI), so it is `published` with `review: true` and `ai: true` and keeps `noindex` until the project lead takes the marker off.

## What the page shows

1. **Your bill, piece by piece.** A calculator: a home (rate GRS) or a small business (rate GSS), any kWh in a month and any period since May 2019. It draws the bill as one bar split by charge and a table (cents per kWh, dollars, share), says how much of it is fuel and purchased power, and, when the choice is one of the Energy Bureau's reference bills, the figure the Bureau's order prints. Then one note per charge: what it pays for.
2. **Each charge since 2019.** The bill of an 800 kWh home (the Bureau's reference amount) in cents per kWh, month by month, stacked by charge group; the factors of every period in a table.
3. **What homes and businesses pay on average.** EIA's revenue, sales and customers by sector, 2015 to the last full year: the average monthly bill and use, and the price beside the United States'.
4. **What moves the price.** The fuel and purchased power charges beside the Brent price; notes on the base rate and the rate review, pensions, PREPA's old debt and who runs what.

## Data: `electricity_bill.py` → `site/data/electricity_bill.json`

```
python electricity_bill.py              # build (downloads only what cache/electricity_bill/ lacks)
python electricity_bill.py --refresh    # download the EIA files again, then build
python electricity_bill.py --check      # rebuild from the cache; exit 1 when the published file differs
python docs/analysis/electricity-bill-2026-12/make_page.py   # then: python i18n.py
```

| Input | Kept | What |
|---|---|---|
| `energy_src/electricity_factors.csv` | by hand | Every period of the factors since May 2019 as LUMA's *Tabla de Factores* lists them from the Energy Bureau's orders (case NEPR-MI-2020-0001): `periodo` (LUMA's label), `desde`/`hasta` (months), `orden` (date of the order), `fca`, `ppca`, `fos`, `cilta`, `suba_hh`, `suba_nhh`, `ee`, `pension`, `provisional` (dollars per kWh), `nota`. |
| `energy_src/electricity_orders.csv` | by hand | The Energy Bureau's factor orders that a script can find on energia.pr.gov: `orden` (date) and `url` (the PDF). 20 orders: 2022-03-31, 2022-07-31 and every order from 2023-05-24 on. The build downloads them and reads their text with `pdftotext -layout` (xpdf or Poppler). |
| `energy_src/electricity_base_rates.csv` | by hand | The customer charge and energy charge of GRS and GSS for each span of time, with the tariff book and sheet: the 2019 book (May 2019 to June 2026) and LUMA's FY2027 book (from July 2026). |
| EIA Electric Power Annual, tables 12.1–12.4 and 2.4 | script | Puerto Rico's customers, sales, revenue and price by sector each year since 2015; the US price by sector. |
| EIA Brent spot price, monthly (`RBRTEm.xls`) | script | The price of oil since 2015. |

LUMA's website bars automated access (HANDOFF decision 104 (d)), so the factors are copied by hand.

### Where each period's factors come from

The project's rule: a dataset compiled by FPR is published only where no source that a script can read exists. The Energy Bureau's orders are that source wherever a script can find and read them, so the build checks every factor against them:

- **`bureau`:** every factor of the period is printed, to six decimals, in a readable order of the right dates: the quarterly factors (FCA, PPCA, FOS) in the period's own order, in an order of the next 62 days that corrected the same months (the PPCA of August and September 2025, corrected on 2025-07-31), or, for a correction that changed only some of them, in the quarter's order of up to 100 days before (the FOS of the correction of 2025-07-16); the yearly riders (CILTA, SUBA-HH, SUBA-NHH, EE, pension, provisional) in an order of the 400 days up to the period's own or of the next 62 days (an order that restates them). `checked` lists the orders.
- **`fpr`:** the other periods: compiled by FPR from LUMA's table of factors. The orders that set them cannot be read by a script: the Bureau's case page lists no files for case NEPR-MI-2020-0001, its media search finds three of them, the orders before 2022 and five later ones are not at the addresses the others follow, and the order of 2023-12-21 is a scanned image with no text. The page marks these periods "Compiled by FPR".
- A period whose own order is readable must have its quarterly factors printed there or in a correction, or the build stops: a typo in the hand-kept table cannot reach the page.

`periods[].in_force` gives the months a period is in force (a later order can replace its last months: June 2020, September 2025); the page names periods by these months. Two periods may cover the same month when the Bureau corrected a quarter (June 2020, September 2025): the factors of the **later order** apply to that month.

### The bill

customer charge + energy charge (GRS until June 2026: one price for the first 425 kWh, another above; one price since July 2026) + kWh × (FCA + PPCA + CILTA + SUBA-HH + SUBA-NHH + EE + pension + provisional).

**FOS is left out.** It is a credit for homes on a subsidized rate that use up to 500 kWh (the tariff book's Rider FOS), not a charge, and the Bureau's reference bills leave it out too.

### The check

`REFERENCE` in `electricity_bill.py` lists the reference bills the Bureau's orders print (800 kWh GRS, 1,200 kWh GSS) for October 2025 to December 2026, and the 800 kWh GRS bills of August to December 2023. The build fails if the computation differs from any of them by more than 2 cents (the factors are rounded to six decimals, so a cent of difference is normal). The 2019 base rates were confirmed this way for 2025 and the first half of 2026; earlier periods use the same tariff book. The order of 2023-09-29 prints a 1,200 kWh GSS bill of $310.37 for October to December 2023; the computation gives $318.83, and the gap is exactly 1,200 kWh × CILTA, so that table seems to leave CILTA out. It is not in `REFERENCE`.

## A new quarter (by hand)

Near the end of each quarter the Bureau issues its order for the next one (case page: https://energia.pr.gov/en/dockets/?docket=nepr-mi-2020-0001).

1. Add a row to `energy_src/electricity_factors.csv` with the period, months, the order's date and its factors (the July order also changes CILTA, SUBA-HH, SUBA-NHH and EE), and a row to `energy_src/electricity_orders.csv` with the order's date and the address of its PDF (it is usually `https://energia.pr.gov/wp-content/uploads/sites/7/YYYY/MM/YYYYMMDD-MI20200001-Resolucion-y-Orden.pdf`, sometimes ending `-Factores.pdf`). The build checks the new factors against the order's text.
2. Add the order's reference bill(s) to `REFERENCE` in `electricity_bill.py`.
3. Run `python electricity_bill.py`, `python docs/analysis/electricity-bill-2026-12/make_page.py`, `python i18n.py`, `python registry.py`, and the tests.

**Before July 2027** add the FY2028 rows of GRS and GSS to `energy_src/electricity_base_rates.csv` (close the 2026-07 rows with `hasta` = 2027-06): the final order of 2026-04-15 raises the home customer charge to $16 and lowers the energy charge by about 3.3 cents. The page's notes on the base rate name these figures and need a look then too.

## Sources

- Puerto Rico Energy Bureau, case NEPR-MI-2020-0001 (factor orders); case NEPR-AP-2023-0003 (rate review: final order of 2026-04-15 and its executive summary in Spanish). Public documents; no license stated.
- PREPA, Electric Service Rates and Riders (2019); LUMA, *Tarifas y cláusulas de ajuste (riders) del servicio de energía eléctrica*, volume 2, FY2027.
- US Energy Information Administration: Electric Power Annual; Europe Brent spot price. Public domain.

The statements in section 4 come from the final order (legacy debt: chapter six, section XXXVII; rate design and the pension and provisional riders: chapters one and two) and its executive summary (LUMA's request of 2025-07-03 for about 75% more base-rate revenue).
