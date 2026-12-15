"""The subjects that more than one source reports, as dictionary entries (comparability.py; data standards, rule 12; decision 135, step 8)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import comparability  # noqa: E402


class Comparability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = json.loads(comparability.REG.read_text(encoding="utf-8"))
        cls.sources = json.loads((ROOT / "dictionary_src" / "sources.json").read_text(encoding="utf-8"))

    def test_the_written_files_are_current(self):
        self.assertEqual(comparability.main(["--check"]), 0, "run python comparability.py")

    def test_the_register_has_no_problem(self):
        self.assertEqual(comparability.problems(self.reg, self.sources), [])
        names = {s["id"] for s in self.reg["subjects"]}
        for subject in ("residents", "housing_units_and_vacancy", "jobs_and_work", "income", "public_money"):   # the subjects the plan names
            self.assertIn(subject, names)

    def test_a_problem_is_found(self):
        reg = {"subjects": [{"id": "x", "name": {"en": "X", "es": "X"}, "sources": ["acs5"], "know": "No full stop"},
                            {"id": "x", "name": {"en": "X", "es": "X"}, "sources": ["acs5", "nope", "leaflet"], "know": "Two."}]}
        bad = comparability.problems(reg, self.sources)
        self.assertEqual(len(bad), 5, bad)   # one source, no sentence, named twice, unknown source, not a data source

    def test_one_entry_for_each_subject_with_its_spanish(self):
        en = comparability.entries(self.reg, self.sources)
        self.assertEqual(len(en), len(self.reg["subjects"]))
        self.assertTrue(all(e["kind"] == "method" and e["group"] == comparability.GROUP and e["id"].startswith(comparability.PREFIX) for e in en))
        es = comparability.spanish(self.reg, en)
        self.assertEqual(set(es), {e["id"] for e in en})
        for e in en:   # the method says, source by source, which one to rely on for what: the lineage of each
            for sid in e["sources"]:
                self.assertIn(self.sources[sid]["lineage"]["en"], e["method"])

    def test_the_summaries_keep_their_place_beside_the_lists_of_classes(self):
        cur = {"a": 1, "classes.q": 2, "compare.old": 3}
        out = list(comparability.plain_file(self.reg, cur))
        self.assertEqual(out[0], "a")
        self.assertNotIn("compare.old", out)
        self.assertLess(max(i for i, k in enumerate(out) if k.startswith("compare.")), out.index("classes.q"))

    def test_the_guide_table_is_the_register(self):
        table = comparability.table(self.reg)
        self.assertIn(table, comparability.GUIDE.read_text(encoding="utf-8"))
        self.assertNotIn("`docs/", table, "the table says what to know, in the words a visitor reads")


if __name__ == "__main__":
    unittest.main()
