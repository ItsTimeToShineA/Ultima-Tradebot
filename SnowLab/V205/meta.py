"""Chronological expert selection on simulated paired paths. Research only.

Experts make a prediction before the outcome is known. Each receives only
the payoff of that saved action, after both hypothetical paths have ended.
Selection uses a predeclared additional 0.02 R per chosen trade.
"""
from collections import defaultdict,deque,Counter
from dataclasses import dataclass,replace
from datetime import datetime,timezone
import heapq
import html
import json
from math import isfinite
from statistics import median
from .archive import ROOT,read
from .verify_mt5 import choice
from .pair_benchmark import score

EXPERTS=("Original","Pause","AktuellPause","AktuellRichtung","Richtung","120Pause","120Richtung")
META=("MetaGlobal","MetaModul")
FLOOR=30
COST=.02
WINDOWS=tuple(f"{i:02}" for i in range(1,13))

@dataclass(frozen=True)
class Pair:
    uid:int
    signal:int
    entry:int
    exit_a:int
    exit_b:int
    key:tuple
    a:float
    b:float

    @property
    def end(self):
        return max(self.exit_a,self.exit_b)

def load_window(root,key):
    path=root/"Marktphasen"/"Dynamik"/key
    tag=(path/"tag.txt").read_text().strip()
    if not tag.isalnum():
        raise ValueError("Invalid archive tag")
    rows=[]
    for i,r in enumerate(read(path/f"SNOW5_R1_{tag}_pairs.csv")):
        if r["status"]!="complete":
            continue
        x=Pair(i,int(r["signal_epoch"]),int(r["entry_epoch"]),int(r["exit_actual_epoch"]),
               int(r["exit_opposite_epoch"]),(r["module"],r["signal_side"]),float(r["R_actual"]),float(r["R_opposite"]))
        if not (x.signal<=x.entry<=min(x.exit_a,x.exit_b)) or not all(map(isfinite,(x.a,x.b))):
            raise ValueError("Invalid pair")
        rows.append(x)
    return rows

def pause(s):
    return 0 if s==0 else 2

def recommendations(parent,recent):
    a=choice(*parent)
    s60=recent[-60:]
    b=choice(len(s60),sum(x[0] for x in s60),sum(x[1] for x in s60))
    c=choice(len(recent),sum(x[0] for x in recent),sum(x[1] for x in recent))
    return (0,pause(a),pause(b),b,a,pause(c),c)

def expert_select(scores,minimum=FLOOR):
    """Stable ties follow EXPERTS order. All experts see the same candidates."""
    if len(scores)<minimum:
        return 0
    return max(range(len(EXPERTS)),key=lambda i:sum(x[i] for x in scores))

def credit(actions,a,b):
    return tuple((a,b,0)[x]-(COST if x!=2 else 0) for x in actions)

def decisions(rows):
    full=defaultdict(lambda:[0,0.,0.])
    recent=defaultdict(lambda:deque(maxlen=120))
    globally=deque(maxlen=120)
    local=defaultdict(lambda:deque(maxlen=60))
    pending=[]
    for x in sorted(rows,key=lambda x:(x.entry,x.uid)):
        while pending and pending[0][0]<x.entry:
            _,_,old,actions=heapq.heappop(pending)
            h=full[old.key]
            h[0]+=1;h[1]+=old.a;h[2]+=old.b
            recent[old.key].append((old.a,old.b))
            pts=credit(actions,old.a,old.b)
            globally.append(pts)
            local[old.key].append(pts)
        actions=recommendations(full[x.key],list(recent[x.key]))
        g=expert_select(globally)
        m=expert_select(local[x.key]) if len(local[x.key])>=FLOOR else g
        yield x,actions,g,m
        heapq.heappush(pending,(x.end,x.uid,x,actions))

