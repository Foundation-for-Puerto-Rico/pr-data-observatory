"""Tests for ntm_stops.py (roadmap DX-4, wanted row ntm-stops; docs/dx4-point-layers.md): the layer holds only the stops of municipal services
with no feed in operators.json, and the build keeps boarding points once."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import ntm_stops as N  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
FIELDS = {"id", "name", "op", "municipio", "geoid", "wc"}


class Published(unittest.TestCase):
    def test_fields_and_operators(self):
        d = json.loads((DATA / "ntm_stops.geojson").read_text(encoding="utf-8"))
        keep = set(N.without_feed().values())
        self.assertEqual(d["notes"]["stops"], len(d["features"]))
        self.assertEqual(sum(o["stops"] for o in d["notes"]["by_operator"]), len(d["features"]))
        for f in d["features"]:
            p = f["properties"]
            self.assertLessEqual(set(p), FIELDS)
            self.assertIn(p["op"], keep)
            self.assertIn(p.get("wc", 1), (1, 2))
            self.assertTrue(p["geoid"].startswith("72"))
            lon, lat = f["geometry"]["coordinates"]
            self.assertTrue(-68 < lon < -65 and 17.8 < lat < 18.6)


class Build(unittest.TestCase):
    def test_only_operators_without_a_feed_and_boarding_points(self):
        base = {"stop_lat": 18.38, "stop_lon": -65.96, "wheelchair_boarding": "", "download_date": "2026-09-23", "stop_name": "Plaza"}
        rows = [dict(base, ntd_id="40125", stop_id="1", location_type="0"), dict(base, ntd_id="40125", stop_id="1", location_type="0"),
                dict(base, ntd_id="40125", stop_id="2", location_type="1"), dict(base, ntd_id="40125", stop_id="3", location_type="Null", wheelchair_boarding="2"),
                dict(base, ntd_id="40112", stop_id="9", location_type="0")]
        rows += [dict(base, ntd_id="40086", stop_id=str(i), location_type="0") for i in range(N.FLOOR)]
        d = N.assemble({"read": "2026-12-19", "rows": rows}, {"40125": "Carolina"})
        self.assertEqual([f["properties"]["id"] for f in d["features"]], ["1", "3"])
        self.assertEqual(d["features"][1]["properties"]["wc"], 2)
        self.assertEqual(d["notes"]["repeated"], 1)
        self.assertEqual(d["notes"]["not_a_boarding_point"], 1)
        self.assertEqual(d["vintage"], "2026-09-23")


if __name__ == "__main__":
    unittest.main()
