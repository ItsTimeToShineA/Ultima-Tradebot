"""Fresh-learning comparison of archived paired paths, independent account windows."""
import json
from collections import defaultdict
import heapq
from math import isfinite
from .archive import ROOT,read
from .verify_mt5 import choice,action

def run(root=ROOT):
    result={}
    for window in ("01","12"):
        p=root/"Marktphasen"/"Dynamik"/window
        tag=(p/"tag.txt").read_text().strip()
        if not tag.isalnum():
            raise ValueError("Invalid tag")
        rows=[]
        for i,r in enumerate(read(p/f"SNOW5_R1_{tag}_pairs.csv")):
            if r["status"]!="complete":
                continue
            t=int(r["entry_epoch"])
            end=max(int(r["exit_actual_epoch"]),int(r["exit_opposite_epoch"]))
            a,b=float(r["R_actual"]),float(r["R_opposite"])
            if end<t or not all(map(isfinite,(a,b))):
                raise ValueError("Invalid pair")
            rows.append((t,i,end,(r["module"],r["signal_side"]),a,b))
        hist=defaultdict(lambda:[0,0.,0.])
        pending=[]
        profiles={p:dict(original=0,opposite=0,pause=0,total_r=0.) for p in ("Original","Pause","Richtung")}
        for t,i,end,key,a,b in sorted(rows):
            while pending and pending[0][0]<t:
                _,_,k,pa,pb=heapq.heappop(pending)
                h=hist[k];h[0]+=1;h[1]+=pa;h[2]+=pb
            suggested=choice(*hist[key])
            for name,act in (("Original",0),("Pause",action(2,suggested,False)),("Richtung",action(3,suggested,False))):
                r=profiles[name]
                r[("original","opposite","pause")[act]]+=1
                r["total_r"]+=(a,b,0)[act]
            heapq.heappush(pending,(end,i,key,a,b))
        for r in profiles.values():
            r["total_r"]=round(r["total_r"],4)
        result[window]=dict(complete_pairs=len(rows),profiles=profiles)
    return dict(note="Separate Paar-Simulation je Fenster, mit Neustart des Lernstands. Keine echten Portfoliotrades. Retry-Kennzeichnung fehlt im Paarjournal, daher kein separater Retry-Schutz in dieser Simulation.",windows=result)

if __name__=="__main__":
    print(json.dumps(run(),indent=2,ensure_ascii=False))
