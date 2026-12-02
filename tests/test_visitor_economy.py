"""visitor_economy.py: what it may read from FPR's Visitor Economy Performance model, how it shapes it, and what it refuses to publish.

  python -m unittest tests.test_visitor_economy
"""
import json
import os
import re
import unittest
from pathlib import Path
from unittest import mock

import visitor_economy as V

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "site" / "data" / "visitor_economy.json"


def fake(table):
    """A small model: two years, two lodging types and the total."""
    if table in ("lodging_model_yoy", "ve_region_yoy"):
        rows = []
        for y, kind, a, b in ((2025, "actual", 600.0, 400.0), (2026, "projected", 660.0, 440.0)):
            base = {"region": "East", "model_year": y, "data_type": kind}
            for c, v in (("HOTEL_END", a), ("STR", b), ("TOTAL", a + b)):
                rows.append(dict(base, category_code=c, metric="visitor_spend_total", value=v))
            rows.append(dict(base, category_code="CRUISE", metric="adr", value=0.0))
            rows.append(dict(base, category_code="HOTEL_END", metric="adr", value=280.239))
            rows.append(dict(base, category_code="HOTEL_END", metric="a_new_metric", value=5.0))
        return rows
    if table == "visitor_arrivals_spend_trend":
        return [{"year": y, "overnight_visitors": 100.0 + y, "visitor_spend": 1e6 + y, "data_type": "Actual"} for y in range(2019, 2026)] + \
               [{"year": y, "overnight_visitors": 3000.0, "visitor_spend": 2e6, "data_type": "Projection"} for y in (2026, 2027)]
    if table in ("growth_option_spend", "growth_option_visitors"):
        return [{"rate": 0.07, "sort_order": 2}, {"rate": 0.05, "sort_order": 1}]
    if table == "job_impact_summary_txt":
        return [{"line_order": 4, "line_item": "Total job impact (estimate)", "value_prev": 99596.4, "value_last": 98484.2},
                {"line_order": 9, "line_item": "A line the page does not show", "value_prev": 1.0, "value_last": 2.0}]
    if table == "job_impact_table":
        return [{"category_order": 2, "job_category": "Food & Beverage", "bls_occupation_group": "Restaurants", "labor_share_txt": "22.6%", "annual_wage_with_benefits_txt": "$73,633",
                 "spend_prev_txt": "$1,714M", "spend_last_txt": "$1,513M", "jobs_prev_txt": "21,931", "jobs_last_txt": "20,550"},
                {"category_order": 11, "job_category": "Visitor economy total", "bls_occupation_group": "", "labor_share_txt": "", "annual_wage_with_benefits_txt": "",
                 "spend_prev_txt": "$7,574M", "spend_last_txt": "$7,817M", "jobs_prev_txt": "72,677", "jobs_last_txt": "71,565"}]
    if table == "job_impact_multipliers_txt":
        return [{"sort_order": 1, "multiplier_type": "Type I", "scenario": "Central", "multiplier_txt": "1.40x", "total_jobs_txt": "137,878"}]
    if table == "gdp_gni_summary_txt":
        return [{"line_order": 2, "line_item": "Contribution to GDP", "value_prev": 7.0e9, "value_last": 7.3e9, "prev_txt": "$7.1B", "last_txt": "$7.3B"},
                {"line_order": 3, "line_item": "Contribution to GNI (range)", "value_prev": 3.9e9, "value_last": 4.3e9, "prev_txt": "$3.9B - $7.1B", "last_txt": "$4.3B - $7.3B"}]
    if table == "gdp_gni_table":
        return [{"sort_order": 1, "lodging_type": "Hotels (Endorsed)", "direct_spend_txt": "$2,739M", "gdp_range_txt": "$2,029M", "gni_range_txt": "$1,246M - $2,029M", "old_gdp_txt": "$4,573M"}]
    raise AssertionError("read a table outside the list: " + table)


