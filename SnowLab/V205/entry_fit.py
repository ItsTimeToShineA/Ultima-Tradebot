"""Train only on 2025, then freeze the entry decision table for subsequent MT5 tests."""
from collections import defaultdict, Counter
from pathlib import Path
from types import SimpleNamespace
import json
import runpy
import tempfile
from datetime import date
from SnowLab import robust,desk,ticks,lab
from . import native_review,mt5,entries,scaleout
from .campaign import atomic_write

TRENDS=("?","with","against","mixed")
SHAPES=("?","sweep","support","opposing","drive","other")
NAME="Einstieg2025"


def key(obj):
    s=entries.context(obj)
    return 10*TRENDS.index(s.trend)+SHAPES.index(s.candle)


def fit(trades,feature=key):
    groups=defaultdict(lambda:[[],[]])
    for t in trades:
        if t.symbol!="GOLD.pro" or lab.stamp(t.entry)[:4]!="2025" or lab.stamp(t.exit)[:4]!="2025":
            continue
        half=int(lab.stamp(t.entry)[5:7])>6
        groups[feature(t)][int(half)].append(t.r)
    model={}
    for k,(a,b) in sorted(groups.items()):
        label=0
        if k>=10 and k%10 and min(len(a),len(b))>=10:
            if min(sum(a),sum(b))>0:
                label=1
            if max(sum(a),sum(b))<0:
                label=-1
        model[k]=dict(first=len(a),second=len(b),r1=sum(a),r2=sum(b),label=label)
    return model


def build(dest,model):
    src=mt5.build(dest,"Dynamik")
    path=src/"WickPattern"/mt5.EA
    code=path.read_text("utf-8-sig")
    if "if(!tester)return INIT_FAILED;" not in code:
        raise ValueError("Keine Testersperre")
    header=Path(__file__).with_name("TrendWick.mqh").read_text("utf8").split("void TWAdd(")[0]
    labels=",".join(str(model.get(k,{}).get("label",0)) for k in range(36))
    marker="void Enter(SnowSignal &s,datetime t)"
    code=mt5.replace_once(code,marker,header+"\nint entryClass[36]={"+labels+"};\n"+marker)
    anchor="   if(!OrderSend(req,res)||!Success(res.retcode))"
    code=mt5.replace_once(code,anchor,'''   if(k!=12)
   {
      TWContext x;x.d=d;
      TWRead(g5,TimeCurrent(),x);
      int group=10*x.trend+x.shape;
      AuditEvent(t,k,d,"ENTRY_CLASS",IntegerToString(group)+" "+IntegerToString(entryClass[group]));
      if(entryClass[group]<0){Skip(t,k,d,"ENTRY_WEAK");return;}
   }
'''+anchor)
    code=mt5.replace_once(code,"   if(!tester)return INIT_FAILED;","   if(!tester)return INIT_FAILED;\n   if(TimeCurrent()<D'2026.01.01')return INIT_FAILED;")
    path.write_text(code,"utf-8-sig")
    return src


def audit(events,model,feature=key):
    counts=Counter()
    previous=None
    for e in events:
        if e["module"]=="12":
            continue
        if e["stage"]=="ENTRY_CLASS":
            k,label=map(int,e["details"].split())
            t=SimpleNamespace(symbol="GOLD.pro",entry=int(e["now"]),side={"1":"long","-1":"short"}[e["signal_side"]])
            if k!=feature(t) or label!=model.get(k,{}).get("label",0):
                raise ValueError("Kerzen- oder Modellabweichung")
            counts[label]+=1
            previous=(e["now"],e["module"],e["signal_side"]) if label>=0 else None
        if e["stage"]=="FILL":
            if previous!=(e["now"],e["module"],e["signal_side"]):
                raise ValueError("Einstieg ohne Freigabe")
            previous=None
    return dict(positive=counts[1],neutral=counts[0],paused=counts[-1])


def test_window(root,model,w):
    if w=="Neu21":
        mt5.WINDOWS[w]=scaleout.EXTRA[w]
    start,end=mt5.WINDOWS[w]
    if start<"2026-01-01":
        raise ValueError("Training und Test überschneiden sich")
    cfg=dict(robust.settings("Dynamik"),leverage=20)
    with tempfile.TemporaryDirectory() as work:
        source=build(Path(work)/"source",model)
        digest=mt5.fingerprint(source,NAME,w,cfg)
        dst=root/w/NAME/digest[:16]
        dst.parent.mkdir(exist_ok=True,parents=True)
        cached=dst.exists()
        path=dst if cached else Path(tempfile.mkdtemp(dir=dst.parent,prefix="trial-"))
        if not cached:
            runpy.run_path(str(source/"tester.py"))["run"]("WickPattern",1500,path,date.fromisoformat(start),date.fromisoformat(end),**cfg)
        stats=ticks.analyse.analyse(path,dict(start=start,end=end,capital="1500"),**cfg)
        desk.load.cache_clear()
        _,trades,months,paid,cash=desk.load(path)
        checks=audit(desk.audit(path,"events"),model)
        result=mt5.result_from_archive(NAME,w,digest,dst,stats,trades,months,paid,cash,checks,lab.return_pct)
        if cached:
            mt5.verify_saved(json.loads((path/"verified.json").read_text("utf8")),result)
        else:
            atomic_write(path/"verified.json",json.dumps(result,allow_nan=False))
            path.rename(dst)
        print("VERIFIED",w,result["return_pct"],checks,flush=True)
        return result


