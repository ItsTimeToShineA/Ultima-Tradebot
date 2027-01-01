"""Pool disjoint development months at the trade level. Keep August separate."""
from collections import defaultdict
import json
from . import engine as base
from .split import metrics
from SnowLab.V205 import mt5

def summary():
    rows=json.loads((base.HERE/"split.json").read_text("utf8"))
    bylimit=defaultdict(list); byage=defaultdict(list)
    for row in rows:
        if row["window"]=="fresh":continue
        name=row["variant"]
        path=next((mt5.ROOT/"Backtests"/"PerfectEntrySplit"/row["window"]/name).glob("*/"+row["archive"]))
        _,trades,_,_,_=base.desk.load(path)
        pnl={t["id"]:t["net"] for t in trades}
        pending={};out=[]
        for e in base.desk.audit(path,"events"):
            if e["module"]!="10":continue
            key=e["minute"],e["signal_side"]
            if e["stage"]=="PE_NEW":pending[key]=int(e["details"].split()[1])
            elif e["stage"]=="FILL" and (key in pending or name=="Dynamik"):
                age=pending.pop(key,None)
                r=pnl[e["details"]]/float(e["planned_risk_cash"])
                out.append(r)
                if name.endswith("-12"):byage[name.split("-")[0],age].append(r)
        assert len(out)==row["native" if name=="Dynamik" else "retests"]["n"]
        bylimit[name].extend(out)
    return ({k:metrics(v) for k,v in bylimit.items()},
            {f"{k} {age}":metrics(v) for (k,age),v in sorted(byage.items())})

if __name__=="__main__":print(json.dumps(summary(),indent=2))
