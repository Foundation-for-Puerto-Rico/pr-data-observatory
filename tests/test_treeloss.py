"""Tree cover loss (treeloss.py; docs/tree-cover-loss.md): which year a cell takes, the colors of the years, and the published files.

    python -m unittest tests.test_treeloss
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
    def test_a_cell_is_drawn_when_half_its_land_was_lost_in_the_year_most_of_it_was(self):
        import treeloss
        land = np.array([4, 4, 4, 4, 0, 3])
        lost = np.zeros((6, len(treeloss.YEARS)), int)
        lost[0, 16] = 1                        # a quarter: not drawn
        lost[1, 16] = 2                        # half, in 2017
        lost[2, 3], lost[2, 16] = 1, 2         # most of it in 2017
        lost[3, 3], lost[3, 16] = 2, 2         # a tie: the first year
        lost[5, 0] = 1                         # a third of three pixels
        self.assertEqual(treeloss.cell_years(land, lost).tolist(), [0, 17, 17, 4, 0, 0])

    def test_every_year_is_in_one_period_and_has_its_own_color(self):
        import treeloss
        for y in treeloss.YEARS:
            self.assertEqual(sum(a <= y <= b for a, b, _ in treeloss.PERIODS), 1, y)
        colors = [treeloss.year_color(y) for y in treeloss.YEARS]
        self.assertEqual(len(set(colors)), len(colors))
        self.assertTrue(all(len(c) == 7 for c in colors))


class Published(unittest.TestCase):
    def test_the_series(self):
        d = load("treeloss_series.json")
        v = d["vars"][0]["years"]
        self.assertEqual(list(v), [str(y) for y in range(2001, 2026)])
        at = {m: i for i, m in enumerate(d["geo"]["ids"])}
        pr = {y: r[at["72"]] for y, r in v.items()}
        self.assertEqual(max(pr, key=pr.get), "2017")
        self.assertLess(max(x for y, x in pr.items() if y != "2017"), 1)
        self.assertGreater(v["2017"][at["72119"]], 100 * v["2017"][at["72079"]], "Río Grande against Lajas")

    def test_a_barrio_without_a_figure_has_a_reason_and_no_other_is_blank(self):
        d = load("treeloss_barrio.json")
        var = d["vars"][0]
        why = {i for w in var["noValueWhy"] for i in w["ids"]}
        for y, r in var["years"].items():
            self.assertEqual({i for i, x in zip(d["geo"]["ids"], r) if x is None}, why, y)

    def test_the_image_and_its_periods_agree_with_the_series(self):
        m, d = load("treeloss_surface.json"), load("treeloss_series.json")
        pr = {int(y): r[-1] for y, r in d["vars"][0]["years"].items()}
        for p in m["periods"]:
            self.assertAlmostEqual(p["lost_pct"], sum(x for y, x in pr.items() if p["from"] <= y <= p["to"]), delta=0.1)
        self.assertEqual(sum(y["pixels"] for y in m["years"]), m["cells_drawn"])
        self.assertEqual((DATA / m["image"]).read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_the_figures_the_texts_state(self):
        """The legend, the help text, the dictionary and docs/tree-cover-loss.md quote these; a rebuild that moves them has to change the texts."""
        m, d = load("treeloss_surface.json"), load("treeloss_series.json")
        self.assertEqual([p["lost_pct"] for p in m["periods"]], [2.1, 0.9, 10.7, 1.1])
        y17 = dict(zip(d["geo"]["names"], d["vars"][0]["years"]["2017"]))
        self.assertEqual([y17[k] for k in ("Puerto Rico", "Loíza", "Río Grande", "Jayuya", "Lajas", "Culebra")], [10.69, 36.44, 33.75, 30.69, 0.09, 0.0])
        self.assertEqual(len(load("treeloss_barrio.json")["vars"][0]["noValueWhy"][0]["ids"]), 77)
        self.assertAlmostEqual(y17["Puerto Rico"] / d["notes"]["lost_since_2001_pct"], 0.7, delta=0.05, msg="about seven of every ten hectares lost")
        land = json.loads((ROOT / "docs" / "analysis" / "treeloss-2026-12" / "landcover.json").read_text(encoding="utf-8"))
        self.assertEqual([land["land_lost_pct"][k]["2017"] for k in ("rangeland to trees", "trees in both periods")], [0.8, 11.5])
        self.assertEqual([land["lost_2017_land_cover_pct"][y]["trees"] for y in ("2019", "2024")], [96.3, 97.5])


if __name__ == "__main__":
    unittest.main()
