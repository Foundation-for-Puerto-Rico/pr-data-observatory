"""Tests for hmda_tracts.py (home loans by census tract as a map layer, decision 136, H8; docs/hmda-tracts.md): the published file keeps the floor of
decision 107, its rates and notes are what its counts say, it agrees with credit_series.json, the map draws its measures, and the rules on made-up rows.
The published file is checked WITHOUT the cache; the rebuild needs credit.py's HMDA cache and skips without it."""
import collections
import csv
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import credit  # noqa: E402
import hmda_tracts as M  # noqa: E402

DATA = ROOT / "site" / "data"


class PublishedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "hmda_tracts.geojson").read_text(encoding="utf-8"))
        cls.props = [f["properties"] for f in cls.doc["features"]]
        cls.notes = cls.doc["notes"]
        cls.tracts = json.loads((DATA / "tract_layers.geojson").read_text(encoding="utf-8"))

    def test_a_rebuild_from_the_cache_gives_the_published_file(self):
        if not (credit.CACHE / f"hmda{self.notes['last']}.csv").exists():
            self.skipTest("no HMDA cache (python credit.py --refresh)")
        self.assertEqual(M.build(check=True), 0)

    def test_every_tract_of_the_tract_layer_once_with_the_documented_fields(self):
        self.assertEqual([p["g"] for p in self.props], sorted(f["properties"]["g"] for f in self.tracts["features"]))
        self.assertEqual(len(self.props), self.notes["tracts"])
        for p in self.props:
            self.assertEqual(set(p), {"g", "m", "hh", "n", "np", "ln", "pu", "am", "dn"}, p["g"])

    def test_nothing_under_the_floor(self):
        """Decision 107 and the decision log's H8: nothing under 10. A count is either null or 10 or more, and a tract with no count has no rate or amount."""
        for p in self.props:
            for k in ("n", "np"):
                self.assertTrue(p[k] is None or p[k] >= M.MIN_LOANS, (p["g"], k))
            if p["n"] is None:
                self.assertEqual((p["ln"], p["am"], p["np"], p["pu"]), (None, None, None, None), p["g"])
            if p["np"] is None:
                self.assertIsNone(p["pu"], p["g"])
            else:
                self.assertTrue(p["np"] <= p["n"], p["g"])
            if p["dn"] is not None:
                self.assertTrue(0 <= p["dn"] <= 100, p["g"])
        self.assertEqual(self.notes["under_floor"], sum(1 for p in self.props if p["n"] is None))

    def test_rates_are_what_the_counts_say(self):
        y = self.notes["years_counted"]
        for p in self.props:
            if not p["hh"]:
                self.assertIsNone(p["ln"], p["g"])
                continue
            if p["n"] is not None:
                self.assertEqual(p["ln"], round(1000 * p["n"] / y / p["hh"], 1), p["g"])
            if p["np"] is not None:
                self.assertEqual(p["pu"], round(1000 * p["np"] / y / p["hh"], 1), p["g"])

    def test_the_notes_are_what_the_features_say(self):
        n = self.notes
        shown = sum(p["n"] or 0 for p in self.props)
        self.assertTrue(shown <= n["loans_in_tracts"] < shown + M.MIN_LOANS * n["under_floor"])
        self.assertTrue(sum(p["np"] or 0 for p in self.props) <= n["purchase_in_tracts"])
        self.assertEqual(n["loans_made"], n["loans_in_tracts"] + n["loans_no_tract"] + n["loans_tract_no_outline"])
        for k in M.MEASURES:
            self.assertEqual(n["with_value"][k], sum(1 for p in self.props if p[k] is not None), k)
        self.assertEqual(n["years"], f"{n['first']}-{n['last']}")
        self.assertEqual(n["last"] - n["first"] + 1, M.YEARS)
        self.assertEqual(self.doc["as_of"], str(n["last"]))

    def test_the_loans_are_those_of_credit_series(self):
        """The same rows as credit.py: the loans made of the three years, with or without a tract, are Puerto Rico's loans made in credit_series.json."""
        cr = json.loads((DATA / "credit_series.json").read_text(encoding="utf-8"))
        isl = cr["notes"]["hmda_island"]
        if not all(str(y) in isl for y in range(self.notes["first"], self.notes["last"] + 1)):
            self.skipTest("credit_series.json does not hold the same years")
        self.assertEqual(self.notes["loans_made"], sum(isl[str(y)]["loans_made"] for y in range(self.notes["first"], self.notes["last"] + 1)))

    def test_the_map_draws_the_four_measures(self):
        js = (ROOT / "site" / "js" / "core" / "facilities.js").read_text(encoding="utf-8")
        block = js[js.index("tractloans: { id: 'lyTractLoans', file: 'hmda_tracts.geojson'"):]
        block = block[:block.index("source:")]
        props = re.findall(r"prop: '(\w+)', d: (\d), breaks: \[([\d., ]+)\]", block)
        self.assertEqual([p[0] for p in props], list(M.MEASURES))
        for _, _, breaks in props:
            b = [float(x) for x in breaks.split(",")]
            self.assertEqual(b, sorted(b))
        for page in ("index.html", "3d.html"):
            html = (ROOT / "site" / page).read_text(encoding="utf-8")
            self.assertEqual(html.count('<input type="checkbox" id="lyTractLoans">'), 1, page)


