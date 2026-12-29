"""How much of the trees came back after Hurricane María (tree_regrowth.py; docs/tree-regrowth.md): which pieces of a file are read, and the figures of the text.

    python -m unittest tests.test_tree_regrowth
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import numpy as np
except ImportError:   # the system Python of some machines
    np = None


@unittest.skipIf(np is None, "numpy is not installed")
class Method(unittest.TestCase):
    def test_a_piece_that_goes_on_into_the_next_strip_is_read(self):
        import tree_regrowth as t
        # two strips of three pieces; the last piece of the first strip ends at the beginning of the second
        xy = np.array([[20, 90], [120, 90], [220, 90], [30, 10], [130, 10], [230, 10]], dtype=float)
        self.assertEqual(t.over(xy, 5, 10, 10, 5).tolist(), [2, 3])
        self.assertEqual(t.over(xy, 125, 10, 10, 5).tolist(), [3, 4, 5])
        self.assertEqual(t.over(xy, 290, 90, 10, 5).tolist(), [2, 3])

    def test_holes_counts_the_squares_without_points(self):
        import tree_regrowth as t
        x, y = (a.ravel() + 1.0 for a in np.meshgrid(np.arange(0, 60, 5), np.arange(0, 60, 5)))
        self.assertEqual(t.holes(x, y), 0)
        self.assertEqual(t.holes(x[3:], y[3:]), 3)


@unittest.skipIf(np is None, "numpy is not installed")
class Text(unittest.TestCase):
    def test_the_documents_say_what_the_places_give(self):
        import tree_regrowth as t
        d = json.loads(t.OUT.read_text(encoding="utf-8"))
        self.assertEqual((len(d["wooded"]), len(d["open"])), (d["asked"]["wooded"], d["asked"]["open"]))
        s = t.summary(d["wooded"])
        pct, low, high = (round(v) for v in s["recovered_pct"])
        doc = (ROOT / "docs" / "tree-regrowth.md").read_text(encoding="utf-8")
        self.assertIn(f"| {s['lost_m'][0]} m | {s['regrown_m'][0]} m | {pct}% ({low} to {high}) |", doc)
        entries = json.loads((ROOT / "dictionary_src" / "entries" / "tree_height.json").read_text(encoding="utf-8"))
        for e in entries:
            self.assertTrue(any(f"about {pct}% of the height they lost" in c for c in e["caveats"]), e["id"])
            self.assertIn("a little over half", e["plain"])
        self.assertTrue(50 < pct < 60)


if __name__ == "__main__":
    unittest.main()
