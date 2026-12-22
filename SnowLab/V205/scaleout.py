"""Isolated MT5 partial-close tests with per-position reconciliation."""
from datetime import date
from decimal import Decimal
from pathlib import Path
import tempfile
import runpy
import json

from SnowLab import robust,desk,ticks,lab
from . import mt5,native_review
from .campaign import atomic_write

PROFILES={"Teil50":1,"TeilTrend":2,"TeilLernen":3}
EXTRA={"Neu21":("2026-12-21","2026-12-21"),"Gold2024":("2024-01-02","2024-12-31")}
ROOT=mt5.ROOT/"Backtests"/"V205"/"MT5"


def build(dest,name):
    src=mt5.build(dest,"Dynamik")
    path=src/"WickPattern"/mt5.EA
    code=path.read_text("utf-8-sig")
    if "if(!tester)return INIT_FAILED;" not in code:
        raise ValueError("Tester-Sperre fehlt")
    def before(anchor,extra):
        nonlocal code
        code=mt5.replace_once(code,anchor,extra+"\n"+anchor)
    before("void Manage(datetime t)",f'const int MOVE_MODE={PROFILES[name]};\n'+Path(__file__).with_name("ScaleOut.mqh").read_text("utf8"))
    before("   StepPairs();","   TrackMoves();")
    before("      double desired=sl;",'''      if(context&&ctx==2&&lastExit>0&&mfeReady&&!halted&&
         ScaleOut(t,ticket,k,d,fillPrice,sl,tp,lastExit,q))continue;''')
    before("      AuditDeals(MagicBase);",'''      Metric("move_mode",-1,MOVE_MODE);
      Metric("move_signals",-1,ArraySize(sampled));
      Metric("move_pending",-1,ArraySize(observations));
      Metric("move_partial",-1,movePartial);
      Metric("move_error",-1,moveError);''')
    path.write_text(code,"utf-8-sig")
    return src


def collect(root,name,w):
    cfg=dict(robust.settings("Dynamik",w=="Gold2024"),leverage=20)
    if w in EXTRA:
        mt5.WINDOWS[w]=EXTRA[w]
    start,end=mt5.WINDOWS[w]
    with tempfile.TemporaryDirectory() as work:
        source=(mt5.build if name=="Dynamik" else build)(Path(work)/"source",name)
        digest=mt5.fingerprint(source,name,w,cfg)
        dst=root/w/name/digest[:16]
        if not (dst/"tag.txt").exists():
            dst.parent.mkdir(parents=True,exist_ok=True)
            folder=Path(tempfile.mkdtemp(dir=dst.parent,prefix="trial-"))
            print("START",name,w,flush=True)
            runpy.run_path(str(source/"tester.py"))["run"]("WickPattern",1500,folder,
                date.fromisoformat(start),date.fromisoformat(end),**cfg)
            tag=(folder/"tag.txt").read_text().strip()
            if not (folder/(tag+".htm")).exists() or not list(desk.audit(folder,"summary")):
                raise ValueError("Test abgebrochen")
            folder.rename(dst)
        return dst,cfg

def require(ok,reason):
    if not ok:
        raise ValueError("Teilgewinn-Prüfung: "+reason)


