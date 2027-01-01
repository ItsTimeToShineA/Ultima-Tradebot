"""Separate sweep and breakout entries. Compare wait limits and actual fill ages."""
import json, statistics
from collections import defaultdict
from . import engine as base
from SnowLab.V205 import mt5

original=base.source
limits=(2,6,12)
names=["Dynamik"]+[f"{s}-{n}" for s in ("Sweep","Ausbruch") for n in limits]
windows={"dev":("2022-03-01","2022-03-31",True),"check":("2022-04-01","2022-04-29",True),
         "fresh":("2022-08-18","2022-08-18",True)}

def build(path,name):
    src=original(path,"Dynamik")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    if name!="Dynamik":
        kind,n=name.split("-")
        helper=(base.HERE/"Waiting.mqh").read_text("utf8").replace("WAIT_BARS",n)
        condition="if(sw||(g1.C(d)>hi&&g1.C(d)-g1.O(d)>=.35*g1.atr[1]))"
        helper=mt5.replace_once(helper,condition,"if(sw)" if kind=="Sweep" else "if(g1.C(d)>hi&&g1.C(d)-g1.O(d)>=.35*g1.atr[1])")
        helper=helper.replace("swept[j]=sw","swept[j]="+("true" if kind=="Sweep" else "false")).replace("level[j]=sw?","level[j]=swept[j]?")
        code=mt5.replace_once(code,"void OnTick()",helper+"\nvoid OnTick()")
        code=mt5.replace_once(code,"            SecondEntry(sig,t);","            WaitingRetest(sig,t);\n            SecondEntry(sig,t);")
    # GoldB previously started observing at 16:00. Stop the new experiment before then.
    marker="   if(!Demo()||!allowed||!owned)return;"
    code=mt5.replace_once(code,marker,marker+"\n   if(TimeCurrent()>=D'2022.08.18 15:59' && TimeCurrent()<D'2022.08.19 00:00'){TesterStop();return;}")
    file.write_text(code,"utf-8-sig")
    return src

def metrics(values):
    w=[x for x in values if x>0]; l=[-x for x in values if x<0]
    return dict(n=len(values),win=100*len(w)/len(values) if values else None,
                crv=statistics.mean(w)/statistics.mean(l) if w and l else None)

def main(windows=windows,names=names,build=build,folder="PerfectEntrySplit",output="split.json"):
    base.ROOT=mt5.ROOT/"Backtests"/folder
    base.source=build;base.WINDOWS=windows
    rows=[]
    for window in windows:
        for name in names:
            print(window,name,flush=True)
            row=base.run(window,name)
            archive=next((base.ROOT/window/name).glob("*/"+row["archive"]))
            _,trades,_,_,_=base.desk.load(archive)
            actual={t["id"]:t for t in trades}
            signals={};ages=defaultdict(list);native=[]
            for e in base.desk.audit(archive,"events"):
                if e["module"]!="10":continue
                key=e["minute"],e["signal_side"]
                if e["stage"]=="PE_NEW":signals[key]=int(e["details"].split()[1])
                if e["stage"]=="FILL":
                    r=actual[e["details"]]["net"]/float(e["planned_risk_cash"])
                    if key in signals:ages[signals.pop(key)].append(r)
                    else:native.append(r)
            row.update(retests=metrics([r for v in ages.values() for r in v]),native=metrics(native),
                       ages={k:metrics(v) for k,v in sorted(ages.items())})
            rows.append(row)
            (base.HERE/output).write_text(json.dumps(rows,indent=2),"utf8")

if __name__=="__main__":main()
