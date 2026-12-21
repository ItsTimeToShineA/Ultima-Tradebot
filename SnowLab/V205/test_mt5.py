import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from . import mt5
from .shadow import load_pairs,simulate
from .pair_benchmark import run as benchmark
from .verify_mt5 import choice,action,verify_events

def event(t,now,k,d,stage,note):
    return dict(minute=str(t),now=str(now),module=str(k),signal_side=str(d),stage=stage,details=note)

def fixture(rows,mode):
    """Produce a synthetic audit from real archived pairs, not MT5 orders."""
    agenda=[]
    pairs=[]
    for i,x in enumerate(rows):
        k=x.module[1:]
        d="1" if x.side=="long" else "-1"
        # Unique synthetic signal ID retains actual entry and label time.
        ident=str(i)
        agenda.extend([(x.time,1,i,x,k,d,ident),(x.end,0,i,x,k,d,ident)])
        pairs.append(dict(signal_epoch=ident,module=k,signal_side=d,status="complete",
                          R_actual=str(x.actual),R_opposite=str(x.opposite),
                          exit_actual_epoch=str(x.end),exit_opposite_epoch=str(x.end)))
    hist=defaultdict(list)
    events=[]
    for t,kind,i,x,k,d,ident in sorted(agenda):
        key=k,d
        if kind==0:
            events.append(event(ident,t,k,d,"V205_LEARN",f"a={x.actual:.16f} b={x.opposite:.16f}"))
            hist[key].append((t,x.actual,x.opposite))
        else:
            past=[(a,b) for end,a,b in hist[key] if end<t]
            n=len(past)
            a=sum(z[0] for z in past);b=sum(z[1] for z in past)
            suggestion=choice(n,a,b)
            act=action(mode,suggestion,0)
            events.append(event(ident,t,k,d,"V205_DECISION",f"n={n} a={a:.16f} b={b:.16f} suggest={suggestion} action={act} retry=0"))
    return events,pairs

class MT5Tests(unittest.TestCase):
    def test_isolated_sources(self):
        original=(mt5.SOURCE/"WickPattern"/mt5.EA).read_bytes()
        header=(mt5.SOURCE/"R1"/mt5.HEADER).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            for profile,mode in mt5.PROFILES.items():
                dest=mt5.build(Path(tmp)/profile,profile)
                ea=(dest/"WickPattern"/mt5.EA).read_text(encoding="utf-8-sig")
                val=(dest/"R1"/mt5.HEADER).read_text(encoding="utf-8-sig")
                self.assertIn("if(!tester)return INIT_FAILED;",ea)
                for marker in ('ExistingConflict(sym,k,d)','OrderCheck(req,chk)','margin+v*unitMargin>.5*after','risk+v*unit>.02*after','if(!CanAct())'):
                    self.assertIn(marker,ea)
                if mode:
                    self.assertIn(f"const int V205_MODE={mode};",ea)
                    self.assertIn("Enter(flip,t,true);",ea)
                    self.assertIn("if(!v205Flipped)",ea)
                    self.assertIn("V205Stage(pairTrials[i].signal",val)
                    self.assertIn("now<=v205PendingTime",val)
                else:
                    self.assertNotIn("V205_MODE",ea)
        self.assertEqual((mt5.SOURCE/"WickPattern"/mt5.EA).read_bytes(),original)
        self.assertEqual((mt5.SOURCE/"R1"/mt5.HEADER).read_bytes(),header)

    def test_choice_ties_and_cutoff(self):
        self.assertEqual(choice(29,-15,100),0)
        self.assertEqual(choice(30,0,0),0)
        self.assertEqual(choice(30,-1,0),1)
        self.assertEqual(choice(30,-1,-2),2)
        self.assertEqual(action(2,1,0),2)
        self.assertEqual(action(1,2,0),0)
        self.assertEqual(action(3,1,1),0)

    def test_same_second_and_wrong_decision(self):
        events=[event(1,5,0,1,"V205_LEARN","a=-1 b=1"),
                event(2,5,0,1,"V205_DECISION","n=0 a=0 b=0 suggest=0 action=0 retry=0"),
                event(3,6,0,1,"V205_DECISION","n=1 a=-1 b=1 suggest=0 action=0 retry=0")]
        pair=dict(signal_epoch="1",module="0",signal_side="1",status="complete",
                  R_actual="-1",R_opposite="1",exit_actual_epoch="5",exit_opposite_epoch="5")
        self.assertEqual(verify_events(events,[pair],3)["original"],2)
        broken=[dict(e) for e in events]
        broken[1]["details"]="n=1 a=-1 b=1 suggest=0 action=0 retry=0"
        with self.assertRaises(ValueError):
            verify_events(broken,[pair],3)
        broken=[dict(e) for e in events]
        broken[-1]["details"]="n=1 a=-1 b=1 suggest=0 action=1 retry=0"
        with self.assertRaises(ValueError):
            verify_events(broken,[pair],3)
        with self.assertRaises(ValueError):
            verify_events(events,[dict(pair,exit_actual_epoch="6")],3)

    def test_fresh_window_benchmark(self):
        windows=benchmark()["windows"]
        self.assertEqual(windows["01"]["complete_pairs"],1380)
        self.assertEqual(windows["12"]["complete_pairs"],2211)
        self.assertAlmostEqual(windows["01"]["profiles"]["Pause"]["total_r"],31.7566,places=4)
        self.assertAlmostEqual(windows["12"]["profiles"]["Richtung"]["total_r"],183.1998,places=4)

    def test_archive_pair_model_parity(self):
        rows=load_pairs()
        reference=simulate(rows)
        expected={k:sum(r[k] for r in reference.values()) for k in ("original","opposite","pause")}
        events,pairs=fixture(rows,3)
        result=verify_events(events,pairs,3)
        self.assertEqual(result["learned"],len(rows))
        self.assertEqual(result["original"],expected["original"])
        self.assertEqual(result["flip"],expected["opposite"])
        self.assertEqual(result["pause"],expected["pause"])
        for mode in (1,2):
            events,pairs=fixture(rows,mode)
            r=verify_events(events,pairs,mode)
            self.assertEqual(r.get("flip",0),0)
            self.assertEqual(r["original"]+r.get("pause",0),len(rows))

if __name__=="__main__":
    unittest.main()
