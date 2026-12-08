"""Tests for substance_deaths.py (overdose and alcohol-induced deaths by municipio, 2017-2021, counted from the death records; decision 125, step 2; docs/substance-deaths.md)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import substance_deaths as M  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data" / "substance_deaths_series.json"
NAMES = ["Adjuntas", "Añasco", "Puerto Rico"]


def old(year, place, age, code, *mentioned):   # a row of the 2017-2019 file, with the codes of its cause lines
    r = {"DeathDate_Year": str(year), "ResidencePlace": place, "Age": str(age), "AgeUnit": "Years", "AcmeUnderlyingCauseCode": code}
    for i, c in enumerate(mentioned):
        r[f"DeathCause_{'I' * (i + 1)} (ID)"] = c
    return r


class Codes(unittest.TestCase):
    def test_overdose_is_cdcs_list_of_underlying_causes(self):
        for c in ("X40", "X44.0", "X420", "X60", "X644", "X85", "Y10", "Y14"):
            self.assertEqual(M.keys_of(c), ["overdose"], c)
        for c in ("X45", "X39", "X46", "X65", "X84", "Y15", "T401", "F11"):
            self.assertNotIn("overdose", M.keys_of(c), c)

    def test_alcohol_induced_is_cdcs_list(self):
        for c in ("E244", "F10", "F102", "G312", "G621", "G721", "I426", "K292", "K70", "K703", "K852", "K860", "R780", "X45", "X65", "Y15"):
            self.assertEqual(M.keys_of(c), ["alcohol"], c)
        for c in ("E24", "G31", "I42", "K29", "K85", "K86", "K74", "R78", "F11"):
            self.assertEqual(M.keys_of(c), [], c)

    def test_a_death_counts_under_one_cause_at_most(self):
        for c in ("X42", "X45", "K70", "I219", "", None):
            self.assertLessEqual(len(M.keys_of(c)), 1)


class Counting(unittest.TestCase):
    def test_residents_only_by_municipio_age_and_drug(self):
        rows = [old(2019, "PUERTO RICO, ADJUNTAS", 34, "X42", "T404", "T405"),   # fentanyl and cocaine
                old(2019, "PUERTO RICO, AÑASCO", 50, "X44", "T436"),              # a psychostimulant
                old(2020, "PUERTO RICO, DESCONOCIDO", 60, "X41"),                 # no municipio, no drug named
                old(2020, "FLORIDA, ORLANDO", 40, "X42", "T404"),                 # not a resident
                old(2021, "PUERTO RICO, ADJUNTAS", 70, "K703"),                   # alcoholic liver disease
                old(2016, "PUERTO RICO, ADJUNTAS", 70, "K703"),                   # outside the years
                old(2021, "PUERTO RICO, ADJUNTAS", 70, "I219")]                   # neither cause
        C, Y, T = M.count(rows, NAMES)
        self.assertEqual([sum(C["overdose"][i]) for i in range(3)], [1, 1, 3])
        self.assertEqual([sum(C["alcohol"][i]) for i in range(3)], [1, 0, 1])
        self.assertEqual(T["municipio_unknown"]["overdose"], 1)
        self.assertEqual(Y["overdose"], {"2017": 0, "2018": 0, "2019": 2, "2020": 1, "2021": 0})
        self.assertEqual((Y["od_synthetic"]["2019"], Y["od_cocaine"]["2019"], Y["od_psychostimulants"]["2019"], Y["od_any_opioid"]["2019"]), (1, 1, 1, 1))
        self.assertEqual(Y["od_no_drug"]["2020"], 1)
        self.assertEqual(Y["alc_liver"]["2021"], 1)
        self.assertEqual(C["overdose"][0][6], 1, "34 years is the 30-34 group")


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not OUT.exists():
            raise unittest.SkipTest("substance_deaths_series.json is not built")
        cls.D = json.loads(OUT.read_text(encoding="utf-8"))

    def test_four_series_for_78_municipios_and_the_island(self):
        D = self.D
        self.assertEqual([v["key"] for v in D["vars"]], ["deaths_overdose", "deaths_overdose_rate", "deaths_alcohol", "deaths_alcohol_rate"])
        self.assertEqual(len(D["geo"]["ids"]), 79)
        self.assertEqual(D["geo"]["ids"][-1], "72")
        for v in D["vars"]:
            self.assertEqual(len(v["years"][D["notes"]["label"]]), 79, v["key"])
            self.assertEqual(v["group"], "Health · Overdose and alcohol-induced deaths, 2017-2021")

    def test_no_count_under_10_no_rate_from_fewer_than_20_and_no_small_count_given_away(self):
        D, y = self.D, self.D["notes"]["label"]
        V = {v["key"]: v["years"][y] for v in D["vars"]}
        for c in ("overdose", "alcohol"):
            n, r = V[f"deaths_{c}"], V[f"deaths_{c}_rate"]
            self.assertTrue(all(x is None or x >= 10 for x in n), c)
            for k in range(79):
                if r[k] is not None:
                    self.assertIsNotNone(n[k], (c, k))
                    self.assertGreaterEqual(n[k], 20, (c, k))
            hidden = sum(x is None for x in n[:-1])
            self.assertNotEqual(hidden, 1, f"{c}: one hidden municipio could be worked out from the island's total")
        for w, d in D["notes"]["by_year"].items():
            self.assertTrue(all(x is None or x >= 10 for x in d.values()), w)

    def test_the_island_and_the_check(self):
        N = self.D["notes"]
        for c in ("overdose", "alcohol"):
            self.assertEqual(sum(N["by_year"][c].values()), N["island"][c]["deaths"])
        self.assertEqual(N["island"]["overdose"]["deaths"], self.D["vars"][0]["years"][N["label"]][-1])
        ck = N["check"]["years"]
        self.assertEqual(sorted(ck), [str(y) for y in N["years"]])
        for y, c in ck.items():
            self.assertEqual(c["records"], N["by_year"]["overdose"][y])

    def test_no_row_of_a_person_and_the_sources(self):
        s = OUT.read_text(encoding="utf-8")
        for field in ("DeathDate", "AcmeUnderlyingCauseCode", "ResidencePlace", "Age\""):
            self.assertNotIn(field, s)
        self.assertEqual(set(self.D["sources"]), {"pr_death_records", "census_pep"})


if __name__ == "__main__":
    unittest.main()
