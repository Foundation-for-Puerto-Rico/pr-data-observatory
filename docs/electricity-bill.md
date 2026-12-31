# What we pay for electricity (¿Qué pagamos por la luz?)

A Knowledge Area page (`site/electricity-bill.html`, area `electricbill`, under Infrastructure and Economy) that takes the electricity bill of Puerto Rico apart, for readers with no background in utility rates. Requested by FPR staff on 2026-12-10 as an educational page; drafted with Claude (AI), so it is `published` with `review: true` and `ai: true` and keeps `noindex` until the project lead takes the marker off.

## What the page shows

1. **Your bill, piece by piece.** A calculator: a home (rate GRS) or a small business (rate GSS), any kWh in a month and any period since May 2019. It draws the bill as one bar split by charge and a table (cents per kWh, dollars, share), says how much of it is fuel and purchased power, and, when the choice is one of the Energy Bureau's reference bills, the figure the Bureau's order prints. Then one note per charge: what it pays for.
2. **Each charge since 2019.** The bill of an 800 kWh home (the Bureau's reference amount) in cents per kWh, month by month, stacked by charge group; the factors of every period in a table.
3. **What homes and businesses pay on average.** EIA's revenue, sales and customers by sector, 2015 to the last full year: the average monthly bill and use, and the price beside the United States'.
4. **What moves the price.** The fuel and purchased power charges beside the Brent price; notes on the base rate and the rate review, pensions, PREPA's old debt and who runs what.

## Data: `electricity_orders.py` and `electricity_bill.py` → `site/data/electricity_bill.json`

```
python electricity_orders.py            # find the Energy Bureau's orders, read their factors, write energy_src/electricity_order_factors.csv
python electricity_orders.py --check    # the same, writing nothing; exit 1 when the Bureau has an order the table lacks or an order says otherwise
python electricity_bill.py              # build (downloads only what cache/electricity_bill/ lacks)
python electricity_bill.py --refresh    # download the EIA files again, then build
python electricity_bill.py --check      # rebuild from the cache; exit 1 when the published file differs
python docs/analysis/electricity-bill-2026-12/make_page.py   # then: python i18n.py
```

| Input | Kept | What |
|---|---|---|
| `energy_src/electricity_order_factors.csv` | script | A row for each order of the Energy Bureau that sets factors, since April 2019: `orden` (its date), `caso`, `url` (the PDF), `lectura` (`texto`, or `ocr` for a scanned image), `desde` (the first month its factors apply), `hasta` (the last one, only where the order says so), and only the factors that order sets, in dollars per kWh: `fca`, `ppca`, `fos`, `cilta`, `suba_hh`, `suba_nhh`, `ee`, `pension`, `provisional`, `tup` (a refund, so below zero). An order can have two rows when one of its factors ends before the others. Never edit it: run `electricity_orders.py`. |
| `energy_src/electricity_base_rates.csv` | by hand | The customer charge and energy charge of GRS and GSS for each span of time, with the tariff book and sheet: the 2019 book (May 2019 to June 2026) and LUMA's FY2027 book (from July 2026). |
| EIA Electric Power Annual, tables 12.1–12.4 and 2.4 | script | Puerto Rico's customers, sales, revenue and price by sector each year since 2015; the US price by sector. |
| EIA Brent spot price, monthly (`RBRTEm.xls`) | script | The price of oil since 2015. |

### Where the factors come from

Every factor is read from the order that sets it. Until December 2026 the factors were a hand copy of LUMA's *Tabla de Factores* (LUMA's website bars scripts). That broke the project's rule on data compiled by FPR, which allows a hand copy only where no source a script can read exists.

- **Where the orders are.** energia.pr.gov lists every document of a case on one public page, with its date, title and subject. The page of case NEPR-MI-2020-0001 is filed under a misspelled address, <https://energia.pr.gov/numero_orden/nerp-mi-2020-0001/> ("nerp"), so a search for the case number does not lead to it; the site's own sitemap does. The orders of 2019 are in <https://energia.pr.gov/numero_orden/cepr-ap-2015-0001/>. One order of 2025-07-31 in <https://energia.pr.gov/numero_orden/nepr-ap-2023-0003/> set the pension and provisional charges.
- **Which ones set factors.** The program picks them by their subject ("Determinación sobre los Factores…", "Ajuste Acelerado…", "Determination on the Permanent Rates Rider Factors…"). An order it picks must hold a table of factors, or be in `NO_FACTORS` with the reason; otherwise the program stops.
- **What it reads.** Each order's table of effective dates ("Fechas de Efectividad"). `pdftotext` can print a label one line away from its number, so the numbers are matched to the factors by their order in the table, which does not change: CILTA, SUBA-HH, SUBA-NHH, EE, then FCA, PPCA, FOS. Three orders are read another way: 2019-04-25 (its table has no dates and starts with the FCA), 2019-06-28 (its table shows how each factor was computed, so the factors come from the sentences that order them) and 2025-07-31 of case NEPR-AP-2023-0003 (no table).
- **Scanned orders.** Nine of the 39 orders (the eight from 2019-04-25 to 2020-09-29, and 2023-12-21) have no text in the PDF. The program reads their pages with RapidOCR, on the same computer (`pip install pypdfium2 rapidocr-onnxruntime`). Only a scan that the cache lacks needs it.
- **The guard.** Each factor must be printed at least twice in the orders (an order repeats it in its text, and the next orders quote it), so one misread digit stops the program. The reference bills (below) are a second check.
- **When a factor applies.** From the month after its order until a later order sets it again. The order of 2020-05-30 corrected June 2020, and the one of 2025-07-31 corrected the purchased power factor of August and September 2025. `periods` in the data file are the runs of months under the same orders.

