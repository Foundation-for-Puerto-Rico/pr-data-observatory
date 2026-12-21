"""Tests for the point layers of roadmap DX-4 (docs/dx4-point-layers.md): tide_gauges.py, antenna_towers.py and wind_turbines.py.

Each published file holds only its documented fields, gives every point its municipio and the municipio's Census code, and agrees with its notes;
the antenna towers publish nothing of the FCC's contact data; and each build works on a few made-up source rows (the municipio, the classes, the floor)."""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import antenna_towers as AT  # noqa: E402
import tide_gauges as TG  # noqa: E402
import wind_turbines as WT  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
FIELDS = {
    "tide_gauges.geojson": {"id", "name", "municipio", "geoid", "k", "est"},
    "antenna_towers.geojson": {"reg", "municipio", "geoid", "type", "code", "h", "elev", "built"},
    "wind_turbines.geojson": {"id", "project", "municipio", "geoid", "year", "kw", "hh", "rd", "th", "maker", "model", "ptn", "pmw", "loc", "img", "retro", "retro_yr"},
}


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def codes():
    mfc = json.loads((DATA / "municipios.geojson").read_text(encoding="utf-8"))
    return {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}


class PublishedFiles(unittest.TestCase):
    def test_only_the_documented_fields_and_the_census_code_of_each_municipio(self):
        code = codes()
        for name, fields in FIELDS.items():
            doc = load(name)
            self.assertEqual(doc["as_of"], doc["vintage"], name)
            for f in doc["features"]:
                p = f["properties"]
                self.assertEqual(set(p), fields, name)
                self.assertEqual(p["geoid"], code[p["municipio"]], name)
                lon, lat = f["geometry"]["coordinates"]
                # 17.5: one registered tower (1011427, Ponce) stands at 17.654 N in the FCC's file, about 25 km out to sea; it is published as the FCC gives it
                self.assertTrue(-68.1 < lon < -65.1 and 17.5 < lat < 18.6, f"{name}: a point outside Puerto Rico's box")

    def test_the_notes_are_the_counts_of_the_features(self):
        t = load("tide_gauges.geojson")
        self.assertEqual(t["notes"]["stations"], len(t["features"]))
        self.assertEqual(t["notes"]["tidal"], sum(1 for f in t["features"] if f["properties"]["k"] == "T"))
        a = load("antenna_towers.geojson")
        self.assertEqual(a["notes"]["structures"], len(a["features"]))
        self.assertEqual(a["notes"]["by_type"], {k: Counter(f["properties"]["type"] for f in a["features"]).get(k, 0) for k in AT.CLASSES})
        self.assertEqual(sum(a["notes"]["by_municipio"].values()), len(a["features"]))
        w = load("wind_turbines.geojson")
        self.assertEqual(w["notes"]["turbines"], len(w["features"]))
        self.assertEqual(sum(p["turbines"] for p in w["notes"]["by_project"]), len(w["features"]))

    def test_the_antenna_towers_publish_no_contact_data(self):
        text = (DATA / "antenna_towers.geojson").read_text(encoding="utf-8")
        self.assertNotIn("@", text, "an email address")
        for f in load("antenna_towers.geojson")["features"]:
            self.assertIn(f["properties"]["type"], AT.CLASSES)


MUNIS = {"type": "FeatureCollection", "features": [
    {"type": "Feature", "properties": {"municipality": "Uno", "GEOID": "72001"}, "geometry": {"type": "Polygon", "coordinates": [[[-67, 18], [-66, 18], [-66, 18.5], [-67, 18.5], [-67, 18]]]}},
    {"type": "Feature", "properties": {"municipality": "Dos", "GEOID": "72003"}, "geometry": {"type": "Polygon", "coordinates": [[[-66, 18], [-65.5, 18], [-65.5, 18.5], [-66, 18.5], [-66, 18]]]}}]}


class Builds(unittest.TestCase):
    def setUp(self):
        real = Path.read_text
        self.patch = mock.patch.object(Path, "read_text", lambda p, *a, **k: json.dumps(MUNIS) if p.name == "municipios.geojson" else real(p, *a, **k))
        self.patch.start()

    def tearDown(self):
        self.patch.stop()

    def test_tide_gauges_place_a_gauge_at_sea_in_the_nearest_municipio(self):
        st = [{"id": str(9750000 + i), "name": f"S {i}", "lat": 18.2, "lng": -66.5, "tidal": i % 2 == 0, "details": {"established": "1962-03-04 00:00:00"}} for i in range(TG.FLOOR)]
        st[0].update(lat=17.9, lng=-65.7)   # off the coast of Dos
        doc = TG.assemble({"read": "2026-12-19", "stations": st})
        ps = [f["properties"] for f in doc["features"]]
        self.assertEqual(ps[0]["municipio"], "Dos")
        self.assertEqual({p["k"] for p in ps}, {"T", "W"})
        self.assertEqual(doc["notes"]["off_the_outlines"], 1)
        with self.assertRaises(SystemExit):
            TG.assemble({"read": "2026-12-19", "stations": st[:TG.FLOOR - 1]})

    def test_antenna_towers_keep_constructed_current_structures_and_group_the_codes(self):
        def ra(reg, status="C", flag="C", code="MTOWER", gone=""):
            r = [""] * 45
            r[3], r[8], r[12], r[13], r[15], r[25], r[26], r[29], r[30], r[32] = reg, status, "05/01/2001", gone, flag, "PR", "72001", "100.5", "45.2", code
            return r
        rows = [ra(str(i), code=c) for i, c in enumerate(["MTOWER", "LTOWER", "GTOWER", "TOWER", "BANT", "2TA1", "POLE"] * 80)]
        rows += [ra("9001", status="G"), ra("9002", flag="A"), ra("9003", gone="01/01/2020")]
        co = [["CO", "REG", "", r[3], "", "T", "18", "15", "0.0", "N", "", "66", "30", "0.0", "W", ""] for r in rows]
        doc = AT.assemble({"made": "2026-12-13", "read": "2026-12-19", "ra": rows, "co": co})
        self.assertEqual(len(doc["features"]), 560, "granted, archived and dismantled structures are left out")
        self.assertEqual(doc["notes"]["by_type"], {"monopole": 80, "lattice": 80, "guyed": 80, "tower": 80, "building": 80, "other": 160})
        p = doc["features"][0]["properties"]
        self.assertEqual((p["municipio"], p["geoid"], p["h"], p["elev"], p["built"]), ("Uno", "72001", 45.2, 100.5, 2001))
        with self.assertRaises(SystemExit):
            AT.assemble({"made": "2026-12-13", "read": "2026-12-19", "ra": rows[:AT.FLOOR - 1], "co": co})

    def test_wind_turbines_blank_an_unknown_project(self):
        rows = [{"case_id": i, "p_name": "Parque" if i else "unknown San Juan Municipio", "xlong": -65.8, "ylat": 18.2, "t_cap": 2300, "p_cap": 101.2, "p_tnum": 44,
                 "t_img_date": "8/14/2017", "t_retrofit": 0} for i in range(WT.FLOOR)]
        doc = WT.assemble({"read": "2026-12-19", "rows": rows})
        ps = [f["properties"] for f in doc["features"]]
        self.assertEqual(ps[0]["project"], "")
        self.assertEqual(ps[1]["project"], "Parque")
        self.assertEqual((ps[1]["municipio"], ps[1]["img"]), ("Dos", "2017-08-14"))
        with self.assertRaises(SystemExit):
            WT.assemble({"read": "2026-12-19", "rows": rows[:WT.FLOOR - 1]})


if __name__ == "__main__":
    unittest.main()
