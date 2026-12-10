"""The reader of the Comptroller's municipal workbook (municipal_indicators.py)."""
import unittest

import municipal_indicators as M


class Parsing(unittest.TestCase):
    def test_a_fiscal_year_is_named_by_the_year_it_ends(self):
        self.assertEqual(M.fiscal_year("2005 -06"), 2006)
        self.assertEqual(M.fiscal_year("2011 -12r"), 2012)
        self.assertEqual(M.fiscal_year("2020-2021"), 2021)
        self.assertEqual(M.fiscal_year("Empleo Total 2019-20"), 2020)
        self.assertIsNone(M.fiscal_year("Municipio"))
        self.assertIsNone(M.fiscal_year("2010.0"))

    def test_only_figures_are_figures(self):
        self.assertEqual(M.number(1500000.0), 1500000)
        self.assertEqual(M.number(688474.13), 688474.13)
        for v in ("N/D", "n/d", "N/A", "", 15, " Pensionado"):     # 15 is how the reader gives an Excel error cell
            self.assertIsNone(M.number(v), v)

    def test_puerto_rico_is_given_only_when_every_municipio_reported(self):
        self.assertEqual(M.with_total({"a": 1, "b": 2}, ["a", "b"])["72"], 3)
        self.assertIsNone(M.with_total({"a": 1, "b": None}, ["a", "b"])["72"])


@unittest.skipUnless(M.CACHE.exists(), "cache/economy/ocpr_banco_central.xls is not here")
class Workbook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import housing_series as hs
        cls.names, cls.ids = hs.municipalities()
        cls.v = M.values(cls.names, cls.ids)

    def test_the_six_series_and_nothing_else(self):
        self.assertEqual(set(self.v), set(M.KEYS))
        self.assertEqual(len(M.KEYS), 6)
        self.assertNotIn("muni_payroll", self.v)

    def test_budgets_are_complete_and_results_can_be_negative(self):
        for y, byg in self.v["muni_budget_income"].items():
            self.assertTrue(all(byg[g] and byg[g] > 0 for g in self.ids), y)
        self.assertLess(self.v["muni_accumulated_result"][2020]["72127"], 0)

    def test_a_staff_count_of_zero_is_not_reported(self):
        for byg in self.v["muni_employees"].values():
            self.assertTrue(all(x is None or x > 0 for x in byg.values()))


if __name__ == "__main__":
    unittest.main()
