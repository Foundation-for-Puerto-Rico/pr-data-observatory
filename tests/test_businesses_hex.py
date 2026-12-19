"""Tests for businesses_hex.py (businesses by hexagon of 1 km² as a map layer, decision 136, E7; docs/businesses-hex.md): the published file keeps its
floor and publishes counts only, its notes are what its cells say, the cells are the grid of hexgrid.py, the map draws its measures, and the rules on
made-up listings. The published file is checked WITHOUT the cache; the rebuild needs cache/overture_pr_places.geojson and skips without it."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import businesses_hex as M  # noqa: E402
import hexgrid  # noqa: E402

DATA = ROOT / "site" / "data"


class PublishedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "businesses_hex.geojson").read_text(encoding="utf-8"))
        cls.props = [f["properties"] for f in cls.doc["features"]]
        cls.notes = cls.doc["notes"]

    def test_a_rebuild_from_the_cache_gives_the_published_file(self):
        if not M.SRC.exists() or M.release()[0] != self.notes["release"]:
            self.skipTest("no cache of the same Overture release (python places_refresh.py --download)")
        self.assertEqual(M.build(check=True), 0)

    def test_counts_only_and_the_floor(self):
        for p in self.props:
            self.assertEqual(set(p), {"id"} | set(M.FIELDS), p["id"])
            self.assertGreaterEqual(p["b"], M.MIN_PER_CELL, p["id"])
            self.assertEqual(p["b"], sum(p[k] for k in M.FIELDS if k != "b"), p["id"])
        self.assertEqual(len({p["id"] for p in self.props}), len(self.props))

    def test_the_notes_are_what_the_cells_say(self):
        n = self.notes
        self.assertEqual(n["cells"], len(self.props))
        for k in M.FIELDS:
            self.assertEqual(n["in_cells_drawn"][k], sum(p[k] for p in self.props), k)
        self.assertEqual(n["businesses"]["b"], n["in_cells_drawn"]["b"] + n["businesses_under_floor"])
        self.assertTrue(n["businesses_under_floor"] < M.MIN_PER_CELL * n["cells_under_floor"] or n["cells_under_floor"] == 0)
        self.assertEqual(n["min_per_cell"], M.MIN_PER_CELL)

    def test_the_cells_are_the_grid_of_hexgrid(self):
        s = hexgrid.size()
        for f in self.doc["features"][:50]:
            q, r = (int(v) for v in f["properties"]["id"].split(","))
            self.assertEqual(f["geometry"]["coordinates"][0], hexgrid.corners(q, r, s))

    def test_the_map_draws_the_measures(self):
        js = (ROOT / "site" / "js" / "core" / "facilities.js").read_text(encoding="utf-8")
        block = js[js.index("businesses: { id: 'lyBusinesses', file: 'businesses_hex.geojson'"):]
        block = block[:block.index("source:")]
        props = re.findall(r"prop: '(\w+)', d: 0, breaks: \[([\d, ]+)\]", block)
        self.assertEqual([p[0] for p in props], ["b", "f", "s", "sv", "hc"])
        for _, breaks in props:
            b = [int(x) for x in breaks.split(",")]
            self.assertEqual(b, sorted(b))
        for page in ("index.html", "3d.html"):
            html = (ROOT / "site" / page).read_text(encoding="utf-8")
            self.assertEqual(html.count('<input type="checkbox" id="lyBusinesses">'), 1, page)


def place(i, top, lat=18.45, lng=-66.07, conf=0.9, name=None, status=None, primary="restaurant", lic="CDLA-Permissive-2.0"):
    return {"type": "Feature", "id": f"x{i}", "geometry": {"type": "Point", "coordinates": [lng, lat]},
            "properties": {"names": {"primary": name or f"Negocio {i}"}, "confidence": conf, "operating_status": status,
                           "taxonomy": {"primary": primary, "hierarchy": [top, primary]}, "sources": [{"license": lic}]}}


class MadeUp(unittest.TestCase):
    def setUp(self):
        self.rv = {"public": {}, "withheld": {}, "categories": {k: [] for k in ("sensitive", "lodging_names", "rental", "unit_names", "ambiguous", "residential", "home_business", "holiday_rental")}}

    def run_on(self, feats):
        return M.assemble({"features": feats}, self.rv, rel=("2026-12-16.0", "2026-12-18"))

    def test_groups_floor_and_what_is_left_out(self):
        feats = [place(1, "food_and_drink"), place(2, "shopping"), place(3, "lifestyle_services"), place(4, "health_care"),
                 place(5, "education"), place(6, "food_and_drink", conf=0.3), place(7, "shopping", status="permanently_closed"),
                 place(8, "food_and_drink", lat=18.0, lng=-66.5)]   # alone in its cell: under the floor
        d = self.run_on(feats)
        self.assertEqual(len(d["features"]), 1)
        p = d["features"][0]["properties"]
        self.assertEqual((p["b"], p["f"], p["s"], p["sv"], p["hc"], p["lo"]), (4, 1, 1, 1, 1, 0))
        n = d["notes"]
        self.assertEqual((n["cells_under_floor"], n["businesses_under_floor"], n["businesses"]["b"]), (1, 1, 5))
        self.assertEqual(n["left_out"], {"closed": 1, "confidence under 0.5": 1, "not a business": 1})

    def test_stops_on_an_unknown_licence(self):
        with self.assertRaises(SystemExit):
            self.run_on([place(1, "shopping", lic="CC-BY-NC-4.0")])


if __name__ == "__main__":
    unittest.main()
