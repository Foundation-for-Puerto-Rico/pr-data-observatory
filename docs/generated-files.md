# Generated files

About 200 published files are worked out from other files of this repository: the dictionary (`dictionary*.json`, `licences.json`, `credits.json`), the catalog (`catalog*.json`), the inventory (`registry.json`, `dcat.jsonld`, `datapackage.json`) and the Spanish bundles (`site/i18n/es.*.js`). They are not stored here. The site publishes them at the same addresses as before.

## What to do

- **In a pull request**, leave them out. Git ignores them, and a test fails if one is committed. Leave `dictionary_src/data_ledger.json` out too: only the nightly job writes it.
- **On your computer**, run `python generate.py` after you clone the repository, and again after you change or pull a source (`dictionary_src/`, `i18n_src/`, a data file). It takes about 2 minutes. After a change to the Spanish only, `python i18n.py` is enough (about 30 seconds).
- **To add a dataset**, commit its data file, its script and its records in `dictionary_src/` and `i18n_src/` (`docs/adding-data.md`). Still commit `data_checks.json`, `data_facts.json` and `data_standards.json` when their scripts change them.

## Bringing an older branch up to date

A branch from before this change still has the files, so merging `main` into it reports them as "deleted in main". Remove them and take main's ledger:

```
git merge origin/main
git checkout origin/main -- dictionary_src/data_ledger.json
python generate.py --list | xargs -r git rm -q --cached --ignore-unmatch
```

Then resolve any other conflict, which is a real one, and commit.

## Version stamps

Pages load scripts and styles with a number, as in `js/app.js?v=12`, so a browser fetches a file again after it changes. Do not raise these numbers. When the site is published, `stamps.py` replaces each one, in the published copy only, with a number worked out from the content of the file and of the files it loads. On `js/i18n.js` the number also covers the Spanish of that page.

- A new `<script>`, stylesheet or script loaded by another script still needs a number, so that it gets a stamp: write `?v=1`. Write it as plain text (`'js/x.js?v=1'`), not put together from variables.
- When two branches changed the same number, keep either one.
- `python stamps.py site --check` fails when a stamped file does not exist.

## Why

They hold totals, sizes and dates of the whole site, so two pull requests that changed different data still rewrote the same lines and conflicted. On December 29, 2026, six open pull requests conflicted with `main` on `data_ledger.json`, `registry.json` and `catalog.json` and on nothing else. Each merge meant a sync and another run of the tests for all the others.

## How it works

`generate.py` lists the files and runs their four scripts in the order they need each other. The Tests, Publish site, Rebuild, transit refresh and Snapshot workflows run it before anything reads the files.

- **If the build fails while publishing**, nothing is uploaded and the site stays as it was. Publishing also stops when the data contract, the Spanish or the page weights fail.
- **Two pull requests can each pass and still break something together**, now that nothing makes the second one sync first. The Tests workflow runs again on `main` after each merge to catch that.

## What is stored on purpose

- `dictionary_src/data_ledger.json` holds the date each file was first published and last changed. The files themselves cannot give those dates back (`docs/data-management.md`, section 4).
- `data_checks.json`, `data_facts.json` and `data_standards.json` keep the date their results last changed.
