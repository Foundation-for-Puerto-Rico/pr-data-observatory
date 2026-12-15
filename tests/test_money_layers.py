"""Tests for money_layers.py (public money per resident by municipio as a map layer; docs/money-layers.md): the published file is what its inputs
give, every figure is the inputs' sum divided by the residents, the notes are the sums, and the rules on made-up files."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import money_layers as M  # noqa: E402

DATA = ROOT / "site" / "data"
SQUARE = {"type": "Polygon", "coordinates": [[[-66.12345678, 18.2], [-66.0, 18.2], [-66.0, 18.3], [-66.1, 18.3], [-66.12345678, 18.2]]]}


def made_up():
    ids = ["72001", "72003"]
    geo = {"ids": ids, "names": ["Adjuntas", "Aguada"]}
    pop = [1000, 2000]
    pica = {"geo": geo, "population": pop, "population_basis": "made up", "by_muni": [[1000, 0], [500, 4000]], "years": [2026, 2027], "total_usd": 9000,
            "fiscal_year_basis": "pr_jul_jun", "program": "p", "stage": "proposed"}
    dr = {"geo": geo, "population": pop, "by_muni": [[0, 300], [0, 301]], "years": [2019, 2020], "fiscal_year_basis": "federal_oct_sep"}
    cdbg = {"geo": geo, "population": pop, "entitlement": [[10, 0]], "state_by_muni": [[5, 20]], "years": [2019], "fiscal_year_basis": "federal_oct_sep"}
    need = {"geo": geo, "money": {"pa": [2500, 0], "cdbg": [15, 20], "cdbg_dr": [0, 601]}, "money_years": {"pa": [2017, 2025]},
            "island": {"pa": {"total": 10000}, "cdbg": {"total": 40}, "cdbg_dr": {"total": 1000}}}
    outl = {"features": [{"properties": {"GEOID": g, "municipality": n}, "geometry": SQUARE} for g, n in zip(ids, geo["names"])]}
    return pica, dr, cdbg, need, outl


class PublishedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "money_munis.geojson").read_text(encoding="utf-8"))
        cls.props = [f["properties"] for f in cls.doc["features"]]

    def test_the_published_file_is_what_the_inputs_give(self):
        self.assertEqual(M.build(check=True), 0)

    def test_every_municipio_once_with_the_documented_fields(self):
        self.assertEqual(len(self.props), 78)
        self.assertEqual(len({p["g"] for p in self.props}), 78)
        fields = {"g", "m", "pop"} | set(M.MEASURES) | {k + "_usd" for k in M.MEASURES}
        for p in self.props:
            self.assertEqual(set(p), fields, p["g"])

    def test_per_resident_is_dollars_over_residents(self):
        for p in self.props:
            for k in M.MEASURES:
                self.assertEqual(p[k], round(p[k + "_usd"] / p["pop"]), (p["g"], k))
                self.assertGreaterEqual(p[k + "_usd"], 0)

    def test_the_notes_are_the_sums(self):
        n = self.doc["notes"]
        self.assertEqual(n["residents"], sum(p["pop"] for p in self.props))
        for k in M.MEASURES:
            m = n["measures"][k]
            self.assertEqual(m["placed_usd"], sum(p[k + "_usd"] for p in self.props), k)
            self.assertLessEqual(m["placed_usd"], m["total_usd"], k)
            self.assertEqual(m["municipios_with_money"], sum(1 for p in self.props if p[k + "_usd"]), k)
            self.assertLessEqual(m["first"], m["last"])

    def test_the_sums_are_the_spending_files(self):
        pica = json.loads((DATA / "spending_pica.json").read_text(encoding="utf-8"))
        by = {p["g"]: p for p in self.props}
        for i, g in enumerate(pica["geo"]["ids"]):
            self.assertEqual(by[g]["cp_usd"], sum(y[i] for y in pica["by_muni"]), g)
            self.assertEqual(by[g]["pop"], pica["population"][i], g)


class Rules(unittest.TestCase):
    def test_sums_and_per_resident(self):
        doc = M.assemble(*made_up())
        a, b = (f["properties"] for f in doc["features"])
        self.assertEqual((a["cp_usd"], a["cp"], a["dr"], a["pa_usd"], a["pa"], a["cd_usd"]), (1500, 2, 0, 2500, 2, 15))
        self.assertEqual((b["cp_usd"], b["cp"], b["dr_usd"], b["pa"], b["cd"]), (4000, 2, 601, 0, 0))
        m = doc["notes"]["measures"]
        self.assertEqual((m["cp"]["placed_usd"], m["cp"]["total_usd"], m["dr"]["municipios_with_money"], m["pa"]["first"], m["pa"]["last"]), (5500, 9000, 1, 2017, 2025))
        self.assertEqual(doc["vintage"], "2025")

    def test_outlines_are_rounded_for_drawing(self):
        doc = M.assemble(*made_up())
        self.assertEqual(doc["features"][0]["geometry"]["coordinates"][0][0], [-66.1235, 18.2])

    def test_the_build_stops_when_the_files_disagree(self):
        for change in ("order", "residents", "cdbg", "cdbg_dr", "outline"):
            pica, dr, cdbg, need, outl = copy.deepcopy(made_up())
            if change == "order":
                dr["geo"] = {"ids": ["72003", "72001"], "names": ["Aguada", "Adjuntas"]}
            elif change == "residents":
                cdbg["population"] = [1000, 2001]
            elif change == "cdbg":
                need["money"]["cdbg"] = [15, 21]
            elif change == "cdbg_dr":
                need["money"]["cdbg_dr"] = [1, 601]
            else:
                outl["features"].pop()
            with self.assertRaises(SystemExit, msg=change):
                M.assemble(pica, dr, cdbg, need, outl)


if __name__ == "__main__":
    unittest.main()
