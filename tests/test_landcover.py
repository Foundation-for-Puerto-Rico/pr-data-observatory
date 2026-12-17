"""Land cover (landcover.py; docs/land-cover.md): the 36 points of a cell, the colors of the classes, and the published files.

    python -m unittest tests.test_landcover
"""
import itertools
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
DATA = ROOT / "site" / "data"

try:
    import numpy as np
except ImportError:   # the system Python of some machines
    np = None


@unittest.skipIf(np is None, "numpy is not installed")
class Method(unittest.TestCase):
    def test_a_cell_holds_the_centers_of_its_36_pixels(self):
        import landcover
        x, y = landcover.sub_points(np.array([1030.0]), np.array([2000.0]))   # a 60 m cell centered at (1030, 2000): edges 1000-1060, 1970-2030
        self.assertEqual(x.shape, (1, 36))
        self.assertEqual(sorted(set(x[0].tolist())), [1005.0, 1015.0, 1025.0, 1035.0, 1045.0, 1055.0])
        self.assertEqual(sorted(set(y[0].tolist())), [1975.0, 1985.0, 1995.0, 2005.0, 2015.0, 2025.0])
        self.assertEqual(len({(a, b) for a, b in zip(x[0], y[0])}), 36, "36 distinct points")
        cols = np.floor((x[0] - 1000.0) / 10.0)                              # on a 10 m grid whose edge is the cell's, each point is one pixel
        self.assertEqual(sorted(set(cols.tolist())), [0, 1, 2, 3, 4, 5])


@unittest.skipIf(np is None, "numpy is not installed")
class Change(unittest.TestCase):
    def test_only_a_class_held_through_both_periods_counts(self):
        import landcover_change as change
        years = change.FIRST + (2020, 2021) + change.LAST
        cells = {"steady": [0] * 8, "changed": [0, 0, 0, 1, 1, 3, 3, 3], "flips in the first": [0, 1, 0, 1, 1, 3, 3, 3], "flips in the last": [0, 0, 0, 0, 0, 3, 0, 3],
                 "one odd year between": [0, 0, 0, 3, 0, 0, 0, 0], "no data one year": [0, 0, -1, 1, 1, 3, 3, 3]}
        by_year = {y: np.array([c[i] for c in cells.values()], dtype=np.int8) for i, y in enumerate(years)}
        a, b, ch = change.compare(by_year)
        self.assertEqual([k for k, x in zip(cells, ch) if x], ["changed"])
        self.assertEqual((a[1], b[1]), (0, 3))
        self.assertEqual([a[2], b[3], a[5]], [-1, -1, -1])

    def test_a_cell_with_only_clouds_has_no_class(self):
        import landcover_change as change
        self.assertEqual(change.yearly_class(np.array([[0, 5, 9], [0, 0, 36]]), [0, 1]).tolist(), [1, -1])


class Colors(unittest.TestCase):
    def test_every_pair_of_classes_is_told_apart_under_each_vision(self):
        sys.path.insert(0, str(ROOT / "docs" / "analysis" / "palettes-2026-10"))
        import colour_vision as cv
        import landcover
        rows = landcover.LAND + [landcover.WATER_ROW]
        light = {r[0]: r[4] for r in rows}
        for colors in (light, {**light, **landcover.ON_DARK}):            # on a light base map, and the change layer's on a dark one
            for kind in ("normal", "protan", "deutan", "tritan"):
                for a, b in itertools.combinations(colors, 2):
                    self.assertGreater(cv.distance(colors[a], colors[b], kind), 5.0, (kind, a, b))


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads((DATA / "landcover_series.json").read_text(encoding="utf-8"))
        cls.b = json.loads((DATA / "landcover_barrio.json").read_text(encoding="utf-8"))
        cls.m = json.loads((DATA / "landcover_surface.json").read_text(encoding="utf-8"))

    def test_series_shape_and_land_shares_sum_to_100(self):
        n = len(self.s["geo"]["ids"])
        self.assertEqual(n, 79)
        self.assertEqual(self.s["geo"]["ids"][-1], "72")
        land = [v for v in self.s["vars"] if v["key"].startswith("lc_") and v["key"] != "lc_water_pct"]
        self.assertEqual(len(land), 6)
        for y in map(str, self.s["years"]):
            for i in range(n):
                vals = [v["years"][y][i] for v in land]
                if None in vals:
                    continue
                self.assertAlmostEqual(sum(vals), 100.0, delta=0.6, msg=(y, self.s["geo"]["names"][i]))

    def test_barrio_file_matches_the_series(self):
        self.assertEqual(len(self.b["geo"]["ids"]), 901)
        self.assertEqual([v["key"] for v in self.b["vars"]], [v["key"] for v in self.s["vars"]])
        for v in self.b["vars"]:
            self.assertEqual(sorted(v["years"]), ["2024"] if v["key"].startswith("lcc_") else sorted(map(str, self.s["years"])))
            self.assertTrue(all(len(col) == 901 for col in v["years"].values()))

    def test_the_change_shares_hold_together(self):
        v = {x["key"]: x["years"]["2024"] for x in self.s["vars"] if x["key"].startswith("lcc_")}
        self.assertEqual(len(v), 4)
        for i, name in enumerate(self.s["geo"]["names"]):
            self.assertLessEqual(v["lcc_to_built_pct"][i] + v["lcc_to_trees_pct"][i], v["lcc_changed_pct"][i] + 0.02, name)
            self.assertLessEqual(v["lcc_to_trees_pct"][i] + v["lcc_from_trees_pct"][i], v["lcc_changed_pct"][i] + 0.02, name)
        n = self.s["notes"]["change"]
        self.assertLess(n["alternating_years_ha"], 0.15 * n["changed_ha"])
        c = json.loads((DATA / "landcover_surface_change.json").read_text(encoding="utf-8"))
        self.assertEqual((c["bounds"], c["size"], c["changed_ha"]), (self.m["bounds"], self.m["size"], n["changed_ha"]))

    def test_the_image_and_its_classes(self):
        png = (DATA / self.m["image"]).read_bytes()
        self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
        w, s, e, n = self.m["bounds"]
        self.assertTrue(-67.4 < w < -67.0 and -65.4 < e < -65.1 and 17.8 < s < 18.0 and 18.4 < n < 18.6, self.m["bounds"])
        self.assertLessEqual(self.m["size"][0], 4096)
        self.assertEqual([c["index"] for c in self.m["classes"]], list(range(1, 8)))
        self.assertEqual(self.m["year"], self.s["years"][-1])


if __name__ == "__main__":
    unittest.main()
