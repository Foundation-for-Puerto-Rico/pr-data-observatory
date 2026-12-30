"""Building permits by municipio (building_permits.py; docs/census-doe-va-2026-12.md): the reading of the file on invented lines, and the published file against figures read
in the Census Bureau's files on 2026-12-30.

    python -m unittest tests.test_building_permits
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import building_permits as bp  # noqa: E402


def line(county, figures, reported=None, state="72"):
    return ",".join(map(str, ["2025", state, county, " ", " ", "Place", *figures, *(reported or figures)]))


FIG = [1, 1, 100, 1, 2, 200, 1, 3, 300, 1, 50, 400]   # buildings, units and value of the four sizes


class Reading(unittest.TestCase):
    def test_units_and_value_of_the_four_sizes_are_added(self):
        self.assertEqual(bp.read("\n".join(["Survey,FIPS", line("001", FIG), line("010", FIG, state="78")]), 2025), {"72001": (56, 1000)})

    def test_an_estimate_of_the_bureau_stops_the_build(self):
        with self.assertRaises(SystemExit):
            bp.read(line("001", FIG, [0] * 12), 2025)


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((ROOT / "site" / "data" / bp.OUT).read_text(encoding="utf-8"))
        cls.v = {v["key"]: v for v in cls.doc["vars"]}

    def at(self, key, geo, year):
        return self.v[key]["years"][str(year)][self.doc["geo"]["ids"].index(geo)]

    def test_figures_of_the_source(self):
        for key, geo, year, value in (("permit_units", "72127", 2025, 92), ("permit_value", "72127", 2025, 45831372), ("permit_units", "72061", 2024, 431),
                                      ("permit_units", "72", 2022, 3999), ("permit_units", "72", 2023, 3316), ("permit_units", "72", 2024, 3642),
                                      ("permit_units", "72", 2025, 3407), ("permit_value", "72", 2025, 532947994)):
            self.assertEqual(self.at(key, geo, year), value, (key, geo, year))

    def test_the_zeros_are_listed_and_the_words_say_reported(self):
        names = dict(zip(self.doc["geo"]["ids"], self.doc["geo"]["names"]))
        zeros = {y: [names[g] for g, x in zip(self.doc["geo"]["ids"], a) if x == 0] for y, a in self.v["permit_units"]["years"].items()}
        self.assertEqual(zeros, {"2022": ["Cataño"], "2023": [], "2024": ["Cataño", "Maricao"], "2025": ["Maricao"]})
        for v in self.v.values():
            self.assertIn("reported to the survey", v["label"])
            self.assertIn("A zero means that no permits were reported", v["definition"])


if __name__ == "__main__":
    unittest.main()
