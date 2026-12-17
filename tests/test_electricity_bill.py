"""Tests for electricity_orders.py and electricity_bill.py (what Puerto Rico pays for electricity; docs/electricity-bill.md): the factors read from the
Energy Bureau's orders, the bill formula against the Bureau's reference bills, the month-by-month factors, and the published file."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import electricity_bill as M  # noqa: E402
import electricity_orders as O  # noqa: E402

OUT = ROOT / "site" / "data" / "electricity_bill.json"


class Tables(unittest.TestCase):
    def setUp(self):
        self.orders = M.order_rows()
        self.span, self.periods, self.of = M.monthly(self.orders)
        self.base = M.base_rows()

    def at(self, month):
        return self.periods[self.of[self.span.index(month)]]

    def test_every_month_from_may_2019_has_factors_and_a_later_order_wins(self):
        self.assertEqual(self.span[0], "2019-05")
        self.assertEqual(self.span, M.months("2019-05", self.span[-1]))
        self.assertIn(self.span[-1][5:], ("03", "06", "09", "12"), "the newest order sets its factors to the end of the quarter")
        self.assertEqual(self.at("2020-06")["order"], "2020-05-30", "the order of 2020-05-30 corrects June 2020")
        self.assertNotEqual(self.at("2020-05")["fca"], self.at("2020-06")["fca"])
        self.assertEqual(self.at("2025-08")["ppca"], 0.041660, "the order of 2025-07-31 corrects the purchased power factor of 2025-07-16")
        self.assertEqual(self.at("2025-08")["fca"], 0.102718, "and leaves its fuel factor")

    def test_the_yearly_factors_stay_until_the_next_yearly_order(self):
        for m in ("2025-07", "2025-12", "2026-06"):
            self.assertEqual((self.at(m)["cilta"], self.at(m)["ee"]), (0.004417, 0.000853), m)
        self.assertEqual(self.at("2026-07")["cilta"], 0.007386)

    def test_pension_and_provisional_charges_only_from_september_2025_to_june_2026(self):
        for m in self.span:
            inside = "2025-09" <= m <= "2026-06"
            self.assertEqual(self.at(m)["pension"] > 0, inside, m)
            self.assertEqual(self.at(m)["provisional"] > 0, inside, m)

    def test_the_refund_only_from_july_2019_to_june_2020(self):
        for m in self.span:
            self.assertEqual(self.at(m)["tup"], -0.007771 if "2019-07" <= m <= "2020-06" else 0, m)
        b = M.base_of(self.base, "GRS", "2020-01")
        self.assertAlmostEqual(M.bill(b, self.at("2020-01"), 800) - M.bill(b, {**self.at("2020-01"), "tup": 0.0}, 800), -800 * 0.007771, places=6)

    def test_the_efficiency_charge_starts_in_july_2024(self):
        """The order of 2019-09-27 set one that was never charged (NOT_APPLIED)."""
        self.assertEqual([m for m in self.span if self.at(m)["ee"]][0], "2024-07")

    def test_a_month_no_order_covers_stops_the_build(self):
        with self.assertRaises(SystemExit):
            M.monthly([{"orden": "2026-09-30", "desde": "2026-10", "hasta": "", **{k: None for k in M.FACTORS}, "fca": 0.1}])

    def test_one_base_rate_for_each_rate_and_month(self):
        for rate in ("GRS", "GSS"):
            for m in self.span:
                M.base_of(self.base, rate, m)   # raises unless exactly one
        self.assertEqual(M.base_of(self.base, "GRS", "2026-06")["cargo_cliente"], 4.0)
        self.assertEqual(M.base_of(self.base, "GRS", "2026-07")["cargo_cliente"], 8.0)

    def test_the_formula_gives_the_energy_bureaus_reference_bills(self):
        for m, rate, kwh, want, order in M.REFERENCE:
            got = M.bill(M.base_of(self.base, rate, m), self.at(m), kwh)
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


class Orders(unittest.TestCase):
    """electricity_orders.py on the ways the orders print their tables (the pieces below are from real orders)."""

    def test_a_quarters_table(self):
        text = """Cláusula de   Factor     Fechas de Efectividad
            Ajuste      ($/kWh)
              FCA      0.107627   1 de enero de 2026 - 31 de marzo de 2026
              PPCA     0.044315   1 de enero de 2026 - 31 de marzo de 2026
              FOS      -0.018546
            Estos factores estarán vigentes durante el periodo del 1 de enero de 2026 al 31 de marzo de 2026, o hasta tanto
              FCA      0.120158                -0.012531"""
        self.assertEqual(O.read_factors(text), {"fca": 0.107627, "ppca": 0.044315, "fos": 0.018546})

    def test_numbers_a_line_above_their_labels_and_a_yearly_table(self):
        text = """Fechas de Efectividad
             CILTA     0.003235   1 de julio de 2021 -- 30 de junio de 2022
            SUBA-HH    0.010368   1 de julio de 2021 -- 30 de junio de 2022
            SUBA-NHH   0.000522   1 de julio de 2021 -- 30 de junio de 2022
                       0.106237   1 de julio de 2021 -- 30 de septiembre de 2021
              FCA      0.034029   1 de julio de 2021 -- 30 de septiembre de 2021
              PPCA   --0.015474   1 de julio de 2021 -- 30 de septiembre de 2021
              FOS"""
        self.assertEqual(O.read_factors(text), {"cilta": 0.003235, "suba_hh": 0.010368, "suba_nhh": 0.000522, "fca": 0.106237, "ppca": 0.034029, "fos": 0.015474})

    def test_an_order_that_corrects_one_factor(self):
        self.assertEqual(O.read_factors("Fechas de Efectividad\n  PPCA   0.041660   1 de agosto de 2025 - 30 de septiembre de 2025\nEl Negociado ORDENA"), {"ppca": 0.04166})

    def test_a_table_without_the_fuel_factor(self):
        self.assertEqual(O.read_factors("Fechas de Efectividad\nPPCA   0.046320   1 de octubre de 2020\nFOS   -0.021615   1 de octubre de 2020\nLos factores"),
                         {"ppca": 0.04632, "fos": 0.021615})

    def test_the_first_order_lists_the_fuel_factor_first(self):
        text = "VII.   Summary of factors approved for the May-June 2019 period.\nFCA   0.083323\nPPCA   0.046752\nFOS   0.018884\nCILTA   0.005376\nSUBA-HH   0.013266\nSUBA-NHH   0.000745\n"
        self.assertEqual(O.read_first(text), {"fca": 0.083323, "ppca": 0.046752, "fos": 0.018884, "cilta": 0.005376, "suba_hh": 0.013266, "suba_nhh": 0.000745})
        with self.assertRaises(SystemExit):
            O.read_first(text.replace("FOS   0.018884\n", ""))

    def test_the_order_of_june_2019_is_read_from_its_sentences(self):
        text = """ORDERSPREPAtoimplementtheTUPriderfortheperiodofJuly1,2019to
            June 30, 2020, with a TUP rider factor equal to -(0.7771) t/kWh (i.e., -($0.007771)/kWh).
            PREPA proposed a FOS rider factor equal to -($0.031399)/kWh.
            TheEnergyBureau ORDERS PREPAtoimplement a CILTA rider factor of $0.007246/kWh for
            The EnergyBureau ORDERS PREPA toimplement a SUBA-HHrider factor of $0.012414/kWh
            ORDERSPREPA to implementa SUBA-NHH rider factor of $0.000921/kWh
            toimplement an FCA rider factor of $0.077633/kWh ... to implement a PPCA rider factor of $0.052081/kWh
            30,2019,implementaF0Srider factor equalto-($0.022250)/kWh."""
        self.assertEqual(O.read_sentences(text), {"tup": -0.007771, "cilta": 0.007246, "suba_hh": 0.012414, "suba_nhh": 0.000921, "fca": 0.077633, "ppca": 0.052081, "fos": 0.02225})
        with self.assertRaises(SystemExit):
            O.read_sentences(text.replace("a PPCA rider", "the rider"))

    def test_a_table_that_cannot_be_read_whole_stops(self):
        with self.assertRaises(SystemExit):
            O.read_factors("Fechas de Efectividad\n" + "\n".join(f" CILTA 0.00{i}235 1 de julio" for i in range(1, 6)))
        with self.assertRaises(SystemExit):
            O.read_factors("Fechas de Efectividad\n PPCA 0.041660\nEstos factores\nFechas de Efectividad\n PPCA 0.041668\n")

    def test_a_number_the_orders_print_once_is_reported(self):
        row = [{"orden": "2020-03-27", "fca": 0.101264}]
        self.assertEqual(O.twice(row, ["FCA igual a $0.101264/kWh ... FCA 0.101264"]), [])
        self.assertEqual(O.twice(row, ["FCA igual a $0.101284/kWh ... FCA 0.101264"]), ["fca 0.101264 (2020-03-27)"])

    def test_which_documents_set_factors(self):
        doc = lambda title, subject, date="2025-03-28": {"date": date, "title": title, "subject": subject, "url": "https://energia.pr.gov/x.pdf"}
        case = "NEPR-MI-2020-0001"
        for title, subject in [("Resolución y Orden", "Determinación sobre los Factores de las Cláusulas de Ajuste Trimestral para el periodo de abril a junio"),
                               ("Resolución y Orden", "Ajuste Acelerado de la Cláusula de Compra de Energía; Actualización de los Factores Trimestrales"),
                               ("Resolution and Order", "Determination on the Permanent Rates Rider Factors for the period of April – June 2020")]:
            self.assertTrue(O.sets_factors(case, doc(title, subject)), subject)
        for title, subject in [("Resolución y Orden", "Requerimiento de Información – Factores de las Cláusulas de Ajuste Trimestral"),
                               ("Motion to Submit", "Determinación sobre los Factores"),
                               ("Resolución y Orden", "Solicitud de Extensión de Tiempo para Presentar Factores Propuestos")]:
            self.assertFalse(O.sets_factors(case, doc(title, subject)), subject)

    def test_the_case_page(self):
        page = """<tr><td><span><a target="_blank" href="https://energia.pr.gov/a.pdf">Resolución y Orden</a></span><span class="ct-date">
          Asunto: Determinación &#8211; Factores </span></td><td><span>28/marzo/2025 </span></td><td><span class="ct-date">
          2025/03/28	</span></td></tr>"""
        self.assertEqual(O.index_rows(page), [{"date": "2025-03-28", "title": "Resolución y Orden", "subject": "Determinación – Factores", "url": "https://energia.pr.gov/a.pdf"}])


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

    def test_every_factor_comes_from_an_order_of_the_energy_bureau(self):
        """No factor is compiled by FPR: each one is in the table of an order that electricity_orders.py reads."""
        f, rows = self.d["factors"], M.order_rows()
        self.assertEqual([(o["date"], o["case"], o["url"]) for o in f["orders"]], list(dict.fromkeys((r["orden"], r["caso"], r["url"]) for r in rows)))
        for p in f["periods"]:
            for k, v in zip(f["keys"], p["f"]):
                if v:
                    self.assertIn(v, [r[k] for r in rows if r["url"] in {f["orders"][i]["url"] for i in p["orders"]}], f"{k} of {p['from']}")

    def test_the_periods_follow_one_another(self):
        f = self.d["factors"]
        self.assertEqual([m for p in f["periods"] for m in M.months(p["from"], p["to"])], f["months"])

    def test_eia_averages_are_plausible(self):
        e = self.d["eia"]
        r = e["sectors"]["residential"]
        j = e["years"].index(2025)
        bill = r["revenue_k"][j] * 1000 / r["customers"][j] / 12
        self.assertAlmostEqual(bill, 113.47, delta=0.01)   # EIA tables 12.1 and 12.3, 2025
        self.assertAlmostEqual(r["revenue_k"][j] / r["mwh"][j] * 100, r["cents"][j], delta=0.05)   # the price is revenue over sales


if __name__ == "__main__":
    unittest.main()
