"""Tests for ssi_gap.py and the page SSI and Puerto Rico (HANDOFF decision 128; docs/ssi.md)."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import ssi_gap as M  # noqa: E402

IDS = sorted(M.names())


def raw(kids=10, adults=20, old_dis=30, old_nodis=40, moe=5, island=None, pop=1000):
    """A cache with the same people in every municipio; the island row adds them up unless `island` is given."""
    cell = lambda e: [e, moe]
    row = {M.CELLS["kids"]: cell(kids), M.CELLS["adults"]: cell(adults), M.CELLS["old_dis"]: cell(old_dis), M.CELLS["old_nodis"]: cell(old_nodis)}
    k = len(IDS)
    isl = island or {M.CELLS["kids"]: [kids * k, 50], M.CELLS["adults"]: [adults * k, 50], M.CELLS["old_dis"]: [old_dis * k, 50], M.CELLS["old_nodis"]: [old_nodis * k, 50]}
    return {"read": "2026-12-09", "vintage": 2024, "tables": {
        "C18130": {"municipio": {g: dict(row) for g in IDS}, "island": {"72": isl}},
        "B01003": {"municipio": {g: {"B01003_001": [pop, None]} for g in IDS}, "island": {"72": {"B01003_001": [pop * k, None]}}}}}


class Letter(unittest.TestCase):
    def test_the_letter_tables_add_up(self):
        L = M.LETTER
        self.assertEqual(len(L["years"]), 10)
        self.assertEqual(sum(L["ssi"]), L["ssi_10y"])
        self.assertEqual(sum(L["wepgpo"]), L["wepgpo_10y"])
        self.assertLessEqual(abs(sum(L["ssi"][:5]) - L["ssi_5y"]), 1)      # the letter rounds each year
        self.assertEqual(sum(L["wepgpo"][:5]), L["wepgpo_5y"])
        self.assertAlmostEqual(L["ceiling"] - L["tanf"], L["left"], places=6)

    def test_the_year_split_is_in_the_table(self):
        self.assertIn(M.YEAR, M.LETTER["years"])


class Split(unittest.TestCase):
    def test_equal_people_give_equal_shares_and_the_amounts_add_up(self):
        d = M.assemble(raw())
        c = d["columns"]
        self.assertEqual(len(d["rows"]), 78)
        usd = [r[c.index("usd")] for r in d["rows"]]
        self.assertEqual(len(set(usd)), 1)
        self.assertLess(abs(sum(usd) - d["island"]["usd"]), 78 * 1000)    # each amount is rounded to the thousand
        self.assertEqual(d["island"]["usd"], 2008e6)
        self.assertEqual(d["island"]["key"], 100 * 78)
        self.assertEqual(d["island"]["key_b"], 60 * 78)

    def test_the_key_counts_everyone_65_and_over_and_key_b_only_those_with_a_disability(self):
        d = M.assemble(raw(kids=1, adults=2, old_dis=4, old_nodis=8))
        r = dict(zip(d["columns"], d["rows"][0]))
        self.assertEqual(r["key"], 15)
        self.assertEqual(r["key_b"], 7)
        self.assertEqual(r["old"], 12)

    def test_the_island_row_must_equal_the_municipios(self):
        bad = raw()
        bad["tables"]["C18130"]["island"]["72"][M.CELLS["kids"]] = [1, 1]
        with self.assertRaises(SystemExit):
            M.assemble(bad)

    def test_a_missing_estimate_stops_the_build(self):
        bad = raw()
        bad["tables"]["C18130"]["municipio"][IDS[0]][M.CELLS["adults"]] = [None, None]
        with self.assertRaises(SystemExit):
            M.assemble(bad)

    def test_less_reliable_is_the_observatory_rule(self):
        self.assertEqual(M.less_reliable(100, 30), 0)
        self.assertEqual(M.less_reliable(100, 31), 1)
        self.assertEqual(M.less_reliable(0, 15), 1)
        self.assertIsNone(M.less_reliable(100, None))


class Published(unittest.TestCase):
    D = json.loads((ROOT / "site" / "data" / "ssi_gap.json").read_text(encoding="utf-8"))

    def test_the_published_file_adds_up(self):
        D = self.D
        c = D["columns"]
        self.assertEqual(len(D["rows"]), 78)
        self.assertEqual(sum(r[c.index("key")] for r in D["rows"]), D["island"]["key"])
        self.assertAlmostEqual(sum(r[c.index("share")] for r in D["rows"]), 100, delta=0.05)
        self.assertLess(abs(sum(r[c.index("usd")] for r in D["rows"]) - D["island"]["usd"]), 78 * 1000)
        self.assertEqual(D["letter"], M.LETTER)


class Page(unittest.TestCase):
    HTML = (ROOT / "site" / "ssi.html").read_text(encoding="utf-8")
    ES = (ROOT / "i18n_src" / "es" / "ssi.json").read_text(encoding="utf-8")

    def test_the_marker_notice_and_noindex(self):
        self.assertIn('data-ka="ssi"', self.HTML)
        self.assertIn('<div class="note caution review-note" role="note" data-ka-note></div>', self.HTML)
        self.assertIn('<meta name="robots" content="noindex, nofollow">', self.HTML)

    def test_the_split_is_labelled_before_its_figures(self):
        sec = self.HTML[self.HTML.index('id="municipios"'):]
        self.assertLess(sec.index("A split, not an SSA figure."), sec.index('id="ssiMap"'))

    def test_states_facts_names_no_bill_asks_for_no_action(self):
        text = re.sub(r"<[^>]+>", " ", self.HTML) + self.ES
        for w in (r"\bH\.\s?R\.", r"(?<!U\.)\bS\.\s?\d{3,}", r"Equality Act", r"Restoration Act", r"\burge", r"\bshould\b", r"\bdeber[íi]a", r"\bunfair",
                  r"\binjust", r"\blost\b", r"\bperdid", r"\breturned\b", r"\bat risk\b", r"\bcall on\b", r"\bexhort"):
            self.assertIsNone(re.search(w, text, re.I), w)


if __name__ == "__main__":
    unittest.main()
