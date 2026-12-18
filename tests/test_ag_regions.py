"""Crops by agricultural region (ag_regions.py): the published file, and the reader against the cached volume."""
import json
import unittest
from pathlib import Path

import ag_regions as R
import agriculture as ag

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "site" / "data" / "ag_regions.json"
CACHED = (ag.CACHE / "CenV1PR.txt").exists()


class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(FILE.read_text(encoding="utf-8"))

    def test_the_island_and_eight_regions_hold_the_78_municipios_once(self):
        d = self.d
        self.assertEqual(d["ids"], ["PR", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"])
        self.assertEqual([r["id"] for r in d["regions"]], d["ids"][1:])
        members = [m for r in d["regions"] for m in r["municipios"]]
        self.assertEqual(len(members), 78)
        self.assertEqual(len(set(members)), 78, "a municipio is in one region only")
        self.assertTrue(all(m.startswith("72") and len(m) == 5 for m in members))

    def test_no_value_is_given_for_a_municipio(self):
        """The census publishes crops for regions; the file must hold nine values a year, never 78 or 79."""
        for c in self.d["crops"]:
            for m in self.d["measures"]:
                for y, vals in self.d["values"][c["key"]][m].items():
                    self.assertEqual(len(vals), 9, (c["key"], m, y))

    def test_a_withheld_figure_is_null_and_flagged_never_zero(self):
        d, n = self.d, 0
        for key, ms in d["flags"].items():
            for m, ys in ms.items():
                for y, marks in ys.items():
                    for rid, f in marks.items():
                        v = d["values"][key][m][y][d["ids"].index(rid)]
                        if f in ("D", "NA"):
                            self.assertIsNone(v, (key, m, y, rid))
                            n += 1
                        else:
                            self.assertEqual((f, v), ("Z", 0))
        self.assertEqual(n, sum(1 for c in d["values"].values() for m in c.values() for vals in m.values() for v in vals if v is None), "every null has its reason")
        self.assertEqual(d["notes"]["withheld_cells"], sum(1 for ms in d["flags"].values() for ys in ms.values() for marks in ys.values() for f in marks.values() if f == "D"))

    def test_figures_of_the_tables(self):
        v = self.d["values"]
        self.assertEqual(v["coffee"]["farms"]["2022"][:2], [2983, 1240])       # Table 44: Puerto Rico, Region 1 - Utuado
        self.assertEqual(v["coffee"]["cuerdas"]["2022"][0], 18961)
        self.assertEqual(v["coffee"]["quantity"]["2018"][0], 21490)
        self.assertEqual(v["plantains"]["cuerdas"]["2022"][0], 15874)          # Table 46
        self.assertEqual(v["grapefruit"]["quantity"]["2022"][3], None)         # Table 64, Region 3: (D)
        self.assertEqual(list(v["rambutan"]["farms"]), ["2022"])               # Table 77 has 2022 only
        self.assertEqual({c["key"]: c["quantity_unit"] for c in self.d["crops"]}["pineapples"], "tons")

    def test_the_regions_add_up_to_the_island_where_none_is_withheld(self):
        for c in self.d["crops"]:
            for m in self.d["measures"]:
                for y, vals in self.d["values"][c["key"]][m].items():
                    if all(x is not None for x in vals):
                        self.assertLessEqual(abs(sum(vals[1:]) - vals[0]), 4, (c["key"], m, y))


@unittest.skipUnless(CACHED, "cache/agriculture/CenV1PR.txt is not here")
class Reader(unittest.TestCase):
    def test_the_published_file_is_what_the_volume_gives(self):
        fresh = json.loads(json.dumps(R.compute(offline=True), ensure_ascii=False))
        old = json.loads(FILE.read_text(encoding="utf-8"))
        old.pop("built")
        self.assertEqual(fresh, old)

    def test_cells(self):
        self.assertEqual(R.cell("-"), (0, None))
        self.assertEqual(R.cell("(D)"), (None, "D"))
        self.assertEqual(R.cell("(NA)"), (None, "NA"))
        self.assertEqual(R.cell("(Z)"), (0, "Z"))
        self.assertEqual(R.cell("1,240"), (1240, None))
        with self.assertRaises(SystemExit):
            R.cell("n/a")


if __name__ == "__main__":
    unittest.main()
