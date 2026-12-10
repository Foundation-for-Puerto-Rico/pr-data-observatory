"""The 2022 Economic Census reader (econ_census.py), when its file is in the cache."""
import unittest

import econ_census as E
import housing_series as hs


@unittest.skipUnless(E.ZIP.exists(), "cache/econcensus/IA2200BASIC01.zip is not here")
class Table(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names, cls.ids = hs.municipalities()
        cls.v = E.values(cls.names, cls.ids)

    def test_every_municipio_and_puerto_rico_have_the_four_figures(self):
        self.assertEqual(set(self.v), set(E.FIELDS))
        for k, by in self.v.items():
            self.assertEqual(len(by[E.YEAR]), 79, k)
            self.assertTrue(all(isinstance(x, int) and x > 0 for x in by[E.YEAR].values()), k)

    def test_dollars_are_published_in_dollars_not_thousands(self):
        self.assertEqual(self.v["ecn_receipts"][E.YEAR]["72127"], 51200500000)
        self.assertEqual(self.v["ecn_establishments"][E.YEAR]["72"], 48253)

    def test_the_municipios_add_up_to_puerto_rico_within_rounding(self):
        for k, by in self.v.items():
            y = by[E.YEAR]
            self.assertLess(abs(sum(y[g] for g in self.ids) - y["72"]) / y["72"], 0.0001, k)

    def test_noise_flags_are_the_bureaus_three(self):
        for k, by in E.noise(self.ids).items():
            self.assertLessEqual(set(by.values()), {"G", "H", "J"}, k)


if __name__ == "__main__":
    unittest.main()
