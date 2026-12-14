#!/usr/bin/env bash
# Merges a bot pull request once its required checks pass: bot-merge.sh BRANCH [extra gh pr merge flags, e.g. --delete-branch].
# Run with the observatory App's token (GH_TOKEN). The App is a bypass actor of the ruleset on main that asks for an approval
# (people with write access need one), but GitHub applies a bypass only to a direct merge, not to auto-merge: a bot pull request
# left on auto-merge waited for an approval that nobody gives (2026-12-12). So the job merges directly, as the App.
# The other ruleset on main (a pull request and the "checks" job, no bypass) still holds, so GitHub refuses the merge until
# "checks" passes; the script tries again every minute. It needs no permission beyond the App's (docs/automation.md).
# After 45 minutes (tests.yml takes about 10), or if "checks" failed, it turns on auto-merge as before and leaves the pull request for a person.
set -u
branch="$1"; shift
deadline=$(( $(date +%s) + 45 * 60 ))
sleep 60
while :; do
  if gh pr merge "$branch" --merge "$@"; then echo "Merged ${branch}."; exit 0; fi
  if [ "$(date +%s)" -ge "$deadline" ]; then
    echo "::warning::${branch} could not be merged within 45 minutes (checks failed or still running); auto-merge is on, and a person may have to merge it."
    gh pr merge "$branch" --auto --merge "$@" || true
    exit 0
  fi
  sleep 60
done
