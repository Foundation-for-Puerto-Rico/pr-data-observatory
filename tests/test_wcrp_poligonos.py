"""The WCRP outlines (wcrp.py, wcrp_poligonos.geojson): one per community whose plan draws an area, each traceable to its plan page.

  python -m unittest tests.test_wcrp_poligonos
"""
import csv
import json
import sys
import unittest
from pathlib import Path

from shapely.geometry import shape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import wcrp as W  # noqa: E402

POINTS_ONLY = {"Josefa Domingo"}   # the plan draws a line along Camino Josefa Domingo, not an area


class Outlines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.feats = json.loads(W.POLYS.read_text(encoding="utf-8"))["features"]
        with W.CSV.open(encoding="utf-8", newline="") as fh:
            cls.rows = {r["comunidad"]: r for r in csv.DictReader(fh)}
        cls.built = json.loads((W.OUT / "wcrp_poligonos.geojson").read_text(encoding="utf-8"))["features"]

    def test_each_names_a_csv_row_once_with_source_method_and_area(self):
        names = [f["properties"]["comunidad"] for f in self.feats]
        self.assertEqual(len(names), len(set(names)))
        for f in self.feats:
            p = f["properties"]
            self.assertEqual(list(p), W.POLY_KEYS)
            self.assertIn(p["comunidad"], self.rows)
            self.assertEqual(p["municipio"], self.rows[p["comunidad"]]["municipio"])
            self.assertTrue(p["fuente"] and p["metodo"], p["comunidad"])
            self.assertTrue(p["error_estimado_m"] is None or 0 < p["error_estimado_m"] <= 50, p["comunidad"])
            g = shape(f["geometry"])
            self.assertTrue(g.is_valid, p["comunidad"])

    def test_every_approved_plan_has_an_outline_or_is_a_known_point(self):
        have = {f["properties"]["comunidad"] for f in self.feats}
        missing = {n for n, r in self.rows.items() if r["estado"] == "plan_aprobado"} - have
        self.assertEqual(missing, POINTS_ONLY)

    def test_built_layer_carries_the_plan_status(self):
        self.assertEqual(len(self.built), len(self.feats))
        for f in self.built:
            self.assertEqual(f["properties"]["estado"], self.rows[f["properties"]["comunidad"]]["estado"])


if __name__ == "__main__":
    unittest.main()
