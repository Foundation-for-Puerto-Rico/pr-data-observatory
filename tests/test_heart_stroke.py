"""Tests for heart_stroke.py (deaths from heart disease and stroke by municipio, CDC's 3-year rates; decision 114, step 2; docs/heart-stroke-deaths.md)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import heart_stroke as M  # noqa: E402

IDS = ["72001", "72003", "72"]
NAMES = ["Adjuntas", "Aguada", "Puerto Rico"]


def dataset(i, topic, mid, updated="2026-01-01", shift=0.0, drop=()):
    rows = []
    for sex, add in (("Overall", 0), ("Male", 50), ("Female", -40)):
        rows.append({"year": str(mid), "locationabbr": "PR", "locationid": "72", "geographiclevel": "State", "topic": topic, "data_value": str(200 + add + shift),
                     "stratification1": sex, "stratification2": "Overall"})
        rows.append({"year": str(mid), "locationabbr": "US", "locationid": "0", "geographiclevel": "Nation", "topic": topic, "data_value": str(300 + add),
                     "stratification1": sex, "stratification2": "Overall"})
        for k, g in enumerate(("72001", "72003")):
            v = None if (g, sex) in drop else str(180 + 30 * k + add + shift)
            rows.append({"year": str(mid), "locationabbr": "PR", "locationid": g, "geographiclevel": "County", "topic": topic, "data_value": v,
                         "data_value_footnote": None if v else "Insufficient Data", "stratification1": sex, "stratification2": "Overall"})
    rows.append({"year": str(mid), "locationabbr": "PR", "locationid": "72001", "geographiclevel": "County", "topic": topic, "data_value": "999",
                 "stratification1": "Overall", "stratification2": "Hispanic"})   # a row by race or ethnicity is never read
    return {"id": i, "name": topic, "updated": updated, "rows": rows}


class Discover(unittest.TestCase):
    def test_only_the_datasets_of_the_two_causes_by_county(self):
        pages = [{"resultSetSize": 3, "results": [
            {"resource": {"id": "aaaa-1111", "name": "Heart Disease Mortality Data Among US Adults (35+) by State/Territory and County – 2022-2024"}},
            {"resource": {"id": "bbbb-2222", "name": "Stroke Mortality Data Among US Adults (35+) by State/Territory and County"}},
            {"resource": {"id": "cccc-3333", "name": "Rates and Trends in Heart Disease and Stroke Mortality Among US Adults (35+) by County, Age Group, Race/Ethnicity, and Sex"}}]}]
        got = M.discover(lambda url, params: pages[0])
        self.assertEqual([i for i, _ in got], ["aaaa-1111", "bbbb-2222"])

    def test_every_known_dataset_has_a_cause_and_a_window(self):
        self.assertEqual(len(M.KNOWN), 16)
        self.assertEqual(len(set(M.KNOWN.values())), 16)
        for cause in ("hd", "stroke"):
            self.assertEqual(sorted(y for c, y in M.KNOWN if c == cause), [2015, 2016, 2017, 2018, 2019, 2020, 2022, 2023])


class Windows(unittest.TestCase):
    def test_a_window_is_labeled_by_its_last_year(self):
        w = M.windows([dataset("a", "Heart Disease Mortality", 2023), dataset("b", "Stroke Mortality", 2015)])
        self.assertEqual(sorted(w), [("hd", 2024), ("stroke", 2016)])

    def test_a_window_published_twice_keeps_the_dataset_updated_last(self):
        w = M.windows([dataset("old", "Heart Disease Mortality", 2023, "2025-01-01"), dataset("new", "Heart Disease Mortality", 2023, "2026-07-07")])
        self.assertEqual(w[("hd", 2024)]["id"], "new")

    def test_a_dataset_that_is_not_one_cause_and_one_window_stops_the_build(self):
        bad = dataset("x", "Heart Disease Mortality", 2023)
        bad["rows"][0]["year"] = "2022"
        with self.assertRaises(SystemExit):
            M.windows([bad])
        with self.assertRaises(SystemExit):
            M.windows([dataset("y", "Diabetes Mortality", 2023)])


class Assemble(unittest.TestCase):
    def raw(self, **kw):
        sets = [dataset(f"{c}{m}", t, m, **kw) for c, t in (("h", "Heart Disease Mortality"), ("s", "Stroke Mortality")) for m in (2019, 2023)]
        return {"read": "2026-12-01", "sets": sets}

    def test_six_series_with_the_island_last_and_the_nation_apart(self):
        ids = ["72%03d" % (2 * k + 1) for k in range(78)] + ["72"]
        sets = []
        for t in ("Heart Disease Mortality", "Stroke Mortality"):
            for mid in (2019, 2023):
                s = dataset(t[:1] + str(mid), t, mid)
                for sex in ("Overall", "Male", "Female"):
                    s["rows"] += [{"year": str(mid), "locationabbr": "PR", "locationid": g, "geographiclevel": "County", "topic": t, "data_value": "150.04",
                                   "stratification1": sex, "stratification2": "Overall"} for g in ids[2:78]]
                sets.append(s)
        d = M.assemble({"read": "2026-12-01", "sets": sets}, ids, ["m"] * 78 + ["Puerto Rico"])
        self.assertEqual(d["years"], [2020, 2024])
        self.assertEqual([v["key"] for v in d["vars"]], ["hd_deaths", "hd_deaths_m", "hd_deaths_f", "stroke_deaths", "stroke_deaths_m", "stroke_deaths_f"])
        v = d["vars"][0]
        self.assertEqual(v["years"]["2024"][:3], [180.0, 210.0, 150.0])
        self.assertEqual(v["years"]["2024"][-1], 200.0)                      # Puerto Rico's own rate, not smoothed
        self.assertEqual(d["vars"][1]["years"]["2024"][-1], 250.0)
        self.assertEqual(d["notes"]["nation"]["hd_deaths_f"], {"2020": 260.0, "2024": 260.0})
        self.assertEqual(d["notes"]["windows"], {"2020": "2018-2020", "2024": "2022-2024"})
        self.assertEqual(d["notes"]["latest"], "2024")
        self.assertNotIn(999.0, v["years"]["2024"])                          # the row by ethnicity was not read
        for x in d["vars"]:
            self.assertEqual((x["unit"], x["type"], x["family"]), ("per 100,000", "rate", "heart_stroke"))
            self.assertIn("3-year average", x["label"])

    def test_too_few_municipios_stops_the_build(self):
        with self.assertRaises(SystemExit):
            M.assemble(self.raw(), IDS, NAMES)


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not M.OUT.exists():
            raise unittest.SkipTest("heart_stroke_series.json not built")
        cls.d = json.loads(M.OUT.read_text(encoding="utf-8"))
        cls.V = {v["key"]: v for v in cls.d["vars"]}

    def test_shape(self):
        d = self.d
        ids, names = M.geo()
        self.assertEqual((d["geo"]["ids"], d["geo"]["names"]), (ids, names))
        self.assertEqual(len(ids), 79)
        self.assertEqual(ids[-1], "72")
        self.assertEqual(len(d["vars"]), 6)
        self.assertGreaterEqual(len(d["years"]), 8)
        self.assertNotIn(2022, d["years"])                                   # CDC publishes no window 2020-2022
        self.assertEqual(sorted(d["notes"]["windows"]), [str(y) for y in d["years"]])
        for v in d["vars"]:
            self.assertEqual(sorted(v["years"]), [str(y) for y in d["years"]])
            for y, a in v["years"].items():
                self.assertEqual(len(a), 79, (v["key"], y))
                self.assertIsNotNone(a[-1], (v["key"], y))
                self.assertGreaterEqual(sum(x is not None for x in a[:78]), 70, (v["key"], y))

    def test_every_rate_is_plausible(self):
        for v in self.d["vars"]:
            lo, hi = (80, 600) if v["key"].startswith("hd") else (10, 150)
            for y, a in v["years"].items():
                for x in a:
                    self.assertTrue(x is None or lo < x < hi, (v["key"], y, x))

    def test_men_die_of_heart_disease_at_a_higher_rate_than_women_in_every_window(self):
        for y in self.V["hd_deaths"]["years"]:
            m, f, o = (self.V[k]["years"][y][-1] for k in ("hd_deaths_m", "hd_deaths_f", "hd_deaths"))
            self.assertTrue(f < o < m, (y, f, o, m))

    def test_the_nation_is_there_for_every_series_and_window(self):
        for k, v in self.V.items():
            self.assertEqual(sorted(self.d["notes"]["nation"][k]), sorted(v["years"]), k)
            self.assertTrue(all(x is not None for x in self.d["notes"]["nation"][k].values()), k)

    def test_the_figures_the_docs_quote(self):
        if self.d["notes"]["latest"] != "2024":
            self.skipTest("a later window is published: update docs/heart-stroke-deaths.md and this test")
        self.assertEqual(self.V["hd_deaths"]["years"]["2024"][-1], 197.2)
        self.assertEqual(self.V["stroke_deaths"]["years"]["2024"][-1], 39.8)
        self.assertEqual(self.d["notes"]["nation"]["hd_deaths"]["2024"], 315.3)
        self.assertEqual(self.d["notes"]["nation"]["stroke_deaths"]["2024"], 75.9)
        m = [x for x in self.V["hd_deaths"]["years"]["2024"][:78] if x is not None]
        self.assertEqual((min(m), max(m), len(m)), (138.8, 266.3, 78))
        self.assertEqual(self.V["hd_deaths"]["years"]["2016"][-1], 217.1)


if __name__ == "__main__":
    unittest.main()
