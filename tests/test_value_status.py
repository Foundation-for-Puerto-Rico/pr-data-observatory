"""What a blank means in a file: the data contract's value_status (docs/data-standards.md, rule 8; decision 135, step 6b)."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import contract  # noqa: E402

DS = json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))
VS = json.loads((ROOT / "dictionary_src" / "value_status.json").read_text(encoding="utf-8"))


class ValueStatus(unittest.TestCase):
    def test_the_published_contract_is_clean(self):
        self.assertEqual(contract.validate_value_status(DS, VS), [])

    def test_an_unknown_status_fails(self):
        ds = copy.deepcopy(DS)
        rec = next(r for r in ds["datasets"] if r["file"] == "place_access.json")
        rec["value_status"]["ts_m"]["blank"] = "far"
        P = contract.validate_value_status(ds, VS)
        self.assertEqual([p[0] for p in P], ["error"])
        self.assertIn("'far'", P[0][3])

    def test_the_two_distance_files_say_what_a_blank_means(self):
        by = {r["file"]: r for r in DS["datasets"]}
        self.assertEqual({k: v["limit_m"] for k, v in by["place_access.json"]["value_status"].items()}, {"ts_m": 1000, "tw_m": 1000})
        self.assertEqual(sorted(v["limit_m"] for v in by["population_blocks.json"]["value_status"].values()), [1000, 9999])

    def test_the_builders_write_blanks(self):
        import numpy as np
        import access
        self.assertEqual(access.published_m(np.array([5, access.CAP_M, 400])), [5, None, 400])


if __name__ == "__main__":
    unittest.main()
