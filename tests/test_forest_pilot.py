import io
import unittest

from check_forest_pilot import ROOT, check


class ForestPilot(unittest.TestCase):
    def test_endpoints(self):
        header = (ROOT / "forest_template.csv").read_text().strip() + "\n"
        start = "72123,2018,12,20,v1,forest,b1,m1\n"
        end = "72123,2025,10,20,v1,forest,b1,m1\n"
        self.assertEqual(check(io.StringIO(header + start + end)), 2)
        for row in ("", start, end.replace("m1", "m2"), end.replace("10,", "21,"),
                    end.replace("10,", "nan,"), end.replace("v1", "v2")):
            with self.assertRaises(ValueError):
                check(io.StringIO(header + start + row))
        with self.assertRaises(ValueError):
            check(io.StringIO(header + start + end), annual=True)
