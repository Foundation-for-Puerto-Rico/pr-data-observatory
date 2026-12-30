"""Energy burden by municipio (energy_burden.py; docs/census-doe-2026-12.md): DOE's formula on invented rows, and the published file against figures worked out from DOE's
file on 2026-12-30.

    python -m unittest tests.test_energy_burden
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import energy_burden as eb  # noqa: E402


def row(fip, income, homes_income, power, homes_power, gas, homes_gas):
    return {"FIP": fip, "HINCP*UNITS": income, "HINCP UNITS": homes_income, "ELEP*UNITS": power, "ELEP UNITS": homes_power, "GASP*UNITS": gas, "GASP UNITS": homes_gas,
            "FULP*UNITS": "0", "FULP UNITS": homes_gas}


class Formula(unittest.TestCase):
    def test_each_average_uses_the_homes_with_a_value(self):
        t = eb.totals([row("72001", "200000", "10", "9000", "9", "1000", "10")])
        self.assertEqual(eb.figures(t["72001"]), (5.5, 1100, 20000), "1,000 of electricity over 9 homes and 100 of gas over 10, over 20,000 of income")

    def test_puerto_rico_adds_up_the_sums_not_the_shares(self):
        t = eb.totals([row("72001", "100000", "10", "10000", "10", "0", "10"), row("72003", "900000", "30", "30000", "30", "0", "30")])
        self.assertEqual(eb.figures(t["72"])[0], 4.0)

    def test_no_share_where_income_is_near_zero(self):
        t = eb.totals([row("72001", "9000", "10", "10000", "10", "0", "10")])
        self.assertIsNone(eb.figures(t["72001"])[0])


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((ROOT / "site" / "data" / eb.OUT).read_text(encoding="utf-8"))
        cls.v = {v["key"]: v for v in cls.doc["vars"]}

    def test_figures_of_the_source(self):
        ids = self.doc["geo"]["ids"]
        for key, geo, value in (("energy_burden_pct", "72", 4.37), ("energy_burden_pct", "72127", 3.61), ("energy_burden_pct", "72147", 6.88), ("energy_burden_pct", "72061", 3.21),
                                ("energy_cost_home", "72", 1639), ("energy_cost_home", "72127", 1712)):
            self.assertEqual(self.v[key]["years"]["2022"][ids.index(geo)], value, (key, geo))

    def test_the_78_municipios_are_the_source_s(self):
        """The digest was worked out from DOE's file with awk, apart from energy_burden.py, on 2026-12-30."""
        burden, cost = (self.v[k]["years"]["2022"] for k in ("energy_burden_pct", "energy_cost_home"))
        rows = sorted(f"{g}:{a:.2f}:{b};" for g, a, b in zip(self.doc["geo"]["ids"], burden, cost) if g != "72")
        self.assertEqual(hashlib.sha1("".join(rows).encode()).hexdigest()[:12], "91ab7bf2e27e")

    def test_the_names_say_estimate(self):
        for v in self.v.values():
            self.assertIn("(estimate)", v["label"])
            self.assertEqual(len(v["years"]["2022"]), 79)


if __name__ == "__main__":
    unittest.main()
