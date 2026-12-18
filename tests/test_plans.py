"""Plans and studies as a source (roadmap area 2, docs/plans.md): the register, the items and the published file."""
import copy
import json
import re
import unittest
from pathlib import Path

import plans

ROOT = Path(__file__).resolve().parents[1]


class Register(unittest.TestCase):
    def setUp(self):
        self.reg, self.items = plans.load()

    def test_everything_passes(self):
        self.assertEqual(plans.check(self.reg, self.items), [])

    def test_every_plan_has_terms_and_a_source_record(self):
        sources = json.loads((ROOT / "dictionary_src/sources.json").read_text("utf8"))
        for p in self.reg["plans"]:
            self.assertIn(p["id"], sources, f"{p['id']} has no source record")
            self.assertEqual(sources[p["id"]]["url"], p["url"])
            self.assertEqual(sources[p["id"]]["licence_class"], p["terms"]["licence_class"])
            self.assertRegex(p.get("sha256") or "", r"^[0-9a-f]{64}$", f"{p['id']}: record the PDF's sha256")

    def _broken(self, change):
        items = copy.deepcopy(self.items)
        it = items["trujillo_alto_hmp_2021"][0]
        change(it)
        return plans.check(self.reg, items)

    def test_refuses_an_item_without_a_citation(self):
        self.assertTrue(self._broken(lambda it: it["citation"].update(quote="")))
        self.assertTrue(self._broken(lambda it: it["citation"].update(source="https://example.org/plan.pdf#page=1")))
        self.assertTrue(self._broken(lambda it: it["citation"].update(page=9999, page_end=9999)))

    def test_refuses_an_item_whose_quote_was_not_found(self):
        self.assertTrue(self._broken(lambda it: it["review"].update(quote_check=None)))
        self.assertTrue(self._broken(lambda it: it["review"]["quote_check"].update(sha256="0" * 64)))

    def test_refuses_an_unknown_place(self):
        self.assertTrue(self._broken(lambda it: it["places"].append({"level": "barrio", "geoid": "7299999999", "basis": "stated"})))
        self.assertTrue(self._broken(lambda it: it.update(places=[])))
        self.assertTrue(self._broken(lambda it: it["places"][0].update(basis="inferred")))  # an inferred place needs a note

    def test_refuses_a_review_without_a_reviewer(self):
        self.assertTrue(self._broken(lambda it: it["review"].update(status="reviewed")))
        self.assertTrue(self._broken(lambda it: it["review"].update(status="approved")))

    def test_refuses_contact_details(self):
        self.assertTrue(self._broken(lambda it: it.update(text=it["text"] + " Escriba a oficina@municipio.pr.gov")))
        self.assertTrue(self._broken(lambda it: it.update(text=it["text"] + " Llame al (787) 555-0100")))

    def test_a_cost_needs_its_year_and_words(self):
        self.assertTrue(self._broken(lambda it: it["cost"].update(dollars_of=None)))
        self.assertTrue(self._broken(lambda it: it["cost"].update(usd=12.5)))


class PlanItems(unittest.TestCase):
    """The published file against the items (a stale file fails: run python plans.py)."""

    def setUp(self):
        self.doc = json.loads((ROOT / "site/data/plan_items.json").read_text("utf8"))
        self.reg, self.items = plans.load()

    def test_file_matches_the_items(self):
        rows = {r["id"]: r for r in self.doc["items"]}
        n = 0
        for pid, its in self.items.items():
            for it in its:
                n += 1
                r = rows[it["id"]]
                self.assertEqual(r["quote"], it["citation"]["quote"])
                self.assertEqual(r["cost_usd"], it["cost"]["usd"])
                self.assertEqual(r["status"], it["status"]["value"])
                self.assertEqual(r["source"], it["citation"]["source"])
        self.assertEqual(n, len(rows))

    def test_costs_are_summed_only_within_a_plan(self):
        for p in self.doc["plans"]:
            costs = [r["cost_usd"] for r in self.doc["items"] if r["plan"] == p["id"] and r["cost_usd"] is not None]
            self.assertEqual(p["cost_usd_sum"], sum(costs) if costs else None)
            years = {r["cost_dollars_of"] for r in self.doc["items"] if r["plan"] == p["id"] and r["cost_usd"] is not None}
            self.assertLessEqual(len(years), 1, f"{p['id']}: costs in dollars of more than one year")
        self.assertNotIn("cost_usd_sum", self.doc, "never add costs of different plans")

    def test_known_figures(self):
        """A few items read by hand from their page (docs/plans.md)."""
        rows = {r["id"]: r for r in self.doc["items"]}
        t = rows["trujillo_alto_hmp_2021:PE-34"]   # PDF page 263, Tabla 73
        self.assertEqual((t["cost_usd"], t["page"], t["status"]), (80000000, 263, "proposed"))
        t = rows["trujillo_alto_hmp_2021:PE-44"]   # PDF page 266: Bo. Quebrada Negrito
        self.assertEqual(t["barrio_geoids"], ["7213967653"])
        t = rows["pr_state_hmp_2021:2.3.16"]       # PDF page 382: dam early warning system
        self.assertIn("PREPA/Dam Safety Officer", t["lead"])
        self.assertIn("cdbg_mit", t["funding_programs"])
        e = rows["pr_recovery_plan_2018:ECN-9"]      # PDF page 386: $1.8 billion, USDA, CDBG-DR, private insurance
        self.assertEqual((e["cost_usd"], e["page"]), (1800000000, 386))
        e = rows["pr_recovery_plan_2018:ECN-10"]     # a range: $200 million to $300 million
        self.assertEqual((e["cost_usd"], e["cost_usd_high"]), (200000000, 300000000))

    def test_no_private_lot_or_house_number(self):
        blob = json.dumps(self.doc, ensure_ascii=False)
        self.assertIsNone(re.search(r"(?i)solar n\S+ \d", blob))
        self.assertIsNone(re.search(r"\bPG-\d", blob))
        self.assertIsNone(re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", blob))

    def test_unreviewed_items_say_so(self):
        for r in self.doc["items"]:
            self.assertIn("reviewed", r)
            self.assertIn(r["extraction"], ("manual", "ai_assisted"))
        self.assertIn("reviewed=false", self.doc["about"])

    def test_places_resolve_and_centroids_are_labelled(self):
        for r in self.doc["items"]:
            self.assertTrue(r["islandwide"] or r["muni_geoids"], r["id"])
            for g in r["muni_geoids"]:
                self.assertRegex(g, r"^72\d{3}$")
            for g in r["barrio_geoids"]:
                self.assertRegex(g, r"^72\d{8}$")
                self.assertIn(g[:5], r["muni_geoids"], f"{r['id']}: a barrio's municipio is listed too")
            if r["islandwide"]:
                self.assertNotIn("lon", r)
        self.assertEqual(self.doc["municipio_ids"], [m["geoid"] for m in self.doc["by_municipio"]])


if __name__ == "__main__":
    unittest.main()
