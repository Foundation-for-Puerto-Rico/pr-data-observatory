"""Tests for scorecard.py (roadmap DX-4, wanted row college-scorecard; docs/colleges.md): the published scorecard_pr.json is in range, the Colleges
and universities layer carries its figures, and the build reads made-up rows the way the Department writes them."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import colleges as C  # noqa: E402
import scorecard as S  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "site" / "data"
FIELDS = {"name", "ug", "comp", "ret", "pell", "np", "cost", "earn", "debt"}


class Published(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((DATA / "scorecard_pr.json").read_text(encoding="utf-8"))

    def test_fields_and_ranges(self):
        inst = self.d["institutions"]
        self.assertGreater(len(inst), S.FLOOR)
        self.assertEqual(self.d["notes"]["institutions"], len(inst))
        for k, r in inst.items():
            self.assertTrue(k.isdigit(), k)
            self.assertLessEqual(set(r), FIELDS, k)
            self.assertTrue(r["name"])
            for f in ("comp", "ret", "pell"):
                if f in r:
                    self.assertTrue(0 <= r[f] <= 100, (k, f))
            for f in ("np", "cost", "earn", "debt"):
                if f in r:
                    self.assertTrue(0 <= r[f] < 200000, (k, f))
        for f in ("comp", "earn"):
            self.assertEqual(self.d["notes"][f"with_{f}"], sum(1 for r in inst.values() if f in r))

    def test_the_colleges_layer_carries_the_figures(self):
        layer = json.loads((DATA / "colleges.geojson").read_text(encoding="utf-8"))
        self.assertEqual(layer["notes"]["scorecard"], self.d["vintage"])
        inst, n = self.d["institutions"], 0
        for f in layer["features"]:
            p = f["properties"]
            row = inst.get(p["id"], {})
            for k in C.SC_KEYS:
                self.assertEqual(p.get(k), row.get(k), (p["id"], k))
            n += any(k in p for k in C.SC_KEYS)
        self.assertGreater(n, 90)


class Build(unittest.TestCase):
    def row(self, **kw):
        r = {k: "NA" for k in S.KEEP}
        r.update({"UNITID": "1", "INSTNM": "Test  College", "STABBR": "PR", "CURROPER": "1", **kw})
        return r

    def test_columns_suppression_and_closed(self):
        rows = [self.row(UNITID=str(i)) for i in range(2, S.FLOOR + 2)]
        rows.append(self.row(C150_4="0.5", RET_FTL4="0.75", PCTPELL="0.8312", NPT4_PRIV="9179.4", COSTT4_P="12000", MD_EARN_WNE_P10="PrivacySuppressed", GRAD_DEBT_MDN="PS", UGDS="93"))
        rows.append(self.row(UNITID="999", CURROPER="0", C150_4="0.9"))
        d = S.assemble({"release": "2026-11-02", "file": "x.zip", "read": "2026-12-19", "rows": rows})
        self.assertEqual(d["institutions"]["1"], {"name": "Test College", "ug": 93, "comp": 50.0, "ret": 75.0, "pell": 83.1, "np": 9179, "cost": 12000})
        self.assertNotIn("999", d["institutions"])
        self.assertEqual(d["notes"]["not_operating"], 1)
        self.assertEqual(d["notes"]["with_earn"], 0)

    def test_too_few_rows_stops(self):
        with self.assertRaises(SystemExit):
            S.assemble({"release": "x", "file": "x", "read": "x", "rows": [self.row()]})


if __name__ == "__main__":
    unittest.main()
