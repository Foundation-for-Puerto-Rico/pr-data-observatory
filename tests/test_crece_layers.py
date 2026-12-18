"""Tests for crece_layers.py (CRECE test results by municipio as a map layer; docs/crece-layer.md): the published file is what its input gives,
every share is the series' share, the notes are what the features say, and the rules on made-up files."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import crece_layers as M  # noqa: E402

DATA = ROOT / "site" / "data"
SQUARE = {"type": "Polygon", "coordinates": [[[-66.12345678, 18.2], [-66.0, 18.2], [-66.0, 18.3], [-66.1, 18.3], [-66.12345678, 18.2]]]}


def made_up(years=("2025",)):
    ids = ["72001", "72003", "72"]
    econ = {"geo": {"ids": ids, "names": ["Adjuntas", "Aguada", "Puerto Rico"]}, "built": "2026-01-01",
            "vars": [{"key": k, "years": {y: [40.0 + i, None if k == "crece_math_pct" else 60.04, 50.0] for y in years}} for i, k in enumerate(M.SUBJECTS.values())]}
    outl = {"features": [{"properties": {"GEOID": g, "municipality": n}, "geometry": SQUARE} for g, n in zip(ids[:2], ["Adjuntas", "Aguada"])]}
    return econ, outl


class PublishedFile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "crece_munis.geojson").read_text(encoding="utf-8"))
        cls.props = [f["properties"] for f in cls.doc["features"]]
        econ = json.loads((DATA / "economy_series.json").read_text(encoding="utf-8"))
        cls.ids = econ["geo"]["ids"]
        cls.vars = {v["key"]: v for v in econ["vars"]}

    def test_the_published_file_is_what_the_inputs_give(self):
        self.assertEqual(M.build(check=True), 0)

    def test_every_municipio_once_with_the_documented_fields(self):
        self.assertEqual(len(self.props), 78)
        self.assertEqual(len({p["g"] for p in self.props}), 78)
        for p in self.props:
            self.assertEqual(set(p), {"g", "m"} | set(M.SUBJECTS), p["g"])

    def test_every_share_is_the_series_share(self):
        y = str(self.doc["notes"]["year_stored_as"])
        for p in self.props:
            for f, k in M.SUBJECTS.items():
                self.assertEqual(p[f], self.vars[k]["years"][y][self.ids.index(p["g"])], (p["g"], f))
                self.assertTrue(0 <= p[f] <= 100, (p["g"], f))

    def test_the_notes_are_what_the_features_say(self):
        n = self.doc["notes"]
        self.assertEqual(n["municipios"], 78)
        self.assertEqual(n["school_year"], "2024-25")
        for f, k in M.SUBJECTS.items():
            self.assertEqual(n["island_pct"][f], self.vars[k]["years"][str(n["year_stored_as"])][self.ids.index("72")], f)
            self.assertEqual(n["above_island"][f], sum(1 for p in self.props if p[f] > n["island_pct"][f]), f)

    def test_the_map_draws_the_four_subjects(self):
        js = (ROOT / "site" / "js" / "core" / "facilities.js").read_text(encoding="utf-8")
        spec = js[js.index("crece: { id: 'lyCrece'"):js.index("pubhousing: { id: 'lyPubHousing'")]
        for f in M.SUBJECTS:
            self.assertIn(f"prop: '{f}'", spec)


class MadeUp(unittest.TestCase):
    def test_shares_rounded_blanks_kept_and_the_island_left_out(self):
        econ, outl = made_up()
        d = M.assemble(econ, outl)
        self.assertEqual([f["properties"]["g"] for f in d["features"]], ["72001", "72003"])
        p = d["features"][1]["properties"]
        self.assertEqual(p["sp"], 60.0)
        self.assertIsNone(p["ma"])
        self.assertEqual(d["notes"]["island_pct"]["sp"], 50.0)
        self.assertEqual(d["notes"]["above_island"]["sp"], 1)
        self.assertEqual(d["notes"]["with_value"]["ma"], 1)
        self.assertEqual(d["features"][0]["geometry"]["coordinates"][0][0], [-66.1235, 18.2])

    def test_the_newest_shared_year_is_drawn(self):
        econ, outl = made_up(years=("2025", "2026"))
        econ["vars"][0]["years"].pop("2026")
        self.assertEqual(M.assemble(econ, outl)["as_of"], "2025")

    def test_stops_on_a_missing_subject_or_outline(self):
        econ, outl = made_up()
        econ["vars"].pop()
        with self.assertRaises(SystemExit):
            M.assemble(econ, outl)
        econ, outl = made_up()
        outl["features"].pop()
        with self.assertRaises(SystemExit):
            M.assemble(econ, outl)


if __name__ == "__main__":
    unittest.main()
