"""The register of credentials, its clock, the files of rule 4.8 and the runbook of local rebuilds (docs/governance.md, rule 4.8;
decision 134, step 6)."""
import copy
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import contract  # noqa: E402
import freshness  # noqa: E402
import governance  # noqa: E402


def _record(**kw):
    r = {"id": "k", "names": ["K_TOKEN"], "service": "S", "for": "Reads S.", "workflows": ["a.yml"], "scripts": [],
         "owner_role": "technical-custodian", "expires": None, "expires_note": "Not recorded.", "guide": "docs/governance.md", "recorded": "2026-12-14"}
    r.update(kw)
    return r


class Register(unittest.TestCase):
    def test_the_register_is_whole(self):
        self.assertEqual(governance.credential_problems(), [])

    def test_every_secret_of_every_workflow_has_a_record(self):
        named = {n for r in governance.credentials() for n in r["names"]}
        self.assertTrue(set(governance._workflow_secrets()) <= named)
        self.assertIn("FAC_API_KEY", named)   # read by local rebuilds only, no workflow

    def test_no_record_holds_a_value(self):
        text = (ROOT / "dictionary_src" / "credentials.json").read_text(encoding="utf-8")
        for r in governance.credentials():
            self.assertEqual(set(r), set(governance.CREDENTIAL_FIELDS))
            self.assertIn(r["owner_role"], governance.ROLES)
        for word in ("ghp_", "github_pat_", "-----BEGIN", "sv=20", "sig="):
            self.assertNotIn(word, text)

    def test_the_days_a_source_states_are_recorded(self):
        days = {r["id"]: r["expires"] for r in governance.credentials()}
        self.assertTrue(days["earthdata"])          # recorded the day the token was made
        self.assertTrue(days["large_layers_sas"])   # one year from the day the secret was set (docs/azure.md)


