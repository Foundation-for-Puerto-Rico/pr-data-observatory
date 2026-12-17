"""Tests for fema_homes.py (homes FEMA inspected after disasters, by ZIP code; docs/fema-homes.md): the published file holds no count from 1 to 9,
its rates and notes follow its counts, and the rules on a few made-up rows."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import fema_homes as M  # noqa: E402

DATA = ROOT / "site" / "data"
SQUARE = {"type": "Polygon", "coordinates": [[[-66.1, 18.2], [-66.0, 18.2], [-66.0, 18.3], [-66.1, 18.3], [-66.1, 18.2]]]}
DECL = {str(n): {"date": "2017-09-20", "title": "T", "type": "Hurricane"} for n in M.DISASTERS.values()}


def row(z, reg, dmg, usd=1000.0, n=4339, city="AGUADA"):
    return {"disasterNumber": n, "zipCode": z, "city": city, "validRegistrations": reg, "totalInspected": reg, "approvedForFemaAssistance": 0, "totalApprovedIhpAmount": usd, "damaged": dmg}


def areas(*zs):
    return {"read": "2026-12-15", "features": [{"z": z, "hu": hu, "geometry": SQUARE} for z, hu in zs]}


class PublishedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "fema_homes_zip.geojson").read_text(encoding="utf-8"))
        cls.props = [f["properties"] for f in cls.doc["features"]]

    def test_no_count_from_1_to_9(self):
        for p in self.props:
            for k in M.DISASTERS:
                for part in ("_reg", "_dmg", "_own", "_rent"):
                    v = p.get(k + part)
                    self.assertTrue(v is None or v == 0 or v >= M.MIN_COUNT, (p["z"], k + part, v))
                if p.get(k + "_s"):
                    self.assertFalse([f for f in p if f.startswith(k) and f != k + "_s"], p["z"])

    def test_only_the_documented_fields(self):
        allowed = {"z", "city", "hu"} | {k + s for k in M.DISASTERS for s in ("", "_reg", "_dmg", "_own", "_rent", "_usd", "_s")}
        for p in self.props:
            self.assertLessEqual(set(p), allowed, p["z"])
            self.assertRegex(p["z"], r"^00[679]\d\d$")

    def test_the_rate_is_damaged_homes_per_100_housing_units(self):
        for p in self.props:
            for k in M.DISASTERS:
                if k in p:
                    self.assertGreaterEqual(p["hu"], M.MIN_UNITS, p["z"])
                    self.assertEqual(p[k], round(100 * p[k + "_dmg"] / p["hu"], 1), (p["z"], k))
                if k + "_own" in p:
                    self.assertEqual(p[k + "_own"] + p[k + "_rent"], p[k + "_dmg"], (p["z"], k))

    def test_the_notes_are_the_counts(self):
        n = self.doc["notes"]
        self.assertEqual(n["zip_code_areas"], len(self.props))
        self.assertGreaterEqual(len(self.props), M.FLOORS["zcta"])
        for k, num in M.DISASTERS.items():
            m = n["disasters"][k]
            self.assertEqual(m["number"], num)
            self.assertEqual(m["damaged_drawn"], sum(p.get(k + "_dmg", 0) for p in self.props), k)
            self.assertEqual(m["zip_codes"], sum(1 for p in self.props if k + "_dmg" in p), k)
            self.assertEqual(m.get("zip_codes_fewer_than_10", 0), sum(1 for p in self.props if p.get(k + "_s")), k)
            self.assertLessEqual(m["damaged_drawn"] + m.get("damaged_no_zip_area", 0), m["damaged"], k)

    def test_the_published_file_is_what_the_cache_gives(self):
        if not (M.CACHE / "fema.json").exists():
            self.skipTest("no cache on this machine")
        self.assertEqual(M.build(check=True), 0)


class Rules(unittest.TestCase):
    def doc(self, owners, renters, zs):
        return M.layer({"owners": owners, "renters": renters, "disasters": DECL, "read": "2026-12-15"}, areas(*zs))

    def test_sums_rate_and_split(self):
        d = self.doc([row("00602", 100, 40), row("00602", 50, 10, city="AGUADA PUEBLO")], [row("00602", 30, 20)], [("00602", 1000)])
        p = d["features"][0]["properties"]
        self.assertEqual((p["ma_reg"], p["ma_dmg"], p["ma_own"], p["ma_rent"], p["ma_usd"], p["ma"], p["city"]), (180, 70, 50, 20, 3000, 7.0, "Aguada"))
        self.assertNotIn("fi_dmg", p)

    def test_a_small_count_hides_the_whole_disaster(self):
        d = self.doc([row("00602", 100, 9)], [], [("00602", 1000)])
        p = d["features"][0]["properties"]
        self.assertEqual(p["ma_s"], 1)
        self.assertEqual([k for k in p if k.startswith("ma") and k != "ma_s"], [])
        self.assertEqual(d["notes"]["disasters"]["ma"]["zip_codes_fewer_than_10"], 1)
        d = self.doc([row("00602", 5, 0)], [], [("00602", 1000)])
        self.assertEqual(d["features"][0]["properties"]["ma_s"], 1)

    def test_a_small_part_hides_only_the_split(self):
        d = self.doc([row("00602", 100, 40)], [row("00602", 20, 3)], [("00602", 1000)])
        p = d["features"][0]["properties"]
        self.assertEqual(p["ma_dmg"], 43)
        self.assertNotIn("ma_own", p)
        self.assertNotIn("ma_rent", p)

    def test_no_rate_for_a_small_area_and_no_area_for_a_post_office_box(self):
        d = self.doc([row("00951", 400, 300), row("00950", 60, 50)], [], [("00951", 242)])
        p = d["features"][0]["properties"]
        self.assertEqual(p["ma_dmg"], 300)
        self.assertNotIn("ma", p)
        m = d["notes"]["disasters"]["ma"]
        self.assertEqual((m["damaged"], m["damaged_drawn"], m["damaged_no_zip_area"], m["zip_codes_no_rate"]), (350, 300, 50, 1))

    def test_other_disasters_are_left_out(self):
        d = self.doc([row("00602", 100, 40, n=1552)], [], [("00602", 1000)])
        self.assertEqual(set(d["features"][0]["properties"]), {"z", "hu"})


if __name__ == "__main__":
    unittest.main()
