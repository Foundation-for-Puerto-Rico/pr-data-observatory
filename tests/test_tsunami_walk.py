"""The walking times out of a tsunami zone of the Simulations page (tsunami_walk.py; docs/simulations.md): the arithmetic on made-up figures, and the published files."""
import json
import unittest
from pathlib import Path

import numpy as np

import tsunami_walk as W
from tests.test_surge_surface import read_png

DATA = Path(__file__).resolve().parents[1] / "site" / "data"


def row(muni, zone, late, scenario="PR_X", state="Puerto Rico"):
    return {"State or Territority": state, "County or Equivalent": muni, "Scenario Name": scenario, "Residents In Zone": zone, **dict(zip(W.LATE, late))}


class Arithmetic(unittest.TestCase):
    def test_a_name_loses_its_accents_and_its_type(self):
        self.assertEqual(W.plain("Loíza Municipio"), "Loiza")

    def test_residents_add_the_places_of_a_municipio_and_skip_the_unmeasured_ones(self):
        rows = [row("Loiza Municipio", "10.5", ("1", "2", "3")), row("Loiza Municipio", "4.5", ("0", "0.5", "1")), row("Mayaguez Municipio", "900", ("", "", "")),
                row("Loiza Municipio", "7", ("7", "7", "7"), scenario="PR_Y"), row("Kauai", "7", ("7", "7", "7"), state="Hawaii")]
        self.assertEqual(W.residents(rows, "PR_X"), {"Loiza": [15.0, 1.0, 2.5, 4.0]})

    def test_a_cell_takes_the_median_minutes_of_its_streets_by_area(self):
        col, r, m, a = map(np.array, ([5, 5, 5, 6, 6], [1, 1, 1, 1, 1], [9, 2, 3, 4, 8], [1.0, 1.0, 1.0, 1.0, 1.0]))
        c, rr, t = W.cell_minutes(col, r, m, a)
        self.assertEqual([c.tolist(), rr.tolist(), t.tolist()], [[5, 6], [1, 1], [3, 4]])
        self.assertEqual(W.cell_minutes(col[:2], r[:2], m[:2], np.array([3.0, 1.0]))[2].tolist(), [9])


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta = json.loads((DATA / "tsunami_walk.json").read_text(encoding="utf-8"))

    def test_the_pictures_match_their_description(self):
        for c in self.meta["coasts"].values():
            idx, pal = read_png(DATA / c["image"])
            self.assertEqual([idx.shape[1], idx.shape[0]], c["size"])
            self.assertEqual(np.count_nonzero(idx), c["cells"])
            self.assertEqual(pal[:, 0].tolist(), list(range(len(pal))))   # index 0 is transparent; the red of the others is their minutes + 1
            self.assertLessEqual(int(idx.max()) - 1, c["max_min"])
            w, s, e, n = c["bounds"]
            self.assertAlmostEqual((e - w) / c["size"][0], W.STEP, places=7)
            self.assertAlmostEqual((n - s) / c["size"][1], W.STEP, places=7)

    def test_waiting_longer_never_helps_and_the_municipios_add_up(self):
        for c in self.meta["coasts"].values():
            self.assertEqual(c["late"], sorted(c["late"]))
            self.assertEqual(c["safe"], sorted(c["safe"]))
            for m in c["municipios"]:
                self.assertEqual(m["late"], sorted(m["late"]))
                self.assertLessEqual(m["late"][2], m["zone"])
            self.assertAlmostEqual(sum(m["zone"] for m in c["municipios"]), c["zone"], delta=len(c["municipios"]) / 2)
            for i in range(3):
                self.assertAlmostEqual(sum(m["late"][i] for m in c["municipios"]), c["late"][i], delta=len(c["municipios"]) / 2)

    def test_the_boxes_are_inside_the_picture(self):
        for c in self.meta["coasts"].values():
            w, s, e, n = c["bounds"]
            for m in c["municipios"]:
                b = m["box"]
                self.assertTrue(w <= b[0] <= b[2] <= e and s <= b[1] <= b[3] <= n, m["name"])


if __name__ == "__main__":
    unittest.main()
