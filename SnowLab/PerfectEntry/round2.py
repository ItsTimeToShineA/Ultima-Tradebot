"""Local MT5 entry-only pilot. Run from repository root with python -m SnowLab.PerfectEntry.engine."""
import contextlib, io, json, runpy, statistics, tempfile
from pathlib import Path
from datetime import date
from SnowLab import robust, desk, ticks
from SnowLab.V205 import mt5

HERE=Path(__file__).parent
ROOT=mt5.ROOT/"Backtests"/"PerfectEntryV2"
# Frozen before looking at pilot performance. End dates inclusive.
WINDOWS={"train":("2022-03-01","2022-03-31",True),
         "portfolio":("2025-03-03","2025-03-28",False),
         "validation":("2022-08-08","2022-08-17",True)}
CONFIGS={"Dynamik":0,"M1-Trend":4,"M1-Sweep":8}

def source(path,name):
    src=mt5.build(path,"Dynamik")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    if name.startswith("M1"):
        n=CONFIGS[name]
        marker="   if(d==0||!ModuleOn(k))return;"
        predicate=f"""bool PEConfirm(SnowFrame &f,int d,datetime t)
{{
   if(!f.Fresh(t)||f.End(0)!=t||!f.Continuous(0,{n}+2))return false;
   double level=f.Hi(d,2,{n});
   bool retest=f.C(d,1)>level && f.L(d,0)<=level && f.C(d)>level;
   bool sweep=f.Sweep(d,0,{n},0.3,0.5);
   bool momentum=f.C(d)>f.Hi(d,1,{n}) && f.C(d)-f.O(d)>=0.35*f.atr[1];
   return {("sweep && f.C(d)>f.O(d)" if name=="M1-Sweep" else "f.Trend(d) && (momentum || retest)")};
}}
"""
        code=mt5.replace_once(code,"void Enter(SnowSignal &s,datetime t)",predicate+"void Enter(SnowSignal &s,datetime t)")
        code=mt5.replace_once(code,marker,marker+'''
   if(!(k==12?PEConfirm(na1,d,t):PEConfirm(g1,d,t)))
   {Skip(t,k,d,"PE_M1");return;}''')
    elif name=="K10-Retest":
        marker="            SecondEntry(sig,t);"
        code=mt5.replace_once(code,marker,'''            if(ModuleOn(10)&&sig[10].d==0&&t%300==0&&SnowHour(t)>=1&&SnowHour(t)<21&&
               g1.Fresh(t)&&g1.End(0)==t&&g1.Continuous(0,8)&&g5.Continuous(0,5)&&g15.atr[1]>0)
            for(int d=1;d>=-1;d-=2)
            {
               double level=g1.Hi(d,2,6), atr=g15.atr[1];
               double sl=g5.Lo(d,0,5)-.15*atr,dist=g5.C(d)-sl;
               if(Cool(10,d,t,90)&&g15.Trend(d)&&g1.C(d,1)>level&&g1.L(d)<=level&&
                  g1.C(d)>level&&dist>=.6*atr&&dist<=3*atr)
               {MakeSignal(sig[10],10,d,d*sl,0,2,180,t);AuditEvent(t,10,d,"PE_NEW","retest");break;}
            }
'''+marker)
    if name!="Dynamik":
        file.write_text(code,"utf-8-sig")
    # Only change the visibility of the Windows test process.
    runner=src/"tester.py"
    runner.write_text(runner.read_text("utf8").replace(""" /config:"{cfg}"' ,check=False)""",""" /config:"{cfg}"',startupinfo=si,check=False)"""),"utf8")
    return src

def run(window,name):
    begin,end,gold=WINDOWS[window]
    cfg=dict(robust.settings("Dynamik",gold),leverage=20)
    with tempfile.TemporaryDirectory() as tmp:
        src=source(Path(tmp)/"source",name)
        mt5.WINDOWS[window]=(begin,end)
        key=mt5.fingerprint(src,name,window,cfg)
        out=ROOT/window/name/key[:16]
        out.mkdir(exist_ok=True,parents=True)
        if not (out/"verified.json").exists():
            import uuid
            trial=out/uuid.uuid4().hex[:12]
            trial.mkdir()
            tag=runpy.run_path(str(src/"tester.py"))["run"]("WickPattern",1500,trial,date.fromisoformat(begin),date.fromisoformat(end),**cfg)
            with contextlib.redirect_stdout(io.StringIO()):
                stats=ticks.analyse.analyse(trial,dict(start=begin,end=end,capital="1500"),**cfg)
            _,trades,_,paid,cash=desk.load(trial)
            assert paid==1500 and stats["postfill_unknown_or_breach"]==0 and stats["entry_locks"]==0
            pnl=[t["net"] for t in trades]
            wins=[x for x in pnl if x>0];loss=[-x for x in pnl if x<0]
            days=sum(date.fromordinal(i).weekday()<5 for i in range(date.fromisoformat(begin).toordinal(),date.fromisoformat(end).toordinal()+1))
            # Additional cost sensitivity, on top of commissions/fees/swap in MT5 deals.
            events=list(desk.audit(trial,"events"))
            mods={f"K{k}":sum(t["module"]==str(k) for t in trades) for k in range(13)}
            extra=sum(float(t["lots"])*(8 if t["module"]!="12" else 2) for t in trades)
            result=dict(window=window,variant=name,start=begin,end=end,account="USD" if gold else "EUR",
                trades=len(pnl),win_pct=100*len(wins)/len(pnl) if pnl else None,
                payoff=statistics.mean(wins)/statistics.mean(loss) if wins and loss else None,
                per_weekday=len(pnl)/days,dd=stats["equity_dd_pct"],net=round(float(cash-paid),2),
                stressed_net=round(float(cash-paid)-extra,2),modules=mods,
                new_signals=sum(e["stage"]=="PE_NEW" for e in events),tag=tag,archive=trial.name)
            temp=out/"verified.tmp";temp.write_text(json.dumps(result,indent=2),"utf8");temp.replace(out/"verified.json")
        row=json.loads((out/"verified.json").read_text("utf8"))
        folder=out/row["archive"]
        _,trades,_,_,_=desk.load(folder)
        risk={e["details"]:float(e["planned_risk_cash"]) for e in desk.audit(folder,"events") if e["stage"]=="FILL"}
        multiples=[t["net"]/risk[t["id"]] for t in trades]
        positive=[r for r in multiples if r>0];negative=[-r for r in multiples if r<0]
        row["payoff_R"]=statistics.mean(positive)/statistics.mean(negative) if positive and negative else None
        return row

def main():
    rows=[]
    def record(window,name):
        print(window,name,flush=True)
        r=run(window,name);rows.append(r)
        p=HERE/"round2.tmp";p.write_text(json.dumps(rows,indent=2),"utf8");p.replace(HERE/"round2.json")
        return r
    for w in ("train","portfolio"):
        for n in CONFIGS:record(w,n)
    # Equal initial capital in account currency. Rank by summed cost-stressed returns.
    eligible=[n for n in CONFIGS if n!="Dynamik" and all(r["trades"]>=3 for r in rows if r["variant"]==n)]
    rank=lambda n:sum(r["stressed_net"] for r in rows if r["variant"]==n)/1500
    winner=max(eligible,key=rank) if eligible else None
    record("validation","Dynamik")
    if winner:record("validation",winner)

if __name__=="__main__":main()
