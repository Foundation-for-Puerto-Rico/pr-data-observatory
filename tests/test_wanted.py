"""The wanted-data list (site/data/wanted.json) agrees with what the observatory publishes.

The list is edited by hand. In December 2026 its agriculture row still said the census was published "for the island and six regions only" while
agriculture_series.json held 25 figures for the 78 municipios, and seven more rows named as not built data that were on the site. These tests tie
the list to the two registers a build cannot skip, the contract (dictionary_src/datasets.json) and the sources (dictionary_src/sources.json):

  - a row that is live names the published files it stands for, and they exist;
  - a row that is not live or building names no published file;
  - every registered source that published data use is either in a row's 'sources' or in 'outside', so whoever adds a dataset has to look for its
    row; and the rows that claim such a source are not all "candidate", "checked" or "blocked";
  - 'gap' (what a live row still lacks) is only on a row that publishes something, and a blocked row gives its reason.

  python -m unittest tests.test_wanted
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"
SRC = ROOT / "dictionary_src"
PUBLISHED = {"live", "building"}   # the statuses that may name published files; "building" publishes in steps


class Wanted(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = json.loads((DATA / "wanted.json").read_text(encoding="utf-8"))
        cls.items = cls.w["items"]
        cls.contract = {d["file"]: d for d in json.loads((SRC / "datasets.json").read_text(encoding="utf-8"))["datasets"]}
        cls.sources = json.loads((SRC / "sources.json").read_text(encoding="utf-8"))
        cls.used = {s for d in cls.contract.values() for s in d.get("sources", []) if cls.sources.get(s, {}).get("kind") == "data"}

    def test_ids_are_unique_and_statuses_are_known(self):
        ids = [i["id"] for i in self.items]
        self.assertEqual(len(ids), len(set(ids)))
        for i in self.items:
            self.assertIn(i["status"], self.w["statuses"], i["id"])

    def test_a_live_row_names_its_published_files(self):
        for i in self.items:
            if i["status"] == "live":
                self.assertTrue(i.get("files"), f"{i['id']} is live: name the published files it stands for in 'files'")
            for f in i.get("files", []):
                self.assertIn(i["status"], PUBLISHED, f"{i['id']} names {f} but its status is {i['status']}: a row with published data is live (with 'gap' for what is still missing)")
                self.assertIn(f, self.contract, f"{i['id']}: {f} is not in dictionary_src/datasets.json")
                self.assertTrue((DATA / f).exists(), f"{i['id']}: site/data/{f} does not exist")

    def test_a_building_row_with_no_files_is_not_published(self):
        for i in self.items:
            if i["status"] == "building" and i.get("sources"):
                self.assertTrue(i.get("files"), f"{i['id']} names registered sources, so it publishes something: name the files")

    def test_every_source_that_published_data_use_is_accounted_for(self):
        claimed = {}
        for i in self.items:
            for s in i.get("sources", []):
                self.assertIn(s, self.sources, f"{i['id']}: {s} is not in dictionary_src/sources.json")
                claimed.setdefault(s, []).append(i)
        outside = self.w["outside"]
        self.assertEqual(outside, sorted(set(outside)), "'outside' is sorted and has no repeats")
        for s in outside:
            self.assertIn(s, self.sources, f"outside: {s} is not in dictionary_src/sources.json")
            self.assertNotIn(s, claimed, f"{s} is in a row's 'sources' and in 'outside': keep one")
        missing = sorted(self.used - set(claimed) - set(outside))
        self.assertEqual(missing, [], "published data use these sources, and the wanted-data list does not account for them. Find the row each one answers, add the id to its 'sources' and "
                                      "make the row live (with 'files', and 'gap' if part is missing); if no row is about it, add the id to 'outside'")
        for s, rows in claimed.items():
            if s in self.used:
                self.assertTrue(any(r["status"] in PUBLISHED for r in rows), f"published data use {s}, but every row that names it ({', '.join(r['id'] for r in rows)}) says it is not built")

    def test_a_gap_belongs_to_a_row_that_publishes(self):
        for i in self.items:
            if "gap" in i:
                self.assertIn(i["status"], PUBLISHED, f"{i['id']}: 'gap' says what a published row still lacks; a row that publishes nothing says it in 'check'")
                self.assertTrue(i.get("files"), i["id"])
                self.assertGreater(len(i["gap"].strip()), 10, i["id"])

    def test_a_blocked_row_gives_its_reason(self):
        for i in self.items:
            if i["status"] == "blocked":
                self.assertGreater(len(i.get("check", "").strip()), 20, f"{i['id']} is blocked: say why in 'check'")
                self.assertTrue(i.get("checked_on"), f"{i['id']} is blocked: give the date of the check")

    def test_the_agriculture_row_matches_the_published_file(self):
        """The row that started this test: it says municipio, and what it says is still missing is not in the file."""
        row = next(i for i in self.items if i["id"] == "agcensus")
        self.assertEqual(row["status"], "live")
        self.assertIn("agriculture_series.json", row["files"])
        self.assertTrue(row["geography"].startswith("Municipio"))
        d = json.loads((DATA / "agriculture_series.json").read_text(encoding="utf-8"))
        self.assertEqual(len(d["geo"]["ids"]), 79, "78 municipios and Puerto Rico")
        self.assertGreaterEqual(len(d["vars"]), 25)

    def test_the_catalog_counts_a_row_that_is_live_in_part(self):
        """catalog.py counts a live row with a gap as 'partial', so a field's page still lists what is missing."""
        rows = json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))["domains"]
        got = sum(r.get("wanted", {}).get("partial", 0) for r in rows if "." not in r["id"])
        want = sum(1 for i in self.items if i["status"] == "live" and i.get("gap"))
        self.assertEqual(got, want)


if __name__ == "__main__":
    unittest.main()
