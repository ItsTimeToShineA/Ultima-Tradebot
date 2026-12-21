"""Fresh-learning comparison of archived paired paths, independent account windows."""
import json
import html
from datetime import datetime,timezone
from collections import defaultdict,deque
import heapq
from math import isfinite
from .archive import ROOT,read
from .verify_mt5 import choice,action,contextual_choice
from .market import series,features,context_bucket

def score(positions):
    """Additive closed-path R risk proxies; simultaneity is netted by second."""
    by_second=defaultdict(float)
    monthly=defaultdict(float)
    for end,r in positions:
        by_second[end]+=r
        month=datetime.fromtimestamp(end,timezone.utc).strftime("%Y-%m")
        monthly[month]+=r
    cash=peak=dd=0.
    for t in sorted(by_second):
        cash+=by_second[t]
        peak=max(peak,cash)
        dd=max(dd,peak-cash)
    gains=sum(max(r,0) for _,r in positions)
    losses=sum(max(-r,0) for _,r in positions)
    return dict(trades=len(positions),closed_dd_r=round(dd,4),
                pf=round(gains/losses,4) if losses else None,
                stress_r=round(cash-.02*len(positions),4),
                monthly={m:round(r,4) for m,r in sorted(monthly.items())},
                positive_months=sum(r>0 for r in monthly.values()),
                negative_months=sum(r<0 for r in monthly.values()))

def run(root=ROOT):
    result={}
    gold=root/"Kurse"/"GOLD.pro.csv.gz"
    data=series(gold) if gold.exists() else None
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
            ea,eb=int(r["exit_actual_epoch"]),int(r["exit_opposite_epoch"])
            end=max(ea,eb)
            a,b=float(r["R_actual"]),float(r["R_opposite"])
            if min(ea,eb)<t or not all(map(isfinite,(a,b))):
                raise ValueError("Invalid pair")
            vals=features(data,int(r["signal_epoch"])) if data is not None else None
            rows.append((t,i,end,(r["module"],r["signal_side"]),a,b,context_bucket(vals),ea,eb))
        hist=defaultdict(lambda:[0,0.,0.])
        pending=[]
        recent=defaultdict(lambda:deque(maxlen=60))
        profiles={p:dict(original=0,opposite=0,pause=0,total_r=0.) for p in ("Original","Pause","Richtung","MarktPause","MarktRichtung","AktuellPause","AktuellRichtung")}
        known=used=recent_used=0
        selected=defaultdict(list)
        for t,i,end,key,a,b,ctx,ea,eb in sorted(rows):
            while pending and pending[0][0]<t:
                _,_,k,pa,pb,pc=heapq.heappop(pending)
                recent[k].append((pa,pb))
                for ident in (k,(*k,pc)) if pc>=0 else (k,):
                    h=hist[ident];h[0]+=1;h[1]+=pa;h[2]+=pb
            suggested=choice(*hist[key])
            context,applied=contextual_choice(*hist[key],*hist[(*key,ctx)]) if ctx>=0 else (suggested,False)
            known+=ctx>=0
            used+=applied
            xs=recent[key]
            recent_suggest=choice(len(xs),sum(x[0] for x in xs),sum(x[1] for x in xs))
            recent_used+=len(xs)>=30
            for name,act in (("Original",0),("Pause",action(2,suggested,False)),("Richtung",action(3,suggested,False)),
                             ("MarktPause",action(4,context,False)),("MarktRichtung",action(5,context,False)),
                             ("AktuellPause",action(6,recent_suggest,False)),("AktuellRichtung",action(7,recent_suggest,False))):
                r=profiles[name]
                r[("original","opposite","pause")[act]]+=1
                r["total_r"]+=(a,b,0)[act]
                if act!=2:
                    selected[name].append(((ea,eb)[act],(a,b)[act]))
            heapq.heappush(pending,(end,i,key,a,b,ctx))
        for name,r in profiles.items():
            r["total_r"]=round(r["total_r"],4)
            r.update(score(selected[name]))
        result[window]=dict(complete_pairs=len(rows),context_known=known,context_used=used,recent_used=recent_used,profiles=profiles)
    return dict(note="Separate Paar-Simulation je Fenster, mit Neustart des Lernstands. Keine echten Portfoliotrades. Retry-Kennzeichnung fehlt im Paarjournal, daher kein separater Retry-Schutz in dieser Simulation.",windows=result)

def report(data):
    def row(values,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in values)+"</tr>"
    lines=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima V205 · Paarvergleich</title>',
           '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1100px;padding:0 20px}h1,h2{color:#48dfba}table{border-collapse:collapse;width:100%;margin:16px 0 30px;background:#101f31}th,td{text-align:right;padding:10px;border-bottom:1px solid #223750}th:first-child,td:first-child{text-align:left}th{color:#a2b3c9}p{line-height:1.55}.note{color:#f6c56a}</style>',
           '<h1>ULTIMA · V205 Paarvergleich</h1>',
           '<p class="note">'+html.escape(data["note"])+'</p>',
           '<p>Jedes Fenster startet mit leerem Lernstand. Beide Fenster enthalten Dezember 2025. R stammt aus den simulierten Original- und Gegenrichtungspfaden. Keine Portfolio-Renditen oder Live-Freigabe.</p>']
    for window,r in data["windows"].items():
        title={"01":"Jan.–Dez. 2025","12":"Dez. 2025–Nov. 2026"}[window]
        lines.extend([f'<h2>{title} · {r["complete_pairs"]} Paare</h2>',
                      f'<p>Marktposition bekannt: {r["context_known"]}; kontextbezogen entschieden: {r["context_used"]}; jüngste Erfahrung verwendbar: {r["recent_used"]}.</p>',
                      '<table>',row(["Profil","Summe R","Original","Gegenrichtung","Pause","PF","DD R","Stress R","+ / − Monate"],"th")])
        for name,x in r["profiles"].items():
            lines.append(row([name,x["total_r"],x["original"],x["opposite"],x["pause"],x["pf"],x["closed_dd_r"],x["stress_r"],f'{x["positive_months"]} / {x["negative_months"]}']))
        lines.append("</table>")
        months=sorted({m for x in r["profiles"].values() for m in x["monthly"]})
        lines.extend(["<h3>Monatliche Summe R nach Pfadausstieg</h3>","<table>",row(["Monat",*r["profiles"]],"th")])
        for month in months:
            lines.append(row([month,*[x["monthly"].get(month,0) for x in r["profiles"].values()]]))
        lines.append("</table>")
    lines.append("<p>DD R ist der additive Rückgang aus abgeschlossenen simulierten Pfaden mit zeitgleicher Verrechnung. Stress R zieht zusätzlich 0,02 R je ausgewähltem Pfad ab. Offene Positionen, Margin und Kapitalentwicklung fehlen.</p>")
    lines.append("<p>Marktvarianten nutzen acht Kontexte aus M15/H1-Spannenposition und M15-Effizienz. Aktuell-Varianten nutzen höchstens die 60 letzten abgeschlossenen Paarergebnisse je Modul und Richtung. Alle Risikoregeln benötigen weiterhin einen eigenständigen MT5-Portfoliotest.</p></html>")
    return "\n".join(lines)

if __name__=="__main__":
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,help="Save an HTML and JSON snapshot")
    args=p.parse_args()
    data=run()
    if args.report:
        args.report.mkdir(parents=True,exist_ok=True)
        (args.report/"pair_benchmark.html").write_text(report(data),encoding="utf-8")
        (args.report/"pair_benchmark.json").write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(data,indent=2,ensure_ascii=False))
