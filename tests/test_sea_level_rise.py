"""Sea level by year of the Simulations page (sea_level_rise.py; docs/simulations.md): the arithmetic on made-up figures, and the published files against NOAA's table and the exposure series."""
import json
import unittest
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

import sea_level_rise as S
from surge_surface import row_km2
from tests.test_surge_surface import read_png

DATA = Path(__file__).resolve().parents[1] / "site" / "data"
# NOAA CO-OPS, slr_projections, station 9755371 (San Juan), central values in cm above 2005, 2030 to 2100, read 2026-12-30
SAN_JUAN = {"Low": [10, 14, 19, 23, 26, 30, 33, 37], "Intermediate-Low": [12, 17, 23, 29, 36, 42, 49, 56], "Intermediate": [12, 19, 27, 36, 47, 62, 80, 103],
            "Intermediate-High": [13, 21, 33, 49, 71, 96, 122, 153], "High": [14, 24, 39, 62, 93, 127, 166, 207]}
# The same, [low, high] of a few cases: the values NOAA calls the confidence interval
SAN_JUAN_RANGE = {("Low", 2030): [7, 14], ("Low", 2100): [28, 47], ("Intermediate-Low", 2060): [23, 36], ("Intermediate", 2050): [20, 35], ("Intermediate", 2100): [82, 117],
                  ("Intermediate-High", 2080): [70, 115], ("High", 2050): [28, 56], ("High", 2100): [182, 225]}
# Fixed cells: (place, longitude, latitude, first foot low and not connected, first foot under the sea, wet at 0 ft), read from NOAA's polygons at the point with
# exposure.points_in_polygons, not from the picture. Each one differs from its four neighbors, so a picture that is one cell off fails.
CELLS = [("Cataño", -66.13975, 18.46225, 0, 3, 0), ("Cataño", -66.16475, 18.43875, 1, 8, 0), ("Cataño", -66.14225, 18.45375, 0, 0, 0),
         ("Loíza", -65.98975, 18.45975, 0, 2, 0), ("Loíza", -65.85925, 18.42575, 2, 6, 0), ("Loíza", -65.99225, 18.45875, 0, 0, 0),
         ("Ponce", -66.59475, 17.99575, 0, 1, 0), ("Ponce", -66.59125, 17.98675, 1, 7, 0), ("Ponce", -66.56925, 17.99925, 0, 0, 0)]
WET_AT_0FT = 3392   # NOAA's 0 ft layer (PR_slr_0ft of PR_slr_final_dist.gdb) with the 2020 census blocks (P.L. 94-171), counted apart from this script on 2026-12-30
ISLAND = {1: 11005, 2: 16777, 3: 25302, 4: 42393, 5: 63851, 6: 87127, 7: 111795, 8: 150858, 10: 213681}


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


