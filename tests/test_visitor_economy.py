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
    if table == "ve_regions_yoy":
        # two regions that add up to the island above: 60% and 40% of each lodging type
        rows = []
        for y, kind, a, b in ((2025, "actual", 600.0, 400.0), (2026, "projected", 660.0, 440.0)):
            for rid, name, s in (("reg-capital", "Metro", 0.6), ("reg-mar", "Porta del Este (East)", 0.4)):
                base = {"region_id": rid, "region": name, "model_year": y, "data_type": kind}
                for c, v in (("HOTEL_END", a), ("STR", b), ("TOTAL", a + b)):
                    rows.append(dict(base, category_code=c, metric="visitor_spend_total", value=v * s))
                for c in ("HOTEL_END", "HOTEL_NEND", "STR", "VFR"):
                    rows.append(dict(base, category_code=c, metric="allocation_share", value=s))
                rows.append(dict(base, category_code="HOTEL_END", metric="allocation_driver_value", value=1234.0))
                rows.append(dict(base, category_code="HOTEL_END", metric="total_daily_spend", value=499.168))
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
    if table == "job_bls_wages_txt":
        return [{"sort_order": 0, "occupation_group": "Restaurants", "occ_code": 7225, "hourly_mean_txt": "25.8%", "annual_mean_txt": "$63,785", "employment_txt": "67,333",
                 "bls_year_txt": 2022, "use": "$1,206M of spend, 18,907 jobs"}]
    if table == "gdp_gni_summary_txt":
        return [{"line_order": 2, "line_item": "Contribution to GDP", "value_prev": 7.0e9, "value_last": 7.3e9, "prev_txt": "$7.1B", "last_txt": "$7.3B"},
                {"line_order": 3, "line_item": "Contribution to GNI (range)", "value_prev": 3.9e9, "value_last": 4.3e9, "prev_txt": "$3.9B - $7.1B", "last_txt": "$4.3B - $7.3B"}]
    if table == "gdp_gni_table":
        return [{"sort_order": 1, "lodging_type": "Hotels (Endorsed)", "direct_spend_txt": "$2,739M", "gdp_range_txt": "$2,029M", "gni_range_txt": "$1,246M - $2,029M", "old_gdp_txt": "$4,573M"}]
    if table == "spend_output_composition":
        return [{"category": "Lodging", "category_order": 1, "daily_2025": 70.915, "daily_2026": 70.339, "share_2026": 0.5, "daily_2026_txt": "$70"},
                {"category": "Food and Beverages", "category_order": 2, "daily_2025": 61.6, "daily_2026": 52.878, "share_2026": 0.5, "daily_2026_txt": "$53"},
                {"category": "Total daily spend", "category_order": 11, "daily_2025": 132.516, "daily_2026": 123.217, "share_2026": 1.0, "daily_2026_txt": "$123"}]
    if table == "air_arrivals":
        rows = []
        for y in (2024, 2025):
            for m in range(1, 13):
                ym = "%d-%02d-01T00:00:00" % (y, m)
                rows += [{"YM": ym, "DEST": "SJU", "ORIGIN": "MCO", "ORIGIN_STATE_ABR": "FL", "pax": 150000.0, "seats": 180000.0},
                         {"YM": ym, "DEST": "SJU", "ORIGIN": "MAD", "ORIGIN_STATE_ABR": None, "pax": 9000.0, "seats": 10000.0},
                         {"YM": ym, "DEST": "SJU", "ORIGIN": "XYZ", "ORIGIN_STATE_ABR": "TX", "pax": 20.0, "seats": 50.0},
                         {"YM": ym, "DEST": "SJU", "ORIGIN": "QQQ", "ORIGIN_STATE_ABR": "TX", "pax": 0.0, "seats": 90.0},
                         {"YM": ym, "DEST": "VQS", "ORIGIN": "SJU", "ORIGIN_STATE_ABR": "PR", "pax": 300.0, "seats": 400.0},
                         {"YM": ym, "DEST": "VQS", "ORIGIN": "SIG", "ORIGIN_STATE_ABR": "PR", "pax": 100.0, "seats": 200.0},
                         {"YM": ym, "DEST": "PR1", "ORIGIN": "MCO", "ORIGIN_STATE_ABR": "FL", "pax": 5.0, "seats": 9.0}]
        return rows
    if table == "endorsed_lodging":
        return [{"name": " Hotel Uno ", "kind": "Hotel", "municipality": "Rincon", "region": "West", "rooms": 120, "snapshot": "202512"},
                {"name": "Parador Dos", "kind": "Parador", "municipality": "San Juan", "region": "Metro", "rooms": None, "snapshot": "202512"}]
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

    def test_build_leaves_a_held_section_out(self):
        seen = []
        with mock.patch.object(V, "HELD", {"gdp_gni": ["gdp_gni_summary_txt", "gdp_gni_table"]}):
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
        self.assertEqual(out["spend"]["years"], [2025, 2026])

    def test_gdp_and_gni_are_published_since_the_model_team_cleared_them(self):
        self.assertEqual(V.HELD, {}, "cleared on 2026-12-02")
        out = V.build(fake)
        self.assertEqual(out["held"], [])
        self.assertEqual(out["gdp_gni"]["by_type"][0]["gni"], [1246000000, 2029000000])
        V.check(out)

    def test_a_file_with_the_held_section_cannot_pass_as_the_public_one(self):
        out = V.build(fake, include_held=True)
        self.assertEqual(out["held"], [])
        self.assertEqual(out["gdp_gni"]["summary"]["gni"], [[3900000000, 7100000000], [4300000000, 7300000000]])
        out["held"] = ["gdp_gni"]
        with self.assertRaises(ValueError):
            V.check(out)

    def test_check_refuses_an_east_study_that_does_not_add_up(self):
        out = V.build(fake)
        V.check(out)
        nights = {"HOTEL_END": 50, "STR": 50, "DAY": 30, "TOTAL": 100}
        out["region"]["values"]["2026"]["total_unique_visitor_nights"] = nights
        V.check(out)   # the days of day visitors are not in the total of nights
        nights["STR"] = 90
        with self.assertRaisesRegex(ValueError, "East study 2026"):
            V.check(out)

    def test_check_refuses_jobs_from_another_run_of_the_island(self):
        out = V.build(fake)
        out["jobs"]["summary"]["spend"] = [1000, 1100]
        V.check(out)
        out["jobs"]["summary"]["spend"] = [1000, 1200]
        with self.assertRaisesRegex(ValueError, "another run"):
            V.check(out)

    def test_check_refuses_parts_that_do_not_add_up(self):
        out = V.build(fake)
        out["annual"]["values"]["2026"]["visitor_spend_total"]["STR"] = 1
        with self.assertRaises(ValueError):
            V.check(out)