class Problems(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "docs").mkdir()
        (self.root / "docs" / "governance.md").write_text("x", encoding="utf-8")
        self.wf = self.root / "wf"
        self.wf.mkdir()
        (self.wf / "a.yml").write_text("env:\n  K: ${{ secrets.K_TOKEN }}\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_it(self, reg):
        return governance.credential_problems(reg, folder=self.wf, root=self.root)

    def test_a_whole_record_passes(self):
        self.assertEqual(self.run_it([_record()]), [])

    def test_a_secret_with_no_record(self):
        (self.wf / "b.yml").write_text("x: ${{ secrets.OTHER_KEY }}\n", encoding="utf-8")
        self.assertIn("OTHER_KEY", [i for i, _ in self.run_it([_record()])])

    def test_a_key_a_script_reads(self):
        (self.root / "s.py").write_text('import os\nk = os.environ.get("NEW_API_KEY")\nd = os.environ.get("SOME_DIR")\n', encoding="utf-8")
        ids = [i for i, _ in self.run_it([_record()])]
        self.assertIn("NEW_API_KEY", ids)
        self.assertNotIn("SOME_DIR", ids)

    def test_a_value_field_fails(self):
        self.assertTrue(self.run_it([_record(value="abc")]))

    def test_a_missing_field_fails(self):
        r = _record()
        del r["guide"]
        self.assertTrue(self.run_it([r]))

    def test_a_person_in_place_of_a_role_fails(self):
        self.assertTrue(self.run_it([_record(owner_role="Jane Doe")]))

    def test_a_bad_day_fails(self):
        self.assertTrue(self.run_it([_record(expires="2027-1-2")]))
        self.assertTrue(self.run_it([_record(recorded="today")]))

    def test_a_guide_that_is_not_there_fails(self):
        self.assertTrue(self.run_it([_record(guide="docs/none.md")]))

    def test_workflows_must_match(self):
        self.assertTrue(self.run_it([_record(workflows=["a.yml", "z.yml"])]))
        self.assertTrue(self.run_it([_record(workflows=[])]))

    def test_a_record_nothing_uses_fails(self):
        self.assertTrue(self.run_it([_record(), _record(id="old", names=["OLD_TOKEN"], workflows=[])]))

    def test_one_name_in_two_records_fails(self):
        self.assertTrue(self.run_it([_record(), _record(id="k2")]))


class Clock(unittest.TestCase):
    REG = [_record(id="a", expires="2027-01-02"), _record(id="b", expires="2027-12-10"), _record(id="c", expires=None)]

    def test_due_within_thirty_days(self):
        c = governance.credential_clock(date(2026, 12, 14), self.REG)
        self.assertEqual(c["due"], [("a", "2027-01-02", 19)])
        self.assertEqual(c["unrecorded"], ["c"])

    def test_not_due_before(self):
        self.assertEqual(governance.credential_clock(date(2026, 12, 2), self.REG)["due"], [])
        self.assertEqual(governance.credential_clock(date(2026, 12, 3), self.REG)["due"], [("a", "2027-01-02", 30)])

    def test_run_out(self):
        self.assertEqual(governance.credential_clock(date(2027, 1, 5), self.REG)["due"], [("a", "2027-01-02", -3)])

    def test_the_contract_warns_and_does_not_fail(self):
        P = contract.validate_credentials(date(2026, 12, 14), self.REG)   # the made-up register also misses the real secrets: errors
        warns = [p for p in P if p[0] == "warning"]
        self.assertEqual([p[2] for p in warns], ["a"])
        self.assertIn("in 19 days", warns[0][3])
        self.assertEqual(contract.validate_credentials(date(2026, 1, 1)), [])   # the real register, far from any day

    def test_the_contract_fails_on_a_record_that_is_not_whole(self):
        r = copy.deepcopy(self.REG)
        del r[1]["service"]
        self.assertIn("error", [p[0] for p in contract.validate_credentials(date(2026, 12, 14), r)])


class Freshness(unittest.TestCase):
    def test_the_daily_issue_lists_a_credential_once(self):
        day = next(r["expires"] for r in governance.credentials() if r["id"] == "earthdata")
        d0 = date.fromordinal(date.fromisoformat(day).toordinal() - 19)
        state = {}
        md, new = freshness.credentials_part(state, d0)
        self.assertIn(f"`earthdata`: runs out on {day}, in 19 days", md)
        self.assertEqual(new, 1)
        md2, new2 = freshness.credentials_part(state, date.fromordinal(d0.toordinal() + 1))
        self.assertIn("in 18 days", md2)
        self.assertEqual(new2, 0)

    def test_nothing_due_says_nothing(self):
        first = min(r["expires"] for r in governance.credentials() if r["expires"])
        self.assertEqual(freshness.credentials_part({}, date.fromordinal(date.fromisoformat(first).toordinal() - 31)), ("", 0))


class Protected(unittest.TestCase):
    def test_the_files_of_rule_48(self):
        names = ["dictionary_src/sources.json", "site/licenses/odbl-1.0.txt", "site/js/app.js", "contract.py", "docs/governance.md",
                 "dictionary_src/credentials.json", "dictionary_src/entries/x.json", "places_privacy.py"]
        self.assertEqual(governance.protected_changes(names), sorted(["dictionary_src/sources.json", "site/licenses/odbl-1.0.txt", "contract.py",
                                                                      "docs/governance.md", "dictionary_src/credentials.json", "places_privacy.py"]))

    def test_every_protected_path_exists(self):
        for p in governance.PROTECTED:
            self.assertTrue((ROOT / p).exists(), p)

    def test_the_policy_names_every_protected_file(self):
        text = (ROOT / "docs" / "governance.md").read_text(encoding="utf-8")
        rule = text.split("### 4.8", 1)[1].split("\n## ", 1)[0]
        for p in governance.PROTECTED:
            if p != "dictionary_src/credentials.json":   # named as "the register of credentials"
                self.assertIn(f"`{p}`", rule, p)

    def test_the_workflow_runs_it(self):
        wf = (ROOT / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
        self.assertIn("python governance.py --protected FETCH_HEAD", wf)


class Runbook(unittest.TestCase):
    def test_the_table_is_current(self):
        text = freshness.RUNBOOK.read_text(encoding="utf-8").replace("\r\n", "\n")
        self.assertEqual(freshness._between(freshness.RUNBOOK, freshness.RUN_START, freshness.RUN_END),
                         freshness.runbook_table(freshness.load_schedule()))
        self.assertIn("## 5. Continuity", text)

    def test_every_local_unit_is_in_it(self):
        sched = freshness.load_schedule()
        table = freshness.runbook_table(sched)
        local = [u for u, x in sched["units"].items() if x["where"] == "local"]
        self.assertTrue(local)
        for u in local:
            self.assertIn(f"| `{u}` |", table)
        self.assertEqual(table.count("\n| `"), len(local))

    def test_no_contact_is_written(self):
        import re
        for f in (freshness.RUNBOOK, ROOT / "dictionary_src" / "credentials.json"):
            self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", f.read_text(encoding="utf-8")), f.name)


if __name__ == "__main__":
    unittest.main()
