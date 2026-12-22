"""The Economic Census reader (econ_census.py): 2017 and 2022, all sectors and each sector, when its files are in the cache; and the published sector file."""
import json
import unittest
from pathlib import Path

import econ_census as E
import housing_series as hs

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data"
HAVE = all(E.zip_path(y).exists() for y in E.YEARS)


@unittest.skipUnless(HAVE, "cache/econcensus/IA2200BASIC01.zip and IA1700BASIC01.zip are not here")
class Table(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names, cls.ids = hs.municipalities()
        cls.v = E.values(cls.names, cls.ids)

    def test_every_municipio_and_puerto_rico_have_the_four_figures_in_2022(self):
        self.assertEqual(set(self.v), set(E.FIELDS))
        for k, by in self.v.items():
            self.assertEqual(sorted(by), [2017, 2022], k)
            self.assertEqual(len(by[E.YEAR]), 79, k)
            self.assertTrue(all(isinstance(x, int) and x > 0 for x in by[E.YEAR].values()), k)

    def test_dollars_are_published_in_dollars_not_thousands(self):
        self.assertEqual(self.v["ecn_receipts"][E.YEAR]["72127"], 51200500000)
        self.assertEqual(self.v["ecn_establishments"][E.YEAR]["72"], 48253)
        self.assertEqual(self.v["ecn_receipts"][2017]["72127"], 34100829000)   # IA1700BASIC01, San Juan, total for all sectors: 34,100,829 ($1,000)
        self.assertEqual(self.v["ecn_establishments"][2017]["72"], 42559)
        self.assertEqual(self.v["ecn_employees"][2017]["72"], 651719)

    def test_the_municipios_add_up_to_puerto_rico_within_rounding_in_2022(self):
        for k, by in self.v.items():
            y = by[E.YEAR]
            self.assertLess(abs(sum(y[g] for g in self.ids) - y["72"]) / y["72"], 0.0001, k)

    def test_a_2017_figure_the_bureau_did_not_publish_is_empty_not_zero(self):
        """Flag S (does not meet publication standards): the file holds 0 for sales and payroll and a letter for a range of employees."""
        t = E.table(year=2017)
        held = sorted(g for g in self.ids if t[g]["RCPTOT_F"])
        self.assertEqual(held, ["72077", "72093"])   # Juncos and Maricao
        for g in held:
            self.assertEqual(t[g]["RCPTOT"], "0")
            self.assertIn(t[g]["EMP_F"], set("abcefghi"))
            for k in ("ecn_receipts", "ecn_employees", "ecn_payroll"):
                self.assertIsNone(self.v[k][2017][g], k)
            self.assertGreater(self.v["ecn_establishments"][2017][g], 0)
        for k in ("ecn_receipts", "ecn_employees", "ecn_payroll"):   # Puerto Rico's own figure holds them: it is more than the 76 add up to
            y = self.v[k][2017]
            self.assertGreater(y["72"], sum(y[g] for g in self.ids if y[g] is not None), k)
        self.assertEqual(sum(self.v["ecn_establishments"][2017][g] for g in self.ids), 42559)

    def test_noise_flags_are_the_bureaus_three_and_only_on_published_figures(self):
        for k, byy in E.noise(self.ids).items():
            self.assertEqual(sorted(byy), ["2017", "2022"], k)
            for y, by in byy.items():
                self.assertLessEqual(set(by.values()), {"G", "H", "J"}, (k, y))
            self.assertEqual(len(byy["2022"]), 79)
            self.assertEqual(len(byy["2017"]), 77)

    def test_sectors_no_row_and_no_published_figure_are_empty(self):
        vals, high = E.sectors(self.ids)
        self.assertEqual(len(vals), 72)
        r22, r17 = E.rows(2022), E.rows(2017)
        for code in E.SECTORS:
            for stem, col, mult, *_ in E.MEASURES:
                key = E.sector_key(stem, code)
                for y, rows in ((2022, r22), (2017, r17)):
                    for g in self.ids:
                        v, r = vals[key][y][g], rows.get((g, code))
                        if r is None or r.get(col + "_F", ""):
                            self.assertIsNone(v, (key, y, g))
                        else:
                            self.assertEqual(v, int(r[col]) * mult, (key, y, g))
        self.assertEqual(vals["ecn_estab_44_45"][2022]["72"], 10004)          # retail trade, Puerto Rico
        self.assertEqual(vals["ecn_sales_31_33"][2022]["72"], 107544418000)   # manufacturing shipments, Puerto Rico: 107,544,418 ($1,000)
        self.assertEqual(vals["ecn_pay_44_45"][2022]["72"], 3081338000)             # retail trade payroll, Puerto Rico: 3,081,338 ($1,000)
        for year, total in ((2017, 16509101000), (2022, 21446881000)):               # the 18 sectors add up to "Total for all sectors" of Puerto Rico, to the rounding of the table ($1,000 a sector)
            self.assertLessEqual(abs(sum(vals[E.sector_key("ecn_pay", c)][year]["72"] for c in E.SECTORS) - total), 18000, year)
        self.assertEqual(sum(v is not None for g, v in vals["ecn_estab_21"][2022].items() if g != "72"), 3)   # mining: a row in three municipios
        for key, byy in high.items():
            for y, gs in byy.items():
                self.assertTrue(all(vals[key][int(y)][g] is not None for g in gs), (key, y))

    def test_the_published_file_is_what_the_cache_gives(self):
        old = json.loads(E.OUT.read_text(encoding="utf-8"))
        new = json.loads(json.dumps(E.compute(), ensure_ascii=False))
        self.assertEqual({**old, "built": None}, {**new, "built": None})


class Published(unittest.TestCase):
    """The files as committed (no cache needed)."""
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((DATA / "econ_census_series.json").read_text(encoding="utf-8"))
        cls.eco = json.loads((DATA / "economy_series.json").read_text(encoding="utf-8"))

    def test_shape(self):
        d = self.d
        self.assertEqual(d["years"], [2017, 2022])
        self.assertEqual(len(d["geo"]["ids"]), 79)
        self.assertEqual(d["geo"]["ids"][-1], "72")
        self.assertEqual(len(d["vars"]), 72)
        self.assertEqual(len({v["key"] for v in d["vars"]}), 72)
        for v in d["vars"]:
            self.assertEqual(sorted(v["years"]), ["2017", "2022"], v["key"])
            self.assertEqual(v["sources"], ["ecn", "ecn17"])
            self.assertEqual(v["noValue"], "No figure published by the Census Bureau")
            self.assertIn("It is not zero.", v["definition"])
            self.assertIn(v["type"], ("count", "total$"))
            for a in v["years"].values():
                self.assertEqual(len(a), 79)
                self.assertTrue(all(x is None or (isinstance(x, int) and x >= 0) for x in a), v["key"])

    def test_no_zero_stands_for_a_missing_figure(self):
        """A published zero would be a real zero. The tables have none for sales or employees in these rows, so a 0 here would be a flag read as a number."""
        for v in self.d["vars"]:
            for y, a in v["years"].items():
                self.assertNotIn(0, a, (v["key"], y))

    def test_puerto_rico_is_the_bureaus_figure_and_never_less_than_the_municipios_shown(self):
        for v in self.d["vars"]:
            if not v["key"].startswith("ecn_estab_"):
                continue
            for y, a in v["years"].items():
                self.assertIsNotNone(a[-1], (v["key"], y))
                self.assertGreaterEqual(a[-1], sum(x for x in a[:-1] if x is not None), (v["key"], y))

    def test_the_all_sector_series_have_both_years_and_an_empty_cell_where_2017_was_not_published(self):
        ids = self.eco["geo"]["ids"]
        for key in ("ecn_establishments", "ecn_receipts", "ecn_employees", "ecn_payroll"):
            v = next(x for x in self.eco["vars"] if x["key"] == key)
            self.assertEqual(sorted(v["years"]), ["2017", "2022"], key)
            self.assertEqual(v["sources"], ["ecn", "ecn17"])
            self.assertNotIn("2022)", v["label"])
            gone = sorted(ids[i] for i, x in enumerate(v["years"]["2017"]) if x is None)
            self.assertEqual(gone, [] if key == "ecn_establishments" else ["72077", "72093"], key)
            self.assertNotIn(None, v["years"]["2022"])
        self.assertIn("ecn17", self.eco["sources"])

    def test_registered_where_the_map_and_the_dictionary_read_it(self):
        self.assertIn("econ_census_series.json", (ROOT / "site" / "js" / "core" / "datasets.js").read_text(encoding="utf-8"))
        ds = {r["id"]: r for r in json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))["datasets"]} if isinstance(json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8")), dict) else {r["id"]: r for r in json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))}
        self.assertEqual(ds["econ_census_series"]["sources"], ["econ_census_2022", "econ_census_2017"])
        self.assertIn("econ_census_2017", ds["economy_series"]["sources"])
        entries = {e["id"]: e for e in json.loads((ROOT / "dictionary_src" / "entries" / "econ_census.json").read_text(encoding="utf-8"))}
        for v in self.d["vars"]:
            e = entries["econ_census." + v["key"]]
            self.assertEqual(e["name"], v["label"])
            self.assertEqual(e["coverage"]["first"], 2017)
            self.assertTrue(any("It is not zero." in c for c in e["caveats"]), v["key"])


if __name__ == "__main__":
    unittest.main()