class Additions(unittest.TestCase):
    def test_spending_by_category_follows_the_years_the_model_names(self):
        sp = V.spend_by_category(fake("spend_output_composition"))
        self.assertEqual(sp["years"], [2025, 2026])
        self.assertEqual(sp["categories"], [{"name": "Lodging", "daily": [70.92, 70.34]}, {"name": "Food and Beverages", "daily": [61.6, 52.88]}])
        self.assertEqual(sp["total"], [132.52, 123.22])
        out = V.build(fake)
        self.assertEqual(out["spend"], sp)
        out["spend"]["categories"][0]["daily"][1] = 1.0
        with self.assertRaises(ValueError):
            V.check(out)

    def test_air_arrivals_by_month_airport_and_origin(self):
        a = V.build_air(fake)
        self.assertEqual((a["months"][0], a["months"][-1], len(a["months"])), ("2024-01", "2025-12", 24))
        self.assertEqual(a["airports"], ["SJU", "VQS"], "a destination that is not an airport of the list is left out")
        self.assertEqual(sorted(a["arrivals"]["SJU"]), ["MAD", "MCO", "OTHER"], "an origin under the floor is added into OTHER; one with no passengers is not listed")
        self.assertEqual(a["arrivals"]["SJU"]["OTHER"][0], [0, 20])
        self.assertEqual(a["arrivals"]["SJU"]["MCO"][-1], [23, 150000])
        self.assertEqual(a["arrivals"]["VQS"], {"PR": [[m, 400] for m in range(24)]}, "origins inside Puerto Rico are added together")
        self.assertEqual(a["state"], {"MCO": "FL"})
        self.assertEqual(a["seats"]["SJU"][0], 190050, "seats count every flight that carried passengers")
        V.check_air(a)
        a["arrivals"]["SJU"]["MCO"][-1][1] = 5
        with self.assertRaises(ValueError):
            V.check_air(a)

    def test_lodging_lists(self):
        muni = V.municipio_namer()
        self.assertEqual(muni("Rincon"), ("72117", "Rincón"))
        self.assertEqual(muni("SAN JUAN")[0], "72127")
        with self.assertRaises(ValueError):
            muni("Puerto Rico")
        L = V.build_lodging(fake, muni)
        self.assertEqual(L["snapshot"], "2025-12")
        self.assertEqual(L["endorsed"], [{"n": "Hotel Uno", "k": "Hotel", "g": "72117", "m": "Rincón", "rooms": 120}, {"n": "Parador Dos", "k": "Parador", "g": "72127", "m": "San Juan", "rooms": 0}])
        self.assertEqual(len(L["non_endorsed"]), len(V.read_non_endorsed()))
        self.assertTrue(all(set(r) == {"n", "g", "m"} for r in L["non_endorsed"]), "name and municipio only: no address, no room count")
        self.assertEqual([r["n"] for r in L["non_endorsed"] if not r["g"]], ["Hotel Villas del Abey"], "the one place whose municipio the list does not state")

    PLACES = {"frame": [10, 5], "regions": {g: {"name": g, "municipios": ["A"], "d": "M0 0l1 0 0 1z", "at": [0, 0]} for g in V.REGION_PLAIN}}

    def test_regions_are_shaped_and_must_add_up_to_the_island(self):
        island = V.build(fake)["annual"]
        with mock.patch.dict(V.REGION_PLAIN, clear=True, values={"reg-capital": "Metro", "reg-mar": "East"}):
            R = V.build_regions(fake("ve_regions_yoy"), self.PLACES)
            self.assertEqual([r["id"] for r in R["regions"]], ["reg-capital", "reg-mar"])
            self.assertEqual(R["regions"][1]["plain"], "East")
            self.assertEqual((R["years"], R["kind"]), ([2025, 2026], {"2025": "actual", "2026": "projected"}))
            self.assertEqual(R["values"]["reg-mar"]["2026"]["visitor_spend_total"], {"HOTEL_END": 264, "STR": 176, "TOTAL": 440})
            self.assertEqual(R["values"]["reg-mar"]["2026"]["total_daily_spend"], {"HOTEL_END": 499.17})
            self.assertEqual(R["share"]["reg-mar"], {"HOTEL_END": 0.4, "HOTEL_NEND": 0.4, "STR": 0.4, "VFR": 0.4})
            self.assertNotIn("allocation_driver_value", json.dumps(R), "the measure a region is split by (its rooms) stays in the model: only its share is published")
            V.check_regions(R, island)
            R["values"]["reg-mar"]["2026"]["visitor_spend_total"]["TOTAL"] = 400
            with self.assertRaisesRegex(ValueError, "do not add up to the island"):
                V.check_regions(R, island)
        with self.assertRaisesRegex(ValueError, "not known"):
            V.build_regions([dict(fake("ve_regions_yoy")[0], region_id="reg-nueva")], self.PLACES)

    def test_the_published_regions_add_up_to_the_published_island(self):
        R = json.loads((ROOT / "site" / "data" / "visitor_regions.json").read_text(encoding="utf-8"))
        island = json.loads(FILE.read_text(encoding="utf-8"))["annual"]
        V.check_regions(R, island)
        self.assertEqual(len(R["regions"]), 7)
        self.assertEqual(sum(len(r["municipios"]) for r in R["regions"]), 78, "every municipio is in one tourism region")
        for y in R["years"]:
            got = sum(R["values"][r["id"]][str(y)]["visitor_spend_total"]["TOTAL"] for r in R["regions"])
            self.assertLessEqual(abs(got - island["values"][str(y)]["visitor_spend_total"]["TOTAL"]), 10, "the seven regions add up to Puerto Rico's visitor spending")
        text = json.dumps(R).lower()
        for word in ("driver", "room_count", "rooms", "adr", "xotelo", "airdna"):
            self.assertNotIn(word, text, "no input of the model, and no room count of any place")
        for r in R["regions"]:
            self.assertRegex(r["d"], r"^[Mlz0-9 -]+$", "the outline is a plain path of whole numbers")

    def test_region_outlines_come_from_the_municipio_outlines(self):
        try:
            import shapely  # noqa: F401
        except ImportError:
            self.skipTest("shapely is not installed")
        P = V.region_places()
        self.assertEqual(sorted(P["regions"]), sorted(V.REGION_PLAIN))
        w, h = P["frame"]
        for g, r in P["regions"].items():
            self.assertTrue(0 <= r["at"][0] <= w and 0 <= r["at"][1] <= h, g)
        self.assertEqual(sum(len(r["municipios"]) for r in P["regions"].values()), 78)
        self.assertEqual(P["regions"]["reg-mar"]["name"], "Porta del Mar")
        self.assertGreaterEqual(P["regions"]["reg-mar"]["d"].count("M"), 3, "the East has Vieques and Culebra")

    def test_the_non_endorsed_file_has_names_and_municipios_only(self):
        head = (ROOT / "visitor_lodging_non_endorsed.csv").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(head, "name,municipality")

    def test_the_published_companion_files(self):
        a = json.loads((ROOT / "site" / "data" / "visitor_air.json").read_text(encoding="utf-8"))
        V.check_air(a)
        self.assertNotIn("carrier", json.dumps(a).lower(), "the airline is summed away")
        L = json.loads((ROOT / "site" / "data" / "visitor_lodging.json").read_text(encoding="utf-8"))
        V.check_lodging(L)
        text = json.dumps(L).lower()
        for word in ("address", "calle", "rate", "xotelo"):
            self.assertNotIn('"%s"' % word, text)
        self.assertTrue(all("rooms" not in r for r in L["non_endorsed"]))

    def test_a_fixed_query_needs_its_model_id(self):
        with mock.patch.dict(os.environ, {"FABRIC_WORKSPACE_ID": "w", "FABRIC_DATASET_ID": "d"}, clear=True), mock.patch("shutil.which", return_value="fab"):
            read = V.make_reader()
            with self.assertRaises(V.Unreachable):
                read("air_arrivals")


