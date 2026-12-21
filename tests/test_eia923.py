"""Tests for eia923.py (roadmap DX-4, wanted row eia-923; docs/energy.md): the published eia923_pr.json adds up, its plants leave EIA's adjustment
row out, the Power plants file carries the last whole year, and the build works on made-up rows of the Puerto Rico sheet."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import eia923 as E  # noqa: E402
import power_plants as PP  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


class Published(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((DATA / "eia923_pr.json").read_text(encoding="utf-8"))

    def test_shapes_and_sums(self):
        d = self.d
        self.assertEqual(d["fuels"], E.FUELS)
        self.assertEqual(d["months"][0], "2017-01")
        for f in d["fuels"]:
            self.assertEqual(len(d["gen_gwh"][f]), len(d["months"]))
            self.assertEqual(len(d["annual_gwh"][f]), len(d["years"]))
        for i, y in enumerate(d["years"]):
            months = [k for k, m in enumerate(d["months"]) if m.startswith(str(y))]
            self.assertEqual(len(months), 12, y)
            for f in d["fuels"]:
                self.assertAlmostEqual(d["annual_gwh"][f][i], sum(d["gen_gwh"][f][k] for k in months), delta=0.2)
            total = sum(d["annual_gwh"][f][i] for f in d["fuels"])
            self.assertGreater(total, E.FLOOR_GWH)
            self.assertAlmostEqual(d["renewable_pct"][i], 100 * sum(d["annual_gwh"][f][i] for f in E.RENEWABLE) / total, delta=0.06)
        self.assertNotIn(E.ADJUSTMENT, d["plants"])
        self.assertEqual(d["notes"]["plants"], len(d["plants"]))

    def test_power_plants_carry_the_last_whole_year(self):
        pp = json.loads((DATA / "power_plants.geojson").read_text(encoding="utf-8"))
        y = self.d["years"][-1]
        n = 0
        for f in pp["features"]:
            p = f["properties"]
            if "gen" not in p:
                continue
            n += 1
            self.assertEqual(p["status"], "op")
            self.assertEqual(p["gen_y"], y)
            self.assertAlmostEqual(p["gen"], self.d["plants"][p["eia"]]["gwh"][str(y)], delta=0.06)
            if "cf" in p:
                self.assertLess(p["cf"], 100)
        self.assertGreater(n, 30)


class Build(unittest.TestCase):
    def test_fuel_groups_months_and_adjustment_row(self):
        twelve = [1000.0] * 12
        y1 = {"year": 2024, "months": 12, "rows": [
            {"id": "61147", "name": "Costa Sur Plant", "fuel": "NG", "mwh": [900000.0] * 12},
            {"id": "61147", "name": "Costa Sur Plant", "fuel": "RFO", "mwh": twelve},
            {"id": "61014", "name": "Wind", "fuel": "WND", "mwh": [50000.0] * 12},
            {"id": "99999", "name": "State-Fuel Level Increment", "fuel": "XYZ", "mwh": twelve}]}
        y2 = {"year": 2025, "months": 2, "rows": [{"id": "61147", "name": "Costa Sur Plant", "fuel": "NG", "mwh": [800000.0, 800000.0]}]}
        d = E.assemble([y1, y2])
        self.assertEqual(d["months"][-1], "2025-02")
        self.assertEqual(d["years"], [2024])
        self.assertEqual(d["annual_gwh"]["gas"], [10800.0])
        self.assertEqual(d["annual_gwh"]["other"], [12.0])   # the adjustment row's unknown fuel
        self.assertEqual(d["renewable_pct"], [round(100 * 600 / (10800 + 12 + 600 + 12), 1)])
        self.assertEqual(set(d["plants"]), {"61147", "61014"})
        self.assertEqual(d["plants"]["61147"]["fuel"], "gas")
        self.assertEqual(d["plants"]["61147"]["gwh"], {"2024": 10812.0})

    def test_a_short_year_stops(self):
        y = {"year": 2024, "months": 12, "rows": [{"id": "1", "name": "x", "fuel": "NG", "mwh": [1.0] * 12}]}
        with self.assertRaises(SystemExit):
            E.assemble([y])

    def test_with_generation_only_for_operating_plants_it_lists(self):
        g = {"years": [2025], "plants": {"1": {"name": "a", "fuel": "gas", "gwh": {"2025": 876.0}}, "2": {"name": "b", "fuel": "solar", "gwh": {"2025": 5.0}}}}
        feats = [{"properties": {"eia": "1", "status": "op", "mw": 100.0}}, {"properties": {"eia": "2", "status": "planned", "mw": 0}},
                 {"properties": {"status": "built", "mw": 90.0}}]
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t) / "eia923_pr.json"
            tmp.write_text(json.dumps(g), encoding="utf-8")
            with mock.patch.object(PP, "GEN", tmp):
                PP.with_generation(feats)
        self.assertEqual(feats[0]["properties"], {"eia": "1", "status": "op", "mw": 100.0, "gen": 876.0, "gen_y": 2025, "cf": 100.0})
        self.assertNotIn("gen", feats[1]["properties"])
        self.assertNotIn("gen", feats[2]["properties"])


if __name__ == "__main__":
    unittest.main()
