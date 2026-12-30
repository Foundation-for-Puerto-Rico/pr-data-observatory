"""Building permits by municipio (building_permits.py; docs/census-doe-2026-12.md): the reading of the file on invented lines, and the published file against figures read
in the Census Bureau's files on 2026-12-30.

    python -m unittest tests.test_building_permits
"""
import hashlib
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


# Puerto Rico's homes and their value, and the digest of the 78 municipios (digest), worked out from the Bureau's files with awk, apart from building_permits.py, on 2026-12-30
SOURCE = {2022: (3_999, 559_089_380, "ab0c2861803a"), 2023: (3_316, 589_436_567, "a9c0e1ccab8b"),
          2024: (3_642, 519_143_301, "ede6936b1dd8"), 2025: (3_407, 532_947_994, "607dd9b627f7")}


def digest(doc, year, *keys):
    """The first 12 characters of the SHA-1 of "geoid:value:value" of the 78 municipios, one after the other in the order of their codes, with a semicolon after each."""
    v = {x["key"]: x["years"][str(year)] for x in doc["vars"]}
    rows = sorted(":".join(map(str, (g, *(v[k][i] for k in keys)))) for i, g in enumerate(doc["geo"]["ids"]) if g != "72")
    return hashlib.sha1("".join(r + ";" for r in rows).encode()).hexdigest()[:12]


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

    def test_every_year_is_the_source_s(self):
        self.assertEqual([str(y) for y in SOURCE], [str(y) for y in self.doc["years"]])
        for year, (a, b, mark) in SOURCE.items():
            self.assertEqual((self.at("permit_units", "72", year), self.at("permit_value", "72", year)), (a, b), year)
            self.assertEqual(digest(self.doc, year, "permit_units", "permit_value"), mark, f"{year}: the value of a municipio is not the one in the source file")

    def test_the_zeros_are_listed_and_the_words_say_reported(self):
        names = dict(zip(self.doc["geo"]["ids"], self.doc["geo"]["names"]))
        zeros = {y: [names[g] for g, x in zip(self.doc["geo"]["ids"], a) if x == 0] for y, a in self.v["permit_units"]["years"].items()}
        self.assertEqual(zeros, {"2022": ["Cataño"], "2023": [], "2024": ["Cataño", "Maricao"], "2025": ["Maricao"]})
        for v in self.v.values():
            self.assertIn("reported to the survey", v["label"])
            self.assertIn("A zero means that no permits were reported", v["definition"])


if __name__ == "__main__":
    unittest.main()
