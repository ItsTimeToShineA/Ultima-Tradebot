import tempfile
import unittest
from pathlib import Path
from .archive import Trade, load, CUTOFF
from .memory import Memory
from .research import predictions, evaluate, stats
from .shadow import Pair, simulate, load_pairs
from .market import aggregate, window

def trade(uid, t, u, r, module="K0"):
    return Trade(uid,t,u,module,"GOLD.pro","long",r,1,2,.05,"test")

class ResearchTests(unittest.TestCase):
    def test_outcome_strictly_prior(self):
        rows=[trade("a",1,5,3),trade("b",5,8,-1),trade("c",6,9,1)]
        p=list(predictions(rows))
        self.assertEqual([x[1]["Modul"]["samples"] for x in p],[0,0,1])
        self.assertEqual(p[0][1]["Modul"]["expected_r"],0)
        self.assertGreater(p[2][1]["Modul"]["expected_r"],0)

    def test_learning_keeps_future_outcome_out(self):
        rows=[trade(str(i),i*2,i*2+1,-1) for i in range(31)]
        a=list(predictions(rows))
        self.assertTrue(a[29][1]["Modul"]["keep"])
        self.assertFalse(a[30][1]["Modul"]["keep"])
        rows[-1]=trade("30",60,61,100)
        self.assertEqual(a[-1][1],list(predictions(rows))[-1][1])

    def test_close_order_dd(self):
        x=[trade("a",1,10,5),trade("b",2,3,-2)]
        self.assertEqual(stats(x)["dd_r"],2)
        self.assertEqual(stats(x)["net_r"],3)

    def test_shadow_delay(self):
        rows=[Pair("a",1,5,"K0","long",-1,3,False),
              Pair("b",5,6,"K0","long",-1,3,False),
              Pair("c",7,8,"K0","long",-1,3,False)]
        d=simulate(rows,minimum=1)["2025"]
        self.assertEqual((d["original"],d["opposite"],d["challenger_r"]),(2,1,1))

    def test_memory_persistence_unknown_path(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"memory.sqlite"
            a=Memory(p)
            a.observe("x","2025-01-01T00:00:00+00:00","K0","long",1,"{}")
            a.resolve("x","2025-01-01T00:01:00+00:00",-1,None,None)
            a.close()
            b=Memory(p)
            try:
                self.assertEqual(b.audit("2025-01-01T00:01:00+00:00"),[])
                self.assertEqual(b.audit("2025-01-01T00:02:00+00:00")[0]["count"],1)
                self.assertEqual(b.audit("2025-01-01T00:02:00+00:00")[0]["reversal_candidates"],0)
                with self.assertRaises(ValueError):
                    b.resolve("x","2025-01-01T00:02:00+00:00",2,3,0)
            finally:
                b.close()

    def test_complete_market_bars_only(self):
        rows=[(t,1.,2.,0.,1.) for t in (0,300,600,900,1200,1500)]
        bars=aggregate(rows,15)
        data=([r[0] for r in bars],bars)
        self.assertIsNone(window(data,899,1,900))
        self.assertEqual(window(data,900,1,900)[0][0],900)
        self.assertEqual(window(data,1799,1,900)[0][0],900)
        self.assertEqual(window(data,1800,1,900)[0][0],1800)
        self.assertEqual(len(aggregate(rows[:-1],15)),1)

    def test_archived_reconciliation(self):
        a=load()
        self.assertEqual(sum(x.entry<CUTOFF for x in a),732)
        self.assertEqual(sum(x.entry>=CUTOFF for x in a),996)
        self.assertEqual(len({x.uid for x in a}),len(a))
        self.assertAlmostEqual(sum(x.net for x in a if x.entry<CUTOFF),644.03,places=2)
        data,_=evaluate(a)
        self.assertAlmostEqual(data["2026"]["Dynamik"]["net_r"],161.3708,places=4)
        self.assertEqual(len(load_pairs()),3435)
        self.assertEqual(sum(x.market is not None for x in a),1352)
        self.assertAlmostEqual(data["2026"]["Marktposition"]["net_r"],164.6631,places=4)

if __name__=="__main__":
    unittest.main()
