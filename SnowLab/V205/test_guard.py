import unittest
from dataclasses import replace
from .guard import NAMES,net_choice,conservative,decisions,evaluate,run
from .meta import Pair
from .verify_mt5 import verify_events,verify_gold_cap
from .test_mt5 import event,fixture
from .shadow import load_pairs

def pair(i,t,end,a=1.,b=-1.):
    return Pair(i,t,t,end,end,("0","1"),a,b)

class GuardTests(unittest.TestCase):
    def test_threshold(self):
        self.assertEqual(net_choice(29,-20,50),0)
        self.assertEqual(net_choice(30,1.5,50),0)
        self.assertEqual(net_choice(30,1.49,50),2)
        self.assertEqual(net_choice(30,1.49,50,True),1)
        self.assertEqual(conservative([(-1,1)]*30),1)
        self.assertEqual(conservative([(.01,.01)]*30),2)

    def test_causality(self):
        rows=[pair(i,2*i,2*i+1,-1,1) for i in range(50)]
        rows[0]=replace(rows[0],exit_a=90,exit_b=90)
        other=list(rows);other[0]=replace(rows[0],a=1000,b=-1000)
        a=list(decisions(rows));b=list(decisions(other))
        self.assertEqual([x[1] for x in a if x[0].entry<=90],[x[1] for x in b if x[0].entry<=90])
        self.assertEqual(a[30][1][NAMES.index("NetPause")],0)
        self.assertEqual(a[31][1][NAMES.index("NetPause")],2)

    def test_slots_and_costs(self):
        rows=[pair(1,1,3),pair(2,2,2),pair(3,3,3),pair(4,4,4)]
        r=evaluate(rows)
        self.assertEqual(r["0"]["Original"]["trades"],4)
        one=r["1"]["Original"]
        self.assertEqual((one["trades"],one["blocked"]),(2,2))
        self.assertAlmostEqual(one["costs"]["0.05"]["r"],1.9)
        self.assertEqual(r["3"]["Original"]["trades"],4)
        self.assertEqual(evaluate(rows,start=2)["1"]["Original"]["blocked"],2)

    def test_native_cost_mode_audit(self):
        events,pairs=fixture(load_pairs(),10)
        result=verify_events(events,pairs,10)
        self.assertEqual(result.get("flip",0),0)
        self.assertGreater(result["pause"],0)
        broken=[dict(e) for e in events]
        x=next(e for e in broken if e["stage"]=="V205_DECISION" and " suggest=2" in e["details"])
        x["details"]=x["details"].replace(" suggest=2"," suggest=0")
        with self.assertRaises(ValueError):
            verify_events(broken,pairs,10)

    def test_deal_cap_audit(self):
        def deal(t,number,uid,entry,module=0):
            return dict(time=str(t),deal=str(number),position_id=str(uid),
                        entry_type=str(entry),module=str(module),volume="0.01")
        seq=[deal(1,1,1,0),deal(1,2,2,0,12),deal(2,3,1,1),
             deal(2,4,3,0),deal(3,5,3,1),deal(3,6,2,1,12)]
        self.assertEqual(verify_gold_cap(seq),1)
        # Reordering the same-second deal IDs exposes an overlap.
        invalid=list(seq)
        invalid[2]=dict(invalid[2],deal="4")
        invalid[3]=dict(invalid[3],deal="3")
        with self.assertRaises(ValueError):
            verify_gold_cap(invalid)
        with self.assertRaises(ValueError):
            verify_gold_cap(seq[:-2])
        with self.assertRaises(ValueError):
            verify_gold_cap([dict(seq[0],volume="nan")])

    def test_archived_results(self):
        x=run()
        self.assertEqual(sum(r["pairs"] for r in x["windows"].values()),21403)
        self.assertEqual(x["summary"]["1"]["NetPause"]["costs"]["0.10"]["positive"],12)
        self.assertEqual(x["summary"]["0"]["NetPause"]["costs"]["0.05"]["positive"],11)
        self.assertEqual(x["summary"]["0"]["VorsichtRichtung120"]["costs"]["0.10"]["positive"],7)
        self.assertAlmostEqual(x["summary"]["0"]["Pause"]["costs"]["0.02"]["minimum"],9.2045)
        self.assertAlmostEqual(x["continuous"]["profiles"]["0"]["NetPause"]["costs"]["0.05"]["r"],170.9039)

if __name__=="__main__":
    unittest.main()
