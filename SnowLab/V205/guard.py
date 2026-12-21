"""Offline cost-aware learning and execution-cap sensitivity on archived pairs.

The new rules are research candidates, not an EA or a portfolio simulation.
The cost assumption is fixed in advance for rule evaluation (0.05 R).
"""
from collections import defaultdict,deque,Counter
from dataclasses import replace
from datetime import datetime,timezone
from math import sqrt
from statistics import median
import heapq
import html
import json
from .meta import load_window,WINDOWS,ROOT
from .verify_mt5 import choice
from .pair_benchmark import score

COST=.05
COSTS=(.02,.05,.10)
CAPS=(0,1,3)
NAMES=("Original","Pause","120Pause","AktuellRichtung","NetPause","NetPause120",
       "NetRichtung120","KonsensPause","VorsichtRichtung120")

def net_choice(n,a,b,reverse=False):
    if n<30:
        return 0
    return max((0,1,2) if reverse else (0,2),key=lambda j:(a-COST*n,b-COST*n,0)[j])

def conservative(rows):
    """One estimated standard error is a heuristic penalty, not a confidence interval."""
    n=len(rows)
    if n<30:
        return 0
    def bounds(values):
        avg=sum(values)/n
        err=sqrt(sum((v-avg)**2 for v in values)/(n*(n-1)))
        return avg-err
    a,b=zip(*rows)
    lower_a,lower_b=bounds(a)-COST,bounds(b)-COST
    flip_edge=bounds([y-x for x,y in rows])
    if lower_b>0 and flip_edge>0:
        return 1
    return 0 if lower_a>0 else 2

def decisions(rows):
    history=defaultdict(lambda:[0,0.,0.])
    recent=defaultdict(lambda:deque(maxlen=120))
    pending=[]
    for x in sorted(rows,key=lambda x:(x.entry,x.uid)):
        while pending and pending[0][0]<x.entry:
            _,_,old=heapq.heappop(pending)
            h=history[old.key]
            h[0]+=1;h[1]+=old.a;h[2]+=old.b
            recent[old.key].append((old.a,old.b))
        n,a,b=history[x.key]
        xs=list(recent[x.key]);last=xs[-60:]
        rn,ra,rb=len(xs),sum(v[0] for v in xs),sum(v[1] for v in xs)
        ca=choice(n,a,b);cr=choice(rn,ra,rb)
        c60=choice(len(last),sum(v[0] for v in last),sum(v[1] for v in last))
        na=net_choice(n,a,b);nr=net_choice(rn,ra,rb)
        yield x,(0,0 if ca==0 else 2,0 if cr==0 else 2,c60,
                 na,nr,net_choice(rn,ra,rb,True),0 if na==nr==0 else 2,conservative(xs))
        heapq.heappush(pending,(x.end,x.uid,x))

def evaluate(rows,start=None):
    """Reserve simulated slots until the selected path ends. Keep observing all candidates.
    Entries in the same second follow original journal order. No future exits
    are used to choose a path, only to release capacity when time advances.
    """
    profiles={cap:{n:dict(paths=[],active=[],pause=0,blocked=0,original=0,opposite=0) for n in NAMES} for cap in CAPS}
    for x,actions in decisions(rows):
        for cap,ps in profiles.items():
            for n,act in zip(NAMES,actions):
                p=ps[n]
                active=p["active"]
                while active and active[0]<x.entry:
                    heapq.heappop(active)
                # Warm-up runs also occupy capacity; count only the evaluation period.
                count=start is None or x.entry>=start
                if act==2:
                    p["pause"]+=count
                    continue
                if cap and len(active)>=cap:
                    p["blocked"]+=count
                    continue
                end,r=(x.exit_a,x.exit_b)[act],(x.a,x.b)[act]
                if cap:
                    heapq.heappush(active,end)
                if count:
                    p["paths"].append((end,r))
                    p[("original","opposite")[act]]+=1
    out={}
    for cap,ps in profiles.items():
        out[str(cap)]={}
        for n,p in ps.items():
            vals=p["paths"]
            metrics={}
            for cost in COSTS:
                adjusted=[(t,r-cost) for t,r in vals]
                s=score(adjusted)
                metrics[f"{cost:.2f}"]=dict(r=round(sum(r for _,r in adjusted),4),
                    dd_r=s["closed_dd_r"],pf=s["pf"],positive_months=s["positive_months"],negative_months=s["negative_months"])
            out[str(cap)][n]=dict(trades=len(vals),pause=p["pause"],blocked=p["blocked"],
                                 original=p["original"],opposite=p["opposite"],costs=metrics)
    return out

