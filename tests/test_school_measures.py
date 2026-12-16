"""Tests for school_measures.py (the public schools by a measure; docs/school-measures.md): the published file agrees with itself and with the Public
schools layer, and the rules on a few made-up directory rows."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import school_measures as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
FIELDS = {"name", "type", "municipio", "geoid", "grades", "nces", "students", "teachers", "ratio", "kind", "before", "change", "grades_before", "why"}


def published(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def row(status=1, students=200, teachers=20, lo=0, hi=5, kind=1, sid="1"):
    return {"ncessch": sid, "school_status": status, "school_type": kind, "enrollment": students, "teachers_fte": teachers, "lowest_grade_offered": lo, "highest_grade_offered": hi}


class PublishedFile(unittest.TestCase):
    def setUp(self):
        self.doc = published("school_measures.geojson")
        self.props = [f["properties"] for f in self.doc["features"]]

    def test_the_schools_and_points_are_those_of_the_public_schools_layer(self):
        key = lambda d: {f["properties"]["nces"]: (f["geometry"]["coordinates"], f["properties"].get("students") or None, f["properties"]["geoid"]) for f in d["features"]}   # noqa: E731
        other = published("public_schools.geojson")
        self.assertEqual(key(self.doc), key(other))
        self.assertEqual((self.doc["vintage"], self.doc["notes"]["year"]), (str(other["school_year"]), other["school_year"]))

    def test_only_the_documented_fields(self):
        for p in self.props:
            self.assertLessEqual(set(p), FIELDS, p["nces"])
            self.assertIn(p.get("kind"), (None, "special", "vocational"))

    def test_a_school_has_a_change_or_the_reason_for_none(self):
        for p in self.props:
            self.assertNotEqual("change" in p, "why" in p, p["nces"])
            if "change" in p:
                self.assertEqual(p["change"], round((p["students"] / p["before"] - 1) * 100, 1), p["nces"])
            self.assertEqual("grades_before" in p, p.get("why") == "g", p["nces"])

    def test_the_ratio_is_the_division_of_the_two_counts(self):
        for p in self.props:
            if "ratio" in p:
                self.assertAlmostEqual(p["ratio"], p["students"] / p["teachers"], delta=0.11)

    def test_the_notes_are_the_counts(self):
        n, ps = self.doc["notes"], self.props
        self.assertEqual(n["schools"], len(ps))
        self.assertEqual(n["schools"], n["with_change"] + n["grades_changed"] + n["grades_not_given"] + n["not_open_before"] + n["no_students_one_year"])
        self.assertEqual(n["with_ratio"], sum("ratio" in p for p in ps))
        self.assertEqual(n["year"] - n["year_before"], M.SPAN)
        self.assertEqual(n["students_before_same_grades"], sum(p["before"] for p in ps if "change" in p))
        self.assertEqual(n["students_now_same_grades"], sum(p["students"] for p in ps if "change" in p))


class Rules(unittest.TestCase):
    def test_same_grades_give_a_change(self):
        m = M.measures(row(students=150), row(students=200))
        self.assertEqual((m["change"], m["before"], m["ratio"]), (-25.0, 200, 7.5))
        self.assertNotIn("why", m)

    def test_other_grades_give_no_change(self):
        m = M.measures(row(lo=-1), row())
        self.assertEqual((m["why"], m["grades_before"]), ("g", "K-5"))
        self.assertNotIn("change", m)

    def test_a_school_with_no_grades_given_says_so(self):
        m = M.measures(row(lo=6, hi=12), row(lo=15, hi=15))
        self.assertEqual(m["why"], "u")
        self.assertEqual(M.measures(row(lo=15, hi=15), row(lo=15, hi=15))["why"], "u")

    def test_a_school_not_open_before_or_with_no_count_says_so(self):
        self.assertEqual(M.measures(row(), None)["why"], "n")
        self.assertEqual(M.measures(row(), row(status=2))["why"], "n")
        self.assertEqual(M.measures(row(), row(students=None))["why"], "s")
        self.assertEqual(M.measures(row(students=-1), row())["why"], "s")

    def test_a_missing_count_is_never_zero(self):
        m = M.measures(row(students=None, teachers=-2), row())
        self.assertEqual((m["students"], m["teachers"], m["ratio"]), (None, None, None))

    def test_the_build_stops_when_the_two_layers_would_differ(self):
        f = {"type": "Feature", "geometry": {"type": "Point", "coordinates": [-66, 18]}, "properties": {"nces": "1", "students": 199, "name": "A"}}
        with self.assertRaises(SystemExit):
            M.assemble({"school_year": 2024, "features": [f]}, [row()], [row()])
        with self.assertRaises(SystemExit):
            M.assemble({"school_year": 2024, "features": [f]}, [row(sid="2")], [row()])


if __name__ == "__main__":
    unittest.main()
