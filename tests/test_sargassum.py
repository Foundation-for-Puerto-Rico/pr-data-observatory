"""Tests for sargassum.py: sargassum inundation risk on the coast by municipio (NOAA CoastWatch SIR; docs/sargassum.md).

  python -m unittest tests.test_sargassum

The KML reader is checked on a small file written here: only lines inside the Puerto Rico box are kept, with their risk. Pieces of coastline are placed in
the municipio of the barrio that holds their middle, or the nearest within about 3 km; farther ones are left out. A cached day is read offline, and a day
NOAA has no map for is kept as missing. The published file is checked without the cache: 78 municipios and Puerto Rico, a blank with its reason for every
municipio with no coast, counts no larger than the days with a map, and shares that follow from the counts. No line is published.
"""
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import sargassum  # noqa: E402

DATA = ROOT / "site" / "data"

KML = """<?xml version="1.0" encoding="utf-8" ?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><Folder>
<Placemark id="Risk_20261220.1"><ExtendedData><SchemaData><SimpleData name="risk">2</SimpleData><SimpleData name="date">20261220</SimpleData></SchemaData></ExtendedData>
<LineString><coordinates>-65.6,18.4 -65.59,18.39 -65.58,18.38</coordinates></LineString></Placemark>
<Placemark id="Risk_20261220.2"><ExtendedData><SchemaData><SimpleData name="risk">0</SimpleData></SchemaData></ExtendedData>
<LineString><coordinates>-89.32,30.06 -89.31,30.06</coordinates></LineString></Placemark>
<Placemark><ExtendedData><SchemaData><SimpleData name="risk">3</SimpleData></SchemaData></ExtendedData>
<LineString><coordinates>-65.3,18.3 -65.1,18.3</coordinates></LineString></Placemark>
</Folder></Document></kml>"""


class FakeBarrios:
    def __init__(self):
        from shapely.geometry import box
        from shapely.strtree import STRtree
        self.geoms = [box(0, 0, 1, 1), box(1, 0, 2, 1)]
        self.tree = STRtree(self.geoms)
        self.ids = ["72001000001", "72003000001"]


class Reader(unittest.TestCase):
    def test_only_lines_inside_the_box_with_their_risk(self):
        got = sargassum.lines_in_box(KML)
        self.assertEqual(len(got), 1)   # the Gulf line and the one that crosses the box's east edge are left out
        self.assertEqual(got[0][0], 2)
        self.assertEqual(got[0][1][0], (-65.6, 18.4))

    def test_pieces_go_to_the_nearest_barrio_within_3_km(self):
        lines = [(2, [(0.5, 0.5), (0.6, 0.5)]), (3, [(2.01, 0.5), (2.02, 0.5)]), (1, [(2.5, 0.5), (2.6, 0.5)])]
        ps = sargassum.pieces(FakeBarrios(), lines)
        self.assertEqual([(m, r) for m, r, _ in ps], [("72001", 2), ("72003", 3), (None, 1)])
        self.assertTrue(all(k > 0 for _, _, k in ps))

    def test_length_of_a_piece(self):
        self.assertAlmostEqual(sargassum.km((-66.0, 18.0), (-66.0, 18.1)), 11.06, places=1)


class Cache(unittest.TestCase):
    def test_offline_reads_the_cache_and_keeps_missing_days(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(sargassum, "CACHE", Path(d)):
            (Path(d) / "20250701.json").write_text(json.dumps({"date": "2025-07-01", "lines": [[2, [[-65.6, 18.4], [-65.5, 18.4]]]]}), encoding="utf-8")
            (Path(d) / "20250702.json").write_text(json.dumps({"date": "2025-07-02", "missing": True}), encoding="utf-8")
            today = date(2026, 12, 21)
            self.assertEqual(sargassum.day_file(date(2025, 7, 1), today, offline=True)["lines"][0][0], 2)
            self.assertTrue(sargassum.day_file(date(2025, 7, 2), today, offline=True)["missing"])
            self.assertIsNone(sargassum.day_file(date(2025, 7, 3), today, offline=True))


@unittest.skipUnless((DATA / "sargassum_series.json").exists(), "sargassum_series.json not built")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.j = json.loads((DATA / "sargassum_series.json").read_text(encoding="utf-8"))
        cls.v = {v["key"]: v for v in cls.j["vars"]}

    def test_shape(self):
        self.assertEqual(len(self.j["geo"]["ids"]), 79)
        self.assertEqual(self.j["geo"]["ids"][-1], "72")
        self.assertEqual(set(self.v), {"sarg_days_high", "sarg_share_high", "sarg_days_mh", "sarg_coast_mh_now"})
        for v in self.v.values():
            self.assertEqual(v["noValue"], sargassum.NO_COAST)
            for y, row in v["years"].items():
                self.assertEqual(len(row), 79, (v["key"], y))

    def test_blanks_are_the_municipios_with_no_coast(self):
        n = self.j["notes"]["coastal_municipios"]
        self.assertGreaterEqual(n, sargassum.MIN_MUNIS)
        for v in self.v.values():
            for row in v["years"].values():
                self.assertEqual(sum(x is not None for x in row[:-1]), n)
                self.assertIsNotNone(row[-1])
        inland = self.j["geo"]["ids"].index("72041")   # Cidra: no coast
        self.assertIsNone(self.v["sarg_days_mh"]["years"]["2026"][inland])

    def test_counts_and_shares_agree(self):
        per_year = self.j["notes"]["maps_per_year"]
        for y, row in self.v["sarg_days_high"]["years"].items():
            share = self.v["sarg_share_high"]["years"][y]
            mh = self.v["sarg_days_mh"]["years"][y]
            self.assertTrue(all(h is None or h <= m for h, m in zip(row, mh)))   # a day at high is also a day at medium or high
            for n, s in zip(row, share):
                if n is None:
                    self.assertIsNone(s)
                    continue
                self.assertLessEqual(n, per_year[y])
                self.assertAlmostEqual(s, round(n / per_year[y] * 100, 1))
            self.assertGreaterEqual(row[-1], max(x for x in row[:-1] if x is not None))   # Puerto Rico: a day counts when any coast is medium or high
        now = self.v["sarg_coast_mh_now"]["years"]
        self.assertEqual(list(now), [self.j["as_of"][:4]])
        self.assertTrue(all(x is None or 0 <= x <= 100 for x in next(iter(now.values()))))

    def test_no_line_is_published(self):
        raw = (DATA / "sargassum_series.json").read_text(encoding="utf-8")
        self.assertNotIn("coordinates", raw)
        self.assertNotIn("LineString", raw)
        self.assertIn("Data courtesy of NOAA/AOML, NOAA CoastWatch, and USF", raw)


if __name__ == "__main__":
    unittest.main()