def verify_moves(events,mode):
    counts=[0]*4
    wins=[0]*4
    signals={}
    settled=set()
    cuts={}
    latest=0
    for e in events:
        stage=e["stage"]
        if not stage.startswith("MOVE_"):
            continue
        now=int(e["now"])
        require(now>=latest,"Ereigniszeit")
        latest=now
        uid,*args=e["details"].split()
        d=int(e["signal_side"])
        require(d in (-1,1),"Richtung")
        if stage=="MOVE_SIGNAL":
            bucket,n,won,allowed=map(int,args)
            require(uid not in signals and bucket in ((0,1) if d==1 else (2,3)),"Signal")
            require((n,won)==(counts[bucket],wins[bucket]),"Lernstand")
            require(allowed==int(mode!=3 or (n>=8 and 5*(won+1)>=3*(n+2))),"Freigabe")
            price=float(e["entry"])
            span=d*(float(e["tp"])-price)
            require(span>0,"Zielabstand")
            signals[uid]=(bucket,now,d,price,span,allowed,float(e["sl"]))
        elif stage=="MOVE_RESULT":
            b,start,side,price,span,_,_=signals[uid]
            age=int(e["minute"])-start
            progress=d*(float(e["entry"])-price)/span
            outcome=int(args[0])
            require(d==side and 0<age<=now-start and uid not in settled,"Verfügbarkeit")
            require((outcome==1 and progress>=1.35-1e-8 and age<=3600) or
                    (outcome==0 and (progress<=.70+1e-8 or age>=3600)),"Fortsetzung")
            counts[b]+=1
            wins[b]+=outcome
            settled.add(uid)
        elif stage=="MOVE_CUT":
            _,start,side,price,span,allowed,old=signals[uid]
            stop=float(e["sl"])
            goal=float(e["tp"])
            require(now==start and allowed and d==side and uid not in cuts,"Mehrfachausstieg")
            require(d*(stop-old)>=0 and d*(stop-price)>0 and d*(goal-stop)>0,"Stop")
            require(abs(d*(goal-price)-(1 if mode==1 else 1.35)*span)<.011,"Restziel")
            cuts[uid]=Decimal(e["lots"])
        else:
            raise ValueError(stage)
    return cuts,dict(signals=len(signals),resolved=len(settled),wins=sum(wins),partial=len(cuts),
                     samples=counts,success=wins,approved=sum(v[5] for v in signals.values()))


def reconcile(deals,cuts):
    pending={}
    trades=[]
    paid=Decimal(0)
    net=Decimal(0)
    monthly={}
    first_cash=Decimal(0)
    rest_cash=Decimal(0)
    for d in deals:
        uid=d["position_id"]
        cash=sum(Decimal(d[k]) for k in ("profit","fee","commission","swap"))
        if uid=="0":
            paid+=cash
            continue
        net+=cash
        month=lab.stamp(d["time"])[:7]
        monthly[month]=monthly.get(month,Decimal(0))+cash
        volume=Decimal(d["volume"])
        require(volume>0,"Volumen")
        if d["entry_type"]=="0":
            require(uid not in pending,"Mehrfacher Einstieg")
            pending[uid]=[d,volume,cash,0]
            continue
        require(d["entry_type"]=="1" and uid in pending,"Ausstieg ohne Einstieg")
        a,left,total,n=pending[uid]
        require(a["symbol"]==d["symbol"] and a["side"]!=d["side"] and volume<=left,"Gegenbuchung")
        if volume<left:
            require(n==0 and cuts.get(uid)==volume and volume*2<=left,"Teilvolumen")
            first_cash+=cash
            pending[uid]=[a,left-volume,total+cash,1]
        else:
            require(n==int(uid in cuts),"Teilbuchung fehlt")
            if n:
                rest_cash+=cash
            trades.append(dict(id=uid,symbol=a["symbol"],module=a["module"],lots=a["volume"],
                               exit=lab.stamp(d["time"]),net=float(total+cash)))
            del pending[uid]
    ids={t["id"] for t in trades}
    require(not pending and paid==1500 and len(trades)==len(ids) and cuts.keys()<=ids,"Kontenabgleich")
    return trades,dict(net_eur=native_review.cents(net),monthly={k:float(v) for k,v in monthly.items()},
                       first=native_review.cents(first_cash),rest=native_review.cents(rest_cash))

