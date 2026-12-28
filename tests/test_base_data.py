"""The base data library (base_data.py; docs/base-data.md) and the lidar pictures (relief.py; docs/relief.md), without network.

    python -m unittest tests.test_base_data
"""
import copy
import json
import math
import unittest
from pathlib import Path

import numpy as np

import base_data
import ledger
import relief

ROOT = Path(__file__).resolve().parent.parent


class Library(unittest.TestCase):
    def test_the_library_file_keeps_its_rules(self):
        self.assertEqual(base_data.problems(base_data.library()), [])

    def test_a_bad_record_is_found(self):
        for change in (lambda s: s.pop("licence"), lambda s: s.update(reader="none"), lambda s: s["cautions"].pop("es"), lambda s: s.update(resample="class"),
                       lambda s: s.update(url_page="http://example.org")):
            lib = copy.deepcopy(base_data.library()[:1])
            change(lib[0])
            self.assertTrue(base_data.problems(lib))

    def test_the_guide_names_every_source(self):
        guide = (ROOT / "docs" / "base-data.md").read_text(encoding="utf-8")
        for s in base_data.library():
            self.assertIn(f"`{s['id']}`", guide)

    def test_places_are_found_without_accents_and_a_wrong_one_stops(self):
        self.assertEqual(len(base_data.barrios("mayaguez/quebrada grande")), 1)
        self.assertEqual({m for _, _, m, _ in base_data.barrios("PEÑUELAS")}, {"Peñuelas"})
        with self.assertRaises(SystemExit):
            base_data.barrios("Atlantis")


class Relief(unittest.TestCase):
    def test_flat_ground_is_middle_gray_and_the_side_to_the_light_is_lighter(self):
        flat = np.zeros((5, 5), "float32")
        up_east = np.tile(np.arange(5, dtype="float32"), (5, 1))        # rises to the east: it faces west, toward the light
        self.assertTrue((relief.shade(flat, 1) == 190).all())
        self.assertGreater(relief.shade(up_east, 2)[1, 1], 190)
        self.assertLess(relief.shade(-up_east, 2)[1, 1], 190)
        up_south = up_east.T                                            # rises to the south: it faces north, toward the light
        self.assertGreater(relief.shade(up_south, 2)[1, 1], relief.shade(-up_south, 2)[1, 1])

    def test_no_height_no_shade(self):
        h = np.zeros((5, 5), "float32")
        h[2, 2] = math.nan
        self.assertEqual(relief.shade(h, 1)[0, 0], 0)

    def test_halving_leaves_out_the_cells_with_no_height(self):
        h = np.array([[1, 3], [math.nan, 5]], "float32")
        self.assertEqual(relief.halve(h)[0, 0], 3)

    def test_one_zoom_down_the_tiles_still_line_up(self):
        h = np.zeros((2 * relief.PX, 2 * relief.PX), "float32")
        got, mask, x0, y0 = relief.lower(h, np.ones(h.shape, bool), 6, 10)      # tiles 6-7 and 10-11 become tile 3 and 5, which are odd: one empty tile before each
        self.assertEqual((x0, y0, got.shape, mask.shape), (2, 4, h.shape, h.shape))
        self.assertTrue(np.isnan(got[:relief.PX]).all() and np.isfinite(got[relief.PX:, relief.PX:]).all())

    def test_the_published_file_is_counted_as_pictures(self):
        raw = (ROOT / "site" / "data" / "relief.pmtiles").read_bytes()
        c = ledger.count("relief.pmtiles", raw)
        self.assertEqual((c["records"], c["fields"]), (c["values"], 1))
        self.assertGreater(c["records"], 5000)
        self.assertLess(len(raw), 60e6)
        contract = {d["id"]: d for d in json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))["datasets"]}
        self.assertEqual(contract["relief"]["sources"], ["usgs_3dep_1m"])


if __name__ == "__main__":
    unittest.main()
