"""Beach water sampling points (beach_water.py): the published file and the rules of the build."""
import json
import unittest
from pathlib import Path

import beach_water as B

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "site" / "data" / "beach_water.geojson"
HEAD = "OrganizationIdentifier,MonitoringLocationIdentifier,MonitoringLocationName,LatitudeMeasure,LongitudeMeasure,CountyCode\n"
RHEAD = "MonitoringLocationIdentifier,ActivityStartDate,CharacteristicName,ResultMeasureValue,ResultMeasure/MeasureUnitCode\n"


class FakeMunis:
    name_of = {"72127": "San Juan"}

    def at(self, lon, lat):
        return "72127"


def run(rows, stations=("A", "B")):
    st = HEAD + "".join(f"PR_BEACH_WQX,{s},Beach {s},18.46,-66.08,127\n" for s in stations)
    return B.compute(st, RHEAD + "".join(",".join(r) + "\n" for r in rows), FakeMunis())


class Rules(unittest.TestCase):
    def test_counts_and_the_last_sample(self):
        feats, notes, newest = run([("A", "2025-03-01", "Enterococcus", "10", "cfu/100mL"), ("A", "2025-06-01", "Enterococcus", '"1,200"', "cfu/100mL"),
                                    ("A", "2024-02-01", "Enterococcus", "70", "cfu/100mL"), ("A", "2025-06-01", "Enterococcus", "31", "cfu/100mL")])
        p = feats[0]["properties"]
        self.assertEqual((p["results"], p["first"], p["last"], p["last_value"], p["highest"], p["above"]), (4, "2024-02-01", "2025-06-01", 1200.0, 1200.0, 1))
        self.assertEqual(newest, "2025-06-01")
        self.assertEqual(notes["period"], ["2024-01-01", "2025-06-01"])
        self.assertNotIn("unquantified", p)

    def test_exactly_the_action_value_is_not_above_it(self):
        feats, _, _ = run([("A", "2025-03-01", "Enterococcus", "70", "cfu/100mL"), ("A", "2025-03-08", "Enterococcus", "71", "cfu/100mL")])
        self.assertEqual(feats[0]["properties"]["above"], 1)

    def test_a_point_with_only_old_samples_is_left_out_not_carried_forward(self):
        feats, notes, _ = run([("A", "2025-03-01", "Enterococcus", "10", "cfu/100mL"), ("B", "2017-06-20", "Enterococcus", "5", "cfu/100mL")])
        self.assertEqual([f["properties"]["wqp"] for f in feats], ["A"])
        self.assertEqual(notes["left_out"], ["B"])

    def test_a_result_with_no_number_is_never_counted_as_below_the_value(self):
        feats, _, _ = run([("A", "2025-03-01", "Enterococcus", "", ""), ("A", "2025-03-08", "Enterococcus", "10", "cfu/100mL")])
        p = feats[0]["properties"]
        self.assertEqual((p["results"], p["unquantified"], p["above"], p["highest"]), (2, 1, 0, 10.0))
        feats, _, _ = run([("A", "2025-03-01", "Enterococcus", "", "")])
        p = feats[0]["properties"]
        self.assertNotIn("last_value", p)
        self.assertNotIn("highest", p)
        self.assertEqual(p["unquantified"], 1)

    def test_other_measures_are_not_read_and_an_unknown_unit_stops_the_build(self):
        feats, _, _ = run([("A", "2025-03-01", "Enterococcus", "10", "cfu/100mL"), ("A", "2025-03-01", "pH", "8.1", "None")])
        self.assertEqual(feats[0]["properties"]["results"], 1)
        with self.assertRaises(SystemExit):
            run([("A", "2025-03-01", "Enterococcus", "10", "mg/L")])


    def test_the_yearly_history_starts_in_2020_and_adds_no_point(self):
        feats, notes, _ = run([("A", "2025-03-01", "Enterococcus", "10", "cfu/100mL"), ("A", "2021-05-01", "Enterococcus", "300", "cfu/100mL"),
                               ("A", "2021-06-01", "Enterococcus", "70", "cfu/100mL"), ("A", "2019-06-01", "Enterococcus", "900", "cfu/100mL"),
                               ("B", "2022-06-20", "Enterococcus", "5", "cfu/100mL")])
        self.assertEqual([f["properties"]["wqp"] for f in feats], ["A"], "a point with results only before the period stays out")
        self.assertEqual(notes["left_out"], ["B"])
        p = feats[0]["properties"]
        self.assertEqual(p["by_year"], [{"year": 2021, "results": 2, "above": 1, "highest": 300.0}, {"year": 2025, "results": 1, "above": 0, "highest": 10.0}])
        self.assertEqual((p["results"], p["highest"]), (1, 10.0), "the point's own counts stay those of the period")
        self.assertEqual(notes["history"]["years"], [{"year": 2021, "points": 1, "results": 2, "above": 1}, {"year": 2025, "points": 1, "results": 1, "above": 0}])

    def test_a_year_with_no_number_says_nothing_about_the_value(self):
        feats, _, _ = run([("A", "2025-03-01", "Enterococcus", "10", "cfu/100mL"), ("A", "2022-03-01", "Enterococcus", "", "")])
        self.assertEqual(feats[0]["properties"]["by_year"][0], {"year": 2022, "results": 1, "unquantified": 1})
        # the island history too: a year with no numeric result has no count above 70 (None), not 0 (review of PR 344)
        _, notes, _ = run([("A", "2025-03-01", "Enterococcus", "10", "cfu/100mL"), ("A", "2022-03-01", "Enterococcus", "", "")])
        self.assertEqual(notes["history"]["years"][0], {"year": 2022, "points": 1, "results": 1, "above": None, "unquantified": 1})


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(FILE.read_text(encoding="utf-8"))
        cls.p = [f["properties"] for f in cls.d["features"]]

    def test_the_file_says_how_old_it_is(self):
        d = self.d
        self.assertEqual(d["vintage"], d["as_of"])
        self.assertEqual(d["vintage"], max(p["last"] for p in self.p), "vintage is the newest sample, not the day of the build")
        self.assertEqual(d["notes"]["period"][1], d["vintage"])
        self.assertIn("not a notice", d["notes"]["not_a_notice"])
        self.assertEqual(d["notes"]["action_value"], 70)

    def test_every_point_has_its_own_dates_and_counts(self):
        start, end = self.d["notes"]["period"]
        self.assertGreaterEqual(len(self.p), B.FLOOR)
        for p in self.p:
            self.assertTrue(start <= p["first"] <= p["last"] <= end, p["wqp"])
            self.assertGreaterEqual(p["results"], 1)
            self.assertLessEqual(p["above"], p["results"])
            self.assertTrue(p["geoid"].startswith("72"))
            self.assertNotIn("safe", json.dumps(p).lower())
        self.assertEqual(self.d["notes"]["results"], sum(p["results"] for p in self.p))
        self.assertEqual(self.d["notes"]["above"], sum(p["above"] for p in self.p))
        self.assertEqual(len({p["wqp"] for p in self.p}), len(self.p))

    def test_the_history_matches_the_period_where_they_overlap(self):
        first = int(self.d["notes"]["period"][0][:4])
        for p in self.p:
            years = [r["year"] for r in p["by_year"]]
            self.assertEqual(years, sorted(set(years)), p["wqp"])
            self.assertGreaterEqual(years[0], B.HISTORY_FROM)
            inside = [r for r in p["by_year"] if r["year"] >= first]
            self.assertEqual(sum(r["results"] for r in inside), p["results"], p["wqp"])
            self.assertEqual(sum(r.get("above", 0) for r in inside), p["above"], p["wqp"])
            for r in p["by_year"]:
                self.assertGreaterEqual(r["results"], 1)
                self.assertLessEqual(r.get("above", 0), r["results"])
        h = self.d["notes"]["history"]
        self.assertEqual(h["from"], B.HISTORY_FROM)
        for y in h["years"]:
            self.assertEqual(y["results"], sum(r["results"] for p in self.p for r in p["by_year"] if r["year"] == y["year"]))

    def test_a_point_left_out_is_not_in_the_file(self):
        self.assertFalse(set(self.d["notes"]["left_out"]) & {p["wqp"] for p in self.p})


