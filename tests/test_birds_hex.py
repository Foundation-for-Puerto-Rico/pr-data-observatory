"""Tests for birds_hex.py (birds by hexagon of 1 km² for the 2D map; decision 130, step 2; docs/birds.md): the privacy rule on the published file and on
copies of it with each kind of leak put in, and the build from a small made-up cache (the three-location threshold, the listed species left out)."""
import copy
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import birds_hex as M  # noqa: E402
import hexgrid  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


def published():
    return json.loads((DATA / "birds_hex.geojson").read_text(encoding="utf-8"))


class PrivacyRule(unittest.TestCase):
    def setUp(self):
        self.doc = published()

    def test_the_published_file_keeps_the_rule(self):
        self.assertEqual(M.privacy_problems(self.doc), [])

    def leaks(self, change):
        d = copy.deepcopy(self.doc)
        change(d)
        return M.privacy_problems(d)

    def test_a_point_location_checklist_or_observer_field_is_caught(self):
        for k in ("lat", "locality", "eventID", "recordedBy", "observers"):
            self.assertTrue(self.leaks(lambda d, k=k: d["features"][0]["properties"].update({k: 1})), k)
        self.assertTrue(self.leaks(lambda d: d["notes"].update(locality="x")))

    def test_an_ebird_code_anywhere_is_caught(self):
        for v in ("L1234567", "S123456789", "obsr12345"):
            self.assertTrue(self.leaks(lambda d, v=v: d["notes"].update(example=v)), v)

    def test_a_hexagon_of_fewer_than_three_locations_is_caught(self):
        for v in ("1", "2", "1-2", 2, None):
            self.assertTrue(self.leaks(lambda d, v=v: d["features"][0]["properties"].update(sites=v)), v)

    def test_a_shape_that_is_not_the_grid_cell_is_caught(self):
        def move(d):
            ring = d["features"][0]["geometry"]["coordinates"][0]
            ring[2] = [ring[2][0] + 0.001, ring[2][1]]
        self.assertTrue(self.leaks(move))
        self.assertTrue(self.leaks(lambda d: d["features"][0].update(geometry={"type": "Point", "coordinates": [-66.1, 18.4]})))

    def test_a_species_list_or_a_count_that_is_not_whole_is_caught(self):
        self.assertTrue(self.leaks(lambda d: d["features"][0]["properties"].update(species=[2494938])))
        self.assertTrue(self.leaks(lambda d: d["features"][0]["properties"].update(sp=2.5)))
        self.assertTrue(self.leaks(lambda d: d.update(features=[])))

    def test_the_published_counts_agree_with_the_notes(self):
        n, f = self.doc["notes"], self.doc["features"]
        self.assertEqual(n["cells"], len(f))
        self.assertLessEqual(n["cells"], n["cells_with_records"])
        self.assertLessEqual(n["checklists_in_cells"], n["checklists"])
        self.assertEqual(n["min_sites"], 3)
        self.assertEqual(len({x["properties"]["id"] for x in f}), len(f))
        self.assertTrue(all(x["properties"]["cl"] >= 1 for x in f))
        self.assertEqual(n["years"], json.loads((DATA / "birds.json").read_text(encoding="utf-8"))["period"])


class Assemble(unittest.TestCase):
    """Three hexagons: one with records from three eBird locations (published), one from two (left out), one from three where a listed bird was seen."""

    def test_the_threshold_and_the_listed_species(self):
        s = hexgrid.size()
        listed = 2494938
        with tempfile.TemporaryDirectory() as tmp:
            cache = Path(tmp)
            def cell_point(q, r):
                xs, ys = zip(*hexgrid.corners(q, r, s))
                return sum(ys[:6]) / 6, sum(xs[:6]) / 6
            a, b, c = cell_point(0, 0), cell_point(5, 5), cell_point(-5, 3)
            rows = [[1, *a, "L1001", "S1"], [2, *a, "L1002", "S2"], [3, *a, "L1003", "S3"], [3, *a, "L1003", "S3"],
                    [1, *b, "L2001", "S4"], [2, *b, "L2002", "S5"],
                    [listed, *c, "L3001", "S6"], [7, *c, "L3002", "S7"], [0, *c, "L3003", "S8"]]
            for m in range(1, 13):
                (cache / f"2021-{m:02d}.json.gz").write_bytes(gzip.compress(json.dumps(rows if m == 1 else []).encode()))
            with mock.patch.object(M, "CACHE", cache), mock.patch.object(M, "sensitive_keys", lambda: {listed}), \
                    mock.patch.object(M, "birds_edition", lambda: "2026-10-01"):
                doc = M.assemble(years=[2021])
        props = {f["properties"]["id"]: f["properties"] for f in doc["features"]}
        ida, idb, idc = (",".join(str(v) for v in hexgrid.ids_of(p[0], p[1], s)) for p in (a, b, c))
        self.assertIn(ida, props)
        self.assertNotIn(idb, props)   # two eBird locations: not drawn
        self.assertEqual(props[ida], {"id": ida, "sp": 3, "cl": 3, "sites": "3-4"})
        self.assertEqual(props[idc]["sp"], 1)   # the listed bird is not counted; a record not named to species is not a species
        self.assertEqual(props[idc]["cl"], 3)   # its checklist still counts as effort
        self.assertEqual(doc["notes"]["listed_records_left_out"], 1)
        self.assertEqual(doc["notes"]["cells_with_records"], 3)
        self.assertEqual(doc["notes"]["checklists"], 8)
        self.assertEqual(doc["notes"]["checklists_in_cells"], 6)
        self.assertEqual(M.privacy_problems(doc), [])


if __name__ == "__main__":
    unittest.main()
