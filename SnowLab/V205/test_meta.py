import unittest
from dataclasses import replace
from .meta import Pair,decisions,credit,expert_select,run,EXPERTS
from .mt5 import WINDOWS

class MetaTests(unittest.TestCase):
    def test_strict_outcome_availability(self):
        rows=[Pair(i,i*2,i*2,i*2+1,i*2+1,("0","1"),-1.,2.) for i in range(40)]
        decided=list(decisions(rows))
        self.assertEqual(decided[29][1],(0,)*7)
        self.assertEqual(decided[30][2],0) # previous experts had identical actions
        self.assertEqual(decided[30][1][3],1)
        self.assertEqual(decided[31][2],3) # first completed opposite recommendation wins

    def test_later_outcome_does_not_change_earlier_recommendations(self):
        rows=[Pair(i,10*i,10*i,10*i+1,10*i+1,("1","-1"),-1.,2.) for i in range(50)]
        rows[10]=replace(rows[10],exit_b=480)
        changed=list(rows)
        changed[10]=replace(rows[10],a=1000.,b=-1000.)
        a=list(decisions(rows));b=list(decisions(changed))
        self.assertEqual([x[1:] for x in a if x[0].entry<=480],
                         [x[1:] for x in b if x[0].entry<=480])

    def test_cost_and_ties(self):
        self.assertEqual(credit((0,1,2),1.,-1.),(.98,-1.02,0))
        self.assertEqual(expert_select([(0,)*len(EXPERTS)]*30),0)
        self.assertEqual(expert_select([(0,)*6+(100,)]*29),0)

    def test_rolling_archive(self):
        result=run()
        self.assertEqual(len(result["windows"]),12)
        self.assertEqual(sum(r["pairs"] for r in result["windows"].values()),21403)
        self.assertEqual(result["summary"]["Pause"]["positive"],12)
        self.assertEqual(result["summary"]["120Pause"]["positive"],12)
        self.assertAlmostEqual(result["summary"]["Pause"]["min_stress_r"],9.2045,places=4)
        self.assertEqual(result["summary"]["MetaModul"]["positive"],9)
        self.assertEqual(result["summary"]["Original"]["positive"],5)
        self.assertEqual(WINDOWS["02"],("2025-02-01","2026-01-31"))
        self.assertEqual(WINDOWS["L"],("2025-01-01","2026-11-30"))
        c=result["continuous"]
        self.assertEqual((c["training_pairs"],c["evaluation_pairs"]),(1380,2055))
        self.assertAlmostEqual(c["profiles"]["AktuellRichtung"]["stress_r"],240.0149,places=4)
        self.assertAlmostEqual(c["profiles"]["Pause"]["closed_dd_r"],11.9839,places=4)

if __name__=="__main__":
    unittest.main()