class Earlier(unittest.TestCase):
    """The years 2008 to 2019: a result with no number is read from the laboratory's limit only when the limit settles it."""
    HEAD = "MonitoringLocationIdentifier,ActivityStartDate,CharacteristicName,ResultMeasureValue,ResultMeasure/MeasureUnitCode,ResultDetectionConditionText,DetectionQuantitationLimitMeasure/MeasureValue,DetectionQuantitationLimitMeasure/MeasureUnitCode\n"

    def rows(self, rows):
        return B.earlier(self.HEAD + "".join(",".join(r) + "\n" for r in rows), {"A"})

    def test_a_limit_settles_a_result_only_when_it_can(self):
        got = self.rows([("A", "2016-03-01", "Enterococcus", "80", "#/100mL", "", "", ""),
                         ("A", "2016-03-08", "Enterococcus", "70", "#/100mL", "", "", ""),
                         ("A", "2016-03-15", "Enterococcus", "", "", B.BELOW, "10", "#/100mL"),      # under 10: not above 70
                         ("A", "2016-03-22", "Enterococcus", "", "", B.BELOW, "70", "#/100mL"),      # under 70: not above 70
                         ("A", "2016-03-29", "Enterococcus", "", "", B.ABOVE, "240", "#/100mL"),     # over 240: above 70
                         ("A", "2016-04-05", "Enterococcus", "", "", B.ABOVE, "70", "#/100mL"),      # over 70: above 70
                         ("A", "2016-04-12", "Enterococcus", "", "", B.ABOVE, "1", "#/100mL"),       # over 1: not settled
                         ("A", "2016-04-19", "Enterococcus", "", "", B.BELOW, "240", "#/100mL"),     # under 240: not settled
                         ("A", "2016-04-26", "Enterococcus", "", "", "Not Reported", "", ""),
                         ("A", "2016-05-03", "Enterococcus", "", "", B.BELOW, "", "")])
        self.assertEqual(got, {"A": [{"year": 2016, "results": 10, "above": 3, "highest": 80.0, "below_limit": 2, "above_limit": 2, "untold": 4}]})

    def test_only_the_points_of_the_file_and_only_the_years_before_the_history(self):
        got = self.rows([("A", "2007-12-31", "Enterococcus", "5", "#/100mL", "", "", ""), ("A", "2020-01-02", "Enterococcus", "5", "#/100mL", "", "", ""),
                         ("B", "2015-01-02", "Enterococcus", "5", "#/100mL", "", "", ""), ("A", "2015-01-02", "Enterococcus", "5", "#/100mL", "", "", ""),
                         ("A", "2015-01-09", "Total coliform", "900", "#/100mL", "", "", "")])
        self.assertEqual(got, {"A": [{"year": 2015, "results": 1, "above": 0, "highest": 5.0}]})

    def test_an_unknown_unit_stops_the_build(self):
        for row in (("A", "2015-01-02", "Enterococcus", "5", "mg/L", "", "", ""), ("A", "2015-01-02", "Enterococcus", "", "", B.BELOW, "10", "mg/L")):
            with self.assertRaises(SystemExit):
                self.rows([row])

    def test_the_published_years(self):
        d = json.loads(FILE.read_text(encoding="utf-8"))
        e = d["notes"]["earlier"]
        self.assertEqual((e["from"], e["to"], e["no_result_in"]), (2008, 2019, [2013, 2014]))
        self.assertEqual([y["year"] for y in e["years"]], [2008, 2009, 2010, 2011, 2012, 2015, 2016, 2017, 2018, 2019])
        for f in ("results", "above", "below_limit", "above_limit", "untold"):
            for y in e["years"]:
                self.assertEqual(y.get(f, 0), sum(r.get(f, 0) for x in d["features"] for r in x["properties"].get("earlier") or [] if r["year"] == y["year"]), (y["year"], f))
        for x in d["features"]:
            p = x["properties"]
            for r in p.get("earlier") or []:
                self.assertTrue(2008 <= r["year"] <= 2019 and r["results"] > 0, p["wqp"])
                self.assertLessEqual(r.get("above_limit", 0), r["above"])
                self.assertLessEqual(r["above"] + r.get("below_limit", 0) + r.get("untold", 0), r["results"])
            self.assertFalse({r["year"] for r in p.get("earlier") or []} & {r["year"] for r in p.get("by_year") or []}, p["wqp"])
        self.assertIn("70 is the program's value today", e["note"])

    def test_without_the_fuller_profile_nothing_earlier_is_written(self):
        feats, notes, _ = run([("A", "2025-03-01", "Enterococcus", "10", "cfu/100mL")])
        self.assertNotIn("earlier", notes)
        self.assertNotIn("earlier", feats[0]["properties"])


class MapLayer(unittest.TestCase):
    """The map layer (site/js/core/facilities.js, key beachwater): a record of past samples must not read as a notice."""

    @classmethod
    def setUpClass(cls):
        cls.js = (ROOT / "site" / "js" / "core" / "facilities.js").read_text(encoding="utf-8")
        cls.layer = next(line for line in cls.js.splitlines() if line.strip().startswith("beachwater: {"))
        start = cls.js.index("function beachPopup(")
        cls.popup = cls.js[start:cls.js.index("\n  }", start)]

    def test_every_point_has_one_color(self):
        self.assertNotIn("sized", self.layer, "a color by result would draw a point as safe or unsafe")
        self.assertNotIn("measures", self.layer)

    def test_the_popup_leads_with_the_date_of_the_last_sample_and_says_it_is_no_notice(self):
        self.assertLess(self.popup.index("Last sample: {d}"), self.popup.index("were above"))
        self.assertIn("A record of past samples, not a notice about the water today.", self.popup)

    def test_a_missing_count_is_left_out_not_shown_as_zero(self):
        for field in ("p.last_value != null", "p.results != null && p.above != null", "p.highest != null"):
            self.assertIn(field, self.popup)


if __name__ == "__main__":
    unittest.main()
