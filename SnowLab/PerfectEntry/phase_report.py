"""Join context at decision time to actual closed K10 positions."""
from collections import defaultdict
import json
from .phase import variants,windows,HERE,mt5
from .phase_extra import extra
from .phase_check import check,follow
from .split import metrics
from .split_report import table
from SnowLab import desk

def collect(r):
    n=r["variant"]
    root=mt5.ROOT/"Backtests/PerfectPhase"/r["window"]/n
    p=next(root.glob("*/"+r["archive"]))
    assert "100% echter Ticks" in next(p.glob("*.htm")).read_text("utf16")
    stats,trades,*_=desk.load(p)
    net={a["id"]:a["net"] for a in trades}
    context={};pending=set();out=[]
    for e in desk.audit(p,"events"):
        if e["module"]!="10":continue
        k=e["minute"],e["signal_side"]
        s=e["stage"]
        if s=="V3_CONTEXT":
            context[k]=tuple(map(int,e["details"].split()))
        if s=="PE_NEW":pending.add(k)
        if s!="FILL":continue
        new=k in pending
        pending.discard(k)
        cash=net[e["details"]]
        ctx=None
        if new or n not in extra:
            ctx=context[k]
            a,ph,z,v,l,ad,h=ctx
            if n in variants:
                assert (1,a==2,a==0,ph!=1,l,v,z==1,z==2,ad)[variants.index(n)]
            elif n in follow:
                assert ph==2 if n==follow[0] else ph!=0
            else:
                assert n==extra[0] or ad
        out.append((cash,cash/float(e["planned_risk_cash"]),new,ctx,int(k[1])))
    assert len(out)==r["modules"]["K10"] and sum(x[2] for x in out)==r["retests"]["n"]
    return out,tuple(stats[k+"_observed_epoch"] for k in ("first","last"))

def summarize(x):
    m=metrics([a[1] for a in x])
    return [len(x),m["win"],m["crv"],round(sum(a[0] for a in x),2)]

def groups(data):
    g=defaultdict(list)
    for x in data:
        a,p,z,v,l,ad,h=x[3]
        for label in (("Short","Long")[x[4]>0],("H1 dagegen","H1 dafür")[h],
                      ("M15 dagegen","M15 dafür")[a-h],("Beide dagegen","Uneinheitlich","Beide dafür")[a],
                      ("Seitwärts","Übergang","Trend")[p],("Sonstige","Europa","USA")[z],
                      ("Volatilität außen","Volatilität normal")[v],("Späte Lage","Frühe Lage")[l]):
            g[label].append(x)
    return [[label,*summarize(g[label])] for label in sorted(g)]

