"""Tests for deaths_cause.py (deaths by cause by municipio, 2017-2021, counted from the death records; decision 114, step 3; docs/deaths-by-cause.md)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import deaths_cause as M  # noqa: E402

NAMES = ["Adjuntas", "Añasco", "Puerto Rico"]
IDS = ["72001", "72011", "72"]


def old(year, place, age, unit, code):   # a row of the 2017-2019 file
    return {"DeathDate_Year": str(year), "ResidencePlace": place, "Age": str(age), "AgeUnit": unit, "AcmeUnderlyingCauseCode": code}


def new(year, st, muni, age, unit, code):   # a row of the 2020-2022 file
    return {"DeathDate_Year": str(year), "ResidencePlace_st": st, "ResidencePlace_muni": muni, "Age": str(age), "AgeUnit": unit, "AcmeUnderlyingCauseCode": code}


class Parts(unittest.TestCase):
    def test_the_standard_population_is_nchs_and_has_a_weight_for_each_age_group(self):
        self.assertEqual(len(M.STANDARD), len(M.AGES))
        self.assertEqual(sum(M.STANDARD), 1000001)   # the rounded five-year figures; the 11-group standard adds up to 1,000,000
        # NCHS's 11 groups, rebuilt from the five-year figures (15-24 is 138,646 in the 11-group table: one more here, by rounding)
        s = M.STANDARD
        self.assertEqual([s[0], s[1] + s[2], s[3] + s[4], s[5] + s[6], s[7] + s[8], s[9] + s[10], s[11] + s[12], s[13] + s[14], s[15] + s[16], s[17]],
                         [69135, 145565, 138647, 135573, 162613, 134834, 87247, 66037, 44842, 15508])

    def test_age_groups(self):
        self.assertEqual([M.age_group(a, "Years") for a in (0, 4, 5, 34, 84, 85, 110)], [0, 0, 1, 6, 16, 17, 17])
        self.assertEqual(M.age_group("76", "1-135 AÑOS"), 15)
        self.assertEqual(M.age_group("76", "1-135 A�OS"), 15)                       # the Ñ lost in a wrong decoding
        self.assertEqual([M.age_group("3", u) for u in ("Days", "1-29 DIAS", "Months", "1-11 MESES", "Hours", "1-59 MINUTOS", "Weeks")], [0] * 7)
        self.assertEqual([M.age_group("50", u) for u in ("", "DESCONOCIDO", "Unknown")], [None] * 3)
        self.assertEqual([M.age_group(a, "Years") for a in ("", "x", "-1", "999")], [None] * 4)

    def test_causes_by_the_first_three_characters_of_the_code(self):
        self.assertEqual(M.cause_keys("I219 "), ["all", "heart"])
        self.assertEqual(M.cause_keys("I10"), ["all"])                                   # essential hypertension is not in NCHS's heart disease group
        self.assertEqual(M.cause_keys("I110"), ["all", "heart"])
        self.assertEqual(M.cause_keys("I64  "), ["all", "stroke"])
        self.assertEqual(M.cause_keys("E149"), ["all", "diabetes"])
        self.assertEqual(M.cause_keys("G309"), ["all", "alzheimer"])
        self.assertEqual(M.cause_keys("C349"), ["all", "cancer"])
        self.assertEqual(M.cause_keys("D469"), ["all"])                                  # D codes are not malignant neoplasms
        self.assertEqual(M.cause_keys("J449"), ["all", "lung"])
        self.assertEqual(M.cause_keys("J189"), ["all"])
        self.assertEqual(M.cause_keys("N189"), ["all", "kidney"])
        self.assertEqual(M.cause_keys("N390"), ["all"])
        self.assertEqual(M.cause_keys("U071"), ["all"])

    def test_residence_in_both_files(self):
        self.assertEqual(M.residence(old(2017, "PUERTO RICO, AÑASCO", 1, "", "")), (True, "anasco"))
        self.assertEqual(M.residence(old(2017, "FLORIDA, ORLANDO", 1, "", "")), (False, "orlando"))
        self.assertEqual(M.residence(new(2020, "Puerto Rico", "Añasco", 1, "", "")), (True, "anasco"))
        self.assertEqual(M.residence(new(2020, "Florida", "Orange", 1, "", "")), (False, "orange"))

    def test_withhold(self):
        self.assertEqual(M.withhold([12, 9, 30, 51]), [None, None, 30, 51])              # one alone under 10: the smallest of the rest goes with it
        self.assertEqual(M.withhold([12, 9, 3, 24]), [12, None, None, 24])               # two under 10: nothing else is withheld
        self.assertEqual(M.withhold([12, 10, 30, 52]), [12, 10, 30, 52])
        self.assertEqual(M.withhold([12, 11, 30, 5])[:3], [12, 11, 30])                  # the last number is the island's and is not a municipio

    def test_the_adjusted_rate(self):
        pop = [1000] * 18
        self.assertAlmostEqual(M.adjusted([1] * 18, pop), 100.0)                         # the same rate at every age is that rate
        self.assertAlmostEqual(M.adjusted([0] * 17 + [10], pop), 1000 * M.STANDARD[17] / sum(M.STANDARD), places=6)
        self.assertAlmostEqual(M.adjusted([5] * 18, pop, first=7), 500.0)
        self.assertIsNone(M.adjusted([0] * 17 + [1], [1000] * 17 + [0]))                  # deaths with no population: no rate
        young, old_ = [100000] * 9 + [1000] * 9, [1000] * 9 + [100000] * 9                # two places, the same risk at each age, different ages
        d = lambda p: [round(x * r) for x, r in zip(p, [0.001] * 9 + [0.1] * 9)]         # noqa: E731
        self.assertAlmostEqual(M.adjusted(d(young), young), M.adjusted(d(old_), old_), places=6)


class Count(unittest.TestCase):
    def test_counts_by_place_cause_and_age(self):
        rows = [old(2017, "PUERTO RICO, ADJUNTAS", 80, "1-135 AÑOS", "I219 "), old(2018, "PUERTO RICO, AÑASCO", 60, "1-135 AÑOS", "E149 "),
                old(2016, "PUERTO RICO, ADJUNTAS", 80, "1-135 AÑOS", "I219 "),            # before the window
                new(2022, "Puerto Rico", "Adjuntas", 80, "Years", "I219 "),               # 2022 is not used
                new(2020, "Florida", "Orange", 70, "Years", "C349 "),                     # lived elsewhere
                new(2021, "Puerto Rico", "", 70, "Years", "C349 "),                       # no municipio: the island only
                new(2020, "Puerto Rico", "Añasco", 2, "Days", "P072 "), new(2021, "Puerto Rico", "Adjuntas", "", "", "R99  ")]
        C, T = M.count_deaths(rows, NAMES)
        self.assertEqual((T["rows"], T["in_years"], T["not_resident"], T["municipio_unknown"], T["age_unknown"], T["ill_defined"]), (8, 6, 1, 1, 1, 1))
        self.assertEqual([sum(C["all"][i]) for i in range(3)], [2, 2, 5])
        self.assertEqual((C["heart"][0][16], sum(C["heart"][2])), (1, 1))
        self.assertEqual((C["diabetes"][1][12], C["cancer"][2][14], sum(C["cancer"][0])), (1, 1, 0))
        self.assertEqual((C["all"][1][0], C["all"][0][18]), (1, 1))                       # the infant in the first group; the death with no age apart
        self.assertEqual(T["by_year"], {"2017": 1, "2018": 1, "2019": 0, "2020": 1, "2021": 2})

    def test_population_adds_the_years_and_stops_on_a_file_that_changed(self):
        def rows(code, v):
            return [{"YEAR": code, "MUNICIPIO": m, **{f"AGE{a}_TOT": str(v) for a in M.AGES}} for m in ("1", "11")]
        files = {"cc-est2020int-agesex-72.csv": rows("9", 10) + rows("10", 20) + rows("11", 30) + rows("12", 999), "cc-est2025-agesex-72.csv": rows("1", 999) + rows("2", 40) + rows("3", 50)}
        saved, M.POP_CHECK = M.POP_CHECK, {}
        try:
            P = M.population(files, IDS)
            self.assertEqual((P[0], P[2]), ([150] * 18, [300] * 18))
            M.POP_CHECK = {2017: 1}
            with self.assertRaises(SystemExit):
                M.population(files, IDS)
        finally:
            M.POP_CHECK = saved


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not M.OUT.exists():
            raise unittest.SkipTest("deaths_cause_series.json not built")
        cls.d = json.loads(M.OUT.read_text(encoding="utf-8"))
        cls.V = {v["key"]: v["years"][cls.d["notes"]["label"]] for v in cls.d["vars"]}

    def test_shape(self):
        d = self.d
        self.assertEqual(len(d["geo"]["ids"]), 79)
        self.assertEqual([v["key"] for v in d["vars"]], [f"deaths_{c}{s}" for c in M.CAUSES for s in ("", "_rate")])
        self.assertEqual((d["years"], d["notes"]["label"], d["notes"]["years"]), ([2021], "2021", [2017, 2018, 2019, 2020, 2021]))
        for a in self.V.values():
            self.assertEqual(len(a), 79)
            self.assertIsNotNone(a[-1])

    def test_no_count_under_ten_and_no_rate_from_fewer_than_twenty_deaths(self):
        for c in M.CAUSES:
            n, r = self.V[f"deaths_{c}"], self.V[f"deaths_{c}_rate"]
            for x, y in zip(n, r):
                self.assertTrue(x is None or x >= M.FLOOR, (c, x))
                if y is not None:
                    self.assertTrue(x is not None and x >= M.RATE_FLOOR, (c, x, y))

    def test_a_single_small_count_cannot_be_worked_out_from_the_island_total(self):
        for c in M.CAUSES:
            withheld = sum(x is None for x in self.V[f"deaths_{c}"][:78])
            self.assertNotEqual(withheld, 1, c)

    def test_the_municipios_add_up_to_the_island_when_none_is_withheld(self):
        for c in M.CAUSES:
            n = self.V[f"deaths_{c}"]
            if all(x is not None for x in n[:78]):
                self.assertTrue(0 <= n[-1] - sum(n[:78]) <= self.d["notes"]["municipio_unknown"], c)

    def test_each_cause_is_below_all_causes_and_the_island_notes_agree(self):
        for c, v in self.d["notes"]["island"].items():
            self.assertEqual(v["deaths"], self.V[f"deaths_{c}"][-1])
            self.assertEqual(v["rate"], self.V[f"deaths_{c}_rate"][-1])
            if c != "all":
                self.assertLess(v["deaths"], self.d["notes"]["island"]["all"]["deaths"])
        self.assertEqual(self.d["notes"]["deaths_counted"], self.d["notes"]["island"]["all"]["deaths"])
        self.assertEqual(sum(self.d["notes"]["by_year"].values()), self.d["notes"]["deaths_counted"])

    def test_the_check_against_cdc(self):
        c = self.d["notes"]["check"]
        if c is None:
            self.skipTest("heart_stroke_series.json was not there when the file was built")
        self.assertLess(abs(c["island_difference_pct"]), 5)
        self.assertGreater(c["correlation"], 0.5)
        self.assertEqual(c["municipios"], 78)

    def test_the_figures_the_docs_and_the_page_quote(self):
        n = self.d["notes"]
        self.assertEqual((n["deaths_counted"], n["island"]["diabetes"]["deaths"], n["island"]["diabetes"]["share_pct"]), (154103, 15786, 10.2))
        self.assertEqual((n["island"]["all"]["rate"], n["island"]["heart"]["rate"]), (627.3, 105.2))
        self.assertEqual((n["check"]["island_here"], n["check"]["island_cdc"]), (203.2, 205.2))
        page = (M.ROOT / "site" / "health-conditions.html").read_text(encoding="utf-8")
        self.assertIn(f"is {n['check']['island_here']} per 100,000, against {n['check']['island_cdc']} in CDC's data", page)

    def test_nothing_about_a_person_is_published(self):
        text = M.OUT.read_text(encoding="utf-8")
        for word in ("BirthDate", "Occupation", "MaritalStatus", "DeathTime", "Veteran", "Education"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
