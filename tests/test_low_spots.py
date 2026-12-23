"""Low spots where rain can pool (lowspots.py; docs/low-spots.md): the published file keeps its rules, and the check that stops a bad build works.

    python -m unittest tests.test_low_spots
"""
import copy
import json
import unittest
from pathlib import Path

import lowspots

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


class LowSpots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((DATA / "low_spots.geojson").read_text(encoding="utf-8"))
        cls.p = [f["properties"] for f in cls.d["features"]]

    def test_the_published_file_keeps_its_rules(self):
        self.assertEqual(lowspots.problems(self.d), [])
        self.assertEqual((self.d["min_depth_m"], self.d["min_area_m2"]), (lowspots.MIN_DEPTH, lowspots.MIN_AREA))

    def test_large_first_so_a_click_finds_the_small_one(self):
        a = [p["a"] for p in self.p]
        self.assertEqual(a, sorted(a, reverse=True))

    def test_a_sinkhole_has_no_runoff_figure(self):
        self.assertGreater(sum("k" in p for p in self.p), 1000)
        self.assertFalse([p for p in self.p if "k" in p and "mm" in p])

    def test_sinkholes_are_only_in_the_northwest_karst(self):
        for f in self.d["features"]:
            if "k" in f["properties"]:
                g = f["geometry"]
                x, y = (g["coordinates"][0] if g["type"] == "Polygon" else g["coordinates"][0][0])[0]
                self.assertTrue(-67.3 < x < -65.8 and 18.1 < y < 18.55, (x, y))

    def test_shapes_are_on_the_island(self):
        for f in self.d["features"]:
            g = f["geometry"]
            for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
                for x, y in poly[0]:
                    self.assertTrue(-67.35 < x < -65.2 and 17.85 < y < 18.55, (x, y))

    def test_a_bad_file_is_stopped(self):
        for change in (lambda d: d["usgs_check"].update(found_pct=50), lambda d: d["features"].clear(), lambda d: d["features"][0]["properties"].update(d=0.1),
                       lambda d: d["features"][0]["properties"].update(k=1, mm=5)):
            bad = copy.deepcopy(self.d)
            change(bad)
            self.assertTrue(lowspots.problems(bad))


if __name__ == "__main__":
    unittest.main()
