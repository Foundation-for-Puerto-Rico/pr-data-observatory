"""Scale and everyday units (HANDOFF decision 124, step 4): the "of every 1,000 kWh" ladder and the renewable share against the law on the Energy page,
and the shrinking $100 bills on the Inflation page. Each picture is checked against its data file, and the published page against its generator.

  python -m unittest tests.test_everyday_scale
"""
import importlib.util
import json
import math
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def generator(name):
    spec = importlib.util.spec_from_file_location(f"mp_{name.split('-')[0]}", ROOT / "docs" / "analysis" / name / "make_page.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


EN = generator("energy-2026-11")
IN = generator("inflation-2026-11")
ENERGY = json.loads((ROOT / "site" / "data" / "energy.json").read_text(encoding="utf-8"))
INFL = json.loads((ROOT / "site" / "data" / "inflation.json").read_text(encoding="utf-8"))
EN_PAGE = (ROOT / "site" / "energy.html").read_text(encoding="utf-8")
IN_PAGE = (ROOT / "site" / "inflation.html").read_text(encoding="utf-8")
num = lambda s: float(s.replace("$", "").replace(",", ""))


class Ladder(unittest.TestCase):
    def setUp(self):
        A = ENERGY["annual_gwh"]
        self.year = sorted(A)[-1]
        self.a = A[self.year]
        self.html = EN.ladder(self.a)

    def test_the_page_has_the_ladder_the_generator_makes(self):
        self.assertIn(self.html, EN_PAGE)
        self.assertIn(f"Of every 1,000 kWh made in {self.year}", EN_PAGE)

    def test_each_bar_is_the_end_of_the_bar_above_magnified_10_then_100_times(self):
        tot = sum(self.a.values())
        ren = sum(self.a[k] for k in EN.REN) / tot * 1000
        small = (self.a["hydro"] + self.a["landfill"]) / tot * 1000
        widths = [float(w) for w in re.findall(r'class="en-bar" style="width:([\d.]+)%"', self.html)]
        self.assertEqual(len(widths), 3)
        self.assertAlmostEqual(widths[0], 100, places=1)
        self.assertAlmostEqual(widths[1], ren * 10 / 10, places=1)       # 1,000 kWh fill 100%; the renewables, 10 times larger
        self.assertAlmostEqual(widths[2], small * 100 / 10, places=1)    # water and landfill gas, 100 times larger
        clips = re.findall(r"polygon\(([\d.]+)% 0,100% 0,100% 100%,([\d.]+)% 100%\)", self.html)
        self.assertEqual(len(clips), 2)
        self.assertAlmostEqual(float(clips[0][0]), 100 - ren / 10, places=1)      # the renewables' end of the first bar
        self.assertAlmostEqual(float(clips[0][1]), 100 - widths[1], places=1)
        self.assertAlmostEqual(float(clips[1][0]), 100 - small / 10 * 10, places=1)
        self.assertAlmostEqual(float(clips[1][1]), 100 - widths[2], places=1)

    def test_the_segments_fill_each_bar_and_the_key_adds_up(self):
        for bar in re.findall(r'<div class="en-bar"[^>]*>(.*?)</div>', self.html):
            self.assertAlmostEqual(sum(float(w) for w in re.findall(r"width:([\d.]+)%", bar)), 100, places=1)
        keys = [re.findall(r"<b>([\d.,]+)</b>", k) for k in re.findall(r'<ul class="en-key">(.*?)</ul>', self.html)]
        self.assertEqual([len(k) for k in keys], [4, 4, 2])
        self.assertAlmostEqual(sum(map(num, keys[0])), 1000, delta=0.2)
        self.assertAlmostEqual(sum(map(num, keys[1])), num(keys[0][3]), delta=0.2)   # the renewables of the first key
        self.assertAlmostEqual(sum(map(num, keys[2])), num(keys[1][3]), delta=0.2)   # water and landfill gas of the second
        self.assertEqual(len(re.findall(r'class="en-bar" [^>]*aria-hidden="true"', self.html)), 3)   # the bars are pictures; the key holds the figures

    def test_the_colors_are_those_of_the_charts_above(self):
        js = (ROOT / "site" / "js" / "energy_page.js").read_text(encoding="utf-8")
        fuel = dict(re.findall(r"(\w+): \['(#[0-9A-Fa-f]{6})'", js.split("const FUEL", 1)[1].split("};", 1)[0]))
        self.assertEqual(set(fuel), set(EN.COLOR))
        for k, c in EN.COLOR.items():
            self.assertEqual(c.lower(), fuel[k].lower(), k)


class Law(unittest.TestCase):
    def setUp(self):
        self.svg = EN.law_chart(ENERGY["series"], ENERGY["law"])

    def test_the_page_has_the_chart_the_generator_makes_and_the_note_under_it(self):
        self.assertIn(self.svg, EN_PAGE)
        self.assertLess(EN_PAGE.index('id="enLaw"'), EN_PAGE.index('id="enMixNote"'))

    def test_targets_removed_by_act_1_2025_are_open_and_the_one_in_force_solid(self):
        law = ENERGY["law"]
        old, kept = law["act_17_2019"]["rps"], law["act_1_2025"]["rps"]
        removed = [y for y in old if kept.get(y) != old[y]]
        self.assertEqual(sorted(removed), ["2025", "2040"])
        self.assertEqual(self.svg.count('class="en-tgt-off"'), len(removed))
        self.assertEqual(self.svg.count('class="en-tgt-on"'), len(old) - len(removed))
        for y, v in old.items():
            self.assertIn(f">{v}% · {y}</text>", self.svg)

    def test_the_line_follows_the_monthly_share(self):
        s = ENERGY["series"]
        n = sum(1 for v in s["rps_pct"] if v is not None)
        pts = re.findall(r"[ML]([\d.]+),([\d.]+)", re.search(r'<path d="([^"]+)"', self.svg).group(1))
        self.assertEqual(len(pts), n)
        H, Tp, B = 250, 22, 28
        last = [v for v in s["rps_pct"] if v is not None][-1]
        self.assertAlmostEqual(float(pts[-1][1]), Tp + (1 - last / 100) * (H - Tp - B), places=0)
        self.assertIn(f">{last:,.1f}%</text>", self.svg)


class Bills(unittest.TestCase):
    def setUp(self):
        self.html = IN.bills(INFL)

    def test_the_page_has_the_bills_the_generator_makes(self):
        self.assertIn(self.html, IN_PAGE)

    def test_the_area_of_each_bill_is_what_it_buys(self):
        rows = self.html.split('<div class="in-brow ')[1:]
        self.assertEqual([r.split('"')[0] for r in rows], ["in-pr", "in-us"])
        for key, row in zip(("pr_index", "us_index"), rows):
            a = IN.annual(INFL["monthly"], key)
            cells = re.findall(r'width:([\d.]+)%" aria-hidden="true"></div><b>(\$[\d.,]+)</b><small>(\d{4})</small>', row)
            self.assertEqual([int(c[2]) for c in cells], list(IN.BILL_YEARS))
            self.assertEqual(cells[0][:2], ("100.0", "$100.00"))
            for w, amount, y in cells:
                worth = 100 * a[IN.BILL_YEARS[0]] / a[int(y)]
                self.assertAlmostEqual(num(amount), worth, delta=0.006)
                self.assertAlmostEqual((float(w) / 100) ** 2 * 100, worth, delta=0.25)   # area, not width, in proportion

    def test_annual_averages_use_full_years_only(self):
        M = {"start": "2000-07", "pr_index": [1.0] * 6 + [2.0] * 12 + [3.0] * 3}
        self.assertEqual(IN.annual(M, "pr_index"), {2001: 2.0})


if __name__ == "__main__":
    unittest.main()
