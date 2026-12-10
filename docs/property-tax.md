# Property tax (CRIM)

Ten series in `economy_series.json`, group **Public money · Property tax**, built by `property_tax.py` and
written by `python economy_series.py --ptax`. Totals by municipio only. No property, owner or taxpayer is read.

## What is in

| Series | Years | Source |
|---|---|---|
| `ptax_real_rate`, `ptax_personal_rate`, `ptax_real_cae` | fiscal 2018 to 2027 | CRIM, Tipos contributivos (one scanned PDF per fiscal year) |
| `ptax_real_parcels`, `ptax_real_value`, `ptax_real_taxable_value`, `ptax_personal_taxable_value` | 2020 | CRIM fiscal plan certified 20 May 2022, appendices 6 and 10 |
| `ptax_real_billed`, `ptax_real_collected` | fiscal 2021 | the same plan, appendix 6 |
| `ptax_real_collection_rate` | fiscal 2016 to 2021 | the same plan, appendix 9 |

Fiscal years run from July to June and are named by the year they end (2027 is 2026-27).

## The rates: a transcription, checked by its own sums

The CRIM posts each year's table at <https://portal.crim360.com/crimpr/CMS/DOCUMENTOS/details.html> as a scan
with no text layer. The build cannot read it, so the ten tables for 2017-18 to 2026-27 were read once with optical
character recognition and saved as `crim_tax_rates.csv` (780 rows; each row names its PDF).

`property_tax.rate_rows()` refuses the file unless, in every row and for real and personal property:

- basic rate + special additional tax (CAE) = municipal rate
- 1.03 (Commonwealth) + municipal rate = combined rate
- combined rate - 0.20 = the rate the taxpayer pays

and unless every year has 78 municipios. A misread digit in one cell breaks a sum.

**To add a year** (the CRIM certifies it each March): add the 78 rows to `crim_tax_rates.csv` with the address of
the new PDF, run `python economy_series.py --ptax`, and update `time.last` in `dictionary_src/datasets.json` and the
years in the three dictionary entries. The tables for 1993-94 to 2016-17 are on the same page and are not transcribed.

The three rates carry `noIsland`: each municipio sets its own rate, so Puerto Rico has no value.

## The roll, billing and collections: read from one PDF

`property_tax.plan()` downloads the fiscal plan (cached in `cache/economy/`) and reads appendices 6, 9 and 10 by
word position with `pdftotext -bbox`. This needs **Poppler** (the Xpdf `pdftotext` that ships with Git for Windows
has no `-bbox`; put Poppler first on PATH). The build stops unless each table has 78 municipios, the rows add up to
the Total row, net taxable value = total - exemptions - exonerations in every row, and appendix 6 agrees with appendix 9.

Cautions that the dictionary entries also state:

- Assessed values are on the 1957 basis, far below market value. They are not adjusted for inflation.
- The plan titles appendix 6 "FY2020", but its text gives the same island totals as figures "as of December 2021
  (FY2022)". The values are filed under 2020, as the table is titled.
- One document, so one year. The Oversight Board gives no warranty about the figures; the plan is not an audit.

## License

Neither source states an open license (`licence_class: unstated`). The CRIM portal's terms reserve copyright in
its contents. The observatory publishes the rates, which are public acts set by municipal ordinance, with credit,
and not the scans. An open license review on `economy_series` asks whether to confirm this with the CRIM in writing.

## What is not in, and why (`site/data/wanted.json`)

- **Parcels: boundaries, assessed value, ownership** (`crim-parcels`, blocked). The Catastro Digital services need a
  token and their license forbids download and redistribution without the CRIM's written authorization. Parcel records
  name owners. See `CATASTRO_ASSESSMENT_2026-10-01.md`.
- **Tax balances and accounts receivable** (`crim-tax-balances`, blocked). A property's balance is shown only to its
  taxpayer. The quarterly accounts receivable reports by municipio are behind the municipal login of the CRIM's
  Portal de Finanzas Municipales.
