"""Chronological research on selective extra capacity and regime re-entry.

All candidates are completed archived pairs. No real orders or risk changes.
The second and third slots are admission gates, not changes to price risk.
"""
from collections import defaultdict,deque
from statistics import median
import heapq
import html
import json
from .meta import load_window,WINDOWS,ROOT
from .diagnostics import timeline,CUTOFF
from .pair_benchmark import score

COST=.05
COSTS=(.02,.05,.10)
# (maximum slots, per extra-slot gross mean threshold, reactivation)
RULES={
    "Original1":(1,None,False),
    "NetPause1":(1,None,False),
    "Hierarchie1":(1,None,False),
    "Hierarchie2":(2,None,False),
    "Hierarchie3":(3,None,False),
    "Selektiv2":(2,(.15,),False),
    "Selektiv3":(3,(.15,.25),False),
    "Reaktiv1":(1,None,True),
    "Reaktiv2":(2,None,True),
    "ReaktivSelektiv3":(3,(.15,.25),True),
}

def plan(name,n,total,mn,mt,recent,open_count):
    cap,thresholds,reactivate=RULES[name]
    hn,hs=(mn,mt) if n<30 else (n,total)
    rtotal=sum(recent)
    rn=len(recent)
    if name=="Original1":
        allowed=True
    elif name=="NetPause1":
        allowed=n<30 or total>=COST*n
    else:
        allowed=hn<30 or hs>=COST*hn
    # Reactivate only with 60 completed recent samples, even if lifetime mean is low.
    reopened=bool(not allowed and reactivate and rn==60 and rtotal>=.15*rn)
    if not allowed and not reopened:
        return "pause",False
    if open_count>=cap:
        return "cap",reopened
    if open_count and thresholds is not None:
        # Extra slots require a mature direction-specific estimate AND
        # recent evidence of the same magnitude. First slot is unchanged.
        threshold=thresholds[open_count-1]
        if n<30 or total<threshold*n or rn<30 or rtotal<threshold*rn:
            return "quality",reopened
    return "accept",reopened

def replay(rows):
    hist=defaultdict(lambda:[0,0.])
    modules=defaultdict(lambda:[0,0.])
    recent=defaultdict(lambda:deque(maxlen=60))
    pending=[]
    active={name:[] for name in RULES}
    for x in sorted(rows,key=lambda y:(y.entry,y.uid)):
        while pending and pending[0][0]<x.entry:
            _,_,old=heapq.heappop(pending)
            h=hist[old.key];h[0]+=1;h[1]+=old.a
            m=modules[old.key[0]];m[0]+=1;m[1]+=old.a
            recent[old.key].append(old.a)
        n,total=hist[x.key];mn,mt=modules[x.key[0]]
        actions={}
        for name,slots in active.items():
            while slots and slots[0]<x.entry:
                heapq.heappop(slots)
            act,reopened=plan(name,n,total,mn,mt,recent[x.key],len(slots))
            actions[name]=(act,reopened,len(slots))
            if act=="accept":
                heapq.heappush(slots,x.exit_a)
        yield x,actions
        heapq.heappush(pending,(x.end,x.uid,x))

def evaluate(rows,start=None,stop=None):
    records={n:dict(paths=[],accept=0,pause=0,cap=0,quality=0,extra=0,reactivated=0,
                    extra_r=0.,reactivated_r=0.,cap_r=0.,quality_r=0.) for n in RULES}
    for x,actions in replay(rows):
        if (start is not None and x.entry<start) or (stop is not None and x.entry>=stop):
            continue
        for name,(act,reopened,used) in actions.items():
            r=records[name];r[act]+=1
            if act=="accept":
                r["paths"].append((x.exit_a,x.a))
                if used:
                    r["extra"]+=1;r["extra_r"]+=x.a-COST
                if reopened:
                    r["reactivated"]+=1;r["reactivated_r"]+=x.a-COST
            elif act in ("cap","quality"):
                r[act+"_r"]+=x.a-COST
    for r in records.values():
        paths=r.pop("paths")
        r["costs"]={}
        for cost in COSTS:
            adjusted=[(t,v-cost) for t,v in paths]
            s=score(adjusted)
            r["costs"][f"{cost:.2f}"]=dict(r=round(sum(v for _,v in adjusted),4),
                dd=s["closed_dd_r"],pf=s["pf"],positive_months=s["positive_months"],negative_months=s["negative_months"])
        for k in ("extra_r","reactivated_r","cap_r","quality_r"):
            r[k]=round(r[k],4)
    return records

