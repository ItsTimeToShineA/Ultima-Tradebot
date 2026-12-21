import tempfile
import unittest
from collections import defaultdict
from pathlib import Path
from . import mt5
from .shadow import load_pairs,simulate
from .pair_benchmark import run as benchmark,score
from .verify_mt5 import choice,action,verify_events,contextual_choice
from .market import series,features,context_bucket
from .archive import ROOT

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
    data=series(ROOT/"Kurse"/"GOLD.pro.csv.gz") if mode in (4,5) else None
    for t,kind,i,x,k,d,ident in sorted(agenda,key=lambda z:(z[0],-z[1],z[2])):
        key=k,d
        vals=features(data,int(x.uid.split(":")[1])) if data is not None else None
        ctx=context_bucket(vals)
        if kind==0:
            events.append(event(ident,t,k,d,"V205_LEARN",f"a={x.actual:.16f} b={x.opposite:.16f} ctx={ctx}"))
            hist[key].append((t,x.actual,x.opposite))
            if ctx>=0:
                hist[(*key,ctx)].append((t,x.actual,x.opposite))
        else:
            past=[(a,b) for end,a,b in hist[key] if end<t]
            n=len(past)
            a=sum(z[0] for z in past);b=sum(z[1] for z in past)
            suggestion=choice(n,a,b)
            extra=""
            if mode in (4,5):
                cp=[(a,b) for end,a,b in hist[(*key,ctx)] if end<t]
                cn,ca,cb=len(cp),sum(z[0] for z in cp),sum(z[1] for z in cp)
                suggestion,used=contextual_choice(n,a,b,cn,ca,cb)
                m15,h1,eff=vals or (-1.,-1.,-1.)
                extra=f" ctx={ctx} cn={cn} ca={ca:.16f} cb={cb:.16f} used={int(used)} m15={m15:.16f} h1={h1:.16f} eff={eff:.16f}"
            elif 6<=mode<=9 or mode==15:
                xs=past[-(120 if mode in (8,9) else 60):]
                rn,ra,rb=len(xs),sum(z[0] for z in xs),sum(z[1] for z in xs)
                if mode!=15:
                    suggestion=choice(rn,ra,rb)
                extra=f" rn={rn} ra={ra:.16f} rb={rb:.16f}"
            if mode in (10,12):
                suggestion=0 if n<30 or a>=.05*n else 2
            if mode in (13,14,15,16):
                other=[(a,b) for end,a,b in hist[(k,"-1" if d=="1" else "1")] if end<t]
                mn=n+len(other);ma=a+sum(z[0] for z in other)
                pooled=n<30
                hn,ha=(mn,ma) if pooled else (n,a)
                suggestion=0 if hn<30 or ha>=.05*hn else 2
                extra+=f" mn={mn} ma={ma:.16f} pooled={int(pooled)}"
            act=action(mode,suggestion,0)
            if mode==15:
                # Vary synthetic position occupancy to exercise thresholds;
                # no synthetic fills are claimed here.
                gold=i%3
                threshold=.15 if gold==1 else .25
                slot_ok=(gold==0 or (n>=30 and rn>=30 and a>=threshold*n and ra>=threshold*rn))
                if not slot_ok:
                    act=2
                extra+=f" gold={gold} slot_ok={int(slot_ok)}"
            events.append(event(ident,t,k,d,"V205_DECISION",f"n={n} a={a:.16f} b={b:.16f} suggest={suggestion} action={act} retry=0"+extra))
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
                    self.assertEqual("V205GoldCount()" in ea,mode in (11,12,14,15,16))
                    if mode in (11,12,14):
                        self.assertIn("if(v205PostGold<0||v205PostGold>1)verified=false;",ea)
                    if mode==16:
                        self.assertIn("if(v205PostGold<0||v205PostGold>2)verified=false;",ea)
                    if mode==15:
                        self.assertIn("v205Eff,v205GoldAtRoute",ea)
                        self.assertIn("v205GoldNow>v205GoldAtRoute",ea)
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

    def test_pair_risk_proxies_net_same_second(self):
        r=score([(1,-3.),(1,2.),(2,2.),(3,-.5)])
        self.assertEqual(r["closed_dd_r"],1.)
        self.assertEqual(r["trades"],4)
        self.assertAlmostEqual(r["stress_r"],.42)

    def test_fresh_window_benchmark(self):
        windows=benchmark()["windows"]
        self.assertEqual(windows["01"]["complete_pairs"],1380)
        self.assertEqual(windows["12"]["complete_pairs"],2211)
        self.assertAlmostEqual(windows["01"]["profiles"]["Pause"]["total_r"],31.7566,places=4)
        self.assertAlmostEqual(windows["12"]["profiles"]["Richtung"]["total_r"],183.1998,places=4)
        self.assertAlmostEqual(windows["12"]["profiles"]["AktuellRichtung"]["total_r"],250.1857,places=4)
        self.assertAlmostEqual(windows["01"]["profiles"]["MarktRichtung"]["total_r"],-23.5025,places=4)
        self.assertAlmostEqual(windows["12"]["profiles"]["AktuellRichtung"]["stress_r"],213.1857,places=4)
        self.assertAlmostEqual(windows["01"]["profiles"]["Pause"]["closed_dd_r"],39.4302,places=4)

    def test_context_and_recent_audit(self):
        rows=load_pairs()
        for mode in (4,5,6,7,8,9):
            events,pairs=fixture(rows,mode)
            r=verify_events(events,pairs,mode)
            self.assertEqual(r["learned"],len(rows))
            if mode in (4,5):
                self.assertGreater(r["context_used"],0)
                bad=[dict(e) for e in events]
                e=next(e for e in bad if e["stage"]=="V205_DECISION" and " used=1" in e["details"])
                e["details"]=e["details"].replace(" used=1"," used=0")
            else:
                self.assertGreater(r["recent_used"],0)
                bad=[dict(e) for e in events]
                limit=120 if mode in (8,9) else 60
                e=next(e for e in bad if e["stage"]=="V205_DECISION" and f" rn={limit}" in e["details"])
                e["details"]=e["details"].replace(f" rn={limit}",f" rn={limit+1}")
            with self.assertRaises(ValueError):
                verify_events(bad,pairs,mode)
            if mode in (4,6,8):
                self.assertEqual(r.get("flip",0),0)

    def test_recent_window_drops_oldest_and_delays_batch(self):
        events=[]
        pairs=[]
        for i in range(70):
            a,b=(100,-100) if i<10 else (-1,1)
            events.append(event(i,100,0,1,"V205_LEARN",f"a={a} b={b} ctx=-1"))
            pairs.append(dict(signal_epoch=str(i),module="0",signal_side="1",status="complete",
                              R_actual=str(a),R_opposite=str(b),exit_actual_epoch="100",exit_opposite_epoch="100"))
        events.append(event(100,100,0,1,"V205_DECISION","n=0 a=0 b=0 suggest=0 action=0 retry=0 rn=0 ra=0 rb=0"))
        events.append(event(101,101,0,1,"V205_DECISION","n=70 a=940 b=-940 suggest=1 action=1 retry=0 rn=60 ra=-60 rb=60"))
        r=verify_events(events,pairs,7)
        self.assertEqual((r["learned"],r["original"],r["flip"],r["recent_used"]),(70,1,1,1))

    def test_context_threshold(self):
        self.assertEqual(contextual_choice(29,-30,20,20,-1,50),(0,False))
        self.assertEqual(contextual_choice(30,20,-20,14,-30,50),(0,False))
        self.assertEqual(contextual_choice(30,20,-20,15,-40,50),(1,True))
        self.assertEqual(context_bucket((.5,.5,.35)),7)
        self.assertEqual(context_bucket(None),-1)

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
        for mode in (1,2,10,11,12,13,14,15,16):
            events,pairs=fixture(rows,mode)
            r=verify_events(events,pairs,mode)
            self.assertEqual(r.get("flip",0),0)
            self.assertEqual(r["original"]+r.get("pause",0),len(rows))

if __name__=="__main__":
    unittest.main()
