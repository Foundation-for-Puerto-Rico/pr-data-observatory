"""Tests for program_areas.py (HUD's Qualified Census Tracts and the CDFI Fund's low-income communities of the New Markets Tax Credit;
docs/program-areas.md): the published files agree with their notes and with the tract outlines, and the rules on a few made-up rows."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import program_areas as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
SQUARE = {"type": "Polygon", "coordinates": [[[-66.1, 18.2], [-66.0, 18.2], [-66.0, 18.3], [-66.1, 18.3], [-66.1, 18.2]]]}
OUTL = {g: (SQUARE, "Adjuntas") for g in ("72001956300", "72001956400", "72001956500", "72001956600")}


def published(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def row(g, lic="YES", severe="NO", deep="NO", **kw):
    return {"g": g, "metro": "Non-metro", "lic": lic, "pv": "45.2", "mr": "0.612", "ur": "21", "hm": "NO", "severe": severe, "deep": deep, **kw}


class PublishedFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q, cls.n = published("qct_tracts.geojson"), published("nmtc_tracts.geojson")
        cls.tracts = {f["properties"]["GEOID"] for f in json.loads((DATA / "geo" / "tracts.geojson").read_text(encoding="utf-8"))["features"]}

    def test_qualified_census_tracts(self):
        props = [f["properties"] for f in self.q["features"]]
        n = self.q["notes"]
        self.assertEqual(n["tracts"], len(props))
        self.assertGreaterEqual(len(props), M.FLOORS["qct"])
        self.assertEqual(len({p["g"] for p in props}), len(props))
        self.assertEqual(n["municipios"], len({p["m"] for p in props}))
        self.assertEqual(str(n["year"]), self.q["vintage"])
        for p in props:
            self.assertEqual(set(p), {"g", "t", "m", "c"})
            self.assertIn(p["g"], self.tracts)
            self.assertEqual(p["c"], 1)

    def test_low_income_communities(self):
        props = [f["properties"] for f in self.n["features"]]
        n = self.n["notes"]
        self.assertGreaterEqual(n["tracts_in_file"], M.FLOORS["nmtc"])
        self.assertEqual(n["tracts_in_file"], n["low_income_community"] + n["not_low_income_community"])
        self.assertEqual(n["low_income_community"], n.get("no_distress_mark", 0) + n.get("severe_distress_only", 0) + n.get("deep_distress", 0))
        self.assertEqual(n["drawn"], len(props))
        self.assertEqual(n["drawn"], n["low_income_community"] - n.get("not_drawn_no_outline", 0))
        self.assertEqual(len({p["g"] for p in props}), len(props))
        for p in props:
            self.assertLessEqual(set(p), {"g", "t", "m", "c", "pv", "mr", "ur", "mt", "hm"})
            self.assertIn(p["g"], self.tracts)
            self.assertIn(p["c"], (1, 2, 3))
            for k in ("pv", "ur"):
                if k in p:
                    self.assertTrue(0 <= p[k] <= 100, (p["g"], k))

    def test_the_marks_follow_the_cdfi_funds_rules(self):
        # the file's own notes: deep distress means a poverty rate above 40%, an income share at or below 40%, or unemployment at least 2.5 times 5.4%
        for f in self.n["features"]:
            p = f["properties"]
            if p["c"] == 3:
                self.assertTrue(p.get("pv", 0) > 40 or p.get("mr", 999) <= 40 or p.get("ur", 0) >= 13.5, p["g"])
            if p["c"] == 1 and not p.get("hm"):
                self.assertTrue(p.get("pv", 0) >= 20 or p.get("mr", 999) <= 80, p["g"])

    def test_every_qualified_census_tract_has_one_feature(self):
        self.assertEqual(self.q["notes"]["tracts"], len({f["properties"]["g"] for f in self.q["features"]}))


class Rules(unittest.TestCase):
    def test_classes_and_counts(self):
        rows = [row("72001956300"), row("72001956400", severe="YES"), row("72001956500", severe="YES", deep="YES", metro="Metro", hm="YES"), row("72001956600", lic="NO"),
                row("72001959900")]
        doc = M.nmtc_layer({"rows": rows, "vintage": "2016-2020", "posted": "2026-09"}, OUTL)
        self.assertEqual([f["properties"]["c"] for f in doc["features"]], [1, 2, 3])
        n = doc["notes"]
        self.assertEqual((n["tracts_in_file"], n["low_income_community"], n["not_low_income_community"], n["drawn"], n["not_drawn_no_outline"]), (5, 4, 1, 3, 1))
        p = doc["features"][2]["properties"]
        self.assertEqual((p["pv"], p["mr"], p["ur"], p["mt"], p["hm"], p["t"], p["m"]), (45.2, 61.2, 21.0, 1, 1, "9565", "Adjuntas"))
        self.assertNotIn("mt", doc["features"][0]["properties"])
        self.assertEqual(doc["vintage"], "2020")

    def test_a_figure_the_file_does_not_give_is_left_out(self):
        doc = M.nmtc_layer({"rows": [row("72001956300", mr="N/A")], "vintage": "2016-2020"}, OUTL)
        self.assertNotIn("mr", doc["features"][0]["properties"])

    def test_the_build_stops_on_marks_that_contradict_each_other(self):
        for bad in (row("72001956300", lic="NO", severe="YES"), row("72001956300", deep="YES"), row("72001956300", lic="Maybe")):
            with self.assertRaises(SystemExit):
                M.nmtc_layer({"rows": [bad], "vintage": "2016-2020"}, OUTL)

    def test_qualified_census_tracts_need_an_outline(self):
        doc = M.qct_layer({"rows": ["72001956400", "72001956300", "72001956300"], "vintage": "2027"}, OUTL)
        self.assertEqual([f["properties"]["g"] for f in doc["features"]], ["72001956300", "72001956400"])
        self.assertEqual((doc["notes"]["tracts"], doc["notes"]["year"], doc["notes"]["municipios"]), (2, 2027, 1))
        with self.assertRaises(SystemExit):
            M.qct_layer({"rows": ["72001959900"], "vintage": "2027"}, OUTL)

    def test_the_sheet_is_read_by_its_headings(self):
        head = [M.COLS[k] + " (text after the start)" for k in M.COLS]
        rows = [["a title"], head, ["72001956300"] + ["x"] * (len(head) - 1), ["1001020100"] + ["y"] * (len(head) - 1)]
        out = M.nmtc_rows(rows)
        self.assertEqual([r["g"] for r in out], ["72001956300"])
        self.assertEqual(set(out[0]), set(M.COLS))
        with self.assertRaises(SystemExit):
            M.nmtc_rows([head[:-1], ["72001956300"]])


if __name__ == "__main__":
    unittest.main()
