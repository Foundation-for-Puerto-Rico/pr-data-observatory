"""Tests for tourism_supply.py (the tourism places counted by category, type, municipio and tourism region; decision 131, step 1;
docs/tourism-supply.md): the rule on the published file and on copies of it with each kind of leak or wrong sum put in, the agreement of the
published file with places.json and municipalities.json, and the build from a small made-up set of places."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import header
import tourism_supply as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


def published():
    return json.loads((DATA / "tourism_supply.json").read_text(encoding="utf-8"))


class TheRule(unittest.TestCase):
    def setUp(self):
        self.doc = published()

    def test_the_published_file_keeps_the_rule_and_is_what_a_rebuild_gives(self):
        self.assertEqual(M.problems(self.doc), [])
        self.assertEqual(M.build(check=True), 0)

    def broken(self, change):
        d = copy.deepcopy(self.doc)
        change(d)
        return M.problems(d)

    def test_a_name_a_point_an_id_or_a_contact_is_caught(self):
        for k, v in (("name", "Hotel X"), ("oid", "63dace95"), ("lat", 18.4), ("lng", -66.1), ("address", "Calle 1"), ("phone", "787"), ("email", "a@b"),
                     ("nearest_stop", "Parada 18"), ("geometry", {"type": "Point"})):
            self.assertTrue(self.broken(lambda d, k=k, v=v: d["pr"].update({k: v})), k)
        self.assertTrue(self.broken(lambda d: d.update(spot=[18.45, -66.07])))
        self.assertTrue(self.broken(lambda d: d["types"][0].update(name="Bar Y")))

    def test_a_list_of_places_in_a_section_by_area_is_caught(self):
        self.assertTrue(self.broken(lambda d: d["municipios"].update(top_places=[["a"]] * 78)))
        self.assertTrue(self.broken(lambda d: d["regions"].update(listings=[1] * 7)))

    def test_the_sources_may_name_themselves(self):
        self.assertIn("name", self.doc["sources"]["overture"])   # a source's name and address are not a place's

    def test_a_wrong_sum_is_caught(self):
        self.assertTrue(self.broken(lambda d: d["municipios"]["places"].__setitem__(0, d["municipios"]["places"][0] + 1)))
        self.assertTrue(self.broken(lambda d: d["regions"]["rooms"].__setitem__(0, d["regions"]["rooms"][0] + 5)))
        self.assertTrue(self.broken(lambda d: d["pr"].update(GASTRONOMY=d["pr"]["GASTRONOMY"] - 1)))
        self.assertTrue(self.broken(lambda d: d["types"][0].update(places=d["types"][0]["places"] + 1)))
        self.assertTrue(self.broken(lambda d: [d["municipios"][k].pop() for k in d["municipios"]]))
        self.assertTrue(self.broken(lambda d: d["municipios"]["with_website"].__setitem__(3, 1.5)))
        self.assertTrue(self.broken(lambda d: d["pr"].update(presence3=d["pr"]["presence3"] + 1, presence2=d["pr"]["presence2"] - 1)))   # the levels still add up, the signs do not
        self.assertTrue(self.broken(lambda d: d["types"][0].update(with_phone=d["types"][0]["with_phone"] + 1)))
        self.assertTrue(self.broken(lambda d: d["types"][0].update(phone="787-555-0100")))
        self.assertTrue(self.broken(lambda d: d["municipios"]["diversity"].__setitem__(0, 40.0)))   # more varied than the types present
        self.assertTrue(self.broken(lambda d: d["municipios"]["barrios_half"].__setitem__(0, 9 if d["municipios"]["top_barrio_share"][0] >= 50 else 1)))
        self.assertTrue(self.broken(lambda d: d["municipios"]["km2"].__setitem__(0, d["municipios"]["km2"][0] + 50)))
        self.assertTrue(self.broken(lambda d: d["municipios"].update(top_places=["x"] * 78)))


class ThePublishedFigures(unittest.TestCase):
    def setUp(self):
        self.doc = published()

    def test_the_municipios_are_the_counts_of_the_municipality_file(self):
        muni = json.loads((DATA / "municipalities.json").read_text(encoding="utf-8"))
        m = self.doc["municipios"]
        for i, name in enumerate(m["names"]):
            self.assertEqual(m["places"][i], muni[name]["assets"], name)
            self.assertEqual(m["with_website"][i], muni[name]["with_website"], name)

    def test_the_basis_is_the_observatorys(self):
        places = json.loads((DATA / "places.json").read_text(encoding="utf-8"))
        core = M.counted(places)
        self.assertEqual(self.doc["pr"]["places"], len(core))
        self.assertFalse(any(p["type"] == M.WORSHIP or p["confidence"] < 0.5 for p in core))
        self.assertEqual(self.doc["pr"]["withheld"], sum(1 for p in core if p.get("withheld")))
        self.assertEqual(self.doc["basis"], {"min_confidence": 0.5, "left_out": ["Places of Worship"]})

    def test_the_lodging_is_the_visitor_economy_pages(self):
        lod = json.loads((DATA / "visitor_lodging.json").read_text(encoding="utf-8"))
        self.assertEqual(self.doc["pr"]["endorsed"], len(lod["endorsed"]))
        self.assertEqual(self.doc["pr"]["rooms"], sum(e["rooms"] for e in lod["endorsed"]))
        self.assertEqual(self.doc["lodging_snapshot"], lod["snapshot"])
        self.assertNotIn("lodging_read", self.doc)   # a date that changes on every nightly run would rewrite the file with no new figure

    def test_digital_presence_is_counted_from_the_three_flags(self):
        places = M.counted(json.loads((DATA / "places.json").read_text(encoding="utf-8")))
        P = self.doc["pr"]
        self.assertEqual(P["with_phone"], sum(1 for p in places if p.get("has_phone")))
        self.assertEqual(P["with_social"], sum(1 for p in places if p.get("has_social")))
        self.assertEqual(sum(P[k] for k in M.LEVELS), P["places"])
        self.assertEqual(sum(i * P[k] for i, k in enumerate(M.LEVELS)), sum(P[k] for k in M.SIGNS))   # each sign is counted once in its level
        for t in self.doc["types"]:
            self.assertEqual(sum(t[k] for k in M.LEVELS), t["places"], t["type"])
        self.assertGreater(P["with_phone"], P["with_website"])   # the flags are in the file (a file without them would count none)

    def test_variety_and_concentration(self):
        one = [{"type": "Bars", "barrio": "Pueblo"}] * 4
        self.assertEqual(M.variety(one), {"types_n": 1, "diversity": 1.0})   # one type alone
        even = [{"type": t} for t in ("Bars", "Cafes", "Hotels", "Parks")] * 3
        self.assertEqual(M.variety(even), {"types_n": 4, "diversity": 4.0})   # equal shares give the number of types
        skew = [{"type": "Bars"}] * 9 + [{"type": "Cafes"}]
        self.assertEqual(M.variety(skew)["types_n"], 2)
        self.assertTrue(1 < M.variety(skew)["diversity"] < 2)   # a rare second type adds less than one
        self.assertEqual(M.variety([]), {"types_n": 0, "diversity": None})
        self.assertEqual(M.spread(one), {"top_barrio": "Pueblo", "top_barrio_share": 100.0, "barrios_half": 1})
        rows = [{"barrio": "A"}] * 3 + [{"barrio": "B"}] * 3 + [{"barrio": "C"}] * 2 + [{"barrio": "D"}] * 2 + [{"type": "x"}] * 5
        self.assertEqual(M.spread(rows), {"top_barrio": "A", "top_barrio_share": 30.0, "barrios_half": 2})   # ties by name; places with no barrio are left out
        self.assertEqual(M.spread([{"type": "x"}]), {"top_barrio": None, "top_barrio_share": None, "barrios_half": None})

    def test_the_published_density_variety_and_concentration(self):
        d, m = self.doc, self.doc["municipios"]
        self.assertAlmostEqual(sum(m["km2"]), d["pr"]["km2"], delta=1)
        self.assertEqual(d["pr"]["types_n"], len(d["types"]))
        places = M.counted(json.loads((DATA / "places.json").read_text(encoding="utf-8")))
        i = m["names"].index("San Juan")
        mine = [p for p in places if p["municipality"] == "San Juan"]
        self.assertEqual({k: m[k][i] for k in (*M.SHAPE, *M.SPREAD)}, {**M.variety(mine), **M.spread(mine)})
        self.assertTrue(all(1 <= m["diversity"][j] <= m["types_n"][j] for j in range(78)))
        self.assertTrue(all(v is None or 0 < v <= 100 for v in m["top_barrio_share"]))
        self.assertEqual(set(d["regions"]) & set(M.SPREAD), set(), "concentration is a municipio's measure")

    def test_the_types_of_each_municipio_add_up(self):
        d, m = self.doc, self.doc["municipios"]
        self.assertEqual((len(m["type_counts"]), {len(r) for r in m["type_counts"]}), (78, {len(d["types"])}))
        self.assertEqual([sum(r) for r in m["type_counts"]], m["places"])
        self.assertEqual([sum(r[j] for r in m["type_counts"]) for j in range(len(d["types"]))], [t["places"] for t in d["types"]])
        x = json.loads(json.dumps(d))
        x["municipios"]["type_counts"][0][0] += 1
        self.assertTrue(M.problems(x), "a count that no longer adds up is caught")

    def test_the_pins_are_the_counted_places_that_are_drawn(self):
        pin = json.loads((DATA / "tourism_places.json").read_text(encoding="utf-8"))
        d = self.doc
        self.assertEqual(M.pin_problems(pin, d), [])
        self.assertEqual(pin["places"], d["pr"]["places"] - d["pr"]["withheld"])
        self.assertEqual(set(pin) - M.PIN_FIELDS, set())
        places = json.loads((DATA / "places.json").read_text(encoding="utf-8"))
        drawn = [p for p in M.counted(places) if not p.get("withheld")]
        self.assertEqual(len(drawn), pin["places"])
        self.assertEqual(sorted(pin["names"]), sorted(p.get("name") or "" for p in drawn))
        withheld = {(p["municipality"], p["type"]) for p in M.counted(places) if p.get("withheld")}
        self.assertTrue(withheld, "the test needs withheld places to mean something")
        fresh = M.pins(places, d)
        self.assertEqual(fresh, header.bare(pin, like=fresh), "python tourism_supply.py rebuilds the same file")

    def test_the_rules_on_the_pins_catch_what_they_should(self):
        pin = json.loads((DATA / "tourism_places.json").read_text(encoding="utf-8"))
        d = self.doc

        def broken(change):
            x = json.loads(json.dumps(pin))
            change(x)
            return M.pin_problems(x, d)

        self.assertTrue(broken(lambda x: x.update(oid=["a"] * x["places"])))   # a field beyond the pins
        self.assertTrue(broken(lambda x: x["names"].pop()))   # columns of different lengths
        self.assertTrue(broken(lambda x: x["lat5"].__setitem__(0, 4_000_000)))   # a point outside Puerto Rico
        self.assertTrue(broken(lambda x: x["source"].__setitem__(0, len(x["contributors"]))))   # a place whose contributor is not in the list
        self.assertTrue(broken(lambda x: x["contributors"][0].__setitem__(1, "")))   # a contributor with no license
        self.assertTrue(broken(lambda x: x["contributors"].append(list(x["contributors"][0]))))   # a contributor named twice
        self.assertTrue(broken(lambda x: x["signs"].__setitem__(0, 9)))
        self.assertTrue(broken(lambda x: x["types"].reverse()))   # not the order of the counts
        i = next(k for k, w in enumerate(d["municipios"]["withheld"]) if w)   # a withheld place drawn as a pin: one pin too many in its municipio
        j = next(k for k, v in enumerate(d["municipios"]["type_counts"][i]) if v)

        def add(x):
            for k, v in (("names", "x"), ("type", j), ("municipio", i), ("lat5", 1_820_000), ("lng5", -6_650_000), ("signs", 0)):
                x[k].append(v)
            x["places"] += 1

        self.assertTrue(broken(add))

    def test_seven_regions_hold_the_78_municipios(self):
        r = self.doc["regions"]
        self.assertEqual(len(r["names"]), 7)
        self.assertEqual(sum(r["municipios"]), 78)
        self.assertEqual(sum(r["residents"]), self.doc["pr"]["residents"])


class TheBuild(unittest.TestCase):
    GEO = {"features": [{"properties": {"GEOID": "72001", "municipality": "Adjuntas", "region": "Porta Cordillera", "POP100": 100, "AREALAND": 172_000_000}},
                        {"properties": {"GEOID": "72003", "municipality": "Aguada", "region": "Porta del Sol Norte", "POP100": 300, "AREALAND": 80_000_000}}]}
    LODGING = {"snapshot": "2025-12", "read": "2026-12-02", "endorsed": [{"n": "Hotel Uno", "g": "72003", "m": "Aguada", "rooms": 5}, {"n": "Parador Dos", "g": "72003", "m": "Aguada", "rooms": 7}]}

    def place(self, muni, cat, typ, conf=0.9, **more):
        return {"municipality": muni, "category": cat, "type": typ, "confidence": conf, "duplicates": 0, "updated": "2026-09-01", **more}

    def test_counts_by_area_category_and_type(self):
        places = [self.place("Adjuntas", "GASTRONOMY", "Restaurants", has_website=True), self.place("Adjuntas", "GASTRONOMY", "Bars", duplicates=2),
                  self.place("Aguada", "ATTRACTIONS", "Beaches", has_phone=True, has_social=True),
                  self.place("Aguada", "ACCOMMODATIONS", "Vacation Properties", withheld=True, has_website=True, has_phone=True, has_social=True),
                  self.place("Aguada", "ATTRACTIONS", "Places of Worship"), self.place("Aguada", "GASTRONOMY", "Cafes", conf=0.49)]
        d = M.assemble(places, self.GEO, self.LODGING)
        self.assertEqual(d["pr"]["places"], 4)   # the place of worship and the low-confidence listing are left out; the withheld one counts
        self.assertEqual(d["municipios"]["places"], [2, 2])
        self.assertEqual(d["municipios"]["GASTRONOMY"], [2, 0])
        self.assertEqual((d["pr"]["with_website"], d["pr"]["withheld"], d["pr"]["duplicates"]), (2, 1, 2))
        self.assertEqual((d["pr"]["with_phone"], d["pr"]["with_social"]), (2, 2))
        self.assertEqual([d["pr"][k] for k in M.LEVELS], [1, 1, 1, 1])   # a bar with none, a restaurant with a website, a beach with two, a rental with all three
        self.assertEqual([d["municipios"][k] for k in M.LEVELS], [[1, 0], [1, 0], [0, 1], [0, 1]])
        self.assertEqual(M.signs({"has_website": True, "has_social": True}), 2)
        self.assertEqual((d["municipios"]["endorsed"], d["municipios"]["rooms"]), ([0, 2], [0, 12]))
        self.assertEqual(d["regions"]["names"], ["Porta Cordillera", "Porta del Sol Norte"])
        self.assertEqual(d["regions"]["residents"], [100, 300])
        self.assertEqual([(t["type"], t["places"]) for t in d["types"]], [("Beaches", 1), ("Bars", 1), ("Restaurants", 1), ("Vacation Properties", 1)])
        self.assertEqual(d["types"][0]["presence2"], 1)
        self.assertEqual((d["municipios"]["km2"], d["pr"]["km2"], d["regions"]["km2"]), ([172.0, 80.0], 252.0, [172.0, 80.0]))
        self.assertEqual((d["municipios"]["types_n"], d["municipios"]["diversity"]), ([2, 2], [2.0, 2.0]))
        self.assertEqual(d["municipios"]["top_barrio"], [None, None])   # the made-up places carry no barrio
        self.assertEqual([sum(r) for r in d["municipios"]["type_counts"]], d["municipios"]["places"])
        self.assertFalse(any(n in json.dumps(d) for n in ("Hotel Uno", "Parador Dos")))   # the lodging's names do not travel
        self.assertEqual(d["as_of"], "2026-09-01")

    def test_an_unknown_category_municipio_or_lodging_code_stops_the_build(self):
        with self.assertRaises(SystemExit):
            M.assemble([self.place("Adjuntas", "SHOPPING", "Malls")], self.GEO, self.LODGING)
        with self.assertRaises(SystemExit):
            M.assemble([self.place("Atlantis", "GASTRONOMY", "Bars")], self.GEO, self.LODGING)
        with self.assertRaises(SystemExit):
            M.assemble([], self.GEO, {"endorsed": [{"n": "C", "g": "72999", "m": "Nowhere", "rooms": 1}]})


if __name__ == "__main__":
    unittest.main()
