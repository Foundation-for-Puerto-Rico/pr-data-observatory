"""The earthquake shaking of the Simulations page (quake_shaking.py; docs/simulations.md): the arithmetic on made-up figures, and the published file."""
import json
import unittest
from pathlib import Path

import numpy as np

import quake_shaking as Q

DATA = Path(__file__).resolve().parents[1] / "site" / "data"


class Arithmetic(unittest.TestCase):
    def test_the_grid_is_interpolated_whichever_way_it_goes(self):
        x, y, g = np.array([0.0, 1, 2]), np.array([0.0, 1]), np.array([[4.0, 5, 6], [6, 7, 8]])
        self.assertEqual(Q.at(y, x, g, np.array([0.5, 2]), np.array([0.5, 0])).tolist(), [5.5, 6.0])
        self.assertEqual(Q.at(y[::-1], x, g[::-1], np.array([0.5, 2]), np.array([0.5, 0])).tolist(), [5.5, 6.0])

    def test_an_intensity_takes_the_nearest_class(self):
        self.assertEqual(Q.classes([2.7, 4.49, 4.5, 6.5, 8.49, 9.9]).tolist(), [4, 4, 5, 7, 8, 9])

    def test_residents_add_up_by_municipio_and_class(self):
        self.assertEqual(Q.by_class(np.array([4, 7, 7, 9]), np.array([0, 0, 1, 1]), np.array([10, 5, 3, 2]), 2).tolist(), [[10, 0, 0, 5, 0, 0], [0, 0, 0, 3, 0, 2]])


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = json.loads((DATA / "quake_shaking.json").read_text(encoding="utf-8"))

    def test_everyone_is_counted_once_in_each_earthquake(self):
        total = sum(b[2] for b in json.loads((DATA / "population_blocks.json").read_text(encoding="utf-8")))
        self.assertEqual(self.D["residents"], total)
        self.assertEqual(len(self.D["geo"]["ids"]), 78)
        for i, e in enumerate(self.D["events"]):
            self.assertEqual(sum(e["pop"]), total)
            self.assertEqual([sum(m[i][c] for m in self.D["pop"]) for c in range(6)], e["pop"])

    def test_the_steps_go_from_the_smallest_magnitude_and_only_the_last_did_not_happen(self):
        ev = self.D["events"]
        self.assertEqual([e["id"] for e in ev], list(Q.STEPS))
        self.assertEqual([e["m"] for e in ev], sorted(e["m"] for e in ev))
        self.assertEqual([bool(e["t"]) for e in ev], [True] * 4 + [False])

    def test_the_real_earthquakes_are_those_of_the_map_layer(self):
        layer = {e["id"]: e for e in json.loads((DATA / "shakemap.geojson").read_text(encoding="utf-8"))["events"]}
        for e in self.D["events"][:4]:
            self.assertEqual((e["m"], e["t"], e["v"]), tuple(layer[e["id"]][k] for k in "mtv"))   # when the layer takes a new version of a map, run quake_shaking.py again

    def test_the_zones_agree_with_the_residents(self):
        for e in self.D["events"]:
            drawn = {f["properties"]["c"] for f in self.D["zones"]["features"] if f["properties"]["e"] == e["id"]}
            self.assertTrue({c for c, n in zip(self.D["classes"], e["pop"]) if n and c > 4} <= drawn, e["id"])


if __name__ == "__main__":
    unittest.main()
