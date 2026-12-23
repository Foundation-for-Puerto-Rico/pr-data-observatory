"""The Economic Census by subsector (econ_census_industries.py): the published file, and the reader when the Bureau's files are in the cache."""
import json
import unittest
from pathlib import Path

import econ_census as ec
import econ_census_industries as ei

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "site" / "data" / "econ_census_industries.json"
HAVE = all(ec.zip_path(y).exists() for y in ec.YEARS)


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(FILE.read_text(encoding="utf-8"))

    def test_78_municipios_and_puerto_rico_in_both_years(self):
        d = self.d
        self.assertEqual(len(d["geo"]["ids"]), 79)
        self.assertEqual(d["geo"]["ids"][-1], "72")
        self.assertEqual(set(d["rows"]), set(d["geo"]["ids"]))
        for g, by in d["rows"].items():
            self.assertEqual(set(by), {"2017", "2022"}, g)

    def test_a_row_is_a_published_row_and_never_a_made_up_zero(self):
        d = self.d
        self.assertEqual(d["columns"], ei.COLUMNS)
        for g, by in d["rows"].items():
            for y, rows in by.items():
                codes = [r[0] for r in rows]
                self.assertEqual(codes, sorted(set(codes)), (g, y))
                for code, estab, emp, sales, pay, high in rows:
                    self.assertIn(int(y), d["industries"][code]["years"], (g, y, code))
                    self.assertIsInstance(estab, int)
                    self.assertGreater(estab, 0, "a row exists only where the Bureau counted establishments")
                    for v in (emp, sales, pay):
                        self.assertTrue(v is None or (isinstance(v, int) and v >= 0), (g, y, code))
                    if y == "2022":
                        self.assertNotIn(None, (emp, sales, pay), "no figure is held back in 2022")
                    for name in high or []:
                        self.assertIsNotNone({"employees": emp, "sales": sales, "payroll": pay}[name])

    def test_puerto_rico_is_never_less_than_the_municipios_shown(self):
        d = self.d
        for y in ("2017", "2022"):
            pr = {r[0]: r for r in d["rows"]["72"][y]}
            total = {}
            for g in d["geo"]["ids"][:-1]:
                for r in d["rows"][g][y]:
                    total[r[0]] = total.get(r[0], 0) + r[1]
            for code, n in total.items():
                self.assertIn(code, pr, (y, code))
                self.assertGreaterEqual(pr[code][1], n, (y, code))

    def test_the_renumbered_codes_are_named(self):
        d = self.d
        one = d["notes"]["only_one_year"]
        self.assertEqual({c for c, e in d["industries"].items() if len(e["years"]) == 1}, set(one))
        self.assertEqual(one["448"], 2017)
        self.assertEqual(one["458"], 2022)
        self.assertIn("renumbered", d["notes"]["note"])
        for c, e in d["industries"].items():
            self.assertEqual(sorted(e["title"]), [str(y) for y in e["years"]])
            self.assertIn(e["sector"], ec.SECTORS)

    def test_the_counts_are_counted(self):
        d = self.d
        for y, c in d["notes"]["counts"].items():
            rows = [r for g in d["geo"]["ids"][:-1] for r in d["rows"][g][y]]
            self.assertEqual(c["rows"], len(rows))
            self.assertEqual(c["rows_with_a_figure_held_back"], sum(1 for r in rows if None in r[1:5]))


@unittest.skipUnless(HAVE, "cache/econcensus/IA2200BASIC01.zip and IA1700BASIC01.zip are not here")
class Reader(unittest.TestCase):
    def test_the_published_file_is_what_the_cache_gives(self):
        new = json.loads(json.dumps(ei.compute(), ensure_ascii=False))
        old = json.loads(FILE.read_text(encoding="utf-8"))
        self.assertEqual({**old, "built": None}, {**new, "built": None})

    def test_values_against_the_tables(self):
        d = ei.compute()
        row = {r[0]: r for r in d["rows"]["72001"]["2022"]}["236"]   # Adjuntas, Construction of buildings, 2022: 8 establishments, $2,806 thousand, 42 employees, $452 thousand
        self.assertEqual(row[1:5], [8, 42, 2806000, 452000])
        held = [r for r in d["rows"]["72127"]["2017"] if r[0] == "326"][0]   # San Juan, 2017, flag S
        self.assertEqual(held[1:5], [4, None, None, None])


if __name__ == "__main__":
    unittest.main()