def verify(path,cfg,name,w):
    from datetime import timedelta
    from math import isfinite
    import re
    tag=(path/"tag.txt").read_text().strip()
    require(re.fullmatch("Mod[0-9a-f]{12}",tag),"Kennung")
    start,end=mt5.WINDOWS[w]
    until=date.fromisoformat(end)+timedelta(days=1)
    ini=(path/"test.ini").read_text("utf-16").splitlines()
    for line in ["Model=4","Currency=USD" if cfg.get("gold_usd") else "Currency=EUR","Symbol=GOLD.pro","Period=M1","Leverage=1:20","Visual=0",
                 "AuditTag="+tag,"Report="+tag+".htm","FromDate="+start.replace("-","."),f"ToDate={until:%Y.%m.%d}"]:
        require(line in ini,line)
    report=(path/(tag+".htm")).read_text("utf-16")
    require("100% echter Ticks" in report or "100% real ticks" in report.lower(),"Tickqualität")
    for value in ["AuditTag="+tag,"<b>1:20","EnabledModuleMask="+str(cfg["mask"]),
                  "GateModules="+str(cfg["modules"]),"RecoveryBrake=true","SelectiveBrake=true","DepthOnly=true"]:
        require(value+"</b>" in report,value)
    stats={e["metric"]:float(e["value"]) for e in desk.audit(path,"summary") if e["module"]=="-1"}
    mode=PROFILES.get(name,0)
    cuts,learn=verify_moves(desk.audit(path,"events"),mode)
    if not mode:
        require(not learn["signals"] and "move_mode" not in stats,"Referenzprofil")
        stats.update(move_mode=0,move_signals=0,move_partial=0,move_pending=0,move_error=0)
    deals=desk.audit(path,"deals")
    trades,cash=reconcile(deals,cuts)
    for k,v in dict(move_mode=mode,move_signals=learn["signals"],move_partial=len(cuts),
                    move_pending=learn["signals"]-learn["resolved"],move_error=0,entry_locks=0,
                    quote_gaps=0,postfill_unknown_or_breach=0,monthly_payments=0,initial_deposit=1500,
                    leverage=20,risk_scale=cfg["scale"],module_mask=cfg["mask"],gate_modules=cfg["modules"],
                    research_cost_gate=1,k9_mode=cfg["k9mode"],recovery_brake=1,selective_brake=1,
                    depth_only=1,exit_policy=0,total_trades=len(trades)+len(cuts)).items():
        require(stats[k]==v,k)
    for bound,key in [(start,"first"),(end,"last")]:
        actual=lab.stamp(stats[key+"_observed_epoch"])[:10]
        require(start<=actual<=end and abs((date.fromisoformat(actual)-date.fromisoformat(bound)).days)<=4,"Zeitraum")
    require(abs(cash["net_eur"]-stats["profit"])<.01 and isfinite(stats["equity_dd_pct"]),"Ergebnis")
    cost={"adjusted_pct":None} if cfg.get("gold_usd") or not trades else native_review.analyse_costs(dict(**cash,start=start,end=end,capital=1500),trades,deals,stats)
    return dict(profile=name,window=w,**cash,**learn,positions=len(trades),
                first_time=lab.stamp(stats["first_observed_epoch"]),last_time=lab.stamp(stats["last_observed_epoch"]),
                minutes=int(stats["minutes_observed"]),pct=float(lab.return_pct(cash["net_eur"],1500)),
                dd=stats["equity_dd_pct"],adjusted=cost["adjusted_pct"])


def render(rows):
    f=native_review.fmt
    page="""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ultima · Teilgewinne</title><style>body{background:#0b1521;color:#e3edf8;font:16px/1.6 system-ui;max-width:1180px;margin:4vw auto;padding:0 20px}
h1,h2{color:#65dfbd}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;background:#102239}
td,th{text-align:right;padding:10px;white-space:nowrap;border-bottom:1px solid #26415b}td:first-child,th:first-child{text-align:left}</style>
<h1>Teilgewinn und Trendfortsetzung</h1><p>MT5 mit echten historischen Ticks · Je Zeitraum 1.500 € und leerer Lernstand · Hebel 1:20</p>
<p>Bei bestätigtem Goldtrend auf M15 und H1 und mindestens 90 % des Wegs zum Ziel schließt Teil50 bis zur Hälfte der Position und behält das Ziel bei. TeilTrend setzt das Restziel auf 135 %. Beide sichern rund 70 % des Zielwegs für den Rest ab, sofern der bisherige Stop nicht schon enger ist. Die Mindestgröße gilt für beide Teile.</p>
<p>TeilLernen verwendet die zweite Regel nur bei ausreichender Erfahrung. Das Modell trennt Long und Short sowie passende und gegenläufige oder neutrale M15-Kerzen. Es prüft unabhängig vom eigenen Ausstieg, ob der Kurs ab der nächsten Sekunde binnen einer Stunde zuerst 135 % vor 70 % erreicht. Ab acht abgeschlossenen Beispielen pro Gruppe muss die geglättete Quote (Treffer + 1) / (Beispiele + 2) mindestens 60 % erreichen. Sonst bleibt der ursprüngliche Ausstieg bestehen.</p>"""
    for w,title in [("01","2025"),("N","Januar bis November 2026")]:
        group=[x for x in rows if x["window"]==w]
        page+="<h2>"+title+"</h2>"+native_review.table(
            ["Profil","Netto €","Rendite %","Equity-DD %","Positionen","Teilabschlüsse","Fortsetzungen","Mit Kosten %"],
            [(x["profile"],f(x["net_eur"]),f(x["pct"]),f(x["dd"]),x["positions"],x.get("partial",0),
              str(x["wins"])+" / "+str(x["resolved"]) if "wins" in x else "–",f(x["adjusted"])) for x in group])
        page+=native_review.table(["Profil","Signale","Freigaben","Teilbuchung €","Restbuchung €"],
            [(x["profile"],x["signals"],x["approved"],f(x["first"]),f(x["rest"])) for x in group if "signals" in x])
    return page+"""<p>Die zweite Tabelle enthält nur die Ausstiegsbuchungen der geteilten Positionen. Diese Beträge sind im Nettoergebnis enthalten. Freigaben können an der Mindestgröße oder an Stopabständen scheitern. Die Kostenrechnung ergänzt die Differenz zu 8 € je Gold-Lot bzw. 2 € je US100-Lot einmal pro Gesamtposition. Die Zeiträume waren in der Entwicklung bekannt. Keine Prognose.</p></html>"""


