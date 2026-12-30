"""Veterans Affairs spending by municipio (va_gdx.py; docs/census-doe-va-2026-12.md): the published file against figures read in VA's workbooks on 2026-12-30.

    python -m unittest tests.test_va_gdx
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import va_gdx  # noqa: E402

DATA = ROOT / "site" / "data"


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / va_gdx.OUT).read_text(encoding="utf-8"))
        cls.v = {v["key"]: v for v in cls.doc["vars"]}

    def at(self, key, geo, year):
        return self.v[key]["years"][str(year)][self.doc["geo"]["ids"].index(geo)]

    def test_figures_of_the_source_in_dollars(self):
        for key, geo, year, value in (("va_total", "72127", 2025, 281140753), ("va_cp", "72127", 2025, 108411277), ("va_medical", "72127", 2025, 139373755),
                                      ("va_education", "72127", 2025, 5187344), ("va_total", "72127", 2024, 269884914), ("va_total_to2023", "72127", 2023, 250391916),
                                      ("va_cp_to2023", "72127", 2023, 98883429), ("va_total_to2023", "72127", 2008, 168446545)):
            self.assertAlmostEqual(self.at(key, geo, year), value, delta=1, msg=(key, geo, year))
        for key, year, value in (("va_total", 2025, 1508331328 + 1183097953), ("va_total_to2023", 2023, 2242.7e6), ("va_total_to2023", 2008, 1003.2e6)):
            self.assertAlmostEqual(self.at(key, "72", year), value, delta=0.06e6, msg=(key, year))

    def test_the_two_definitions_are_two_series(self):
        for k in ("total", "cp", "medical", "education"):
            self.assertEqual(sorted(self.v[f"va_{k}_to2023"]["years"]), [str(y) for y in range(2008, 2024)])
            self.assertEqual(sorted(self.v[f"va_{k}"]["years"]), ["2024", "2025"])
            self.assertNotEqual(self.v[f"va_{k}"]["label"], self.v[f"va_{k}_to2023"]["label"])

    def test_puerto_rico_is_the_sum_and_the_parts_are_under_the_total(self):
        for v in self.v.values():
            for y, a in v["years"].items():
                self.assertEqual(len(a), 79)
                self.assertAlmostEqual(a[-1], sum(a[:-1]), delta=100, msg=(v["key"], y))
        for y in ("2024", "2025"):
            self.assertLess(sum(self.v[k]["years"][y][-1] for k in ("va_cp", "va_medical", "va_education")), self.v["va_total"]["years"][y][-1])

    def test_it_overlaps_usaspending_and_says_so(self):
        contract = next(d for d in json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))["datasets"] if d["file"] == va_gdx.OUT)
        self.assertEqual([r["status"] for r in contract["review"] if r["type"] == "compliance"], ["open"])
        entries = json.loads((ROOT / "dictionary_src" / "entries" / "va_gdx.json").read_text(encoding="utf-8"))
        for e in entries:
            self.assertTrue(any("Do not add it to the federal awards from USAspending" in c for c in e["caveats"]), e["id"])


if __name__ == "__main__":
    unittest.main()
