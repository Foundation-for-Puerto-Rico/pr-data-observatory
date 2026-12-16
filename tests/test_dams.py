"""Tests for dams.py (the dams of the US Army Corps of Engineers' National Inventory of Dams; docs/dams.md): the published file agrees with itself and
publishes no owner's name, and the build from a few made-up NID rows (conditions, the municipio, dates, numbers, the names, the floor)."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dams as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
FIELDS = {"name", "nid", "municipio", "geoid", "river", "year", "h", "s", "purpose", "purposes", "owner", "c", "cd", "insp", "eap", "hz"}
OWNER_TYPES = {"Federal", "State", "Local Government", "Public Utility", "Private", "Not Listed", ""}


def published():
    return json.loads((DATA / "dams.geojson").read_text(encoding="utf-8"))


class PublishedFile(unittest.TestCase):
    def setUp(self):
        self.doc = published()
        self.props = [f["properties"] for f in self.doc["features"]]

    def test_only_the_documented_fields_and_no_owner_name(self):
        for p in self.props:
            self.assertEqual(set(p), FIELDS, p["nid"])
            self.assertIn(p["owner"], OWNER_TYPES, f"{p['nid']}: the owner is a type, never a name")

    def test_each_municipio_has_its_census_code_and_the_file_its_date(self):
        """Data standards (decision 135): the Census code beside the name, and the date of the data in as_of."""
        mfc = json.loads((M.OUT / "municipios.geojson").read_text(encoding="utf-8"))
        code = {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}
        for p in self.props:
            self.assertEqual(p["geoid"], code[p["municipio"]], p["nid"])
        self.assertEqual(self.doc["as_of"], self.doc["vintage"])

    def test_the_notes_are_the_counts_of_the_features(self):
        n, ps = self.doc["notes"], self.props
        self.assertEqual(n["dams"], len(ps))
        self.assertGreaterEqual(n["dams"], M.FLOOR)
        for key, code in (("satisfactory", "S"), ("fair", "F"), ("poor", "P"), ("unsatisfactory", "U"), ("not_rated", "N")):
            self.assertEqual(n[key], sum(1 for p in ps if p["c"] == code), key)
        self.assertEqual(n["high_hazard"], sum(1 for p in ps if p["hz"] == "High"))
        self.assertEqual(n["with_eap"], sum(1 for p in ps if p["eap"] == "Yes"))

    def test_codes_dates_and_places(self):
        munis = {f["properties"]["municipality"] for f in json.loads((DATA / "municipios.geojson").read_text(encoding="utf-8"))["features"]}
        for p in self.props:
            self.assertIn(p["c"], set(M.CONDITION.values()), p["nid"])
            self.assertIn(p["municipio"], munis, p["nid"])
            for k in ("cd", "insp"):
                self.assertRegex(p[k], r"^(\d{4}-\d{2}-\d{2})?$", f"{p['nid']} {k}")
            self.assertTrue(p["nid"].startswith("PR"), p["nid"])
        self.assertEqual(len({p["nid"] for p in self.props}), len(self.props))

    def test_names_keep_roman_numerals_upper_case(self):
        for p in self.props:
            self.assertNotRegex(p["name"], r"\b(Ii|Iii|Iv|Vi|Vii|Viii|Ix)\b", p["nid"])


class Tidy(unittest.TestCase):
    def test_roman_numerals_and_broken_spaces(self):
        self.assertEqual(M.tidy("Comerio Ii Dam"), "Comerio II Dam")
        self.assertEqual(M.tidy("Ana Maria V  Dam"), "Ana Maria V Dam")
        self.assertEqual(M.tidy("Vivi Dam"), "Vivi Dam")
        self.assertEqual(M.tidy(None), "")

    def test_mdy_and_num(self):
        self.assertEqual(M.mdy("09/03/2020"), "2020-09-03")
        self.assertEqual(M.mdy(""), "")
        self.assertEqual(M.num("1,234"), 1234)
        self.assertEqual(M.num("12.5"), 12.5)
        self.assertIsNone(M.num(""))


def row(nid, cond="Satisfactory", lon=-66.75, lat=18.20, county="Adjuntas", name="Test Ii Dam"):
    return {"NID ID": nid, "Dam Name": name, "Longitude": str(lon), "Latitude": str(lat), "County": county, "River or Stream Name": "Rio Test",
            "Year Completed": "1950", "NID Height (Ft)": "100", "NID Storage (Acre-Ft)": "1,000", "Primary Purpose": "Hydroelectric",
            "Purposes": "Hydroelectric;Irrigation", "Primary Owner Type": "Public Utility", "Condition Assessment": cond,
            "Condition Assessment Date": "09/03/2020", "Last Inspection Date": "", "EAP Prepared": "Yes", "Hazard Potential Classification": "High"}


def nid(rows):
    return {"updated": "2026-12-09", "read": "2026-12-10", "rows": rows}


class Build(unittest.TestCase):
    def test_conditions_municipio_and_fields(self):
        with mock.patch.object(M, "FLOOR", 1):
            out = M.assemble(nid([row("PR00001", "Poor"), row("PR00002", "Not Rated"), row("PR00003", "")]))
        ps = [f["properties"] for f in out["features"]]
        self.assertEqual([p["c"] for p in ps], ["P", "N", "N"])
        self.assertEqual({p["municipio"] for p in ps}, {"Adjuntas"})
        self.assertEqual(ps[0]["name"], "Test II Dam")
        self.assertEqual((ps[0]["s"], ps[0]["cd"], ps[0]["insp"]), (1000, "2020-09-03", ""))
        self.assertEqual((out["notes"]["poor"], out["notes"]["not_rated"], out["notes"]["high_hazard"]), (1, 2, 3))

    def test_an_unknown_condition_stops_the_build(self):
        with mock.patch.object(M, "FLOOR", 1), self.assertRaises(SystemExit):
            M.assemble(nid([row("PR00001", "Excellent")]))

    def test_too_few_dams_stop_the_build(self):
        with self.assertRaises(SystemExit):
            M.assemble(nid([row("PR00001")]))


class MapWiring(unittest.TestCase):
    def test_the_2d_checkbox_and_the_3d_view_draw_the_layer(self):
        """The 2D map turns a facility layer on from its list of keys in app.js; without 'dams' there the checkbox drew nothing (fixed 2026-12-14)."""
        site = M.ROOT / "site" / "js"
        app = (site / "app.js").read_text(encoding="utf-8")
        keys = app[app.index("['oz', 'nmtctracts', 'qct', 'munimoney', 'femahomes', 'habitat'"):app.index("];\nFAC_KEYS.forEach(k => { $('#' + LAYER_KEYS[k]).onchange")]
        self.assertIn("'dams'", keys)
        self.assertIn("dams: 'lyDams'", app)
        self.assertIn("dams: 'lyDams'", (site / "twin3d.js").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
