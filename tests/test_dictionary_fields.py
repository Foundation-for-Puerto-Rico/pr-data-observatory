"""The fields of a dictionary entry: a misspelled one would keep its text off the page with no notice (12 entries wrote "cautions" until 2026-12-15)."""
import json
import unittest

import dictionary as D


class Fields(unittest.TestCase):
    def setUp(self):
        self.entries, problems = D.load_entries()
        self.assertEqual(problems, [])

    def errors(self, e):
        return [m for sev, _, _, m in D.validate([e], {}, {}, {}) if sev == "error" and "unknown field" in m]

    def test_an_unknown_field_is_an_error(self):
        e = dict(self.entries[0])
        self.assertEqual(self.errors(e), [])
        self.assertEqual(len(self.errors({**e, "cautions": ["Never add the two."]})), 1)

    def test_no_entry_has_one(self):
        self.assertEqual([e["id"] for e in self.entries if self.errors(e)], [])

    def test_no_public_text_names_the_internal_log(self):
        e = dict(self.entries[0])
        bad = D.validate([{**e, "method": "Left out (HANDOFF decision 1)."}], {}, {}, {})
        self.assertTrue(any(sev == "error" and "internal log" in m for sev, _, _, m in bad))
        for p in sorted(D.DATA.glob("dictionary*.json")):   # the entries, the sources, the groups and the glossary
            self.assertNotIn("HANDOFF", p.read_text(encoding="utf-8"), p.name)

    def test_the_cautions_of_the_public_money_entries_reach_the_page(self):
        page = {}
        for p in D.DATA.glob("dictionary_detail_*.json"):
            if not p.stem.endswith("_es"):
                page.update(json.loads(p.read_text(encoding="utf-8")).get("entries", {}))
        for e in self.entries:
            if e["_file"].startswith(("econ_spending_", "econ_taken_back", "econ_unused_funds", "econ_audit_findings")):
                self.assertTrue(e.get("caveats"), e["id"])
                self.assertEqual(page[e["id"]].get("caveats"), e["caveats"], e["id"])


if __name__ == "__main__":
    unittest.main()
