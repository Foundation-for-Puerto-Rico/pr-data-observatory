"""The register of withdrawals, the procedures and the quarterly snapshot (docs/withdrawals.md; docs/governance.md, rule 4.9; decision 134,
step 7)."""
import json
import sys
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import contract  # noqa: E402
import governance  # noqa: E402
import snapshot  # noqa: E402


def _entry(**kw):
    w = {"date": "2027-02-01", "files": ["x.json"], "reason": "privacy", "decided_by": "data-steward",
         "note": {"en": "A layer held data it should not.", "es": "Una capa tenía datos que no debía."},
         "change": "https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/pull/1"}
    w.update(kw)
    return w


LEDGER = {"files": {}, "removed": {"x.json": {"removed": "2027-02-01"}}}


class Register(unittest.TestCase):
    def test_the_register_is_whole(self):
        self.assertEqual(governance.withdrawal_problems(), [])
        self.assertEqual(contract.validate_withdrawals(), [])

    def test_a_whole_entry_passes(self):
        self.assertEqual(governance.withdrawal_problems([_entry()], LEDGER), [])

    def test_a_removed_file_needs_an_entry(self):
        self.assertIn("x.json", [i for i, _ in governance.withdrawal_problems([], LEDGER)])
        self.assertTrue(contract.validate_withdrawals([], LEDGER))

    def test_a_second_removal_needs_a_second_entry(self):
        led = {"removed": {"x.json": {"removed": "2027-06-01"}}}
        self.assertIn("x.json", [i for i, _ in governance.withdrawal_problems([_entry()], led)])
        self.assertEqual(governance.withdrawal_problems([_entry(), _entry(date="2027-06-01")], led), [])

    def test_each_field(self):
        for bad in (_entry(reason="other"), _entry(decided_by="Jane Doe"), _entry(note={"en": "x"}), _entry(change="pull 1"),
                    _entry(date="1/2/2027"), _entry(files=[]), _entry(who="the mayor")):
            self.assertTrue(governance.withdrawal_problems([bad], LEDGER), bad)
        w = _entry()
        del w["reason"]
        self.assertTrue(governance.withdrawal_problems([w], LEDGER))

    def test_the_page_gets_the_public_part_newest_first(self):
        out = governance.withdrawal_list([_entry(), _entry(date="2027-06-01", reason="retired")])
        self.assertEqual([w["date"] for w in out], ["2027-06-01", "2027-02-01"])
        self.assertEqual(set(out[0]), {"date", "files", "reason", "note", "change"})   # not who decided

    def test_the_summary_carries_it(self):
        self.assertEqual(governance.summary()["withdrawals"], governance.withdrawal_list())

    def test_the_page_names_every_reason(self):
        js = (ROOT / "site" / "js" / "governance_page.js").read_text(encoding="utf-8")
        block = js.split("const WITHDRAWAL_LABEL", 1)[1].split("});", 1)[0]
        for r in governance.WITHDRAWAL_REASONS:
            self.assertIn(f"{r}:" if "-" not in r else f"'{r}':", block)


class Procedures(unittest.TestCase):
    TEXT = (ROOT / "docs" / "withdrawals.md").read_text(encoding="utf-8")

    def test_the_four_procedures_and_retention(self):
        for h in ("## 2. Taking a dataset down", "## 3. A privacy or licence incident", "## 4. Retiring a dataset",
                  "## 5. A request to remove something", "## 6. Retention"):
            self.assertIn(h, self.TEXT)

    def test_roles_never_names(self):
        import re
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", self.TEXT))
        for role in ("data steward", "technical custodian", "data owner", "legal reviewer", "compliance reviewer"):
            self.assertIn(role, self.TEXT)

    def test_the_policy_points_to_it(self):
        pol = (ROOT / "docs" / "governance.md").read_text(encoding="utf-8")
        rule = pol.split("### 4.9", 1)[1].split("\n## ", 1)[0]
        for name in ("dictionary_src/withdrawals.json", "docs/withdrawals.md", "python snapshot.py"):
            self.assertIn(name, rule)


class Snapshot(unittest.TestCase):
    def test_the_name_of_each_quarter(self):
        self.assertEqual(snapshot.tag(date(2027, 1, 1)), "data-2027-q1")
        self.assertEqual(snapshot.tag(date(2027, 3, 31)), "data-2027-q1")
        self.assertEqual(snapshot.tag(date(2027, 4, 1)), "data-2027-q2")
        self.assertEqual(snapshot.tag(date(2026, 12, 14)), "data-2026-q4")

    def test_the_zip_depends_only_on_the_data(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            d = t / "data"
            (d / "sub").mkdir(parents=True)
            (d / "b.json").write_text('{"b": 1}', encoding="utf-8")
            (d / "a.json").write_text('{"a": 1}', encoding="utf-8")
            (d / "sub" / "c.bin").write_bytes(b"\x00\x01")
            n, size = snapshot.write_zip(t / "one.zip", d)
            self.assertEqual((n, size), (3, 18))
            import os, time
            os.utime(d / "a.json", (time.time() + 999, time.time() + 999))
            snapshot.write_zip(t / "two.zip", d)
            self.assertEqual(snapshot.sha256(t / "one.zip"), snapshot.sha256(t / "two.zip"))
            with zipfile.ZipFile(t / "one.zip") as z:
                self.assertEqual(z.namelist(), ["data/a.json", "data/b.json", "data/sub/c.bin"])
                self.assertEqual(z.read("data/sub/c.bin"), b"\x00\x01")

    def test_the_notes(self):
        led = {"history": [{"date": "2027-01-01", "files": 242, "records": 9058087}], "removed": {}}
        n = snapshot.notes("data-2027-q1", date(2027, 1, 1), 244, 165579602, "ab" * 32, led)
        self.assertIn("`data-2027-q1`", n)
        self.assertIn("SHA-256 of the ZIP file: `" + "ab" * 32 + "`", n)
        self.assertIn("9,058,087 records", n)
        self.assertIn("How to cite: Foundation for Puerto Rico. PR Data Observatory, snapshot data-2027-q1 (2027-01-01).", n)
        self.assertIn("Files withdrawn before this day: 0.", n)

    def test_the_workflow(self):
        wf = (ROOT / ".github" / "workflows" / "snapshot.yml").read_text(encoding="utf-8")
        self.assertIn('cron: "0 12 1 1,4,7,10 *"', wf)
        self.assertIn("workflow_dispatch", wf)
        self.assertIn("python snapshot.py --write", wf)
        self.assertIn("gh release view", wf)            # never replaces a snapshot
        self.assertNotIn("--clobber", wf)
        self.assertNotIn("git push", wf)
        self.assertIn("contents: write", wf)


if __name__ == "__main__":
    unittest.main()
