"""The lists of classes as dictionary entries (classifications.py; data standards, rule 9; decision 135, step 7)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import classifications  # noqa: E402


class Classifications(unittest.TestCase):
    def test_the_entries_are_current(self):
        self.assertEqual(classifications.main(["--check"]), 0, "run python classifications.py")

    def test_one_entry_per_list_with_its_spanish(self):
        reg = json.loads(classifications.REG.read_text(encoding="utf-8"))
        en = classifications.entries(reg)
        self.assertEqual([e["id"] for e in en], [f"classes.{c['id']}" for c in reg["lists"]])
        self.assertTrue(all(e["kind"] == "category" and e["group"] == classifications.GROUP for e in en))
        es = classifications.spanish(reg, en)
        held = {f"classes.{c['id']}" for c in reg["lists"] if classifications.held(c)}
        self.assertEqual(set(es), {e["id"] for e in en} - held, "every name is in Spanish, except the held ones (federal grant work)")
        self.assertEqual(held, {"classes.wcrp_rvi_areas", "classes.wcrp_social_assets"})
        self.assertTrue(all(es[e["id"]]["name"] != e["name"] for e in en if e["id"] in es), "every name is in Spanish")

    def test_a_list_says_its_revision_or_why_it_has_none(self):
        reg = json.loads(classifications.REG.read_text(encoding="utf-8"))
        by = {e["id"]: e for e in classifications.entries(reg)}
        naics = by["classes.naics_qcew"]["definition"]
        self.assertIn("NAICS 2022", naics)
        self.assertIn(classifications.NO_REVISION, by["classes.fema_flood_zones"]["definition"])
        self.assertIn(classifications.OWN, by["classes.visitor_segments"]["definition"])

    def test_the_dictionary_has_every_list(self):
        d = json.loads((ROOT / "site" / "data" / "dictionary.json").read_text(encoding="utf-8"))
        ids = {e["id"] for e in d["entries"]}
        reg = json.loads(classifications.REG.read_text(encoding="utf-8"))
        self.assertTrue(all(f"classes.{c['id']}" in ids for c in reg["lists"]), "run python dictionary.py")


if __name__ == "__main__":
    unittest.main()
