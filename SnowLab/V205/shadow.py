"""Paired simulated signal paths. Never mix with executed-position returns."""
from collections import defaultdict
from dataclasses import dataclass
import heapq
from math import isfinite
from .archive import ROOT, CUTOFF, read

@dataclass(frozen=True)
class Pair:
    uid: str
    time: int
    end: int
    module: str
    side: str
    actual: float
    opposite: float
    matched: bool

def load_pairs(root=ROOT):
    rows = []
    for key in ("01","12"):
        p=root/"Marktphasen"/"Dynamik"/key
        tag=(p/"tag.txt").read_text().strip()
        if not tag.isalnum():
            raise ValueError("Invalid archive tag")
        def data(kind):
            return read(p/f"SNOW5_R1_{tag}_{kind}.csv")
        fills={(e["minute"], e["module"], e["signal_side"]) for e in data("events") if e["stage"]=="FILL"}
        seen=set()
        for e in data("pairs"):
            if e["status"]!="complete":
                continue
            minute,module,side=(e[k] for k in ("signal_epoch","module","signal_side"))
            uid=(minute,module,side)
            if uid in seen:
                raise ValueError("Duplicate shadow pair")
            seen.add(uid)
            t=int(e["entry_epoch"])
            end=max(int(e["exit_actual_epoch"]),int(e["exit_opposite_epoch"]))
            if (key=="01" and (t>=CUTOFF or end>=CUTOFF)) or (key=="12" and t<CUTOFF):
                continue
            a,b=float(e["R_actual"]),float(e["R_opposite"])
            if end<t or not all(map(isfinite,(a,b))):
                raise ValueError("Invalid paired outcome")
            rows.append(Pair(":".join((key,*uid)),t,end,"K"+module,{"1":"long","-1":"short"}[side],a,b,uid in fills))
    return sorted(rows,key=lambda x:(x.time,x.uid))

def simulate(rows, minimum=30):
    """Fixed challenger chooses original, opposite or abstain by past means.
    Both paths must already have ended before either may inform a later choice.
    """
    hist=defaultdict(lambda:[0,0.,0.])
    pending=[]
    results={}
    for x in sorted(rows,key=lambda x:(x.time,x.uid)):
        while pending and pending[0][0]<x.time:
            _,_,old=heapq.heappop(pending)
            h=hist[old.module,old.side]
            h[0]+=1
            h[1]+=old.actual
            h[2]+=old.opposite
        n,a,b=hist[x.module,x.side]
        decision="original"
        if n>=minimum:
            decision=max(("original","opposite","pause"),key=lambda k:{"original":a/n,"opposite":b/n,"pause":0}[k])
        year="2025" if x.time<CUTOFF else "2026"
        r=results.setdefault(year,dict(pairs=0,original_r=0.,challenger_r=0.,original=0,opposite=0,pause=0,
                                        unmatched=0,unmatched_original_positive=0,unmatched_original_r=0.))
        r["pairs"]+=1
        r["original_r"]+=x.actual
        r["challenger_r"]+={"original":x.actual,"opposite":x.opposite,"pause":0}[decision]
        r[decision]+=1
        if not x.matched:
            r["unmatched"]+=1
            r["unmatched_original_positive"]+=x.actual>0
            r["unmatched_original_r"]+=x.actual
        heapq.heappush(pending,(x.end,x.uid,x))
    for r in results.values():
        for k in ("original_r","challenger_r","unmatched_original_r"):
            r[k]=round(r[k],4)
    return results
