"""Tests for cancer_types.py (cancer by type, Puerto Rico and the United States, NCI State Cancer Profiles; decision 114, step 4; docs/cancer-by-type.md)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cancer_types as M  # noqa: E402

INC = '''Incidence Rate Report for Puerto Rico

"All Cancer Sites (All Stages^), 2019-2023"

"All Races (includes Hispanic), Both Sexes, All Ages"

Sorted by Rate

County,FIPS,2023 Rural-Urban Continuum Codes([rural urban note]),"Age-Adjusted Incidence Rate([rate note]) - cases per 100,000","Lower 95% Confidence Interval","Upper 95% Confidence Interval","CI*Rank([rank note])","Lower CI (CI*Rank)","Upper CI (CI*Rank)",Average Annual Count,Recent Trend,"Recent 5-Year Trend ([trend note]) in Incidence Rates","Lower 95% Confidence Interval","Upper 95% Confidence Interval"
"Puerto Rico(2)",72001,Urban,342.3 ,339.8, 344.8,N/A , N/A , N/A,16277,stable,-1.4 ,-3.2, 0.2
"US (SEER+NPCR)(1)",00000,N/A,453.4 ,453.1, 453.7,N/A , N/A , N/A,"1,872,272",falling,-0.6 ,-1.0, -0.2


Notes:
"Data for United States does not include Puerto Rico."
'''
DEATH = '''Death Rate Report for Puerto Rico

"Thyroid, 2020-2024"

"All Races (includes Hispanic), Both Sexes, All Ages"

Sorted by Rate

County,FIPS,2023 Rural-Urban Continuum Codes([rural urban note]),Met Healthy People Objective of ***?,"Age-Adjusted Death Rate([rate note]) - deaths per 100,000","Lower 95% Confidence Interval","Upper 95% Confidence Interval","CI*Rank([rank note])","Lower CI (CI*Rank)","Upper CI (CI*Rank)",Average Annual Count,Recent Trend,"Recent 5-Year Trend ([trend note]) in Death Rates","Lower 95% Confidence Interval","Upper 95% Confidence Interval"
"United States",00000,N/A,***,0.5 ,0.5, 0.5,N/A , N/A , N/A,2137,stable,0.6 ,-0.1, 1.5
"Puerto Rico",72001,Urban,***,* ,*, *,N/A , N/A , N/A,*,*,* ,*, *
'''


class Parse(unittest.TestCase):
    def test_an_incidence_table(self):
        t = M.parse(INC)
        self.assertEqual(t["period"], "2019-2023")
        self.assertEqual(t["pr"], {"rate": 342.3, "lo": 339.8, "hi": 344.8, "count": 16277, "trend": "stable", "trend_pct": -1.4})
        self.assertEqual((t["us"]["rate"], t["us"]["count"], t["us"]["trend"]), (453.4, 1872272, "falling"))

    def test_a_death_table_with_a_suppressed_row(self):
        t = M.parse(DEATH)
        self.assertEqual(t["period"], "2020-2024")
        self.assertEqual(t["pr"], {"rate": None, "lo": None, "hi": None, "count": None, "trend": None, "trend_pct": None})
        self.assertEqual((t["us"]["rate"], t["us"]["lo"], t["us"]["count"]), (0.5, 0.5, 2137))

    def test_the_form_the_site_returns_for_a_query_it_cannot_serve_is_not_a_table(self):
        self.assertIsNone(M.parse("\t\t\n\n<!DOCTYPE HTML>\n<html lang=\"en\"><title>State Cancer Profiles</title>"))
        self.assertIsNone(M.parse(""))

    def test_the_addresses_ask_for_puerto_rico_all_races_all_ages(self):
        for kind in ("incidence", "deaths"):
            u = M.url(kind, "047", "2")
            for part in ("stateFIPS=72", "cancer=047", "race=00", "sex=2", "age=001", "year=0", "output=1"):
                self.assertIn(part, u)
        self.assertIn("/incidencerates/", M.url("incidence", "001", "0"))
        self.assertIn("/deathrates/", M.url("deaths", "001", "0"))

    def test_the_list_of_types(self):
        keys = [s[1] for s in M.SITES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len({s[0] for s in M.SITES}), len(M.SITES))
        self.assertEqual(M.SITES[0][:2], ("001", "all"))
        self.assertEqual({s[1]: s[3] for s in M.SITES if s[3]}, {"prostate": "1", "breast": "2", "uterus": "2", "cervix": "2", "ovary": "2"})


class Assemble(unittest.TestCase):
    def raw(self, period="2020-2024"):
        row = {"rate": 10.0, "lo": 9.0, "hi": 11.0, "count": 100, "trend": "stable", "trend_pct": 0.0}
        T = {}
        for code, key, name, only in M.SITES:
            for sex in M.SEXES.values():
                if only and sex != M.SEXES[only]:
                    continue
                T[f"{key}|{sex}|incidence"] = {"period": "2019-2023", "pr": dict(row), "us": dict(row)}
                T[f"{key}|{sex}|deaths"] = {"period": period, "pr": dict(row), "us": dict(row)}
        return {"read": "2026-12-01", "tables": T}

    def test_shape(self):
        d = M.assemble(self.raw())
        self.assertEqual(len(d["types"]), len(M.SITES))
        self.assertEqual(d["notes"]["periods"], {"incidence": "2019-2023", "deaths": "2020-2024"})
        by = {t["key"]: t for t in d["types"]}
        self.assertEqual(sorted(by["lung"]["by"]), ["all", "men", "women"])
        self.assertEqual((sorted(by["prostate"]["by"]), by["prostate"]["only"]), (["men"], "men"))
        self.assertEqual((sorted(by["breast"]["by"]), by["breast"]["only"]), (["women"], "women"))

    def test_tables_of_two_periods_stop_the_build(self):
        raw = self.raw()
        raw["tables"]["lung|all|deaths"]["period"] = "2019-2023"
        with self.assertRaises(SystemExit):
            M.assemble(raw)

    def test_a_missing_table_stops_the_build(self):
        raw = self.raw()
        del raw["tables"]["lung|men|incidence"]
        with self.assertRaises(SystemExit):
            M.assemble(raw)


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not M.OUT.exists():
            raise unittest.SkipTest("cancer_types.json not built")
        cls.d = json.loads(M.OUT.read_text(encoding="utf-8"))
        cls.T = {t["key"]: t for t in cls.d["types"]}

    def test_shape(self):
        self.assertEqual([t["key"] for t in self.d["types"]], [s[1] for s in M.SITES])
        self.assertIn("nci_scp", self.d["sources"])
        for k in ("incidence", "deaths"):
            self.assertRegex(self.d["notes"]["periods"][k], r"^\d{4}-\d{4}$")

    def test_every_rate_lies_in_its_interval_and_deaths_are_below_cases(self):
        for t in self.d["types"]:
            for sex, c in t["by"].items():
                for kind in ("incidence", "deaths"):
                    for place in ("pr", "us"):
                        x = c[kind][place]
                        self.assertIsNotNone(x, (t["key"], sex, kind, place))
                        if x["rate"] is not None:
                            self.assertTrue(0 <= x["lo"] <= x["rate"] <= x["hi"], (t["key"], sex, kind, place, x))
                            self.assertTrue(x["count"] is None or x["count"] >= 3, (t["key"], x))   # the source shows no figure from fewer than 16 cases in five years
                i, d = c["incidence"]["pr"]["rate"], c["deaths"]["pr"]["rate"]
                if i is not None and d is not None:
                    self.assertLess(d, i, (t["key"], sex))

    def test_all_cancers_is_above_every_type(self):
        for sex in ("all", "men", "women"):
            top = self.T["all"]["by"][sex]["incidence"]["pr"]["rate"]
            for t in self.d["types"][1:]:
                if sex in t["by"] and t["by"][sex]["incidence"]["pr"]["rate"] is not None:
                    self.assertLess(t["by"][sex]["incidence"]["pr"]["rate"], top, (t["key"], sex))

    def test_the_figures_the_docs_quote(self):
        if self.d["notes"]["periods"] != {"incidence": "2019-2023", "deaths": "2020-2024"}:
            self.skipTest("a later period is published: update docs/cancer-by-type.md and this test")
        a = self.T["all"]["by"]["all"]
        self.assertEqual((a["incidence"]["pr"]["rate"], a["incidence"]["us"]["rate"], a["deaths"]["pr"]["rate"], a["deaths"]["us"]["rate"]), (342.3, 453.4, 98.6, 143.2))
        self.assertEqual((self.T["prostate"]["by"]["men"]["incidence"]["pr"]["rate"], self.T["lung"]["by"]["all"]["incidence"]["pr"]["rate"]), (140.4, 14.4))


if __name__ == "__main__":
    unittest.main()
