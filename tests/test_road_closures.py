"""The road closure model (road_closures.py; docs/simulations.md) on a small made-up network, and the published file against its roads.bin."""
import hashlib
import json
import unittest
from pathlib import Path

import numpy as np

import road_closures as C

DATA = Path(__file__).resolve().parents[1] / "site" / "data"


class Grid:
    """Nodes 0-1-2-3 in a row, a detour 1-4-2 and a dead end 3-5. Every road is residential."""
    links = [(0, 1), (1, 2), (2, 3), (1, 4), (4, 2), (3, 5)]
    meters = [100, 100, 100, 5000, 5000, 100]

    def __init__(self):
        self.n_nodes, self.n_edges = 6, len(self.links)
        self.eu, self.ev = np.array([a for a, _ in self.links]), np.array([b for _, b in self.links])
        self.cum = [[0.0, float(m)] for m in self.meters]
        self.cls = np.array([11] * self.n_edges)


def on(edge, along):
    return {"edge": edge, "along": along}


class Model(unittest.TestCase):
    def setUp(self):   # the hospital is at the start of road 0; people live on roads 1, 2 and 5
        self.net = C.Net(Grid(), [(10, on(1, 20)), (20, on(1, 80)), (30, on(2, 50)), (40, on(5, 50)), (5, None)], [on(0, 10)])

    def test_dead_end_is_cut_off(self):
        r = self.net.effect({5: [20]})
        self.assertEqual((r["cut"], r["late"]), (40, 0))

    def test_point_splits_its_own_road(self):
        r = self.net.effect({1: [50]})   # block 0 is before the closed point; the others go around, 10 km at 25 km/h
        self.assertEqual((r["cut"], r["late"]), (0, 90))
        self.assertNotIn(0, r["who"])
        self.assertAlmostEqual(r["most"], (10000 - 60 + 0) / C.roads.SPEED_MS[11] / 60, delta=0.2)

    def test_two_closures(self):
        self.assertEqual(self.net.effect({1: [50], 4: [100]})["cut"], 90)

    def test_hospital_road(self):
        self.assertEqual(self.net.effect({0: [50]})["cut"], 100)

    def test_partial_search_equals_a_new_one(self):
        for closed in ({1: [50]}, {2: [10]}, {3: [10]}, {5: [20]}, {1: [50], 5: [20]}):
            secs, _ = self.net.search(closed)
            part = self.net.close(closed)
            for k, (_, s) in enumerate(self.net.blocks):
                if s:
                    self.assertAlmostEqual(part.get(k, self.net.base[k]), self.net.drive(s, secs.__getitem__, closed), msg=f"{closed} {k}")


    def test_flood_block(self):
        flood = {1: [40.0, 60.0], 4: [0.0, 5000.0]}   # road 1 closed in its middle and the detour closed whole: blocks 1, 2 and 3 are cut off, none on a closed stretch
        d = C.flood_block(self.net, flood)
        self.assertEqual((d["edge_step"], d["from"], d["to"]), ([1, 3], [4000, 0], [6000, 10000]))
        self.assertEqual((d["result"]["cut"], d["result"]["own_street"]), (90, 0))
        self.assertEqual(C.flood_block(self.net, {5: [0.0, 100.0]})["result"]["own_street"], 40)


class Names(unittest.TestCase):
    def test_road(self):
        self.assertEqual(C.road_name("Off PR 156 KM 56.4"), {"road": "PR-156", "km": 56.4, "off": True})
        self.assertEqual(C.road_name("PR 111 64.2 KM"), {"road": "PR-111", "km": 64.2, "off": False})
        self.assertEqual(C.road_name("Local Road"), {"road": None, "km": None, "off": False})

    def test_water(self):
        self.assertEqual(C.water("Grande De Manati River"), ["river", "Grande de Manatí"])
        self.assertIsNone(C.water("Unnamed Creek"))
        self.assertIsNone(C.water("PR 53"))


class Published(unittest.TestCase):
    def test_made_from_this_road_graph(self):
        d = json.loads((DATA / "road_closures.json").read_text(encoding="utf-8"))
        self.assertEqual(d["roads"]["sha256"], hashlib.sha256((DATA / "roads.bin").read_bytes()).hexdigest()[:16], "roads.bin changed: run python road_closures.py")
        n = {len(v) for v in d["people"].values()}
        self.assertEqual(len(n), 1)
        self.assertEqual(sum(d["people"]["residents"]), d["residents"])
        self.assertEqual(len({len(d["flood"][k]) for k in ("edge_step", "from", "to")}), 1)
        old = json.loads((DATA / "cutoff_series.json").read_text(encoding="utf-8"))["notes"]
        self.assertEqual(d["residents"], old["residents_measured"])
        self.assertAlmostEqual(d["flood"]["result"]["cut"], old["island"]["flood"]["residents"], delta=0.001 * old["island"]["flood"]["residents"], msg="the flood case is cutoff.py's: rebuild both")
        t = d["notes"]
        self.assertEqual(t["tested"] + t["ambiguous"] + t["no_road"], t["bridges"])


if __name__ == "__main__":
    unittest.main()
