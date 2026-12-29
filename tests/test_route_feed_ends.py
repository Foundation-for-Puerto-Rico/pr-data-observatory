"""The end date of each timetable on the route analysis page follows the transit refresh (refresh_network.refresh_feed_ends)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import refresh_network  # noqa: E402

DATA = ROOT / "site" / "data"


class FeedEnds(unittest.TestCase):
    def test_a_renewed_timetable_replaces_the_date(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            page = {"operators": [{"operator": "a", "operator_name": "A", "feed_end": "2026-01-31"}, {"operator": "b", "operator_name": "B", "feed_end": "2026-06-15"}], "routes": []}
            (d / "route_compare.json").write_text(json.dumps(page), encoding="utf-8")
            (d / "operators.json").write_text(json.dumps({"operators": [{"id": "a", "feed": {"end": "2027-10-29"}}, {"id": "b", "feed": {"status": "none"}}]}), encoding="utf-8")
            refresh_network.refresh_feed_ends(d)
            got = {o["operator"]: o["feed_end"] for o in json.loads((d / "route_compare.json").read_text(encoding="utf-8"))["operators"]}
            self.assertEqual(got, {"a": "2027-10-29", "b": "2026-06-15"})

    def test_the_published_dates_are_those_of_the_feeds(self):
        ends = {o["id"]: (o.get("feed") or {}).get("end") for o in json.loads((DATA / "operators.json").read_text(encoding="utf-8"))["operators"]}
        for o in json.loads((DATA / "route_compare.json").read_text(encoding="utf-8"))["operators"]:
            self.assertEqual(o["feed_end"], ends[o["operator"]], o["operator"])

    def test_only_systems_with_a_timetable_are_counted_as_other_systems(self):
        names = {n for r in json.loads((DATA / "route_compare.json").read_text(encoding="utf-8"))["routes"] for n in r["other_operator_names"].split("; ") if n}
        self.assertNotIn("Autoridad Metropolitana de Autobuses", names)
        self.assertIn("San Juan", names)


if __name__ == "__main__":
    unittest.main()
