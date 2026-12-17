"""Tests for library_points.py (where the public libraries stand; docs/library-points.md): the published file agrees with its notes and its licenses and names no
sensitive place, and the rules on a few made-up rows."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import library_points as L  # noqa: E402
import places_privacy as pp  # noqa: E402
import places_refresh as pr  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


class PublishedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "libraries.geojson").read_text(encoding="utf-8"))
        cls.props = [f["properties"] for f in cls.doc["features"]]

    def test_the_notes_are_the_counts(self):
        n = self.doc["notes"]
        self.assertEqual(n["drawn"], len(self.props))
        self.assertEqual(n["libraries"], n["drawn"] + sum(v for k, v in n.items() if k.startswith("not_drawn_")))
        self.assertEqual(sum(v[0] for v in n["by_municipio"].values()), n["libraries"])
        for m, (total, drawn) in n["by_municipio"].items():
            self.assertEqual(drawn, sum(1 for p in self.props if p["municipio"] == m), m)
            self.assertLessEqual(drawn, total)
        s = json.loads((DATA / "facility_series.json").read_text(encoding="utf-8"))
        v = next(v for v in s["vars"] if v["key"] == "libraries")
        self.assertEqual(list(v["years"].values())[0][-1], n["libraries"], "the count of the dataset is the count of the layer's notes")

    def test_every_point_names_its_contributor_and_license(self):
        for p in self.props:
            self.assertIn(p["lic"], pr.LICENCES)
            self.assertTrue(p["by"])
        self.assertEqual(len({p["id"] for p in self.props}), len(self.props))
        notice = DATA.parent / self.doc["notes"]["notice"]
        self.assertIn("libraries.geojson", notice.read_text(encoding="utf-8"))

    def test_no_sensitive_place_is_named(self):
        for p in self.props:
            n = pp.norm(p["name"])
            self.assertFalse(pp.SENSITIVE.search(n) or pp.CARE_HOME_FIRST.search(n), p["id"])


class Munis:
    """One square municipio, Ejemplo, from -66.7 to -66.6 and 18.0 to 18.1."""
    name_of = {"72999": "Ejemplo"}

    class _G:
        bounds = (-66.7, 18.0, -66.6, 18.1)
    geom_of = {"72999": _G}

    def near(self, g, x, y, km):
        d = km / 111
        return -66.7 - d <= x <= -66.6 + d and 18.0 - d <= y <= 18.1 + d


def lib(name, i="1", lon="-66.65", lat="18.05"):
    return {"entity_number": i, "entity_name": name, "longitude": lon, "latitude": lat}


def place(name, lon=-66.65, lat=18.05, conf=.9):
    return [name, lon, lat, "meta", "CDLA-Permissive-2.0", conf]


class Rules(unittest.TestCase):
    def at(self, r, *places, **ov):
        return L.locate(r, "72999", L.index({"release": "r", "accessed": "d", "places": list(places), **ov}, Munis()))

    def test_the_point_is_the_place_of_the_same_name_not_usacs(self):
        p, why = self.at(lib("Biblioteca Publica, Ejemplo", lat="18.09"), place("Biblioteca Pública"))
        self.assertEqual((p, why), ([-66.65, 18.05, "Meta", "CDLA-Permissive-2.0"], None))

    def test_a_name_that_does_not_say_what_the_place_is_does_not_match(self):
        self.assertEqual(self.at(lib("La Montaña"), place("La Montaña")), (None, "no_sure_place"))

    def test_a_place_in_another_municipio_does_not_match(self):
        self.assertEqual(self.at(lib("Biblioteca Uno"), place("Biblioteca Uno", lon=-66.58)), (None, "no_sure_place"))

    def test_places_apart_need_usacs_point(self):
        two = [place("Biblioteca Uno"), place("Biblioteca Uno", lon=-66.62)]
        self.assertEqual(self.at(lib("Biblioteca Uno", lon="-66.621"), *two)[0][0], -66.62)
        self.assertEqual(self.at(lib("Biblioteca Uno", lon="-66.69"), *two), (None, "no_sure_place"))
        self.assertEqual(self.at(lib("Biblioteca Uno", lon="", lat=""), *two), (None, "no_sure_place"))

    def test_a_sensitive_name_is_never_located(self):
        self.assertEqual(self.at(lib("Biblioteca Hogar de Niños Ejemplo"), place("Biblioteca Hogar de Niños Ejemplo")), (None, "sensitive"))

    def test_without_the_download_the_published_points_are_kept(self):
        kept = {"points": {"1": [-66.64, 18.04, "Meta", "CDLA-Permissive-2.0"]}}
        self.assertEqual(self.at(lib("Biblioteca Uno"), **kept)[0], [-66.64, 18.04, "Meta", "CDLA-Permissive-2.0"])
        self.assertEqual(self.at(lib("Biblioteca Nueva", i="2"), **kept), (None, "no_sure_place"))
        d = L.published()
        self.assertEqual(len(d["points"]), len(json.loads((DATA / "libraries.geojson").read_text(encoding="utf-8"))["features"]))

    def test_every_pair_read_by_a_person_is_drawn(self):
        drawn = {f["properties"]["id"] for f in json.loads((DATA / "libraries.geojson").read_text(encoding="utf-8"))["features"]}
        self.assertEqual(set(L.SAME) - drawn, set(), "a pair that no longer finds its place has to be read again")


if __name__ == "__main__":
    unittest.main()
