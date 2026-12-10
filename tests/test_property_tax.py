"""The transcribed CRIM rate tables (crim_tax_rates.csv) pass the sums of the source table. No network, no PDF reader."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import property_tax  # noqa: E402


class Rates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = property_tax.rate_rows()   # raises SystemExit when a row fails a sum of the table

    def test_every_year_has_the_78_municipios(self):
        years = {}
        for r in self.rows:
            years.setdefault(int(r["year"]), set()).add(r["crim_code"])
        self.assertEqual(sorted(years), list(range(2018, 2028)))
        for y, codes in years.items():
            self.assertEqual(len(codes), 78, y)

    def test_the_taxpayer_rate_is_the_combined_rate_less_the_discount(self):
        for r in self.rows:
            for kind in ("real", "personal"):
                self.assertAlmostEqual(float(r[f"combined_{kind}"]) - property_tax.DISCOUNT, float(r[f"taxpayer_{kind}"]), places=2, msg=f"{r['municipio']} {r['year']}")

    def test_each_row_names_the_pdf_it_was_read_from(self):
        for r in self.rows:
            self.assertRegex(r["source_url"], r"^https://portal\.crim360\.com/crimpr/CMS/DOCUMENTOS/download/\d+\.pdf$")

    def test_a_known_row(self):
        sj = next(r for r in self.rows if r["municipio"] == "San Juan" and int(r["year"]) == 2027)
        self.assertEqual((float(sj["taxpayer_real"]), float(sj["taxpayer_personal"]), float(sj["cae_real"])), (10.33, 8.33, 3.5))


if __name__ == "__main__":
    unittest.main()
