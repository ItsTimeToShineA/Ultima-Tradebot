import unittest
import numpy as np
from run import simulate, CONFIGS, METRICS

class Execution(unittest.TestCase):
    def setUp(self):
        a=self.a=np.zeros((12,10))
        a[:4]=3500.
        a[4]=.2
        a[5:7]=1.
        a[7,0]=1
        a[11]=np.arange(10)

    def replay(self,cap=100.,conf=(5,0,0,0,0)):
        v,z=simulate(self.a,np.array([100.,.001,.001,15.]),0,10,cap,conf,False,True)
        self.assertAlmostEqual(cap+z[:,6].sum(),v[0])
        return dict(zip(METRICS,v)),z

    def test_roundtrip(self):
        for d in [1,-1]:
            self.a[7,0]=d
            m,z=self.replay()
            self.assertAlmostEqual(m['end'],99.952)
            self.assertEqual(z[0,1],5)
            self.assertAlmostEqual(z[0,3],.001)

    def test_minimum(self):
        self.assertEqual(self.replay(50.)[0]['below_minlot'],1)

    def test_ambiguous(self):
        self.a[1,1]=3510
        self.a[2,1]=3490
        self.assertEqual(self.replay()[1][0,-1],1)

    def test_news(self):
        self.a[9]=1
        self.assertEqual(self.replay(conf=(5,0,0,0,1))[0]['trades'],0)

    def test_add_and_shared_deadline(self):
        self.a[:4,1:]=3501.
        self.a[7,3:5]=1
        m,z=self.replay(conf=(5,0,1,0,0))
        self.assertEqual(m['adds'],1)
        self.assertTrue((z[:,1]==5).all())

    def test_daily_lock(self):
        self.a[:4,1:]=3480.
        self.a[7,2]=1
        self.assertEqual(self.replay()[0]['blocked_daily'],1)

    def test_grid(self):
        self.assertEqual(len(set(CONFIGS)),96)

    def test_fx_gap(self):
        for d in (1,-1):
            self.a[7,:]=0
            self.a[7,0:4]=d
            self.a[5,1:4]=np.nan
            self.a[5,4]=2.
            m,z=self.replay()
            self.assertEqual(m['fx_exits'],1)
            self.assertEqual(m['trades'],1)
            self.assertEqual(z[0,1],1)
            self.assertEqual(z[0,9],4)
            self.assertAlmostEqual(m['end'],99.952)

    def test_missing_fx_blocks_entry(self):
        self.a[5,0]=np.nan
        self.assertEqual(self.replay()[0]['trades'],0)
