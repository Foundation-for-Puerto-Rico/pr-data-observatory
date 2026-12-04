"""Storm distance and category are measured to the coast at the closest approach (timeseries.closest_approach; fix of 2026-12-04).

Marilyn (1995) showed "Category 3 near PR · closest 111 km": the distance was to a point in the middle of the island and the
category was the strongest wind anywhere within 250 km. Its track passed 14 km from Culebra, at 95 kt (category 2).
"""
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

try:
    import shapely  # noqa: F401
    import pyproj  # noqa: F401
    HAVE_GEO = True
except ImportError:
    HAVE_GEO = False


@unittest.skipUnless(HAVE_GEO, "needs shapely and pyproj")
class ClosestApproachTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import timeseries as T
        cls.T = T
        land_fc = json.loads((ROOT / "site/data/municipios.geojson").read_text(encoding="utf-8"))
        cls.land, cls.to_m = T._land_m(land_fc)

    def test_marilyn_1995_is_measured_to_the_coast_with_its_wind_when_closest(self):
        track = [[-64.7, 17.9, "199509160000", 90, "HU"], [-65.2, 18.5, "199509160600", 95, "HU"],
                 [-65.8, 19.0, "199509161200", 95, "HU"], [-66.4, 19.7, "199509161800", 100, "HU"]]
        d, i = self.T.closest_approach(track, self.land, self.to_m)
        self.assertLess(d, 30)   # the old figure was 111 km, to the middle of the island
        self.assertEqual(track[i][3], 95)
        self.assertEqual(self.T.saffir_simpson(track[i][3]), 2)   # not the 100 kt reached later, farther away

    def test_a_track_that_crosses_land_is_0_km_and_takes_the_first_landfall(self):
        track = [[-65.0, 17.6, "t0", 120, "HU"], [-65.9, 18.0, "t1", 135, "HU"], [-66.6, 18.5, "t2", 110, "HU"], [-67.5, 19.0, "t3", 90, "HU"]]
        d, i = self.T.closest_approach(track, self.land, self.to_m)
        self.assertEqual(d, 0)
        self.assertEqual(i, 1)

    def test_mona_is_not_counted_as_land(self):
        track = [[-67.9, 17.5, "t0", 100, "HU"], [-67.9, 18.6, "t1", 100, "HU"]]   # straight over Mona
        d, _ = self.T.closest_approach(track, self.land, self.to_m)
        self.assertGreater(d, 50)

    def test_published_file_follows_the_rule(self):
        storms = json.loads((ROOT / "site/data/hurricanes.json").read_text(encoding="utf-8"))
        marilyn = next(s for s in storms if s["id"] == "AL151995")
        self.assertEqual((marilyn["cat_near_pr"], marilyn["wind_near_pr"]), (2, 95))
        self.assertLess(marilyn["min_dist_km"], 30)
        maria = next(s for s in storms if s["id"] == "AL152017")
        self.assertEqual((maria["min_dist_km"], maria["wind_near_pr"], maria["cat_near_pr"]), (0, 135, 4))   # landfall near Yabucoa
        self.assertTrue(all(0 <= s["min_dist_km"] <= 250 for s in storms))
        self.assertTrue(all(s["cat_near_pr"] == self.T.saffir_simpson(s["wind_near_pr"]) for s in storms if s["wind_near_pr"] is not None))


if __name__ == "__main__":
    unittest.main()
