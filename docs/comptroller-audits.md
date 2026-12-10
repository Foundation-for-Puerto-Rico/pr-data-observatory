# Comptroller audit reports by municipio

Added 2026-12-09. One yearly series in `site/data/economy_series.json`, group "Public money · Comptroller audits":

| Key | What it counts |
|---|---|
| `ocpr_audit_reports` | Audit reports the Oficina del Contralor published on the municipio's government in the calendar year |

Years 2000 to 2025. Puerto Rico also counts reports on municipal consortia, local workforce areas and municipal corporations, which belong to no single municipio (84 of the 1,240 reports).

## What it is, and what it is not

A count of audits, taken from the Comptroller's public list. It is **not** a count of findings and not a measure of corruption or of how well a municipio is run. A report can be clean or critical, and the list does not say which. The Comptroller audits in cycles and can split one audit into several reports, so years with no report are normal, and larger governments have more reports.

The build reads only the list: report number, entity, branch, type and publication date. It never opens a report. The observatory holds no finding, amount or name of an official.

## Source

Oficina del Contralor de Puerto Rico, Informes de auditoría: https://iapconsulta.ocpr.gov.pr/ (no key, no login).

**License.** The Comptroller's legal notice (https://www.ocpr.pr.gov/aviso-legal) says the information on its pages is public, may be shared freely, and asks users to say it comes from the Oficina del Contralor. Recorded as `open-with-conditions`.

## How the build reads it

`comptroller_audits.py` does the work; `python economy_series.py --audits` writes the series (add `--refresh` to read the list again).

The list gives ten rows a request and the page size cannot be raised. The build asks for the branch "MUNICIPIO" only, about 142 requests with a pause between them, and saves what it read in `cache/economy/ocpr_informes.json`. It stops if it received fewer rows than the list reports or if the branch filter was ignored.

A report is placed by the entity's name ("MUNICIPIO DE ...") and counted in the calendar year it was published. The period audited is earlier, often by several years.

## Updating

Once a year, after the year has ended: raise `LAST` in `comptroller_audits.py`, run `python economy_series.py --audits --refresh`, then follow the checklist in `docs/adding-data.md`. Do not schedule it: it is 142 requests to a small government site.
