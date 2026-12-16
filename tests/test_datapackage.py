"""datapackage.py: the published data files as a Data Package (decision 135, step 9)."""
import json
import re
import unittest

import datapackage as P
import dcat
import ledger

TYPES = {"string", "number", "integer", "boolean", "object", "array", "list", "datetime", "date", "time", "year", "yearmonth", "duration", "geopoint", "geojson", "any"}


def part(r):
    return r.get("schema") or r.get("observatory:records") or {}


class Rules(unittest.TestCase):
    def test_the_type_comes_from_the_values(self):
        for values, want in (([1, None, 2], "integer"), ([1, 2.5], "number"), ([True, False], "boolean"), (["a", ""], "string"), (["2026-01-02"], "date"),
                             (["2026-01-02", "x"], "string"), ([[1]], "array"), ([{"a": 1}], "object"), ([1, "a"], "any"), ([True, 1], "any"), ([None], "any")):
            self.assertEqual(P.kind_of(values), want, values)

    def schema(self, rows, key="field:id", level="municipio", codes=None):
        return P.schema(rows, "t.json", {}, {"geography": {"level": level, "key": key}}, codes or {"municipio": ("GEOID", {"72001", "72003"})})

    def test_a_key_is_stated_only_when_it_holds(self):
        self.assertEqual(self.schema([{"id": "72001"}, {"id": "72003"}])["primaryKey"], ["id"])
        self.assertNotIn("primaryKey", self.schema([{"id": "72001"}, {"id": "72001"}]), "repeated")
        self.assertNotIn("primaryKey", self.schema([{"id": "72001"}, {"id": None}]), "blank")
        self.assertNotIn("primaryKey", self.schema([{"id": "72001"}, {"x": 1}]), "absent")

    def test_a_link_is_stated_only_when_every_value_is_a_municipio(self):
        self.assertEqual(self.schema([{"id": "72001"}, {"id": "72001"}])["observatory:joins"], [{"fields": ["id"], "resource": "municipios", "on": ["GEOID"]}])
        self.assertNotIn("observatory:joins", self.schema([{"id": "72001"}, {"id": "72999"}]))

    def test_a_record_may_lack_a_column(self):
        self.assertEqual(self.schema([{"id": "72001", "a": 1}, {"id": "72003"}])["fieldsMatch"], "subset")
        self.assertNotIn("fieldsMatch", self.schema([{"id": "72001"}, {"id": "72003"}]))

    def test_the_parts_of_a_file_that_are_tables(self):
        self.assertEqual([m for m, _ in P.tables([{"a": 1}])], [None])
        self.assertEqual([m for m, _ in P.tables({"built": "x", "rows": [{"a": 1}], "ids": ["1"], "sources": [{"id": 1}], "none": []})], ["rows"])


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = dcat._load(P.OUT)
        cls.res = cls.doc["resources"]
        cls.reg = dcat._load(dcat.DATA / "registry.json")

    def test_it_is_current(self):
        self.assertTrue(P.current(self.reg), "run python registry.py")

    def test_every_data_file_is_there_and_nothing_else(self):
        self.assertEqual({r["path"] for r in self.res}, {f["file"] for f in self.reg["files"] if f["kind"] == "data"})

    def test_names_and_paths_keep_the_standard(self):
        names = [r["name"] for r in self.res]
        self.assertEqual(len(names), len(set(names)))
        for r in self.res:
            self.assertRegex(r["name"], r"^[a-z0-9._-]+$")
            self.assertNotRegex(r["path"], r"^/|\.\./|^\.")
            self.assertTrue((dcat.DATA / r["path"]).is_file())
        self.assertRegex(self.doc["created"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-04:00$")

    def test_only_a_table_carries_a_schema_and_it_reads_as_one(self):
        for r in self.res:
            self.assertEqual("schema" in r, r.get("type") == "table", r["name"])
            if "schema" not in r:
                continue
            doc = dcat._load(dcat.DATA / r["path"])
            rows = doc[r["dialect"]["property"]] if "property" in r["dialect"] else doc
            names = [f["name"] for f in r["schema"]["fields"]]
            self.assertEqual(len(names), len(set(names)))
            self.assertEqual(set(names), {k for row in rows for k in row}, r["name"])

    def test_columns_have_a_type_of_the_standard_and_extra_words_are_marked(self):
        own = {"name", "type", "title", "description"}
        for r in self.res:
            for f in part(r).get("fields", []):
                self.assertIn(f["type"], TYPES)
                self.assertTrue(all(k in own or k.startswith("observatory:") for k in f), f)

    def test_the_words_are_the_dictionary_s(self):
        E = {e["id"]: e for e in dcat._load(dcat.DATA / "dictionary.json")["entries"]}
        f = next(f for r in self.res if r["name"] == "economy_series" for f in part(r)["fields"] if f["name"] == "qcew_jobs")
        e = E["economy.qcew_jobs"]
        self.assertEqual((f["title"], f["description"], f["observatory:unit"]), (e["name"], e["plain"], e["unit"]))
        for r in self.res:
            for a in [f["observatory:entry"] for f in part(r).get("fields", []) if "observatory:entry" in f] + r.get("observatory:entries", []):
                self.assertIn(a.rsplit("#", 1)[1], E)

    def test_it_claims_no_license_and_gives_no_address(self):
        text = P.OUT.read_text(encoding="utf-8")
        self.assertFalse(re.search(r'"licenses"|mailto:|"email"', text))
        self.assertIn("observatory:rights", self.doc)

    def test_a_file_with_no_columns_points_to_its_dictionary_entries(self):
        known = {ref.split(":")[0] for e in dcat._load(dcat.DATA / "dictionary.json")["entries"] for ref in e["where"].get("files") or []}
        for r in self.res:
            if not part(r):
                self.assertEqual(bool(r.get("observatory:entries")), r["path"] in known, r["name"])

    def test_every_data_file_is_described_in_the_dictionary(self):
        """An entry about the codes of places alone does not say what a file holds."""
        waiting = {"wcrp_poligonos.geojson"}   # its outlines are being checked against the plans (open review in datasets.json)
        known = {ref.split(":")[0] for e in dcat._load(dcat.DATA / "dictionary.json")["entries"] if e["id"] != "methods.std_places" for ref in e["where"].get("files") or []}
        missing = {f["file"] for f in self.reg["files"] if f["kind"] == "data"} - known
        self.assertEqual(missing, waiting, "write an entry in dictionary_src/entries/ with where.files naming the file")

    def test_it_is_not_counted_as_a_published_file(self):
        self.assertIn(P.NAME, ledger.NOT_LISTED)
        self.assertNotIn(P.NAME, {f["file"] for f in self.reg["files"]})


if __name__ == "__main__":
    unittest.main()
