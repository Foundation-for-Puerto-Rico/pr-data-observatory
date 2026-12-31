"""generate.py: the list of generated files and the order they are built in (docs/generated-files.md)."""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import generate  # noqa: E402
import ledger  # noqa: E402


class TheList(unittest.TestCase):
    def test_it_has_what_the_four_scripts_write_and_no_source(self):
        have = set(generate.files())
        for f in ("dictionary.json", "dictionary_list.json", "dictionary_summary.json", "licences.json", "credits.json", "catalog.json", "catalog_index.json",
                  "catalog_es.json", "catalog_views.json", "catalog_domains.json", *ledger.NOT_LISTED):
            self.assertIn(f"site/data/{f}", have)
        self.assertTrue(any(f.startswith("site/i18n/es.") for f in have))
        for f in ("data_checks.json", "data_facts.json", "data_standards.json", "municipalities.json", "wanted.json"):
            self.assertNotIn(f"site/data/{f}", have, "a file with content of its own must be stored")

    def test_no_dataset_is_in_it(self):
        data = {f"site/data/{f}" for f, d in ledger.load()["files"].items() if d.get("kind") == "data"}
        self.assertEqual(data & set(generate.files()), set())

    def test_git_ignores_them_and_stores_none(self):
        ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        for p in generate.PATTERNS:
            self.assertIn("/" + p, ignored)
        r = subprocess.run(["git", "ls-files", "--", *generate.PATTERNS], cwd=ROOT, capture_output=True, text=True, check=True)
        self.assertEqual(r.stdout.split(), [], "generated files must not be committed: git rm --cached them (docs/generated-files.md)")


class TheBuild(unittest.TestCase):
    def run_steps(self, codes):
        codes = iter(codes)
        with mock.patch.object(generate.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, next(codes), "", "")):
            generate.build(log=lambda *_: None)

    def test_only_the_first_run_of_the_dictionary_may_fail(self):
        self.run_steps([0, 1, 0, 0, 0, 0, 0])
        for n in (0, 2, 3, 4, 5, 6):
            with self.assertRaises(SystemExit, msg=generate.STEPS[n]):
                self.run_steps([int(i == n) for i in range(7)])


if __name__ == "__main__":
    unittest.main()