class Shaping(unittest.TestCase):
    def test_numbers_written_as_text(self):
        self.assertEqual(V.num("$1,966M"), 1966000000)
        self.assertEqual(V.num("$7.3B"), 7300000000)
        self.assertEqual(V.num("14,793"), 14793)
        self.assertEqual(V.num("22.0%"), 0.22)
        self.assertEqual(V.num("1.40x"), 1.4)
        self.assertIsNone(V.num(""))
        self.assertIsNone(V.num(None))
        self.assertEqual(V.rng("$1,246M - $2,029M"), [1246000000, 2029000000])
        self.assertEqual(V.rng("$2,029M"), [2029000000, 2029000000])

    def test_cube_keeps_known_figures_and_drops_not_modelled_zeros(self):
        c = V.cube(fake("lodging_model_yoy"))
        self.assertEqual(c["years"], [2025, 2026])
        self.assertEqual(c["kind"], {"2025": "actual", "2026": "projected"})
        self.assertEqual(c["categories"], ["HOTEL_END", "STR", "TOTAL"], "a category with only a zero is not listed")
        self.assertEqual(c["values"]["2026"]["visitor_spend_total"], {"HOTEL_END": 660, "STR": 440, "TOTAL": 1100})
        self.assertEqual(c["values"]["2025"]["adr"], {"HOTEL_END": 280.24})
        self.assertNotIn("a_new_metric", c["values"]["2025"], "a metric the page does not know is not published by accident")

    def test_cube_adds_the_rows_of_one_cell_as_the_report_does(self):
        base = {"model_year": 2026, "data_type": "projected", "category_code": "CRUISE", "metric": "unique_visitors"}
        c = V.cube([dict(base, value=0.0), dict(base, value=1390000.0), dict(base, category_code="STR", value=10.0), dict(base, category_code="STR", value=5.0)])
        self.assertEqual(c["values"]["2026"]["unique_visitors"], {"CRUISE": 1390000, "STR": 15})

    def test_build_leaves_the_held_section_out(self):
        seen = []
        out = V.build(lambda t: (seen.append(t), fake(t))[1])
        self.assertEqual(out["held"], ["gdp_gni"])
        self.assertNotIn("gdp_gni", out)
        self.assertFalse(set(seen) & {"gdp_gni_summary_txt", "gdp_gni_table"}, "the held tables are not even read")
        self.assertEqual(out["trend"]["base"], [2026, 3000, 2000000])
        self.assertEqual(len(out["trend"]["actual"]), 7)
        self.assertEqual(out["trend"]["growth_spend"], [0.05, 0.07])
        self.assertEqual(out["jobs"]["summary"], {"total": [99596, 98484]})
        self.assertEqual([c["name"] for c in out["jobs"]["categories"]], ["Food & Beverage"], "the total row is not a category")
        self.assertEqual(out["jobs"]["categories"][0]["spend"], [1714000000, 1513000000])
        V.check(out)

    def test_a_file_with_the_held_section_cannot_pass_as_the_public_one(self):
        out = V.build(fake, include_held=True)
        self.assertEqual(out["held"], [])
        self.assertEqual(out["gdp_gni"]["summary"]["gni"], [[3900000000, 7100000000], [4300000000, 7300000000]])
        out["held"] = ["gdp_gni"]
        with self.assertRaises(ValueError):
            V.check(out)

    def test_check_refuses_parts_that_do_not_add_up(self):
        out = V.build(fake)
        out["annual"]["values"]["2026"]["visitor_spend_total"]["STR"] = 1
        with self.assertRaises(ValueError):
            V.check(out)


class Limits(unittest.TestCase):
    def test_only_result_tables_can_be_read(self):
        inputs = ("fact_hotel_rates_raw", "fact_hotel_rates_monthly", "bronze_hotel_rates", "silver_dpr_demand", "silver_str_data", "gold_str_monthly", "dim_prtc_hotels",
                  "t_t100d_segment_silver", "spend_ranges", "silver_restaurant_prices", "map_prtc_xotelo_hotels")
        for t in inputs:
            self.assertNotIn(t, V.ALLOWED, t)
        for t in V.ALLOWED:
            self.assertFalse(t.startswith(("bronze_", "silver_", "fact_", "dim_", "map_")), t)
        for tables in V.HELD.values():
            for t in tables:
                self.assertIn(t, V.ALLOWED)

    def test_the_reader_refuses_a_table_outside_the_list(self):
        with mock.patch.dict(os.environ, {"FABRIC_WORKSPACE_ID": "w", "FABRIC_DATASET_ID": "d"}, clear=True), mock.patch("shutil.which", return_value="fab"):
            read = V.make_reader()
        with self.assertRaises(ValueError):
            read("fact_hotel_rates_raw")

    def test_no_sign_in_keeps_the_file(self):
        before = FILE.read_bytes()
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch("shutil.which", return_value=None):
            self.assertEqual(V.main([]), 0)
        self.assertEqual(FILE.read_bytes(), before)

    def test_no_workspace_id_in_the_script(self):
        src = (ROOT / "visitor_economy.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", src), "no workspace or dataset id in the public repository")


class Published(unittest.TestCase):
    def test_the_published_file(self):
        d = json.loads(FILE.read_text(encoding="utf-8"))
        V.check(d)
        self.assertEqual(d["held"], ["gdp_gni"])
        self.assertNotIn("gdp_gni", d)
        self.assertLess(FILE.stat().st_size, 20000, "results only: a few hundred figures")
        text = FILE.read_text(encoding="utf-8").lower()
        for word in ("xotelo", "airdna", "hotel_name", "prtc_hotel_id", "rapidapi"):
            self.assertNotIn(word, text)
        a = d["annual"]
        self.assertEqual(a["kind"][str(a["years"][-1])], "projected")
        self.assertEqual(d["region"]["name"], ["East"])


if __name__ == "__main__":
    unittest.main()
