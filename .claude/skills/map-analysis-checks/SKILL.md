---
name: map-analysis-checks
description: Use before building, changing or reviewing an analysis that puts a computed figure on a map or page of the Observatory (walking or driving reach, distance to a service, transit access, exposure, areas, buffers, counts inside a polygon). Úsalo antes de crear, cambiar o revisar un análisis de mapas del Observatorio. Not for a change of text, color or layout that leaves the figures alone.
---

# Map analysis checks

A map can look right and be wrong. These five rules come from a review of the 15-minute map (`docs/reach15.md`). Its tests passed, yet they missed buses boarded after they had left, distances in the wrong unit and text that no longer matched the data.

Apply the rules that fit the analysis, and say which ones you left out and why. Keep the rules of `docs/adding-data.md` and `docs/governance.md`; this skill adds to them and replaces none.

## 1. Test with a known answer, then break it on purpose

Comparing results with each other (walking reaches less than driving) does not catch a wrong calculation.

- Write at least one test with a made-up case small enough to work out by hand: one straight street, one bus, one square. Put the arithmetic in the test.
- Then, in a copy outside the repository, damage one thing at a time and run the tests. Start with these: latitude and longitude swapped; points shifted 200 m; minutes read as seconds; km/h used as m/s; a distance with no correction for latitude; half the rows missing; rows counted twice; a limit or radius changed; a rule skipped (one-way streets, a bus that already left).
- For each damage the tests miss, add a check, or write in the record that it is not covered. Never commit the damaged copy.

Examples: `street()` and `onStreet()` in `tests/reach15.test.js`.

## 2. Snap to what each mode can use, and count what does not connect

- Snap a walker to a street where walking is allowed, never to an expressway, and a car to a street open to cars.
- Set a maximum distance and state it.
- Report the points that do not connect as their own number. Never drop them in silence, and never count them as "zero access".

## 3. Say "not verified" when a check did not run

A check that could not run (no network, a missing file, a skipped test) has not passed. Name it, say why it did not run, and say what would let it run. Give three separate counts: passed, failed, not verified.

If a figure depends on a condition nobody checked, hold the figure or state the condition next to it.

## 4. Take every changing figure from the data file

- A number, date or list of places that changes with the data is written by the page from the data file, not typed into the text. Example: `transitText` in `site/js/reach15_page.js`.
- If a generator writes the text, the job that refreshes the data must run that generator too.
- Add a test that compares the page with the data.
- Label each assumption borrowed from another place, next to the figure it affects.

## 5. Keep a record of the analysis

Put this section in the document of the analysis under `docs/`. Write "not recorded" where a value is unknown; do not guess it.

```markdown
## Analysis record

| Field | Value |
| --- | --- |
| Question | What the figure answers, for whom, where and when |
| Result | The files and pages it feeds, and the date of this version |
| Sources | Each file: publisher, date of the source, date downloaded, license |
| File hashes | SHA-256 of each input that no nightly job rewrites |
| Assumptions | Each value, its source, and whether it is local or borrowed |
| Not connected | How many points were left out, and why |
| Limits | What the figure does not count, and what would change it most |
| Sensitivity | The result when the main assumption moves (another hour, speed or radius) |
| Rerun | The exact commands |
| Checks | Passed, failed and not verified, by name |
```

For inputs that a nightly job rewrites, give the commit instead of the hash.

## When you finish

Report in this order: what you found, what the tests now catch, what is still not verified. Do not decide which place is "best" or who should receive a service: show the figures and the limits, and leave the decision to the responsible person.

The approach was inspired by [OpenMapStack](https://github.com/jaakla/openmapstack-skills) (MIT license). No text or code was copied from it.
