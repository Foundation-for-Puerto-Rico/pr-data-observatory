"""The reader of the ASES enrollment files (vital_enrollment.py): rows are found in any layout, and a table is used only when it adds up."""
import unittest

import vital_enrollment as V

KNOWN = {"arecibo": "72013", "sanjuan": "72127", "utuado": "72141"}


class Rows(unittest.TestCase):
    def test_seven_figures_are_read_with_or_without_an_empty_column(self):
        self.assertEqual(V._seven(["", "Arecibo", "4", "3", "7", "10", "5", "15", "22", ""], 1), [4, 3, 7, 10, 5, 15, 22])
        self.assertEqual(V._seven(["", "Norte", "028 - Arecibo ", "4", "3", "7", "10", "5", "15", "", "22"], 2), [4, 3, 7, 10, 5, 15, 22])
        self.assertEqual(V._seven(["", "Utuado", "0", "0", "0", "", "1", "1", "1"], 1), [0, 0, 0, 0, 1, 1, 1])

    def test_figures_that_do_not_add_up_are_refused(self):
        self.assertIsNone(V._seven(["", "Arecibo", "4", "3", "8", "10", "5", "15", "22"], 1))

    def test_names_are_matched_without_accents_codes_or_known_typos(self):
        self.assertEqual(V.norm("San Juan  "), "sanjuan")
        self.assertEqual(V.norm("Urtuado"), "utuado")
        self.assertEqual(V.norm(V.CODE.sub("", "028 - Arecibo ")), "arecibo")

    def test_the_month_comes_from_the_file_name(self):
        self.assertEqual(V.listed_month("ASES_beneficiarios_plan_gobierno_platino_reg_mun_201912.xlsx"), (2019, 12))
        self.assertEqual(V.listed_month("ASES-beneficiarios-2026-10.xlsx"), (2026, 10))
        self.assertEqual(V.listed_month("Nuevo%20Formato%20Beneficiarios%20noviembre%202020.xlsx"), (2020, 11))


class Table(unittest.TestCase):
    ROWS = [["", "Arecibo", "4", "3", "7", "10", "5", "15", "22"],
            ["", "San Juan", "1", "1", "2", "2", "2", "4", "6"],
            ["", "San Juan", "1", "1", "2", "2", "2", "4", "6"],      # the region of one municipio repeats its row: counted once
            ["", "Utuado", "0", "1", "1", "1", "1", "2", "3"],
            ["", "Virtual", "0", "0", "0", "1", "0", "1", "1"],
            ["", "Utuado", "0", "0", "0", "1", "0", "1", "1"]]       # a Virtual-region row: added to the municipio

    def test_a_table_needs_all_its_municipios_and_its_total(self):
        self.assertIsInstance(V._table(self.ROWS, KNOWN), str)   # three municipios are fewer than the seventy a total row needs

    def test_the_month_names_are_twelve(self):
        self.assertEqual(sorted(V.MONTHS.values()), list(range(1, 13)))


class BlankCount(unittest.TestCase):
    def test_a_count_the_file_leaves_blank_is_not_a_zero(self):
        table = {"a": [10, 90, 100], "b": [5, 0, 5]}          # [platino, vital, both]: b has no Vital count
        self.assertEqual(V.december(table, 0), {"a": 10, "b": 5, "72": 15})
        self.assertEqual(V.december(table, 1), {"a": 90, "b": None, "72": None})
        self.assertEqual(V.december(table, 2), {"a": 100, "b": None, "72": None})

    def test_a_complete_table_adds_up(self):
        self.assertEqual(V.december({"a": [10, 90, 100], "b": [5, 20, 25]}, 2), {"a": 100, "b": 25, "72": 125})

if __name__ == "__main__":
    unittest.main()
