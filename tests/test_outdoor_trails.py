"""Hiking trails (outdoor_trails.py): the published file and the rules of the build."""
import json
import unittest
from pathlib import Path

import outdoor_trails as T

ROOT = Path(__file__).resolve().parent.parent
DOC = json.loads((ROOT / "site" / "data" / "outdoor_trails.geojson").read_text(encoding="utf-8"))
P = [f["properties"] for f in DOC["features"]]
SPOTS = json.loads((ROOT / "site" / "data" / "outdoor_spots.geojson").read_text(encoding="utf-8"))


def way(i, name, pts, **tags):
    return {"type": "way", "id": i, "tags": {"highway": "path", "name": name, **tags}, "geometry": [{"lon": x, "lat": y} for x, y in pts]}


LONG = [(-66.0, 18.0), (-66.0, 18.002), (-66.0, 18.004)]   # about 440 m


class Rules(unittest.TestCase):
    def test_a_private_or_closed_path_is_left_out(self):
        rows = T.osm_of([way(1, "Vereda Abierta", LONG), way(2, "Vereda Privada", LONG, access="private"), way(3, "Vereda Cerrada", LONG, access="no")])
        self.assertEqual([r["name"] for r in rows], ["Vereda Abierta"])

    def test_a_street_or_an_imported_road_is_not_a_trail(self):
        rows = T.osm_of([way(1, "Calle 8", LONG), way(2, "Callejón Blanco", LONG), way(3, "Harbour Drive", LONG), way(4, "Camino Viejo", LONG, **{"tiger:cfcc": "A41"})])
        self.assertEqual(rows, [])

    def test_a_doorway_is_not_a_trail(self):
        self.assertEqual(T.osm_of([way(1, "Vereda Corta", [(-66.0, 18.0), (-66.0, 18.0003)])]), [])

    def test_a_path_inside_a_route_is_drawn_once(self):
        rel = {"type": "relation", "id": 9, "tags": {"route": "hiking", "name": "Ruta Larga"}, "members": [{"type": "way", "ref": 1, "geometry": [{"lon": x, "lat": y} for x, y in LONG]}]}
        rows = T.osm_of([rel, way(1, "Vereda Dentro", LONG)])
        self.assertEqual([(r["kind"], r["name"]) for r in rows], [("route", "Ruta Larga")])

    def test_one_trail_number_is_one_trail(self):
        f = lambda no, mi, pts: {"properties": {"trail_no": no, "trail_name": "MT BRITTON TRAIL", "trail_type": "TERRA", "gis_miles": mi, "trail_class": "4", "trail_surface": "ASPHALT"},
                                 "geometry": {"type": "LineString", "coordinates": pts}}
        rows = T.usfs_of([f("16", 0.6, LONG), f("16", 0.2, LONG)])
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0]["mi"], 0.8)
        self.assertEqual(len(rows[0]["lines"]), 2)


