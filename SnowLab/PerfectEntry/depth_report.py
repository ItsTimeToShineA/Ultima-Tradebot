"""Read-only, post-run K10 path analysis. No future data enters the EA."""
from .depth import names,windows,mt5
from .engine import HERE
from .split_report import table
from .split import metrics
from SnowLab import desk,lab
from statistics import median
import json

def replay(r):
    folder=next((mt5.ROOT/"Backtests/PerfectDepth"/r["window"]/r["variant"]).glob("*/"+r["archive"]))
    quality=next(folder.glob("*.htm")).read_text("utf16")
    if "<b>100% echter Ticks</b>" not in quality:
        raise ValueError(f"Tickqualität prüfen: {folder}")
    stats,trades,*_=desk.load(folder)
    bars={};signals=set();fills={}
    for e in desk.audit(folder,"events"):
        if e["module"]!="10":continue
        key=int(e["minute"]),e["signal_side"]
        if e["stage"]=="PATH_M1":
            bars[key[0]]=tuple(float(e[k]) for k in ("entry","sl","tp","lots"))
        if e["stage"]=="PE_NEW":
            age=int(e["details"].split()[1])
            assert (4<=age<=12 if r["variant"] in ("Spaeter","Beides") else 1<=age<=6)
            signals.add(key)
        if e["stage"]=="FILL":
            fills[e["details"]]=(key in signals,float(e["planned_risk_cash"]))
    exits={d["position_id"]:d["reason"] for d in desk.audit(folder,"deals") if d["entry_type"]=="1"}
    paths=[]
    for a in trades:
        if a["module"]!="10":continue
        new,risk=fills[a["id"]]
        if not new and r["variant"]!="Dynamik":continue
        d=1 if a["side"]=="Long" else -1
        p=a["price"];unit=abs(p-a["sl"])
        def excursion(t,n):
            block=[bars.get(t+i*60) for i in range(1,n+1)]
            if None in block:return None
            changes=[d*(v-p)/unit for b in block for v in b[1:3]]
            return max(0,max(changes)),max(0,-min(changes)),d*(block[-1][3]-block[0][0])/unit
        t=a["t"];u=a["u"]
        pre=excursion(t-900,15) if t%60==0 else None
        after=excursion(t,15) if t%60==0 else None
        sl=exits[a["id"]]=="4"
        recovery=excursion(((u+59)//60)*60,60) if sl else None
        start=(t+59)//60*60
        minutes=(u-start)//60
        held=excursion(start,minutes) if minutes>0 else None
        paths.append(dict(held=held,time=a["entry"],side=a["side"],net=a["net"],R=a["net"]/risk,
                          pre=pre,after=after,sl=sl,recovery=recovery))
    assert len(paths)==(r["modules"]["K10"] if r["variant"]=="Dynamik" else r["retests"]["n"])
    return paths,[lab.stamp(stats[k+"_observed_epoch"]) for k in ("first","last")]

def summary(label,paths):
    m=metrics([p["R"] for p in paths])
    return [label,len(paths),m["win"],m["crv"],sum(p["net"] for p in paths)]

def movements(label,paths):
    pairs=[p for p in paths if p["pre"] and p["after"]]
    rec=[p["recovery"][0] for p in paths if p["recovery"]]
    def mid(k,i):return median(p[k][i] for p in pairs) if pairs else None
    return [label,len(pairs),mid("pre",2),mid("after",0),mid("after",1),mid("after",2),
            sum(p["sl"] for p in paths),len(rec),sum(x>0 for x in rec),sum(x>=1 for x in rec)]

def render():
    rows=sum([json.loads((HERE/f).read_text("utf8")) for f in ("depth.json","depth_fresh.json")],[])
    assert [(r["window"],r["variant"]) for r in rows]==[(w,n) for w in [*windows,"fresh"] for n in names]
    data={};times={};accounts=[]
    for r in rows:
        w,n=r["window"],r["variant"]
        paths,span=replay(r)
        assert times.setdefault(w,span)==span
        data[w,n]=paths
        accounts.append([r["start"],n,r["account"],r["trades"],r["win_pct"],r["payoff_R"],r["dd"],r["net"],r["stressed_net"],len(paths)])
    original=json.loads((HERE/"liquidity.json").read_text("utf8"))
    for control in original:
        if control["window"] not in windows:continue
        row=next(r for r in rows if (r["window"],r["variant"])==(control["window"],control["variant"]))
        for key in ("net","trades","dd","modules"):
            assert row[key]==control[key],(row["variant"],key)
    combined={n:sum([data[w,n] for w in windows],[]) for n in names}
    stats=[summary(n,combined[n]) for n in names]
    fresh=[summary(n,data["fresh",n]) for n in names]
    moves=[movements(n,combined[n]) for n in names]
    for n in names[:2]:
        for win in (True,False):
            moves.append(movements(n+(" Gewinn" if win else " Verlust"),[p for p in combined[n] if (p["net"]>0)==win and p["net"]]))
    print(times,stats,fresh,moves,sep="\n")
    html=(HERE/"report.html").read_text("utf8").split("<h1>")[0]
    html+="""<h1>K10 · Tiefe und Zeitpunkt des Retests</h1>
    <p>MT5 mit echten Broker-Ticks, 1.500 je Konto und Hebel 1:20. Dynamik handelt unverändert. Liquiditaet ergänzt einen Retest nach 1–6 Minuten. Tiefer verlangt zusätzlich ein Überschreiten der Marke um mindestens 0,25 M1-ATR mit Rückeroberung. Spaeter prüft Minuten 4–12. Beides kombiniert die Bedingungen. Risiko und Ausstieg bleiben gleich.</p>
    <h2>Welche K10-Trades kamen zum Zug?</h2><p>Bei Dynamik zählen alle ursprünglichen K10-Trades, sonst nur die zusätzlichen Einstiege der jeweiligen Variante. Varianten überschneiden sich. Das CRV vergleicht mittlere Gewinne und Verluste nach Kosten, jeweils geteilt durch das geplante Geldrisiko. Ohne beide Gruppen bleibt es offen.</p>"""
    head=["Variante","Trades","Treffer %","CRV in R","Netto"]
    html+="<p><b>Dynamik bleibt Referenz.</b> Der spätere Retest liegt über vier separate Konten 1,32 € vor Dynamik. Seine sechs zusätzlichen Trades verloren selbst 12,37 €. Im neuen Goldfenster blockierte die Kostengrenze beide tieferen Signale. Keine Variante erhielt eine unabhängige Bestätigung.</p>"
    html+="<h3>Vier bekannte Fenster · EUR</h3>"+table(head,stats)
    html+="<h3>Separater Gold-Test · 05.07.2022 · USD</h3>"+table(head,fresh)
    html+="<p>Der Tag liegt zwischen archivierten Testläufen. Das damalige Gold-Profil nutzt weniger Module. Dezember 2026 war bereits Teil der V206-Forschung und zählt zu den bekannten Daten.</p>"
    html+="<h2>Kursverlauf in den bekannten Fenstern</h2>"+table(["Gruppe","Paare","Vorher","Günstig","Ungünstig","Danach","SL","SL komplett","Zurück über Einstieg","+1 R erreicht"],moves)
    html+="""<p>Mediane aus lückenlosen 15 Minuten vor und nach dem Einstieg. Vorher und danach zeigen die gerichtete Bewegung vom ersten Eröffnungs- zum letzten Schlusskurs. Günstig und ungünstig messen maximale Ausschläge ab Ausführung in Einheiten des ursprünglichen Stop-Abstands. M1-Kurse sind keine ausführbaren Gegenkurse. Die Beobachtung läuft unabhängig vom Ausstieg weiter. Nach Stop-Loss zählen die nächsten 60 vollen M1-Kerzen mit vollständiger Abdeckung, in Handelsrichtung betrachtet. Fehlende Randzeiten sind ausgeschlossen. Dies simuliert keine Änderung des Stops.</p>"""
    losses=[]
    for n,group in combined.items():
        lost=[p for p in group if p["net"]<0]
        values=[p["held"][0] for p in lost if p["held"]]
        losses.append([n,len(lost),len(values),median(values) if values else None,
                       sum(v>=.5 for v in values),sum(v>=1 for v in values)])
    html+="<h2>Wie weit liefen Verlusttrades zwischenzeitlich ins Plus?</h2>"+table(
        ["Gruppe","Verluste","Messbar","Median in R","Ab 0,5 R","Ab 1 R"],losses)
    html+="<p>Nur vollständige Minuten zwischen Einstieg und Ausstieg. Die letzte angebrochene Minute fehlt absichtlich, damit spätere Bewegungen nicht als offene Gewinne zählen. Das kann die Ausschläge unterschätzen.</p>"
    print(losses)
    html+="<h2>Gesamtkonto je Lauf</h2>"+table(["Beginn","Variante","Währung","Trades","Treffer %","CRV in R","Equity-DD %","Netto","Kostenstress","K10 wie oben"],accounts)
    html+="<p>Stress zieht zusätzlich 8 Kontoeinheiten pro Gold-Lot bzw. 2 pro Index-Lot ab. Weitere Positionen können sich durch Kapitalbindung verändern.</p>"
    html+="<h2>Beobachtete Brokerzeiten</h2>"+table(["Start","Ende"],times.values())
    (HERE/"depth.html").write_text(html+"</html>","utf8")

if __name__=="__main__":render()
