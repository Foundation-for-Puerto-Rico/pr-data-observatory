"""Tests for private_schools.py (private schools in E-Rate requests; docs/private-schools.md): the published file holds only its documented fields, agrees with its
notes and names no small or sensitive school, and the rules on a few made-up rows."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import places_privacy as pp  # noqa: E402
import places_refresh as pr  # noqa: E402
import private_schools as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
FIELDS = {"name", "type", "municipio", "geoid", "students", "prek", "year", "id", "by", "lic"}


class PublishedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "private_schools.geojson").read_text(encoding="utf-8"))
        cls.props = [f["properties"] for f in cls.doc["features"]]

    def test_only_the_documented_fields_and_no_contact(self):
        for p in self.props:
            self.assertLessEqual(set(p), FIELDS, p["id"])
            self.assertIn(p["lic"], pr.LICENCES)
            self.assertIn(p["year"], self.doc["notes"]["funding_years"])
            self.assertIsNone(re.search(r"\d{3}[ .-]\d{4}|@|www", p["name"]), p["id"])
        self.assertEqual(len({p["id"] for p in self.props}), len(self.props))

    def test_small_and_sensitive_schools_are_not_named(self):
        for p in self.props:
            n = pp.norm(p["name"])
            self.assertTrue(M.SMALL <= p.get("students", M.SMALL) <= M.MOST, p["id"])
            self.assertFalse(pp.SENSITIVE.search(n) or pp.CARE_HOME_FIRST.search(n), p["id"])

    def test_the_notes_are_the_counts(self):
        n = self.doc["notes"]
        self.assertEqual(n["drawn"], len(self.props))
        self.assertEqual(n["schools"], n["drawn"] + n.get("no_municipio", 0) + sum(v for k, v in n.items() if k.startswith("not_drawn_")))
        self.assertEqual(n["registered"], n["schools"] + n["no_request_in_the_newest_years"] + n.get("charter_left_out", 0))
        self.assertEqual(sum(v[0] for v in n["by_municipio"].values()), n["schools"] - n.get("no_municipio", 0))
        for m, (total, drawn) in n["by_municipio"].items():
            self.assertEqual(drawn, sum(1 for p in self.props if p["municipio"] == m), m)
            self.assertLessEqual(drawn, total)

    def test_the_license_texts_are_published(self):
        n = self.doc["notes"]
        self.assertTrue((DATA.parent / n["notice"]).exists())
        self.assertIn("private_schools.geojson", (DATA.parent / n["notice"]).read_text(encoding="utf-8"))


def school(i, name, **kw):
    return {"entity_number": i, "entity_name": name, "status": "Active", "physical_city": "Ponce", "physical_state": "PR", "latitude": "18.0100", "longitude": "-66.6100",
            "private_school": "Yes", "number_of_full_time_students": "120", **kw}


def place(name, lon=-66.61, lat=18.01, conf=.9):
    return [name, lon, lat, "meta", "CDLA-Permissive-2.0", conf]


class Rules(unittest.TestCase):
    def run_on(self, entities, places, last=None):
        floor, M.FLOOR = M.FLOOR, 1
        try:
            return M.assemble({"read": "2026-12-15", "entities": entities, "last_request": {"0": 2026, **{e["entity_number"]: 2026 for e in entities}, **(last or {})}},
                              {"release": "r", "accessed": "d", "places": places})[0]
        finally:
            M.FLOOR = floor

    def test_a_name_matches_without_accents_legal_forms_or_the_municipio(self):
        self.assertEqual(M.key("Colegio Ejemplo, Inc."), M.key("COLEGIO EJEMPLO"))
        self.assertEqual(M.key("Academia Sta. María - Ponce", "Ponce"), M.key("Academia Santa Maria", "Ponce"))
        self.assertNotEqual(M.key("Elite Academy"), M.key("Noise Academy"))
        self.assertNotEqual(M.key("Colegio San José"), M.key("Academia San José"))

    def test_the_point_is_the_place_not_usacs(self):
        d = self.run_on([school("1", "Colegio Ejemplo", latitude="18.0500")], [place("Colegio Ejemplo, Ponce")])
        self.assertEqual(d["features"][0]["geometry"]["coordinates"], [-66.61, 18.01])

    def test_places_apart_need_usacs_point(self):
        two = [place("Colegio Ejemplo", conf=.6), place("Colegio Ejemplo", lon=-66.58)]
        self.assertEqual(self.run_on([school("1", "Colegio Ejemplo")], two)["features"][0]["geometry"]["coordinates"][0], -66.61)
        self.assertEqual(self.run_on([school("1", "Colegio Ejemplo", longitude="-66.63")], two)["notes"]["not_drawn_places_of_the_name_apart"], 1)

    def test_who_is_counted_and_who_is_left_out(self):
        es = [school("1", "Colegio Uno", number_of_full_time_students="9"), school("2", "Colegio Dos", juvenile_justice="Yes"), school("3", "Hogar Escuela Tres"),
              school("4", "Colegio Cuatro"), school("5", "Colegio Cinco", charter_school="Yes"), school("6", "Colegio Seis"), school("7", "Colegio Siete", number_of_full_time_students="90000")]
        d = self.run_on(es, [place(e["entity_name"], lon=-66.61 + i / 1000) for i, e in enumerate(es) if e["entity_number"] != "6"], {"4": 2024})
        n = d["notes"]
        self.assertEqual([f["properties"]["id"] for f in d["features"]], ["7"])
        self.assertNotIn("students", d["features"][0]["properties"])
        self.assertEqual((n["schools"], n["charter_left_out"], n["no_request_in_the_newest_years"]), (5, 1, 1))
        self.assertEqual((n["not_drawn_fewer_than_10_students"], n["not_drawn_sensitive"], n["not_drawn_no_place_of_the_name"]), (1, 2, 1))
        self.assertEqual(n["by_municipio"], {"Ponce": [5, 1]})

    def test_the_file_is_what_the_cache_gives(self):
        if not all((M.CACHE / f).exists() for f in ("usac.json", "overture.json")):
            self.skipTest("no cache")
        self.assertEqual(M.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