def run(root=ROOT):
    windows={k:evaluate(load_window(root,k)) for k in WINDOWS}
    summary={}
    for name in RULES:
        summary[name]={}
        for c in COSTS:
            key=f"{c:.2f}";vals=[w[name]["costs"][key] for w in windows.values()]
            summary[name][key]=dict(positive=sum(v["r"]>0 for v in vals),minimum=min(v["r"] for v in vals),
                median=round(median(v["r"] for v in vals),4),max_dd=max(v["dd"] for v in vals))
    rows,n0,n1,b=timeline(root)
    return dict(note="Entwicklungsdaten, überlappende Fenster, reine Paar-Simulation. Keine native Portfolio-Rendite.",
                n2025=n0,n2026=n1,boundary=b,windows=windows,summary=summary,
                continuous={"2025":evaluate(rows,stop=CUTOFF),"2026":evaluate(rows,start=CUTOFF)})

def report(data):
    def row(vals,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in vals)+"</tr>"
    parts=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima · Selektive Kapazität</title>',
           '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1280px;padding:0 20px}h1,h2{color:#48dfba}table{border-collapse:collapse;width:100%;margin:16px 0 30px;background:#101f31}th,td{text-align:right;padding:8px;border-bottom:1px solid #223750}th:first-child,td:first-child{text-align:left}th{color:#a2b3c9}p{line-height:1.55}.note{color:#f6c56a}</style>',
           '<h1>ULTIMA · Selektive Zusatzpositionen und Reaktivierung</h1>',
           '<p class="note">'+html.escape(data["note"])+'</p>',
           '<p>Alle Lernstände verwenden nur vor dem Einstieg vollständig ausgegangene Paare. Hierarchie nutzt zunächst das Modulwissen, ab 30 Beobachtungen die konkrete Richtung. Selektiv2 und Selektiv3 verlangen für den zweiten Pfad einen mittleren Originalpfadertrag von mindestens 0,15 R und für den dritten 0,25 R, jeweils sowohl im Gesamtstand der Richtung (mindestens 30 Beobachtungen) als auch in den jüngsten bis zu 60 Beobachtungen (mindestens 30). Reaktiv erlaubt zuvor pausierte Richtungen nur wieder, wenn die letzten 60 abgeschlossenen Paare im Mittel mindestens 0,15 R erzielen. Fixe Forschungsschwellen; kein Optimierungsraster. Die Regeln entscheiden ausschließlich bei Kandidateneingang. Keine vorzeitigen Schließungen.</p>',
           '<p>Reale Risiken überlappender Positionen, symbolübergreifende Margin, Lots und Wiedereinstiege fehlen. Die Mindestkostenannahme für die Entscheidungen beträgt 0,05 R; die Ergebnisrechnung variiert die Zusatzkosten. Die 12 Fenster überlappen erheblich.</p>',
           '<h2>Robustheit · 12 Fenster</h2>','<table>',row(["Profil","Positiv 0,02 R","Positiv 0,05 R","Minimum R","Median R","Max. DD R","Positiv 0,10 R","Median 0,10 R"],"th")]
    for name,p in data["summary"].items():
        a,b,c=(p[k] for k in ("0.02","0.05","0.10"))
        parts.append(row([name,a["positive"],b["positive"],b["minimum"],b["median"],b["max_dd"],c["positive"],c["median"]]))
    parts.extend(['</table>','<h2>Fortgeführte Beobachtung 2025/2026</h2>',
        f'<p>{data["n2025"]} Paare aus 2025 und {data["n2026"]} aus 2026 ohne überlappende Kalenderzeiträume. Die Paarergebnisse werden dem Einstiegsjahr zugeordnet. DD wird nach Ausstiegszeit berechnet; kein Equity-DD.</p>',
        '<table>',row(["Profil","2025 R","2026 R","2026 DD R","2026 Trades","Zusatzpfade","Zusatzpfade R","Reaktiviert","Reaktiviert R"],"th")])
    for name,a in data["continuous"]["2025"].items():
        b=data["continuous"]["2026"][name]
        parts.append(row([name,a["costs"]["0.05"]["r"],b["costs"]["0.05"]["r"],b["costs"]["0.05"]["dd"],b["accept"],b["extra"],b["extra_r"],b["reactivated"],b["reactivated_r"]]))
    parts.extend(['</table>','<p>Zusatzpfade sind akzeptierte Kandidaten, während mindestens ein vorheriger Originalpfad offen ist. Ihr R ist nicht die kausale Differenz zur Einzelposition, weil sie weitere Signale blockieren können. Reaktivierung und Zusatzpfade können sich überschneiden. Vor einer Umsetzung sind native Kontrollläufe erforderlich.</p></html>'])
    return "\n".join(parts)

def main():
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,default=Path(__file__).parent)
    args=p.parse_args()
    data=run()
    args.report.mkdir(parents=True,exist_ok=True)
    (args.report/"capacity_results.json").write_text(json.dumps(data,separators=(",",":"),ensure_ascii=False,allow_nan=False),encoding="utf-8")
    (args.report/"capacity_report.html").write_text(report(data),encoding="utf-8")
    print(args.report/"capacity_report.html")
if __name__=="__main__":
    main()
