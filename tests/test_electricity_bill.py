"""Tests for electricity_bill.py (what Puerto Rico pays for electricity; docs/electricity-bill.md): the hand-kept tables, the bill formula against the
Energy Bureau's reference bills, the month-by-month factors, and the published file."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import electricity_bill as M  # noqa: E402

OUT = ROOT / "site" / "data" / "electricity_bill.json"


class Tables(unittest.TestCase):
    def setUp(self):
        self.rows = M.factor_rows()
        self.base = M.base_rows()

    def test_every_month_from_may_2019_has_factors_and_overlaps_take_the_later_order(self):
        span, per = M.monthly(self.rows)
        self.assertEqual(span[0], "2019-05")
        self.assertEqual(len(span), len(set(span)))
        june = per[span.index("2020-06")]
        self.assertEqual(june["periodo"], "junio 2020", "the order of 2020-05-30 corrects June 2020")
        sept = per[span.index("2025-09")]
        self.assertEqual(sept["periodo"], "septiembre 2025", "the order of 2025-07-31 corrects September 2025")
        self.assertEqual(per[span.index("2025-08")]["periodo"], "agosto a septiembre 2025")

    def test_period_labels_and_months_agree(self):
        # the label names the months the row covers (the transcription once dropped a no-break space and read 'julio aseptiembre 2019' as July only)
        months = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
        for r in self.rows:
            named = [m for m in months if m in r["periodo"].split()]
            self.assertEqual(months[int(r["desde"][5:]) - 1], named[0], r["periodo"])
            self.assertEqual(months[int(r["hasta"][5:]) - 1], named[-1], r["periodo"])
            self.assertEqual(r["desde"][:4], r["periodo"][-4:], r["periodo"])

    def test_pension_and_provisional_charges_only_from_september_2025_to_june_2026(self):
        for r in self.rows:
            inside = "2025-09" <= r["desde"] <= "2026-06"
            self.assertEqual(r["pension"] > 0, inside, r["periodo"])
            self.assertEqual(r["provisional"] > 0, inside, r["periodo"])

    def test_one_base_rate_for_each_rate_and_month(self):
        span, _ = M.monthly(self.rows)
        for rate in ("GRS", "GSS"):
            for m in span:
                M.base_of(self.base, rate, m)   # raises unless exactly one
        self.assertEqual(M.base_of(self.base, "GRS", "2026-06")["cargo_cliente"], 4.0)
        self.assertEqual(M.base_of(self.base, "GRS", "2026-07")["cargo_cliente"], 8.0)

    def test_the_formula_gives_the_energy_bureaus_reference_bills(self):
        span, per = M.monthly(self.rows)
        for m, rate, kwh, want, order in M.REFERENCE:
            got = M.bill(M.base_of(self.base, rate, m), per[span.index(m)], kwh)
            self.assertAlmostEqual(got, want, delta=0.02, msg=f"{rate} {kwh} kWh {m} (order {order})")

    def test_the_two_blocks_of_the_2019_home_rate(self):
        b = M.base_of(self.base, "GRS", "2020-01")
        zero = {k: 0.0 for k in M.FACTORS}
        self.assertAlmostEqual(M.bill(b, zero, 425), 4 + 425 * 0.04944, places=6)
        self.assertAlmostEqual(M.bill(b, zero, 500), 4 + 425 * 0.04944 + 75 * 0.05564, places=6)

    def test_fos_is_not_billed(self):
        b = M.base_of(self.base, "GRS", "2026-07")
        f = {k: 0.0 for k in M.FACTORS}
        f["fos"] = 0.5
        self.assertAlmostEqual(M.bill(b, f, 100), 8 + 100 * 0.08648, places=6)


@unittest.skipUnless(OUT.exists(), "electricity_bill.json is not built")
class Published(unittest.TestCase):
    def setUp(self):
        self.d = json.loads(OUT.read_text(encoding="utf-8"))

    def test_shape(self):
        d = self.d
        self.assertEqual(d["factors"]["keys"], M.FACTORS)
        self.assertNotIn("fos", d["factors"]["billed"])
        self.assertEqual(len(d["factors"]["months"]), len(d["factors"]["period_of"]))
        for p in d["factors"]["periods"]:
            self.assertEqual(len(p["f"]), len(M.FACTORS))
        n = len(d["eia"]["years"])
        for s, x in d["eia"]["sectors"].items():
            for k, v in x.items():
                self.assertEqual(len(v), n, f"{s}.{k}")
        self.assertEqual(len(d["brent"]["months"]), len(d["brent"]["usd"]))

    def test_eia_averages_are_plausible(self):
        e = self.d["eia"]
        r = e["sectors"]["residential"]
        j = e["years"].index(2025)
        bill = r["revenue_k"][j] * 1000 / r["customers"][j] / 12
        self.assertAlmostEqual(bill, 113.47, delta=0.01)   # EIA tables 12.1 and 12.3, 2025
        self.assertAlmostEqual(r["revenue_k"][j] / r["mwh"][j] * 100, r["cents"][j], delta=0.05)   # the price is revenue over sales


if __name__ == "__main__":
    unittest.main()