def evaluate(rows,start=None,stop=None):
    paths=defaultdict(list)
    counts={n:Counter() for n in (*EXPERTS,*META)}
    picks={n:Counter() for n in META}
    for x,actions,g,m in decisions(rows):
        if (start is not None and x.entry<start) or (stop is not None and x.entry>=stop):
            continue
        picks["MetaGlobal"][EXPERTS[g]]+=1
        picks["MetaModul"][EXPERTS[m]]+=1
        for name,act in zip((*EXPERTS,*META),(*actions,actions[g],actions[m])):
            counts[name][("original","opposite","pause")[act]]+=1
            if act!=2:
                paths[name].append(((x.exit_a,x.exit_b)[act],(x.a,x.b)[act]))
    out={}
    for name in (*EXPERTS,*META):
        r=dict(counts[name],total_r=round(sum(y for _,y in paths[name]),4),**score(paths[name]))
        if name in META:
            r["picks"]=dict(picks[name])
        out[name]=r
    return out

def run(root=ROOT,windows=WINDOWS):
    result={}
    for key in windows:
        rows=load_window(root,key)
        result[key]=dict(pairs=len(rows),profiles=evaluate(rows))
    summary={}
    for name in (*EXPERTS,*META):
        values=[w["profiles"][name] for w in result.values()]
        baseline=[w["profiles"]["Original"] for w in result.values()]
        s=[r["stress_r"] for r in values]
        stress={}
        for cost in (.02,.05,.10):
            outcomes=[round(r["total_r"]-cost*r["trades"],4) for r in values]
            stress[f"{cost:.2f}"]=dict(positive=sum(x>0 for x in outcomes),minimum=min(outcomes),
                                       median=round(median(outcomes),4))
        summary[name]=dict(windows=len(s),positive=sum(x>0 for x in s),min_stress_r=min(s),
                           median_stress_r=round(median(s),4),max_stress_r=max(s),
                           max_dd_r=max(r["closed_dd_r"] for r in values),
                           better_than_original=sum(r["stress_r"]>b["stress_r"] for r,b in zip(values,baseline)),
                           min_trades=min(r["trades"] for r in values),max_trades=max(r["trades"] for r in values),cost_stress=stress)
    continuous=None
    if "01" in result and "12" in result:
        cutoff=int(datetime(2026,1,1,tzinfo=timezone.utc).timestamp())
        before=[x for x in load_window(root,"01") if x.entry<cutoff and x.end<cutoff]
        after=[replace(x,uid=x.uid+1000000) for x in load_window(root,"12") if x.entry>=cutoff]
        together=before+after
        continuous=dict(training_pairs=len(before),evaluation_pairs=len(after),
                        cutoff="2026-01-01",profiles=evaluate(together,start=cutoff))
    return dict(note="Überlappende zwölfmonatige Fenster mit frischem Lernstand. Ergebnisse sind Paar-Simulationen, keine Kontorenditen. Expertenbewertung nutzt zusätzlich 0,02 R je ausgewähltem Pfad. Wiederholte Daten sind keine unabhängigen Tests.",windows=result,summary=summary,continuous=continuous)

