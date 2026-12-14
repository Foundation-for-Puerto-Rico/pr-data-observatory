"""Owners and target dates of the open reviews, the quarterly governance review and the yearly policy review (docs/governance.md, rule 4.10
and section 6; decision 134, step 8)."""
import copy
import json
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import contract  # noqa: E402
import governance  # noqa: E402
import registry  # noqa: E402

DS = json.loads((ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8"))


def open_reviews():
    return [(r["file"], x) for r in DS["datasets"] for x in r.get("review") or [] if isinstance(x, dict) and x.get("status") == "open"]


class OpenReviews(unittest.TestCase):
    def test_every_open_review_is_whole(self):
        self.assertTrue(open_reviews())
        for f, x in open_reviews():
            self.assertRegex(x["opened"], r"^\d{4}-\d{2}-\d{2}$", f)
            self.assertRegex(x["due"], r"^\d{4}-\d{2}-\d{2}$", f)
            self.assertGreaterEqual(x["due"], x["opened"], f)
            self.assertIn(x["owner"], contract.REVIEW_OWNERS, f)

    def test_the_owner_follows_the_type_by_default(self):
        default = {"compliance": "compliance-reviewer", "licence": "legal-reviewer", "pii": "data-steward"}
        for f, x in open_reviews():
            self.assertEqual(x["owner"], default[x["type"]], f)

    def test_every_owner_is_a_role_of_the_policy(self):
        self.assertTrue(set(contract.REVIEW_OWNERS) <= set(governance.ROLES))

    def _errors(self, mutate):
        ds = copy.deepcopy(DS)
        for r in ds["datasets"]:
            for x in r.get("review") or []:
                if isinstance(x, dict) and x.get("status") == "open":
                    mutate(x)
                    return r["id"], ds
        raise AssertionError("no open review")

    def _problems(self, mutate):
        f, ds = self._errors(mutate)
        reg = contract.load_registry()
        src = contract.load_json(contract.SRC / "sources.json")
        aliases = src.pop("_aliases", {})
        P, _ = contract.validate_datasets(ds, reg, src, aliases, contract.DATA, False)
        return [p for p in P if p[2] == f]

    def test_the_contract_fails_without_them(self):
        for k in ("opened", "due", "owner"):
            P = self._problems(lambda x, k=k: x.pop(k))
            self.assertIn("error", [p[0] for p in P], k)
        P = self._problems(lambda x: x.update(owner="Jane Doe"))
        self.assertIn("error", [p[0] for p in P])
        P = self._problems(lambda x: x.update(due="2000-01-01"))
        self.assertIn("error", [p[0] for p in P])   # due before opened

    def test_a_passed_target_date_warns(self):
        P = self._problems(lambda x: x.update(opened="2020-01-01", due="2020-03-31"))
        self.assertIn("warn", [p[0] for p in P])   # the contract's word for a warning on a dataset
        self.assertNotIn("error", [p[0] for p in P])

    def test_the_inventory_carries_them(self):
        rec = next(r for r in DS["datasets"] if r["file"] == "places.json")
        out = registry.review_of(rec)
        o = out["open"][0]
        self.assertEqual(set(o) - {"summary"}, {"type", "opened", "owner", "due"})


class Agenda(unittest.TestCase):
    def test_the_quarter_it_covers(self):
        self.assertEqual(governance.quarter_start(date(2027, 1, 2)), date(2026, 10, 1))
        self.assertEqual(governance.quarter_start(date(2027, 4, 2)), date(2027, 1, 1))
        self.assertEqual(governance.quarter_start(date(2027, 12, 31)), date(2027, 7, 1))

    def test_its_sections(self):
        a = governance.agenda(date(2027, 1, 2), history=False)
        for h in ("## 1. Open reviews", "## 2. Sources that state no license", "## 3. Monthly spot checks", "## 4. Since the last quarter",
                  "## 5. Credentials", "## 6. The policy"):
            self.assertIn(h, a)
        self.assertIn(f"Open reviews: {len(open_reviews())},", a)
        self.assertIn("Yearly review by " + governance.POLICY["review_by"], a)

    def test_open_reviews_oldest_first_with_age(self):
        rv = governance.open_reviews(today=date(2027, 1, 4))
        self.assertEqual([o["opened"] for o in rv], sorted(o["opened"] for o in rv))
        first = rv[0]
        self.assertEqual(first["days"], (date(2027, 1, 4) - date.fromisoformat(first["opened"])).days)
        late = governance.open_reviews(today=date(2030, 1, 1))
        self.assertTrue(all(o["overdue"] for o in late))

    def test_no_person_is_named(self):
        import re
        a = governance.agenda(date(2027, 1, 2), history=False)
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", a))

    def test_the_workflow(self):
        wf = (ROOT / ".github" / "workflows" / "governance-review.yml").read_text(encoding="utf-8")
        self.assertIn('cron: "0 13 2 1,4,7,10 *"', wf)
        self.assertIn("python governance.py --agenda", wf)
        self.assertIn("fetch-depth: 0", wf)
        self.assertIn("issues: write", wf)
        self.assertIn("contents: read", wf)
        self.assertIn("gh issue edit", wf)   # a second run updates the issue


class PolicyReview(unittest.TestCase):
    def test_the_day(self):
        by = date.fromisoformat(governance.POLICY["review_by"])
        self.assertEqual(by.replace(year=by.year - 1).isoformat(), governance.POLICY["date"])

    def test_the_warning(self):
        pol = dict(governance.POLICY, review_by="2027-12-11")
        self.assertEqual(contract.validate_policy_review(date(2027, 10, 11), pol), [])
        self.assertIn("in 60 days", contract.validate_policy_review(date(2027, 10, 12), pol)[0][3])
        self.assertIn("was due", contract.validate_policy_review(date(2027, 12, 12), pol)[0][3])

    def test_the_page_and_the_guide_say_the_same_day(self):
        by = date.fromisoformat(governance.POLICY["review_by"])
        words = f"{by.day} {by.strftime('%B')} {by.year}"
        self.assertIn(words, (ROOT / "site" / "governance.html").read_text(encoding="utf-8"))
        self.assertIn(words, (ROOT / "docs" / "governance.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