class PublishedFile(unittest.TestCase):
    def test_every_line_names_its_source(self):
        self.assertEqual(len({p["id"] for p in P}), len(P))
        for f in DOC["features"]:
            p = f["properties"]
            self.assertIn(p["s"], (1, 2))
            self.assertTrue(p["name"] and p["geoid"].startswith("72") and len(p["geoid"]) == 5, p)
            self.assertIn(f["geometry"]["type"], ("LineString", "MultiLineString"))
            self.assertGreater(p["km"], 0, p)
            self.assertTrue(p["id"].startswith("usfs/" if p["s"] == 1 else ("relation/", "way/")), p)

    def test_lines_are_in_puerto_rico(self):
        for f in DOC["features"]:
            g = f["geometry"]
            for l in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
                for lon, lat in l:
                    self.assertTrue(-68.0 < lon < -65.1 and 17.6 < lat < 18.6, f["properties"]["name"])

    def test_the_forest_service_length_is_the_agency_s_figure(self):
        for p in (p for p in P if p["s"] == 1):
            self.assertAlmostEqual(p["km"], round(p["mi"] * 1.609344, 2), places=2)
            self.assertEqual(p["municipio"] in ("Río Grande", "Luquillo", "Naguabo", "Ceiba", "Fajardo", "Canóvanas", "Las Piedras", "Juncos"), True, p)   # the municipios of El Yunque

    def test_no_closed_or_private_line(self):
        self.assertFalse([p for p in P if p.get("access") in T.CLOSED])
        self.assertFalse([p["name"] for p in P if p["s"] == 2 and p["kind"] == "path" and T.STREET.search(p["name"])])

    def test_the_notes_count_the_file(self):
        n = DOC["notes"]
        self.assertEqual(n["trails"], len(P))
        self.assertEqual(n["usfs"], sum(1 for p in P if p["s"] == 1))
        self.assertEqual(n["osm"], sum(1 for p in P if p["s"] == 2))
        self.assertEqual(n["osm_routes"] + n["osm_paths"], n["osm"])
        self.assertEqual(n["usfs_in_osm"], sum(1 for p in P if p["s"] == 1 and p["osm"]))
        self.assertEqual(n["municipios"], len({p["geoid"] for p in P}))

    def test_a_spot_names_a_trail_only_when_it_is_close(self):
        names = {p["name"] for p in P}
        S = [f["properties"] for f in SPOTS["features"]]
        self.assertEqual(SPOTS["notes"]["trail_matched"], sum(1 for p in S if p["trail"]))
        for p in S:
            if p["trail"]:
                self.assertIn(p["trail"], names)
                self.assertLessEqual(p["trail_m"], SPOTS["notes"]["trail_within_m"])
            else:
                self.assertIsNone(p["trail_m"])

    def test_a_photo_is_a_reviewed_file_with_its_credit(self):
        import outdoor_spots as O
        reg = json.loads((ROOT / "outdoor_src" / "photos.json").read_text(encoding="utf-8"))["photos"]
        shown = {"spot:" + p["id"]: p for p in (f["properties"] for f in SPOTS["features"]) if p.get("photo")}
        shown.update({"trail:" + p["id"]: p for p in P if p.get("photo")})
        self.assertEqual(set(shown), set(reg))   # every photo of the register is shown, and nothing else
        for key, p in shown.items():
            r = reg[key]
            self.assertIn(r["licence"], O.PHOTO_LICENCES, key)
            self.assertTrue(r["names"] and r["shows"] and r["seen"] and r["by"] and r["title"], key)
            self.assertEqual(p["photo_title"], r["title"], key)   # the 2.0 and 3.0 licenses ask for the title of the work   # the file's own words, what the reviewer saw, the day, the credit
            self.assertTrue(p["photo_page"].startswith("https://commons.wikimedia.org/wiki/File:"), key)
            self.assertTrue(p["photo"].startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")), key)
            self.assertEqual((p["photo_by"], p["photo_lic"]), (r["by"], r["licence"]), key)
        self.assertEqual(SPOTS["notes"]["photos"], sum(1 for k in shown if k.startswith("spot:")))
        self.assertEqual(DOC["notes"]["photos"], sum(1 for k in shown if k.startswith("trail:")))

    def test_a_photo_of_no_place_or_of_another_license_stops_the_build(self):
        import outdoor_spots as O
        import tempfile
        ok = {"page": "https://commons.wikimedia.org/wiki/File:X.jpg", "thumb": "https://upload.wikimedia.org/x/500px-X.jpg", "w": 500, "h": 300, "by": "A", "title": "X", "licence": "CC BY-SA 4.0", "names": "X", "seen": "2026-12-31"}
        keep = O.PHOTOS
        try:
            with tempfile.TemporaryDirectory() as d:
                O.PHOTOS = Path(d) / "photos.json"
                for bad in ({"spot:9": ok}, {"spot:1": {**ok, "licence": "CC BY-NC 2.0"}}, {"spot:1": {**ok, "thumb": "https://example.org/x.jpg"}}, {"spot:1": {**ok, "by": ""}}, {"spot:1": {**ok, "names": ""}}, {"spot:1": {**ok, "title": ""}}):
                    O.PHOTOS.write_text(json.dumps({"photos": bad}), encoding="utf-8")
                    with self.assertRaises(SystemExit):
                        O.photos("spot:", {"1"})
                O.PHOTOS.write_text(json.dumps({"photos": {"spot:1": ok, "trail:usfs/2": ok}}), encoding="utf-8")
                self.assertEqual(list(O.photos("spot:", {"1"})), ["1"])
        finally:
            O.PHOTOS = keep

    def test_the_popup_credits_the_photo(self):
        js = (ROOT / "site" / "js" / "core" / "facilities.js").read_text(encoding="utf-8")
        self.assertIn("p.photo_by", js)
        self.assertIn("p.photo_title", js)
        self.assertIn("p.photo_lic_url", js)
        self.assertIn("It shows the place on another day, not how it is today.", js)

    def test_the_popup_says_what_a_line_is_not(self):
        js = (ROOT / "site" / "js" / "core" / "facilities.js").read_text(encoding="utf-8")
        self.assertIn("A line does not show that a trail is open, maintained, legal to enter or safe.", js)

    def test_the_layer_is_off_by_default(self):
        for page in ("index.html", "3d.html"):
            html = (ROOT / "site" / page).read_text(encoding="utf-8")
            self.assertIn('<input type="checkbox" id="lyTrails">', html)


if __name__ == "__main__":
    unittest.main()
