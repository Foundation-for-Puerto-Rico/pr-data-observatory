"""The storm surge picture of the Simulations page (surge_surface.py; docs/simulations.md): the arithmetic on made-up maps, and the published files."""
import json
import struct
import unittest
import zlib
from pathlib import Path

import numpy as np

import surge_surface as S

DATA = Path(__file__).resolve().parents[1] / "site" / "data"


def read_png(path):
    """(index array, palette) of an indexed PNG with filter 0 on every row, as surface_image.png_indexed writes it."""
    b, i, parts = path.read_bytes(), 8, {}
    while i < len(b):
        n, t = struct.unpack(">I4s", b[i:i + 8])
        parts[t] = parts.get(t, b"") + b[i + 8:i + 8 + n]
        i += 12 + n
    w, h = struct.unpack(">II", parts[b"IHDR"][:8])
    rows = np.frombuffer(zlib.decompress(parts[b"IDAT"]), np.uint8).reshape(h, w + 1)
    assert not rows[:, 0].any()
    return rows[:, 1:], np.frombuffer(parts[b"PLTE"], np.uint8).reshape(-1, 3)


class Arithmetic(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(S.classes([0, 1, 3, 4, 6, 7, 9, 10, 16]).tolist(), [0, 1, 1, 2, 2, 3, 3, 4, 4])

    def test_a_block_is_wet_from_half_its_cells_and_takes_their_median(self):
        a = np.array([[5, 7, 0, 9], [0, 0, 0, 0]], np.uint8)
        self.assertEqual(S.blocks(a, 2).tolist(), [[7, 0]])

    def test_pack(self):
        g = [np.array([[0, k]], np.uint8) for k in (0, 1, 2, 3, 4)]
        idx, pal = S.pack(g)
        self.assertEqual(idx.tolist(), [[0, 1]])
        self.assertEqual(pal, [(8, 2 + 24, 4)])

    def test_cell_area(self):
        self.assertAlmostEqual(float(S.row_km2(0.5, 1, 1, 1)[0]), 12364, delta=5)   # one degree square at the equator


class Published(unittest.TestCase):
    def test_the_picture_draws_the_measured_area(self):
        m = json.loads((DATA / "surge_surface.json").read_text(encoding="utf-8"))
        idx, pal = read_png(DATA / "surge_surface.png")
        self.assertEqual([idx.shape[1], idx.shape[0]], m["size"])
        w, s, e, n = m["bounds"]
        area = S.row_km2(n, (n - s) / idx.shape[0], (e - w) / idx.shape[1], idx.shape[0])
        col = pal.astype(int)
        by_cat = {1: col[:, 0] & 7, 2: col[:, 0] >> 3, 3: col[:, 1] & 7, 4: col[:, 1] >> 3, 5: col[:, 2] & 7}
        last = 0
        for c, cl in by_cat.items():
            k = m["km2"][str(c)]
            drawn = float((np.count_nonzero(cl[idx] > 0, axis=1) * area).sum())
            self.assertAlmostEqual(drawn, k["drawn_km2"], delta=0.2)
            self.assertLess(abs(k["drawn_km2"] / k["total"] - 1), 0.06)
            self.assertAlmostEqual(sum(k["by_class"]), k["total"], delta=0.3)
            self.assertGreater(k["total"], last)
            last = k["total"]

    def test_the_municipios_are_those_with_residents_in_a_surge_area(self):
        m = json.loads((DATA / "surge_surface.json").read_text(encoding="utf-8"))
        x = json.loads((DATA / "exposure_municipio.json").read_text(encoding="utf-8"))
        want = {g for i, g in enumerate(x["geo"]["ids"]) if any(x["vars"][f"surge_cat{c}"]["pop"][i] for c in S.CATS)}
        self.assertEqual({r["geoid"] for r in m["municipios"]}, want)


if __name__ == "__main__":
    unittest.main()
