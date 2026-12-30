"""The scheduled jobs publish only through a pull request that passes the required checks (docs/automation.md)."""
import re
import unittest
from pathlib import Path

WF = Path(__file__).resolve().parents[1] / ".github" / "workflows"


class Workflows(unittest.TestCase):
    def test_the_required_check_is_the_tests_job(self):
        t = (WF / "tests.yml").read_text(encoding="utf-8")
        self.assertRegex(t, r"(?m)^jobs:\n  checks:\n", 'the ruleset requires a status named "checks": the job must keep that name')
        self.assertIn("pull_request:", t)

    def test_the_transit_bot_publishes_only_through_a_checked_pull_request(self):
        t = (WF / "refresh-transit.yml").read_text(encoding="utf-8")
        self.assertIn("actions/create-github-app-token@", t)
        self.assertIn("if: vars.BOT_APP_ID != ''", t, "without the App the job must still run (it pushes its branch only)")
        self.assertIn("secrets.BOT_APP_PRIVATE_KEY", t)
        self.assertIn('bash .github/bot-merge.sh "$branch"', t, "the App merges once the required checks pass (auto-merge alone waits for an approval)")
        self.assertNotIn("gh workflow run pages.yml", t, "publishing before the merge would deploy the old main")
        self.assertNotIn("/statuses/", t, "the bot must not report the required check itself")
        self.assertNotRegex(t, r"(?m)^\s+(statuses|actions): write", "the workflow token needs no more than contents: write")
        order = [t.index(s) for s in ("python -u refresh_network.py", "python check_refresh.py", "node --test", "git push -u origin")]
        self.assertEqual(order, sorted(order), "the data checks and tests run before anything is pushed")

    def test_only_the_nightly_job_writes_the_ledger(self):
        # docs/generated-files.md: a pull request that changed the ledger would conflict with every other one
        night, rebuild = ((WF / f).read_text(encoding="utf-8") for f in ("refresh-transit.yml", "rebuild.yml"))
        self.assertRegex(night, r"git add site/data[^\n]*dictionary_src/data_ledger\.json")
        self.assertLess(night.index("python -u refresh_network.py"), night.index("python registry.py --record"))
        self.assertLess(night.index("python registry.py --record"), night.index("git push -u origin"))
        for wf in WF.glob("*.yml"):
            if wf.name != "refresh-transit.yml":
                t = wf.read_text(encoding="utf-8")
                self.assertNotIn("--record", t, wf.name)
                self.assertNotRegex(t, r"git add[^\n]*data_ledger", wf.name)

    def test_the_generated_files_are_built_before_they_are_read(self):
        for wf, reader in (("tests.yml", "unittest discover"), ("tests.yml", "connector/bundle_data.sh"), ("pages.yml", "connector/bundle_data.sh"), ("pages.yml", "tests/facts.js"),
                           ("pages.yml", "static-web-apps-deploy"), ("snapshot.yml", "snapshot.py --write"), ("refresh-transit.yml", "-u refresh_network.py"), ("rebuild.yml", "bash .rebuild.sh")):
            t = (WF / wf).read_text(encoding="utf-8")
            self.assertLess(t.index("run: python generate.py"), t.index(reader), f"{wf}: {reader}")

    def test_the_dates_come_from_the_whole_history(self):
        for wf in ("pages.yml", "snapshot.yml", "refresh-transit.yml"):
            self.assertRegex((WF / wf).read_text(encoding="utf-8"), r"fetch-depth: 0\b", wf)

    def test_a_change_to_a_source_of_the_generated_files_publishes_the_site(self):
        t = (WF / "pages.yml").read_text(encoding="utf-8")
        paths = t[t.index("paths: ["):].split("\n", 1)[0]
        for p in ("site/**", "connector/**", "dictionary_src/**", "i18n_src/**", "*.py"):
            self.assertIn(f'"{p}"', paths)

    def test_main_is_tested_after_each_merge(self):
        self.assertRegex((WF / "tests.yml").read_text(encoding="utf-8"), r"push:\n    branches: \[main\]")


if __name__ == "__main__":
    unittest.main()


class BotMerge(unittest.TestCase):
    def test_the_bot_merges_directly_never_as_an_admin_and_falls_back_to_auto_merge(self):
        t = (WF.parent / "bot-merge.sh").read_text(encoding="utf-8")
        self.assertIn('gh api -X PUT "repos/${GITHUB_REPOSITORY}/pulls/${number}/merge"', t,
                      "a direct merge through the API: the App's exemption from the approval applies only to it, and gh pr merge refuses a blocked pull request on its own side")
        self.assertIn('gh pr merge "$branch" --auto --merge', t, "if the merge keeps failing, auto-merge as before, for a person to finish")
        self.assertNotIn("--admin", t, "the ruleset that asks for the checks has no bypass: the bot never overrides it")
        self.assertIn("45 * 60", t, "the job does not wait forever")

