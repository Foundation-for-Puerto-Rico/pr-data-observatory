"""County Business Patterns by municipio (cbp.py; docs/census-doe-va-2026-12.md): the reading of the file on invented rows, and the published file against figures read in
the Census Bureau's files on 2026-12-30.

    python -m unittest tests.test_cbp
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import cbp  # noqa: E402


class Reading(unittest.TestCase):
    def test_only_the_all_industry_rows_of_puerto_rico(self):
        rows = [{"FIPSTATE": "72", "FIPSCTY": "001", "NAICS": "------", "EST": "10", "N<5": "7"}, {"FIPSTATE": "72", "FIPSCTY": "001", "NAICS": "44----", "EST": "4", "N<5": "3"},
                {"FIPSTATE": "78", "FIPSCTY": "010", "NAICS": "------", "EST": "99", "N<5": "9"}, {"FIPSTATE": "72", "FIPSCTY": "999", "NAICS": "------", "EST": "2", "N<5": "2"}]
        self.assertEqual(cbp.read(rows), {"001": (10, 7), "999": (2, 2)})

    def test_the_column_name_before_2017(self):
        self.assertEqual(cbp.read([{"fipstate": "72", "fipscty": "003", "naics": "------", "est": "5", "n1_4": "1"}]), {"003": (5, 1)})


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((ROOT / "site" / "data" / cbp.OUT).read_text(encoding="utf-8"))
        cls.v = {v["key"]: v["years"] for v in cls.doc["vars"]}

    def at(self, key, geo, year):
        return self.v[key][str(year)][self.doc["geo"]["ids"].index(geo)]

    def test_figures_of_the_source(self):
        for key, geo, year, value in (("cbp_estab", "72127", 2023, 12333), ("cbp_estab_lt5", "72127", 2023, 6932), ("cbp_estab", "72127", 2008, 11618),
                                      ("cbp_estab_lt5", "72127", 2008, 6115), ("cbp_estab", "72", 2023, 50332), ("cbp_estab_lt5", "72", 2023, 27828),
                                      ("cbp_estab", "72", 2008, 46348), ("cbp_estab_lt5_pct", "72", 2023, 55.3)):
            self.assertEqual(self.at(key, geo, year), value, (key, geo, year))

    def test_code_999_counts_in_puerto_rico_only(self):
        self.assertEqual(self.doc["geo"]["ids"][-1], "72")
        self.assertNotIn("72999", self.doc["geo"]["ids"])
        for year, apart in ((2008, 19), (2023, 102)):
            a = self.v["cbp_estab"][str(year)]
            self.assertEqual(a[-1] - sum(a[:-1]), apart, year)

    def test_every_year_and_place_has_a_value_and_the_small_ones_are_part_of_all(self):
        self.assertEqual(self.doc["years"], list(range(2008, 2024)))
        for y in map(str, self.doc["years"]):
            for a, b, c in zip(self.v["cbp_estab"][y], self.v["cbp_estab_lt5"][y], self.v["cbp_estab_lt5_pct"][y]):
                self.assertTrue(0 < b <= a)
                self.assertAlmostEqual(c, 100 * b / a, delta=0.0501)

    def test_no_employees_or_payroll(self):
        self.assertEqual(sorted(self.v), ["cbp_estab", "cbp_estab_lt5", "cbp_estab_lt5_pct"], "the Bureau adds noise to employees and payroll: they are not published")


if __name__ == "__main__":
    unittest.main()
