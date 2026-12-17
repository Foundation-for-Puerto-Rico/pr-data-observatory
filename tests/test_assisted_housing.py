"""Tests for assisted_housing.py (buildings with a HUD rent subsidy and USDA rural rental projects; docs/assisted-housing.md): the published file
agrees with itself, draws no housing for older adults or people with disabilities and no approximate HUD point, keeps no contact column, and the
rules on a few made-up rows."""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import assisted_housing as M  # noqa: E402
import facilities as fa  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
CONTACT = re.compile(r"phone|tel|fax|mail|address|street|addr|zip|contact|manager|mgmt|agent|owner|borrower|chief|admin|title|url|web|ein|duns|tax", re.I)


def published(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def codes():
    return {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in published("municipios.geojson")["features"]}

FIELDS = {"name", "type", "p", "municipio", "geoid", "units", "assisted", "farm", "since", "id"}


class PublishedFile(unittest.TestCase):
    def setUp(self):
        self.doc = published("assisted_housing.geojson")
        self.props = [f["properties"] for f in self.doc["features"]]

    def test_only_the_documented_fields(self):
        for p in self.props:
            self.assertLessEqual(set(p), FIELDS, p["id"])
            self.assertIn(p["p"], ("hud", "usda"))
            self.assertEqual(p["type"], M.TYPES[p["p"]])

    def test_the_notes_are_the_counts(self):
        n = self.doc["notes"]
        for k in ("hud", "usda"):
            s = n[k]
            self.assertEqual(s["drawn"], sum(1 for p in self.props if p["p"] == k), k)
            self.assertEqual(s["properties"], s["drawn"] + sum(v for key, v in s.items() if key.startswith("not_drawn_")), k)
            self.assertGreaterEqual(s["properties"], M.FLOORS[k])
            self.assertGreaterEqual(s["units"], s["assisted_units"])
        self.assertEqual(n["drawn"], len(self.props))
        self.assertEqual(n["hud"]["not_drawn_sensitive"], n["hud"]["for_older_adults"] + n["hud"]["for_people_with_disabilities"])

    def test_each_municipio_has_its_census_code(self):
        code = codes()
        for p in self.props:
            self.assertEqual(p["geoid"], code[p["municipio"]], p["id"])
        self.assertEqual(len({(p["p"], p["id"]) for p in self.props}), len(self.props))

    def test_no_name_says_it_is_housing_for_older_adults_or_a_care_home(self):
        for p in self.props:
            self.assertFalse(fa.lihtc_care_name(p["name"]), p["name"])
            self.assertNotRegex(p["name"], r"(?i)\b(elderly|egida|égida|c/o)\b", p["name"])

    def test_the_kept_columns_hold_no_contact(self):
        for k, cols in M.KEEP.items():
            for c in cols:
                if c in ("PROPERTY_NAME_TEXT", "Project_Name"):
                    continue
                self.assertIsNone(CONTACT.search(c), f"{k}: {c}")


def hud(**kw):
    return {"PROPERTY_ID": "1", "PROPERTY_NAME_TEXT": "VILLA PRUEBA", "TOTAL_UNIT_COUNT": 50, "TOTAL_ASSISTED_UNIT_COUNT": 40, "CLIENT_GROUP_TYPE": "Family", "STATE2KX": "72",
            "CNTY2KX": "127", "LVL2KX": "R", "lon": -66.06, "lat": 18.44, **kw}


def usda(**kw):
    return {"Project_Mfis_Id_Key": "9", "Project_Name": "JARDINES DE PRUEBA C/O ALGUIEN", "City": "SAN JUAN", "State_Abbreviation": "PR", "Project_Size": "20", "Rental_Code": "FA",
            "Labor_Housing_Type": "0", "Rental_Assistance_Units": "18", "Date_Of_Operation": "43522", "Latitude": "18.44", "Longitude": "-66.06", **kw}


class Rules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.M = fa.Munis()

    def test_hud_draws_only_family_housing_placed_at_the_building(self):
        rows = [hud(), hud(PROPERTY_ID="2", CLIENT_GROUP_TYPE="Elderly"), hud(PROPERTY_ID="3", CLIENT_GROUP_TYPE="Disabled"), hud(PROPERTY_ID="4", LVL2KX="T"),
                hud(PROPERTY_ID="5", LVL2KX="4"), hud(PROPERTY_ID="6", lon=-67.14, lat=18.20)]
        feats, n = M.hud_layer({"rows": rows, "vintage": "2026-09"}, self.M)
        self.assertEqual([f["properties"]["id"] for f in feats], ["1", "5"])
        self.assertEqual((n["not_drawn_sensitive"], n["not_drawn_approximate_location"], n["not_drawn_point_outside_its_municipio"]), (2, 1, 1))
        self.assertEqual((n["properties"], n["units"], n["assisted_units"]), (6, 300, 240))
        p = feats[0]["properties"]
        self.assertEqual((p["name"], p["municipio"], p["geoid"], p["units"], p["assisted"]), ("Villa Prueba", "San Juan", "72127", 50, 40))

    def test_hud_stops_on_a_client_group_it_does_not_know(self):
        with self.assertRaises(SystemExit):
            M.hud_layer({"rows": [hud(CLIENT_GROUP_TYPE="Other")], "vintage": "x"}, self.M)

    def test_usda_keeps_the_point_only_in_its_municipio(self):
        rows = [usda(), usda(Project_Mfis_Id_Key="8", Rental_Code="EL"), usda(Project_Mfis_Id_Key="7", Latitude="", Longitude=""),
                usda(Project_Mfis_Id_Key="6", Latitude="18.20", Longitude="-67.14"), usda(Project_Mfis_Id_Key="5", Labor_Housing_Type="2")]
        feats, n = M.usda_layer({"rows": rows, "vintage": "2026-11-17"}, self.M)
        self.assertEqual([f["properties"]["id"] for f in feats], ["9", "5"])
        self.assertEqual((n["not_drawn_sensitive"], n["not_drawn_no_point"], n["not_drawn_point_outside_its_municipio"], n["farm_labor_housing"]), (1, 1, 1, 1))
        p = feats[0]["properties"]
        self.assertEqual((p["name"], p["since"], p["units"], p["assisted"]), ("Jardines de Prueba", 2019, 20, 18))
        self.assertNotIn("farm", p)
        self.assertTrue(feats[1]["properties"]["farm"])


if __name__ == "__main__":
    unittest.main()
