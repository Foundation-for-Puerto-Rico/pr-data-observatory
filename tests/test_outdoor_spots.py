"""Outdoor spots (outdoor_spots.py): the published file and the rules of the build."""
import json
import unittest
from pathlib import Path

import outdoor_spots as O

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "site" / "data" / "outdoor_spots.geojson"
DOC = json.loads(FILE.read_text(encoding="utf-8"))
P = [f["properties"] for f in DOC["features"]]


class Rules(unittest.TestCase):
    def test_the_kind_is_the_first_the_tags_name(self):
        self.assertEqual(O.kind_of(["waterfall", "swimming hole"]), "waterfall")
        self.assertEqual(O.kind_of(["forest", "boardwalk"]), "other")
        self.assertEqual(O.kind_of([]), "other")

    def test_a_far_feature_is_not_a_match(self):
        rows = [{"lon": -66.0, "lat": 18.0, "id": "near"}, {"lon": -66.5, "lat": 18.0, "id": "far"}]
        hit = O.nearest((-66.0, 18.001), rows, limit=O.OSM_M)
        self.assertEqual(hit[0]["id"], "near")
        self.assertEqual(O.nearest((-66.2, 18.0), rows, limit=O.OSM_M), (None, None))

    def test_a_valley_or_a_stream_is_not_a_point(self):
        self.assertNotIn("Valley", O.GNIS_NATURAL)
        self.assertNotIn("Stream", O.GNIS_NATURAL)


class PublishedFile(unittest.TestCase):
    def test_every_spot_keeps_what_the_site_gives(self):
        self.assertGreaterEqual(len(P), O.FLOOR)
        self.assertEqual(len({p["id"] for p in P}), len(P))
        for p in P:
            self.assertTrue(p["name"] and p["geoid"].startswith("72") and len(p["geoid"]) == 5, p)
            self.assertIn(p["level"], ("easy", "moderate", "challenging", "unrated"))
            self.assertIn(p["kind"], ("waterfall", "swimming_hole", "cave", "petroglyphs", "coast", "other"))

    def test_points_are_in_puerto_rico(self):
        for f in DOC["features"]:
            lon, lat = f["geometry"]["coordinates"]
            self.assertTrue(-68.0 < lon < -65.1 and 17.8 < lat < 18.6, f["properties"]["name"])

    def test_the_notes_count_the_file(self):
        n = DOC["notes"]
        self.assertEqual(n["spots"], len(P))
        self.assertEqual(n["municipios"], len({p["geoid"] for p in P}))
        self.assertEqual(sum(n["levels"].values()), len(P))
        self.assertEqual(sum(n["kinds"].values()), len(P))
        self.assertEqual(n["in_protected"], sum(1 for p in P if p["prot"]))
        self.assertEqual(n["in_flood_zone"], sum(1 for p in P if p["flood_zone"]))
        self.assertEqual(n["osm_matched"], sum(1 for p in P if p["osm"]))
        self.assertEqual(n["gnis_matched"], sum(1 for p in P if p["gnis"]))

    def test_the_warning_travels_with_the_file(self):
        self.assertIn("Rivers rise fast after rain", DOC["notes"]["warning"])

    def test_a_flood_zone_is_a_special_flood_hazard_area(self):
        # zone X (outside the special flood hazard area) holds nearly every point of the island and says nothing
        for p in P:
            if p["flood_zone"]:
                self.assertTrue(p["flood_zone"][0] in "AV", p)

    def test_a_cross_check_keeps_its_distance(self):
        for p in P:
            if p["osm"]:
                self.assertLessEqual(p["osm_m"], O.OSM_M)
            else:
                self.assertIsNone(p["osm_m"])
            if p["gnis"]:
                self.assertLessEqual(p["gnis_m"], O.GNIS_M)
                self.assertIn(p["gnis_class"], O.GNIS_NATURAL)
            if p["gauge"]:
                self.assertGreater(p["gauge_km"], 0)

    def test_no_drive_time_or_rating_of_the_observatory(self):
        # the site's drive times are not read, and the observatory adds no safety rating of its own
        for p in P:
            self.assertFalse({"drive", "minutes", "safe", "safety", "open"} & set(p))


class Wiring(unittest.TestCase):
    def test_the_popup_says_what_a_pin_is_not(self):
        js = (ROOT / "site" / "js" / "core" / "facilities.js").read_text(encoding="utf-8")
        self.assertIn("It does not show that a place is open, legal to enter or safe.", js)
        self.assertIn("it may be on another river", js)
        self.assertIn("Rivers rise fast after rain.", js)

    def test_the_layer_is_off_by_default(self):
        for page in ("index.html", "3d.html"):
            html = (ROOT / "site" / page).read_text(encoding="utf-8")
            self.assertIn('<input type="checkbox" id="lyOutdoor">', html)

    def test_the_source_has_an_open_license_review(self):
        d = json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))
        r = next(x for x in d["datasets"] if x["id"] == "outdoor_spots")
        self.assertEqual(r["licence_class"], "unstated")
        self.assertTrue(any(v["type"] == "licence" and v["status"] == "open" for v in r["review"]), r["review"])
        lic = json.loads((ROOT / "dictionary_src" / "licences.json").read_text(encoding="utf-8"))
        self.assertIn("hikepr", lic["unstated"]["sources"])


if __name__ == "__main__":
    unittest.main()
