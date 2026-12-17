"""The subjects that two or more sources measure (data standards, rule 12; decision 135, step 8): comparisons.py and its register."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import comparisons  # noqa: E402


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


class Comparisons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = load("dictionary_src/comparisons.json")
        cls.dict = {e["id"]: e for e in load("site/data/dictionary.json")["entries"]}

    def test_the_written_files_are_current(self):
        self.assertEqual(comparisons.main(["--check"]), 0, "run python comparisons.py")

    def test_the_guide_s_table_is_the_register(self):
        md = (ROOT / "docs" / "data-standards.md").read_text(encoding="utf-8")
        table = md.split("**Subjects that more than one source reports.**")[1].split("\n\n")[1]
        rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in table.split("\n")[2:] if line.startswith("|")]
        self.assertEqual([(r[0], re.findall(r"`([a-z0-9_]+)`", r[1]), r[2]) for r in rows],
                         [(s["name"]["en"], s["sources"], s["differs"]["en"]) for s in self.reg["subjects"]])

    def test_the_subjects_the_plan_names_are_there(self):
        ids = {s["id"] for s in self.reg["subjects"]}
        self.assertLessEqual({"residents", "jobs", "housing_units", "income", "public_money"}, ids)

    def test_each_subject_has_its_entry_and_its_figures_link_back(self):
        for s in self.reg["subjects"]:
            e = self.dict[f"compare.{s['id']}"]
            self.assertEqual(e["how_to_read"], s["differs"]["en"])
            self.assertEqual(e["see_also"], s["entries"])
            for i in s["entries"]:
                self.assertIn(e["id"], self.dict[i]["see_also"], f"{i} links back to {e['id']}")

    def test_spanish_except_the_held_subjects(self):
        held = {s["id"] for s in self.reg["subjects"] if comparisons.held(s)}
        self.assertEqual(held, {"subsidized_housing", "public_money"}, "the subject that names HUD, and public money, keep their Spanish for Finance and Compliance")
        for s in self.reg["subjects"]:
            e = self.dict[f"compare.{s['id']}"]
            if s["id"] in held:
                self.assertNotIn("how_to_read_es", e)
            else:
                self.assertEqual(e.get("how_to_read_es"), s["differs"]["es"])
                self.assertTrue(e.get("name_es", "").startswith(s["name"]["es"]))

    def test_the_data_page_index_leaves_the_subjects_out(self):
        idx = load("site/data/catalog_index.json")["index"]
        ids = {r[idx["fields"].index("id")] for r in idx["rows"]}
        self.assertFalse({i for i in ids if i.startswith("compare.")})


if __name__ == "__main__":
    unittest.main()
