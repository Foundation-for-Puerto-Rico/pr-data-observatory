"""Tests for commute_roads.py (commuters on the roads; HANDOFF decision 123, step 3)."""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import commute_roads as C  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def decode(g):
    """A municipio file's line back to (lon, lat) points: the first point from (-68, 17), then steps, in 1/10,000 of a degree."""
    x, y, out = g[0], g[1], []
    out.append((C.X0 + x / C.Q, C.Y0 + y / C.Q))
    for i in range(2, len(g), 2):
        x += g[i]
        y += g[i + 1]
        out.append((C.X0 + x / C.Q, C.Y0 + y / C.Q))
    return out


def toy():
    """Four road pieces in a row, 0-1-2-3-4, and a fifth off node 2: 2-5."""
    eu, ev = np.array([0, 1, 2, 3, 2]), np.array([1, 2, 3, 4, 5])
    xy = {0: (-66.0, 18.0), 1: (-65.99, 18.0), 2: (-65.98, 18.0), 3: (-65.97, 18.0), 4: (-65.96, 18.0), 5: (-65.98, 18.01)}
    poly = [[xy[a], xy[b]] for a, b in zip(eu.tolist(), ev.tolist())]
    return SimpleNamespace(eu=eu, ev=ev, poly=poly, cls=np.zeros(5, int))


class Rounding(unittest.TestCase):
    def test_two_significant_digits(self):
        self.assertEqual([C.round2(v) for v in (12345, 456, 87.4, 100, 99.6, 1049)], [12000, 460, 87, 100, 100, 1000])

    def test_nice_steps_for_a_municipios_lines(self):
        self.assertEqual([C.nice(v) for v in (130, 2600, 74, 9.4, 870, 96000)], [150, 3000, 80, 9, 800, 100000])


class Drawing(unittest.TestCase):
    def test_pieces_with_the_same_figure_join_into_one_line(self):
        R = toy()
        c = C.chains(R, np.array([500.0, 500, 500, 90, 300]), 100)
        runs = sorted((v, [e for e, _ in run]) for v, run in c)
        self.assertEqual(runs, [(300, [4]), (500, [0, 1, 2])], "the piece under the floor is left out; the three of 500 are one line")

    def test_a_line_comes_back_to_its_points(self):
        R = toy()
        (v, run), = [x for x in C.chains(R, np.array([500.0, 500, 500, 0, 0]), 100)]
        pts = decode(C.line(R, run))
        ends = sorted([pts[0], pts[-1]])
        self.assertEqual([(round(x, 4), round(y, 4)) for x, y in ends], [(-66.0, 18.0), (-65.97, 18.0)])

    def test_island_features_carry_the_range_and_the_class(self):
        R = toy()
        f = C.island_features(R, np.array([12000.0, 12000, 0, 0, 0]), np.array([9000.0, 9000, 0, 0, 0]))
        self.assertEqual(len(f), 1)
        p = f[0]["properties"]
        self.assertEqual((p["v"], p["lo"], p["hi"], p["c"]), (12000, 9000, 12000, 6))
        self.assertEqual(f[0]["geometry"]["type"], "LineString")


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        p = C.OUT
        if not p.exists():
            raise unittest.SkipTest("commute_roads.geojson not built")
        cls.d = json.loads(p.read_text(encoding="utf-8"))

    def test_lines_classes_and_ranges(self):
        n = self.d["notes"]
        self.assertEqual(n["stretches"], len(self.d["features"]))
        for f in self.d["features"]:
            p = f["properties"]
            self.assertGreaterEqual(p["v"], C.FLOOR_ISLAND)
            self.assertLessEqual(p["lo"], p["v"])
            self.assertGreaterEqual(p["hi"], p["v"])
            self.assertEqual(p["c"], 1 + sum(p["v"] >= t for t in n["classes"]))
            for x, y in f["geometry"]["coordinates"]:
                self.assertTrue(-67.95 < x < -65.2 and 17.85 < y < 18.55, (x, y))

    def test_most_workers_are_placed_and_the_check_holds(self):
        n = self.d["notes"]
        self.assertGreater(n["workers_placed"] / n["workers_inside_pr"], 0.9)
        self.assertTrue(10 < n["km_per_trip"] < 30)
        self.assertGreater(n["check"]["spearman"], 0.3, "the model ranks roads about as the counted cars do")
        self.assertGreater(n["check"]["stretches"], 3000)

    def test_every_municipio_in_the_municipio_file(self):
        m = json.loads(C.OUT_MUNI.read_text(encoding="utf-8"))
        self.assertEqual(len(m["ids"]), 78)
        self.assertEqual(sorted(m["home"]), m["ids"])
        self.assertEqual(sorted(m["work"]), m["ids"])
        i = m["ids"].index("72127")
        self.assertEqual(m["names"][i], "San Juan")
        self.assertGreater(m["come_from_elsewhere"][i], m["work_elsewhere"][i], "San Juan draws more workers than it sends")
        self.assertLessEqual(m["work_elsewhere"][i], m["lives_here"][i])
        for side in ("home", "work"):
            L = m[side]["72127"]
            self.assertEqual(len(L["v"]), len(L["g"]))
            self.assertTrue(all(v >= C.FLOOR_MUNI for v in L["v"]))
            for g in L["g"][:50]:
                for x, y in decode(g):
                    self.assertTrue(-67.95 < x < -65.2 and 17.85 < y < 18.55, (x, y))
        for side in ("to", "from"):
            L = m[side]["72127"]
            self.assertEqual(len(L), C.TOP)
            self.assertEqual([n for _, n in L], sorted((n for _, n in L), reverse=True))
            self.assertNotIn("72127", [k for k, _ in L])
        self.assertEqual(m["from"]["72127"][0][0], "72031", "Carolina sends San Juan the most workers")
        self.assertLessEqual(sum(n for _, n in m["from"]["72127"]), m["come_from_elsewhere"][i])
        for g in m["home"]["72049"]["g"]:   # Culebra: no road leaves the island
            for x, y in decode(g):
                self.assertTrue(x > -65.40, "Culebra's residents' roads stay on Culebra")


if __name__ == "__main__":
    unittest.main()