class Limits(unittest.TestCase):
    def test_only_result_tables_can_be_read(self):
        inputs = ("fact_hotel_rates_raw", "fact_hotel_rates_monthly", "bronze_hotel_rates", "silver_dpr_demand", "silver_str_data", "gold_str_monthly", "dim_prtc_hotels",
                  "t_t100d_segment_silver", "spend_ranges", "silver_restaurant_prices", "map_prtc_xotelo_hotels")
        for t in inputs:
            self.assertNotIn(t, V.ALLOWED, t)
        for t in V.ALLOWED:
            self.assertFalse(t.startswith(("bronze_", "silver_", "fact_", "dim_", "map_")), t)
        self.assertEqual(sorted(V.QUERIES), ["air_arrivals", "endorsed_lodging"], "the two public sources read from other models, each with one fixed query")
        self.assertEqual(V.QUERIES["endorsed_lodging"][0], "FABRIC_DATASET_ID", "the room inventory comes from VEP Final Output Model, never from Hotel Pricing Model")
        for env, dax in V.QUERIES.values():
            for word in ("rate", "CARRIER", "xotelo", "address"):
                self.assertNotIn(word, dax, "no airline, rate or address is asked for")
        for tables in V.HELD.values():
            for t in tables:
                self.assertIn(t, V.ALLOWED)

    def test_the_reader_refuses_a_table_outside_the_list(self):
        with mock.patch.dict(os.environ, {"FABRIC_WORKSPACE_ID": "w", "FABRIC_DATASET_ID": "d"}, clear=True), mock.patch("shutil.which", return_value="fab"):
            read = V.make_reader()
        with self.assertRaises(ValueError):
            read("fact_hotel_rates_raw")

    def test_the_service_principal_asks_for_the_model_not_the_workspace(self):
        import io, urllib.error
        env = {"FABRIC_WORKSPACE_ID": "w", "FABRIC_DATASET_ID": "d", "FABRIC_DATASET_AIR_ID": "a"}
        asked = []

        def refuse(req, timeout=None):
            asked.append(req.full_url)
            raise urllib.error.HTTPError(req.full_url, 404, "Not Found", {}, io.BytesIO(b'{"error": {"code": "PowerBIEntityNotFound", "message": "private"}}'))
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(V, "_token", return_value="t"), mock.patch("urllib.request.urlopen", refuse):
            read = V.make_reader()
            for table in ("lodging_model_yoy", "air_arrivals"):
                with self.assertRaises(V.Unreachable) as e:
                    read(table)
                self.assertIn("HTTP Error 404: Not Found (PowerBIEntityNotFound)", str(e.exception), "the log names Fabric's error code")
                self.assertNotIn("private", str(e.exception), "and nothing else of the answer")
        self.assertEqual(asked, [V.API + "/datasets/d/executeQueries", V.API + "/datasets/a/executeQueries"], "the identity has no role in the workspace")

    def test_no_sign_in_keeps_the_file(self):
        before = FILE.read_bytes()
        with mock.patch.dict(os.environ, {}, clear=True), mock.patch("shutil.which", return_value=None):
            self.assertEqual(V.main([]), 0)
        self.assertEqual(FILE.read_bytes(), before)

    def test_on_github_actions_a_kept_file_is_a_warning_in_the_run(self):
        import tempfile, io, contextlib
        with tempfile.TemporaryDirectory() as d:
            summary = os.path.join(d, "summary.md")
            env = {"GITHUB_ACTIONS": "true", "GITHUB_STEP_SUMMARY": summary}
            out = io.StringIO()
            with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(out):
                V.tell("Fabric not read (visitor_economy: HTTP Error 404: Not Found); keeping visitor_economy.json")
                V.tell("Fabric not read (sign-in failed: HTTP Error 401: Unauthorized); keeping visitor_economy.json")
                V.tell("air arrivals not read (FABRIC_DATASET_AIR_ID is not set); keeping visitor_air.json", "notice")
            lines = out.getvalue().splitlines()
            self.assertTrue(lines[1].startswith("::warning title=Visitor economy::") and "tenant settings" in lines[1], "a 404 points to the Fabric settings")
            self.assertNotIn("tenant settings", lines[3], "a refused sign-in is the secret, not the tenant")
            self.assertTrue(lines[5].startswith("::notice "))
            self.assertIn("HTTP Error 404", open(summary, encoding="utf-8").read())
        out = io.StringIO()
        with mock.patch.dict(os.environ, {}, clear=True), contextlib.redirect_stdout(out):
            V.tell("Fabric not read (x); keeping visitor_economy.json")
        self.assertNotIn("::", out.getvalue(), "no annotations outside GitHub Actions")

    def test_the_refresh_passes_the_fabric_secrets_to_this_unit_only(self):
        wf = (ROOT / ".github" / "workflows" / "rebuild.yml").read_text(encoding="utf-8")
        for k in ("FABRIC_TENANT_ID", "FABRIC_CLIENT_ID", "FABRIC_CLIENT_SECRET"):
            self.assertIn("%s: ${{ inputs.unit == 'visitor_economy' && secrets.%s || '' }}" % (k, k), wf)
        for k in ("FABRIC_WORKSPACE_ID", "FABRIC_DATASET_ID", "FABRIC_DATASET_AIR_ID"):
            self.assertIn("%s: ${{ inputs.unit == 'visitor_economy' && vars.%s || '' }}" % (k, k), wf)
        self.assertNotIn("FABRIC_DATASET_LODGING_ID", wf, "the refresh never reads Hotel Pricing Model, which holds the rate tables")
        sched = json.loads((ROOT / "refresh" / "sources.json").read_text(encoding="utf-8"))
        unit = sched["units"]["visitor_economy"]
        self.assertEqual(unit["runs"], ["python visitor_economy.py"])
        self.assertIn("read", unit["ignore"], "the day of the run is not a change of the data")
        vep = next(s for s in sched["sources"] if s["id"] == "fpr_vep")
        self.assertEqual((vep["unit"], vep["review"]), ("visitor_economy", "human"), "a new month changes the headline figures")

    def test_no_workspace_id_in_the_script(self):
        src = (ROOT / "visitor_economy.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", src), "no workspace or dataset id in the public repository")


class Published(unittest.TestCase):
    def test_the_published_file(self):
        d = json.loads(FILE.read_text(encoding="utf-8"))
        V.check(d)
        self.assertEqual(d["held"], [])
        self.assertIn("gdp_gni", d)
        self.assertLess(FILE.stat().st_size, 20000, "results only: a few hundred figures")
        text = FILE.read_text(encoding="utf-8").lower()
        for word in ("xotelo", "airdna", "hotel_name", "prtc_hotel_id", "rapidapi"):
            self.assertNotIn(word, text)
        a = d["annual"]
        self.assertEqual(a["kind"][str(a["years"][-1])], "projected")
        self.assertEqual(d["region"]["name"], ["East"])


if __name__ == "__main__":
    unittest.main()