**A factor that was ordered and never charged.** The order of 2019-09-27 set an energy efficiency charge (EE) of 0.1121 cents from October 2019. The order of 2019-09-30 moved it to November, and the one of 2019-10-24 cancelled it and kept the rest of the September order; the order of 2020-03-27 (note 2) says it was not implemented. It is in `NOT_APPLIED`, and EE starts in July 2024.

The change was checked on 2026-12-16 against the hand copy, month by month (92 months, 9 factors, 828 values): 826 are the same. The orders showed two errors in the hand copy:

- **FOS of May and June 2019** was 0.001884; the order says 0.018884. FOS is not in the bills, so no bill changed.
- **The refund (TUP) was missing.** The order of 2019-06-28 gave back 0.7771 cents per kWh from July 2019 to June 2020, $123,022,024 in all, because the provisional rate of August 2016 to April 2019 had collected more than the permanent rate allowed. The orders of 2019-09-27, 2019-12-27 and 2020-03-27 keep it, and the one of 2020-06-28 ends it on June 30, 2020. The 800 kWh home bill of those 12 months is $6.22 lower than the page showed before. EIA's average home price of 2020 (19.24 cents) is closer to the bill of an average home with the refund (19.41) than without it (19.80).

The factors of October to December 2022 and of January to March 2023 are the same in both orders (2022-09-29 and 2022-12-29); it is not a copying error.

### The bill

customer charge + energy charge (GRS until June 2026: one price for the first 425 kWh, another above; one price since July 2026) + kWh × (FCA + PPCA + CILTA + SUBA-HH + SUBA-NHH + EE + pension + provisional + TUP). TUP is a refund, so it is below zero.

**FOS is left out.** It is a credit for homes on a subsidized rate that use up to 500 kWh (the tariff book's Rider FOS), not a charge, and the Bureau's reference bills leave it out too.

### The check

`REFERENCE` in `electricity_bill.py` lists the reference bills the Bureau's orders print (800 kWh GRS, 1,200 kWh GSS) for October 2025 to December 2026, and the 800 kWh GRS bills of August to December 2023. The build fails if the computation differs from any of them by more than 2 cents (the factors are rounded to six decimals, so a cent of difference is normal). The 2019 base rates were confirmed this way for 2025 and the first half of 2026; earlier periods use the same tariff book. The order of 2023-09-29 prints a 1,200 kWh GSS bill of $310.37 for October to December 2023; the computation gives $318.83, and the gap is exactly 1,200 kWh × CILTA, so that table seems to leave CILTA out. It is not in `REFERENCE`.

## A new quarter

Near the end of each quarter the Bureau issues its order for the next one.

1. Run `python electricity_orders.py`. It finds the new order, reads it and adds its row. Read the row beside the order.
2. Add the order's reference bill(s) to `REFERENCE` in `electricity_bill.py`.
3. Run `python electricity_bill.py`, `python docs/analysis/electricity-bill-2026-12/make_page.py`, `python i18n.py`, `python registry.py`, and the tests.

**Before July 2027** add the FY2028 rows of GRS and GSS to `energy_src/electricity_base_rates.csv` (close the 2026-07 rows with `hasta` = 2027-06): the final order of 2026-04-15 raises the home customer charge to $16 and lowers the energy charge from $0.08648 to $0.06275 per kWh, about 2.4 cents (Appendix B, the adopted rates; the order's introduction says "about 3.3 cents", which no pair of adopted rates gives, so the page follows Appendix B; corrected 2026-12-29). The page's notes on the base rate name these figures and need a look then too.

## Sources

- Puerto Rico Energy Bureau, case NEPR-MI-2020-0001 (factor orders); case NEPR-AP-2023-0003 (rate review: final order of 2026-04-15 and its executive summary in Spanish). Public documents; no license stated.
- PREPA, Electric Service Rates and Riders (2019); LUMA, *Tarifas y cláusulas de ajuste (riders) del servicio de energía eléctrica*, volume 2, FY2027.
- US Energy Information Administration: Electric Power Annual; Europe Brent spot price. Public domain.

The statements in section 4 come from the final order (legacy debt: chapter six, section XXXVII; rate design and the pension and provisional riders: chapters one and two) and its executive summary (LUMA's request of 2025-07-03 for about 75% more base-rate revenue).
