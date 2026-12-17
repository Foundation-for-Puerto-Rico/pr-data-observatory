"""Protect the Act 60 denominators, chart geometry and evidence trail."""
import json
from pathlib import Path
import re
import unittest

SITE = Path(__file__).resolve().parents[1] / 'site'


class Act60(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((SITE / 'data/act60.json').read_text('utf8'))
        self.page = (SITE / 'act60.html').read_text('utf8')

    def test_provenance_and_payroll(self):
        for year in self.data['years']:
            rows = [r for r in self.data['rows'] if r['year'] == year]
            by_measure = {r['measure']: r['value'] for r in rows}
            self.assertEqual(len(rows), 10)
            self.assertEqual(len(by_measure), 10)
            for row in rows:
                self.assertTrue(row['source'].startswith('https://docs.pr.gov/'))
                self.assertRegex(row['source_locator'], r'^Fig (17|18|20|21|22)$')
                self.assertIn(f"{row['value']:,}</td>", self.page)
            self.assertEqual(by_measure['Direct jobs'] * by_measure['Mean direct salary'],
                             by_measure['Implied direct payroll'])
            self.assertLessEqual(by_measure['Reporting donors'], by_measure['Decrees'])
            self.assertIn(f"{by_measure['Corporate income tax']/by_measure['Total fiscal benefits including corporate tax']:.5%}", self.page)

    def test_charts_and_references(self):
        charts = re.findall(r'<figure>(.*?)</figure>', self.page, re.S)
        self.assertEqual(len(charts), 6)
        for chart in charts:
            values = [int(x.replace(',', '')) for x in re.findall(r'<strong>\$?([\d,]+)</strong>', chart)]
            self.assertEqual(len(values), len(self.data['years']))
            self.assertEqual([f'{x/max(values):.5%}' for x in values],
                             re.findall(r'width:([.\d]+%)', chart))
            self.assertIn('DDEC · Fig', chart)
        self.assertIn('periodismoinvestigativo.com', self.page)
        self.assertIn('www.gao.gov', self.page)
        self.assertIn('www.irs.gov', self.page)
