"""Tests for tract_layers.py (census tracts as a map layer; docs/tract-layers.md): the published file is what its inputs give, every value is the one
acs_tract.json publishes, the "less reliable" flags follow the 30% rule, and the two housing switches of decision 136 are wired on both pages."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tract_layers as M  # noqa: E402

DATA = ROOT / "site" / "data"
SITE = ROOT / "site"


def layer():
    return json.loads((DATA / "tract_layers.geojson").read_text(encoding="utf-8"))


class TestTractLayers(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fc = layer()
        cls.props = [f["properties"] for f in cls.fc["features"]]
        cls.acs = json.loads((DATA / "acs_tract.json").read_text(encoding="utf-8"))

    def test_the_published_file_is_what_the_inputs_give(self):
        self.assertEqual(M.build(check=True), 0)

    def test_one_feature_per_tract_outline_and_no_tract_twice(self):
        ids = [p["g"] for p in self.props]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), M.FLOOR)
        self.assertEqual(self.fc["notes"]["tracts"], len(ids))
        outlines = json.loads((DATA / "geo" / "tracts.geojson").read_text(encoding="utf-8"))["features"]
        self.assertEqual(set(ids), {f["properties"]["GEOID"] for f in outlines})

    def test_every_value_is_the_one_acs_tract_publishes_for_the_newest_window(self):
        window = str(max(self.acs["windows"]))
        self.assertEqual(self.fc["notes"]["window"], self.acs["notes"]["windows"][-1])
        row = {g: i for i, g in enumerate(self.acs["geo"]["ids"])}
        var = {v["key"]: v for v in self.acs["vars"]}
        checked = 0
        for p in self.props:
            i = row[p["g"]]
            self.assertEqual(p["hh"], var["households"]["years"][window][i])
            for name, (key, dec) in M.MEASURES.items():
                v = var[key]["years"][window][i]
                self.assertEqual(p[name], None if v is None else round(v, dec), (p["g"], name))
                checked += v is not None
        self.assertGreater(checked, 1800)

    def test_the_less_reliable_flag_is_a_margin_above_30_percent_of_the_estimate(self):
        window = str(max(self.acs["windows"]))
        row = {g: i for i, g in enumerate(self.acs["geo"]["ids"])}
        var = {v["key"]: v for v in self.acs["vars"]}
        flagged = plain = 0
        for p in self.props:
            for name, (key, _) in M.MEASURES.items():   # the rule of site/js/core/reliability.js (isUnreliable), on the published estimate and margin, before rounding
                v, m = var[key]["years"][window][row[p["g"]]], var[key]["moe"][window][row[p["g"]]]
                want = v is not None and m is not None and m > 0 and (v == 0 or m / abs(v) > M.UNRELIABLE)
                self.assertEqual(bool(p.get(name + "_u")), want, (p["g"], name))
                flagged += want
                plain += not want
        self.assertGreater(flagged, 0)
        self.assertGreater(plain, 0)
        n = self.fc["notes"]
        for name in M.MEASURES:
            self.assertEqual(n["less_reliable"][name], sum(1 for p in self.props if p.get(name + "_u")))
            self.assertEqual(n["with_value"][name], sum(1 for p in self.props if p[name] is not None))

    def test_a_missing_measure_or_too_few_outlines_stops_the_build(self):
        old = dict(M.MEASURES)
        try:
            M.MEASURES["zz"] = ("no_such_variable", 1)
            with self.assertRaises(SystemExit):
                M.assemble()
        finally:
            M.MEASURES.clear()
            M.MEASURES.update(old)
        floor = M.FLOOR
        try:
            M.FLOOR = 10 ** 6
            with self.assertRaises(SystemExit):
                M.assemble()
        finally:
            M.FLOOR = floor

    def test_the_file_states_its_window_and_date(self):
        self.assertRegex(self.fc["notes"]["window"], r"^\d{4}-\d{4}$")
        self.assertEqual(self.fc["vintage"], self.fc["notes"]["window"][-4:])
        self.assertEqual(self.fc["as_of"], self.fc["vintage"])


class TestHousingSwitches(unittest.TestCase):
    """Decision 136, H1 and H2: both switches are in both pages, start off, and the legend's classes cover the values of the file."""

    def test_both_switches_are_in_both_pages_and_start_off(self):
        for page in ("index.html", "3d.html"):
            html = (SITE / page).read_text(encoding="utf-8")
            for i in ("lyHomes", "lyHhSize"):
                self.assertEqual(html.count(f'<input type="checkbox" id="{i}">'), 1, f"{page}: {i} once, not checked")

    def test_the_layers_read_the_files_and_properties_that_exist(self):
        js = (SITE / "js" / "core" / "facilities.js").read_text(encoding="utf-8")
        homes = re.search(r"homes: \{ id: 'lyHomes', file: 'hex_grid\.geojson'.*?area: \{ prop: 'h', breaks: \[([\d, ]+)\]", js, re.S)
        self.assertTrue(homes)
        grid = re.search(r"\{ prop: 'h', breaks: \[([\d, ]+)\], colors: (\[[^\]]+\]).*?title: TK\('Housing units per km² \(2020 Census\)'\) \},", js)
        self.assertEqual(homes.group(1), grid.group(1), "the Homes switch keeps the classes of the hexagon grid's Housing units measure")
        block = js[js.index("hhsize: { id: 'lyHhSize', file: 'tract_layers.geojson'"):]
        block = block[:block.index("source:")]
        props = re.findall(r"\{ prop: '(\w+)', d: (\d), breaks: \[([\d., ]+)\]", block)
        self.assertEqual([p[0] for p in props], list(M.MEASURES))
        feats = [f["properties"] for f in layer()["features"]]
        for name, dec, breaks in props:
            self.assertEqual(int(dec), M.MEASURES[name][1])
            b = [float(x) for x in breaks.split(",")]
            self.assertEqual(b, sorted(b))
            vals = [p[name] for p in feats if p[name] is not None]
            for lo, hi in zip([float("-inf")] + b, b + [float("inf")]):   # no empty class: every color of the legend is on the map
                self.assertTrue(any(lo <= v < hi for v in vals), (name, lo, hi))


if __name__ == "__main__":
    unittest.main()
