"""Audit closed-bar masks and actual fills separately from portfolio effects."""
import json
from .impulse import HERE,mt5,names
from .impulse_check import test,rest
from .split_report import table
from SnowLab import desk,lab

def describe(n):
    if not n.startswith("V2"):return n
    mask=int(n[3:])
    return n+" · "+("".join(c for i,c in enumerate("MAWBR") if mask & (1<<i)) or "Warten")

def audit(r):
    n=r["variant"]
    p=next((mt5.ROOT/"Backtests/PerfectImpulse"/r["window"]/n).glob("*/"+r["archive"]))
    stats,trades,*_=desk.load(p)
    span=[lab.stamp(stats[k+"_observed_epoch"]) for k in ("first","last")]
    if r["window"]=="rest":
        assert span[0]>="2026-12-21 04:02" and span[1]<"2026-12-21 04:05"
    assert "100% echter Ticks" in next(p.glob("*.htm")).read_text("utf16")
    net={a["id"]:a["net"] for a in trades}
    touches={};pending=set();bits={};fills=[]
    for e in desk.audit(p,"events"):
        if e["module"]!="10":continue
        d=e["signal_side"];t=int(e["minute"]);k=t,d
        stage=e["stage"]
        if stage=="PE_TOUCH":touches[d]=t
        if stage=="V2_BITS":bits[k]=int(e["details"])
        if stage=="PE_NEW":
            if n.startswith("V2"):
                b,age=map(int,e["details"].split())
                mask=int(n[3:])
                assert b==bits[k] and b&mask==mask and 1<=age<=3 and t-touches[d]==age*60
            pending.add(k)
        if stage=="FILL" and k in pending:
            pending.remove(k)
            fills.append((t,d,net[e["details"]]))
    assert len(fills)==r["retests"]["n"]
    return span,fills

def section(key,variants,title):
    rows=json.loads((HERE/f"impulse_{key}.json").read_text("utf8"))
    assert [r["variant"] for r in rows]==variants
    base=rows[0]["net"]
    results=[];groups={};period=None
    for r in rows:
        n=r["variant"]
        span,fills=audit(r)
        if period is None:period=span
        assert span==period
        m=r["retests"]
        cash=round(sum(x[2] for x in fills),2)
        if n.startswith("V2") and fills:
            groups.setdefault(tuple((t,d) for t,d,_ in fills),[]).append(n)
        results.append([describe(n),r["new_signals"],len(fills),m["win"],m["crv"],cash,
                        r["net"],round(r["net"]-base,2),r["dd"],r["trades"],r["stressed_net"]])
    print(key,period,len(groups),[x[:8] for x in results if x[0].split()[0] in test])
    text=f'<h2>{title} · {rows[0]["account"]}</h2><p>{" bis ".join(period)} Brokerzeit. '
    text+=f'{len(groups)} unterschiedliche Gruppen ausgeführter V2-Einstiege nach Zeit und Richtung.</p>'
    text+=table(["Variante","Signale","Zusatztrades","Treffer %","CRV in R","Direkt","Konto","Δ Dynamik","DD %","Trades gesamt","Stress"],results)
    if groups:
        text+="<details><summary>Varianten mit denselben Einstiegszeiten</summary>"+table(["Varianten","Trades"],[(", ".join(v),len(k)) for k,v in groups.items()])+"</details>"
    return text

def render():
    page=(HERE/"report.html").read_text("utf8").split("<h1>")[0].replace("Perfect Entry V1","Perfect Entry V2")
    page+="""<h1>Perfect Entry V2 · K10-Impuls</h1>
    <p><b>Dynamik bleibt Referenz.</b> Im Mai führten 23 von 31 Filtervarianten zu zusätzlichen Trades. Jede dieser Gruppen verlor direkt Geld. Der größte Kontovorteil betrug 3,14 EUR. Im Oktober übertraf keine getestete Variante Dynamik. Alle fünf Filter zusammen lieferten im Mai zwei und im Oktober drei Signale ohne Ausführung. Die drei freien Minuten ergaben keinen Trade. Eine unabhängige Bestätigung fehlt.</p>
    <p>MT5 mit 100 % echten Ticks laut Testerbericht, 1.500 je Konto und Hebel 1:20. Dynamik bleibt unverändert. Liquiditaet nutzt den V1-Retest direkt. V2 prüft danach die ersten drei abgeschlossenen M1-Kerzen. Die erste Kerze mit allen verlangten Merkmalen entscheidet. V2-00 wartet nur eine Kerze. Ein Schluss auf der falschen Seite verwirft den Retest.</p>
    <ul><li>M · Kerzenkörper in Handelsrichtung mindestens 0,35 M1-ATR.</li>
    <li>A · Positiver gerichteter Kursschritt, größer als der vorherige.</li>
    <li>W · Ablehnungsdocht der Retestkerze mindestens 30 % der Spanne.</li>
    <li>B · Schluss jenseits des Hochs bzw. Tiefs der Retestkerze.</li>
    <li>R · Kein bestätigtes Gegenschwinghoch bzw. -tief der letzten 20 M1-Kerzen im Weg bis drei Stop-Abstände ab aktuellem Ask bzw. Bid. Das ist eine Schätzung vor Orderausführung, keine Zusage eines realisierten CRV.</li></ul>
    <p>Die ersten fünf Zahlen je Variante gelten nur für zusätzliche K10-Einstiege. Direkt ist deren Nettoergebnis. CRV in R vergleicht mittlere Gewinne und Verluste nach Normierung auf das geplante Geldrisiko. Ohne beide Gruppen bleibt es offen. Konto, Differenz, maximaler Equity-Drawdown, Gesamtzahl und Kostenstress betreffen das ganze Portfolio. Stress zieht zusätzlich 8 Einheiten je Gold-Lot bzw. 2 je Index-Lot ab. Identische Trades über Varianten zählen nicht als unabhängige Bestätigungen.</p>"""
    page+=section("dev",names,"Mai 2025 · alle Kombinationen")
    page+="<p>Der zweite Monat war im Projekt bekannt. Für V2 wurden die fünf Einzelmerkmale, M+A, W+B und alle fünf gemeinsam sowie die Kontrollen vor diesem zweiten Vergleich festgelegt. Das historische Gold-Profil enthält weniger Module.</p>"
    page+=section("check",test,"Oktober 2024 · separater Vergleich")
    page+="<p>Die Lücke zwischen archivierten Beobachtungen ist zu kurz für eine belastbare Validierung. Die technische Endzeit liegt später, der Tester stoppt um 04:05 Uhr.</p>"
    page+=section("gap",rest,"21. Dezember 2026 · bisher freie Minuten")
    (HERE/"impulse.html").write_text(page+"</html>","utf8")

if __name__=="__main__":render()
