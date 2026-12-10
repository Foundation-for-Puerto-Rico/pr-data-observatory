"""Placing a Comptroller report in a municipio by the entity's name (comptroller_audits.py)."""
import unittest

import comptroller_audits as C

KNOWN = {C.norm(n): g for n, g in (("San Juan", "72127"), ("San Germán", "72125"), ("Mayagüez", "72097"), ("Las Marías", "72083"), ("Aguada", "72003"), ("Aguadilla", "72005"))}


class Place(unittest.TestCase):
    def test_a_municipio_is_found_by_its_name(self):
        self.assertEqual(C.place("MUNICIPIO DE AGUADA", KNOWN), "72003")
        self.assertEqual(C.place("MUNICIPIO DE AGUADILLA", KNOWN), "72005")
        self.assertEqual(C.place("MUNICIPIO DE SAN GERMÁN ", KNOWN), "72125")
        self.assertEqual(C.place("MUNICIPIO AUTÓNOMO DE MAYAGÜEZ", KNOWN), "72097")

    def test_a_unit_of_a_municipio_counts_for_it(self):
        self.assertEqual(C.place("MUNICIPIO DE SAN JUAN - DEPARTAMENTO DE VIVIENDA", KNOWN), "72127")

    def test_an_entity_of_no_single_municipio_is_not_placed(self):
        self.assertIsNone(C.place("CONSORCIO DE LA MONTAÑA", KNOWN))
        self.assertIsNone(C.place("ÁREA LOCAL DE DESARROLLO LABORAL MAYAGÜEZ - LAS MARÍAS", KNOWN))
        self.assertIsNone(C.place(None, KNOWN))


if __name__ == "__main__":
    unittest.main()
