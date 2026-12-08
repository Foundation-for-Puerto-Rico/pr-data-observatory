"""Federal grants that ended with an unpaid balance (unused_funds.json, unused_funds.py, HANDOFF decision 110, step 1): the rule for "ended" and for
"keeps a balance", the programs kept apart, no recipient in the file, sums that agree with each other, and a page whose figures are the file's.
The rebuild from the cache is compared with the published file when the cache is present."""
import html
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import unused_funds as U  # noqa: E402

OUT = ROOT / "site" / "data" / "unused_funds.json"
PAGE = ROOT / "site" / "unused-funds.html"


class Rules(unittest.TestCase):
    def test_the_awards_read(self):
        self.assertEqual(U.FIRST_YEAR, 2020)   # USAspending has outlays from fiscal year 2020
        self.assertIn("97.036", U.EXCLUDE)
        apart = [c for v in U.APART.values() for c in v["listings"]]
        self.assertEqual(len(apart), len(set(apart)))
        for c in ("93.778", "93.558", "66.959", "66.616"):   # Medicaid, TANF (no deadline), and two programs the federal government ended in 2025
            self.assertIn(c, apart)
        for v in U.APART.values():
            self.assertGreater(len(v["why"]), 40)
        self.assertIn("84.010", U.NOTES)                      # Title I stays in the figures, with a note
        self.assertIn("Start Date", U.FIELDS)

    def test_only_awards_that_began_in_the_years_read_are_counted(self):
        # the search also returns older awards that were only amended in those years (the review of 2026-11-19 found one that ended in 2018)
        self.assertTrue(U.in_universe(["10.001", 1.0, 1.0, "2022-09-30", "A", "2019-10-01"]))
        self.assertFalse(U.in_universe(["10.001", 1.0, 1.0, "2022-09-30", "A", "2019-09-30"]))
        self.assertFalse(U.in_universe(["10.001", 1.0, 1.0, "2018-09-30", "A", "2015-01-01"]))
        self.assertFalse(U.in_universe(["10.001", 1.0, 1.0, "2022-09-30", "A", ""]))
        self.assertNotIn("Recipient Name", U.FIELDS)
        self.assertIn("End Date", U.FIELDS)

    def test_cutoff_is_one_year_before_the_read_date(self):
        self.assertEqual(U.cutoff("2026-11-17"), "2025-11-17")
        self.assertEqual(U.cutoff("2028-02-29"), "2027-02-28")

    def test_unpaid_is_never_negative(self):
        self.assertEqual(U.unpaid(100.0, 40.0), 60.0)
        self.assertEqual(U.unpaid(100.0, 140.0), 0.0)
        self.assertEqual(U.unpaid(100.0, -5.0), 100.0)   # a negative outlay is not a payment

    def test_keeps_balance(self):
        self.assertTrue(U.keeps_balance(100_000.0, 90_000.0))      # 10%, $10,000
        self.assertFalse(U.keeps_balance(100_000.0, 96_000.0))     # 4%
        self.assertFalse(U.keeps_balance(10_000.0, 9_100.0))       # 9% but $900
        self.assertFalse(U.keeps_balance(100_000.0, None))         # no outlay reported is not an unpaid balance
        self.assertFalse(U.keeps_balance(0.0, 0.0))

    def test_summarise(self):
        awards = [["10.001", 100_000.0, 20_000.0, "2024-01-31", "A", "2021-01-01"],   # ended, keeps a balance
                  ["10.001", 100_000.0, 99_000.0, "2024-01-31", "A", "2021-01-01"],   # ended, paid
                  ["10.002", 50_000.0, None, "2023-06-30", "B", "2021-01-01"],        # ended, no outlay reported
                  ["10.003", 70_000.0, 0.0, "2026-06-30", "B", "2021-01-01"],         # not ended
                  ["10.004", 70_000.0, 0.0, "", "B", "2021-01-01"]]                   # no end date
        s, kept = U.summarise(awards, "2025-11-17")
        self.assertEqual((s["awards"], s["ended"], s["no_outlay"], s["with_balance"]), (5, 3, 1, 1))
        self.assertEqual((s["ended_paid"], s["ended_unpaid"], s["with_balance_unpaid"], s["no_outlay_obligated"]), (119_000, 81_000, 80_000, 50_000))
        self.assertEqual([a[0] for a in kept], ["10.001"])

    def test_the_last_final_year(self):
        from datetime import date
        self.assertEqual(U.last_final_year(date(2026, 11, 14)), 2025)
        self.assertEqual(U.last_final_year(date(2026, 11, 15)), 2026)


