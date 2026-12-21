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

    def test_annual_filings(self):
        anchors = ('jobs', 'pay', 'homes', 'people', 'ownership', 'tax', 'giving', 'impact')
        for i, anchor in enumerate(anchors, 1):
            self.assertIn(f'<section id="{anchor}"><div class="topic-icon">', self.page)
            self.assertIn(f'<h2>{i} · ', self.page)
        tables = re.findall(r'<table class="paired">(.*?)</table>', self.page, re.S)
        self.assertEqual(len(tables), 6)
        def values(table):
            return [[float(x.replace(',', '')) for x in re.findall(r'<td>[$]?([0-9,.]+)<i', row)]
                    for row in table.split('</tr>')[1:-1]]
        firms, eligible, other, total = values(tables[0])
        self.assertEqual(firms, [2381, 2309])
        self.assertEqual(total, [27650, 20937])
        for table in tables[:2]:
            first, second, combined = values(table)[-3:]
            for a, b, c in zip(first, second, combined, strict=True):
                self.assertAlmostEqual(a+b, c)
        self.assertEqual(values(tables[4]), [[34.2, 33.5], [2734, 2365]])
        self.assertIn('$67.7 million', self.page)
        self.assertIn('$176.2 million', self.page)
        for page in (74, 75, 77, 78, 79, 81, 82, 84, 85, 86, 87):
            self.assertIn(f'2024.pdf#page={page}', self.page)

    def test_visual_units(self):
        homes = re.findall(r'<div class="units">(.*?)</div>', self.page)
        self.assertEqual([row.count('<svg') * 10 for row in homes], [70, 80])
        grid = self.page.split('class="dots"')[1].split('</div>')[0]
        self.assertEqual((grid.count('<i>'), grid.count('<b>')), (57, 43))
        self.assertIn('69.6%</strong>', self.page)
        self.assertIn('69.6%', (SITE / 'css/act60.css').read_text('utf8'))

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

    def test_summary_and_method_are_separate(self):
        annual = self.page.split('id="approvals"')[1].split('</table>')[0]
        self.assertEqual(annual.count('<th scope="row">'), 7)
        for total in ('0','1,413','1,724','1,015','1,244','1,452','874'):
            self.assertIn(f'<strong>{total}</strong>', annual)
        self.assertIn('Jan–Jul', annual)
        bars = self.page.split('class="years approvals">')[1].split('<p class="period">')[0]
        self.assertEqual(re.findall(r'<span>([0-9]+)</span>', bars), list(map(str, range(2020, 2027))))
        self.assertEqual(bars.count('column partial'), 1)
        segments = [float(x) for x in re.findall(r'height:([.0-9]+)%', bars)]
        self.assertEqual(len(segments), 14)
        for i, total in enumerate([0, 1413, 1724, 1015, 1244, 1452, 874]):
            self.assertAlmostEqual(sum(segments[i*2:i*2+2]), 100*total/1724, places=4)
        intro = self.page.split('id="jobs">')[1].split('</section>')[0]
        self.assertIn('22,192', intro)
        self.assertIn('$47,248', intro)
        self.assertIn('$1.05 billion', intro)
        self.assertIn('<details id="employment-method">', self.page)
        spanish = (SITE / 'i18n/es.act60.js').read_text('utf8')
        self.assertIn('$1,049 millones', spanish)
        self.assertNotIn('Queda por determinar', spanish)

    def test_housing_context(self):
        housing = json.loads((SITE / 'data/housing_series.json').read_text('utf8'))
        metrics = {v['key']: v['years']['2024'] for v in housing['vars']
                   if v['key'] in ('max_affordable_loan', 'median_home_value')}
        table = self.page.split('id="housing-comparison"')[1].split('</table>')[0]
        self.assertEqual(table.count('<th scope="row">'), 78)
        for i, name in enumerate(housing['geo']['names']):
            loan, value = metrics['max_affordable_loan'][i], metrics['median_home_value'][i]
            if name == 'Puerto Rico':
                self.assertIn(f'by ${value-loan:,.0f}', self.page)
            else:
                self.assertIn(f'{name}</th><td>${loan:,.0f}</td><td>${value:,.0f}</td>', table)
        self.assertEqual(self.page.count('class="loan-row"'), 6)
        self.assertIn('state_of_housing.pdf#page=33', self.page)
        self.assertIn('2019-Summary-results.pdf#page=12', self.page)
        self.assertIn('scenario assumed', self.page)

    def test_charts_and_references(self):
        charts = re.findall(r'<figure>(.*?)</figure>', self.page, re.S)
        self.assertEqual(len(charts), 6)
        for chart in charts:
            values = [int(x.replace(',', '')) for x in re.findall(r'<strong>\$?([\d,]+)</strong>', chart)]
            self.assertEqual(len(values), len(self.data['years']))
            self.assertEqual([f'{x/max(values):.5%}' for x in values],
                             re.findall(r'height:([.\d]+%)', chart))
            self.assertIn('DDEC · Fig', chart)
        self.assertIn('periodismoinvestigativo.com', self.page)
        self.assertIn('www.gao.gov', self.page)
        self.assertIn('www.irs.gov', self.page)
