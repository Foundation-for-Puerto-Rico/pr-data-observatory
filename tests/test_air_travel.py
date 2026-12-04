"""Tests for air_travel.py (passengers, seats, flights and cargo of every non-stop flight into and out of Puerto Rico, BTS T-100 Segment; decision 120;
docs/air-travel.md): the sums on a small made-up year, and the published files."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import air_travel as M  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
HEAD = ",".join(M.FIELDS)


def line(pax, seats, fl, carrier, o, ocity, ost, oc, ocn, d, dcity, dst, dc, dcn, y, m, freight=0, mail=0, cls="F"):
    vals = {"DEPARTURES_PERFORMED": fl, "SEATS": seats, "PASSENGERS": pax, "FREIGHT": freight, "MAIL": mail, "UNIQUE_CARRIER": carrier,
            "ORIGIN": o, "ORIGIN_CITY_NAME": f'"{ocity}"', "ORIGIN_STATE_ABR": ost, "ORIGIN_COUNTRY": oc, "ORIGIN_COUNTRY_NAME": ocn,
            "DEST": d, "DEST_CITY_NAME": f'"{dcity}"', "DEST_STATE_ABR": dst, "DEST_COUNTRY": dc, "DEST_COUNTRY_NAME": dcn, "YEAR": y, "MONTH": m, "CLASS": cls}
    return ",".join(str(vals[f]) for f in M.FIELDS)


SJU = ("SJU", "San Juan, PR", "PR", "US", "United States")
VQS = ("VQS", "Vieques, PR", "PR", "US", "United States")
MCO = ("MCO", "Orlando, FL", "FL", "US", "United States")
SDQ = ("SDQ", "Santo Domingo, Dominican Republic", "", "DO", "Dominican Republic")
YYZ = ("YYZ", "Toronto, Canada", "ON", "CA", "Canada")
MIA = ("MIA", "Miami, FL", "FL", "US", "United States")


class Assemble(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old = M.CACHE, M.FIRST_YEAR
        M.CACHE, M.FIRST_YEAR = Path(self.tmp.name), 2025
        rows = [HEAD,
                line(100, 150, 1, "AA", *MCO, *SJU, 2025, 1), line(90, 150, 1, "B6", *MCO, *SJU, 2025, 1),   # two airlines, one route
                line(80, 150, 1, "AA", *SJU, *MCO, 2025, 1),
                line(40, 50, 1, "XX", *SDQ, *SJU, 2025, 2),
                line(30, 40, 1, "YY", *YYZ, *SJU, 2025, 2),
                line(7, 9, 1, "ZZ", *SJU, *VQS, 2025, 2),                                                    # within Puerto Rico
                line(0, 0, 2, "CG", *MIA, *SJU, 2026, 1, freight=5000, mail=100, cls="P")]                   # cargo only
        (M.CACHE / "t100_2025.csv").write_text("\n".join(rows[:-1]) + "\n", encoding="utf-8")
        (M.CACHE / "t100_2026.csv").write_text("\n".join([HEAD, rows[-1]]) + "\n", encoding="utf-8")
        (M.CACHE / "read.json").write_text(json.dumps({"read": "2026-12-04", "latest": "2026-01"}), encoding="utf-8")
        self.doc, self.routes, self.pop = M.assemble()

    def tearDown(self):
        M.CACHE, M.FIRST_YEAR = self.old
        self.tmp.cleanup()

    def test_months_run_to_the_latest_and_no_further(self):
        self.assertEqual(self.doc["months"][0], "2025-01")
        self.assertEqual(self.doc["months"][-1], "2026-01")
        self.assertEqual(len(self.doc["months"]), 13)

    def test_arrivals_departures_and_flights_within_the_island(self):
        a = self.doc["monthly"]["ALL"]
        self.assertEqual(a["in"][:2], [190, 70])
        self.assertEqual(a["out"][:2], [80, 0])
        self.assertEqual(a["island"][:2], [0, 7], "within Puerto Rico: counted once, not as an arrival or a departure")
        self.assertEqual(self.doc["monthly"]["VQS"]["island"][1], 7, "at the airport where it lands")
        self.assertEqual(a["seats_in"][0], 300)
        self.assertEqual(a["cargo_in"][12], 5100, "freight and mail, of cargo flights too")

    def test_routes_by_year_sum_both_ways_and_count_airlines_without_names(self):
        sju = {(r[0], self.routes["years"][r[1]]): r for r in self.routes["routes"]["SJU"]}
        self.assertEqual(sju[("MCO", 2025)][2:], [190, 80, 450, 3, 2])
        self.assertNotIn(("MIA", 2026), sju, "a route with cargo only is left out")
        self.assertNotIn("AA", json.dumps(self.routes))
        self.assertNotIn("B6", json.dumps(self.routes))

    def test_places_keep_the_city_and_a_region(self):
        P = self.routes["places"]
        self.assertEqual(P["MCO"], ["Orlando", "FL", "mainland"])
        self.assertEqual(P["SDQ"], ["Santo Domingo", "Dominican Republic", "caribbean"])
        self.assertEqual(P["YYZ"], ["Toronto", "Canada", "canada"])

    def test_the_pop_up_has_the_last_12_months_by_faa_code(self):
        self.assertEqual(self.pop["from"], "2025-02")
        self.assertEqual(self.pop["airports"]["SJU"], [70, 0, 0, 190, 80])
        self.assertEqual(self.pop["airports"]["VQS"], [0, 0, 7, 0, 0])

    def test_airports_carry_a_name_and_municipio(self):
        sju = next(a for a in self.doc["airports"] if a["code"] == "SJU")
        self.assertEqual((sju["name"], sju["municipio"]), ("Luis Muñoz Marín International", "Carolina"))


class Parts(unittest.TestCase):
    def test_region(self):
        self.assertEqual(M.region("US", "VI"), "usvi")
        self.assertEqual(M.region("US", "NY"), "mainland")
        self.assertEqual(M.region("DO", ""), "caribbean")
        self.assertEqual(M.region("CO", ""), "latin")
        self.assertEqual(M.region("ES", ""), "europe")
        self.assertEqual(M.region("CA", "ON"), "canada")
        self.assertEqual(M.region("NG", ""), "other")

    def test_latest_month_is_read_from_the_download_page(self):
        self.assertEqual(M.latest_month("<b>Latest Available Data: August 2026</b>"), "2026-08")
        with self.assertRaises(SystemExit):
            M.latest_month("<p>nothing here</p>")


@unittest.skipUnless((DATA / "air_travel.json").exists(), "air_travel.json not built")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = json.loads((DATA / "air_travel.json").read_text(encoding="utf-8"))
        cls.R = json.loads((DATA / "air_routes.json").read_text(encoding="utf-8"))

    def test_the_island_is_the_sum_of_its_airports(self):
        a = self.D["monthly"]["ALL"]
        for key in ("in", "out", "island"):
            for k in range(len(self.D["months"])):
                self.assertEqual(a[key][k], sum(self.D["monthly"][x["code"]][key][k] for x in self.D["airports"]), (key, self.D["months"][k]))

    def test_the_routes_add_up_to_the_months(self):
        a = self.D["monthly"]["ALL"]
        for yi, y in enumerate(self.R["years"]):
            ks = [k for k, m in enumerate(self.D["months"]) if m.startswith(str(y))]
            r = [x for lst in self.R["routes"].values() for x in lst if x[1] == yi]
            self.assertEqual(sum(x[2] for x in r), sum(a["in"][k] for k in ks), y)
            self.assertEqual(sum(x[3] for x in r), sum(a["out"][k] for k in ks), y)

    def test_san_juan_2025_matches_the_check_of_decision_120(self):
        ks = [k for k, m in enumerate(self.D["months"]) if m.startswith("2025")]
        a = self.D["monthly"]["ALL"]
        self.assertEqual(sum(a["in"][k] for k in ks), 7101472)
        self.assertEqual(sum(a["out"][k] for k in ks), 7091918)
        sju, k = self.D["monthly"]["SJU"], self.D["months"].index("2025-07")
        self.assertEqual(sju["in"][k] + sju["island"][k], 678537, "with the flights from Vieques and Culebra, as the Visitor economy page counts San Juan's arrivals")

    def test_no_airline_is_named_and_every_place_has_a_known_region(self):
        self.assertNotIn("UNIQUE_CARRIER", json.dumps(self.R))
        for name in ("JetBlue", "American Airlines", "Spirit", "Delta", "United Air"):
            self.assertNotIn(name, json.dumps(self.R) + json.dumps(self.D))
        self.assertTrue(all(p[2] in self.R["regions"] for p in self.R["places"].values()))
        used = {x[0] for lst in self.R["routes"].values() for x in lst}
        self.assertEqual(used, set(self.R["places"]))


if __name__ == "__main__":
    unittest.main()
