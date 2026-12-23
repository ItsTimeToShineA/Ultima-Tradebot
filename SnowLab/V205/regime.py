"""Paired MT5 tests of conditional use of shadow evidence below starting balance."""
from datetime import date
import json
from pathlib import Path
import tempfile
import runpy
from SnowLab import robust,desk,ticks,lab
from . import mt5,entries,native_review
from .campaign import atomic_write
from .verify_mt5 import verify_archive

ROOT=mt5.ROOT/"Backtests"/"V205"/"MT5"
DATES={"Gold2024":("2024-01-02","2024-12-31"),"Gold2023":("2023-01-03","2023-12-29"),
       "Gold2025":("2025-01-01","2025-12-31"),"01":mt5.WINDOWS["01"],"N":mt5.WINDOWS["N"]}
NAME="StartSchutz"
STRICT="Erfahrungsfilter"


def build(dest,name):
    if name=="Dynamik":
        return mt5.build(dest,name)
    if name not in (NAME,STRICT):
        raise ValueError(name)
    src=mt5.build(dest,"HierarchieNetPause")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    if "if(!tester)return INIT_FAILED;" not in code:
        raise ValueError("Tester only")
    code=mt5.replace_once(code,'if(action==2){Skip(t,k,d,"V205_PAUSE");return;}', '''if(action==2)
         {
            double balance=AccountInfoDouble(ACCOUNT_BALANCE);
            bool block=balance<TesterStatistics(STAT_INITIAL_DEPOSIT);
            AuditEvent(t,k,d,"START_GUARD",DoubleToString(balance,2)+" "+IntegerToString((int)block));
            if(block){Skip(t,k,d,"V205_PAUSE");return;}
         }'''.replace("TesterStatistics(STAT_INITIAL_DEPOSIT)","startGuardCapital"))
    code=mt5.replace_once(code,"const int V205_MODE=13;","double startGuardCapital=0;\nconst int V205_MODE=13;")
    code=mt5.replace_once(code,"   if(!tester)return INIT_FAILED;","   if(!tester)return INIT_FAILED;\n   startGuardCapital=AccountInfoDouble(ACCOUNT_BALANCE);\n   if(startGuardCapital<=0)return INIT_FAILED;")
    if name==STRICT:
        code=mt5.replace_once(code,"if(action==2)\n         {\n            double balance=",
             "if(action==2 || (secondLimit<=0 && v205N[k][0]+v205N[k][1]<30))\n         {\n            double balance=")
    file.write_text(code,"utf-8-sig")
    return src


def collect(root,name,w,*,builder=build,dates=None):
    period=(dates or DATES)[w]
    mt5.WINDOWS[w]=period
    cfg=dict(robust.settings("Dynamik",w.startswith("Gold")),leverage=20)
    with tempfile.TemporaryDirectory() as work:
        source=builder(Path(work)/"source",name)
        digest=mt5.fingerprint(source,name,w,cfg)
        dst=root/w/name/digest[:16]
        if not (dst/"tag.txt").exists():
            dst.parent.mkdir(exist_ok=True,parents=True)
            folder=Path(tempfile.mkdtemp(dir=dst.parent,prefix="trial-"))
            print("START",name,w,flush=True)
            runpy.run_path(str(source/"tester.py"))["run"]("WickPattern",1500,folder,
                *map(date.fromisoformat,period),**cfg)
            tag=(folder/"tag.txt").read_text().strip()
            if not (folder/(tag+".htm")).exists() or not list(desk.audit(folder,"summary")):
                raise ValueError("Test abgebrochen")
            folder.rename(dst)
        return dst,cfg

def check_guard(events,deals,strict=False):
    from collections import defaultdict
    from decimal import Decimal
    from bisect import bisect_left
    booked=defaultdict(list)
    for d in deals:
        booked[int(d["time"])].append(sum(Decimal(d[k]) for k in ("profit","swap","fee","commission")))
    times=sorted(booked)
    balances=[Decimal(0)]
    for t in times:
        balances.append(balances[-1]+sum(booked[t]))
    blocked=proposals=0
    pending=None
    for e in events:
        stage=e["stage"]
        key=(e["now"],e["module"],e["signal_side"])
        if pending and (stage,key)!=pending:
            raise ValueError("Unvollständige Filterentscheidung")
        prior=pending
        pending=None
        if stage=="V205_DECISION":
            info=dict(z.split("=",1) for z in e["details"].split())
            if info["action"]=="2" or (strict and info["retry"]=="0" and int(info["mn"])<30):
                pending=("START_GUARD",key)
        elif stage=="START_GUARD":
            if not prior:
                raise ValueError("Saldo ohne Vorschlag")
            bal,flag=e["details"].split()
            bal=Decimal(bal)
            now=int(e["now"])
            value=balances[bisect_left(times,now)]
            candidates=[value]
            for cash in booked.get(now,[]):
                value+=cash
                candidates.append(value)
            if not any(abs(bal-x)<Decimal(".005") for x in candidates) or flag!=str(int(bal<1500)):
                raise ValueError("Saldo oder Pause abweichend")
            proposals+=1
            if flag=="1":
                pending=("SKIP_V205_PAUSE",key)
        elif stage=="SKIP_V205_PAUSE":
            if not prior:
                raise ValueError("Pause ohne Prüfung")
            blocked+=1
    if pending:
        raise ValueError("Ausstehende Entscheidung")
    return proposals,blocked


