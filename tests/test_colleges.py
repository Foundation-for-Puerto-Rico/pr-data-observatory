"""Tests for colleges.py (the campuses of the NCES IPEDS directory with their fall students; docs/colleges.md): the published file agrees with
itself and keeps no contact column, and the build from a few made-up rows."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import colleges as M  # noqa: E402
import facilities as fa  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
CONTACT = re.compile(r"phone|tel|fax|mail|address|street|addr|zip|contact|manager|mgmt|agent|owner|borrower|chief|admin|title|url|web|ein|duns|tax", re.I)


def published(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def codes():
    return {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in published("municipios.geojson")["features"]}

FIELDS = {"name", "type", "municipio", "geoid", "students", "c", "lv", "deg", "system", "id", "comp", "ret", "pell", "np", "earn", "debt"}


class PublishedFile(unittest.TestCase):
    def setUp(self):
        self.doc = published("colleges.geojson")
        self.props = [f["properties"] for f in self.doc["features"]]

    def test_only_the_documented_fields(self):
        for p in self.props:
            self.assertLessEqual(set(p), FIELDS, p["id"])
            self.assertIn(p["c"], ("pub", "np", "fp"))
            self.assertIn(p["lv"], (4, 2, 1))
            self.assertIn(p["type"], set(M.TYPE.values()))

    def test_the_notes_are_the_counts(self):
        n, ps = self.doc["notes"], self.props
        self.assertEqual(n["campuses"], len(ps))
        self.assertGreaterEqual(n["campuses"], M.FLOOR)
        self.assertEqual(n["students"], sum(p.get("students") or 0 for p in ps))
        for key, c in (("public", "pub"), ("private_nonprofit", "np"), ("private_for_profit", "fp")):
            self.assertEqual(n[key], sum(1 for p in ps if p["c"] == c), key)
        self.assertEqual(self.doc["vintage"], str(n["year"]))
        self.assertLessEqual(n["fall_year"], n["year"])

    def test_each_municipio_has_its_census_code_and_ids_are_unique(self):
        code = codes()
        for p in self.props:
            self.assertEqual(p["geoid"], code[p["municipio"]], p["id"])
        self.assertEqual(len({p["id"] for p in self.props}), len(self.props))

    def test_the_largest_campus_is_first(self):
        s = [p.get("students") or 0 for p in self.props]
        self.assertEqual(s, sorted(s, reverse=True))

    def test_the_kept_columns_hold_no_contact(self):
        for k, cols in M.KEEP.items():
            for c in cols:
                self.assertIsNone(CONTACT.search(c.replace("inst_name", "").replace("inst_system_name", "")), f"{k}: {c}")


def row(**kw):
    return {"unitid": 1, "inst_name": "Colegio de Prueba", "county_fips": 72127, "latitude": 18.44, "longitude": -66.06, "sector": 1, "inst_control": 1, "institution_level": 4,
            "degree_granting": 1, "currently_active_ipeds": 1, "inst_system_name": "Sistema de Prueba", **kw}


class Assemble(unittest.TestCase):
    def test_offices_and_inactive_campuses_are_left_out_and_students_are_added(self):
        src = {"year": 2025, "fall_year": 2024, "read": "2026-12-14",
               "directory": [row(), row(unitid=2, sector=0), row(unitid=3, currently_active_ipeds=2), row(unitid=4, inst_control=3, institution_level=1, degree_granting=2, inst_system_name="-2")],
               "fall": [{"unitid": 1, "level_of_study": 1, "enrollment_fall": 900}, {"unitid": 1, "level_of_study": 2, "enrollment_fall": 100}, {"unitid": 4, "level_of_study": 1, "enrollment_fall": 30},
                        {"unitid": 1, "level_of_study": 1, "enrollment_fall": None}]}
        floor, M.FLOOR = M.FLOOR, 1
        try:
            doc = M.assemble(src)
        finally:
            M.FLOOR = floor
        ps = [f["properties"] for f in doc["features"]]
        self.assertEqual([(p["id"], p["students"], p["c"], p["lv"]) for p in ps], [("1", 1000, "pub", 4), ("4", 30, "fp", 1)])
        self.assertEqual(ps[0]["system"], "Sistema de Prueba")
        self.assertTrue(ps[0]["deg"])
        self.assertNotIn("deg", ps[1])
        self.assertNotIn("system", ps[1])
        n = doc["notes"]
        self.assertEqual((n["campuses"], n["students"], n["not_drawn_administrative_office"], n["not_drawn_not_active"], n["fall_year"]), (2, 1030, 1, 1, 2024))

    def test_it_stops_on_a_code_it_does_not_know(self):
        with self.assertRaises(SystemExit):
            M.assemble({"year": 2025, "fall_year": 2024, "directory": [row(inst_control=9)], "fall": []})


if __name__ == "__main__":
    unittest.main()
