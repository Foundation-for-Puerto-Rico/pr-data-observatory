import unittest
from tools.plans.portfolio import cost, reconcile


class Portfolio(unittest.TestCase):
    def test_range(self):
        r=dict(cost_kind='estimate',cost_as_stated='$1,000 a $3,000',cost_usd=1000,cost_usd_high=3000)
        self.assertEqual(cost(r),('Rango',1000,3000))
        for raw in ('$1,000 por vivienda','$1,000 anual','$1,000 a $500','$1,000 a $3,500',''):
            self.assertEqual(cost(dict(r,cost_as_stated=raw))[1:],(None,None))

    def test_crosswalk(self):
        p=dict(desastre=1,pw=2,id_fema=3)
        x=dict(desastre='1',pw='2',id_fema='3',id_cor3='A',ubicacion='',alcance='',
               avance='',fecha='',evidencia='https://recovery.pr.gov/')
        self.assertEqual(reconcile([p.copy()],[x])[0]['id_cor3'],'A')
        for bad in ([x,x],[dict(x,pw='1')],[dict(x,evidencia='')]):
            with self.assertRaises(ValueError):
                reconcile([p.copy()],bad)
