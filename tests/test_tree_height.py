"""Trees before and after Hurricane María (tree_height.py; docs/tree-height.md): the grouping of cells, the plots' tops and lines, and the published files.

    python -m unittest tests.test_tree_height
"""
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


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@unittest.skipIf(np is None, "numpy is not installed")
class Method(unittest.TestCase):
    def test_pixels_go_to_the_cell_that_holds_their_center(self):
        import tree_height as t
        starts, cells = t.groups(0, 10, 2)
        self.assertEqual((starts.tolist(), cells.tolist()), ([0, 5], [0, 1]))
        starts, cells = t.groups(-4, 10, 2)                      # a file that begins 4 m before the grid
        self.assertEqual((starts.tolist(), cells.tolist()), ([0, 2, 7], [-1, 0, 1]))

    def test_the_top_is_the_highest_point_of_each_cell(self):
        import tree_height as t
        top = t.tops(np.array([[100.5, 200.5, 3.0], [101.5, 201.5, 9.0], [103.0, 200.1, 4.0]]), 100, 200, n=2)
        self.assertEqual(top[:2].tolist(), [9.0, 4.0])
        self.assertTrue(np.isnan(top[2:]).all(), "a cell with no point has no top")

    def test_the_line_recovers_a_known_relation(self):
        import tree_height as t
        x = np.array([[1.0, 5.0], [2.0, 1.0], [3.0, 7.0], [4.0, 2.0]])
        self.assertTrue(np.allclose(t.line(x, 2 * x[:, 0] - 0.5 * x[:, 1] + 3), [2, -0.5, 3]))


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s, cls.b = load("tree_height_series.json"), load("tree_height_barrio.json")

    def test_shapes_and_keys(self):
        self.assertEqual(len(self.s["geo"]["ids"]), 79)
        self.assertEqual(self.s["geo"]["ids"][-1], "72")
        self.assertEqual([v["key"] for v in self.s["vars"]], ["th_lost_pct", "th_lost_m"])
        for f, n in ((self.s, 79), (self.b, 901)):
            for v in f["vars"]:
                self.assertEqual({y: len(x) for y, x in v["years"].items()}, {"2018": n})

    def test_every_barrio_has_a_value_or_a_reason(self):
        for v in self.b["vars"]:
            why = [i for r in v["noValueWhy"] for i in r["ids"]]
            none = [i for i, x in zip(self.b["geo"]["ids"], v["years"]["2018"]) if x is None]
            self.assertEqual(sorted(why), sorted(none))
            self.assertEqual(len(none), 102)

    def test_the_figures_are_where_the_checks_put_them(self):
        pct = dict(zip(self.s["geo"]["ids"], self.s["vars"][0]["years"]["2018"]))
        self.assertEqual(pct["72"], 28)
        self.assertLess(pct["72055"], pct["72"])
        self.assertGreater(pct["72069"], pct["72"])
        self.assertTrue(all(0 < x < 60 for x in self.b["vars"][0]["years"]["2018"] if x is not None))
        self.assertLess(abs(self.s["notes"]["roofs_moved_m"]), 0.15)
        self.assertGreater(self.s["notes"]["plots"]["corr"], 0.85)

    def test_the_sample_is_published(self):
        d = json.loads((ROOT / "docs" / "analysis" / "tree-height-2026-12" / "plots.json").read_text(encoding="utf-8"))
        self.assertEqual((d["asked"], len(d["plots"])), (640, 638))


if __name__ == "__main__":
    unittest.main()
