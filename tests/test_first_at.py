"""Where each municipio stands out (first-at.html, HANDOFF decision 124 idea 5): the ranking rules of docs/analysis/first-at-2026-12/rank.py and the page.

    python -m unittest tests.test_first_at
"""
import html
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "analysis" / "first-at-2026-12"))
import rank   # noqa: E402

PAGE = ROOT / "site" / "first-at.html"


class Rules(unittest.TestCase):
    def test_places_share_ties_and_skip_missing(self):
        self.assertEqual(rank.places([3, 5, 5, None, 1], "max"), [3, 1, 1, None, 4])
        self.assertEqual(rank.places([3, 5, 5, None, 1], "min"), [2, 3, 3, None, 1])

    def test_survey_lead_must_beat_the_margins(self):
        # lead 4 against margins 3 and 3: sqrt(18) = 4.24, so no clear lead; lead 5 is clear
        self.assertFalse(rank.clear_lead([50, 46, 10], [3, 3, 1], "max", 0))
        self.assertTrue(rank.clear_lead([51, 46, 10], [3, 3, 1], "max", 0))
        self.assertTrue(rank.clear_lead([10, 14, 20], [1, 1, 1], "min", 0))
        self.assertFalse(rank.clear_lead([50, 46], [None, 3], "max", 0), "a missing margin is no clear lead")
        self.assertTrue(rank.clear_lead([50, 46], None, "max", 0), "a measure with no margins (not a survey) needs no test")

    def test_no_measure_of_harm(self):
        harm = re.compile(r"death|crime|poverty|uninsur|vacan|abandon|toxic|violat|shortage|svi|unemp|drought|heat|landslide|flood|loss|disab|overdose|opioid|fatal")
        for f, key, how, direction, en, es in rank.MEASURES:
            self.assertNotRegex(key, harm, key)
            self.assertIn(how, ("as", "k", "d", "j", "f", "c"), key)
            self.assertIn(direction, ("max", "min"), key)
            self.assertTrue(en and es and en != es, key)


class Ranking(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hids, cls.names, cls.table, cls.record = rank.rank()

    def test_every_municipio_has_one_measure_and_no_measure_is_given_twice(self):
        self.assertEqual(len(self.hids), 78)
        self.assertEqual(sorted(self.record), list(range(78)))
        used = [m for m, p in self.record.values()]
        self.assertEqual(len(used), len(set(used)))

    def test_a_first_place_is_a_true_first_and_a_best_place_is_true(self):
        for i, (m, place) in self.record.items():
            row = self.table[m]
            self.assertEqual(row["places"][i], place, self.names[self.hids[i]])
            if place == 1:
                self.assertIn(i, row["firsts"])
            else:
                self.assertLessEqual(row["places"].count(place), rank.MAX_TIE)

    def test_a_loss_is_no_first_place(self):
        for row in self.table:
            if row["key"].startswith(rank.GAINS):
                for i in row["firsts"]:
                    self.assertGreater(row["values"][i], 0, row["key"])

    def test_firsts_respect_the_tie_cap(self):
        for row in self.table:
            self.assertLessEqual(len(row["firsts"]), rank.MAX_TIE, row["key"])

    def test_the_matching_is_maximal(self):
        # no municipio left without a first place could take a measure no one holds where it is first
        free = {m for m in range(len(self.table))} - {m for m, p in self.record.values() if p == 1}
        for i, (m, place) in self.record.items():
            if place > 1:
                self.assertFalse([f for f in free if i in self.table[f]["firsts"]], self.names[self.hids[i]])

    def test_most_municipios_are_first(self):
        firsts = sum(1 for m, p in self.record.values() if p == 1)
        self.assertGreaterEqual(firsts, 35, "the measures or the rules changed: check the page's title and lede still hold")


class Page(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = PAGE.read_text(encoding="utf-8")
        cls.hids, cls.names, cls.table, cls.record = rank.rank()

    def test_the_page_holds_the_ranking(self):
        for i, g in enumerate(self.hids):
            m, place = self.record[i]
            card = re.search(rf'<li class="fa-card[^"]*" id="m-{g}">(.*?)</li>', self.page, re.S)
            self.assertIsNotNone(card, g)
            en = self.table[m]["en"]
            self.assertIn(html.escape(en[0].upper() + en[1:], quote=False), card.group(1), self.names[g])
            self.assertIn(f'href="#m-{g}"', self.page)
        firsts = sum(1 for m, p in self.record.values() if p == 1)
        self.assertIn(f"{firsts} of the 78 municipios rank first", self.page)

    def test_the_page_is_current_with_the_data(self):
        # the page reads the series of many units: a rebuild that moves a place must regenerate it (rebuild.yml does)
        import importlib.util   # by path: other analyses have a make_page.py of their own
        spec = importlib.util.spec_from_file_location("first_at_make_page", ROOT / "docs" / "analysis" / "first-at-2026-12" / "make_page.py")
        make_page = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(make_page)
        same = lambda text: re.sub(r"\?v=\d+", "?v=", text)   # the data, not the script versions other pages raise
        for rel, text in make_page.build(write=False).items():
            self.assertEqual(same((ROOT / rel).read_text(encoding="utf-8")), same(text),
                             f"{rel} lags the data: run python docs/analysis/first-at-2026-12/make_page.py, then python i18n.py")

    def test_rebuilds_regenerate_the_page(self):
        wf = (ROOT / ".github" / "workflows" / "rebuild.yml").read_text(encoding="utf-8")
        self.assertIn("python docs/analysis/first-at-2026-12/make_page.py", wf)
        for path in ("site/first-at.html", "i18n_src/es/first_at.json"):   # its Spanish bundle is built when the site is published
            self.assertIn(path, wf, "the rebuild's pull request must carry the regenerated page")

    def test_the_page_does_not_describe_itself(self):
        text = re.sub(r"<[^>]+>", " ", self.page).replace("How to cite this page", "")
        self.assertNotRegex(text, r"(?i)this page|esta página")

    def test_legend_labels_are_their_own_text(self):
        # I18N.apply translates an element that mixes an inline tag with text as one unit: the label must sit in its own element
        self.assertNotRegex(self.page, r'</i>[A-Za-z]')

    def test_the_inspiration_is_credited_and_not_copied(self):
        self.assertIn("Because Every Country Is the Best at Something", self.page)
        self.assertEqual(self.page.count("informationisbeautiful.net"), 1, "the idea is named once, in the sources")


if __name__ == "__main__":
    unittest.main()
