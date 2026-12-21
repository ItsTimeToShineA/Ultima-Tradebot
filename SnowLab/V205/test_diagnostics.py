import unittest
from dataclasses import replace
from .diagnostics import classify,replay,analyze,run,PROFILES
from .meta import Pair
from .guard import evaluate
from .test_mt5 import fixture
from .shadow import load_pairs
from .verify_mt5 import verify_events

def pair(i,t,end,a=1.,b=-1.,key=("0","1")):
    return Pair(i,t,t,end,end,key,a,b)

class DiagnosticsTests(unittest.TestCase):
    def test_warmup_and_cost_thresholds(self):
        self.assertEqual(classify(29,-100,"NetPause"),"accept")
        self.assertEqual(classify(29,100,"ShadowStart30"),"warmup")
        self.assertEqual(classify(30,1.5,"ShadowStart30"),"accept")
        self.assertEqual(classify(30,1.49,"ShadowStart30"),"pause")
        self.assertEqual(classify(59,100,"ShadowStart60"),"warmup")
        self.assertEqual(classify(60,3,"ShadowStart60"),"accept")

    def test_delayed_observations_and_per_key(self):
        rows=[pair(i,2*i,2*i+1) for i in range(65)]
        rows[0]=replace(rows[0],exit_b=120)
        rows[31]=replace(rows[31],key=("1","1"))
        alt=list(rows);alt[0]=replace(rows[0],a=-10000)
        x=list(replay(rows,0));y=list(replay(alt,0))
        self.assertEqual([a[1:] for a in x if a[0].entry<=120],
                         [a[1:] for a in y if a[0].entry<=120])
        self.assertEqual(x[30][2]["ShadowStart30"],"warmup")
        self.assertEqual(x[31][2]["ShadowStart30"],"warmup")
        self.assertEqual(x[32][2]["ShadowStart30"],"accept")
        self.assertNotEqual(x[-1][2]["ShadowStart60"],y[-1][2]["ShadowStart60"])

    def test_slots_and_reconciliation(self):
        rows=[pair(1,1,3,1),pair(2,2,2,-1),pair(3,3,3,2),pair(4,4,4,-1)]
        x=analyze(rows,1)
        p=x["Original"]["all"]
        self.assertEqual((p["accepted"],p["blocked"]),(2,2))
        self.assertAlmostEqual(p["accepted_r"],-.1)
        self.assertAlmostEqual(p["blocked_r"],.9)
        self.assertAlmostEqual(p["baseline_r"],.8)
        self.assertAlmostEqual(p["avoided_loss"],1.05)
        self.assertAlmostEqual(p["missed_win"],1.95)
        self.assertEqual(x["ShadowStart30"]["all"]["warmup"],4)
        with self.assertRaises(ValueError):
            list(replay(rows+[rows[0]],1))

    def test_hierarchy_uses_other_side_only_after_completion(self):
        rows=[pair(i,2*i,2*i+1,-1,1,key=("0","-1")) for i in range(30)]
        rows.extend([pair(30,59,61,key=("0","1")),pair(31,60,62,key=("0","1")),
                     pair(32,60,62,key=("1","1"))])
        a=list(replay(rows,0))
        self.assertEqual(a[30][2]["HierarchieNetPause"],"accept")
        self.assertEqual(a[31][2]["HierarchieNetPause"],"pause")
        self.assertEqual(a[31][2]["NetPause"],"accept")
        self.assertEqual(a[32][2]["HierarchieNetPause"],"accept")

    def test_native_hierarchy_audit(self):
        events,pairs=fixture(load_pairs(),13)
        r=verify_events(events,pairs,13)
        self.assertGreater(r["pooled"],0)
        self.assertEqual(r.get("flip",0),0)
        for field in (" pooled=1"," mn="):
            broken=[dict(e) for e in events]
            x=next(e for e in broken if e["stage"]=="V205_DECISION" and field in e["details"])
            if field==" pooled=1":
                x["details"]=x["details"].replace(field," pooled=0")
            else:
                x["details"]=x["details"].replace(field," mn=999")
            with self.assertRaises(ValueError):
                verify_events(broken,pairs,13)

    def test_reference_parity(self):
        rows=[pair(i,2*i,2*i+1,(-1.)**i,1.) for i in range(100)]
        g=evaluate(rows)
        for cap in (0,1,3):
            y=analyze(rows,cap)
            for name in ("Original","NetPause"):
                self.assertAlmostEqual(y[name]["all"]["accepted_r"],
                                       g[str(cap)][name]["costs"]["0.05"]["r"])

    def test_real_archives(self):
        x=run()
        self.assertEqual((x["training_2025"],x["evaluation_2026"]),(1380,2055))
        p=x["continuous"]["1"]
        self.assertAlmostEqual(p["NetPause"]["2026"]["accepted_r"],80.1823)
        self.assertAlmostEqual(p["NetPause"]["2026"]["closed_dd_r"],14.0248)
        self.assertEqual(x["summary"]["1"]["NetPause"]["positive"],12)
        self.assertEqual(x["summary"]["1"]["ShadowStart60"]["positive"],7)
        self.assertEqual(x["summary"]["0"]["HierarchieNetPause"]["positive"],12)
        self.assertAlmostEqual(x["summary"]["0"]["HierarchieNetPause"]["minimum"],12.6791)
        self.assertAlmostEqual(x["summary"]["1"]["HierarchieNetPause"]["minimum"],25.5482)
        self.assertEqual(sum(r["accepted"] for k,r in p["NetPause"].items() if k.startswith("yearkey:2026:")),298)
        self.assertEqual(sum(r["accepted_r"]>0 for k,r in p["NetPause"].items() if k.startswith("2026-")),9)

if __name__=="__main__":
    unittest.main()
