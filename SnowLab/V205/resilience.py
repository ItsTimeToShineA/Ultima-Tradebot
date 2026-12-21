"""Fixed operational stress cases on the known archived pair simulations.

The experiments alter signal availability, ordering, outcome availability and
costs, not the underlying market. These are sensitivity tests, not independent
observations or estimates of real infrastructure failures.
"""
from collections import defaultdict
from dataclasses import replace
from random import Random
from statistics import median
import html
import json
from .meta import ROOT,WINDOWS,load_window
from .diagnostics import timeline,CUTOFF
from .capacity import evaluate

PROFILES=("Original1","NetPause1","Hierarchie1","Hierarchie2","Hierarchie3","Selektiv2","Selektiv3")
SCENARIOS=("Originaldaten","Gleiche Sekunde umgekehrt","60 Sekunden Verzögerung",
           "300 Sekunden Verzögerung","Zusatzkosten 0,10 R",
           "10% Signalausfall S1","10% Signalausfall S2","10% Signalausfall S3",
           "Kostenstoß S1","Kostenstoß S2","Kostenstoß S3",
           "Kombiniert S1","Kombiniert S2","Kombiniert S3")
SEEDS=(101,202,303)

def perturb(rows,scenario):
    if scenario not in SCENARIOS:
        raise ValueError("Unknown stress scenario")
    rows=sorted(rows,key=lambda x:(x.entry,x.uid))
    if scenario=="Originaldaten":
        return rows
    if scenario=="Gleiche Sekunde umgekehrt":
        return [replace(x,uid=-x.uid) for x in rows]
    if scenario.endswith("Sekunden Verzögerung"):
        lag=int(scenario.split()[0])
        return [replace(x,exit_a=x.exit_a+lag,exit_b=x.exit_b+lag) for x in rows]
    if scenario=="Zusatzkosten 0,10 R":
        return [replace(x,a=x.a-.10,b=x.b-.10) for x in rows]
    seed=SEEDS[int(scenario[-1])-1]
    rng=Random(seed)
    miss=scenario.startswith(("10%","Kombiniert"))
    shock=scenario.startswith(("Kostenstoß","Kombiniert"))
    # Select whole broker days, rather than preferring profitable/loss-making signals.
    shock_days={}
    for day in sorted({x.entry//86400 for x in rows}):
        shock_days[day]=rng.random()<.20
    output=[]
    for x in rows:
        if miss and rng.random()<.10:
            continue
        extra=.15 if shock and shock_days[x.entry//86400] else 0
        lag=60 if scenario.startswith("Kombiniert") else 0
        output.append(replace(x,a=x.a-extra,b=x.b-extra,exit_a=x.exit_a+lag,exit_b=x.exit_b+lag))
    return output

def slim(result):
    return {p:dict(r=result[p]["costs"]["0.05"]["r"],dd=result[p]["costs"]["0.05"]["dd"],
                   trades=result[p]["accept"]) for p in PROFILES}

def run(root=ROOT):
    windows={}
    for k in WINDOWS:
        pairs=load_window(root,k)
        windows[k]={}
        for s in SCENARIOS:
            rows=perturb(pairs,s)
            windows[k][s]=dict(candidates=len(rows),profiles=slim(evaluate(rows)))
    summary={}
    for s in SCENARIOS:
        summary[s]={}
        for p in PROFILES:
            xs=[w[s]["profiles"][p] for w in windows.values()]
            summary[s][p]=dict(positive=sum(x["r"]>0 for x in xs),
                minimum=min(x["r"] for x in xs),median=round(median(x["r"] for x in xs),4),
                max_dd=max(x["dd"] for x in xs))
    rows,n0,n1,excluded=timeline(root)
    continuous={}
    for s in SCENARIOS:
        modified=perturb(rows,s)
        continuous[s]=dict(candidates=sum(x.entry>=CUTOFF for x in modified),profiles=slim(evaluate(modified,start=CUTOFF)))
    aggregate={}
    for p in PROFILES:
        stressed=[summary[s][p] for s in SCENARIOS[1:]]
        combined=[summary[s][p] for s in SCENARIOS if s.startswith("Kombiniert")]
        aggregate[p]=dict(worst=min(x["minimum"] for x in stressed),
            positive_cases=sum(x["positive"] for x in stressed),
            total_cases=len(stressed)*len(WINDOWS),
            max_dd=max(x["max_dd"] for x in stressed),
            combined_worst=min(x["minimum"] for x in combined),
            min_2026=min(continuous[s]["profiles"][p]["r"] for s in SCENARIOS[1:]))
    return dict(note="Sensitivität bekannter Entwicklungsdaten. Wiederverwendete, überlappende Fenster; keine unabhängigen Tests, keine Kontorenditen.",
                windows=windows,summary=summary,continuous=continuous,aggregate=aggregate,n2025=n0,n2026=n1,boundary=excluded)

def report(data):
    def row(vals,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in vals)+"</tr>"
    parts=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima · Stressprüfung</title>',
           '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1280px;padding:0 20px}h1,h2{color:#48dfba}table{border-collapse:collapse;width:100%;margin:16px 0 30px;background:#101f31}th,td{text-align:right;padding:8px;border-bottom:1px solid #223750}th:first-child,td:first-child{text-align:left}th{color:#a2b3c9}p{line-height:1.55}.note{color:#f6c56a}</style>',
           '<h1>ULTIMA · Operative Stresstests</h1>',
           '<p class="note">'+html.escape(data["note"])+'</p>',
           '<p>13 feste Störungen plus Referenz: Umkehr der Reihenfolge zeitgleicher Einträge und Abschlüsse; 60 bzw. 300 Sekunden Verzögerung der hypothetischen Abschlüsse (keine neue Kursbewegung); 0,10 R Mehrkosten auf jedem Pfad; 10 Prozent zufälliger Signalausfall; 0,15 R Kostenstoß auf zufällig ausgewählten etwa 20 Prozent der Brokertage; Kombination aus Ausfall, Kostenstoß und 60 Sekunden Verzögerung. Zufallsszenarien verwenden drei feste Startwerte. Ausfälle betreffen sowohl Lern- als auch Handelsdaten. Mehrkosten verändern das spätere Lernlabel und werden je Pfad einmal abgezogen. Der ursprüngliche 0,05-R-Zusatzkostenpuffer wird weiterhin separat verrechnet. Die Störungen sind hypothetisch und keine real gemessenen Ausfallraten.</p>',
           '<h2>Alle Störungen zusammen</h2>','<table>',row(["Profil","Positive Fälle","Schlechtestes Fenster R","Höchster Pfad-DD R","Kombiniert: Minimum R","2026: Minimum R"],"th")]
    for p,g in data["aggregate"].items():
        parts.append(row([p,f'{g["positive_cases"]}/{g["total_cases"]}',g["worst"],g["max_dd"],g["combined_worst"],g["min_2026"]]))
    parts.extend(['</table>','<h2>Szenarien · schlechtestes von 12 Fenstern in R</h2>','<table>',row(["Szenario",*PROFILES],"th")])
    for s,g in data["summary"].items():
        parts.append(row([s,*[g[p]["minimum"] for p in PROFILES]]))
    parts.extend(['</table>','<h2>Fortgeführte Beobachtung 2026 · Pfadertrag nach Kosten</h2>',
        f'<p>{data["n2025"]} bekannte Paare im ersten Zeitabschnitt 2025, {data["n2026"]} im zweiten 2026 vor simulierten Ausfällen. Zeitabschnitte stammen aus getrennten Archivläufen. Der Lernstand wird im Replay chronologisch fortgeführt.</p>',
        '<table>',row(["Szenario",*PROFILES],"th")])
    for s,g in data["continuous"].items():
        parts.append(row([s,*[g["profiles"][p]["r"] for p in PROFILES]]))
    parts.extend(['</table>','<p>Pfad-DD ist ein additiver Rückgang geschlossener R-Ergebnisse, kein Equity-Drawdown. Fehlende Tickpfade, Margin, Positionsgrößen und tatsächliche Konfliktregeln bleiben unmodelliert. Die Testprofile erhalten keine Live-Freigabe.</p></html>'])
    return "\n".join(parts)

def main():
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,default=Path(__file__).parent)
    args=p.parse_args()
    data=run()
    args.report.mkdir(parents=True,exist_ok=True)
    (args.report/"resilience_results.json").write_text(json.dumps(data,separators=(",",":"),ensure_ascii=False,allow_nan=False),encoding="utf-8")
    (args.report/"resilience_report.html").write_text(report(data),encoding="utf-8")
    print(args.report/"resilience_report.html")

if __name__=="__main__":
    main()
