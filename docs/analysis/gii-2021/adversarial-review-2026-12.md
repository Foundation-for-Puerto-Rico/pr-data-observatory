# Global Innovation Index: adversarial visualization review

Reviewed against the original profile at commit `7da7df2e`, on 2026-12-16. This review examines the published snapshot, not a new harvest or independent verification of upstream releases.

## Findings and changes

| Reader's challenge | Evidence in the existing page | Improvement |
|---|---|---|
| Does a long profile imply a complete current assessment? | 80 indicators; only 16 updates and 10 indicative comparisons. | Show updated/total and compared/total for every pillar. Bars encode availability, explicitly not performance. |
| Can the historical and current ranks be subtracted? | Different denominators, years, definitions and releases. | Put a direct warning before the profile; preserve the frozen historical record. |
| Is the updated number the number used in the ranking? | Government effectiveness shows 2025 updates but uses 2024 for comparison; capital formation uses an average. | Every comparison card shows `c26_pr_value`, `c26_pr_year`, the modal peer year and peer count, with an explicit mismatch note. |
| What does a position mean in substantive units? | Quartiles were buried inside expanded rows. | Show PR against the peer median and middle 50%, with numerical labels and links to definitions. Each chart has its own scale; no aggregated scores. |
| Do missing values mean poor innovation? | Output pillars have particularly sparse updates. | Keep missingness distinct from zero; explain selection bias and the limits of a whole-system conclusion. |
| Does an education advantage establish innovation capacity? | Enrolment and school life expectancy exceed peer medians, but these do not measure education quality or commercialization. | Add an English/Spanish conclusion that distinguishes measured outcomes, open questions and next evidence priorities. |

## Interpretation

The snapshot places school life expectancy (16.519 vs peer median 14.54) and tertiary enrolment (77.926 vs 54.451) above the median. Government effectiveness (-0.366 vs 0.171), capital formation (14.217 vs 23.291), and inbound mobility (0.426 vs 4.205) fall below it. These comparisons describe different measures and years; they cannot establish causes, policy effects or overall improvement. All values are from `site/data/gii_profile.json`.

## Remaining priorities

1. Recover comparable R&D, business innovation and output measures before attempting a system-wide assessment.
2. Review vintage sensitivity, particularly revised governance series, before interpreting rank differences.
3. The existing “no meaningful change” label uses FPR's 5%-of-IQR descriptive threshold, not a statistical significance test. A future methodological review should distinguish the two explicitly.
4. Resolve historical rank discrepancies through annotations; never overwrite the frozen profile. Existing review and licensing notices remain in place.

## Validation

Run `python -m unittest tests.test_gii`, `python i18n.py`, `node --check site/js/gii.js`, and `node tests/browser/gii_evidence.js` with a local site server and headless Chrome (`CDP_PORT`). The evidence browser checks cover English/Spanish at 1400px and 390px, coverage totals, actual comparison year, indicator links, and horizontal overflow.
