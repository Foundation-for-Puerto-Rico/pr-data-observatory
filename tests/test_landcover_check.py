"""The comparison of the land cover map with ESA WorldCover (landcover_check.py; docs/land-cover.md): its sums, and the figures that the texts quote from it.

    python -m unittest tests.test_landcover_check
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
D = json.loads((ROOT / "docs" / "analysis" / "worldcover-2026-12" / "agreement.json").read_text(encoding="utf-8"))

try:
    import numpy as np
except ImportError:   # the system Python of some machines
    np = None


@unittest.skipIf(np is None, "numpy is not installed")
class Sums(unittest.TestCase):
    def test_agreement_of_a_small_table(self):
        import landcover_check as C
        t = np.zeros((C.N, C.N), dtype=int)
        T, B, W = (C.KEYS.index(k) for k in ("trees", "built", "water"))
        t[T, T], t[B, B], t[B, T], t[W, W] = 60, 10, 20, 10
        a = C.agreement(t)
        self.assertEqual(a["agree_pct"], 80.0)
        self.assertEqual(a["kappa"], 0.583)                              # by chance 0.6*0.8 + 0.3*0.1 + 0.1*0.1 = 0.52; (0.80 - 0.52) / (1 - 0.52)
        b = a["classes"]["built"]
        self.assertEqual((b["io_pct_of_land"], b["esa_pct_of_land"], b["io_also_esa_pct"], b["esa_also_io_pct"]), (33.3, 11.1, 33.3, 100.0), "shares leave water out")

    def test_every_class_of_both_maps_has_a_place(self):
        import landcover_check as C
        self.assertEqual(set(C.ESA.values()), set(C.KEYS))


class Quoted(unittest.TestCase):
    def test_the_figures_in_the_texts_are_the_measured_ones(self):
        y, ch = D["years"]["2021"]["by_point"]["classes"], D["changed_cells"]
        self.assertEqual((round(y["built"]["esa_pct_of_land"]), round(y["built"]["io_pct_of_land"]), round(y["built"]["esa_also_io_pct"])), (9, 25, 98))
        self.assertEqual(round(D["years"]["2021"]["by_cell"]["classes"]["crops"]["io_also_esa_pct"]), 26)
        self.assertEqual((round(ch["trees to built"]["with_a_building_pct"]), round(ch["built to trees"]["with_a_building_pct"])), (47, 42))
        self.assertTrue(ch["trees to built"]["esa_class_pct"]["trees"] > 90 and ch["built to trees"]["esa_class_pct"]["trees"] > 90)
        self.assertEqual((round(ch["range to trees"]["esa_class_pct"]["trees"]), ch["range in both periods"]["esa_class_pct"]["trees"]), (77, 15.5))
        self.assertEqual(round(D["built_in_2021"]["only Impact Observatory"]["buildings_per_ha"]), 5)
        texts = {"site/js/landcover.js": ["9% of the land as built in 2021, this one 25%"], "site/js/help.js": ["9% of the land as built in 2021, this one 25%"],
                 "dictionary_src/entries/landcover.json": ["47% of the cells", "42% of those", "77% of those cells, against 16%"]}
        for f, quotes in texts.items():
            s = (ROOT / f).read_text(encoding="utf-8")
            for q in quotes:
                self.assertIn(q, s, f)

    def test_it_is_the_same_land_as_the_change_layer(self):
        n = json.loads((ROOT / "site" / "data" / "landcover_series.json").read_text(encoding="utf-8"))["notes"]
        self.assertEqual(D["cells"], n["change"]["cells"])
        for a, b in (("trees", "built"), ("built", "trees"), ("range", "trees")):
            self.assertEqual(D["changed_cells"][f"{a} to {b}"]["ha"], n["change"]["from_to_ha"][a][b])
        for y in ("2020", "2021"):
            self.assertAlmostEqual(D["years"][y]["by_point"]["classes"]["built"]["io_pct_of_land"], n["checks"]["pr"][y]["built"], delta=0.1)


if __name__ == "__main__":
    unittest.main()