def run(root=ROOT):
    data=json.loads((root/"campaign/comparison.json").read_text("utf8"))
    native_review.checked_series(data)
    rows=[]
    for w in ("01","N"):
        pair=[x for x in data["results"] if x["window"]==w][:2]
        require(len(pair)==2,"Kontrollen fehlen")
        base,control=[native_review.details(root,x) for x in pair]
        rows.append(dict(profile="Dynamik",window=w,net_eur=base["net_eur"],pct=base["return_pct"],
                         dd=base["equity_dd_pct"],positions=base["trades"],adjusted=base["adjusted_pct"]))
        for name in PROFILES:
            path,cfg=collect(root,name,w)
            result=verify(path,cfg,name,w)
            rows.append(result)
            atomic_write(path/"verified.json",json.dumps(result,allow_nan=False,indent=2))
    atomic_write(root/"ScaleOut/results.json",json.dumps(rows,allow_nan=False,indent=2))
    atomic_write(root/"ScaleOut/report.html",render(rows))
    return rows


def external(root=ROOT):
    rows=[]
    for w in EXTRA:
        for name in ("Dynamik",*PROFILES):
            path,cfg=collect(root,name,w)
            result=verify(path,cfg,name,w)
            atomic_write(path/"verified.json",json.dumps(result,allow_nan=False,indent=2))
            rows.append(result)
            print("VERIFIED",w,name,result["pct"],result["positions"],flush=True)
            atomic_write(root/"ScaleOut/external.json",json.dumps(rows,allow_nan=False,indent=2))
    external_report(root,rows)
    return rows


def external_report(root,rows):
    f=native_review.fmt
    page=render([]).split("<h1>")[0]+"<h1>Zusatzprüfung der Teilgewinn-Regeln</h1>"
    for w,title,note in [
        ("Neu21","21. Dezember 2026 · EUR","Außerhalb der früheren Auswertungen. Die verfügbare Historie deckt nur einen Teil des Tages ab. Ohne Trades ist keine Aussage zur Qualität möglich."),
        ("Gold2024","2024 · Gold in USD","Historischer Vergleich der neuen Ausstiege. Andere Strategien wurden bereits an Daten aus 2024 untersucht. Nur Gold ohne Fremdsignale, daher kein direkter Vergleich mit dem EUR-Portfolio. Das Einstiegsmodell von 2025 wird hier nicht angewendet.")]:
        group=[r for r in rows if r["window"]==w]
        if not group:
            continue
        page+=f'<h2>{title}</h2><p>{note}</p><p>Beobachtung von {group[0]["first_time"]} bis {group[0]["last_time"]} in Brokerzeit. Startbetrag 1.500, Hebel 1:20.</p>'
        page+=native_review.table(["Profil","Positionen","Teilabschlüsse","Fortsetzungen","Rendite %","Equity-DD %"],
            [(r["profile"],r["positions"],r["partial"],str(r["wins"])+" / "+str(r["resolved"]),
              f(r["pct"]) if r["positions"] else "–",f(r["dd"]) if r["positions"] else "–") for r in group])
    atomic_write(root/"ScaleOut/external.html",page+"</html>")


if __name__=="__main__":
    import sys
    if "--external" in sys.argv:
        external()
    else:
        run()
