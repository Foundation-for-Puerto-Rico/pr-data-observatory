# Generated files

About 200 published files are worked out from other files of this repository: the dictionary (`dictionary*.json`, `licences.json`, `credits.json`), the catalog (`catalog*.json`), the inventory (`registry.json`, `dcat.jsonld`, `datapackage.json`) and the Spanish bundles (`site/i18n/es.*.js`). `generate.py` lists them and builds them in the order they need each other.

## Why they are moving out of the repository

They hold totals, sizes and dates of the whole site, so two pull requests that change different data still rewrite the same lines and conflict. On December 29, 2026, six open pull requests conflicted with `main` on `data_ledger.json`, `registry.json` and `catalog.json` and on nothing else. Each merge meant a sync and another run of the tests for all the others.

The plan has four steps, each in its own pull request:

1. **Rehearsal (now).** Publishing builds the files again and compares them with the stored ones. The stored ones are still what the site publishes.
2. **Stop storing them.** The tests and publishing build them.
3. **Script version numbers** (`?v=`) set when the site is published.
4. **Proof.** Two data pull requests merged one after the other without a sync.

## For now, nothing changes in how you work

Commit the generated files as before (`python i18n.py`, `python dictionary.py`, `python catalog.py`, `python registry.py`, or `python generate.py` for all of them in order). The Tests workflow still fails when they are out of date.

## The rehearsal

The `rehearsal` job of `pages.yml` runs `python generate.py --rehearse` after each merge that publishes. It deletes the generated files, builds them from their sources and compares what they say. It leaves out the build day, the ledger's dates and version counts, and compressed sizes, which differ by a few bytes between machines. The result is in the run's summary, and a difference shows as a warning. The job runs beside the one that publishes and cannot stop it.

## What is not in the list

- `dictionary_src/data_ledger.json` holds the date each file was first published and last changed. The files themselves cannot give those dates back, so the ledger stays stored.
- `data_checks.json`, `data_facts.json` and `data_standards.json` keep the date their results last changed.
