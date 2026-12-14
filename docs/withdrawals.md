# Withdrawal, incidents and retention

How the PR Data Observatory takes data down, answers a privacy or licence incident, retires a dataset, answers a request to remove
something, and how long it keeps what it published (`docs/governance.md`, rule 4.9; decision 134, step 7). The roles are those of
`docs/governance.md`, section 3. The times below are targets of this policy, which is in review: FPR confirms them when it adopts it.

## 1. What every withdrawal leaves on record

A withdrawn file leaves the site through a pull request, like any other change (rule 4.4). Three records stay:

- **The ledger** (`dictionary_src/data_ledger.json`): the build moves the file from `files` to `removed`, with the day, its last size and
  counts. Nothing else is needed for this.
- **The register of withdrawals** (`dictionary_src/withdrawals.json`): one entry for each withdrawal, with the day, the files, the reason,
  the role that decided, a short public note in English and Spanish, and the pull request. The data contract fails when the ledger has a
  removed file and this register has no entry for it (`python governance.py --withdrawals`). The Data governance page lists the entries.
- **The repository's history**: every published version of a file stays in it, except in the case of section 3.

The public note says what was withdrawn and why, in terms that do not repeat what was withdrawn: a privacy withdrawal never names the person
or the place.

## 2. Taking a dataset down

- **Who decides.** The data steward. When the steward cannot be reached, the technical custodian may take down a file in a privacy or
  licence incident (section 3), and the steward confirms or reverses it afterwards.
- **How.** A pull request that removes the file and the layers or pages that read it, and adds the entry of the register. A page that
  quoted its figures says that they were withdrawn, without a link to the old file.
- **How fast.** For a privacy or licence incident: off the site within one working day of the report. For any other reason: in the next
  ordinary change.
- **A correction is not a withdrawal.** A wrong figure is fixed and goes to the list of corrections (rule 4.5). A file is withdrawn only when
  it cannot be published at all, or not in its current form.

## 3. A privacy or licence incident

An incident is published data that should not be: personal data, a place that rule 4.2 says is counted and not drawn, a suppressed count
shown, or data whose terms do not allow publication.

1. Whoever finds it tells the data steward the same day, without repeating the data in a public place (not in an issue or a pull request
   description).
2. The steward takes the file down (section 2). If the data can be fixed, the fixed file returns in a later change, with its own entry.
3. The steward records the incident in the register of withdrawals: the reason, never the data.
4. Personal data, or data that a court or a publisher requires to be erased, is also in the repository's history and in the quarterly
   snapshots. The data owner, with the legal reviewer, decides whether to rewrite the history and delete the snapshots that hold it. Only an
   administrator can do that, and the rule on the published branch must be opened for it. The decision and its day go in the register.
5. A licence incident goes to the legal reviewer; an incident in federal grant content goes to the compliance reviewer as well.

## 4. Retiring a dataset

A dataset is retired when its source stops publishing it, a newer source replaces it, or it no longer serves the site. The steward decides.
The retiring pull request removes the files, points the pages to the replacement when there is one, and adds the entry with reason
`retired`. The old versions stay in the history and in the snapshots, and can still be cited.

## 5. A request to remove something

From a publisher, or from a person who appears in the data or is affected by it:

- It reaches FPR through the contact of the Terms & Conditions page, or the report link of a page. A request made in a public issue is
  answered there with a pointer to the private contact, and nothing more.
- The steward answers within ten working days: what will be removed, or why the data stays (for example, a public record published by its
  own agency).
- A request that shows a privacy or licence incident is handled as section 3, at once.
- A request accepted is a withdrawal, with reason `publisher-request` or `person-request`. The register never names who asked.

## 6. Retention

- **Published versions.** Every version of every published file stays in the repository's history for as long as the repository exists.
  The rule on the published branch blocks force pushes and deleting the branch, so the history is not rewritten, except under section 3.
- **Quarterly snapshot.** On the first day of January, April, July and October, the Snapshot workflow (`.github/workflows/snapshot.yml`)
  tags the published branch `data-YYYY-qN` and attaches `site/data` as a ZIP file to a GitHub release of the same name. A snapshot can be
  cited by its name and day (`docs/governance.md`, rule 4.9). It can also be run by hand. A snapshot is not changed after it is made, except
  under section 3.
- **Raw downloads.** The files the builders download (`cache/`) are not published and not in the repository. How long they are kept, and
  where, is a decision of FPR (`docs/local-rebuilds.md`, section 2).
- **Reports and reviews.** Reports of wrong figures, corrections and reviews stay public in the repository, with their day.
