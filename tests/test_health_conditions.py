"""Tests for health_conditions.py (adults with each chronic condition, CDC BRFSS; decision 114, step 1; docs/health-conditions.md)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import health_conditions as M  # noqa: E402


def row(year, loc, topic, question, response, value, lo=None, hi=None, n=None, cat="Overall", out="Overall", kind="Crude Prevalence"):
    return {"year": str(year), "locationabbr": loc, "topic": topic, "question": question, "response": response, "break_out": out, "break_out_category": cat,
            "data_value": None if value is None else str(value), "confidence_limit_low": lo, "confidence_limit_high": hi, "sample_size": n, "data_value_type": kind}


class Pick(unittest.TestCase):
    def test_yes_is_exact_so_diabetes_in_pregnancy_is_another_answer(self):
        rows = [row(2025, "PR", "Diabetes", "Have you ever been told by a doctor that you have diabetes?", r, 1) for r in
                ("Yes", "Yes, pregnancy-related", "No", "No, pre-diabetes or borderline diabetes")]
        self.assertEqual([x["response"] for x in M.pick(rows, "Diabetes", "", "yes")], ["Yes"])
        self.assertEqual([x["response"] for x in M.pick(rows, "Diabetes", "", "no")], ["No"])

    def test_other_answers_match_by_how_they_start_and_the_question_by_a_word(self):
        rows = [row(2025, "PR", "BMI Categories", "Weight classification by Body Mass Index (BMI)", "Obese (BMI 30.0 - 99.8)", 1),
                row(2025, "PR", "BMI Categories", "Weight classification by Body Mass Index (BMI)", "Overweight (BMI 25.0-29.9)", 1),
                row(2025, "PR", "Cardiovascular Disease", "Ever told you had a stroke?", "Yes", 1),
                row(2025, "PR", "Cardiovascular Disease", "Ever told you had a heart attack?", "Yes", 1)]
        self.assertEqual(len(M.pick(rows, "BMI Categories", "", "obese")), 1)
        self.assertEqual([x["question"] for x in M.pick(rows, "Cardiovascular Disease", "stroke", "yes")], ["Ever told you had a stroke?"])

    def test_every_indicator_has_its_own_key(self):
        keys = [i[0] for i in M.INDICATORS]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual({i[1] for i in M.INDICATORS}, {"condition", "status", "risk"})


class Median(unittest.TestCase):
    def test_the_median_is_over_the_states_and_dc_only(self):
        q = ("Diabetes", "q", "Yes")
        rows = [row(2025, s, *q, v, kind="Age-adjusted Prevalence") for s, v in (("AL", 10), ("AK", 12), ("DC", 20), ("PR", 99), ("GU", 99), ("US", 99))]
        rows.append(row(2025, "NY", *q, None, kind="Age-adjusted Prevalence"))                    # a state with no value is left out
        rows.append(row(2025, "TX", *q, 50, cat="Sex", out="Male", kind="Age-adjusted Prevalence"))   # a breakdown is not the state's value
        out = M.state_median(rows)
        self.assertEqual(len(out), 1)
        self.assertEqual((out[0]["locationabbr"], out[0]["data_value"], out[0]["sample_size"]), ("UW", 12.0, 3))

    def test_an_even_number_of_states_gives_the_mean_of_the_two_in_the_middle(self):
        rows = [row(2025, s, "Diabetes", "q", "Yes", v) for s, v in (("AL", 10), ("AK", 11), ("AZ", 12), ("AR", 20))]
        self.assertEqual(M.state_median(rows)[0]["data_value"], 11.5)


class Counts(unittest.TestCase):
    def test_no_number_of_respondents_under_the_floor(self):
        self.assertEqual(M.FLOOR, 10)
        self.assertEqual([M.count(v) for v in ("9", "10", "715", None, "", "x")], [None, 10, 715, None, None, None])

    def test_the_order_of_the_groups(self):
        ages = ["65+", "18-24", "45-54", "25-34"]
        self.assertEqual(sorted(ages, key=lambda a: M.order("age", a)), ["18-24", "25-34", "45-54", "65+"])
        inc = ["$50,000-$99,999", "Less than $15,000", "$200,000+", "$15,000-$24,999"]
        self.assertEqual(sorted(inc, key=lambda a: M.order("income", a)), ["Less than $15,000", "$15,000-$24,999", "$50,000-$99,999", "$200,000+"])
        edu = ["College graduate", "Less than H.S.", "Some post-H.S.", "H.S. or G.E.D."]
        self.assertEqual(sorted(edu, key=lambda a: M.order("education", a)), ["Less than H.S.", "H.S. or G.E.D.", "Some post-H.S.", "College graduate"])


class Assemble(unittest.TestCase):
    def test_a_small_file(self):
        crude, adj = [], []
        for key, kind, topic, word, resp in M.INDICATORS:
            q = f"Question about {word or topic}"
            r = {"yes": "Yes", "no": "No"}.get(resp, resp.capitalize() + " (more)")
            for y, v in ((2023, 10.0), (2025, 12.34)):
                crude.append(row(y, "PR", topic, q, r, v, "9.1", "15.2", "400"))
                crude.append(row(y, "UW", topic, q, r, v - 2))
                adj.append(row(y, "PR", topic, q, r, v - 1, kind="Age-adjusted Prevalence"))
                adj.append(row(y, "UW", topic, q, r, v - 3, kind="Age-adjusted Prevalence"))
            crude.append(row(2025, "PR", topic, q, r, 14, "10", "18", "120", "Sex", "Male"))
            crude.append(row(2025, "PR", topic, q, r, 11, "8", "14", "280", "Sex", "Female"))
            crude.append(row(2025, "PR", topic, q, r, None, None, None, "7", "Age Group", "18-24"))     # CDC suppressed it
            crude.append(row(2025, "PR", topic, q, r, 30, "20", "40", "200", "Age Group", "65+"))
            crude.append(row(2023, "PR", topic, q, r, 99, "1", "2", "50", "Sex", "Male"))               # an earlier year's group is not shown
        d = M.assemble({"read": "2026-11-30", "crude": crude, "adjusted": adj})
        self.assertEqual(d["years"], [2023, 2025])
        self.assertEqual(len(d["indicators"]), len(M.INDICATORS))
        i = d["indicators"][0]
        self.assertEqual((i["first"], i["last"], i["by_year"]), (2023, 2025, 2025))
        self.assertEqual((i["pr"], i["us"], i["pr_adj"], i["us_adj"]), ([10.0, 12.3], [8.0, 10.3], [9.0, 11.3], [7.0, 9.3]))
        self.assertEqual((i["lo"][1], i["hi"][1], i["n"][1]), (9.1, 15.2, 400))
        self.assertEqual(i["by"]["sex"], [["Female", 11.0, 8.0, 14.0, 280], ["Male", 14.0, 10.0, 18.0, 120]])
        self.assertEqual(i["by"]["age"], [["18-24", None, None, None, None], ["65+", 30.0, 20.0, 40.0, 200]])   # the suppressed group keeps no count either
        self.assertEqual(i["by"]["income"], [])

    def test_an_indicator_with_no_puerto_rico_value_stops_the_build(self):
        with self.assertRaises(SystemExit):
            M.assemble({"read": "2026-11-30", "crude": [row(2025, "PR", "Diabetes", "q", "Yes", 12)], "adjusted": []})


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not M.OUT.exists():
            raise unittest.SkipTest("health_conditions.json not built")
        cls.d = json.loads(M.OUT.read_text(encoding="utf-8"))
        cls.I = {i["key"]: i for i in cls.d["indicators"]}

    def test_shape(self):
        d = self.d
        self.assertEqual([i["key"] for i in d["indicators"]], [i[0] for i in M.INDICATORS])
        self.assertEqual(d["years"][0], M.FIRST_YEAR)
        self.assertEqual(d["years"], list(range(d["years"][0], d["years"][-1] + 1)))
        self.assertIn("cdc_brfss", d["sources"])
        for i in d["indicators"]:
            for f in ("pr", "lo", "hi", "n", "us", "pr_adj", "us_adj"):
                self.assertEqual(len(i[f]), len(d["years"]), (i["key"], f))
            self.assertEqual(set(i["by"]), {"sex", "age", "income", "education"})
            self.assertEqual(i["by_year"], i["last"])

    def test_every_share_is_a_percent_inside_its_interval(self):
        for i in self.d["indicators"]:
            for v, lo, hi in zip(i["pr"], i["lo"], i["hi"]):
                if v is None:
                    continue
                self.assertTrue(0 < lo <= v <= hi < 100, (i["key"], lo, v, hi))
            for g in (g for v in i["by"].values() for g in v):
                if g[1] is not None:
                    self.assertTrue(0 <= g[2] <= g[1] <= g[3] <= 100, (i["key"], g))

    def test_the_latest_year_has_puerto_rico_and_the_median_state_on_both_bases(self):
        for i in self.d["indicators"]:
            k = self.d["years"].index(i["last"])
            for f in ("pr", "us", "pr_adj", "us_adj"):
                self.assertIsNotNone(i[f][k], (i["key"], f))
            self.assertGreaterEqual(i["last"], self.d["years"][-1] - 1, i["key"])   # asked every year or every other year

    def test_no_small_count_of_people_is_published(self):
        for i in self.d["indicators"]:
            for n in i["n"]:
                self.assertTrue(n is None or n >= M.FLOOR, (i["key"], n))
            for g in (g for v in i["by"].values() for g in v):
                self.assertTrue(g[4] is None or g[4] >= M.FLOOR, (i["key"], g))
                if g[1] is None:
                    self.assertIsNone(g[4], (i["key"], g))

    def test_blood_pressure_and_cholesterol_are_asked_in_odd_years(self):
        for key in ("hypertension", "cholesterol"):
            for y, v in zip(self.d["years"], self.I[key]["pr"]):
                self.assertEqual(v is not None, y % 2 == 1, (key, y))

    def test_the_groups_are_in_their_own_order(self):
        i = self.I["diabetes"]
        self.assertEqual([g[0] for g in i["by"]["sex"]], ["Female", "Male"])
        self.assertEqual([g[0] for g in i["by"]["age"]][0], "18-24")
        self.assertEqual([g[0] for g in i["by"]["age"]][-1], "65+")
        self.assertTrue(i["by"]["income"][0][0].lower().startswith("less"))
        self.assertEqual([g[0] for g in i["by"]["education"]], ["Less than H.S.", "H.S. or G.E.D.", "Some post-H.S.", "College graduate"])

    def test_the_figures_the_page_and_the_docs_quote(self):
        if self.d["years"][-1] != 2025:
            self.skipTest("a later survey year is published: update docs/health-conditions.md and this test")
        k = self.d["years"].index(2025)
        dia, bp = self.I["diabetes"], self.I["hypertension"]
        self.assertEqual((dia["pr"][k], dia["lo"][k], dia["hi"][k], dia["us"][k], dia["pr_adj"][k], dia["us_adj"][k]), (18.1, 16.2, 20.0, 12.2, 15.1, 10.5))
        self.assertEqual((bp["pr"][k], bp["us"][k], bp["pr_adj"][k], bp["us_adj"][k]), (46.0, 34.1, 40.3, 30.5))
        self.assertEqual((self.I["smoking"]["pr"][k], self.I["smoking"]["us"][k]), (6.8, 10.6))


if __name__ == "__main__":
    unittest.main()