def run(root=ROOT):
    data={}
    for k in WINDOWS:
        pairs=load_window(root,k)
        data[k]={"pairs":len(pairs),"profiles":evaluate(pairs)}
    summary={}
    for cap in CAPS:
        key=str(cap)
        summary[key]={}
        for name in NAMES:
            vals=[x["profiles"][key][name] for x in data.values()]
            stats={}
            for cost in COSTS:
                c=f"{cost:.2f}"
                points=[x["costs"][c]["r"] for x in vals]
                stats[c]=dict(positive=sum(r>0 for r in points),minimum=min(points),
                              median=round(median(points),4),max_dd=max(x["costs"][c]["dd_r"] for x in vals))
            summary[key][name]=dict(costs=stats,trades_min=min(r["trades"] for r in vals),
                trades_max=max(r["trades"] for r in vals),blocked_min=min(r["blocked"] for r in vals),
                blocked_max=max(r["blocked"] for r in vals))
    cutoff=int(datetime(2026,1,1,tzinfo=timezone.utc).timestamp())
    before=[x for x in load_window(root,"01") if x.entry<cutoff and x.end<cutoff]
    after=[replace(x,uid=x.uid+1000000) for x in load_window(root,"12") if x.entry>=cutoff]
    return dict(note="Bekannte überlappende Entwicklungsfenster; ausschließlich vollständige simulierte Pfade. Kein Portfoliotest, keine Live-Freigabe.", windows=data,
                summary=summary,continuous=dict(training=len(before),evaluation=len(after),profiles=evaluate(before+after,start=cutoff)))

def report(data):
    def row(vals,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in vals)+"</tr>"
    parts=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima · Robustheit</title>',
           '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1300px;padding:0 20px}h1,h2{color:#48dfba}table{border-collapse:collapse;width:100%;margin:16px 0 30px;background:#101f31}th,td{text-align:right;padding:8px;border-bottom:1px solid #223750}th:first-child,td:first-child{text-align:left}th{color:#a2b3c9}p{line-height:1.55}.note{color:#f6c56a}</style>',
           '<h1>ULTIMA · Kosten und parallele Pfade</h1>',
           '<p class="note">'+html.escape(data["note"])+'</p>',
           '<p>Der Lernstand verwendet nur zuvor vollständig abgeschlossene Paare. Die vier Referenzen bleiben unverändert. NetPause nutzt ausschließlich die Originalrichtung, wenn ihr historischer mittlerer Pfadertrag nach 0,05 R Zusatzkosten nicht negativ ist. NetPause120 und NetRichtung120 begrenzen das Gedächtnis auf 120. KonsensPause verlangt Zustimmung beider Pausenmodelle. VorsichtRichtung120 zieht zusätzlich einen geschätzten Standardfehler vom Mittelwert ab und verlangt für die Umkehr einen positiven gepaarten Vorsprung nach einem Standardfehler. Dieser Abschlag ist eine Heuristik, kein statistischer Signifikanznachweis. Alle Varianten handeln in der ersten Lernphase unter 30 Paaren wie Original.</p>',
           '<p>Kapazitätsgrenzen gelten für sämtliche simulierten Goldpfade unabhängig vom Modul. Bei ausgelasteter Kapazität entfallen neue Einträge. Beobachtungen laufen dennoch für alle Kandidaten weiter. Gleichzeitige Ausstiege geben Slots erst in einer späteren Sekunde frei. Keine Lots, Margin, Wiedereinstiegs- oder Kontokonfliktregeln; auch ein echtes Portfolio mit 1 oder 3 Positionen kann andere Ergebnisse erzielen.</p>']
    for cap,ps in data["summary"].items():
        parts.extend([f'<h2>{("Keine Slotgrenze" if cap=="0" else "Maximal "+cap+" offene Pfade")} · zwölf Fenster</h2>','<table>',
                      row(["Profil","Positiv 0,02 R","Median R","Positiv 0,05 R","Minimum R","Median R","Max. DD R","Positiv 0,10 R","Median R","Ausgelassene min–max"],"th")])
        for name,p in ps.items():
            a,b,c=(p["costs"][k] for k in ("0.02","0.05","0.10"))
            parts.append(row([name,a["positive"],a["median"],b["positive"],b["minimum"],b["median"],b["max_dd"],c["positive"],c["median"],f'{p["blocked_min"]}–{p["blocked_max"]}']))
        parts.append("</table>")
    parts.extend(['<h2>Fortgeführtes Lernen · Januar–November 2026</h2>','<p>2025 aus Fenster 01, 2026 aus Fenster 12. Keine doppelten Einträge durch Überlappung. Entwicklungsdaten, keine unabhängige Validierung. Kosten 0,05 R.</p>',
                  '<table>',row(["Profil","Ohne Grenze: R / DD","1 Pfad: R / DD","3 Pfade: R / DD"],"th")])
    for name in NAMES:
        metrics=[data["continuous"]["profiles"][str(cap)][name]["costs"]["0.05"] for cap in CAPS]
        parts.append(row([name,*[f'{m["r"]} / {m["dd_r"]}' for m in metrics]]))
    parts.extend(['</table>','<p>DD R ist der additive Rückgang geschlossener Pfade einschließlich Stresskosten, kein Equity-Drawdown. Alle Fenster teilen historische Daten. Kursrisiko, Spreadspitzen und Kontorendite müssen separat im MT5-Strategietester geprüft werden.</p></html>'])
    return "\n".join(parts)

def main():
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,default=Path(__file__).parent)
    args=p.parse_args()
    data=run()
    args.report.mkdir(parents=True,exist_ok=True)
    (args.report/"guard_results.json").write_text(json.dumps(data,separators=(",",":"),ensure_ascii=False,allow_nan=False),encoding="utf-8")
    (args.report/"guard_report.html").write_text(report(data),encoding="utf-8")
    print(args.report/"guard_report.html")

if __name__=="__main__":
    main()
