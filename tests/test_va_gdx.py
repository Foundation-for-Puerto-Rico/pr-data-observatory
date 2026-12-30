"""Veterans Affairs spending by municipio (va_gdx.py; docs/va-spending.md): the reading of the workbooks on invented rows, and the published file against figures read in VA's workbooks on 2026-12-30.

    python -m unittest tests.test_va_gdx
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import va_gdx  # noqa: E402

DATA = ROOT / "site" / "data"
FIGURES = ("total", "cp", "medical", "education")
# Puerto Rico's total, compensation and pensions, medical care and education in dollars (the sum of the 78 municipios), and the digest of the 78 (digest), worked out from
# VA's workbooks apart from va_gdx.py on 2026-12-30
SOURCE = {2008: (1_003_152_487, 491_507_718, 434_420_095, 19_329_597, "6c343796fb89"),
          2009: (1_087_720_716, 539_522_829, 454_404_228, 27_360_196, "b8e9b4b79f69"),
          2010: (1_107_361_209, 543_030_760, 487_234_421, 30_360_284, "6474c081c65b"),
          2011: (1_219_497_742, 616_396_082, 500_045_207, 37_262_885, "962b4d4d155d"),
          2012: (1_243_966_231, 604_033_941, 508_136_991, 43_296_080, "c3ad17a142ba"),
          2013: (1_387_776_913, 697_878_794, 613_193_435, 46_540_729, "c6e7ba9a64ea"),
          2014: (1_563_236_606, 816_543_784, 638_810_370, 65_063_603, "cac77653825a"),
          2015: (1_602_762_377, 784_776_541, 704_301_288, 64_137_321, "21f14e6f72b8"),
          2016: (1_650_530_943, 852_319_963, 681_013_933, 63_107_785, "b372c867b5e2"),
          2017: (1_613_330_083, 839_986_267, 663_311_451, 58_359_098, "ec81a4211528"),
          2018: (1_557_601_113, 775_862_541, 690_711_515, 45_052_675, "c5ac079b51b0"),
          2019: (1_737_934_388, 883_551_204, 744_044_498, 58_914_456, "f1d2bba402d0"),
          2020: (1_815_905_269, 913_633_710, 790_619_656, 53_986_935, "56839c7a2b4a"),
          2021: (1_816_484_216, 963_757_342, 766_448_664, 46_445_457, "7c4bc5fca82e"),
          2022: (2_160_007_335, 1_131_842_269, 930_337_215, 45_888_422, "44c27d3a0f61"),
          2023: (2_242_711_379, 1_197_690_796, 933_957_519, 53_094_941, "fc0bd1c0e191"),
          2024: (2_387_557_820, 1_151_324_865, 1_024_526_263, 61_125_743, "0feb7e0dcbcf"),
          2025: (2_691_429_282, 1_397_552_017, 1_059_432_498, 73_579_062, "9820f404d926")}


def digest(doc, year):
    """The first 12 characters of the SHA-1 of "geoid:total:cp:medical:education" of the 78 municipios, in the order of their codes, with a semicolon after each."""
    v = {x["key"]: x["years"] for x in doc["vars"]}
    end = "_to2023" if year < 2024 else ""
    rows = sorted(":".join(map(str, (g, *(v[f"va_{k}{end}"][str(year)][i] for k in FIGURES)))) for i, g in enumerate(doc["geo"]["ids"]) if g != "72")
    return hashlib.sha1("".join(r + ";" for r in rows).encode()).hexdigest()[:12]


class Reading(unittest.TestCase):
    """old_year, new_year and pick on invented rows."""
    OLD_HEADS = ["", "County/ Congressional District", "Veteran Population*", "Total Expenditure", "Compensation &  Pension", "Construction", "Education & Vocational Rehabilitation",
                 "Loan Guaranty#", "General Operating Expenses", "Insurance", "Medical Care", "Unique Patients**"]
    DIRECT_24 = ["State", "County", "Total Direct Expenditure", "Compensation & Pension", "Loan Guaranty", "Insurance*", "Dependency & Indemnity Compensation"]
    INDIRECT_24 = ["State", "County", "Total Indirect Expenditure", "Memorial Benefits", "Education & Vocational Rehabilitation/ Employment", "Medical Care"]
    DIRECT_25 = ["State", "County", "Total Direct Expenditure", "Compensation & Pension", "Insurance"]
    INDIRECT_25 = ["State", "County", "Total Indirect Expenditure", "Education", "Loan Guaranty", "Medical Community Care", "Medical VA Care", "Veteran Readiness & Employment"]

    def test_pick_adds_the_columns_and_stops_without_one(self):
        heads = ["county", "medical community care", "medical va care"]
        self.assertEqual(va_gdx.pick(heads, ["x", 2.5, 4], ["medical community", "medical va"]), 6.5)
        self.assertEqual(va_gdx.pick(heads, ["x", None], ["medical community", "medical va"]), 0)   # an empty cell and a short row
        with self.assertRaises(SystemExit):
            va_gdx.pick(heads, ["x", 1, 2], ["education"])

    def test_the_old_sheet_is_in_thousands(self):
        ponce = ["", "PONCE", 900, 21.5, 10, 1, 2, 0, 3, 0.5, 5, 70]
        got = va_gdx.old_year([["PUERTO RICO"], self.OLD_HEADS, ponce, ["", "PUERTO RICO (Totals)", 1, 99, 99, 0, 0, 0, 0, 0, 0, 1]])
        self.assertEqual(got, {"72113": {"total": 21500, "cp": 10000, "medical": 5000, "education": 2000}})
        with self.assertRaises(SystemExit):   # the categories do not add up to the total
            va_gdx.old_year([self.OLD_HEADS, [*ponce[:3], 31.5, *ponce[4:]]])

    def test_the_new_sheets_are_in_dollars_and_insurance_is_out_of_the_2024_total(self):
        direct = [["a title"], self.DIRECT_24, ["Puerto Rico", "Ponce", 130, 100, -10, 7, 40], ["Texas", "Travis", 1, 1, 0, 0, 0]]
        indirect = [self.INDIRECT_24, ["Puerto Rico", "Ponce", 60, 5, 15, 40]]
        self.assertEqual(va_gdx.new_year(2024, direct, indirect), {"72113": {"total": 190, "cp": 100, "medical": 40, "education": 15}})
        direct[2][2] = 137   # insurance inside the total: not what the 2024 workbook does
        with self.assertRaises(SystemExit):
            va_gdx.new_year(2024, direct, indirect)

    def test_the_columns_of_2025(self):
        direct = [self.DIRECT_25, ["Puerto Rico", "Ponce", 107, 100, 7]]
        indirect = [self.INDIRECT_25, ["Puerto Rico", "Ponce", 66, 15, -4, 20, 30, 5]]
        self.assertEqual(va_gdx.new_year(2025, direct, indirect), {"72113": {"total": 173, "cp": 100, "medical": 50, "education": 20}})
        direct[1][2] = 100   # in 2025 insurance has no exception
        with self.assertRaises(SystemExit):
            va_gdx.new_year(2025, direct, indirect)
        with self.assertRaises(SystemExit):
            va_gdx.new_year(2025, [self.DIRECT_25, ["Puerto Rico", "Ponce", 107, 100, 7]], [self.INDIRECT_24, ["Puerto Rico", "Ponce", 60, 5, 15, 40]])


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

    def test_every_year_and_figure_against_the_workbooks(self):
        self.assertEqual(list(SOURCE), self.doc["years"])
        for year, (*want, mark) in SOURCE.items():
            end = "_to2023" if year < 2024 else ""
            self.assertEqual([self.at(f"va_{k}{end}", "72", year) for k in FIGURES], want, year)
            self.assertEqual(digest(self.doc, year), mark, f"{year}: the value of a municipio is not the one in the workbook")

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
            self.assertNotIn("money committed", " ".join(e["caveats"]), e["id"])


if __name__ == "__main__":
    unittest.main()
