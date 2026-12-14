"""Federal civil cases filed in the District of Puerto Rico (federal_civil.py, site/data/federal_civil.json, docs/federal-civil.md).

Run: python -m unittest tests.test_federal_civil
"""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import federal_civil as fc  # noqa: E402

DOC = json.loads((ROOT / "site" / "data" / "federal_civil.json").read_text(encoding="utf-8"))


def raw(rows):
    return {"file": "t.txt", "file_date": "2026-11-24", "columns": list(fc.COLS), "rows": rows}


class Groups(unittest.TestCase):
    def test_a_code_goes_to_the_heading_of_the_cover_sheet(self):
        for code, group in (("220", "foreclosure"), ("110", "contract"), ("152", "contract"), ("210", "real_property"), ("290", "real_property"),
                            ("360", "torts"), ("385", "torts"), ("375", "other"), ("376", "other"), ("440", "civil_rights"), ("448", "civil_rights"), ("463", "prisoner"), ("510", "prisoner"),
                            ("560", "prisoner"), ("710", "labor"), ("791", "labor"), ("863", "social_security"), ("690", "forfeiture"), ("422", "bankruptcy"),
                            ("820", "property_rights"), ("880", "property_rights"), ("870", "tax"), ("462", "immigration"), ("465", "immigration"),
                            ("890", "other"), ("410", "other"), ("950", "other"), ("", "other"), ("-8", "other")):
            self.assertEqual(fc.group_of(code), group, code)

    def test_the_columns_are_the_groups_and_the_bases_of_jurisdiction(self):
        self.assertEqual(fc.COLUMNS[:2], ["year", "filed"])
        self.assertEqual(len(fc.COLUMNS), len(set(fc.COLUMNS)))
        self.assertEqual(fc.GROUPS[-1][0], "other")


class Assemble(unittest.TestCase):
    def rows(self):
        out = []
        for y in range(fc.FIRST, fc.LAST + 1):   # 300 cases a year: 100 foreclosures (diversity), 200 civil rights (federal question)
            out += [["1", f"03/05/{y}", "4", "220", "72001", "", ""]] * 100 + [["1", f"11/20/{y}", "3", "442", "", "", ""]] * 200
        return out

    def test_one_row_for_each_year_and_both_splits_add_up(self):
        d = fc.assemble(raw(self.rows() + [["1", "01/02/1980", "3", "442", "", "", ""], ["1", f"01/02/{fc.LAST + 1}", "3", "442", "", "", ""], ["1", "", "3", "442", "", "", ""]]))
        self.assertEqual([r[0] for r in d["rows"]], list(range(fc.FIRST, fc.LAST + 1)))
        at = d["columns"].index
        for r in d["rows"]:   # the cases filed before the first year, after the last and with no date are not counted
            self.assertEqual((r[at("filed")], r[at("foreclosure")], r[at("civil_rights")], r[at("diversity")], r[at("federal_question")]), (300, 100, 200, 100, 200))
        self.assertEqual(d["as_of"], "2026-11-24")

    def test_an_unknown_basis_of_jurisdiction_is_counted_apart(self):
        d = fc.assemble(raw(self.rows() + [["1", f"06/01/{fc.LAST}", "9", "890", "", "", ""]]))
        last = dict(zip(d["columns"], d["rows"][-1]))
        self.assertEqual((last["filed"], last["juris_other"], last["other"]), (301, 1, 1))

    def test_a_year_with_too_few_cases_stops_the_build(self):
        with self.assertRaises(SystemExit):
            fc.assemble(raw(self.rows()[:-250]))

    def test_other_columns_in_the_cache_stop_the_build(self):
        with self.assertRaises(SystemExit):
            fc.assemble({**raw([]), "columns": ["ORIGIN", "PLT"]})


class Published(unittest.TestCase):
    def test_counts_only_for_every_year(self):
        self.assertEqual(DOC["columns"], fc.COLUMNS)
        self.assertEqual(DOC["years"], [fc.FIRST, fc.LAST])
        self.assertEqual([r[0] for r in DOC["rows"]], list(range(fc.FIRST, fc.LAST + 1)))
        for r in DOC["rows"]:
            self.assertTrue(all(isinstance(v, int) and v >= 0 for v in r), r)

    def test_both_splits_add_up_to_the_cases_filed(self):
        at = DOC["columns"].index
        for r in DOC["rows"]:
            self.assertEqual(sum(r[at(g)] for g, _ in fc.GROUPS), r[at("filed")], r[0])
            self.assertEqual(sum(r[at(j)] for j in list(fc.JURIS.values()) + ["juris_other"]), r[at("filed")], r[0])

    def test_the_file_names_no_party_no_case_and_no_municipio(self):
        text = json.dumps(DOC)
        for word in ("PLT", "DEF", "DOCKET", "COUNTY", "plaintiff_name", "72001"):
            self.assertNotIn(word, text, word)
        self.assertFalse(set(fc.NAMES) & set(fc.COLS), "the party-name columns are never among the columns kept")
        self.assertNotIn("docket", " ".join(fc.COLS).lower())

    def test_the_page_quotes_the_file(self):
        page = (ROOT / "site" / "federal-civil-cases.html").read_text(encoding="utf-8")
        at = DOC["columns"].index
        last = DOC["rows"][-1]
        self.assertIn(f"In {last[0]}, {last[at('filed')]:,} civil cases were filed.", page)
        self.assertIn(f'<td class="num">{sum(r[at("filed")] for r in DOC["rows"]):,}</td>', page)
        self.assertIn('data-ka="fedcivil"', page)
        self.assertIn('<meta name="robots" content="noindex, nofollow">', page)
        self.assertIsNone(re.search(r"<script[^>]*src=\"js/(?!i18n|core/knowledge|common|chatboot)", page), "the page has no script of its own")

    def test_the_generator_and_the_page_agree(self):
        self.assertEqual(fc.build(check=True) if fc.CACHE.exists() else 0, 0)


if __name__ == "__main__":
    unittest.main()