@unittest.skipUnless(OUT.exists(), "unused_funds.json is not built")
class Published(unittest.TestCase):
    def setUp(self):
        self.d = json.loads(OUT.read_text(encoding="utf-8"))

    def test_shape(self):
        d = self.d
        self.assertEqual(d["years"][0], 2020)
        self.assertEqual(d["years"], list(range(d["years"][0], d["years"][-1] + 1)))
        self.assertEqual(d["ended_before"], U.cutoff(d["read"]))
        self.assertEqual(set(d["apart"]), set(U.APART))
        self.assertGreater(d["totals"]["older_left_out"], 0)
        self.assertTrue(all(y >= d["years"][0] - 1 for y, _n, _u in d["end_years"]), "no grant of the years read ended before they began")
        self.assertEqual(sum(r[1] for r in d["no_outlay"]), d["totals"]["no_outlay"])
        self.assertLessEqual(abs(sum(r[2] for r in d["no_outlay"]) - d["totals"]["no_outlay_obligated"]), len(d["no_outlay"]))
        for r in d["listings"]:
            self.assertEqual(len(r), 6)
            self.assertTrue(r[1], f"{r[0]} has no name")

    def test_no_recipient_and_no_award_is_in_the_file(self):
        text = OUT.read_text(encoding="utf-8").lower()
        for word in ("recipient", "award id", "uei", "duns"):
            self.assertNotIn(word, text.replace("no recipient", ""))

    def test_the_three_breakdowns_add_up_to_the_totals(self):
        d, t = self.d, self.d["totals"]
        for name, n, usd in (("agencies", 1, 3), ("listings", 3, 5), ("end_years", 1, 2)):
            self.assertEqual(sum(r[n] for r in d[name]), t["with_balance"], name)
            self.assertLessEqual(abs(sum(r[usd] for r in d[name]) - t["with_balance_unpaid"]), len(d[name]), name)
        self.assertLessEqual(abs(sum(r[2] for r in d["agencies"]) - t["with_balance_obligated"]), len(d["agencies"]))

    def test_the_programs_kept_apart_and_left_out_are_in_no_breakdown(self):
        codes = {r[0] for r in self.d["listings"]}
        self.assertFalse(codes & ({c for v in U.APART.values() for c in v["listings"]} | set(U.EXCLUDE)))

    def test_orders_of_magnitude(self):
        t = self.d["totals"]
        self.assertGreaterEqual(t["awards"], t["ended"])
        self.assertGreaterEqual(t["ended"], t["with_balance"] + t["no_outlay"])
        self.assertGreaterEqual(t["ended_obligated"], t["ended_paid"])
        self.assertGreaterEqual(t["ended_unpaid"], t["with_balance_unpaid"])
        self.assertGreater(t["with_balance_obligated"], t["with_balance_unpaid"])
        for r in self.d["listings"]:
            self.assertGreaterEqual(r[4] + 1, r[5], r[0])
            self.assertGreaterEqual(r[5], U.MIN_USD, r[0])

    def test_every_program_is_read(self):
        # no program is singled out: the workforce listings are lines like any other, and many agencies and programs are present
        self.assertGreater(len({r[0] for r in self.d["listings"]}), 100)
        self.assertGreater(len(self.d["agencies"]), 8)

    def test_the_file_is_what_the_cache_gives(self):
        if not (U.CACHE / "index.json").exists():
            self.skipTest("no cache of the awards")
        self.assertEqual(U.build(check=True), 0)


