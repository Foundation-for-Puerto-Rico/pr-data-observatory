"""Rainfall by municipio (rainfall.py; docs/rainfall.md): the weighted mean on an invented raster, the reading of a gauge's file on invented lines, and the published
file against figures worked out from the source's files on 2026-12-30.

    python -m unittest tests.test_rainfall
"""
import hashlib
import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np
from shapely.geometry import box

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import rainfall  # noqa: E402


# Each year: Puerto Rico's rain in mm and as a percent of its 1991-2020 average, and the digest of the 78 municipios (digest), worked out from the source's files with a
# program that adds the cells one at a time, apart from rainfall.py, on 2026-12-30
SOURCE = {1981: (2256, 122, "7e3ae409581c"), 1982: (1752, 95, "581f4958cd0f"), 1983: (1791, 97, "89772ef46359"), 1984: (1874, 101, "b857356f745c"),
          1985: (2045, 111, "d12951825561"), 1986: (1878, 102, "2b7e68664210"), 1987: (2206, 119, "1c9fc2144953"), 1988: (1806, 98, "6b7ef0fa612a"),
          1989: (1577, 85, "70577a412669"), 1990: (1876, 102, "79c73d6de719"), 1991: (1358, 73, "d0e1579c846c"), 1992: (2025, 110, "e2420b61651d"),
          1993: (1714, 93, "e6dd0bf4c8c4"), 1994: (1238, 67, "17396a4be91a"), 1995: (1686, 91, "546cff19f35a"), 1996: (1802, 98, "85cb8e603125"),
          1997: (1383, 75, "c357d6f8aeae"), 1998: (2242, 121, "85b5b92bf6e0"), 1999: (2072, 112, "e42926047087"), 2000: (1512, 82, "a1c14625b7f2"),
          2001: (1719, 93, "a2a73589867a"), 2002: (1557, 84, "c877f82af12e"), 2003: (2273, 123, "af3f7a20bb7d"), 2004: (1999, 108, "0aab266a54c4"),
          2005: (2375, 128, "8ed8d4e3d860"), 2006: (1875, 101, "b9421076cbb2"), 2007: (1900, 103, "3b551fb84567"), 2008: (1876, 102, "4cdf2ba89aa1"),
          2009: (1798, 97, "e1817c01248a"), 2010: (2460, 133, "d7d00121d931"), 2011: (2371, 128, "5b321a1ac956"), 2012: (1796, 97, "c1d08cc5b994"),
          2013: (1914, 104, "2655707174cb"), 2014: (1618, 88, "d98b5668a8f3"), 2015: (1446, 78, "854626157387"), 2016: (2051, 111, "ef0fea71b076"),
          2017: (2418, 131, "a1ddb44ab3dc"), 2018: (1599, 87, "472cb041f25a"), 2019: (1560, 84, "a3885d669579"), 2020: (1807, 98, "a8ffb62355bd"),
          2021: (1492, 81, "14471ea1f655"), 2022: (1975, 107, "9c621ca03da2"), 2023: (1671, 90, "8d5374cbce6f"), 2024: (2071, 112, "3153d58b4144"),
          2025: (1780, 96, "2b1da736b996")}
AVERAGE = (1848, "cd0ce9873fe4")


def digest(doc, year, *keys):
    """The first 12 characters of the SHA-1 of "geoid:value:value" of the 78 municipios, one after the other in the order of their codes, with a semicolon after each."""
    v = {x["key"]: x["years"][str(year)] for x in doc["vars"] if x["key"] in keys}
    rows = sorted(":".join(map(str, (g, *(v[k][i] for k in keys)))) for i, g in enumerate(doc["geo"]["ids"]) if g != "72")
    return hashlib.sha1("".join(r + ";" for r in rows).encode()).hexdigest()[:12]


