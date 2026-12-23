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
            rows = [r for r in self.doc["items"] if r["plan"] == p["id"] and r["cost_usd"] is not None]
            years = {r["cost_dollars_of"] for r in rows}
            for y in p["cost_by_year"]:
                self.assertEqual(y["usd_sum"], sum(r["cost_usd"] for r in rows if r["cost_dollars_of"] == y["dollars_of"]))
            self.assertEqual([y["dollars_of"] for y in p["cost_by_year"]], sorted(years))
            # a total only when all the plan's costs are in dollars of one year
            self.assertEqual(p["cost_usd_sum"], sum(r["cost_usd"] for r in rows) if len(years) == 1 else None, p["id"])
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

    def test_known_figures_of_the_municipal_plans(self):
        """Items of the plans read with tools/plans/hmp_tables.py, checked by hand on their page."""
        rows = {r["id"]: r for r in self.doc["items"]}
        a = rows["aguadilla_hmp_2024:PE-6"]          # PDF page 333, Tabla 84: Río Culebrinas, USACE
        self.assertEqual((a["cost_usd"], a["page"]), (24404000, 333))
        self.assertIn("usace", a["funding_programs"])
        a = rows["aguadilla_hmp_2024:PE-11"]         # two parts of one action, added: $1,772,334.12 + $7,089,336.49
        self.assertEqual((a["cost_usd"], a["cost_kind"]), (8861670, "sum_of_parts"))
        a = rows["aguadilla_hmp_2024:P-3"]           # $500 to $1,500 per structure: no total
        self.assertEqual((a["cost_usd"], a["cost_kind"]), (None, "unit_cost"))
        n = rows["naguabo_hmp_2021:PE-3"]            # 'Costo a 2015 $9,363.00': dollars of 2015
        self.assertEqual((n["cost_usd"], n["cost_dollars_of"]), (9363, 2015))
        n = rows["naguabo_hmp_2021:PE-11"]           # printed as PP-11 in the table of structural projects
        self.assertEqual((n["printed_code"], n["cost_usd"], n["cost_dollars_of"]), ("PP-11", 1200000, 2020))
        g = rows["guaynabo_hmp_2022:PP-33"]          # PDF page 367: Pueblo Viejo, $90,000,000
        self.assertEqual((g["cost_usd"], g["page"]), (90000000, 367))
        self.assertIn("7206165073", g["barrio_geoids"])   # Pueblo Viejo

    def test_wcrp_plans_are_linked_to_their_community(self):
        """Every WCRP item names its community, which is on the map's WCRP layer (docs/plans.md, "WCRP community plans")."""
        names = {f["properties"]["comunidad"] for f in json.loads((ROOT / "site/data/wcrp.geojson").read_text("utf8"))["features"]}
        reg = {p["id"]: p for p in self.doc["plans"]}
        for r in self.doc["items"]:
            self.assertEqual(len(r["wcrp"]), len(r["wcrp_basis"]), r["id"])
            for c, b in zip(r["wcrp"], r["wcrp_basis"]):
                self.assertIn(c, names, r["id"])
                self.assertIn(b, ("plan", "name", "barrio"), r["id"])
            if reg[r["plan"]]["kind"] == "community_resilience":
                self.assertIn("plan", r["wcrp_basis"], r["id"])
            else:
                self.assertNotIn("plan", r["wcrp_basis"], r["id"])
        by = {c["comunidad"]: c for c in self.doc["by_wcrp_community"]}
        self.assertEqual(len(by), 76)
        self.assertEqual(sum(bool(c["barrios"]) for c in by.values()), 60)
        for c in by.values():
            self.assertEqual(c["items"]["plan"], sum(1 for r in self.doc["items"] if c["comunidad"] in r["wcrp"] and r["wcrp_basis"][r["wcrp"].index(c["comunidad"])] == "plan"))
        rows = {r["id"]: r for r in self.doc["items"]}
        t = rows["wcrp_tiburones_2025:2.1.1"]        # PDF page 41: the basketball court as a resilience hub, $1,000,000.00
        self.assertEqual((t["cost_usd"], t["page"], t["status"], t["wcrp"]), (1000000, 41, "prioritized", ["Tiburones"]))
        t = rows["wcrp_tiburones_2025:1.4.1"]        # PDF page 44: $500 to $2,000 per home, no total
        self.assertEqual((t["cost_usd"], t["cost_kind"]), (None, "unit_cost"))
        self.assertIn("Río Blanco", rows["naguabo_hmp_2021:PE-9"]["wcrp"])   # names the community in its municipio

    def test_no_names_of_residents(self):
        blob = json.dumps(self.doc, ensure_ascii=False)
        self.assertIsNone(re.search(r"(?i)\b(?:sr|sra|srta)\.\s+[a-záéíóúñ]", blob))
        self.assertIsNone(re.search(r"(?i)residencia del? (?:la )?(?:familia|sr|sra)\b", blob))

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
