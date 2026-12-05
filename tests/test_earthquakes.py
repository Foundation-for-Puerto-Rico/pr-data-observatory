"""Tests for earthquakes.py (decision 121; docs/earthquakes.md): the points on a few made-up events, and the published file."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import earthquakes as M  # noqa: E402
import housing_series as hs  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


class FakeMunis:
    """The first event in Ponce, the second offshore within 25 km of Guánica, the third far out."""
    def __init__(self, where):
        self.where = where

    def points(self, lonlat, km):
        assert km == 25
        return self.where[:len(lonlat)]


class Assemble(unittest.TestCase):
    def setUp(self):
        names, fips = hs.municipalities()
        self.fips = dict(zip(names, fips))
        ms = lambda s: int(__import__("datetime").datetime.fromisoformat(s).timestamp() * 1000)
        rows = {2019: [["pr1", -66.61, 17.98, 10.04, 3.13, "md", ms("2019-06-01T10:00:00+00:00")],
                       ["pr2", -66.85, 17.87, 8.1, 6.4, "mw", ms("2020-01-07T08:24:26+00:00")]],
                2020: [["pr2", -66.85, 17.87, 8.1, 6.4, "mw", ms("2020-01-07T08:24:26+00:00")],   # also in the next year's answer
                       ["us3", -67.9, 19.4, 33.0, 4.4, "mb", ms("2021-03-01T00:00:00+00:00")]]}
        self.doc = M.assemble(rows, munis=FakeMunis([self.fips["Ponce"], self.fips["Guánica"], None]))

    def test_each_event_once_largest_first(self):
        self.assertEqual([f["properties"]["id"] for f in self.doc["features"]], ["pr2", "us3", "pr1"])

    def test_properties(self):
        p = {f["properties"]["id"]: f["properties"] for f in self.doc["features"]}
        self.assertEqual(p["pr2"], {"id": "pr2", "m": 6.4, "mt": "mw", "d": 8.1, "t": "2020-01-07T08:24Z", "mu": "Guánica", "w": "seq"})
        self.assertEqual(p["pr1"]["mu"], "Ponce")
        self.assertNotIn("w", p["pr1"], "before the sequence")
        self.assertIsNone(p["us3"]["mu"], "farther than 25 km out")
        self.assertNotIn("w", p["us3"], "after the sequence")

    def test_notes(self):
        n = self.doc["notes"]
        self.assertEqual((n["events"], n["placed"], n["beyond_25km"], n["sequence_2020"], n["m4"], n["m5"]), (3, 2, 1, 1, 2, 1))
        self.assertEqual(n["strongest"]["mu"], "Guánica")
        self.assertEqual(self.doc["vintage"], "2021-03-01")


@unittest.skipUnless((DATA / "earthquakes.geojson").exists(), "earthquakes.geojson not built")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = json.loads((DATA / "earthquakes.geojson").read_text(encoding="utf-8"))

    def test_the_file(self):
        f = self.D["features"]
        self.assertEqual(self.D["notes"]["events"], len(f))
        self.assertGreater(len(f), 20000)
        self.assertTrue(all(x["properties"]["m"] >= 2.5 for x in f))
        self.assertEqual([x["properties"]["m"] for x in f], sorted((x["properties"]["m"] for x in f), reverse=True), "largest first, drawn underneath")
        self.assertEqual(len({x["properties"]["id"] for x in f}), len(f))
        self.assertEqual(f[0]["properties"]["id"], "pr2020007007", "the magnitude 6.4 of 2020-01-07")
        self.assertTrue(all(17.4 <= x["geometry"]["coordinates"][1] <= 19.0 and -68.4 <= x["geometry"]["coordinates"][0] <= -64.9 for x in f))
        self.assertEqual(self.D["source"], "usgs_comcat")

    def test_the_counts_agree_with_hazard_series(self):
        """The yearly counts of hazard_series.json place the same events the same way: the file's events placed in a municipio, by year, are the series' island values."""
        H = json.loads((DATA / "hazard_series.json").read_text(encoding="utf-8"))
        v = next(x for x in H["vars"] if x["key"] == "quakes_m25")
        by = {}
        for x in self.D["features"]:
            p = x["properties"]
            if p["mu"]:
                by[p["t"][:4]] = by.get(p["t"][:4], 0) + 1
        for y, col in v["years"].items():
            self.assertEqual(by.get(y, 0), col[-1], y)


if __name__ == "__main__":
    unittest.main()
