"""Tests for heat.py: daytime land surface temperature by barrio and municipio (Landsat 8 and 9; docs/heat.md).

  python -m unittest tests.test_heat

The scene reader is checked on small Landsat-like scenes written here (a ST_B10 and a QA_PIXEL GeoTIFF on a 60 m grid): only clear land pixels count, each flag of
QA_PIXEL removes a pixel, the scale and offset give degrees Celsius, cells outside the scene are skipped, and a scene in another UTM zone lands on the right cells.
Where USGS's emissivity is impossible for vegetation the build's own calculation replaces USGS's temperature (the emissivity floor). The composite is checked for its median (odd, even and empty cells, and a cold outlier), its minimum of three views and its water rule (a cell seen as water in
at least half of its cloud-free views has no value; one seen as water less often keeps its land views). The evidence for that floor (heat.py --emissivity-check) is checked on made-up views and cells whose answer is known. The published files are checked without the cache: the 901
barrios in the crosswalk's order, temperatures in a plausible range, the 90th percentile never below the median, shares between 0 and 100, residents never above
the area's, municipios' residents as the sums of their barrios', Puerto Rico's share of hot land close to 10% by construction, and the physics the build checks
(San Juan hotter, Jayuya and Adjuntas cooler than Puerto Rico).
"""
import json
import math
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import heat  # noqa: E402
import raster  # noqa: E402
from test_raster import write_tiff  # noqa: E402

DATA = ROOT / "site" / "data"
CLEAR = 1 << 6                 # QA_PIXEL bit 6: clear
K = lambda c: int(round((c + 273.15 - heat.ST_OFFSET) / heat.ST_SCALE))   # degrees C -> ST_B10 digital number


def scene(d, name, st, qa, x0=500000.0, y0=2050000.0, epsg=32620, extra=None):
    """A Landsat-like scene: ST and QA (and any `extra` bands, {suffix: array}) at 30 m with a 60 m overview (level 1), named as the USGS files are. USGS's
    emissivity band (ST_EMIS) is 0.98 everywhere unless `extra` gives it."""
    kw = dict(tiepoint=(0, 0, 0, x0, y0, 0), scale=(30.0, 30.0, 0), epsg=epsg, tile=16)
    name = name if name.startswith("LC0") else "LC09_" + name
    paths = {}
    for suffix, arr in {"ST_B10": st, "QA_PIXEL": qa, "ST_EMIS": np.full(np.shape(st), 9800), **(extra or {})}.items():
        arr = np.asarray(arr, np.uint16)
        paths[suffix] = write_tiff(Path(d) / f"{name}_{suffix}.TIF", [arr.repeat(2, 0).repeat(2, 1), arr], nodata=None if suffix == "QA_PIXEL" else 0, **kw)
    return {"id": name, "date": "2026-07-01", "epsg": epsg, "cloud": 10, "st": str(paths["ST_B10"]), "qa": str(paths["QA_PIXEL"])}


