"""Tests for opioid_prescribing.py (opioid prescribing in Medicare Part D by municipio, CMS; decision 125, step 3; docs/opioid-prescribing.md). No network."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import opioid_prescribing as M  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data" / "opioid_prescribing_series.json"


def row(year, lvl, code, rate, la, claims, total=30_000_000, breakout="Overall"):
    return {"Year": str(year), "Prscrbr_Geo_Lvl": lvl, "Prscrbr_Geo_Cd": code, "Prscrbr_Geo_Desc": "National" if lvl == "National" else "Puerto Rico:X",
            "Breakout_Type": "Totals", "Breakout": breakout, "Tot_Prscrbrs": "100", "Tot_Opioid_Prscrbrs": "50", "Tot_Opioid_Clms": claims, "Tot_Clms": str(total),
            "Opioid_Prscrbng_Rate": rate, "LA_Tot_Opioid_Clms": "", "LA_Opioid_Prscrbng_Rate": la}


class Compute(unittest.TestCase):
    def fake(self, extra=()):
        rs = [row(2023, "National", "", "3.67", "8.88", "1"), row(2024, "National", "", "3.52", "8.44", "1"),
              row(2023, "State", "72", "0.67", "1.8", "200789"), row(2024, "State", "72", "0.59", "1.54", "183307"),
              row(2024, "County", "72001", "0.62", "", "678", 109926),          # long-acting left out by CMS
              row(2024, "County", "72093", "", "", "", 4000),                    # opioid claims of 1 to 10: left out
              row(2024, "County", "72001", "5.0", "9.0", "50", 1000, breakout="Urban"),   # a breakout row: not used
              row(2024, "County", "72999", "1.0", "", "20", 2000)] + list(extra)    # a code that is no municipio
        with mock.patch.object(M, "rows", return_value=rs):
            return M.compute(order_file=None)

    def test_left_out_stays_empty_never_zero(self):
        d = self.fake()
        V = {v["key"]: v["years"] for v in d["vars"]}
        i = d["geo"]["ids"].index("72001")
        j = d["geo"]["ids"].index("72093")
        self.assertEqual((V["opioid_rx_rate"]["2024"][i], V["opioid_rx_long_acting_pct"]["2024"][i], V["opioid_rx_claims"]["2024"][i]), (0.62, None, 678))
        self.assertEqual((V["opioid_rx_rate"]["2024"][j], V["opioid_rx_claims"]["2024"][j]), (None, None))
        self.assertEqual(V["opioid_rx_rate"]["2023"][i], None, "no county row that year")

    def test_island_is_cms_state_row_and_breakouts_are_left_out(self):
        d = self.fake()
        self.assertEqual(d["geo"]["ids"][-1], "72")
        V = {v["key"]: v["years"] for v in d["vars"]}
        self.assertEqual((V["opioid_rx_rate"]["2024"][-1], V["opioid_rx_claims"]["2024"][-1]), (0.59, 183307))
        self.assertEqual(d["notes"]["island"]["2024"]["municipios_with_rate"], 1)
        self.assertEqual(d["notes"]["national"]["2024"], {"rate": 3.52, "long_acting_pct": 8.44})
        self.assertEqual(d["notes"]["county_codes_not_a_municipio"], ["72999"])

    def test_a_year_without_a_state_or_national_row_stops_the_build(self):
        with self.assertRaises(SystemExit):
            self.fake([row(2022, "County", "72001", "0.7", "", "700", 100000)])
        bad = [row(2024, "State", "72", "0.59", "1.54", "183307"), row(2024, "County", "72001", "0.62", "", "678", 109926)]
        with mock.patch.object(M, "rows", return_value=bad), self.assertRaises(SystemExit):
            M.compute(order_file=None)


@unittest.skipUnless(OUT.exists(), "opioid_prescribing_series.json is not built")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(OUT.read_text(encoding="utf-8"))

    def test_shape(self):
        d = self.d
        self.assertEqual(len(d["geo"]["ids"]), 79)
        self.assertEqual(d["geo"]["ids"][-1], "72")
        self.assertEqual([v["key"] for v in d["vars"]], ["opioid_rx_rate", "opioid_rx_long_acting_pct", "opioid_rx_claims"])
        self.assertEqual(d["years"][0], 2013)
        for v in d["vars"]:
            self.assertEqual(sorted(v["years"]), [str(y) for y in d["years"]])
            for y, a in v["years"].items():
                self.assertEqual(len(a), 79)
                self.assertIsNotNone(a[-1], f"{v['key']} {y}: Puerto Rico always has a value")
                for x in a:
                    self.assertTrue(x is None or x >= 0)
        self.assertEqual(set(d["sources"]), {"cms_opioid_prescribing"})

    def test_counts_are_claims_never_under_cms_floor(self):
        for x in next(v for v in self.d["vars"] if v["key"] == "opioid_rx_claims")["years"].values():
            for c in x[:-1]:
                self.assertTrue(c is None or c == 0 or c >= 11, c)

    def test_rates_are_shares(self):
        for v in self.d["vars"]:
            if v["unit"] == "%":
                for a in v["years"].values():
                    for x in a:
                        self.assertTrue(x is None or 0 <= x <= 100)

    def test_island_and_nation(self):
        n = self.d["notes"]
        for y in map(str, self.d["years"]):
            self.assertLess(n["island"][y]["rate"], n["national"][y]["rate"], y)
            self.assertGreater(n["island"][y]["claims"], M.FLOOR)


if __name__ == "__main__":
    unittest.main()
