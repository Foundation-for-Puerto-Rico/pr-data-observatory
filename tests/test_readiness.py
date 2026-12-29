import unittest
from tools.plans.readiness import review, annotate


class Review(unittest.TestCase):
    def test_qualifiers(self):
        self.assertEqual(review('$500 a $1,000 (para equipos)')[1:],(500,1000))
        for s in ['$3,000,000-$8,000,00','$500 a $1,000*','$100 a $200+','$50 para equipo y $500 para otros']:
            self.assertEqual(review(s)[1:],(None,None))

    def test_context(self):
        rows=[dict(id='a',comunidad='c',minimo=None,tipo='Sin dato')]
        doc=dict(items=[dict(id='a',plan='p',lead=None,timeframe='1 año')],by_wcrp_community=[])
        annotate(rows,doc,dict(geo=dict(ids=[]),series=dict(levels=dict(overall=['']),windows=['w'])))
        self.assertEqual(rows[0]['documentacion'],1)
        self.assertEqual(rows[0]['vulnerabilidad'],'Sin referencia')