def write_rows(path, rows):
    head = ["action_taken", "census_tract", "loan_amount", "loan_purpose"]
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(head)
        w.writerows(rows)


class MadeUp(unittest.TestCase):
    SQUARE = {"type": "Polygon", "coordinates": [[[-66.1, 18.2], [-66.0, 18.2], [-66.0, 18.3], [-66.1, 18.2]]]}

    def tracts(self, n=M.FLOOR):
        feats = [{"type": "Feature", "geometry": self.SQUARE, "properties": {"g": f"72001{i:06d}", "m": "Adjuntas", "hh": 1000 if i else 0}} for i in range(n)]
        return {"notes": {"window": "2020-2024"}, "features": feats}

    def counts(self, rows):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.csv"
            write_rows(p, rows)
            return M.tract_counts([p])

    def test_bought_loans_left_out_and_the_floor_kept(self):
        t = "72001000001"
        rows = [["1", t, "105000", "1"]] * 9 + [["6", t, "905000", "1"], ["3", t, "55000", "1"], ["1", "NA", "5000", "1"], ["1", "72001990000", "5000", "1"]]
        rows += [["1", "72001000002", "205000", "2"]] * 12 + [["1", "72001000002", "105000", "1"]] * 2
        c, nt = self.counts(rows)
        self.assertEqual(c[t]["loans"], 9)
        self.assertEqual(nt["made"], 1)
        lay = M.assemble(c, nt, [2022, 2023, 2024, 2025], self.tracts())
        p = next(f["properties"] for f in lay["features"] if f["properties"]["g"] == t)
        self.assertEqual((p["n"], p["np"], p["ln"], p["pu"], p["am"]), (None, None, None, None, None))   # 9 loans: under the floor
        self.assertEqual(p["dn"], 10.0)        # 1 denied of 10 decided
        q = next(f["properties"] for f in lay["features"] if f["properties"]["g"] == "72001000002")
        self.assertEqual((q["n"], q["np"], q["pu"]), (14, None, None))   # 2 home purchase loans: under the floor
        self.assertEqual(q["ln"], round(1000 * 14 / M.YEARS / 1000, 1))
        self.assertEqual(q["am"], 191000)      # (12 x 205,000 + 2 x 105,000) / 14, to $1,000
        n = lay["notes"]
        self.assertEqual((n["loans_made"], n["loans_in_tracts"], n["loans_no_tract"], n["loans_tract_no_outline"], n["under_floor"]), (25, 23, 1, 1, M.FLOOR - 1))

    def test_a_tract_with_no_households_has_no_rate(self):
        c, nt = self.counts([["1", "72001000000", "105000", "1"]] * 12)
        p = M.assemble(c, nt, [2022, 2023, 2024, 2025], self.tracts())["features"][0]["properties"]
        self.assertIsNone(p["ln"])
        self.assertEqual(p["am"], 105000)

    def test_stops_when_tracts_are_missing(self):
        with self.assertRaises(SystemExit):
            M.assemble(collections.defaultdict(collections.Counter), collections.Counter(), [2022, 2023, 2024, 2025], self.tracts(10))


if __name__ == "__main__":
    unittest.main()
