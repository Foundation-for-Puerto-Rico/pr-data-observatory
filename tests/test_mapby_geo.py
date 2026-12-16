"""Outlines of the map by region or district (mapby_geo.py, site/data/geo/mapby.geojson; decision 133, step 3b): the published file is what a fresh
build makes, every outline is valid, and each one covers the land of its parts (the municipios of a tourism region, the representative districts of a
senatorial district) to within half a percent: the union loses nothing and adds nothing."""
import json
import sys
import unittest
from pathlib import Path
import header

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
try:
    from shapely.geometry import shape
    import mapby_geo as G  # noqa: E402
except ImportError:   # shapely is not installed
    G = None

D = ROOT / "site" / "data"


@unittest.skipIf(G is None, "shapely is not installed")
class Outlines(unittest.TestCase):
    def setUp(self):
        self.out = json.loads((D / "geo" / "mapby.geojson").read_text(encoding="utf-8"))["features"]

    def test_published_is_a_fresh_build(self):
        self.assertTrue(header.same_text((D / "geo" / "mapby.geojson").read_text(encoding="utf-8"), G.build()), "run python mapby_geo.py")

    def test_each_outline_covers_its_parts(self):
        munis = {str(f["properties"]["GEOID"])[:5]: shape(f["geometry"]) for f in json.loads((D / "municipios.geojson").read_text(encoding="utf-8"))["features"]}
        regions = {r["id"]: r for r in json.loads((D / "geo" / "regions.json").read_text(encoding="utf-8"))["regions"]}
        house = json.loads((D / "legislative_districts.geojson").read_text(encoding="utf-8"))["features"]
        self.assertEqual(len(self.out), 15)
        for f in self.out:
            g, p = shape(f["geometry"]), f["properties"]
            self.assertTrue(g.is_valid, p["id"])
            parts = [munis[m] for m in regions[p["id"]]["ids"]] if p["kind"] == "tourism" else [shape(h["geometry"]) for h in house if h["properties"]["s"] == int(p["id"][3:])]
            want = sum(x.area for x in parts)
            self.assertLess(abs(g.area - want) / want, 0.005, f"{p['id']}: {g.area} against {want}")
        self.assertEqual(sorted(f["properties"]["kind"] for f in self.out), ["senate"] * 8 + ["tourism"] * 7)


if __name__ == "__main__":
    unittest.main()
