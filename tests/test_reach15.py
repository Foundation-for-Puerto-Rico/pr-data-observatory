"""Tests for reach15.py: the 5:00 to 5:15 p.m. weekday timetable and the metro area of the 15-minute reach page (reach-15.html).

  python -m unittest tests.test_reach15

The published file must be what the files in site/data give for its date; only operators whose timetable is current on that date add trips; every hop
leaves inside the window and arrives after it leaves; the footpaths join stops once and stay short; the metro area is the documented list of municipios.
A small made-up network checks the cut of the window and the rule of current feeds without the published files.
"""
import json
import math
import shutil
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import access  # noqa: E402
import reach15  # noqa: E402

DATA = ROOT / "site" / "data"


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = json.loads((DATA / reach15.OUT).read_text(encoding="utf-8"))
        cls.doc = reach15.build(DATA, date.fromisoformat(cls.old["as_of"]))

    def test_file_is_what_the_inputs_give(self):
        self.assertTrue(reach15.same(self.old, self.doc), "run python reach15.py")

    def test_the_window(self):
        d = self.old
        self.assertEqual((d["start"], d["minutes"]), ("17:00", 15))
        n = len(d["stops"])
        for a, b, dep, arr, trip in d["connections"]:
            self.assertTrue(0 <= a < n and 0 <= b < n and a != b)
            self.assertTrue(0 <= dep <= 900, "a hop leaves inside the window")
            self.assertGreaterEqual(arr, dep)
            self.assertLess(trip, d["trips"])
        self.assertEqual(d["connections"], sorted(d["connections"], key=lambda c: (c[2], c[3], c[4])))
        self.assertEqual(len({c[4] for c in d["connections"]}), d["trips"])

    def test_only_current_timetables(self):
        ops = json.loads((DATA / "operators.json").read_text(encoding="utf-8"))["operators"]
        current = access.current_operators(ops, date.fromisoformat(self.old["as_of"]))
        self.assertIn("ati", current)
        for o, _, n in self.old["operators"]:
            self.assertIn(o, current, f"{o}: its timetable has ended, so it adds no trip")
            self.assertGreater(n, 0)
        self.assertEqual(sum(n for _, _, n in self.old["operators"]), self.old["trips"])

    def test_footpaths(self):
        seen = set()
        for i, j, s in self.old["footpaths"]:
            self.assertLess(i, j)
            self.assertNotIn((i, j), seen)
            seen.add((i, j))
            self.assertLessEqual(s, round(reach15.FOOT_M * reach15.DETOUR / reach15.WALK_MS))

    def test_footpaths_follow_the_documented_rule(self):
        """Every pair of stops within 250 m, once, at 1.25 times the straight line and 4.8 km/h: written out here, so a changed constant or unit fails."""
        kx, ky = math.cos(math.radians(18.35)) * 111320, 110574
        stops = [(x * kx, y * ky) for x, y in self.old["stops"]]
        want = {(i, j): d for i in range(len(stops)) for j in range(i + 1, len(stops))
                if (d := math.dist(stops[i], stops[j])) <= 251}
        got = {(i, j): s for i, j, s in self.old["footpaths"]}
        self.assertEqual({k for k, d in want.items() if d < 249} - set(got), set(), "pairs of near stops with no footpath")
        self.assertEqual(set(got) - set(want), set(), "footpaths longer than 250 m")
        for k, s in got.items():
            self.assertAlmostEqual(s, want[k] * 1.25 * 3.6 / 4.8, delta=2)

    def test_buses_and_trains_are_in_the_window(self):
        """The page says that ATI's timetable has buses and Tren Urbano. If the feed loses one, correct the page (make_page.py) and this test."""
        trips = json.loads((DATA / "trips.json").read_text(encoding="utf-8"))["trips"]
        modes = {t["m"] for t in trips if t["o"] == "ati" and any(17 * 3600 <= s <= 17 * 3600 + 900 for s in t["t"][:-1])}
        self.assertLessEqual({"bus", "rail"}, modes)

    def test_metro_area(self):
        a = self.old["area"]
        self.assertEqual(a["municipios"], reach15.METRO)
        self.assertEqual(len(reach15.METRO), 10)
        w, s, e, n = a["bbox"]
        self.assertTrue(-66.4 < w < e < -65.7 and 18.0 < s < n < 18.6)
        self.assertEqual([m for m, *_ in self.old["systems"]], reach15.METRO)
        self.assertTrue(set(st for _, st, *_ in self.old["systems"]) <= {"current", "ended", "none", None})


class Window(unittest.TestCase):
    """A made-up network: one current operator with a trip across the window, one with an ended timetable."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        shutil.copy(DATA / "municipios.geojson", self.dir / "municipios.geojson")
        stops = [{"id": f"gtfs:{o}:{k}", "source": "ati_gtfs" if o == "ati" else "muni_gtfs", "lng": -66.05 + k * 0.001, "lat": 18.40, "kind": "transit_stop"}
                 for o in ("ati", "old") for k in range(4)]
        (self.dir / "transport.json").write_text(json.dumps(stops), encoding="utf-8")
        ops = {"built": "2026-12-01", "operators": [
            {"id": "ati", "name": "ATI", "short": "ATI", "type": "regional", "feed": {"status": "current", "end": "2027-12-31"}},
            {"id": "old", "name": "Old", "short": "Caguas", "municipality": "Caguas", "type": "municipal", "feed": {"status": "expired", "end": "2026-01-31"}}]}
        (self.dir / "operators.json").write_text(json.dumps(ops), encoding="utf-8")
        trips = {"format": 2, "path_stops": [[f"gtfs:ati:{k}" for k in range(4)], [f"gtfs:old:{k}" for k in range(4)]],
                 "trips": [{"o": "ati", "r": "1", "k": 0, "s": [0, 1, 2, 3], "t": [61000, 61300, 62000, 62200]},   # 16:56:40, 17:01:40, 17:13:20, 17:16:40
                           {"o": "old", "r": "2", "k": 1, "s": [0, 1, 2, 3], "t": [61300, 61400, 61500, 61600]}]}
        (self.dir / "trips.json").write_text(json.dumps(trips), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_cut(self):
        d = reach15.build(self.dir, date(2026, 12, 2))
        self.assertEqual(d["operators"], [["ati", "ATI", 1]])
        self.assertEqual([(c[2], c[3]) for c in d["connections"]], [(100, 800), (800, 1000)], "the hop that leaves before 17:00 is left out")
        self.assertEqual(len(d["stops"]), 3)
        self.assertEqual(dict((m, s) for m, s, *_ in d["systems"])["Caguas"], "ended")


if __name__ == "__main__":
    unittest.main()