class SceneReader(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.old = heat.CACHE
        heat.CACHE = Path(self.dir.name) / "cache"

    def tearDown(self):
        heat.CACHE = self.old
        self.dir.cleanup()

    def cells(self, n=4, x0=500000.0, y0=2050000.0):
        """The centers of the first n x n cells of a 60 m grid that starts at the scene's corner."""
        cc, rr = np.meshgrid(np.arange(n), np.arange(n))
        return (x0 + (cc.ravel() + 0.5) * 60, y0 - (rr.ravel() + 0.5) * 60)

    def test_only_clear_land_pixels_count_and_the_scale_gives_celsius(self):
        st = np.full((4, 4), K(35.0))
        qa = np.full((4, 4), CLEAR)
        qa[0, 1] = CLEAR | 1             # fill
        qa[0, 2] = CLEAR | (1 << 4)      # cloud shadow
        qa[0, 3] = CLEAR | (1 << 7)      # water
        qa[1, 0] = 1 << 3                # cloud (not clear)
        sc = scene(self.dir.name, "a", st, qa)
        X, Y = self.cells()
        idx, t, filled, wet = heat.scene_values(sc, {32620: (X, Y)}, lambda: "", None, False)
        self.assertEqual(sorted(idx.tolist()), [0] + list(range(5, 16)))
        self.assertEqual(wet.tolist(), [3])                             # the water view is counted, apart from the land observations
        self.assertFalse(filled.any())
        np.testing.assert_allclose(t, 35.0, atol=0.01)

    def test_cells_outside_the_scene_are_skipped(self):
        sc = scene(self.dir.name, "b", np.full((4, 4), K(30.0)), np.full((4, 4), CLEAR))
        X, Y = self.cells(6)                 # a 6 x 6 grid over a 4 x 4 scene
        idx, _, _, _ = heat.scene_values(sc, {32620: (X, Y)}, lambda: "", None, False)
        self.assertEqual(len(idx), 16)
        self.assertTrue(all(i % 6 < 4 and i // 6 < 4 for i in idx))
        far = (X + 1e6, Y)
        self.assertIsNone(heat.scene_values(sc, {32620: far}, lambda: "", None, False))

    def test_a_scene_in_another_utm_zone_lands_on_the_right_cells(self):
        # a scene in zone 19 whose pixels hold 20 + their column: the grid's cells (zone 20) are mapped through pyproj
        X20, Y20 = np.array([200000.0, 200300.0]), np.array([2030000.0, 2030000.0])
        X19, Y19 = raster.transform_points(X20, Y20, 32620, 32619)
        x0, y0 = math.floor(min(X19) / 60) * 60 - 600, math.ceil(max(Y19) / 60) * 60 + 600
        st = np.array([[K(20.0 + c) for c in range(40)] for _ in range(30)])
        sc = scene(self.dir.name, "z19", st, np.full(st.shape, CLEAR), x0=x0, y0=y0, epsg=32619)
        idx, t, _, _ = heat.scene_values(sc, {32620: (X20, Y20), 32619: (X19, Y19)}, lambda: "", None, False)
        want = [20.0 + math.floor((x - x0) / 60) for x in X19]
        np.testing.assert_allclose(t, want, atol=0.01)

    def test_composite_median_and_minimum_views(self):
        X, Y = self.cells(2)
        temps = [[30, 32], [31, 33], [29, 31], [30, 32], [31, 32], [12, 32]]   # cell 0: five views near 30 and one cold (a cloud edge); cell 1: always ~32
        scs = []
        for k, (a, b) in enumerate(temps):
            st = np.array([[K(a), K(b)], [K(30), K(30)]])
            qa = np.array([[CLEAR, CLEAR], [CLEAR if k < 2 else 1 << 3, 1 << 3]])  # cell 2 has two clear views only; cell 3 none
            scs.append(scene(self.dir.name, f"s{k}", st, qa))
        lst, n, nfill, used, total, check, water, cold, nemis = heat.composite(scs, {32620: (X, Y)}, 4, offline=False, tok=lambda: "", parallel=2, check_fill=False)
        self.assertFalse(water.any())
        self.assertEqual(list(nfill), [0, 0, 0, 0])
        self.assertEqual(list(n), [6, 6, 2, 0])
        self.assertAlmostEqual(lst[0], 30.0, places=2)                   # median of 12, 29, 30, 30, 31, 31: the cold view barely moves it (the mean would be 27.2)
        self.assertAlmostEqual(lst[1], 32.0, places=2)
        self.assertTrue(np.isnan(lst[2]))                                # fewer than three views: no value
        self.assertTrue(np.isnan(lst[3]))
        self.assertEqual((total, len(used)), (14, 6))

    def test_a_clear_view_colder_than_freezing_is_cloud_and_is_left_out(self):
        # the quality band calls a cloud clear on some days (cirrus is not in its clear bit); it reads far below freezing, which no ground in Puerto Rico does
        X, Y = self.cells(2)
        WATER = CLEAR | (1 << 7)
        temps = [[22, 28, 30, 30], [23, 29, 30, 30], [-80, 30, -70, 30], [-95, -60, -70, 30]]   # cell 0: two views of four are cloud, like the cells at Pico del Este
        flags = [[CLEAR, CLEAR, WATER, CLEAR], [CLEAR, CLEAR, WATER, CLEAR], [CLEAR, CLEAR, CLEAR, CLEAR], [CLEAR, CLEAR, CLEAR, CLEAR]]
        scs = [scene(self.dir.name, f"c{k}", np.array([K(x) for x in t]).reshape(2, 2), np.array(f).reshape(2, 2)) for k, (t, f) in enumerate(zip(temps, flags))]
        lst, n, nfill, used, total, check, water, cold, nemis = heat.composite(scs, {32620: (X, Y)}, 4, offline=False, tok=lambda: "", parallel=2, check_fill=False)
        self.assertEqual(list(n), [2, 3, 0, 4])                          # the views that are ground
        self.assertTrue(np.isnan(lst[0]))                                # two views left: no value, not the -28.5 C their median with the cloud gave
        self.assertAlmostEqual(lst[1], 29.0, places=2)                   # the median of 28, 29 and 30, not of those and -60
        self.assertEqual((total, cold), (14, 5))                         # what the quality band calls clear, and how much of it was cloud
        self.assertEqual(list(water), [False, False, True, False])       # cell 2: water on 2 of its 4 cloud-free views, counted as the quality band gives them
        self.assertGreater(heat.MIN_GROUND_C, -5)
        self.assertLessEqual(heat.MIN_GROUND_C, 5)                       # below any ground of a summer morning here; the coolest cell of the build is above 20 C
        # just above the floor a view stays, just below it goes
        one = scene(self.dir.name, "edge", np.array([K(0.5), K(-0.5), K(-40), K(-40)]).reshape(2, 2), np.full((2, 2), CLEAR))
        lst, n, _, used, total, _, _, cold, _ = heat.composite([one], {32620: (X, Y)}, 4, offline=False, tok=lambda: "", parallel=2, check_fill=False)
        self.assertEqual((list(n), total, cold, len(used)), ([1, 0, 0, 0], 4, 3, 1))

    def test_a_cell_seen_as_water_in_half_of_its_views_has_no_value(self):
        # a murky lagoon: the water flag holds on most cloud-free views and fails on a few, which read as cool "land"
        X, Y = self.cells(2)
        WATER = CLEAR | (1 << 7)
        flags = [[WATER, WATER, CLEAR, WATER], [WATER, WATER, CLEAR, WATER], [WATER, CLEAR, CLEAR, WATER], [CLEAR, CLEAR, CLEAR, WATER],
                 [CLEAR, CLEAR, CLEAR, WATER], [CLEAR, CLEAR, CLEAR, 1 << 3], [CLEAR, 1 << 3, WATER, 1 << 3], [CLEAR, 1 << 3, 1 << 3, 1 << 3]]
        scs = [scene(self.dir.name, f"w{k}", np.full((2, 2), K(30.0)), np.array(f).reshape(2, 2)) for k, f in enumerate(flags)]
        lst, n, nfill, used, total, check, water, cold, nemis = heat.composite(scs, {32620: (X, Y)}, 4, offline=False, tok=lambda: "", parallel=2, check_fill=False)
        self.assertEqual(list(n), [5, 4, 6, 0])                          # the land observations
        self.assertEqual(list(water), [False, False, False, True])       # water on 3 of 8, 2 of 6, 1 of 7 and 5 of 5 cloud-free views
        self.assertAlmostEqual(lst[0], 30.0, places=2)
        self.assertTrue(np.isnan(lst[3]))
        # half is enough: a fourth water view on cell 1 (2 of 6 becomes 4 of 8) makes it water, and its four land views no longer give a value
        more = [scene(self.dir.name, f"x{k}", np.full((2, 2), K(30.0)), np.array([CLEAR, WATER, CLEAR, 1 << 3]).reshape(2, 2)) for k in range(2)]
        lst, n, _, _, _, _, water, _, _ = heat.composite(scs + more, {32620: (X, Y)}, 4, offline=False, tok=lambda: "", parallel=2, check_fill=False)
        self.assertEqual((int(n[1]), bool(water[1])), (4, True))
        self.assertTrue(np.isnan(lst[1]))
        self.assertAlmostEqual(lst[0], 30.0, places=2)
        # a scene that sees only water still counts its views
        only = scene(self.dir.name, "only", np.full((2, 2), K(30.0)), np.full((2, 2), WATER))
        v = heat.scene_values(only, {32620: (X, Y)}, lambda: "", None, False)
        self.assertEqual((len(v[0]), sorted(v[3].tolist())), (0, [0, 1, 2, 3]))

    def test_gap_fill_recovers_a_known_temperature_where_usgs_has_none(self):
        # forward model: TOA radiance from a known surface temperature, emissivity from NDVI on heat's table, and an atmosphere; ST_B10 empty (0)
        K1, K2 = heat.K_TIRS["LC09"]
        temps = np.array([[25.0, 38.0], [45.0, 31.0]])
        ndvi_red, ndvi_nir = np.array([[0.05, 0.10], [0.12, 0.03]]), np.array([[0.45, 0.20], [0.18, 0.40]])   # dense vegetation, soil, roof, forest
        ndvi = (ndvi_nir - ndvi_red) / (ndvi_nir + ndvi_red)
        eps = np.interp(ndvi, *heat.EMIS_NDVI)
        at, ur, dr = 0.82, 1.15, 1.95
        B = K1 / (np.exp(K2 / (temps + 273.15)) - 1)
        toa = at * (eps * B + (1 - eps) * dr) + ur
        DN = lambda x, sc, off=0.0: np.round((x - off) / sc)
        extra = {"ST_TRAD": DN(toa, 0.001), "ST_URAD": np.full((2, 2), DN(ur, 0.001)), "ST_DRAD": np.full((2, 2), DN(dr, 0.001)),
                 "ST_ATRAN": np.full((2, 2), DN(at, 0.0001)), "SR_B4": DN(ndvi_red, 0.0000275, -0.2), "SR_B5": DN(ndvi_nir, 0.0000275, -0.2)}
        st = np.array([[0, 0], [0, K(31.0)]])                   # USGS has a value for one cell only
        sc = scene(self.dir.name, "fill", st, np.full((2, 2), CLEAR), extra=extra)
        X, Y = self.cells(2)
        idx, t, how, _ = heat.scene_values(sc, {32620: (X, Y)}, lambda: "", None, False)
        order = np.argsort(idx)
        self.assertEqual(list(how[order]), [heat.GAP, heat.GAP, heat.GAP, heat.USGS])
        np.testing.assert_allclose(t[order], temps.ravel(), atol=0.05)   # the rounding of the bands' integers, not the method

    def test_where_usgs_emissivity_is_impossible_for_vegetation_the_build_computes_the_temperature(self):
        # a forest at 28 C. USGS computed cells 1, 2 and 3 with an emissivity far too low, so its ST_B10 there is far too high (the blocks of El Yunque).
        K1, K2 = heat.K_TIRS["LC09"]
        temp = 28.0
        red, nir = np.array([0.03, 0.03, 0.03, 0.12, 0.03, 0.03]), np.array([0.40, 0.40, 0.40, 0.18, 0.40, 0.40])   # cell 3 is bare (NDVI 0.2), the rest forest (0.86)
        ndvi = (nir - red) / (nir + red)
        eps = np.interp(ndvi, *heat.EMIS_NDVI)
        at, ur, dr = 0.82, 1.15, 1.95
        toa = at * (eps * K1 / (np.exp(K2 / (temp + 273.15)) - 1) + (1 - eps) * dr) + ur
        usgs_eps = np.array([0.985, 0.71, 0.959, 0.71, 0.961, 0.0])          # cell 5: USGS has neither emissivity nor temperature (the gap)
        with np.errstate(divide="ignore", invalid="ignore"):
            usgs = K2 / np.log(K1 / (((toa - ur) / at - (1 - usgs_eps) * dr) / usgs_eps) + 1) - 273.15   # what USGS's emissivity makes of the same radiance
        self.assertGreater(usgs[1] - temp, 15)                              # 0.71 over forest: more than 15 K too hot
        DN = lambda x, sc, off=0.0: np.round((x - off) / sc)
        grid = lambda a: np.concatenate([a, a[:2]]).reshape(2, 4)           # 2 x 4 cells; the last two repeat cells 0 and 1
        st = np.array([K(x) if np.isfinite(x) else 0 for x in usgs])
        extra = {"ST_TRAD": grid(DN(toa, 0.001)), "ST_URAD": np.full((2, 4), DN(ur, 0.001)), "ST_DRAD": np.full((2, 4), DN(dr, 0.001)),
                 "ST_ATRAN": np.full((2, 4), DN(at, 0.0001)), "SR_B4": grid(DN(red, 0.0000275, -0.2)), "SR_B5": grid(DN(nir, 0.0000275, -0.2)),
                 "ST_EMIS": grid(DN(usgs_eps, 0.0001))}
        sc = scene(self.dir.name, "emis", grid(st), np.full((2, 4), CLEAR), extra=extra)
        cc, rr = np.meshgrid(np.arange(4), np.arange(2))
        X, Y = 500000.0 + (cc.ravel() + 0.5) * 60, 2050000.0 - (rr.ravel() + 0.5) * 60
        idx, t, how, _ = heat.scene_values(sc, {32620: (X, Y)}, lambda: "", None, False)
        order = np.argsort(idx)
        t, how = t[order][:6], how[order][:6]
        self.assertEqual(list(how), [heat.USGS, heat.EMIS, heat.EMIS, heat.USGS, heat.USGS, heat.GAP])
        np.testing.assert_allclose(t[[0, 1, 2, 5]], temp, atol=0.1)          # the forest reads 28 C whether USGS, the floor or the gap fill gave it
        self.assertAlmostEqual(t[3], usgs[3], delta=0.01)                    # bare ground keeps USGS's value: a low emissivity can be real there
        self.assertAlmostEqual(t[4], usgs[4], delta=0.01)                    # at the floor or above it, USGS's value stays
        self.assertGreater(t[4] - temp, 1)                                  # about 1.5 K too hot at 0.961: left as USGS gives it
        # the composite counts the views the floor computed, apart from the gap fill's
        lst, n, nfill, _, _, _, _, _, nemis = heat.composite([sc] * 3, {32620: (X, Y)}, 8, offline=False, tok=lambda: "", parallel=2, check_fill=False)
        self.assertEqual((list(nemis[:6]), list(nfill[:6])), ([0, 3, 3, 0, 0, 0], [0, 0, 0, 0, 0, 3]))
        np.testing.assert_allclose(lst[[1, 2, 5]], temp, atol=0.1)
        soil = min(heat.EMIS_NDVI[1])                                       # USGS's own emissivity of bare land in Puerto Rico (0.9644)
        self.assertTrue(soil - 0.01 < heat.EMIS_FLOOR <= soil)              # the floor is the emissivity of bare soil: green land is not below it
        self.assertGreaterEqual(np.interp(heat.EMIS_GREEN_NDVI, *heat.EMIS_NDVI), 0.975)   # from that NDVI up the build's emissivity is vegetation's

    def test_median_by_cell_odd_even_and_empty(self):
        idx = np.array([2, 0, 2, 0, 2, 0, 0], np.int32)
        t = np.array([5, 4, 1, 1, 3, 3, 2], np.float32)
        med, n = heat.median_by_cell(idx, t, 4)
        self.assertEqual(list(n), [4, 0, 3, 0])
        self.assertAlmostEqual(med[0], 2.5)                              # 1 2 3 4
        self.assertAlmostEqual(med[2], 3.0)                              # 1 3 5
        self.assertTrue(np.isnan(med[1]) and np.isnan(med[3]))

    def test_water_cells_go_to_runs_and_back(self):
        for cells in ([], [0], [9], [0, 1, 2], [2, 3, 7, 8, 9], [0, 2, 4, 6, 8], list(range(10))):
            mask = np.zeros(10, bool); mask[cells] = True
            runs = heat.runs_of(mask)
            self.assertEqual(len(runs) % 2, 0)
            np.testing.assert_array_equal(heat.cells_of(runs, 10), mask)
        self.assertEqual(heat.runs_of(np.array([0, 0, 1, 1, 0, 0, 0, 1, 1, 1], bool)), [2, 2, 3, 3])   # skip 2, water 2, skip 3, water 3
        with self.assertRaises(ValueError):
            heat.cells_of([2, 2, 3, 4], 10)           # runs longer than the grid
        with self.assertRaises(ValueError):
            heat.cells_of([2, 2, 3], 10)              # a run without its length

    def test_the_water_file_is_read_only_for_its_own_grid(self):
        shape, gtr = (2, 5), (60.0, 0.0, 100020.0, 0.0, -60.0, 2050020.0)
        mask = np.array([0, 1, 1, 0, 0, 0, 0, 1], bool)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "heat_water.json"
            with self.assertRaises(SystemExit):
                heat.water_cells(8, shape, gtr, p)    # no file: the build stops, it does not go on without the water
            p.write_text(json.dumps({"grid": heat.grid_id(8, shape, gtr), "cells": 3, "runs": heat.runs_of(mask)}), encoding="utf-8")
            np.testing.assert_array_equal(heat.water_cells(8, shape, gtr, p), mask)
            with self.assertRaises(SystemExit):
                heat.water_cells(9, shape, gtr, p)    # another number of cells
            with self.assertRaises(SystemExit):
                heat.water_cells(8, shape, (60.0, 0.0, 100080.0, 0.0, -60.0, 2050020.0), p)   # another corner
            p.write_text(json.dumps({"grid": heat.grid_id(8, shape, gtr), "cells": 4, "runs": heat.runs_of(mask)}), encoding="utf-8")
            with self.assertRaises(SystemExit):
                heat.water_cells(8, shape, gtr, p)    # the runs are not the cells it declares

    def test_summers(self):
        self.assertEqual(heat.summers(date(2026, 11, 4)), [2024, 2025, 2026])
        self.assertEqual(heat.summers(date(2026, 9, 30)), [2023, 2024, 2025])


@unittest.skipUnless((DATA / "heat_series.json").exists(), "heat_series.json not built")
class PublishedFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = json.loads((DATA / "heat_series.json").read_text(encoding="utf-8"))
        cls.b = json.loads((DATA / "heat_barrio.json").read_text(encoding="utf-8"))
        cw = json.loads((DATA / "geo" / "crosswalk.json").read_text(encoding="utf-8"))
        F = {f: i for i, f in enumerate(cw["fields"])}
        cls.bids = [r[F["id"]] for r in cw["units"]["barrio"]]
        cls.pop = {r[F["id"]]: r[F["pop"]] for lv in ("barrio", "municipio") for r in cw["units"][lv]}
        cls.sv = {v["key"]: v for v in cls.s["vars"]}
        cls.bv = {v["key"]: v for v in cls.b["vars"]}
        cls.Y = cls.s["as_of"]

    def col(self, key, level="m"):
        return (self.sv if level == "m" else self.bv)[key]["years"][self.Y]

    def test_the_water_file_holds_the_water_cells_of_the_composite(self):
        w = json.loads((DATA / "heat_water.json").read_text(encoding="utf-8"))
        g = self.s["notes"]["grid"]
        self.assertEqual((w["grid"]["cells"], w["grid"]["cell_m"], w["grid"]["epsg"]), (g["cells"], g["cell_m"], g["epsg"]))
        self.assertEqual(w["cells"], g["water_cells"])
        self.assertEqual(w["cells"], self.s["notes"]["water"]["cells"])
        self.assertEqual(w["rule"], self.s["notes"]["water"]["rule"])
        mask = heat.cells_of(w["runs"], w["grid"]["cells"])
        self.assertEqual(int(mask.sum()), w["cells"])
        self.assertTrue(all(n > 0 for n in w["runs"][1:]))               # no empty run, no two runs that touch
        self.assertEqual(w["summers"], [self.s["notes"]["window"]["summers"][0], self.s["notes"]["window"]["summers"][-1]])

    def test_shape(self):
        self.assertEqual(self.b["geo"]["ids"], self.bids)
        self.assertEqual(self.s["geo"]["ids"][-1], "72")
        self.assertEqual(len(self.s["geo"]["ids"]), 79)
        self.assertEqual(set(self.sv), {"heat_lst_med", "heat_lst_p90", "heat_hot_land_pct", "heat_res_hot", "heat_res_hot_pct"})
        self.assertEqual(set(self.bv), set(self.sv))
        for v in self.b["vars"]:
            self.assertEqual(len(v["years"][self.Y]), 901, v["key"])
        for v in self.s["vars"]:
            self.assertEqual(v["barrioFile"], "heat_barrio.json")
            self.assertEqual(len(v["years"][self.Y]), 79)

    def test_ranges(self):
        for lvl in ("m", "b"):
            med, p90 = self.col("heat_lst_med", lvl), self.col("heat_lst_p90", lvl)
            for a, b in zip(med, p90):
                if a is None:
                    self.assertIsNone(b)
                    continue
                self.assertTrue(15 <= a <= 60 and 15 <= b <= 65, (a, b))
                self.assertLessEqual(a, b)
            for k in ("heat_hot_land_pct", "heat_res_hot_pct"):
                for x in self.col(k, lvl):
                    self.assertTrue(x is None or 0 <= x <= 100, (k, x))

    def test_residents_add_up_and_never_exceed_the_area(self):
        bres = self.col("heat_res_hot", "b")
        for bid, x in zip(self.bids, bres):
            self.assertTrue(x is None or x <= self.pop[bid], bid)
        mids = self.s["geo"]["ids"][:-1]
        for f, x in zip(mids, self.col("heat_res_hot")):
            parts = [y for bid, y in zip(self.bids, bres) if bid[:5] == f and y is not None]
            if x is not None:
                self.assertEqual(x, sum(parts), f)
        self.assertEqual(self.col("heat_res_hot")[-1], sum(x for x in bres if x is not None))

    def test_puerto_rico_hot_land_is_a_tenth_and_the_physics_hold(self):
        self.assertAlmostEqual(self.col("heat_hot_land_pct")[-1], 10.0, delta=0.5)
        ids = self.s["geo"]["ids"]
        med = dict(zip(ids, self.col("heat_lst_med")))
        self.assertGreater(med["72127"], med["72"])            # San Juan
        self.assertLess(med["72073"], med["72"])               # Jayuya
        self.assertLess(med["72001"], med["72"])               # Adjuntas
        n = self.s["notes"]
        self.assertGreaterEqual(n["grid"]["cells_with_value_pct"], heat.CHECK_COVER * 100)
        self.assertGreaterEqual(n["window"]["scenes_with_clear_cells"], heat.FLOOR_SCENES)

    def test_no_cell_of_the_image_holds_a_cloud_for_ground(self):
        # 2026-12-11: 244 cells around Pico del Este were published at -50 to -17 C, the median of four views of which two or more were cloud
        f = self.s["notes"]["composite"]["cloud_floor"]
        self.assertEqual(f["min_c"], heat.MIN_GROUND_C)
        self.assertGreater(f["views_left_out"], 0)
        self.assertLess(f["views_left_out_pct"], 3)                       # a few scenes' cirrus, not a share of the data
        self.assertLess(f["land_cells_without_value"], 0.001 * self.s["notes"]["grid"]["cells"])
        m = json.loads((DATA / "heat_surface.json").read_text(encoding="utf-8"))
        self.assertEqual(m["stored"]["beyond_pct"][0], 0.0)               # nothing colder than the image can hold
        for level in ("m", "b"):
            self.assertGreater(min(v for v in self.col("heat_lst_med", level) if v is not None), 15)

    def test_the_views_usgs_computed_with_an_impossible_emissivity_are_replaced(self):
        # 2026-12-12: blocks of forest in El Yunque were published at 36 to 53 C; USGS's emissivity there is 0.62 to 0.90, and vegetation's is about 0.98
        f = self.s["notes"]["emissivity_floor"]
        self.assertEqual((f["min_emissivity"], f["min_ndvi"]), (heat.EMIS_FLOOR, heat.EMIS_GREEN_NDVI))
        self.assertGreater(f["views_computed"], 0)
        self.assertLessEqual(f["cells_mostly_computed"], f["cells_with_a_computed_view"])
        self.assertLess(f["cells_mostly_computed"], 0.05 * self.s["notes"]["grid"]["cells"])        # blocks of land, not the island: USGS's value stays on most of it
        self.assertLess(f["views_computed"], 0.05 * self.s["notes"]["composite"]["clear_observations"])


class EmissivityEvidence(unittest.TestCase):
    """The two tables of `python heat.py --emissivity-check`, on made-up views and cells whose answer is known."""

    def test_the_excess_by_emissivity_counts_green_views_only_and_finds_the_slope(self):
        rng = np.random.default_rng(1)
        n = 4000
        e = rng.uniform(0.90, 0.99, n)
        ndvi = np.full(n, 0.8)
        mine = rng.uniform(26, 34, n)
        usgs = mine + 65.0 * (np.interp(ndvi, *heat.EMIS_NDVI) - e)          # 0.65 K too hot for each 0.01 of emissivity under the build's own
        e, ndvi, mine, usgs = (np.append(a, x) for a, x in ((e, [0.80, 0.0, 0.92]), (ndvi, [0.2, 0.8, 0.8]), (mine, [30.0, 30.0, np.nan]), (usgs, [55.0, 55.0, 40.0])))
        rows, slope = heat.excess_by_emissivity(e, ndvi, usgs, mine)        # the three added views: bare ground, no emissivity, no calculation
        self.assertAlmostEqual(slope, 0.65, delta=0.01)
        self.assertEqual(sum(r["views"] for r in rows), n)                  # none of the three is counted
        by = {r["from"]: r for r in rows}
        self.assertNotIn(0.0, by)                                           # the bare view at 0.80 opens no band
        self.assertAlmostEqual(by[0.90]["median_k"], 65 * (0.9849 - 0.915), delta=0.2)
        self.assertGreater(by[0.95]["p10_k"], 1.5)                          # just under the floor every green view is more than 1.5 K too hot
        self.assertLess(abs(by[0.98]["median_k"]), 0.3)                     # and where USGS's emissivity is vegetation's the two agree
        self.assertEqual([r["median_k"] for r in rows], sorted((r["median_k"] for r in rows), reverse=True))

    def test_cells_are_compared_with_green_neighbors_of_normal_emissivity(self):
        cc, rr = np.meshgrid(np.arange(40), np.arange(40))
        X, Y = 500000.0 + cc.ravel() * 60.0, 2050000.0 - rr.ravel() * 60.0
        block = ((cc >= 10) & (cc < 15) & (rr >= 10) & (rr < 15)).ravel()   # 25 green cells USGS gives an emissivity of 0.94
        bare = ((cc >= 30) & (cc < 33) & (rr >= 30) & (rr < 33)).ravel()    # 9 cells of bare ground with the same emissivity, truly hotter
        e = np.where(block | bare, 0.94, 0.985)
        ndvi = np.where(bare, 0.2, 0.8)
        v = np.where(block, 32.5, np.where(bare, 45.0, 30.0))
        night = np.where(bare, 26.0, 24.0)
        rows = heat.against_neighbors(X, Y, v, e, ndvi, night)
        by = {r["from"]: r for r in rows}
        self.assertEqual(set(by), {0.93, 0.98})                             # the block's band, and the normal cells' own
        self.assertEqual((by[0.93]["cells"], by[0.93]["median_k"], by[0.93]["other_median_k"]), (25, 2.5, 0.0))   # hotter by day only: the emissivity
        self.assertEqual((by[0.98]["median_k"], by[0.98]["other_median_k"]), (0.0, 0.0))
        self.assertEqual(by[0.98]["cells"], 1600 - 25 - 9)                  # the bare cells are in no band and are nobody's neighbor
        alone = heat.against_neighbors(X, Y, v, np.where(e > 0.95, 0.965, e), ndvi)   # no cell of normal emissivity: nothing to compare with
        self.assertEqual(alone, [])


if __name__ == "__main__":
    unittest.main()
