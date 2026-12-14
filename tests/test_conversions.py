"""Conversions between areas (data standards plan, rule 2, step 5): the register dictionary_src/conversions.json, and the published weights.

Every conversion is listed with its method and the tests that hold it; a conversion whose links are published is checked here as a table:
its weights add up to 1 for each area, and every area has a link.
"""
import json
import re
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, DATA = ROOT / "dictionary_src", ROOT / "site" / "data"
load = lambda p: json.loads(p.read_text(encoding="utf-8"))   # noqa: E731
HOWS = {"nesting", "weights", "point_in_area", "largest_share", "table", "source"}


def units(cw, level):
    """{id: row as a dict} of one level of the crosswalk."""
    f = cw["fields"]
    return {r[0]: dict(zip(f, r)) for r in cw["units"][level]}


class Register(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = load(SRC / "conversions.json")
        cls.levels = {lv["id"] for lv in load(SRC / "levels.json")["levels"]}
        cls.files = {r["file"] for r in load(SRC / "datasets.json")["datasets"]}

    def test_each_conversion_is_complete(self):
        ids = [c["id"] for c in self.reg["conversions"]]
        self.assertEqual(len(ids), len(set(ids)), "an id is listed twice")
        known = self.levels | set(self.reg["areas"])
        for c in self.reg["conversions"]:
            with self.subTest(c["id"]):
                for side in ("from", "to"):
                    for a in (c[side] if isinstance(c[side], list) else [c[side]]):
                        self.assertIn(a, known, f"{side} '{a}' is neither a level of levels.json nor an area of the register")
                self.assertIn(c["how"], HOWS)
                self.assertTrue(c["method"].strip())
                self.assertTrue(c["used_by"] and c["tests"], "a conversion names the files that use it and the tests that hold it")
                if c["how"] == "weights" and c["to"] != "point":
                    self.assertIn("table", c, "a conversion by weights between areas publishes its weights")

    def test_every_file_and_test_it_names_exists(self):
        for c in self.reg["conversions"]:
            for f in c["used_by"] + ([c["table"]["file"]] if "table" in c else []):
                self.assertIn(f, self.files, f"{c['id']}: {f} is not a file of the data contract")
            for t in c["tests"]:
                path, _, name = t.partition("::")
                p = ROOT / path
                self.assertTrue(p.exists(), f"{c['id']}: no test file {path}")
                if name:
                    self.assertRegex(p.read_text(encoding="utf-8"), rf"def {re.escape(name)}\b", f"{c['id']}: no test {name} in {path}")


class PublishedWeights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cw = load(DATA / "geo" / "crosswalk.json")

    def test_tract_and_barrio_weights_add_up_to_one(self):
        w = self.cw["weights"]["barrio_tract"]
        f = w["fields"]
        rows = [dict(zip(f, r)) for r in w["rows"]]
        by_t, by_b = defaultdict(int), defaultdict(int)
        for r in rows:
            by_t[r["tract"]] += r["hu"]
            by_b[r["barrio"]] += r["hu"]
        tracts, barrios = units(self.cw, "tract"), units(self.cw, "barrio")
        for kind, sums, area in (("tract", by_t, tracts), ("barrio", by_b, barrios)):
            for a, u in area.items():
                if u["hu"]:
                    self.assertIn(a, sums, f"the {kind} {a} has housing units but no link")
                    share = sum(r["hu"] for r in rows if r[kind] == a) / sums[a]
                    self.assertAlmostEqual(share, 1.0, places=9)
                    self.assertEqual(sums[a], u["hu"], f"the links of the {kind} {a} add up to its housing units")
            self.assertTrue(set(sums) <= set(area), f"a link names a {kind} that is not in the crosswalk")

    def test_district_weights_add_up_to_one_in_each_chamber(self):
        ds = load(DATA / "geo" / "districts.json")["districts"]
        munis = set(units(self.cw, "municipio"))
        for chamber in {d["kind"] for d in ds}:
            total = defaultdict(float)
            for d in ds:
                if d["kind"] == chamber:
                    self.assertEqual(len(d["ids"]), len(d["w"]))
                    for i, w in zip(d["ids"], d["w"]):
                        self.assertTrue(0 < w <= 1)
                        total[i] += w
            with self.subTest(chamber):
                self.assertEqual(set(total), munis, "every municipio has a link in each chamber")
                for i, t in total.items():
                    self.assertAlmostEqual(t, 1.0, places=5, msg=f"{chamber}: the weights of {i}")

    def test_every_municipio_is_in_one_tourism_region(self):
        regs = load(DATA / "geo" / "regions.json")["regions"]
        munis = set(units(self.cw, "municipio"))
        seen = [i for r in regs if r["kind"] == "tourism" for i in r["ids"]]
        self.assertEqual(sorted(seen), sorted(munis))
        for r in regs:
            self.assertTrue(set(r["ids"]) <= munis, f"{r['id']} names an id that is not a municipio")


if __name__ == "__main__":
    unittest.main()
