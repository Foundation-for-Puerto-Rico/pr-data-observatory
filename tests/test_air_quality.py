"""Tests for air_quality.py (roadmap DX-4, wanted row air-quality; docs/dx4-point-layers.md): the published air_monitors.geojson holds only its
documented fields, places every site in a municipio with its Census code and agrees with its notes, and the build works on made-up AirData rows."""
import csv
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import air_quality as AQ  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
ALWAYS = {"id", "municipio", "geoid", "pol", "last", "c"}
OPTIONAL = {"pm25", "pm25y", "pm25ok", "so2", "so2y", "so2ok", "aqiy", "days", "good", "mod", "usg"}


def codes():
    mfc = json.loads((DATA / "municipios.geojson").read_text(encoding="utf-8"))
    return {f["properties"]["municipality"]: f["properties"]["GEOID"] for f in mfc["features"]}


class Published(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads((DATA / "air_monitors.geojson").read_text(encoding="utf-8"))

    def test_documented_fields_and_census_codes(self):
        code = codes()
        for f in self.doc["features"]:
            p = f["properties"]
            self.assertTrue(ALWAYS <= set(p) <= ALWAYS | OPTIONAL, p)
            self.assertEqual(p["geoid"], code[p["municipio"]])
            self.assertEqual(p["id"][:7], "72-" + p["geoid"][2:] + "-")   # the AQS county code is the municipio's
            self.assertIn(p["c"], ("pm25", "so2", "other"))
            self.assertTrue(set(p["pol"]) <= set(AQ.POLLUTANTS.values()))
            if "days" in p:
                self.assertLessEqual(p["good"] + p["mod"] + p["usg"], p["days"])
            lon, lat = f["geometry"]["coordinates"]
            self.assertTrue(-68.1 < lon < -65.1 and 17.8 < lat < 18.6)

    def test_notes_are_the_counts(self):
        n, feats = self.doc["notes"], self.doc["features"]
        self.assertEqual(n["sites"], len(feats))
        self.assertEqual(n["municipios"], len({f["properties"]["municipio"] for f in feats}))
        self.assertEqual(n["with_pm25"], sum(1 for f in feats if "pm25" in f["properties"]))
        self.assertEqual(n["with_so2"], sum(1 for f in feats if "so2" in f["properties"]))
        self.assertTrue(all(n["years"][0] <= f["properties"]["last"] <= n["years"][1] for f in feats))


def zipped(path, rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(path.stem + ".csv", buf.getvalue())


class Build(unittest.TestCase):
    def test_latest_complete_year_wins_and_events_included_rows_are_skipped(self):
        base = {"State Name": "Puerto Rico", "County Code": "061", "Site Num": "0005", "Latitude": "18.42", "Longitude": "-66.11",
                "Parameter Code": "88101", "Pollutant Standard": AQ.PM25_STANDARD, "Event Type": "No Events", "Completeness Indicator": "Y",
                "Arithmetic Mean": "6.5", "99th Percentile": "17"}
        rows24 = [base, {**base, "Event Type": "Events Included", "Arithmetic Mean": "9.9"}]
        rows25 = [{**base, "Completeness Indicator": "N", "Arithmetic Mean": "4.0"}, {**base, "Arithmetic Mean": "7.1"},
                  {**base, "County Code": "123", "Site Num": "0004", "Latitude": "17.98", "Longitude": "-66.29", "Parameter Code": "42401",
                   "Pollutant Standard": AQ.SO2_STANDARD, "99th Percentile": "3.9", "Arithmetic Mean": "0.5"}]
        aqi = {"State": "Puerto Rico", "County": "Guaynabo", "Days with AQI": "100", "Good Days": "90", "Moderate Days": "8",
               "Unhealthy for Sensitive Groups Days": "1", "Unhealthy Days": "1", "Very Unhealthy Days": "0", "Hazardous Days": "0"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(AQ, "CACHE", Path(tmp)), mock.patch.object(AQ, "FLOOR", 1):
            zipped(Path(tmp) / "annual_conc_by_monitor_2024.zip", rows24)
            zipped(Path(tmp) / "annual_conc_by_monitor_2025.zip", rows25)
            zipped(Path(tmp) / "annual_aqi_by_county_2024.zip", [aqi])
            zipped(Path(tmp) / "annual_aqi_by_county_2025.zip", [{**aqi, "Days with AQI": "200"}])
            layer = AQ.assemble([2024, 2025], "2026-12-19")
        by = {f["properties"]["id"]: f["properties"] for f in layer["features"]}
        g = by["72-061-0005"]
        self.assertEqual((g["pm25"], g["pm25y"], g["pm25ok"]), (7.1, 2025, 1))
        self.assertEqual((g["municipio"], g["c"], g["aqiy"], g["days"], g["usg"]), ("Guaynabo", "pm25", 2025, 200, 2))
        s = by["72-123-0004"]
        self.assertEqual((s["municipio"], s["c"], s["so2"], s["pol"]), ("Salinas", "so2", 3.9, ["SO2"]))
        self.assertNotIn("days", s)

    def test_too_few_sites_stops(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(AQ, "CACHE", Path(tmp)):
            zipped(Path(tmp) / "annual_conc_by_monitor_2025.zip", [{"State Name": "Texas", "Parameter Code": "88101"}])
            zipped(Path(tmp) / "annual_aqi_by_county_2025.zip", [{"State": "Texas"}])
            with self.assertRaises(SystemExit):
                AQ.assemble([2025], "2026-12-19")

    def test_mayaguez_is_read_from_epa_spelling(self):
        self.assertEqual(AQ.fold("Mayagnez"), AQ.fold("Mayagüez"))


if __name__ == "__main__":
    unittest.main()