def analyse(path,cfg,name,w):
    from collections import defaultdict
    start,end=DATES[w]
    stats=ticks.analyse.analyse(path,dict(start=start,end=end,capital="1500"),**cfg)
    desk.load.cache_clear()
    _,trades,months,paid,cash=desk.load(path)
    learning=verify_archive(path,13 if name in (NAME,STRICT) else 0)
    proposals,blocked=check_guard(desk.audit(path,"events"),desk.audit(path,"deals"),name==STRICT)
    if ((name!=STRICT and proposals!=learning.get("pause",0)) or paid!=1500 or not trades or
        any(stats[k] for k in ("entry_locks","quote_gaps","postfill_unknown_or_breach","monthly_payments"))):
        raise ValueError("Abrechnung oder Schutzprüfung fehlgeschlagen")
    groups=defaultdict(list)
    for t in entries.native_trades(path,w):
        signal=entries.context(t)
        phase=signal.trend
        if phase in ("with","against"):
            phase="Aufwärts" if (phase=="with")== (t.side=="long") else "Abwärts"
        else:
            phase="Uneinheitlich" if phase=="mixed" else "Offen"
        for label in ("Modul "+desk.strategy(t.module[1:]),"Seite "+t.side,"Phase "+phase,
                      "Trend "+entries.TREND[signal.trend]):
            groups[label].append(t.net)
    return dict(name=name,window=w,start=start,end=end,currency="USD" if cfg.get("gold_usd") else "EUR",
                pct=float(lab.return_pct(cash-paid,paid)),dd=stats["equity_dd_pct"],pf=stats["profit_factor"],
                net=round(float(cash-paid),2),trades=len(trades),positive=sum(v[2]>0 for v in months.values()),
                monthly={m:round(float(v[2]),2) for m,v in months.items()},blocked=blocked,proposals=proposals,
                groups={k:[len(v),round(sum(v),2)] for k,v in sorted(groups.items())})

def matched_2025(root):
    # Hold the EUR account constant, then the restricted module set constant.
    cfg=dict(robust.settings("Dynamik"),leverage=20,mask=4088)
    with tempfile.TemporaryDirectory() as work:
        source=build(Path(work)/"source","Dynamik")
        digest=mt5.fingerprint(source,"Dynamik","01",cfg)
        dst=root/"EUR4088"/"Dynamik"/digest[:16]
        if not (dst/"tag.txt").exists():
            dst.parent.mkdir(exist_ok=True,parents=True)
            folder=Path(tempfile.mkdtemp(dir=dst.parent,prefix="trial-"))
            runpy.run_path(str(source/"tester.py"))["run"]("WickPattern",1500,folder,
                *map(date.fromisoformat,DATES["01"]),**cfg)
            result=analyse(folder,cfg,"Dynamik","01")
            folder.rename(dst)
        else:
            result=analyse(dst,cfg,"Dynamik","01")
    return result

