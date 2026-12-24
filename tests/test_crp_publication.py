import copy
import unittest
import crp_publication as gate


class PublicCRPs(unittest.TestCase):
    def setUp(self):
        self.doc, self.entries = gate.audit()
        self.plan = next(p for p in gate.read(gate.ROOT/'plans_src/plans.json')['plans']
                         if p['kind'] == 'community_resilience')

    def test_only_approved_section(self):
        link = '<a href="/wcrp/api/blob/assets/planes/ok.pdf">Plan</a>'
        other = link.replace('ok.pdf', 'draft.pdf')
        html = other+'<h2>Presentación de Planes de Aprobados</h2>'+link+'<!--'+other+'--><h2>Otros</h2>'+other
        self.assertEqual(gate.listing(html), {gate.INDEX+'api/blob/assets/planes/ok.pdf'})
        with self.assertRaises(ValueError):
            gate.listing(other)

    def test_unapproved_or_changed(self):
        for value in ('file:///internal.pdf', gate.INDEX+'api/blob/assets/planes/draft.pdf',
                      self.plan['url'].replace('pr.gov/', 'pr.gov.example/'), self.plan['url']+'?x=1'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                gate.require_plan(dict(self.plan, url=value), self.entries)
        for key in ('sha256','community','id'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                gate.require_plan(dict(self.plan, **{key:'changed'}), self.entries)
        with self.assertRaises(ValueError):
            gate.approved(set())

    def test_wrong_citation_or_attribution(self):
        row = next(i for i in self.doc['items'] if i['plan']==self.plan['id'])
        original = copy.deepcopy(row)
        for name,value in [('source','draft.pdf#page=1'),('wcrp',['Other']),('page',0)]:
            row.update(original)
            row[name]=value
            with self.subTest(name=name), self.assertRaises(ValueError):
                gate.check_catalog(self.doc,self.entries)

    def test_match_screen_separates_location_and_scope(self):
        from tools.plans.investment_pilot import screen
        project = dict(applicationTitle="Juan Asencio bridge",countyCode="007",county="Aguas Buenas",
                       disasterNumber=1,pwNumber=10,gmProjectId=90,federalShareObligated=150)
        projects = [project, project, dict(project, county="Caguas", countyCode="025", pwNumber=20),
                    dict(project, county="Statewide", countyCode="127", pwNumber=30),
                    dict(project, applicationTitle="Juan Asencio playground", pwNumber=40)]
        _, results = screen(self.doc,self.entries,projects)
        self.assertEqual([(r["pw"], r["estado"]) for r in results],
                         [(10,"Revisar alcance"), (30,"Verificar ubicación")])
        self.assertTrue(all(r["fondos_crp_confirmados"]=="Desconocidos" for r in results))
