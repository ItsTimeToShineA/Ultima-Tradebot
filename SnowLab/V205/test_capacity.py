import unittest
from dataclasses import replace
from .capacity import plan,replay,evaluate,run
from .meta import Pair
from .test_mt5 import fixture,event
from .shadow import load_pairs
from .verify_mt5 import verify_events,verify_gold_cap,selective_admissions

def pair(i,t,end,a=1.,b=-1.,key=("0","1")):
    return Pair(i,t,t,end,end,key,a,b)

class CapacityTests(unittest.TestCase):
    def test_selective_thresholds(self):
        self.assertEqual(plan("Selektiv3",29,100,29,100,[1]*29,0),("accept",False))
        self.assertEqual(plan("Selektiv3",29,100,29,100,[1]*29,1),("quality",False))
        self.assertEqual(plan("Selektiv3",30,4.5,30,4.5,[.16]*30,1),("accept",False))
        self.assertEqual(plan("Selektiv3",30,4.5,30,4.5,[.10]*30,1),("quality",False))
        self.assertEqual(plan("Selektiv3",60,12,60,12,[.30]*60,2),("quality",False))
        self.assertEqual(plan("Selektiv3",60,18,60,18,[.30]*60,2),("accept",False))
        self.assertEqual(plan("Selektiv3",60,18,60,18,[.30]*60,3),("cap",False))
        self.assertEqual(plan("Reaktiv1",100,-20,100,-20,[.20]*59,0),("pause",False))
        self.assertEqual(plan("Reaktiv1",100,-20,100,-20,[.20]*60,0),("accept",True))

    def test_causal_and_same_second_capacity(self):
        rows=[pair(i,2*i,2*i+1) for i in range(35)]
        rows[0]=replace(rows[0],exit_b=67)
        rows.extend([pair(35,70,72),pair(36,71,74),pair(37,72,76),pair(38,73,78)])
        alt=list(rows);alt[0]=replace(rows[0],a=-1000)
        x=list(replay(rows));y=list(replay(alt))
        self.assertEqual([a[1] for a in x if a[0].entry<=67],[a[1] for a in y if a[0].entry<=67])
        self.assertEqual(x[37][1]["Selektiv3"],("accept",False,2))
        self.assertEqual(x[37][1]["Hierarchie2"][0],"cap")
        self.assertEqual(x[38][1]["Selektiv3"],("accept",False,2))
        self.assertNotEqual(x[-1][1]["Selektiv3"],y[-1][1]["Selektiv3"])

    def test_fixture_native_audit(self):
        events,pairs=fixture(load_pairs(),15)
        result=verify_events(events,pairs,15)
        self.assertGreater(result["slot_denied"],0)
        self.assertGreater(result["recent_used"],0)
        self.assertEqual(result.get("flip",0),0)
        for old,new in (("slot_ok=0","slot_ok=1"),("gold=1","gold=7")):
            broken=[dict(e) for e in events]
            e=next(e for e in broken if e["stage"]=="V205_DECISION" and old in e["details"])
            e["details"]=e["details"].replace(old,new)
            with self.assertRaises(ValueError):
                verify_events(broken,pairs,15)

    def test_deal_reconstruction(self):
        events=[event(1,1,0,1,"V205_DECISION","action=0 slot_ok=1 gold=0"),
                event(1,1,0,1,"FILL","1"),
                event(2,2,1,-1,"V205_DECISION","action=0 slot_ok=1 gold=1"),
                event(2,2,1,-1,"FILL","2")]
        def deal(t,number,uid,entry,module):
            return dict(time=str(t),deal=str(number),position_id=str(uid),entry_type=str(entry),module=str(module),volume=".01")
        deals=[deal(1,1,1,0,0),deal(2,2,2,0,1),deal(3,3,1,1,0),deal(4,4,2,1,1)]
        self.assertEqual(verify_gold_cap(deals,3,selective_admissions(events)),2)
        with self.assertRaises(ValueError):
            verify_gold_cap(deals,1)
        with self.assertRaises(ValueError):
            verify_gold_cap(deals,3,{"1":0,"2":0})
        broken=[dict(e) for e in events]
        broken[2]["details"]="action=2 slot_ok=0 gold=1"
        with self.assertRaises(ValueError):
            selective_admissions(broken)

    def test_archives(self):
        x=run();r=x["summary"]["Selektiv3"]["0.05"]
        self.assertEqual(r["positive"],12)
        self.assertAlmostEqual(r["minimum"],34.6246)
        self.assertAlmostEqual(r["max_dd"],35.5547)
        self.assertEqual(x["summary"]["Selektiv3"]["0.10"]["positive"],12)
        y=x["continuous"]["2026"]
        self.assertAlmostEqual(y["Hierarchie2"]["costs"]["0.05"]["r"],117.8544)
        self.assertAlmostEqual(y["Selektiv3"]["costs"]["0.05"]["r"],100.4153)
        self.assertEqual(y["Selektiv3"]["extra"],80)
        self.assertAlmostEqual(y["Reaktiv1"]["reactivated_r"],-2.9476)

if __name__=="__main__":
    unittest.main()
