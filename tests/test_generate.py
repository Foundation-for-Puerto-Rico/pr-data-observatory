"""generate.py: the list of generated files, the order they are built in and the comparison of the rehearsal (docs/generated-files.md)."""
import subprocess
import sys
import tempfile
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
            self.assertNotIn(f"site/data/{f}", have, "a file with content of its own must never be deleted by the rehearsal")
        self.assertNotIn(generate.LEDGER, have, "the ledger's dates cannot be rebuilt")

    def test_no_dataset_of_the_catalog_is_in_it(self):
        data = {f"site/data/{f}" for f, d in ledger.load()["files"].items() if d.get("kind") == "data"}
        self.assertEqual(data & set(generate.files()), set())


class TheComparison(unittest.TestCase):
    def test_build_days_and_compressed_sizes_do_not_count(self):
        self.assertEqual(generate.compare("a.json", b'{"built":"2026-12-28","w":{"raw":5,"gz":3}}', b'{"built":"2026-12-29","w":{"raw":5,"gz":4}}'), [])

    def test_a_changed_missing_or_added_value_counts(self):
        for new in (b'{"a":[1,3]}', b'{"a":[1]}', b'{}', b'{"a":[1,2],"b":0}', b'{"a":[1,"2"]}'):
            self.assertEqual(len(generate.compare("a.json", b'{"a":[1,2]}', new)), 1, new)

    def test_a_script_is_compared_byte_by_byte(self):
        self.assertEqual(generate.compare("es.a.js", b"x", b"x"), [])
        self.assertTrue(generate.compare("es.a.js", b"x", b"y"))


class TheRehearsal(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        for d in ("site/data", "site/i18n", "dictionary_src"):
            (self.root / d).mkdir(parents=True)
        self.old = {"site/data/catalog.json": b'{"n":1}', "site/i18n/es.a.js": b"a", generate.LEDGER: b"{}"}
        for f, raw in self.old.items():
            (self.root / f).write_bytes(raw)

    def run_with(self, made):
        def build(root, log):
            self.assertEqual(generate.files(root), [], "the stored copies are gone before the build, so nothing is read from them")
            for f, raw in made.items():
                (root / f).write_bytes(raw)
        out = []
        with mock.patch.object(generate, "build", build):
            rc = generate.rehearse(self.root, out.append)
        self.assertEqual({f: (self.root / f).read_bytes() for f in self.old}, self.old, "the stored copies and the ledger come back")
        self.assertEqual(set(generate.files(self.root)), set(self.old) - {generate.LEDGER}, "nothing is left behind")
        return rc, " ".join(out)

    def test_same_files_pass(self):
        self.assertEqual(self.run_with({**self.old, generate.LEDGER: b'{"changed":1}'})[0], 0)

    def test_a_difference_a_missing_and_an_extra_file_fail(self):
        rc, out = self.run_with({"site/data/catalog.json": b'{"n":2}', "site/data/catalog_new.json": b"{}"})
        self.assertEqual(rc, 1)
        for part in ("catalog.json /n", "es.a.js: stored, but", "catalog_new.json: the rebuild writes it"):
            self.assertIn(part, out)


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


class ThePublishWorkflow(unittest.TestCase):
    def test_the_rehearsal_runs_beside_publishing(self):
        t = (ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
        job = t[t.index("\n  rehearsal:"):]
        self.assertIn("python generate.py --rehearse", job)
        self.assertNotIn("secrets.", job)
        self.assertNotIn("needs:", t, "publishing does not wait for the rehearsal")


if __name__ == "__main__":
    unittest.main()
