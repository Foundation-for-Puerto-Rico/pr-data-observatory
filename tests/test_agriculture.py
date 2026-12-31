"""Tests for agriculture.py: how Table 88 of the 2022 Census of Agriculture is read (labels over two lines, a second unit on its own line, the column that
wraps, a withheld cell), and what the published file must hold (78 municipios and Puerto Rico, USDA's own island figure, no withheld cell shown as zero)."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import agriculture as ag  # noqa: E402

DATA = ROOT / "site" / "data"
CACHE = ROOT / "cache" / "agriculture" / "CenV1PR.txt"


def page(names, rows, first=True):
    """One page of the table as USDA sets it: a label of 60 characters, a colon, a value for each column, the last column on a line of its own."""
    rule = "-" * 194 + "\n" + "-" * 12
    head = ag.TITLE + ("" if first else " (continued)") + "\n[Totals may not add due to rounding.]\n" + rule + "\n"
    head += "Item".center(60) + ":" + ":".join(n.center(15) for n in names[:-1]) + ":    \n" + names[-1] + "     \n" + rule + "\n"
    out = []
    for lab, vals in rows:
        if vals is None:
            out.append(lab.ljust(60) + ":" + " " * 40)
        else:
            out.append(lab.ljust(60, ".") + ":" + "".join(v.rjust(15) for v in vals[:-1]) + "    \n" + vals[-1] + "    ")
    return head + "\n".join(out) + "\n" + rule + "\n\n--continued\n\n"


ROWS = [
    ("FARMS AND LAND IN FARMS", None),
    ("Farms ................................................number", ["10", "6", "4"]),
    ("Land in farms .......................................cuerdas", ["1,500", "(D)", "500"]),
    ("Farms by size:", None),
    ("  Less than 10 cuerdas ", ["3", "3", "-"]),
    ("LAND IN FARMS ACCORDING TO USE", None),
    ("Total cropland ........................................farms", ["9", "5", "4"]),
    ("cuerdas".rjust(60), ["900.5", "400", "(Z)"]),
    ("Pastureland and rangeland other than cropland", None),
    (" and woodland..........................................farms", ["2", "1", "1"]),
    ("MARKET VALUE OF AGRICULTURAL PRODUCTS", None),
    (" SOLD", None),
    ("Total sales .........................................dollars", ["70,000", "50,000", "20,000"]),
]


class Parser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = "front matter\n"
        for k in range(8):
            text += page(["Puerto Rico", "Adjuntas", "Aguada"] if k == 0 else [f"M{k}a", f"M{k}b", f"M{k}c"], ROWS, k == 0)
        cls.cols, cls.rows = ag.table(text)

    def test_columns_in_order_across_the_eight_pages(self):
        self.assertEqual(len(self.cols), 24)
        self.assertEqual(self.cols[:4], ["Puerto Rico", "Adjuntas", "Aguada", "M1a"])

    def test_a_row_is_named_by_its_section_parent_label_and_unit(self):
        self.assertEqual(self.rows["FARMS AND LAND IN FARMS||Farms|number"][:3], [10, 6, 4])
        self.assertEqual(self.rows["FARMS AND LAND IN FARMS|Farms by size:|Less than 10 cuerdas|"][:3], [3, 3, 0])   # a dash is zero
        self.assertIn("MARKET VALUE OF AGRICULTURAL PRODUCTS SOLD||Total sales|dollars", self.rows)   # a section name over two lines
        self.assertIn("LAND IN FARMS ACCORDING TO USE||Pastureland and rangeland other than cropland and woodland|farms", self.rows)   # a label over two lines

    def test_a_second_unit_on_its_own_line_belongs_to_the_item_above(self):
        self.assertEqual(self.rows["LAND IN FARMS ACCORDING TO USE||Total cropland|farms"][:3], [9, 5, 4])
        self.assertEqual(self.rows["LAND IN FARMS ACCORDING TO USE||Total cropland|cuerdas"][:3], [900.5, 400, 0])   # (Z) is less than half a unit

    def test_a_withheld_cell_is_empty_not_zero(self):
        self.assertEqual(self.rows["FARMS AND LAND IN FARMS||Land in farms|cuerdas"][:3], [1500, None, 500])
        self.assertIsNone(ag.cell("(D)"))
        self.assertEqual(ag.cell("-"), 0)
        self.assertEqual(ag.cell("1,234.5"), 1234.5)

    def test_a_table_with_another_number_of_pages_stops_the_build(self):
        with self.assertRaises(SystemExit):
            ag.table(page(["Puerto Rico", "Adjuntas", "Aguada"], ROWS))


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads((DATA / "agriculture_series.json").read_text(encoding="utf-8"))

    def test_shape(self):
        d = self.d
        self.assertEqual(d["years"], [2007, 2012, 2022])
        self.assertEqual(len(d["geo"]["ids"]), 79)
        self.assertEqual(d["geo"]["ids"][-1], "72")
        self.assertEqual([v["key"] for v in d["vars"]], [x[0] for x in ag.VARS])
        for v in d["vars"]:
            series = v["key"] in ag.OLD
            self.assertEqual(list(v["years"]), ["2007", "2012", "2022"] if series else ["2022"], v["key"])
            for col in v["years"].values():
                self.assertEqual(len(col), 79, v["key"])
                self.assertIsNotNone(col[-1], f"{v['key']}: Puerto Rico's own figure")
            self.assertEqual(v["sources"], ["usda_agcensus_pr"] + (["usda_agcensus_pr_2012"] if series else []), v["key"])
            self.assertEqual(v.get("static", False), not series, f"{v['key']}: a figure with one census year says so, and a series does not")
            self.assertTrue(v["definition"] and v["label"] and v["group"] == ag.G, v["key"])
            self.assertIsNotNone(v["years"]["2022"][-1], f"{v['key']}: Puerto Rico's own figure")

    def test_counts_of_farms_add_up_to_the_figure_usda_gives_for_puerto_rico(self):
        for v in self.d["vars"]:
            for y, col in v["years"].items():
                if v["type"] == "count" and v["unit"] == "" and None not in col:
                    self.assertEqual(sum(col[:-1]), col[-1], f"{v['key']} {y}")

    def test_a_withheld_figure_is_empty_and_the_dataset_says_so(self):
        for v in self.d["vars"]:
            empty = self.d["notes"]["no_farms_cells"].get(v["key"], 0)
            n = sum(x is None for c in v["years"].values() for x in c[:-1]) - empty
            self.assertEqual(n, self.d["notes"]["withheld_cells"].get(v["key"], 0), v["key"])
            if n:
                self.assertEqual(v["noValue"], "Withheld by USDA, or no farms" if empty else "Withheld by USDA", v["key"])
                self.assertIn("withholds", v["definition"], v["key"])
                for y, c in v["years"].items():
                    self.assertLessEqual(sum(x for x in c[:-1] if x is not None), c[-1] * (1.003 if v["type"] != "ratio" and not v.get("noShare") else 1e9), f"{v['key']} {y}: the municipios that are shown do not exceed Puerto Rico")
            elif empty:
                self.assertEqual(v["noValue"], "No farms", v["key"])
            else:
                self.assertNotIn("noValue", v, v["key"])

    def test_an_average_has_no_value_where_there_are_no_farms(self):
        by = {v["key"]: v for v in self.d["vars"]}
        for k in ag.PER_FARM:
            for y, c in by[k]["years"].items():
                for f, x in zip(by["ag_farms"]["years"][y], c):
                    if f == 0:
                        self.assertIsNone(x, f"{k} {y}: an average of no farms")
                    else:
                        self.assertNotEqual(x, 0, f"{k} {y}")
        self.assertEqual(ag.without_farms("ag_operator_age", "2022", [50.1, 0], {"2022": [3, 0]}), [50.1, None])
        self.assertEqual(ag.without_farms("ag_sales", "2022", [9, 0], {"2022": [3, 0]}), [9, 0])

    def test_the_earlier_censuses(self):
        """2012 and 2007 from the 2012 volume: the island figures USDA prints, the same number of farms in every table, no 2018 (published by region only)."""
        by = {v["key"]: v for v in self.d["vars"]}
        self.assertEqual(sorted(k for k, v in by.items() if len(v["years"]) == 3), sorted(ag.OLD))
        self.assertEqual([by["ag_farms"]["years"][y][-1] for y in ("2007", "2012", "2022")], [15745, 13159, 7602])
        self.assertEqual([by["ag_land"]["years"][y][-1] for y in ("2007", "2012")], [557528, 584988])
        self.assertEqual([by["ag_sales"]["years"][y][-1] for y in ("2007", "2012")], [515685532, 547628613])
        self.assertEqual(by["ag_large_farms"]["years"]["2012"][-1], 563 + 401 + 395, "100 cuerdas or more is three size classes added up")
        for y in ("2007", "2012"):
            f, l, a = (by[k]["years"][y] for k in ("ag_farms", "ag_land", "ag_avg_size"))
            for i in range(79):
                self.assertEqual(a[i], None if l[i] is None else round(l[i] / f[i], 1) if f[i] else None, f"average size {y}, place {i}")
        self.assertNotIn("2018", by["ag_farms"]["years"])
        self.assertIn("2018 census was not published by municipio", by["ag_farms"]["definition"])
        self.assertIn("not adjusted for inflation", by["ag_sales"]["definition"])

    def test_the_2012_tables_are_read_by_place_and_checked(self):
        row = lambda name, cells: " " + name + " " + "." * 20 + "   " + "   ".join(cells)
        page = lambda t, head, rows: f"Table {t}. A title: 2012 and 2007\n[For meaning of abbreviations and symbols, see introductory text.]\n   {head}\n" + "\n".join(row(*r) for r in rows) + "\n"
        text = "front\f" + page("22", "Total | Used only for pasture or grazing", [("Puerto Rico", ["10", "12", "(D)", "-"]), ("Adjuntas", ["6", "7", "1,500", "(Z)"])]) + "\f" + page("22", "Idle", [("Puerto Rico", ["1", "2"]), ("Adjuntas", ["3", "4"])])
        T = ag.tables12(text)
        self.assertEqual(sorted(T), [("22", 0), ("22", 1)], "a set of columns starts on each page whose first row is Puerto Rico")
        self.assertEqual(T[("22", 0)]["rows"], {"puertorico": [10, 12, None, 0], "adjuntas": [6, 7, 1500, 0]})
        self.assertIn("pasture", T[("22", 0)]["head"])
        with self.assertRaises(SystemExit):
            ag.tables12("x\f" + page("23", "Total", [("Puerto Rico", ["1"]), ("Adjuntas", ["1"]), ("Adjuntas", ["2"])]))

    def test_an_average_is_not_offered_as_a_share(self):
        by = {v["key"]: v for v in self.d["vars"]}
        for k in ("ag_avg_size", "ag_sales_per_farm", "ag_operator_age"):
            self.assertTrue(by[k].get("noShare"), k)

    def test_the_file_is_what_the_cache_gives(self):
        if not CACHE.exists() or not (CACHE.parent / "prv1_2012.table.txt").exists():
            self.skipTest("no cache on this machine (python agriculture.py makes it)")
        new = json.loads(json.dumps(ag.compute(offline=True), ensure_ascii=False))
        self.assertEqual({**self.d, "built": None}, {**new, "built": None})

    def test_registered_where_a_series_file_must_be(self):
        ds = {x["id"]: x for x in json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))["datasets"]}
        self.assertEqual(ds["agriculture_series"]["sources"], ["usda_agcensus_pr", "usda_agcensus_pr_2012"])
        self.assertIn("usda_agcensus_pr_2012", json.loads((ROOT / "dictionary_src" / "sources.json").read_text(encoding="utf-8")))
        self.assertIn("usda_agcensus_pr", json.loads((ROOT / "dictionary_src" / "sources.json").read_text(encoding="utf-8")))
        dom = {x["id"]: x for x in json.loads((ROOT / "dictionary_src" / "domains.json").read_text(encoding="utf-8"))["domains"]}
        self.assertEqual(dom["economy.agriculture"]["parent"], "economy")
        self.assertIn("agriculture_series.json", (ROOT / "site" / "js" / "core" / "datasets.js").read_text(encoding="utf-8"))
        es = json.loads((ROOT / "i18n_src" / "es" / "labels_economy.json").read_text(encoding="utf-8"))
        for v in self.d["vars"]:
            self.assertIn(v["label"], es, v["key"])
        entries = {e["id"] for e in json.loads((ROOT / "dictionary_src" / "entries" / "agriculture.json").read_text(encoding="utf-8"))}
        self.assertEqual(entries, {f"agriculture.{v['key']}" for v in self.d["vars"]})


if __name__ == "__main__":
    unittest.main()