def report(rows,match):
    from .native_review import table,amount,fmt
    page="""<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ultima · Marktphasen</title><style>body{background:#0b1521;color:#e3edf8;font:16px/1.6 system-ui;max-width:1180px;margin:4vw auto;padding:0 20px}
h1,h2,.gain{color:#65dfbd}.loss{color:#ffa8a8}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;background:#102239}
td,th{text-align:right;padding:10px;white-space:nowrap;border-bottom:1px solid #26415b}td:first-child,th:first-child{text-align:left}
summary{cursor:pointer;color:#a6d7fb;margin:16px 0}p{max-width:105ch}</style></head><body>
<h1>Marktphasen und Verlustursachen</h1>
<p>MT5 mit echten Ticks, Hebel 1:20 und neuem Lernstand je Lauf. Startkapital 1.500 in der jeweiligen Kontowährung.
Die Goldtests verwenden keine Fremdsignale und lassen K0, K1, K2 und K12 aus. K9 hat vor 2026 kein Monatsmodell.</p>
<p>StartSchutz prüft aus abgeschlossenen Signalpaaren, ob der durchschnittliche ursprüngliche Ertrag mindestens 0,05 R beträgt.
Ab 30 Paaren nutzt er die Richtung des Moduls, zuvor beide Richtungen mit zusammen mindestens 30 Paaren. Nur bei geringerem Durchschnitt und gebuchtem Saldo unter 1.500 pausiert er die betroffenen Goldsignale. Der Erfahrungsfilter fordert unter Startkapital zusätzlich mindestens 30 abgeschlossene Paare pro Modul. Beide Filter beobachten ausgelassene Signale weiter. Wiedereinstiege bleiben geschützt. Offene Gewinne oder Verluste zählen nicht zum Saldo.</p>"""
    page+=table(["Zeitraum","Variante","Konto","Netto","Rendite %","Equity-DD %","Profitfaktor","Trades","Pausen","Monate im Plus"],
                [(x["start"]+" – "+x["end"],x["name"],x["currency"],amount(x["net"]),amount(x["pct"]),fmt(x["dd"]),fmt(x["pf"]),x["trades"],x["blocked"],str(x["positive"])+"/"+str(len(x["monthly"]))) for x in rows])
    page+="<h2>Welche Rolle spielt die Testkonfiguration?</h2><p>Die ersten beiden Zeilen ändern nur die Modulauswahl. Die dritte verwendet das Goldprofil mit USD-Abrechnung. Die Vergleiche gelten für 2025. Ohne vollständige Fremdmarktticks für 2024 lässt sich das damalige EUR-Portfolio nicht rekonstruieren.</p>"
    full=next(x for x in rows if x["window"]=="01" and x["name"]=="Dynamik")
    gold=next(x for x in rows if x["window"]=="Gold2025" and x["name"]=="Dynamik")
    page+=table(["Dynamik 2025","Rendite %","Equity-DD %","Trades"],[(name,amount(x["pct"]),fmt(x["dd"]),x["trades"]) for name,x in [("EUR · alle Module",full),("EUR · eingeschränkt",match),("USD · eingeschränkt",gold)]])
    page+="<h2>Beiträge je Testfenster</h2><p>Die Zuordnung erfolgt nach der Marktlage beim Einstieg. Aufwärts oder abwärts erfordert auf M15 und H1 dieselbe Richtung mit mindestens 0,35 normierter Kursbewegung über vier abgeschlossene Intervalle. Uneinheitlich umfasst auch schwache Trends. Offen bedeutet fehlende Daten. Die Gruppen je Abschnitt beschreiben dieselben Positionen und dürfen nicht über Abschnitte hinweg addiert werden.</p>"
    for w in DATES:
        a,b,c=[r for r in rows if r["window"]==w]
        page+=('<details open>' if w=="Gold2024" else '<details>')+f'<summary>{a["start"]} – {a["end"]} · {a["currency"]}</summary>'
        for group in ("Modul","Phase","Seite","Trend"):
            keys=sorted(k for k in set(a["groups"])|set(b["groups"])|set(c["groups"]) if k.startswith(group+" "))
            page+=table([group,"Trades","Dynamik","Trades","StartSchutz","Trades","Erfahrungsfilter"],
                        [(k[len(group)+1:],n,amount(x),m,amount(y),j,amount(z)) for k in keys
                         for n,x in [a["groups"].get(k,(0,0))] for m,y in [b["groups"].get(k,(0,0))] for j,z in [c["groups"].get(k,(0,0))]])
        page+=table(["Monat","Dynamik","StartSchutz","Erfahrungsfilter"],[(k,amount(a["monthly"].get(k,0)),amount(b["monthly"].get(k,0)),amount(c["monthly"].get(k,0))) for k in sorted(set(a["monthly"])|set(b["monthly"])|set(c["monthly"]))])
        page+="</details>"
    return page+"<p>Historische Entwicklungstests auf bekannten Daten. Eine andere Reihenfolge der Trades verändert die Positionsgrößen und Folgegeschäfte. Kein unabhängiger Nachweis für künftige Gewinne.</p></body></html>"


def run(root=ROOT):
    rows=[]
    for w in DATES:
        for name in ("Dynamik",NAME,STRICT):
            path,cfg=collect(root,name,w)
            result=analyse(path,cfg,name,w)
            rows.append(result)
            print("VERIFIED",w,name,result["pct"],flush=True)
    match=matched_2025(root)
    atomic_write(root/"Regime/results.json",json.dumps(dict(rows=rows,match=match),indent=2,allow_nan=False))
    atomic_write(root/"Regime/report.html",report(rows,match))
    return rows


if __name__=="__main__":
    run()
