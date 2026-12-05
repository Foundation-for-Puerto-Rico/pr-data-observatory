"""Tests for storm_events.py (decision 121, part 3): how rows are counted, on made-up rows, and the published series. No network."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import storm_events as S  # noqa: E402

DATA = ROOT / "site" / "data"
IDS = ["72001", "72003", "72127"]


def row(t, cz, fips, ym):
    return {"EVENT_ID": "1", "EPISODE_ID": "1", "EVENT_TYPE": t, "CZ_TYPE": cz, "CZ_FIPS": fips, "BEGIN_YEARMONTH": ym, "DAMAGE_PROPERTY": "750.00M"}


class Counting(unittest.TestCase):
    def setUp(self):
        rows = {2024: [row("Flash Flood", "C", "1", "202405"), row("Flood", "C", "127", "202410"), row("Heavy Rain", "C", "127", "202410"),
                       row("Excessive Heat", "Z", "1", "202408"), row("Flood", "C", "999", "202411")],
                2025: [row("Thunderstorm Wind", "C", "3", "202512")],
                2026: [row("Flood", "C", "1", "202608")]}
        with mock.patch.object(S, "all_rows", return_value=rows):
            self.c, self.n = S.columns(IDS)

    def test_a_municipio_row_counts_there_and_for_puerto_rico_a_zone_row_for_puerto_rico_only(self):
        self.assertEqual(self.c["storm_events"]["2024"], [1, 0, 2, 5])
        self.assertEqual(self.c["storm_floods"]["2024"], [1, 0, 1, 3])
        self.assertEqual(self.n["years"]["2024"], {"rows": 5, "zone_rows": 1, "unknown_fips": 1})

    def test_whole_years_only(self):
        self.assertEqual(sorted(self.c["storm_events"]), ["2024", "2025"], "2026 ends in August")
        self.assertEqual((self.n["newest_month"], self.n["last_year"]), ("202608", 2025))

    def test_no_damage_published(self):
        self.assertEqual(set(self.c), {"storm_events", "storm_floods"})


@unittest.skipUnless((DATA / "hazard_series.json").exists(), "hazard_series.json not built")
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.H = {v["key"]: v for v in json.loads((DATA / "hazard_series.json").read_text(encoding="utf-8"))["vars"]}

    def test_the_series(self):
        ev, fl = self.H["storm_events"]["years"], self.H["storm_floods"]["years"]
        self.assertEqual(min(ev), "1996")
        self.assertEqual(set(ev), set(fl))
        for y in ev:
            self.assertEqual(len(ev[y]), 79)
            self.assertGreaterEqual(ev[y][-1], sum(ev[y][:78]), f"{y}: Puerto Rico counts the zone rows too")
            self.assertTrue(all(f <= e for f, e in zip(fl[y], ev[y])), y)
        self.assertEqual((ev["2017"][-1], ev["2024"][-1]), (222, 746))
        self.assertEqual(self.H["storm_events"]["sources"], ["noaa_storm_events"])


if __name__ == "__main__":
    unittest.main()
