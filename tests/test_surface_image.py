"""Tests for surface_image.py: the image of a surface (heat.py, ecostress.py) stores each cell's step, and the heat images store a wider range than the scale
that is drawn, so the hottest ground keeps its own value (docs/heat.md, "The surface on the map").

    python -m unittest tests.test_surface_image
"""
import json
import struct
import sys
import unittest
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import surface_image as si  # noqa: E402

DATA = ROOT / "site" / "data"


def read_png(raw):
    """(indices as a 2D array, palette as a list of (r, g, b)) of an 8-bit indexed PNG written with filter 0 on every row."""
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    i, chunks = 8, {}
    while i < len(raw):
        n, t = struct.unpack(">I", raw[i:i + 4])[0], raw[i + 4:i + 8]
        chunks.setdefault(t, b"")
        chunks[t] += raw[i + 8:i + 8 + n]
        i += 12 + n
    w, h, depth, color = struct.unpack(">IIBB", chunks[b"IHDR"][:10])
    assert (depth, color) == (8, 3)
    rows = np.frombuffer(zlib.decompress(chunks[b"IDAT"]), np.uint8).reshape(h, w + 1)
    assert not rows[:, 0].any()
    p = chunks[b"PLTE"]
    return rows[:, 1:], [tuple(p[k:k + 3]) for k in range(0, len(p), 3)]


def grid(n=6, x0=800000.0, y0=2030000.0, res=60.0):
    """The centers of an n x n grid of 60 m cells in UTM zone 20 (east Puerto Rico)."""
    cc, rr = np.meshgrid(np.arange(n), np.arange(n))
    return x0 + (cc.ravel() + 0.5) * res, y0 - (rr.ravel() + 0.5) * res


class StoredRange(unittest.TestCase):
    def test_the_stored_stops_hold_the_scales_own_in_the_middle(self):
        st = si.stored_stops()
        self.assertEqual(len(st), 9)
        self.assertEqual(st[2:7], si.STOPS)
        self.assertEqual((st[0], st[-1]), si.ENDS)
        self.assertEqual(si.stored_stops(1), si.STOPS)                 # no reach: the scale itself
        with self.assertRaises(ValueError):
            si.stored_stops(2, si.STOPS[:4])                           # three intervals cannot be extended by one and a half on each side

    def test_every_stored_step_has_its_own_color_and_the_drawn_ones_keep_the_scales(self):
        steps = (si.STEPS - 1) * si.REACH + 1
        pal = si.ramp(steps, si.stored_stops())
        self.assertEqual(steps, 127)
        self.assertEqual(len(set(pal)), steps)                         # the pages read a pixel's step from its color
        cs = [si._rgb(s) for s in si.STOPS]

        def scale_color(t):                                            # the drawn scale at t in 0..1, unrounded
            x = t * (len(cs) - 1); i = min(int(x), len(cs) - 2); f = x - i
            return [cs[i][j] + (cs[i + 1][j] - cs[i][j]) * f for j in range(3)]
        inside = 0
        for k in range(steps):
            t = (k / (steps - 1) * 2 * si.REACH - (si.REACH - 1)) / 2  # the step's place on the drawn scale: 0 at its low end, 1 at its high end
            if 0 <= t <= 1:
                inside += 1
                self.assertTrue(all(abs(a - b) <= 0.5 + 1e-9 for a, b in zip(pal[k], scale_color(t))), k)
        self.assertEqual(inside, si.STEPS - 1)                         # 63 of the 127 steps lie on the drawn scale

    def test_ground_hotter_than_the_scale_keeps_its_own_step(self):
        X, Y = grid()
        v = np.full(36, 33.0)
        v[0], v[1], v[2], v[3] = 46.0, 50.0, 54.0, 70.0                # hotter than the scale's end (33 + 12 = 45); the last beyond the stored range too
        v[4], v[5] = 15.0, np.nan
        png1, m1 = si.mercator_png(v, X, Y, 32620, 60.0, 33.0, 12.0)
        png2, m2 = si.mercator_png(v, X, Y, 32620, 60.0, 33.0, 12.0, reach=2)
        i1, p1 = read_png(png1); i2, p2 = read_png(png2)
        self.assertNotIn("stored", m1)
        self.assertEqual((len(p1), len(p2)), (65, 128))                # index 0 is transparent
        self.assertEqual(m1["scale"], m2["scale"])                     # the scale that is drawn does not change
        self.assertEqual({k: m2["stored"][k] for k in ("low", "high", "steps")}, {"low": 9.0, "high": 57.0, "steps": 127})
        self.assertEqual(m2["stored"]["stops"], si.stored_stops())
        self.assertEqual(m1["size"], m2["size"]); self.assertEqual(m1["bounds"], m2["bounds"])
        np.testing.assert_array_equal(i1 == 0, i2 == 0)                # the same pixels are empty
        self.assertEqual(sorted(set(i1[i1 > 0].tolist()))[-1], 64)     # before: everything above 45 °C is the top step
        self.assertEqual(int((i1 == 64).sum()), int((i2 > 95).sum()))
        val = lambda k: 9.0 + (k - 1) / 126 * 48.0
        got = sorted({round(val(k), 1) for k in set(i2[i2 > 0].tolist())})
        want = [15.0, 33.0, 46.0, 50.0, 54.0, 57.0]                    # each value within half a step (0.19 °C); 70 °C at the end of the stored range
        self.assertEqual(len(got), len(want))
        self.assertTrue(all(abs(a - b) <= 0.2 for a, b in zip(got, want)), got)
        self.assertGreater(m2["stored"]["beyond_pct"][1], 0)
        self.assertEqual(m2["stored"]["beyond_pct"][0], 0)


class PublishedImages(unittest.TestCase):
    def test_the_morning_image_stores_twice_the_reach_of_its_scale(self):
        m = json.loads((DATA / "heat_surface.json").read_text(encoding="utf-8"))
        idx, pal = read_png((DATA / m["image"]).read_bytes())
        sc, st = m["scale"], m["stored"]
        self.assertEqual(st["steps"], (sc["steps"] - 1) * si.REACH + 1)
        self.assertAlmostEqual(st["high"] - sc["centre"], si.REACH * (sc["high"] - sc["centre"]), places=6)
        self.assertAlmostEqual(sc["centre"] - st["low"], si.REACH * (sc["centre"] - sc["low"]), places=6)
        self.assertEqual(len(pal), st["steps"] + 1)
        self.assertEqual(pal[1:], si.ramp(st["steps"], st["stops"]))
        self.assertEqual(list(idx.shape), m["size"][::-1])
        self.assertEqual(int((idx > 0).sum()), m["cells_drawn"])
        drawn = idx[idx > 0].astype(np.float64)
        val = st["low"] + (drawn - 1) / (st["steps"] - 1) * (st["high"] - st["low"])
        above = float((val > sc["high"]).mean()) * 100
        self.assertTrue(0.5 < above < 3, above)                        # the ground the old image held at its top step: about 1% of the land
        self.assertLess(float((drawn == st["steps"]).mean()) * 100, 0.01)   # almost nothing is left at the end of the stored range
        self.assertLess(st["beyond_pct"][1], 0.01)


if __name__ == "__main__":
    unittest.main()
