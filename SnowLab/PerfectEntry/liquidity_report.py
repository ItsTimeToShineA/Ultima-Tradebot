"""Trace each supplemental fill back to a sweep and a later break."""
from collections import Counter, defaultdict
from .liquidity import HERE, WINDOWS, mt5
from .split import metrics
from .split_report import table
from SnowLab import desk, lab
import json

def replay(row):
    folder=next((mt5.ROOT/"Backtests/PerfectLiquidity"/row["window"]/row["variant"]).glob("*/"+row["archive"]))
    stats,trades,_,_,_=desk.load(folder)
    first,last=[lab.stamp(stats[k+"_observed_epoch"]) for k in ("first","last")]
    if row["window"]=="extended" and first<"2026-12-21 04:05":
        raise ValueError(first)
    cash={t["id"]:t["net"] for t in trades}
    stages=Counter()
    sweeps,breaks,pending={},{},{}
    fills=[]
    for e in desk.audit(folder,"events"):
        if e["module"]!="10":continue
        d=e["signal_side"]
        t=int(e["minute"])
        s=e["stage"]
        stages[s]+=1
        if s=="PE_SWEEP":
            sweeps[d]=t
            breaks.pop(d,None)
        elif s=="PE_BREAK":
            delay=t-sweeps[d]
            if not 60<=delay<=360 or delay!=60*int(e["details"]):raise ValueError(e)
            breaks[d]=t
        elif s=="PE_TOUCH":
            if not 60<=t-breaks[d]<=360:raise ValueError(e)
        elif s=="PE_NEW":
            mode,delay=e["details"].split()
            if t-breaks[d]!=60*int(delay) or not 1<=int(delay)<=6:raise ValueError(e)
            pending[t,d]=(mode,sweeps[d],breaks[d])
        elif s=="FILL" and (t,d) in pending:
            mode,sweep,br=pending.pop((t,d))
            net=cash[e["details"]]
            fills.append([mode,lab.stamp(sweep),lab.stamp(br),lab.stamp(t),"Long" if d=="1" else "Short",
                          net,net/float(e["planned_risk_cash"])])
    if len(fills)!=row["retests"]["n"]:raise ValueError("Fill count")
    return first,last,[stages[k] for k in ("PE_SWEEP","PE_BREAK","PE_TOUCH","PE_NEW")],fills

def render():
    rows=json.loads((HERE/"liquidity.json").read_text())
    if [(r["window"],r["variant"]) for r in rows]!=[(w,n) for w in WINDOWS for n in ("Dynamik","Liquiditaet")]:
        raise ValueError("Unvollständige Serie")
    verified=json.loads((HERE/"extended.json").read_text())
    if [r["variant"] for r in verified]!=["Dynamik","Liquiditaet"]:
        raise ValueError("Missing confirmation")
    rows=rows[:-2]+verified
    overview,flow,journal=[],[],[]
    groups=defaultdict(list)
    periods={}
    for row in rows:
        first,last,counts,fills=replay(row)
        key=row["window"]
        if periods.setdefault(key,(first,last))!=(first,last):raise ValueError("Different tick windows")
        candidate=row["variant"]=="Liquiditaet"
        name="K10 erweitert" if candidate else "Dynamik"
        overview.append([row["start"],name,row["trades"],row["net"],row["stressed_net"],row["dd"],row["win_pct"],row["payoff_R"]])
        if candidate:
            flow.append([first,last,*counts,len(fills),sum(f[-2] for f in fills)])
            for mode,*values in fills:
                label="Mit Trend" if mode=="trend" else "Gegen Trend"
                groups[(key=="extended",label)].append(values)
                journal.append([label,*values])
    html=(HERE/"report.html").read_text("utf8").split("<h1>")[0]
    html+="""<h1>K10 · Fehlausbruch, Strukturbruch und Retest</h1>
<p>Vier paarweise Vergleiche mit je 1.500 € Startkapital, Hebel 1:20 und echten MT5-Brokerticks. Die Erweiterung ergänzt Dynamik um K10-Einstiege. Die regulären Signale und die bisherigen Regeln für Positionsgrößen und Ausstiege gelten weiter.</p>
<h2>Portfolioergebnisse</h2>"""
    html+=table(["Beginn","Variante","Trades","Netto €","Stress €","Equity-DD %","Treffer %","CRV in R"],overview)
    html+="""<p>Netto umfasst die gebuchten Gewinne, Verluste und Kosten. Der Stresstest zieht je gehandeltem Gold-Lot weitere 8 € und je Index-Lot 2 € ab. Das realisierte CRV vergleicht mittlere Gewinne mit mittleren absoluten Verlusten, jeweils relativ zum geplanten Anfangsrisiko pro Trade.</p>
<h2>Welche Setups führten zu einem Trade?</h2>"""
    html+=table(["Erster Tick","Letzter Tick","Sweeps","Brüche","Retests","Signale","Ausgeführt","Direkt netto €"],flow)
    html+="<p>Direkt netto zählt nur zusätzliche Positionen. Andere Einstiege können sich durch belegte Handelsplätze und geänderte Positionsgrößen verschieben. Die drei Monate sind bekannte Entwicklungsdaten. Am 21.12.2026 endeten vier frühere MT5-Läufe um 04:01 Uhr. Die neue Handelsphase beginnt um 04:05 Uhr Brokerzeit. Vorlaufkerzen dienen der Indikatorberechnung.</p>"
    chunks=[]
    for (fresh,label),entries in sorted(groups.items()):
        m=metrics([v[-1] for v in entries])
        chunks.append(["21. Dezember" if fresh else "Drei Monate",label,m["n"],m["win"],m["crv"],sum(v[-2] for v in entries)])
    html+="<p>Die ersten zwei Dezemberläufe lieferten nur eine Minute ab 04:05 Uhr. Für die Wiederholung wurde der Folgetag geladen und die Simulation ab Mitternacht gestoppt. Nur die Wiederholung zählt im Vergleich. Die 14 tatsächlich ausgeführten Zusatzeinstiege der drei Monate erzielten vier Gewinne und insgesamt −50,34 € bei einem realisierten CRV von 0,63.</p>"
    html+="<h2>Neue Trades nach M15-Trend beim Sweep</h2>"+table(["Zeitraum","Richtung","Trades","Treffer %","CRV in R","Netto €"],chunks)
    html+="""<h2>Einstiegsregeln</h2><ol>
<li>Eine Liquiditätszone wird aus dem Extrem der letzten 20 abgeschlossenen M1-Kerzen und einer zweiten Berührung in höchstens 0,2 ATR Abstand abgeleitet. Die Berührungen liegen mindestens drei Minuten auseinander.</li>
<li>Der Kurs überschreitet das Extrem und schließt wieder innerhalb der Spanne. Das gegenüberliegende Extrem der vier vorherigen Kerzen wird als Strukturmarke gespeichert.</li>
<li>Eine spätere M1-Kerze schließt innerhalb von sechs Minuten jenseits der Marke. Ihr Körper beträgt mindestens 0,35 ATR in Signalrichtung.</li>
<li>Der Kurs berührt die Marke innerhalb weiterer sechs Minuten und schließt auf der Ausbruchsseite in Signalrichtung. Die K10-Prüfungen für Abstand, Kosten und Risiko entscheiden über die Ausführung.</li></ol>
<details><summary>Journal der zusätzlichen Einstiege</summary>"""
    html+=table(["M15","Sweep","Bruch","Retest","Seite","Netto €","R"],journal)+"</details></html>"
    (HERE/"liquidity.html").write_text(html,"utf8")
    print(flow,chunks)

if __name__=="__main__":render()