def report(data):
    def row(values,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in values)+"</tr>"
    names=list(data["summary"])
    lines=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima · Lernvergleich</title>',
           '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1280px;padding:0 20px}h1,h2{color:#48dfba}table{border-collapse:collapse;width:100%;margin:16px 0 30px;background:#101f31}th,td{text-align:right;padding:8px;border-bottom:1px solid #223750}th:first-child,td:first-child{text-align:left}th{color:#a2b3c9}p{line-height:1.55}.note{color:#f6c56a}</style>',
           '<h1>ULTIMA · Lernvergleich über zwölf rollierende Jahresfenster</h1>',
           '<p class="note">'+html.escape(data["note"])+'</p>',
           '<p>Jedes Fenster startet im angegebenen Monat 2025 mit leerem Lernstand und dauert zwölf Monate. Im Januarfenster endet die Auswertung im Dezember 2025, im Dezemberfenster im November 2026. Nur vollständig abgeschlossene Paare werden zum Lernen und zur Bewertung genutzt. Die Simulation berücksichtigt keine Portfolio-Konflikte, Lotgrößen oder Margin.</p>',
           '<h2>Robustheit nach zusätzlichen 0,02 R Ausführungskosten</h2>',
           '<table>',row(["Profil","Positive Fenster","Besser als Original","Minimum R","Median R","Maximum R","Höchster Pfad-DD R","Trades min–max"],"th")]
    for name,r in data["summary"].items():
        lines.append(row([name,f'{r["positive"]}/{r["windows"]}',r["better_than_original"],r["min_stress_r"],r["median_stress_r"],r["max_stress_r"],r["max_dd_r"],f'{r["min_trades"]}–{r["max_trades"]}']))
    lines.extend(["</table>","<h2>Kostensensitivität</h2>","<table>",row(["Profil","0,02 R: positiv / Median","0,05 R: positiv / Median","0,10 R: positiv / Median"],"th")])
    for name,r in data["summary"].items():
        lines.append(row([name,*[f'{v["positive"]}/{r["windows"]} · {v["median"]}' for v in r["cost_stress"].values()]]))
    lines.extend(["</table>","<h2>Einzelne Fenster · Stress-R</h2>","<table>",row(["Start",*names],"th")])
    for k,w in data["windows"].items():
        lines.append(row([f"2025-{k}",*[w["profiles"][n]["stress_r"] for n in names]]))
    lines.append("</table>")
    if data["continuous"] is not None:
        c=data["continuous"]
        lines.extend(["<h2>Jan.–Nov. 2026 mit weitergeführtem Lernstand</h2>",
                      f'<p>{c["training_pairs"]} abgeschlossene Paarergebnisse aus 2025, danach {c["evaluation_pairs"]} Kandidaten aus 2026. Überlappender Dezember wird nicht doppelt gezählt. Der Lernstand entwickelt sich auch während 2026 ausschließlich aus abgeschlossenen Beobachtungen weiter. Die Kontokonfigurationen der zugrunde liegenden Archive liefen getrennt.</p>',
                      "<table>",row(["Profil","R Summe","Stress R","DD R","Trades"],"th")])
        for name,r in c["profiles"].items():
            lines.append(row([name,r["total_r"],r["stress_r"],r["closed_dd_r"],r["trades"]]))
        lines.append("</table>")
    lines.extend(["<h2>Wie die automatische Auswahl funktioniert</h2>",
                  "<p>Sieben feste Experten empfehlen Originalrichtung, Gegenrichtung oder Pause anhand aller, der letzten 60 oder der letzten 120 bekannten Paarergebnisse pro Modul und Richtung. MetaGlobal nutzt die letzten 120 abgeschlossenen Empfehlungen marktweit. MetaModul nutzt die letzten 60 im jeweiligen Modul und in der jeweiligen Richtung, sofern mindestens 30 vorliegen; andernfalls nutzt es MetaGlobal. Jede Expertenentscheidung wird vor Kenntnis des Ergebnisses gespeichert. Erst wenn beide Pfade beendet sind, erhält jeder Experte seine eigene simulierte Belohnung nach 0,02 R Zusatzkosten.</p>",
                  "<p>Die Auswahl ist eine Offline-Forschungsvariante. Die rollierenden Datenfenster teilen große Teile derselben historischen Daten. Positive Werte sind keine Garantie für einen neuen Zeitraum.</p></html>"])
    return "\n".join(lines)

def main():
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path)
    p.add_argument("--windows",nargs="+",choices=WINDOWS,default=list(WINDOWS))
    a=p.parse_args()
    x=run(windows=a.windows)
    if a.report:
        a.report.mkdir(parents=True,exist_ok=True)
        (a.report/"meta_report.html").write_text(report(x),encoding="utf-8")
        (a.report/"meta_results.json").write_text(json.dumps(x,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(x,indent=2,ensure_ascii=False))

if __name__=="__main__":
    main()
