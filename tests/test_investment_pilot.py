import unittest
from tools.plans import investment_pilot as m


class InvestmentScreen(unittest.TestCase):
    def test_indexed_only_and_location(self):
        doc, entries = m.gate.audit()
        plans = [p for p in entries.values() if p["mode"] == "indexed"]
        town = next(p for p in plans if p["community"] == "Tiburones")
        project = dict(applicationTitle="Tiburones Basketball Court", county="Ponce",
                       countyCode=town["municipio"][2:], disasterNumber=1,
                       pwNumber=1, gmProjectId=1, federalShareObligated=100)
        summary, rows = m.screen(doc, entries, [
            project, project, dict(project, countyCode="999", pwNumber=2),
            dict(project, applicationTitle="Basketball Court", pwNumber=3)])
        self.assertCountEqual([s["comunidad"] for s in summary], [p["community"] for p in plans])
        self.assertEqual({r["pw"] for r in rows}, {1})
        self.assertEqual(len(rows), len({r["accion"] for r in rows}))
        self.assertTrue(all(r["fondos_crp_confirmados"] == "Desconocidos" for r in rows))

