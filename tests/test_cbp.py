"""County Business Patterns by municipio (cbp.py; docs/census-doe-2026-12.md): the reading of the file on invented rows, and the published file against figures read in
the Census Bureau's files on 2026-12-30.

    python -m unittest tests.test_cbp
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import cbp  # noqa: E402


# Puerto Rico's establishments and those with fewer than 5 employees, and the digest of the 78 municipios (digest), worked out from the Bureau's files with awk, apart from cbp.py, on 2026-12-30
SOURCE = {2003: (45_890, 26_793, "403c4a343c86"), 2004: (46_595, 26_877, "d7b8d905bdac"), 2005: (46_853, 26_589, "acb4de6a87dc"),
          2006: (46_300, 25_642, "3586798aeba6"), 2007: (47_340, 25_876, "c1ad41a6484a"), 2008: (46_348, 25_084, "81ec9c94b0e8"),
          2009: (45_549, 25_165, "d91ff53210a8"), 2010: (44_693, 24_906, "366ad7099b5c"), 2011: (44_056, 24_534, "7127915357d0"),
          2012: (44_767, 24_883, "4ed2b37d1660"), 2013: (44_585, 24_714, "1d61132fb3b2"), 2014: (44_169, 24_381, "3d46bbd12e2a"),
          2015: (43_620, 24_145, "d99dcd56e6b5"), 2016: (43_325, 23_989, "9b258d0fa97c"), 2017: (43_688, 23_857, "e30a4169d81a"),
          2018: (43_329, 24_559, "9812eef09602"), 2019: (44_748, 24_821, "d12cdcbf80f3"), 2020: (45_451, 25_546, "021ccd156b06"),
          2021: (47_081, 27_026, "5bd0f8f3bfc8"), 2022: (49_356, 27_370, "b62a18c048dd"), 2023: (50_332, 27_828, "70331f1d1d01")}


def digest(doc, year, *keys):
    """The first 12 characters of the SHA-1 of "geoid:value:value" of the 78 municipios, one after the other in the order of their codes, with a semicolon after each."""
    v = {x["key"]: x["years"][str(year)] for x in doc["vars"]}
    rows = sorted(":".join(map(str, (g, *(v[k][i] for k in keys)))) for i, g in enumerate(doc["geo"]["ids"]) if g != "72")
    return hashlib.sha1("".join(r + ";" for r in rows).encode()).hexdigest()[:12]


class Reading(unittest.TestCase):
    def test_only_the_all_industry_rows_of_puerto_rico(self):
        rows = [{"FIPSTATE": "72", "FIPSCTY": "001", "NAICS": "------", "EST": "10", "N<5": "7"}, {"FIPSTATE": "72", "FIPSCTY": "001", "NAICS": "44----", "EST": "4", "N<5": "3"},
                {"FIPSTATE": "78", "FIPSCTY": "010", "NAICS": "------", "EST": "99", "N<5": "9"}, {"FIPSTATE": "72", "FIPSCTY": "999", "NAICS": "------", "EST": "2", "N<5": "2"}]
        self.assertEqual(cbp.read(rows), {"001": (10, 7), "999": (2, 2)})

    def test_the_column_name_before_2017(self):
        self.assertEqual(cbp.read([{"fipstate": "72", "fipscty": "003", "naics": "------", "est": "5", "n1_4": "1"}]), {"003": (5, 1)})
        self.assertEqual(cbp.read([{"FIPSTATE": "72", "FIPSCTY": "003", "NAICS": "------", "EST": "5", "N1_4": "1"}]), {"003": (5, 1)}, "the file of 2006 has its heads in capitals")

    def test_the_name_of_the_file_changed_in_2008(self):
        self.assertEqual([cbp.name(y) for y in (2003, 2007, 2008, 2023)], ["cbp03prc.zip", "cbp07prc.zip", "cbp08pr_ia_co.zip", "cbp23pr_ia_co.zip"])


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

    def test_every_year_is_the_source_s(self):
        self.assertEqual([str(y) for y in SOURCE], [str(y) for y in self.doc["years"]])
        for year, (a, b, mark) in SOURCE.items():
            self.assertEqual((self.at("cbp_estab", "72", year), self.at("cbp_estab_lt5", "72", year)), (a, b), year)
            self.assertEqual(digest(self.doc, year, "cbp_estab", "cbp_estab_lt5"), mark, f"{year}: the value of a municipio is not the one in the source file")

    def test_code_999_counts_in_puerto_rico_only(self):
        self.assertEqual(self.doc["geo"]["ids"][-1], "72")
        self.assertNotIn("72999", self.doc["geo"]["ids"])
        for year, apart in ((2003, 8), (2008, 19), (2023, 102)):
            a = self.v["cbp_estab"][str(year)]
            self.assertEqual(a[-1] - sum(a[:-1]), apart, year)

    def test_every_year_and_place_has_a_value_and_the_small_ones_are_part_of_all(self):
        self.assertEqual(self.doc["years"], list(range(2003, 2024)))
        for y in map(str, self.doc["years"]):
            for a, b, c in zip(self.v["cbp_estab"][y], self.v["cbp_estab_lt5"][y], self.v["cbp_estab_lt5_pct"][y]):
                self.assertTrue(0 < b <= a)
                self.assertEqual(c, round(100 * b / a, 1))

    def test_no_employees_or_payroll(self):
        self.assertEqual(sorted(self.v), ["cbp_estab", "cbp_estab_lt5", "cbp_estab_lt5_pct"], "the Bureau adds noise to employees and payroll: they are not published")


if __name__ == "__main__":
    unittest.main()
