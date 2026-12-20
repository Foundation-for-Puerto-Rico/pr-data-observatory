"""Tests for nps_visits.py (roadmap DX-4, wanted row nps-visitation): the published nps_visits.json adds up, and the build stops on a broken series."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import nps_visits as N  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


def series(years, v=100000):
    return {"read": "2026-12-19", "rows": [{"y": y, "m": m, "v": v} for y in years for m in range(1, 13)]}


class Published(unittest.TestCase):
    def test_shapes_and_sums(self):
        d = json.loads((DATA / "nps_visits.json").read_text(encoding="utf-8"))
        self.assertEqual(d["months"][0], "1979-01")
        self.assertEqual(len(d["months"]), len(d["visits"]))
        self.assertEqual(len(d["years"]), len(d["annual"]))
        for y, a in zip(d["years"], d["annual"]):
            self.assertEqual(a, sum(v for m, v in zip(d["months"], d["visits"]) if m.startswith(str(y))))
        self.assertEqual(d["notes"]["last_year_visits"], d["annual"][-1])


class Build(unittest.TestCase):
    def test_whole_years_and_partial_year(self):
        src = series(range(1979, 1982))
        src["rows"] += [{"y": 1982, "m": 1, "v": 5}]
        d = N.assemble(src)
        self.assertEqual(d["years"], [1979, 1980, 1981])
        self.assertEqual(d["annual"], [1200000] * 3)
        self.assertEqual(d["months"][-1], "1982-01")

    def test_a_gap_or_a_short_year_stops(self):
        src = series(range(1979, 1982))
        del src["rows"][15]
        with self.assertRaises(SystemExit):
            N.assemble(src)
        with self.assertRaises(SystemExit):
            N.assemble(series(range(1979, 1981), v=10))


if __name__ == "__main__":
    unittest.main()