@unittest.skipUnless(OUT.exists() and PAGE.exists(), "the page is not built")
class Page(unittest.TestCase):
    def setUp(self):
        self.d = json.loads(OUT.read_text(encoding="utf-8"))
        self.html = PAGE.read_text(encoding="utf-8")

    def test_the_page_is_in_review_and_not_indexed(self):
        self.assertIn('<meta name="robots" content="noindex, nofollow">', self.html)
        self.assertIn("data-ka-note", self.html)
        self.assertIn('data-ka="unusedfunds"', self.html)
        item = next(i for i in json.loads((ROOT / "knowledge_src" / "items.json").read_text(encoding="utf-8"))["items"] if i["id"] == "unusedfunds")
        self.assertEqual((item["status"], item.get("review"), item.get("ai"), item["reviewer"]), ("published", True, True, ["compliance"]))

    def test_the_page_quotes_the_file(self):
        t = self.d["totals"]
        lede = re.search(r'<p class="lede">(.*?)</p>', self.html, re.S).group(1)
        for v in (f"{t['awards']:,}", f"{t['ended']:,}", f"{t['with_balance']:,}", f"${t['with_balance_unpaid'] / 1e9:.2f} billion", f"${t['with_balance_obligated'] / 1e9:.2f} billion"):
            self.assertIn(v, lede)
        self.assertIn("is not money lost", lede)
        self.assertNotIn("money at risk of not being used", self.html)   # the review of 2026-11-19: a balance not paid out is not money at risk
        self.assertNotIn("clearest sign", self.html)
        self.assertNotIn("returned and unused", self.html.lower())

    def test_every_program_line_and_agency_is_on_the_page(self):
        rows = re.findall(r'<td class="uf-code" data-t="skip">([0-9.?]+)</td>', self.html)
        self.assertEqual(rows, [r[0] for r in self.d["listings"]])
        self.assertEqual(len(re.findall(r"<tr><th scope=\"row\">", self.html)), len(self.d["agencies"]))

    def test_the_page_names_no_recipient_and_calls_nothing_lost(self):
        text = re.sub(r"<[^>]+>", " ", self.html)
        self.assertNotRegex(text, r"(?i)\bfunds? (was|were) lost\b|\blost (funds|money)\b")
        for name in ("Departamento de", "Department of Education of Puerto Rico", "Municipality of", "Municipio de"):
            self.assertNotIn(name, text)   # federal agencies are named in English in the page source; no Puerto Rico body is named

    def test_the_method_gives_the_read_date_and_the_cutoff_each_by_name(self):
        d = self.d
        months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
        fmt = lambda s: f"{months[int(s[5:7]) - 1]} {int(s[8:10])}, {s[:4]}"
        self.assertIn(f"The data were read on {fmt(d['read'])}, and a grant counts as ended when its end date is before {fmt(d['ended_before'])}", self.html)
        self.assertIn("90 days for grants made before November 12, 2020", self.html)
        for c in d["notes"]:
            self.assertRegex(self.html, rf'<td class="uf-code" data-t="skip">{re.escape(c)}</td><th scope="row" data-t="skip" lang="en">[^<]* †</th>')

    def test_medicaid_is_apart(self):
        self.assertEqual(len(re.findall(r'<tr class="uf-apart">', self.html)), len(self.d["apart"]))
        self.assertEqual(len(re.findall(r'<tr class="uf-blank">', self.html)), len(self.d["no_outlay"]))
        m = self.d["apart"]["medicaid"]
        self.assertIn(f">{m['with_balance_unpaid'] / 1e6:,.1f}<", self.html)
        for sec in ("agencies", "programs", "years"):   # it is in none of the unpaid-balance tables (the audit findings section lists every program)
            self.assertNotIn(">93.778<", re.search(rf'<section class="block" id="{sec}">(.*?)</section>', self.html, re.S).group(1))

    def test_spanish(self):
        es = json.loads((ROOT / "i18n_src" / "es" / "unused_funds.json").read_text(encoding="utf-8"))
        self.assertEqual(es["Federal grants: balances, reductions and audit findings"], "Subvenciones federales: saldos, reducciones y hallazgos de auditoría")
        for k, v in es.items():
            if k != "_about":
                self.assertTrue(v and v != k or k in ("Medicaid",), k[:60])


