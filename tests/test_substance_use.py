"""Tests for substance_use.py (overdose deaths, drinking, vaping and smoking; decision 125, step 1; docs/substance-use.md)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import substance_use as M  # noqa: E402

ALL = M.DRUGS[0][1]


def od(state, year, month, indicator=ALL, rep=None, pred=None, foot="", period="12 month-ending", pending=None):
    return {"state": state, "year": str(year), "month": M.MONTHS[month - 1], "period": period, "indicator": indicator, "data_value": rep,
            "predicted_value": pred, "percent_pending_investigation": pending, "footnote": foot}


def br(year, loc, topic, question, response, value, lo=None, hi=None, n=None, out="Overall", cat="Overall"):
    return {"year": str(year), "locationabbr": loc, "topic": topic, "question": question, "response": response, "break_out": out, "break_out_category": cat,
            "data_value": None if value is None else str(value), "confidence_limit_low": lo, "confidence_limit_high": hi, "sample_size": n}


def cdi(year, loc, question, value, cat="Overall", strat="Overall", kind="Crude Prevalence"):
    return {"yearstart": str(year), "yearend": str(year), "locationabbr": loc, "question": question, "datavaluetype": kind, "datavalue": str(value),
            "lowconfidencelimit": str(value - 1), "highconfidencelimit": str(value + 1), "stratificationcategory1": cat, "stratification1": strat}


POP = {"2024": {"PR": 3_200_000, "US": 340_000_000}, "2025": {"PR": 3_180_000, "US": 342_000_000}}


class Counts(unittest.TestCase):
    def test_no_count_of_people_under_the_floor(self):
        self.assertEqual(M.FLOOR, 10)
        self.assertEqual([M.count(v) for v in ("9", "9.6", "10", "401", None, "", "x")], [None, 10, 10, 401, None, None, None])

    def test_months_by_name(self):
        self.assertEqual(M.ym({"year": "2026", "month": "June"}), "2026-06")


class Overdose(unittest.TestCase):
    def rows(self):
        r = [od("PR", 2024, 12, rep="600", pred="610"), od("PR", 2025, 1, rep="590", pred="605", foot="Underreported due to incomplete data."),
             od("US", 2024, 12, rep="80000", pred="81000"), od("US", 2025, 1, rep="79000", pred=None),
             od("PR", 2024, 12, M.DRUGS[2][1], rep="400", pred="410"), od("PR", 2025, 1, M.DRUGS[2][1], rep="7", pred="9"),
             od("PR", 2024, 12, M.DRUGS[6][1], rep="3", pred="4"),                          # methadone: all under the floor, so it drops out
             od("PR", 2025, 2, rep="999", period="Calendar year")]                            # not a 12-month-ending row
        return r

    def test_months_drugs_and_the_floor(self):
        o = M.overdose(self.rows(), POP)
        self.assertEqual(o["months"], ["2024-12", "2025-01"])
        self.assertEqual(o["drugs"]["all"], {"reported": [600, 590], "predicted": [610, 605]})
        self.assertEqual(o["drugs"]["synthetic"], {"reported": [400, None], "predicted": [410, None]})
        self.assertNotIn("methadone", o["drugs"])
        self.assertEqual(o["incomplete"], ["2025-01"])

    def test_rates_use_the_estimate_and_the_year_of_the_month(self):
        o = M.overdose(self.rows(), POP)
        self.assertEqual(o["rate"]["pr"], [round(610 / 3_200_000 * 1e5, 1), round(605 / 3_180_000 * 1e5, 1)])
        self.assertEqual(o["rate"]["us"][1], round(79000 / 342_000_000 * 1e5, 1), "the reported count where CDC predicts none")
        self.assertEqual(o["population_years"], ["2024", "2025"])

    def test_a_month_past_the_last_population_year_uses_the_last_year(self):
        o = M.overdose([od("PR", 2026, 6, rep="388", pred="401"), od("US", 2026, 6, rep="70000", pred="72000")], POP)
        self.assertEqual(o["rate"]["pr"], [round(401 / 3_180_000 * 1e5, 1)])


class Adults(unittest.TestCase):
    def test_answers_are_exact_and_groups_put_women_first(self):
        rows = []
        for y, v in ((2023, 10.5), (2025, 9.8)):
            rows.append(br(y, "PR", "Binge Drinking", "Binge drinkers", "Yes", v, "8.9", "10.8", "4100"))
            rows.append(br(y, "PR", "Binge Drinking", "Binge drinkers", "No", 100 - v, n="4000"))
            rows.append(br(y, "UW", "Binge Drinking", "Binge drinkers", "Yes", 14.0))
        rows.append(br(2025, "PR", "Binge Drinking", "Binge drinkers", "Yes", 13.0, "11", "15", "1800", "Male", "Sex"))
        rows.append(br(2025, "PR", "Binge Drinking", "Binge drinkers", "Yes", 7.0, "6", "8", "2300", "Female", "Sex"))
        rows.append(br(2025, "PR", "Binge Drinking", "Binge drinkers", "Yes", None, None, None, "6", "18-24", "Age Group"))
        for key, topic, word, answers in M.ADULTS[1:]:
            q = word or "question"
            rows.append(br(2025, "PR", topic, q, answers[-1], 5.0, "4", "6", "3000"))
        a = M.adults(rows)
        b = a["indicators"][0]
        self.assertEqual(a["years"], [2023, 2025])
        self.assertEqual((b["key"], b["pr"], b["us"], b["n"], b["last"]), ("binge", [10.5, 9.8], [14.0, 14.0], [4100, 4100], 2025))
        self.assertEqual([g[0] for g in b["by"]["sex"]], ["Female", "Male"])
        self.assertEqual(b["by"]["age"], [["18-24", None, None, None, None]], "a suppressed group keeps no respondent count")

    def test_e_cigarettes_keep_current_users_only(self):
        q = "Four-level current e-cigarette user"
        rows = [br(2025, "PR", "E-Cigarette Use", q, r, v, n="3000") for r, v in (("Current e-cigarette user", 1.6), ("Never used e-cigarettes", 90.0),
                                                                                   ("Former e-cigarette user", 8.4))]
        for key, topic, word, answers in M.ADULTS:
            if key != "ecig":
                rows.append(br(2025, "PR", topic, "q", answers[0].capitalize(), 5.0, n="3000"))
        e = next(i for i in M.adults(rows)["indicators"] if i["key"] == "ecig")
        self.assertEqual(e["pr"], [1.6])


class Youth(unittest.TestCase):
    def test_crude_shares_with_the_united_states_and_by_sex(self):
        rows = []
        for key, q in M.YOUTH:
            for y, v in ((2021, 20.0), (2023, 22.6)):
                rows.append(cdi(y, "PR", q, v))
                rows.append(cdi(y, "US", q, v - 1))
                rows.append(cdi(y, "PR", q, 99, kind="Age-adjusted Prevalence"))
            rows.append(cdi(2023, "PR", q, 25.0, "Sex", "Female"))
            rows.append(cdi(2023, "PR", q, 20.0, "Sex", "Male"))
        y = M.youth(rows)
        a = y["indicators"][0]
        self.assertEqual(y["years"], [2021, 2023])
        self.assertEqual((a["pr"], a["us"], a["last"]), ([20.0, 22.6], [19.0, 21.6], 2023))
        self.assertEqual([s[0] for s in a["sex"]], ["Female", "Male"])


class Published(unittest.TestCase):
    """The file on the site, when it is there."""

    @classmethod
    def setUpClass(cls):
        p = M.OUT
        cls.d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def setUp(self):
        if self.d is None:
            self.skipTest("site/data/substance_use.json not built")

    def test_no_published_count_under_the_floor(self):
        o = self.d["overdose"]
        vals = [v for dr in o["drugs"].values() for a in dr.values() for v in a] + o["us"]["reported"] + o["us"]["predicted"]
        self.assertTrue(all(v is None or (isinstance(v, int) and v >= 10) for v in vals))
        for i in self.d["adults"]["indicators"]:
            self.assertTrue(all(v is None or v >= 10 for v in i["n"]))
            for g in i["by"].values():
                self.assertTrue(all(r[4] is None or r[4] >= 10 for r in g))

    def test_months_follow_each_other(self):
        m = self.d["overdose"]["months"]
        for a, b in zip(m, m[1:]):
            y, k = int(a[:4]), int(a[5:])
            self.assertEqual(b, f"{y + k // 12:04d}-{k % 12 + 1:02d}")
        n = len(m)
        o = self.d["overdose"]
        self.assertTrue(all(len(a) == n for dr in o["drugs"].values() for a in dr.values()))
        self.assertTrue(set(o["incomplete"]) <= set(m))

    def test_sources_and_level(self):
        self.assertEqual(set(self.d["sources"]), {"cdc_vsrr_overdose", "cdc_brfss", "cdc_cdi", "census_pep"})
        self.assertIn("as a whole", self.d["notes"]["level"])


if __name__ == "__main__":
    unittest.main()