def run(root=scaleout.ROOT):
    data=json.loads((root/"campaign/comparison.json").read_text("utf8"))
    native_review.checked_series(data)
    refs={r["window"]:r for r in data["results"] if r["profile"]=="Dynamik"}
    for w in ("01","N"):
        native_review.details(root,refs[w])
    training=entries.native_trades(root/"01"/"Dynamik"/refs["01"]["fingerprint"][:16],"Train")
    model=fit(training)
    out=root/"Entries2025"
    atomic_write(out/"model.json",json.dumps(model,indent=2,allow_nan=False))
    result=test_window(root,model,"N")
    return model,refs["N"],result

def publish(model,ref,result,root=scaleout.ROOT):
    f=native_review.fmt
    page="""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ultima · Einstiegsqualität</title><style>body{background:#0b1521;color:#e3edf8;font:16px/1.6 system-ui;max-width:1180px;margin:4vw auto;padding:0 20px}
h1,h2,.gain{color:#65dfbd}.loss{color:#ff9797}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;background:#102239}
td,th{text-align:right;padding:10px;white-space:nowrap;border-bottom:1px solid #26415b}td:first-child,th:first-child{text-align:left}</style>
<h1>Welche Gold-Einstiege waren stabil?</h1><p>Trainiert mit abgeschlossenen Dynamik-Positionen aus 2025. Die beiden Halbjahre müssen jeweils mindestens zehn vergleichbare Einstiege enthalten. Zwei negative Summen führen zur Pause. Positive Klassen erhalten keine größere Position. Bei unbekanntem Kontext bleibt die Grundregel bestehen.</p>
<h2>MT5-Vergleich · Januar bis November 2026</h2>"""
    page+=native_review.table(["Profil","Netto €","Rendite %","Equity-DD %","Profitfaktor","Positionen"],
        [(r["profile"],f(r["net_eur"]),f(r["return_pct"]),f(r["equity_dd_pct"]),f(r["profit_factor"]),r["trades"]) for r in (ref,result)])
    l=result["learning"]
    page+=f'<p>Gold-Signale nach den bisherigen Prüfungen · {l["positive"]} positiv eingestuft, {l["neutral"]} neutral, {l["paused"]} pausiert. Das Testfenster wurde im Projekt bereits für andere Varianten ausgewertet. Die Resultate sind keine unabhängige Prognose.</p>'
    page+="<h2>Training · 2025</h2><p>R ist das geplante Anfangsrisiko pro Trade. Die Tabelle zeigt Summen in R und den mittleren Ertrag pro Trade. Ein kleiner positiver Betrag in einem Halbjahr erfüllt die Regel, kann aber durch zusätzliche Kosten verschwinden.</p>"
    # Descriptive evaluation only. These observations never enter fit() or the EA.
    later=defaultdict(list)
    for t in entries.native_trades(root/"N"/"Dynamik"/ref["fingerprint"][:16],"Compare"):
        if t.symbol=="GOLD.pro":
            later[key(t)].append(t.r)
    page+="<p>Die letzten beiden Spalten zeigen nachträglich die gleichen Gruppen bei Dynamik im Januar bis November 2026. Diese Daten beeinflussen die Klasseneinteilung nicht.</p>"
    rows=[]
    for k,v in sorted(model.items(),key=lambda z:-(z[1]["r1"]+z[1]["r2"])/(z[1]["first"]+z[1]["second"])):
        label={-1:"Pause",0:"Neutral",1:"Positiv"}[v["label"]]
        rows.append((entries.TREND[TRENDS[k//10]],entries.CANDLE[SHAPES[k%10]],v["first"],native_review.amount(v["r1"]),v["second"],
                     native_review.amount(v["r2"]),f((v["r1"]+v["r2"])/(v["first"]+v["second"])),label,len(later[k]),f(sum(later[k])/len(later[k])) if later[k] else "–"))
    page+=native_review.table(["Trend","M5-Kerze","N 1. Hj.","R 1. Hj.","N 2. Hj.","R 2. Hj.","Ø R 2025","Klasse","N 2026","Ø R 2026"],rows)
    atomic_write(root/"Entries2025/report.html",page+"</html>")


if __name__=="__main__":
    publish(*run())