class Arithmetic(unittest.TestCase):
    def test_a_height_lies_on_or_over_a_whole_foot(self):
        self.assertEqual([S.feet_below(v) for v in (0, 30, 30.48, 60.9, 60.96, 210)], [0, 0, 1, 1, 2, 6])

    def test_cell_centers_inside_polygons_with_holes(self):
        ring = Polygon([(0, 0), (4, 0), (4, 4), (0, 4)], [[(1, 1), (3, 1), (3, 3), (1, 3)]])
        got = S.inside([ring, Polygon([(4.6, 0), (6, 0), (6, 1)])], 1, (0, 0, 6, 4)).astype(int).tolist()
        self.assertEqual(got, [[1, 1, 1, 1, 0, 0], [1, 0, 0, 1, 0, 0], [1, 0, 0, 1, 0, 0], [1, 1, 1, 1, 0, 1]])

    def test_projections_stop_when_the_zero_moves(self):
        row = lambda sc, y, v: {"stationId": "1", "units": "cm", "reportYear": 2022, "scenario": sc, "projectionYear": y, "projectionRsl": v, "projectionCiLow": v, "projectionCiHigh": v}   # noqa: E731
        ok = {"SlrProjections": [row(sc, y, 0.0 if y == 2005 else 5.0) for sc in S.SCENARIOS for y in (2005, 2030)]}
        self.assertEqual(S.projections(ok, "1"), ([2005, 2030], {sc: [[0, 0, 0], [5, 5, 5]] for sc in S.SCENARIOS}))
        ok["SlrProjections"][0]["projectionRsl"] = 1.0
        with self.assertRaises(SystemExit):
            S.projections(ok, "1")

    def test_pack_keeps_dry_at_zero(self):
        idx, pal = S.pack(np.array([[0, 2, 0]], np.uint8), np.array([[0, 3, 0]], np.uint8), np.array([[0, 0, 1]], np.uint8))
        self.assertEqual((idx.tolist(), pal), ([[0, 2, 1]], [(0, 0, 1), (2, 3, 0)]))


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.D = load("sea_level_rise.json")

    def height(self, station, scenario, year):
        st = self.D["stations"][station]
        return st["cm"][scenario][self.D["years"].index(year)][0] + sum(st["offset_cm"].values())

    def test_the_heights_are_noaas(self):
        st = self.D["stations"]
        for sc, want in SAN_JUAN.items():
            self.assertEqual([st["san_juan"]["cm"][sc][self.D["years"].index(y)][0] for y in range(2030, 2101, 10)], want, sc)
        for (sc, y), want in SAN_JUAN_RANGE.items():
            self.assertEqual(st["san_juan"]["cm"][sc][self.D["years"].index(y)][1:], want, (sc, y))
        self.assertEqual({st["san_juan"]["cm"][sc][self.D["years"].index(2020)][0] for sc in S.SCENARIOS}, {7}, "the text says 0.3 ft by 2020: 7 cm and the 3 of the offsets")
        for s in st.values():
            self.assertEqual(s["offset_cm"], {"1992_2000": 2.0, "2000_2005": 1.0})
            for rows in s["cm"].values():
                self.assertEqual(len(rows), len(self.D["years"]))
                self.assertTrue(all(lo <= c <= hi for c, lo, hi in rows))

    def test_the_two_gauges_never_fall_in_different_feet_to_2100(self):
        for sc in S.SCENARIOS:
            for y in range(2030, 2101, 10):
                a, b = self.height("san_juan", sc, y), self.height("magueyes", sc, y)
                self.assertEqual(S.feet_below(a), S.feet_below(b), (sc, y))
                self.assertLessEqual(abs(a - b), 2)

    def test_the_residents_of_each_foot_are_the_published_ones(self):
        m, b = load("exposure_municipio.json"), load("exposure_barrio.json")
        for n in S.FEET:
            for kind in ("slr", "low"):
                pop = m["vars"][f"{kind}_{n}ft"]["pop"]
                by = dict.fromkeys(m["geo"]["ids"], 0)
                for g, v in zip(b["geo"]["ids"], b["vars"][f"{kind}_{n}ft"]["pop"]):
                    by[g[:5]] += v
                self.assertEqual(by, dict(zip(m["geo"]["ids"], pop)), f"{kind} {n} ft: the barrios of every municipio add up to it")
            if n in ISLAND:
                self.assertEqual(sum(m["vars"][f"slr_{n}ft"]["pop"]), ISLAND[n])

    def test_the_residents_of_the_0_ft_map(self):
        self.assertEqual(self.D["residents_today"], WET_AT_0FT)
        by = {p["geoid"]: p["pop_0ft"] for p in self.D["municipios"]}
        got = dict.fromkeys(by, 0)
        for p in self.D["barrios"]:
            got[p["geoid"][:5]] += p["pop_0ft"]
        self.assertEqual((sum(by.values()), got), (WET_AT_0FT, by))
        for level in ("municipio", "barrio"):
            x = load(f"exposure_{level}.json")
            one = dict(zip(x["geo"]["ids"], x["vars"]["slr_1ft"]["pop"]))
            self.assertTrue(all(0 <= p["pop_0ft"] <= one[p["geoid"]] for p in self.D[level + "s"]), "a place has no more residents at 0 ft than at 1 ft")

    def test_every_place_with_residents_is_listed_with_its_box(self):
        for level in ("municipio", "barrio"):
            x = load(f"exposure_{level}.json")
            want = {g for i, g in enumerate(x["geo"]["ids"]) if any(x["vars"][f"{k}_{n}ft"]["pop"][i] for k in ("slr", "low") for n in S.FEET)}
            self.assertEqual({p["geoid"] for p in self.D[level + "s"]}, want)

    def test_fixed_cells_are_where_noaa_has_them(self):
        idx, pal = read_png(DATA / "sea_level_rise.png")
        w, _, _, n = self.D["bounds"]
        read = lambda picture: [tuple(int(v) for v in pal[picture[int((n - lat) / S.STEP), int((lon - w) / S.STEP)]]) for _, lon, lat, *_ in CELLS]   # noqa: E731
        want = [tuple(c[3:]) for c in CELLS]
        self.assertEqual(read(idx), want)
        wrong = {"mirrored east to west": idx[:, ::-1], "mirrored north to south": idx[::-1], "turned around": idx[::-1, ::-1],
                 **{f"moved {d} cell on axis {a}": np.roll(idx, d, a) for d in (1, -1) for a in (0, 1)}}
        for name, picture in wrong.items():
            self.assertNotEqual(read(picture), want, name)

    def test_the_picture_draws_noaas_area_at_every_foot(self):
        idx, pal = read_png(DATA / "sea_level_rise.png")
        self.assertEqual([idx.shape[1], idx.shape[0]], self.D["size"])
        w, s, e, n = self.D["bounds"]
        self.assertAlmostEqual((e - w) / idx.shape[1], S.STEP, places=8)
        area = row_km2(n, S.STEP, S.STEP, idx.shape[0])
        code = np.vstack([[0, 0, 0], pal[:]]) if len(pal) == idx.max() else pal
        low, sea = code[:, 0].astype(int), code[:, 1].astype(int)
        for f in S.FEET:
            k = self.D["km2"][str(f)]
            drawn = lambda on: float((np.count_nonzero(on[idx], axis=1) * area).sum())   # noqa: E731
            self.assertAlmostEqual(drawn((sea > 0) & (sea <= f)), k["drawn"], delta=0.1)
            self.assertAlmostEqual(drawn((low > 0) & (low <= f) & ((sea == 0) | (sea > f))), k["low_drawn"], delta=1.5)
            self.assertLess(abs(k["drawn"] / k["noaa"] - 1), 0.005, f"{f} ft")


if __name__ == "__main__":
    unittest.main()
