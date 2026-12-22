from types import SimpleNamespace
import unittest
from .entry_fit import fit,audit


class EntryFitTests(unittest.TestCase):
    def test_training_cutoff(self):
        def row(t,r):
            return SimpleNamespace(symbol="GOLD.pro",entry=t,exit=t+60,r=r)
        trades=[row(1735900000,-1)]*10+[row(1752000000,-1)]*10
        m=fit(trades,lambda x:25)
        self.assertEqual(m[25]["label"],-1)
        self.assertEqual(m,fit(trades+[row(1770000000,500)],lambda x:25))
        self.assertEqual(fit(trades[:-1],lambda x:25)[25]["label"],0)
        self.assertEqual(fit(trades,lambda x:5)[5]["label"],0)

    def test_paused_entry_cannot_fill(self):
        e=dict(module="7",signal_side="1",stage="ENTRY_CLASS",details="25 -1",now="1770000000")
        with self.assertRaises(ValueError):
            audit([e,dict(e,stage="FILL")],{25:dict(label=-1)},lambda x:25)
