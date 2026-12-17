#!/usr/bin/env bash
# Merges a bot pull request once its required checks pass: bot-merge.sh BRANCH [--delete-branch].
# Run with the observatory App's token (GH_TOKEN). The App is a bypass actor of the ruleset on main that asks for an approval
# (people with write access need one), but GitHub applies a bypass only to a direct merge, not to auto-merge: a bot pull request
# left on auto-merge waited for an approval that nobody gives (2026-12-12). So the job merges directly, as the App.
# It calls the REST merge endpoint, not `gh pr merge`: gh refuses on its own side while the pull request shows as blocked
# (it asks for an admin override), before GitHub can apply the App's bypass (2026-12-15, #241).
# The other ruleset on main (a pull request and the "checks" job, no bypass) still holds, so GitHub refuses the merge until
# "checks" passes; the script tries again every minute. It needs no permission beyond the App's (docs/automation.md).
# After 45 minutes (tests.yml takes about 10), or if "checks" failed, it turns on auto-merge as before and leaves the pull request for a person.
set -u
branch="$1"; shift
delete=0; [ "${1:-}" = "--delete-branch" ] && delete=1
number=$(gh pr view "$branch" --json number --jq .number)
deadline=$(( $(date +%s) + 45 * 60 ))
sleep 60
while :; do
  if gh api -X PUT "repos/${GITHUB_REPOSITORY}/pulls/${number}/merge" -f merge_method=merge --jq .message; then
    echo "Merged #${number} (${branch})."
    if [ $delete -eq 1 ]; then git push origin --delete "$branch" || true; fi
    exit 0
  fi
  if [ "$(date +%s)" -ge "$deadline" ]; then
    echo "::warning::#${number} (${branch}) could not be merged within 45 minutes (checks failed or still running); auto-merge is on, and a person may have to merge it."
    gh pr merge "$branch" --auto --merge || true
    exit 0
  fi
  sleep 60
done
