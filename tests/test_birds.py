"""Tests for birds.py (what birdwatchers report in Puerto Rico, eBird through GBIF; decision 130, step 1; docs/birds.md): the privacy rule on the
published file and on copies of it with each kind of leak put in, the sums of the published file, and the build from a small made-up cache."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import birds as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


def published():
    return json.loads((DATA / "birds.json").read_text(encoding="utf-8"))


class PrivacyRule(unittest.TestCase):
    def setUp(self):
        self.doc = published()

    def test_the_published_file_keeps_the_rule(self):
        self.assertEqual(M.privacy_problems(self.doc), [])
        self.assertEqual(M.build(check=True) if not (M.CACHE / "gbif.json").exists() else 0, 0)

    def leaks(self, change):
        d = copy.deepcopy(self.doc)
        change(d)
        return M.privacy_problems(d)

    def test_a_point_is_caught(self):
        self.assertTrue(self.leaks(lambda d: d["pr"].update(lat=18.4)))
        self.assertTrue(self.leaks(lambda d: d.update(spot=[18.45, -66.07])))
        self.assertTrue(self.leaks(lambda d: d.update(geometry={"type": "Point"})))

    def test_an_ebird_location_checklist_or_observer_is_caught(self):
        for v in ("L1234567", "S123456789", "obsr12345"):
            self.assertTrue(self.leaks(lambda d, v=v: d.update(note=v)), v)
        self.assertTrue(self.leaks(lambda d: d["pr"].update(eventID="x")))
        self.assertTrue(self.leaks(lambda d: d["pr"].update(locality="x")))
        self.assertTrue(self.leaks(lambda d: d["pr"].update(recordedBy="x")))

    def test_species_by_place_are_caught(self):
        key = self.doc["sensitive"]["taxa"][0]["key"]
        self.assertTrue(self.leaks(lambda d: d["municipios"].update(top_species=[[key] for _ in d["municipios"]["ids"]])))
        self.assertTrue(self.leaks(lambda d: d.update(regions={"ids": ["x"], "species_keys": [[key]]})))
        self.assertTrue(self.leaks(lambda d: d["municipios"].update(records=[0.5] + d["municipios"]["records"][1:])))

    def test_a_listed_bird_by_place_is_caught(self):
        self.assertTrue(self.leaks(lambda d: d["listed"][0].update(municipios={"Maricao": 3})))

    def test_the_sensitive_list_must_be_there(self):
        self.assertTrue(self.leaks(lambda d: d["sensitive"].update(taxa=[])))
        self.assertTrue(self.leaks(lambda d: d.update(listed=[])))


class PublishedFile(unittest.TestCase):
    def setUp(self):
        self.doc = published()

    def test_the_municipios_add_up_and_all_78_are_there(self):
        m = self.doc["municipios"]
        self.assertEqual(len(m["ids"]), 78)
        self.assertEqual(len(set(m["ids"])), 78)
        self.assertEqual(sum(m["records"]), self.doc["pr"]["records"])
        self.assertEqual(sum(m["checklists"]), self.doc["pr"]["checklists"])
        self.assertTrue(all(0 < s <= self.doc["pr"]["species"] for s in m["species"]))
        geo = json.loads((DATA / "municipios.geojson").read_text(encoding="utf-8"))
        self.assertEqual(set(m["ids"]), {f["properties"]["GEOID"] for f in geo["features"]})

    def test_the_months_add_up(self):
        mo = self.doc["months"]
        self.assertEqual(len(mo["records"]), 12)
        self.assertEqual(sum(mo["records"]), self.doc["pr"]["records"])
        self.assertEqual(sum(mo["checklists"]), self.doc["pr"]["checklists"])
        self.assertTrue(all(s <= self.doc["pr"]["species"] for s in mo["species"]))

    def test_five_full_years_and_the_years_since_2000(self):
        y0, y1 = self.doc["period"]
        self.assertEqual(y1 - y0, 4)
        y = self.doc["years"]
        self.assertEqual(y["first"], 2000)
        self.assertEqual(len(y["records"]), y1 - 2000 + 1)
        self.assertEqual(sum(y["records"][y0 - 2000:]), self.doc["pr"]["records"])

    def test_the_listed_birds_are_the_sensitive_birds(self):
        birds = {t["sci"] for t in self.doc["sensitive"]["taxa"] if t["group"] == "Birds"}
        self.assertEqual({r["sci"] for r in self.doc["listed"]}, birds)
        self.assertTrue(all(r["status"] in M.LISTED for r in self.doc["listed"]))
        self.assertTrue(all(t["key"] for t in self.doc["sensitive"]["taxa"]), "every listed taxon has a GBIF species key")

    def test_licences(self):
        L = self.doc["licences"]
        self.assertLessEqual(L["ebird"], sum(L["birds"].values()))
        self.assertEqual(set(L["birds"]), {"CC0_1_0", "CC_BY_4_0", "CC_BY_NC_4_0"})


class Assemble(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = M.CACHE
        M.CACHE = Path(self.tmp.name)
        geo = json.loads((DATA / "municipios.geojson").read_text(encoding="utf-8"))
        names = sorted(f["properties"]["municipality"] for f in geo["features"])
        cache = {"read": "2026-12-09", "period": [2021, 2025],
                 "edition": {"key": M.EBIRD, "title": "EOD", "published": "2026-10-01", "doi": "10.15468/aomfnb", "license": "cc-by"},
                 "years": {"2000": 5, "2021": 10, "2025": 20}, "total": 30, "species": [1, 2, 3],
                 "months": {"1": 20, "12": 10}, "municipios": {"Adjuntas": {"records": 10, "species": 2, "checklists": 4}, "Yauco": {"records": 20, "species": 3, "checklists": 6}},
                 "month_species": {str(m): (3 if m in (1, 12) else 0) for m in range(1, 13)},
                 "month_checklists": {str(m): (6 if m == 1 else 4 if m == 12 else 0) for m in range(1, 13)},
                 "licences_birds": {"CC_BY_4_0": 30, "CC0_1_0": 1}, "birds_from_ebird": 30,
                 "ecos": [{"en": "Bird A", "sci": "Avis a", "status": "Endangered", "listed": "01-02-1990", "group": "Birds", "key": 11},
                          {"en": "Plant B", "sci": "Planta b", "status": "Threatened", "listed": None, "group": "Flowering Plants", "key": 12},
                          {"en": "Bird C", "sci": "Avis c", "status": "Species of Concern", "listed": None, "group": "Birds", "key": None}],
                 "listed_birds": [{"en": "Bird A", "sci": "Avis a", "status": "Endangered", "listed": "01-02-1990", "key": 11, "records": 3, "checklists": 3}]}
        (M.CACHE / "gbif.json").write_text(json.dumps(cache), encoding="utf-8")
        self.doc = M.assemble()
        self.names = names

    def tearDown(self):
        M.CACHE = self.old
        self.tmp.cleanup()

    def test_every_municipio_gets_a_row_with_zeros_where_nobody_reported(self):
        m = self.doc["municipios"]
        self.assertEqual(m["names"], self.names)
        self.assertEqual(m["records"][self.names.index("Yauco")], 20)
        self.assertEqual(m["records"][self.names.index("Ponce")], 0)
        self.assertEqual(self.doc["pr"], {"records": 30, "species": 3, "checklists": 10})

    def test_months_years_and_the_lists(self):
        self.assertEqual(self.doc["months"]["records"][0], 20)
        self.assertEqual(self.doc["months"]["records"][11], 10)
        self.assertEqual(self.doc["years"]["records"][0], 5)
        self.assertEqual(self.doc["years"]["records"][-1], 20)
        self.assertEqual([t["sci"] for t in self.doc["sensitive"]["taxa"]], ["Avis a", "Planta b"], "only listed taxa, by group")
        self.assertEqual(self.doc["listed"], [{"en": "Bird A", "sci": "Avis a", "status": "Endangered", "since": "01-02-1990", "checklists": 3}])
        self.assertEqual(self.doc["licences"]["birds"], {"CC0_1_0": 1, "CC_BY_4_0": 30, "CC_BY_NC_4_0": 0})

    def test_an_unknown_municipio_stops_the_build(self):
        c = json.loads((M.CACHE / "gbif.json").read_text(encoding="utf-8"))
        c["municipios"]["Atlantis"] = {"records": 1, "species": 1, "checklists": 1}
        (M.CACHE / "gbif.json").write_text(json.dumps(c), encoding="utf-8")
        with self.assertRaises(SystemExit):
            M.assemble()


if __name__ == "__main__":
    unittest.main()
