"""The release history of the Tourism supply page (tourism_change.py; HANDOFF decision 131, step 7): the published file keeps its rules, the rules
catch what they are for, and a release is added or replaced in order."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tourism_change as TC  # noqa: E402


class Published(unittest.TestCase):
    def setUp(self):
        self.doc = json.loads(TC.OUT.read_text(encoding="utf-8"))
        self.supply = json.loads(TC.SUPPLY.read_text(encoding="utf-8"))

    def test_sound(self):
        self.assertEqual(TC.problems(self.doc, self.supply), [])

    def test_rules_catch(self):
        d = copy.deepcopy(self.doc); d["releases"][0]["name"] = "x"
        self.assertTrue(TC.problems(d))
        d = copy.deepcopy(self.doc); d["releases"][0]["counts"][0][0] = -1
        self.assertTrue(TC.problems(d))
        d = copy.deepcopy(self.doc); d["releases"].reverse()
        self.assertTrue(TC.problems(d))
        d = copy.deepcopy(self.doc); d["releases"][-1]["counts"][0][0] += 1
        self.assertTrue(any("does not match" in b for b in TC.problems(d, self.supply)))
        d = copy.deepcopy(self.doc); d["releases"][0]["listings"] = 1
        self.assertTrue(TC.problems(d))

    def test_put_and_widen(self):
        d = copy.deepcopy(self.doc)
        last = copy.deepcopy(d["releases"][-1]); last["release"] = "2099-01-01.0"
        TC.put(d, last)
        self.assertEqual(d["releases"][-1]["release"], "2099-01-01.0")
        TC.put(d, copy.deepcopy(last))
        self.assertEqual([r["release"] for r in d["releases"]].count("2099-01-01.0"), 1)
        self.assertEqual(d["years"][-1], 2099)
        n = len(d["types"])
        TC.widen(d, [{"category": "ATTRACTIONS", "type": "Zz New", "confidence": 0.9, "municipality": "Ponce"}])
        self.assertEqual(len(d["types"]), n + 1)
        self.assertTrue(all(len(row) == n + 1 and row[-1] == 0 for r in d["releases"] for row in r["counts"]))

    def test_counts_of(self):
        ids, names, types = ["1", "2"], ["Ceiba", "Yabucoa"], [["ATTRACTIONS", "Beaches"], ["GASTRONOMY", "Bars"]]
        P = [{"category": "ATTRACTIONS", "type": "Beaches", "confidence": 0.9, "municipality": "Ceiba"},
             {"category": "GASTRONOMY", "type": "Bars", "confidence": 0.4, "municipality": "Ceiba"},
             {"category": "GASTRONOMY", "type": "Bars", "confidence": 0.6, "municipality": "Yabucoa"},
             {"category": "ATTRACTIONS", "type": "Places of Worship", "confidence": 0.9, "municipality": "Yabucoa"}]
        self.assertEqual(TC.counts_of(P, ids, names, types), [[1, 0], [0, 1]])


if __name__ == "__main__":
    unittest.main()