class ZonalMean(unittest.TestCase):
    """A raster of 2 rows and 3 columns of one-degree cells: longitudes 0 to 3, latitudes 60 to 62."""
    GRID = np.array([[100.0, 200.0, 300.0], [400.0, 500.0, -9999.0]])
    T = (1.0, 0.0, 0.0, 0.0, -1.0, 62.0)

    def mean(self, shape):
        w = rainfall.weights({"x": shape}, self.T, self.GRID.shape)["x"]
        return rainfall.mean(self.GRID, w)

    def test_a_shape_inside_one_cell_has_its_value(self):
        self.assertEqual(self.mean(box(0.2, 61.2, 0.4, 61.4)), 100)

    def test_each_cell_counts_by_the_land_in_it(self):
        self.assertAlmostEqual(self.mean(box(0.75, 61.2, 1.75, 61.8)), 0.25 * 100 + 0.75 * 200)

    def test_a_cell_nearer_the_equator_has_more_land(self):
        a, b = math.cos(math.radians(61.5)), math.cos(math.radians(60.5))
        self.assertAlmostEqual(self.mean(box(0, 60, 1, 62)), (100 * a + 400 * b) / (a + b))

    def test_the_sea_does_not_count(self):
        self.assertAlmostEqual(self.mean(box(1.5, 60.2, 2.5, 60.8)), 500, msg="the cell of -9999 is left out")
        self.assertIsNone(self.mean(box(2.2, 60.2, 2.8, 60.8)), "a shape with no cell with a value has none")


class Gauges(unittest.TestCase):
    def test_only_full_years_and_checked_readings_count(self):
        day = lambda y, n, v="10", flag="": ["RQ", f"{y}{n:04d}", "PRCP", v, "", flag, "7", ""]
        rows = [day(2001, n) for n in range(360)] + [day(2001, 400, "9999", "X")] + [day(2002, n) for n in range(359)] + [["RQ", "20010101", "TMAX", "300", "", "", "7", ""]]
        self.assertEqual(rainfall.gauge_years(rows), {2001: 360.0})


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((ROOT / "site" / "data" / rainfall.OUT).read_text(encoding="utf-8"))
        cls.v = {v["key"]: v for v in cls.doc["vars"]}

    def at(self, key, geo, year):
        return self.v[key]["years"][str(year)][self.doc["geo"]["ids"].index(geo)]

    def test_every_year_is_the_source_s(self):
        self.assertEqual(self.doc["years"], list(SOURCE))
        for key in ("rain_mm", "rain_pct"):
            self.assertEqual(list(self.v[key]["years"]), [str(y) for y in SOURCE])
        for year, (mm, pct, mark) in SOURCE.items():
            self.assertEqual((self.at("rain_mm", "72", year), self.at("rain_pct", "72", year)), (mm, pct), year)
            self.assertEqual(digest(self.doc, year, "rain_mm", "rain_pct"), mark, f"{year}: the value of a municipio is not the one in the source file")

    def test_the_average_is_the_source_s(self):
        self.assertEqual(list(self.v["rain_avg_mm"]["years"]), ["2020"])
        self.assertEqual((self.at("rain_avg_mm", "72", 2020), digest(self.doc, 2020, "rain_avg_mm")), AVERAGE)

    def test_mona_is_not_in_mayaguez(self):
        self.assertEqual(self.at("rain_avg_mm", "72097", 2020), 2189, "with Mona it would be about 1,869")

    def test_the_words_say_estimate_and_name_the_municipios_with_few_cells(self):
        for v in self.v.values():
            self.assertIn("estimate", v["label"])
            self.assertIn("not a measurement", v["definition"])
        self.assertEqual(sorted(self.doc["notes"]["few_cells"]), ["Arroyo", "Barceloneta", "Cataño", "Culebra", "Florida", "Hormigueros", "Loíza", "Maunabo", "Rincón", "Trujillo Alto"])
        for e in json.loads((ROOT / "dictionary_src" / "entries" / "rainfall.json").read_text(encoding="utf-8")):
            text = " ".join(e["caveats"])
            for n in self.doc["notes"]["few_cells"]:
                self.assertIn(n, text, e["id"])
            self.assertIn("Do not use it to say whether rain has gone up or down", text, e["id"])


if __name__ == "__main__":
    unittest.main()
