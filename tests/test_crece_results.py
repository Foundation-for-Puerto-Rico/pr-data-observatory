"""The reader of the CRECE results (crece_results.py)."""
import unittest

import crece_results as C


def rows(levels, year=2025, subject="ESPA"):
    return [{"AcademicYear": year, "Indicator": "StudentCount", "Subject": subject, "ProficiencyLevel": k, "All": v} for k, v in levels.items()]


class Island(unittest.TestCase):
    def test_the_share_is_the_two_top_levels_over_all_four(self):
        r = rows({"Beginner": 22893.0, "Apprentice": 39134.0, "Proficient": 41563.0, "Distinguished": 22078.0})
        self.assertEqual(C.island(r, 2025, "ESPA"), (50.6, 125668))

    def test_a_year_of_the_earlier_test_is_refused(self):
        r = rows({"PreBasic": 1.0, "Basic": 1.0, "Proficient": 1.0, "Advanced": 1.0}, year=2024)
        with self.assertRaises(SystemExit):
            C.island(r, 2024, "ESPA")

    def test_rates_are_not_counted_as_students(self):
        r = rows({"Beginner": 10.0, "Apprentice": 10.0, "Proficient": 10.0, "Distinguished": 10.0})
        r.append({"AcademicYear": 2025, "Indicator": "ProficiencyLevelRate", "Subject": "ESPA", "ProficiencyLevel": "Proficient", "All": 0.25})
        self.assertEqual(C.island(r, 2025, "ESPA"), (50.0, 40))


@unittest.skipUnless((C.CACHE / "municipios_2025_ESPA.json").exists(), "cache/economy/crece is not here")
class Cache(unittest.TestCase):
    def test_four_subjects_78_municipios_and_the_island(self):
        import housing_series as hs
        names, ids = hs.municipalities()
        v, tested = C.values(names, ids)
        self.assertEqual(set(v), set(C.SUBJECTS.values()))
        for k, byy in v.items():
            self.assertEqual(list(byy), [2025])
            self.assertEqual(len(byy[2025]), 79, k)
            self.assertTrue(all(0 <= x <= 100 for x in byy[2025].values()), k)
        self.assertEqual(v["crece_spanish_pct"][2025]["72"], 50.6)


if __name__ == "__main__":
    unittest.main()