@unittest.skipUnless(OUT.exists() and PAGE.exists(), "the page is not built")
class Pictures(unittest.TestCase):
    """The page's first pictures (decision 124, step 3), drawn by make_page.py with no script: the agency blocks of section 1 and the program circles with
    named corners of section 2. Their figures are recomputed here from unused_funds.json."""

    @classmethod
    def setUpClass(cls):
        cls.d = json.loads(OUT.read_text(encoding="utf-8"))
        cls.html = PAGE.read_text(encoding="utf-8")
        cls.es = json.loads((ROOT / "i18n_src" / "es" / "unused_funds.json").read_text(encoding="utf-8"))
        cls.tree = re.search(r'<div class="uf-tree" id="ufTree">(.*?)</div></div>\s*</figure>', cls.html, re.S).group(1)
        cls.svg = re.search(r'<svg class="uf-bubbles" id="ufBubbles"(.*?)</svg>', cls.html, re.S).group(1)

    def test_the_blocks_are_in_proportion_to_the_dollars_and_fill_the_box(self):
        tiles = [(*map(float, m.group(1, 2, 3, 4)), int(m.group(5)), int(m.group(6)), float(m.group(7))) for m in re.finditer(
            r'<div class="uf-tile" style="left:([\d.]+)%;top:([\d.]+)%;width:([\d.]+)%;height:([\d.]+)%" data-o="(\d+)" data-u="(\d+)"><span class="uf-np" style="height:([\d.]+)%">', self.tree)]
        t = self.d["totals"]
        self.assertGreaterEqual(len(tiles), 3)
        self.assertEqual(sum(x[4] for x in tiles), sum(r[2] for r in self.d["agencies"]))
        self.assertEqual(sum(x[5] for x in tiles), sum(r[3] for r in self.d["agencies"]))
        self.assertLessEqual(abs(sum(x[4] for x in tiles) - t["with_balance_obligated"]), len(self.d["agencies"]))
        self.assertAlmostEqual(sum(w * h for _, _, w, h, *_ in tiles), 100 * 100, delta=5)   # the blocks fill the box
        for x, y, w, h, o, u, np in tiles:
            self.assertAlmostEqual(w * h / 10000, o / t["with_balance_obligated"], delta=0.002)   # area = share of the dollars obligated
            self.assertAlmostEqual(np, 100 * u / o, delta=0.01)                                  # the foot's height = the share not paid out, so its area is the dollars
            self.assertTrue(-0.01 <= x and x + w <= 100.01 and -0.01 <= y and y + h <= 100.01)
        for i, a in enumerate(tiles):   # no two blocks overlap
            for b in tiles[i + 1:]:
                ox = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
                oy = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
                self.assertFalse(ox > 0.02 and oy > 0.02, (a, b))

    def test_the_small_agencies_share_one_block_and_the_table_gives_each(self):
        tot = sum(r[2] for r in self.d["agencies"])
        small = [r for r in self.d["agencies"] if r[2] < 0.03 * tot]
        self.assertEqual(self.tree.count('class="uf-tile"'), len(self.d["agencies"]) - len(small) + (1 if small else 0))
        if small:
            self.assertIn(f'<span>Other federal agencies</span> <span data-t="skip">({len(small)})</span>', self.tree)
        self.assertIn(f"The {len(small)} agencies with less than 3% of the dollars are together in one block", self.html)

    def test_one_circle_per_program_and_area_in_proportion_to_the_dollars_not_paid_out(self):
        L = self.d["listings"]
        dots = [(float(m.group(1)), float(m.group(2)), float(m.group(3)), int(m.group(4)), int(m.group(5)), m.group(6)) for m in re.finditer(
            r'<circle cx="([\d.]+)" cy="([\d.]+)" r="([\d.]+)" class="uf-dot" data-n="(\d+)" data-u="(\d+)"><title data-t="skip">([^<]*)</title></circle>', self.svg)]
        self.assertEqual(len(dots), len({(r[4], r[5]) for r in L}))   # programs with the same two values share one circle
        self.assertEqual(sum(x[3] for x in dots), len(L))
        self.assertEqual(sum(x[4] for x in dots), sum(r[5] for r in L))
        titles = " ; ".join(x[5] for x in dots)
        for r in L:
            self.assertIn(f"{r[0]} ", titles)
        umax = max(x[4] for x in dots)
        for cx, cy, r, n, u, _ in dots:
            self.assertAlmostEqual(r, max(2.5, 24 * (u / umax) ** 0.5), delta=0.06)
        small = sum(1 for x in dots if x[4] < umax * (2.5 / 24) ** 2)
        self.assertIn(f"The {small} programs with less than", self.html)

    def test_the_circles_are_placed_by_the_order_of_the_amount_and_by_the_share(self):
        L = self.d["listings"]
        pos = {}
        for m in re.finditer(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="[\d.]+" class="uf-dot" data-n="\d+" data-u="\d+"><title data-t="skip">([0-9.]+) ', self.svg):
            pos[m.group(3)] = (float(m.group(1)), float(m.group(2)))
        by_o = sorted((r[4], pos[r[0]][0]) for r in L if r[0] in pos)
        self.assertTrue(all(a[1] <= b[1] + 0.05 for a, b in zip(by_o, by_o[1:])), "across = in order of the amount obligated")
        by_s = sorted((r[5] / r[4], -pos[r[0]][1]) for r in L if r[0] in pos)
        self.assertTrue(all(a[1] <= b[1] + 0.05 for a, b in zip(by_s, by_s[1:])), "up = the share not paid out")
        ticks = re.findall(r'class="tick" data-t="skip">(\$[^<]+)</text>', self.svg)
        o = sorted(r[4] for r in L)
        med = (o[(len(o) - 1) // 2] + o[len(o) // 2]) / 2
        money = lambda v: f"${v:,.0f}" if v < 1e6 else f"${v / 1e6:,.1f} M"
        self.assertEqual(ticks, [money(o[0]), money(med), money(o[-1])])   # the lowest, the median and the highest

    def test_the_corners_count_the_programs_on_each_side_of_the_medians(self):
        L = self.d["listings"]
        o, sh = [r[4] for r in L], [r[5] / r[4] for r in L]
        med = lambda v: (sorted(v)[(len(v) - 1) // 2] + sorted(v)[len(v) // 2]) / 2
        mo, ms = med(o), med(sh)
        got = dict(re.findall(r'class="corner">([^<]+?) <tspan data-t="skip">(\d+)</tspan>', self.svg))
        want = {
            "Less obligated, larger share not paid out:": sum(1 for a, b in zip(o, sh) if a <= mo and b > ms),
            "More obligated, larger share not paid out:": sum(1 for a, b in zip(o, sh) if a > mo and b > ms),
            "Less obligated, smaller share not paid out:": sum(1 for a, b in zip(o, sh) if a <= mo and b <= ms),
            "More obligated, smaller share not paid out:": sum(1 for a, b in zip(o, sh) if a > mo and b <= ms)}
        self.assertEqual({k: int(v) for k, v in got.items()}, want)
        self.assertEqual(sum(want.values()), len(L))
        for k in want:
            self.assertTrue(self.es[k].endswith(":") and "sin desembolsar" in self.es[k], k)

    def test_the_words_of_the_pictures(self):
        # a balance not paid out is not money returned, unused, lost or at risk (decision 111, rule UF0 of the review): not in English, not in Spanish
        figs = re.findall(r'<p class="pm-p">[^\n]*</p>\n    <figure class="card pm-chart uf-fig">.*?</figure>', self.html, re.S)
        self.assertEqual(len(figs), 2)
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<title data-t=\"skip\">[^<]*</title>", "", f))) for f in figs)   # the hover text holds the federal program names, as written
        es = " ".join(v for k, v in self.es.items() if k != "_about" and " ".join(k.split()) in " ".join(text.split()))
        self.assertIn("sin desembolsar", es)
        self.assertNotRegex(text, r"(?i)\breturned\b|\bunused\b|\bat risk\b|\blost\b|\bwasted\b|\bleft over\b|\bsurplus\b")
        self.assertNotRegex(es, r"(?i)devuelt|sin usar|en riesgo|perdid|desperdici|sobrante")
        self.assertIn("Inspired by The Billion Dollar Gram", (ROOT / "docs" / "analysis" / "unused-funds-2026-11" / "make_page.py").read_text(encoding="utf-8"))

    def test_the_spanish_of_sections_5_to_10_loads_after_the_first_screen(self):
        late = ["taken", "findings", "rebuilt", "limits", "method", "sources"]
        for sec in late:
            self.assertIn(f'<section class="block" id="{sec}" data-t-wait>', self.html)
        for sec in ("now", "agencies", "programs", "years", "apart"):
            self.assertNotRegex(self.html, rf'id="{sec}"[^>]*data-t-wait')
        self.assertIn('<script src="js/unused_funds.js?v=', self.html)
        self.assertIn("I18N.load('after')", (ROOT / "site" / "js" / "unused_funds.js").read_text(encoding="utf-8"))
        pages = json.loads((ROOT / "i18n_src" / "pages.json").read_text(encoding="utf-8"))["pages"]["unusedfunds"]
        self.assertEqual(pages["modules"]["after"]["html"], late)
        self.assertIn("unused_funds.js", pages["scripts"])
        route = json.loads((ROOT / "dictionary_src" / "routes.json").read_text(encoding="utf-8"))["routes"]["unusedfunds"]
        self.assertEqual(route["deferred"], ["i18n/es.unusedfunds.after.js"])
        self.assertIn(".block[data-t-wait] > * { visibility:hidden; }", (ROOT / "site" / "css" / "unused_funds.css").read_text(encoding="utf-8"))
        first, after = ((ROOT / "site" / "i18n" / f"es.unusedfunds{x}.js").read_text(encoding="utf-8") for x in ("", ".after"))
        self.assertIn("Sources and licenses", after)       # a heading of section 10
        self.assertNotIn('"Sources and licenses"', first)
        self.assertIn("Not paid out on record", first)     # the pictures' words come with the first screen


REBUILT = ROOT / "docs" / "analysis" / "unused-funds-2026-11" / "awards_rebuilt.json"


@unittest.skipUnless(REBUILT.exists() and PAGE.exists(), "the rebuilt grants are not built")
class Rebuilt(unittest.TestCase):
    """Five grants rebuilt from the first commitment to the last payment on record (decision 112, step 4; rebuild_awards.py)."""

    @classmethod
    def setUpClass(cls):
        import importlib.util
        spec = importlib.util.spec_from_file_location("rebuild_awards", REBUILT.with_name("rebuild_awards.py"))
        cls.R = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.R)
        cls.doc = json.loads(REBUILT.read_text(encoding="utf-8"))
        cls.page = PAGE.read_text(encoding="utf-8")

    def test_payments_by_year_are_the_last_month_of_each_year_summed_over_account_lines(self):
        f = lambda y, m, line, v: {"reporting_fiscal_year": y, "reporting_fiscal_month": m, "federal_account": line, "gross_outlay_amount": v}
        rows = [f(2022, 6, "a", 10.0), f(2022, 12, "a", 30.0), f(2022, 12, "b", 5.0), f(2023, 3, "a", 7.0), f(2023, 9, "a", 4.0), f(2021, 9, "a", None)]
        self.assertEqual(self.R.by_year(rows), [[2021, 9, 0.0], [2022, 12, 35.0], [2023, 9, 4.0]])
        self.assertEqual(self.R.fiscal_year("2023-09-30"), 2023)
        self.assertEqual(self.R.fiscal_year("2023-10-01"), 2024)

    def test_five_grants_of_five_programs_outside_the_programs_kept_apart(self):
        g = self.doc["grants"]
        self.assertEqual(len(g), 5)
        self.assertEqual(len({"/".join(x["listings"]) for x in g}), 5)
        for x in g:
            self.assertFalse(set(x["listings"]) & self.R.LEFT_OUT)
            self.assertLess(x["end"], self.doc["ended_before"])
        balances = [x["obligated"] - x["paid"] for x in g]
        self.assertEqual(balances, sorted(balances, reverse=True))

    def test_each_grant_adds_up(self):
        for x in self.doc["grants"]:
            self.assertAlmostEqual(sum(y[2] for y in x["paid_by_year"]), x["paid"], delta=1)
            self.assertAlmostEqual(sum(c[2] for c in x["changes"]), x["obligated"], delta=1)
            self.assertAlmostEqual(sum(y[2] for y in x["paid_by_year"] if y[0] > x["end_fiscal_year"]), x["paid_after_end_year"], delta=1)
            self.assertGreaterEqual(x["highest"], x["obligated"])

    def test_no_recipient_and_no_grant_number(self):
        text = REBUILT.read_text(encoding="utf-8").lower().replace("no recipient", "").replace("the recipient is not read", "")
        for word in ("recipient", "award id", "uei", "duns", "fain", "asst_", "generated"):
            self.assertNotIn(word, text)

    def test_the_file_is_what_the_cache_gives(self):
        if not (self.R.CACHE / "index.json").exists():
            self.skipTest("no cache of the rebuilt grants")
        self.assertEqual(self.R.build(check=True), 0)

    def test_the_page_quotes_the_file_and_draws_no_indicator(self):
        sec = self.page[self.page.index('id="rebuilt"'):self.page.index('id="limits"')]
        self.assertEqual(sec.count('class="card uf-rb"'), 5)
        for x in self.doc["grants"]:
            self.assertIn(f"Obligated: ${x['obligated'] / 1e6:,.1f} million. Paid out on record: ${x['paid'] / 1e6:,.1f} million", sec)
            for y in x["paid_by_year"]:
                if y[2]:
                    self.assertIn(f">{y[2] / 1e6:,.1f}<", sec)
        # the conclusion of the five grants opens the page (review of 2026-12-01): it is in the hero, before the figures of section 1
        hero = self.page[:self.page.index('id="agencies"')]
        self.assertIn("The page builds no indicator from these balances", hero)
        self.assertIn('href="#rebuilt"', hero)
        # a note translates only when its text stands alone beside the bold label: a link in the same element left it in English (found live, 2026-12-01)
        note = re.search(r'<div class="note caution"><b>What a closer look showed\.</b>(.*?)</div>', hero, re.S).group(1)
        self.assertNotIn("<a ", note)
        self.assertIn("What it would take to know its real status:", sec)
        self.assertEqual(sec.count("What it would take to know its real status:"), 5)

        low = re.sub(r"<[^>]+>", " ", sec).lower()
        for word in ("returned", "lost", "at risk", "wasted", "failed", "unused"):
            self.assertNotIn(word, low)
        es = json.loads((ROOT / "i18n_src" / "es" / "unused_funds.json").read_text(encoding="utf-8"))
        for k, v in es.items():
            if "rebuilt" in k or "on record:" in k or "The record shows payments" in k:
                self.assertNotEqual(k, v)

    def test_the_share_in_the_lead_paragraph_is_the_balance_over_the_amount_committed(self):
        """The lead paragraph once said 2% for 32%: a later loop reused the variable. The share is computed here from the data file."""
        d = json.loads((ROOT / "site" / "data" / "unused_funds.json").read_text(encoding="utf-8"))["totals"]
        share = round(100 * d["with_balance_unpaid"] / d["with_balance_obligated"])
        lede = re.search(r'<p class="lede">(.*?)</p>', self.page, re.S).group(1)
        self.assertIn(f"billion obligated to them ({share}%)", lede)
        self.assertGreater(share, 10)

    def test_the_review_of_december_2026(self):
        d = json.loads((ROOT / "site" / "data" / "unused_funds.json").read_text(encoding="utf-8"))
        self.assertEqual(d["apart"]["chip"]["listings"], ["93.767"])   # CHIP apart, as Medicaid
        self.assertNotIn("93.767", [r[0] for r in d["listings"]])
        tb = json.loads((ROOT / "site" / "data" / "taken_back.json").read_text(encoding="utf-8"))
        self.assertEqual(tb["apart"]["reallocated"]["listings"][0][0], "10.557")   # WIC: recovered and reallocated each year by rule
        self.assertNotIn("10.557", [r[0] for r in tb["listings"]])
        # the federal row: the Department of Energy, and from the review of 2026-12-04 the public health grants lowered after March 2025
        self.assertEqual(sorted(r[0] for r in tb["apart"]["federal"]["listings"]), ["81.254", "93.268", "93.323"])
        self.assertIn("Two decisions of 2025.", self.page)
        self.assertIn("Puerto Rico was not one of them", self.page)
        # the words of the review of 2026-12-04: obligated and not paid out for the federal side
        for gone in ("amount committed", "unpaid balance", ">Unpaid (", "Committed: $"):
            self.assertNotIn(gone, self.page, gone)
        es = json.loads((ROOT / "i18n_src" / "es" / "unused_funds.json").read_text(encoding="utf-8"))
        spanish = " ".join(v for k, v in es.items() if k != "_about" and isinstance(v, str))
        for gone in ("vencid", "vencieron", "sin pagar", "receptor", "monto comprometido"):
            self.assertNotIn(gone, spanish, gone)
        self.assertIn("Not paid out, share of obligated", self.page)
        self.assertIn("Frequent is not the same as serious", self.page)
        # a Spanish sentence names the requirements in Spanish (found live on 2026-12-04: they were in English)
        for k, v in es.items():
            if k.startswith("Every finding names the rule"):
                self.assertIn("Informes es el más común", v)
                self.assertIn("se concentran en costos permitidos", v)
                self.assertNotIn("Reporting", v)
                self.assertNotIn("Allowable", v)
        # the dictionary's own titles of the two datasets use the same words (they show in the foot of the page)
        ds = (ROOT / "dictionary_src" / "datasets.json").read_text(encoding="utf-8")
        for gone in ("vencieron con un saldo", "saldo sin pagar", "an unpaid balance"):
            self.assertNotIn(gone, ds, gone)
        self.assertNotIn("the less likely its balance will still be paid", self.page)
        self.assertIn("is a sign, not a confirmation", self.page)
        self.assertIn("$1,000,000 for fiscal years that begin on or after October 1, 2024", self.page)
        self.assertNotIn(">Accepted late<", self.page)

    def test_the_matched_reductions_were_checked_and_the_page_gives_the_result(self):
        mc = json.loads((ROOT / "docs" / "analysis" / "unused-funds-2026-11" / "moves_check.json").read_text(encoding="utf-8"))
        tb = json.loads((ROOT / "site" / "data" / "taken_back.json").read_text(encoding="utf-8"))["read_counts"]
        self.assertEqual((mc["pairs"], mc["usd"]), (tb["moves"], tb["moved"]))
        self.assertLessEqual(mc["same_recipient"], mc["checked"])
        self.assertLessEqual(mc["checked_usd"], mc["usd"])
        self.assertEqual(set(mc) & {"recipient", "recipients", "awards", "uei"}, set(), "counts only")
        self.assertIn(f"the page checked the {mc['checked']} largest", self.page)
        self.assertIn(f"The remaining {mc['pairs'] - mc['checked']} were not checked", self.page)
        for here in (">Filed late<", "By type of compliance requirement", ">Municipio governments<", ">Other local bodies<", "How late is measured."):
            self.assertIn(here, self.page, here)
        self.assertNotIn("of the program, audit years from", self.page)
        self.assertNotIn("number of findings, audit years from", self.page)


if __name__ == "__main__":
    unittest.main()
