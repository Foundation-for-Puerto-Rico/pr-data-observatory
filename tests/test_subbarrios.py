"""Tests for subbarrios.py (the Census Bureau's subbarrios with 2020 residents and housing units; docs/subbarrios.md): the published file agrees with
itself (notes, densities, classes), and the build from a small made-up TIGERweb answer (density, classes, the barrio and municipio names, the floor)."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import subbarrios as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
FIELDS = {"g", "n", "b", "m", "p", "h", "a", "d", "c"}


def published():
    return json.loads((DATA / "subbarrios.geojson").read_text(encoding="utf-8"))


def cls(d):
    return 1 + sum(1 for b in M.BREAKS if d is not None and d >= b)


class PublishedFile(unittest.TestCase):
    def setUp(self):
        self.doc = published()
        self.props = [f["properties"] for f in self.doc["features"]]

    def test_every_feature_has_only_the_documented_fields(self):
        for p in self.props:
            self.assertEqual(set(p), FIELDS, p.get("g"))

    def test_the_notes_are_the_sums_of_the_features(self):
        n = self.doc["notes"]
        self.assertEqual(n["subbarrios"], len(self.props))
        self.assertGreaterEqual(n["subbarrios"], M.FLOOR)
        self.assertEqual(n["residents_2020"], sum(p["p"] for p in self.props))
        self.assertEqual(n["housing_units_2020"], sum(p["h"] for p in self.props))
        self.assertEqual(n["municipios"], len({p["m"] for p in self.props}))
        self.assertEqual(n["barrios"], len({(p["b"], p["m"]) for p in self.props}))
        self.assertEqual(n["san_juan"], sum(1 for p in self.props if p["m"] == "San Juan"))
        self.assertEqual(n["density_breaks"], M.BREAKS)

    def test_density_and_class_follow_residents_and_land(self):
        for p in self.props:
            if p["a"] > 0:
                lo, hi = p["p"] / (p["a"] + 0.0005), p["p"] / max(p["a"] - 0.0005, 1e-9)   # a is rounded to 0.001 km², d is worked out before that
                self.assertTrue(lo - 1 <= p["d"] <= hi + 1, p["g"])
            self.assertEqual(p["c"], cls(p["d"]), p["g"])

    def test_ids_are_unique_puerto_rico_geoids(self):
        ids = [p["g"] for p in self.props]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(g.startswith("72") and len(g) == 15 for g in ids))

    def test_every_barrio_and_municipio_is_one_of_the_maps(self):
        barrios = {(f["properties"]["barrio"], f["properties"]["municipality"]) for f in json.loads((DATA / "barrios.geojson").read_text(encoding="utf-8"))["features"]}
        for p in self.props:
            self.assertIn((p["b"], p["m"]), barrios, p["g"])


def answer(features):
    return {"type": "FeatureCollection", "read": "2026-12-10", "features": features}


def feature(geoid, cousub, pop, hu, land_m2, county="127"):
    ring = [[-66.07, 18.44], [-66.06, 18.44], [-66.06, 18.45], [-66.07, 18.45], [-66.07, 18.44]]
    return {"type": "Feature", "geometry": {"type": "Polygon", "coordinates": [ring]},
            "properties": {"GEOID": geoid, "BASENAME": f"Test {geoid[-3:]}", "COUNTY": county, "COUSUB": cousub, "POP100": pop, "HU100": hu,
                           "AREALAND": land_m2, "AREAWATER": 0}}


class Build(unittest.TestCase):
    def test_density_class_barrio_and_municipio(self):
        feats = [feature(f"721277969300{i:03d}", "79693", pop, 10, 1_000_000) for i, pop in enumerate([500, 1000, 2600, 9999, 10000])]
        with mock.patch.object(M, "FLOOR", 1):
            out = M.assemble(answer(feats))
        props = [f["properties"] for f in out["features"]]
        self.assertEqual([p["d"] for p in props], [500, 1000, 2600, 9999, 10000])
        self.assertEqual([p["c"] for p in props], [1, 2, 3, 4, 5])
        self.assertEqual({(p["b"], p["m"]) for p in props}, {("Santurce", "San Juan")})
        self.assertEqual(out["notes"]["residents_2020"], 500 + 1000 + 2600 + 9999 + 10000)

    def test_too_few_subbarrios_stop_the_build(self):
        with self.assertRaises(SystemExit):
            M.assemble(answer([feature("721277969300001", "79693", 100, 10, 1_000_000)]))

    def test_a_subbarrio_in_an_unknown_barrio_stops_the_build(self):
        with mock.patch.object(M, "FLOOR", 1), self.assertRaises(SystemExit):
            M.assemble(answer([feature("721277969300001", "00000", 100, 10, 1_000_000)]))


if __name__ == "__main__":
    unittest.main()
