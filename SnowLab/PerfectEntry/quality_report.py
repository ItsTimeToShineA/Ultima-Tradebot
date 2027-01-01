"""Verify trade attribution and summarize the fixed K10 quality test."""
import json
from collections import Counter
from .quality import WINDOWS,NAMES,HERE
from .split import metrics
from .split_report import table
from SnowLab import desk
from SnowLab.V205 import mt5

def render():
    rows=json.loads((HERE/"quality.json").read_text("utf8"))
    if [(r["window"],r["variant"]) for r in rows]!=[(w,n) for w in WINDOWS for n in NAMES]:
        raise ValueError("Unvollständige Serie")
    html=(HERE/"report.html").read_text("utf8").split("<h1>")[0]
    html+="""<h1>K10 · Qualität des ersten Retests</h1>
<p>Jeweils 1.500 EUR, Hebel 1:20, MT5 mit echten Ticks. Jeder Monat beginnt mit eigenem Konto. Die K10-Zusatzeinstiege warten bei Sweeps bis zu sechs und bei Ausbrüchen bis zu zwölf Minuten. Q verlangt mindestens drei der fünf Merkmale. Die Schwelle wurde vor den Tests festgelegt.</p>
<ol><li>Impulskörper ab einer halben M1-ATR und Retest innerhalb von drei Minuten</li>
<li>Rücklauf höchstens eine Viertel-ATR über das Niveau hinaus</li>
<li>Schluss im stärksten Viertel der Kerze und stützender Docht ab einem Drittel oder Körper ab der halben Spanne</li>
<li>Übereinstimmender M5- und M15-Trend</li>
<li>Vorheriges Extrem aus 24 M5-Kerzen überschritten oder mindestens zwei geplante Stoppdistanzen Platz bis dorthin</li></ol>
<p>Der M15-Trend ist bereits Teil der Ausgangsregel. Der fünfte Punkt nutzt eine Näherung vor Ausführung. Beim ersten bestätigten Retest verfällt das Setup auch bei zu niedrigem Wert. Die Regeln gelten für beide Richtungen spiegelbildlich.</p>"""
    totals={n:[] for n in NAMES}
    for w in WINDOWS:
        values=[]
        for row in rows:
            if row["window"]!=w:continue
            n=row["variant"]
            path=next((mt5.ROOT/"Backtests/PerfectEntryQuality"/w/n).glob("*/"+row["archive"]))
            _,trades,_,_,_=desk.load(path)
            net={t["id"]:t["net"] for t in trades}
            pending=set()
            samples=[]
            scores=Counter()
            for e in desk.audit(path,"events"):
                if e["module"]!="10":continue
                k=(e["minute"],e["signal_side"])
                if e["stage"]=="PE_SCORE":scores[int(e["details"])]+=1
                if e["stage"]=="PE_NEW":pending.add(k)
                if e["stage"]=="FILL" and (k in pending or n=="Dynamik"):
                    pending.discard(k)
                    cash=net[e["details"]]
                    samples.append((cash,cash/float(e["planned_risk_cash"])))
            m=metrics([r for _,r in samples])
            expected=row["native" if n=="Dynamik" else "retests"]
            if m["n"]!=expected["n"] or (n.endswith("-Q") and sum(v for s,v in scores.items() if s>=3)!=row["new_signals"]):
                raise ValueError(n)
            totals[n].extend(samples)
            values.append([n,m["n"],m["win"],m["crv"],sum(x for x,_ in samples),row["trades"],row["net"],row["stressed_net"],row["dd"]])
        html+="<h2>"+("Mai" if w=="may" else "Juni")+" 2025</h2>"+table(["Test","K10¹","Treffer %¹","CRV¹","Netto €¹","Trades gesamt","Konto netto €","Kostenstress €","Max. DD %"],values)
    html+="<h2>Beide Monate · K10</h2>"
    combined=[]
    for n,pairs in totals.items():
        m=metrics([r for _,r in pairs])
        combined.append([n,m["n"],m["win"],m["crv"],sum(x for x,_ in pairs)])
    html+=table(["Test","K10¹","Treffer %¹","CRV¹","Netto €¹"],combined)
    html+="""<p>¹ Dynamik zeigt ursprüngliche K10-Trades. Die anderen Zeilen zeigen ausschließlich die zusätzlichen Retest-Trades. CRV ist der mittlere Gewinn in R geteilt durch den mittleren absoluten Verlust in R. R bezeichnet den beim Einstieg protokollierten Risikobetrag. Der Kostenstress belastet jedes Gold-Lot zusätzlich mit 8 €, jedes Index-Lot mit 2 €. Die Gesamtwerte enthalten auch veränderte Folgegeschäfte.</p>
<p>Mai und Juni wurden bereits im Projekt verwendet. Die Resultate dienen der Entwicklung. Das Experiment prüft die fünf Merkmale gemeinsam und erlaubt keine Aussage zum isolierten Beitrag eines einzelnen Merkmals.</p></html>"""
    (HERE/"quality.html").write_text(html,"utf8")
    print(combined)

if __name__=="__main__":render()
