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
# program that adds the cells one at a time, apart from rainfall.py, on 2026-12-30; the names in the digest are those of municipios.geojson
SOURCE = {1981: (2256, 122, "3de819700dae"), 1982: (1752, 95, "fbdc2b80ce63"), 1983: (1791, 97, "992200464bac"), 1984: (1874, 101, "9e71d2d62f56"),
          1985: (2045, 111, "5a3bbd7b2863"), 1986: (1878, 102, "8e15f3043ebd"), 1987: (2206, 119, "84ac3e4101e0"), 1988: (1806, 98, "e96064bc2415"),
          1989: (1577, 85, "194d24322927"), 1990: (1876, 102, "df2756b4faba"), 1991: (1358, 73, "ebb6f0c72beb"), 1992: (2025, 110, "8069677ebe23"),
          1993: (1714, 93, "1f22b8f0012f"), 1994: (1238, 67, "94c75fba6464"), 1995: (1686, 91, "df27a5eada73"), 1996: (1802, 98, "c7415157b528"),
          1997: (1383, 75, "263293ead8e6"), 1998: (2242, 121, "b55b1604bfb1"), 1999: (2072, 112, "6670e82b54a3"), 2000: (1512, 82, "46399f4b671d"),
          2001: (1719, 93, "d90960ba28e4"), 2002: (1557, 84, "ac41adf27bb0"), 2003: (2273, 123, "4ff47dfdc4e1"), 2004: (1999, 108, "19c12db2bb18"),
          2005: (2375, 128, "3ab79624685d"), 2006: (1875, 101, "3d15bd811061"), 2007: (1900, 103, "3f162e99a160"), 2008: (1876, 102, "ac74615b51df"),
          2009: (1798, 97, "857ce4031c03"), 2010: (2460, 133, "857fb1c9085a"), 2011: (2371, 128, "c997920e0fc5"), 2012: (1796, 97, "05c75969a6f3"),
          2013: (1914, 104, "2b415284b99d"), 2014: (1618, 88, "6a94b036686c"), 2015: (1446, 78, "03845dd7dd75"), 2016: (2051, 111, "cc2ccc7de5e6"),
          2017: (2418, 131, "d606a717c1c0"), 2018: (1599, 87, "68e9d3af56b0"), 2019: (1560, 84, "516a3b1b8761"), 2020: (1807, 98, "c443d462588e"),
          2021: (1492, 81, "28c0b370ae47"), 2022: (1975, 107, "b129625ba88b"), 2023: (1671, 90, "726d8d7c0460"), 2024: (2071, 112, "90c25edba217"),
          2025: (1780, 96, "67ac470a5327")}
AVERAGE = (1848, "013181288ef7")


def digest(doc, year, *keys):
    """The first 12 characters of the SHA-1 of "geoid:name:value:value" of the 78 municipios, one after the other in the order of their codes, with a semicolon after each."""
    v = {x["key"]: x["years"][str(year)] for x in doc["vars"] if x["key"] in keys}
    rows = sorted(":".join(map(str, (g, doc["geo"]["names"][i], *(v[k][i] for k in keys)))) for i, g in enumerate(doc["geo"]["ids"]) if g != "72")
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

    def test_a_missing_day_presumed_zero_is_missing(self):
        rows = [["RQ", f"2001{n:04d}", "PRCP", "10", "P" if n > 358 else "", "", "7", ""] for n in range(365)]
        self.assertEqual(rainfall.gauge_years(rows), {}, "359 days were read: NOAA's flag P is a missing day, not a dry one")
        self.assertEqual(rainfall.gauge_years(rows, 350), {2001: 359.0})

    def test_a_gauge_on_the_line_between_two_cells(self):
        t = (0.05000000074505806, 0.0, -67.34999921545386, 0.0, -0.05000000074505806, 18.599999755620956)   # the corner as the file gives it, a 32-bit number
        self.assertEqual(rainfall.cell_of(18.1833, -66.15, t), (8, 24), "the cell to the east, as the grid of 0.05 degrees says")
        self.assertEqual(rainfall.cell_of(18.4325, -66.0108, t), (3, 26))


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

    def test_the_units_and_the_names(self):
        self.assertEqual({k: (v["unit"], v["type"], v["d"]) for k, v in self.v.items()}, {"rain_mm": ("mm", "ratio", 0), "rain_pct": ("%", "rate", 0), "rain_avg_mm": ("mm", "ratio", 0)})
        self.assertTrue(all(300 < x < 6000 for y in self.v["rain_mm"]["years"].values() for x in y), "millimeters, not inches or tenths")
        self.assertEqual(len(set(self.doc["geo"]["names"])), 79)

    def test_mona_is_not_in_mayaguez(self):
        self.assertEqual(self.at("rain_avg_mm", "72097", 2020), 2189, "with Mona it would be about 1,869")

    def test_the_words_say_estimate_and_name_the_municipios_with_few_cells(self):
        for v in self.v.values():
            self.assertIn("estimate", v["label"])
            self.assertIn("not a measurement", v["definition"])
            self.assertEqual({self.doc["geo"]["names"][self.doc["geo"]["ids"].index(g)]: n for g, n in v["few"].items()}, self.doc["notes"]["few_cells"])
            for n in self.doc["notes"]["few_cells"]:
                self.assertIn(n, v["caution"])
        self.assertEqual(sorted(self.doc["notes"]["few_cells"]), ["Arroyo", "Barceloneta", "Cataño", "Culebra", "Florida", "Hormigueros", "Loíza", "Maunabo", "Rincón", "Trujillo Alto"])
        for e in json.loads((ROOT / "dictionary_src" / "entries" / "rainfall.json").read_text(encoding="utf-8")):
            text = " ".join(e["caveats"])
            for n in self.doc["notes"]["few_cells"]:
                self.assertIn(n, text, e["id"])
            for words in ("Do not use it to say whether rain has gone up or down", "The comparison is not independent", "19% less", "34% more", "29 in 2024"):
                self.assertIn(words, text, e["id"])


if __name__ == "__main__":
    unittest.main()
