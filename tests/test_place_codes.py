"""The Census code beside the name (place_codes.py; data standards plan, rule 1, step 5)."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import place_codes as pc  # noqa: E402


class Kinds(unittest.TestCase):
    def test_records_get_the_code_right_after_the_name(self):
        rows = [{"id": 1, "municipality": "Mayagüez", "lat": 18.2}, {"id": 2, "municipality": None}, {"id": 3, "municipality": "Puerto Rico"}]
        out = pc._part(copy.deepcopy(rows), "records", "", "municipality", "geoid")
        self.assertEqual(list(out[0]), ["id", "municipality", "geoid", "lat"])
        self.assertEqual([r["geoid"] for r in out], ["72097", None, None], "a null or a name that is not one municipio gets null")

    def test_features_get_the_code_last(self):
        fc = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"municipio": "Toa Baja", "estado": "x"}, "geometry": None}]}
        out = pc._part(copy.deepcopy(fc), "features", "", "municipio", "geoid")
        self.assertEqual(list(out["features"][0]["properties"]), ["municipio", "estado", "geoid"])
        self.assertEqual(out["features"][0]["properties"]["geoid"], "72137")

    def test_keys_lists_and_rows(self):
        doc = {"m": {"Cataño": {"pop": 1}}, "a": {"names": ["Loíza", "Culebra"]}, "rows": [["Ponce", "current", 3]]}
        doc = pc._part(doc, "keys", "m", None, "geoid")
        doc = pc._part(doc, "list", "a.names", None, "geoids")
        doc = pc._part(doc, "rows", "rows", 0, 3)
        self.assertEqual(doc["m"]["Cataño"], {"pop": 1, "geoid": "72033"})
        self.assertEqual(doc["a"], {"names": ["Loíza", "Culebra"], "geoids": ["72087", "72049"]}, "the names stay; their codes go beside them")
        self.assertEqual(doc["rows"], [["Ponce", "current", 3, "72113"]])

    def test_apply_is_idempotent_and_leaves_other_files_alone(self):
        doc = {"airports": [{"code": "SJU", "municipio": "Carolina"}]}
        once = pc.apply("air_travel.json", copy.deepcopy(doc))
        self.assertEqual(once, pc.apply("air_travel.json", copy.deepcopy(once)))
        self.assertEqual(once["airports"][0]["geoid"], "72031")
        self.assertEqual(pc.apply("rent.json", copy.deepcopy(doc)), doc)
        rows = pc.apply("reach15.json", {"systems": [["Ponce", "current", 3]], "area": {"municipios": []}})
        self.assertEqual(pc.apply("reach15.json", copy.deepcopy(rows))["systems"], [["Ponce", "current", 3, "72113"]], "the rows keep their width")

    def test_a_misspelling_of_the_source_still_finds_its_municipio(self):
        self.assertEqual(pc.municipio_id("Guayanabo"), "72061")


class Published(unittest.TestCase):
    def test_every_published_file_carries_its_codes(self):
        self.assertEqual(pc.main(["--check"]), 0, "python place_codes.py")

    def test_every_part_is_in_its_file_and_its_names_resolve(self):
        for f, parts in pc.FILES.items():
            doc = json.loads((pc.DATA / f).read_text(encoding="utf-8"))
            for kind, path, name, code in parts:
                with self.subTest(f, path=path):
                    parent, key = pc._get(doc, path)
                    part = doc if not path else (parent[key] if parent is not None else None)
                    self.assertIsNotNone(part, f"{f}: no {path}")
                    if kind == "records":
                        pairs = [(r.get(name), r.get(code)) for r in part]
                    elif kind == "features":
                        pairs = [(x["properties"].get(name), x["properties"].get(code)) for x in part["features"]]
                    elif kind == "keys":
                        pairs = [(k, v.get(code)) for k, v in part.items()]
                    elif kind == "list":
                        pairs = list(zip(part, parent[code]))
                        self.assertEqual(len(part), len(parent[code]))
                    else:
                        pairs = [(r[name], r[code]) for r in part]
                    unresolved = sorted({n for n, g in pairs if n is not None and g is None})
                    self.assertEqual(unresolved, [], f"{f}: names with no code")


if __name__ == "__main__":
    unittest.main()
