"""Tests for closed_schools.py (public schools open in a year from 2010-11 and not open now; docs/closed-schools.md): the published file agrees
with itself and with the Public schools layer, and the rule on a few made-up directory rows."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import closed_schools as M  # noqa: E402
import facilities as fa  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
CONTACT = re.compile(r"phone|tel|fax|mail|address|street|addr|zip|contact|manager|mgmt|agent|owner|borrower|chief|admin|title|url|web|ein|duns|tax", re.I)


def published(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def codes():
    return {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in published("municipios.geojson")["features"]}

FIELDS = {"name", "type", "municipio", "geoid", "last", "students", "grades", "nces", "now"}


class PublishedFile(unittest.TestCase):
    def setUp(self):
        self.doc = published("closed_schools.geojson")
        self.props = [f["properties"] for f in self.doc["features"]]

    def test_only_the_documented_fields(self):
        n = self.doc["notes"]
        for p in self.props:
            self.assertLessEqual(set(p), FIELDS, p["nces"])
            self.assertEqual(p["type"], "Closed public school")
            self.assertIn(p.get("now"), (None, "y"))
            self.assertTrue(n["first_year"] <= p["last"] < n["newest_year"], p["nces"])

    def test_the_notes_are_the_counts(self):
        n, ps = self.doc["notes"], self.props
        self.assertEqual(n["drawn"], len(ps))
        self.assertGreaterEqual(n["closed"], M.FLOOR)
        self.assertEqual(n["closed"], sum(n["by_last_year_open"].values()))
        self.assertEqual(n["closed"], n["drawn"] + sum(v for k, v in n.items() if k.startswith("not_drawn_")))
        self.assertEqual(n["school_open_at_the_place_now"], sum(1 for p in ps if p.get("now") == "y"))
        self.assertEqual(self.doc["vintage"], str(n["newest_year"]))

    def test_no_closed_school_is_in_the_public_schools_layer(self):
        open_now = {f["properties"]["nces"] for f in published("public_schools.geojson")["features"]}
        self.assertFalse(open_now & {p["nces"] for p in self.props})
        self.assertEqual(len({p["nces"] for p in self.props}), len(self.props))

    def test_each_municipio_has_its_census_code(self):
        code = codes()
        for p in self.props:
            self.assertEqual(p["geoid"], code[p["municipio"]], p["nces"])


def row(sid, status, lon=-66.06, lat=18.44, **kw):
    return {"ncessch": sid, "school_name": "ESCUELA " + str(sid), "county_code": 72127, "school_status": status, "longitude": lon, "latitude": lat, "enrollment": 120,
            "lowest_grade_offered": 1, "highest_grade_offered": 6, **kw}


class Rule(unittest.TestCase):
    def test_closed_is_open_once_and_not_open_in_the_newest_year(self):
        o, c = sorted(M.fx.OPEN)[0], 2   # 2 is the directory's code for a closed school
        self.assertNotIn(c, M.fx.OPEN)
        by_year = {2010: [row(1, o), row(2, o, lon=-66.20, lat=18.30, county_code=None), row(3, o), row(4, o, lon=None, lat=None)],
                   2011: [row(1, o), row(2, c, lon=-66.20, lat=18.30), row(3, o, lon=-66.0601, lat=18.4401), row(4, c, lon=None, lat=None)],
                   2012: [row(1, o), row(3, c), row(5, o, lon=-66.0601, lat=18.4401)]}
        floor, M.FLOOR = M.FLOOR, 1
        try:
            doc = M.assemble(2012, by_year)
        finally:
            M.FLOOR = floor
        ps = {p["nces"]: p for p in (f["properties"] for f in doc["features"])}
        self.assertEqual(set(ps), {"2", "3"})
        self.assertEqual((ps["2"]["last"], ps["3"]["last"]), (2010, 2011))
        self.assertNotIn("now", ps["2"])
        self.assertEqual(ps["3"]["now"], "y")   # school 5 is open within 100 m of school 3's point
        n = doc["notes"]
        self.assertEqual((n["closed"], n["drawn"], n["not_drawn_no_point"], n["school_open_at_the_place_now"]), (3, 2, 1, 1))
        self.assertEqual(n["by_last_year_open"], {"2010": 2, "2011": 1})
        self.assertEqual((n["open_in_first_year"], n["open_in_newest_year"]), (4, 2))


if __name__ == "__main__":
    unittest.main()