def render():
    rows=[]
    for file,names in [("phase",variants),("phase_extra",extra),("phase_follow",follow)]:
        batch=json.loads((HERE/(file+".json")).read_text("utf8"))
        assert [(r["window"],r["variant"]) for r in batch]==[(w,n) for w in windows for n in names]
        rows+=batch
    old=json.loads((HERE/"depth.json").read_text("utf8"))
    data={};spans={};runs={}
    for r in rows:
        w,n=r["window"],r["variant"]
        if n=="Dynamik":
            ref=next(x for x in old if x["start"]==r["start"] and x["variant"]==n)
            assert all(ref[j]==r[j] for j in ("dd","trades","net","modules"))
        fills,span=collect(r)
        assert spans.setdefault(w,span)==span
        data[w,n]=fills
        runs[w,n]=r
    joined={n:sum([data[w,n] for w in windows],[]) for n in variants+follow+extra}
    page=(HERE/"report.html").read_text("utf8").split("<h1>")[0].replace("Perfect Entry V1","Perfect Entry V3")
    page+="""<h1>Perfect Entry V3 · Marktphasen bei K10</h1>
    <p><b>Kontra</b> lag in allen vier Zeitfenstern vor Dynamik. 20 ausgeführte K10-Trades mit 50 % Treffern und insgesamt +15,58 EUR reichen für eine Freigabe nicht aus. Dynamik bleibt Referenz.</p><p>MT5 · drei bekannte Monate mit jeweils 1.500 EUR Startkapital, Hebel 1:20 und 100 % echten Ticks laut Tester. Jede Variante startet jeden Monat neu. Dynamik reproduziert die früheren Kontrollwerte. Die Filter betreffen ausschließlich den Einstieg. Risiko, Haltezeit und Ausstieg bleiben gleich.</p>
    <h2>Welche ursprünglichen K10-Trades funktionierten?</h2>
    <p>Nur ausgeführte Dynamik-Positionen. Die Gruppen verschiedener Merkmale überschneiden sich. Dafür und dagegen beziehen sich auf die Handelsrichtung. CRV in R vergleicht mittlere Gewinne und Verluste nach Kosten, geteilt durch das jeweilige geplante Geldrisiko. Ohne beide Gruppen bleibt es offen.</p>"""
    head=["Gruppe","Trades","Treffer %","CRV in R","Netto EUR"]
    baseline=[["K10 gesamt",*summarize(joined["Dynamik"])]]+groups(joined["Dynamik"])
    page+=table(head,baseline)
    print(baseline)
    overview=[];detail=[]
    for n in variants+follow+extra:
        pnl=[];dd=[];diff=[]
        for w in windows:
            r=runs[w,n];delta=round(r["net"]-runs[w,"Dynamik"]["net"],2)
            pnl.append(r["net"]);dd.append(r["dd"]);diff.append(delta)
            detail.append([r["start"],n,*summarize(data[w,n]),r["trades"],r["net"],delta,r["dd"],r["stressed_net"]])
        overview.append([n,*summarize(joined[n]),*diff,round(sum(pnl),2),max(dd)])
    print(overview)
    page+="""<h2>Wie verändert sich das Konto?</h2>
    <p>Die ersten vier Kennzahlen gelten nur für K10. Danach folgen die monatlichen Differenzen des Gesamtkontos zu Dynamik in EUR, die Summe der drei separaten Kontoergebnisse und der höchste monatliche Equity-Drawdown. Andere Module können durch freie Handelsplätze und geänderte Kontostände abweichende Ergebnisse erzielen.</p>"""
    page+=table(["Variante","K10","Treffer %","CRV in R","K10 EUR","Δ Mai 25","Δ Juli 25","Δ Sep 26","Konto EUR","DD %"],overview)
    page+="""<h2>Zusätzliche Retests separat</h2><p>V2-Warten ergänzt den ersten M1-Schluss nach dem Retest. V3-Retest filtert nur diese Ergänzungen adaptiv. Beide behalten die ursprünglichen K10-Regeln.</p>"""
    new=[[n,*summarize([x for x in joined[n] if x[2]])] for n in extra]
    print(new)
    page+=table(head,new)
    batch=json.loads((HERE/"phase_check.json").read_text("utf8"))
    assert [r["variant"] for r in batch]==check
    validation=[]
    for r in batch:
        fills,span=collect(r)
        assert spans.setdefault("maerz",span)==span
        validation.append([r["variant"],*summarize(fills),r["net"],r["net"]-batch[0]["net"],r["dd"]])
    print(validation)
    page+="<h2>Zusätzliche Prüfung · 3.–28. März 2025</h2><p>Dieser vierte Monat wurde erst nach Auswahl der vier Regeln für V3 ausgewertet. Er war aus früheren Projekttests bekannt. NurTrend und OhneSeitwaerts entstanden nach Sichtung der drei ersten Monate. Ihre dortigen Ergebnisse sind explorativ.</p>"
    page+=table(["Variante","K10","Treffer %","CRV in R","K10 EUR","Konto EUR","Δ EUR","DD %"],validation)
    page+="""<h2>Regeln vor dem Einstieg</h2>
    <ul><li>Trendfolge und Kontra verlangen auf H1 und M15 übereinstimmende EMA-20/50-Richtungen mit bzw. gegen die Order.</li>
    <li>Phase lässt Seitwärts- und Trendphasen zu. Über 16 geschlossene M15-Kerzen wird die absolute Nettoänderung durch die Summe absoluter Schlusskursänderungen geteilt. Bis 0,20 gilt Seitwärts, ab 0,40 Trend, dazwischen Übergang.</li>
    <li>Lage verlangt den letzten M5-Schluss für Long in der unteren Hälfte der letzten 16 M15-Kerzen oder tiefer, für Short spiegelbildlich oben. Das ist die frühe Lage.</li>
    <li>Volatilität verlangt eine M15-ATR von 80–130 % des Mittels der 16 vorherigen ATR-Werte.</li>
    <li>Europa und USA bezeichnen die sechs Stunden vor bzw. ab dem im Bot hinterlegten New-York-Start. Es sind Zeitfenster, keine Börsenkalender.</li>
    <li>Adaptiv verlangt normale Volatilität. Im Trend müssen beide Richtungen passen und die gerichtete Lage darf höchstens 80 % betragen. Seitwärts gilt eine maximale Lage von 35 %. Im Übergang bleibt K10 aus.</li></ul>
    <h2>Einzelläufe</h2><p>Stress zieht zusätzlich 8 EUR je Gold-Lot bzw. 2 EUR je Index-Lot ab. Die Monate sind bereits aus früheren Untersuchungen bekannt. Kleine Teilgruppen liefern keine unabhängige Bestätigung.</p>"""
    page+=table(["Beginn","Variante","K10","Treffer %","CRV in R","K10 EUR","Alle Trades","Konto EUR","Δ EUR","DD %","Stress EUR"],detail)
    (HERE/"phase.html").write_text(page+"</html>","utf8")

if __name__=="__main__":render()
