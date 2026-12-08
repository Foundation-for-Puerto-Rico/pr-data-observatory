"""Tests for shakemap.py (decision 121, part 2; docs/shakemap.md): the bands on a made-up grid, and the published file."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import shakemap as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


class Bands(unittest.TestCase):
    """A made-up earthquake: intensity 7.8 at the center of a 2 x 2 degree grid, falling by 1 every 0.25 degrees; circular contours at 4.5, 5.5, 6.5 and 7.5."""
    @classmethod
    def setUpClass(cls):
        y = np.linspace(17, 19, 81)
        x = np.linspace(-67, -65, 81)
        X, Y = np.meshgrid(x, y)
        g = 7.8 - np.hypot(X + 66, Y - 18) / 0.25
        lv = {L: LineString(Point(-66, 18).buffer((7.8 - L) * 0.25, 128).exterior.coords) for L in (4.5, 5.5, 6.5, 7.5)}
        cls.b = M.bands(y, x, g, lv)

    def test_one_band_for_each_intensity_from_iv(self):
        self.assertEqual(sorted(self.b), [4, 5, 6, 7, 8])

    def test_each_band_holds_its_intensity(self):
        for c, r in ((8, 0.02), (7, 0.2), (6, 0.45), (5, 0.7), (4, 0.95)):
            self.assertTrue(self.b[c].contains(Point(-66 + r, 18)), (c, r))

    def test_the_bands_do_not_overlap(self):
        cs = sorted(self.b)
        for i, a in enumerate(cs):
            for c in cs[i + 1:]:
                self.assertLess(self.b[a].intersection(self.b[c]).area, 1e-6, (a, c))


@unittest.skipUnless((DATA / "shakemap.geojson").exists(), "shakemap.geojson not built")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = json.loads((DATA / "shakemap.geojson").read_text(encoding="utf-8"))

    def test_the_file(self):
        ev = self.D["events"]
        self.assertEqual(self.D["notes"]["events"], len(ev))
        self.assertGreaterEqual(len(ev), 21)
        self.assertEqual([e["t"] for e in ev], sorted((e["t"] for e in ev), reverse=True), "newest first")
        self.assertIn(self.D["notes"]["default"], {e["id"] for e in ev})
        ids = {e["id"] for e in ev}
        self.assertEqual({f["properties"]["e"] for f in self.D["features"]}, ids, "every earthquake has bands, and every band an earthquake")
        self.assertTrue(all(4 <= f["properties"]["c"] <= 9 for f in self.D["features"]))
        self.assertTrue(all(e["m"] >= 5 for e in ev))
        for e in ev:
            self.assertEqual(e["mx"], max(f["properties"]["c"] for f in self.D["features"] if f["properties"]["e"] == e["id"]), e["id"])
        self.assertEqual({e["id"] for e in ev if e["a"]} >= {"iscgem913306", "iscgem912429", "iscgem899944"}, True)
        self.assertEqual(self.D["source"], "usgs_shakemap")

    def test_the_strongest_of_2020(self):
        e = next(e for e in self.D["events"] if e["id"] == "pr2020007007")
        self.assertEqual((e["m"], e["t"], e["mx"]), (6.4, "2020-01-07", 8))


if __name__ == "__main__":
    unittest.main()
