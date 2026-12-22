"""Two tester-only alternatives for extending profitable gold positions."""
from pathlib import Path
from datetime import date
import tempfile
import runpy
import json
from SnowLab import robust, desk, ticks, lab
from . import mt5, native_review
from .campaign import atomic_write

PROFILES=("Trend125","Trend150","TrendLate")
WINDOWS=("01","N")
FLAG=67108864


def build(dest,name):
    if name not in PROFILES:
        raise ValueError(name)
    src=mt5.build(dest,"Dynamik")
    file=src/"WickPattern"/mt5.EA
    code=file.read_text("utf-8-sig")
    if "if(!tester)return INIT_FAILED;" not in code:
        raise ValueError("Tester-Sperre fehlt")
    if name=="TrendLate":
        code=mt5.replace_once(code,"&&context&&ctx==2&&lastExit>0)","&&k!=0&&context&&ctx==2&&lastExit>0)")
        code=mt5.replace_once(code,"d*(lastExit-fillPrice)>=.8*span","d*(lastExit-fillPrice)>=.95*span")
        code=mt5.replace_once(code,"fillPrice+d*.6*span","fillPrice+d*.90*span")
        file.write_text(code,"utf-8-sig")
    if name=="Trend150":
        code=mt5.replace_once(code,"fillPrice+d*1.25*span","fillPrice+d*1.50*span")
        anchor="      desired=RoundPrice(sym,desired,-d);"
        code=mt5.replace_once(code,anchor,'''      // Once extended, follow the last completed minute, never widen the stop.
      if(k!=12 && lastExit>0 && mfeReady)
      {
         double original=0;
         if(!ReadGV(Key(ticket,"originalTP"),original)){Latch("Missing target reference");continue;}
         double span=d*(original-fillPrice);
         if(span>0 && d*(tp-original)>TickSize(sym)*.5)
         {
            double trail=RoundPrice(sym,lastExit-d*.30*span,-d);
            if(d*(trail-desired)>0 && StopValid(sym,d,trail,tp,q,true))desired=trail;
         }
      }
'''+anchor)
        file.write_text(code,"utf-8-sig")
    return src


def run_one(root,name,w):
    cfg=dict(robust.settings("Dynamik"),leverage=20)
    cfg["modules"] |= FLAG
    start,end=mt5.WINDOWS[w]
    with tempfile.TemporaryDirectory() as work:
        source=build(Path(work)/"source",name)
        digest=mt5.fingerprint(source,name,w,cfg)
        dst=root/w/name/digest[:16]
        dst.parent.mkdir(parents=True,exist_ok=True)
        cached=dst.exists()
        path=dst if cached else Path(tempfile.mkdtemp(dir=dst.parent,prefix="trial-"))
        if not cached:
            runpy.run_path(str(source/"tester.py"))["run"]("WickPattern",1500,path,
                date.fromisoformat(start),date.fromisoformat(end),**cfg)
        stats=ticks.analyse.analyse(path,dict(start=start,end=end,capital="1500"),**cfg)
        desk.load.cache_clear()
        _,trades,months,paid,cash=desk.load(path)
        result=mt5.result_from_archive(name,w,digest,dst,stats,trades,months,paid,cash,
                 dict(extended=int(stats["extended_targets"])),lab.return_pct)
        if cached:
            mt5.verify_saved(json.loads((path/"verified.json").read_text("utf8")),result)
        else:
            atomic_write(path/"verified.json",json.dumps(result,allow_nan=False))
            path.rename(dst)
        print("VERIFIED",name,w,result["return_pct"],result["learning"],flush=True)
        return result


def run(root):
    series=json.loads((root/"campaign/comparison.json").read_text("utf8"))
    native_review.checked_series(series)
    results=[]
    for w in WINDOWS:
        pair=[x for x in series["results"] if x["window"]==w][:2]
        for x in pair:
            native_review.details(root,x)
        results.append(pair[0])
        for name in PROFILES:
            results.append(run_one(root,name,w))
    return results


def inspect_exits(trades,events,expected):
    by_id={x["id"]:x for x in trades}
    last={x["id"]:(x["sl"],x["tp"]) for x in trades}
    extended=set()
    for e in events:
        if e["stage"]!="STOP_TIGHTENED":
            continue
        key=e["details"]
        x=by_id[key]
        d=1 if x["side"]=="Long" else -1
        old,target=last[key]
        sl,tp=float(e["sl"]),float(e["tp"])
        if not (d*(sl-old)>0 and d*(tp-target)>=0 and d*(tp-sl)>0):
            raise ValueError("Stop oder Ziel unzulässig verändert")
        if tp!=target:
            if key in extended or d*(sl-x["price"])<=0 or x["symbol"]!="GOLD.pro":
                raise ValueError("Ungültige Zielverlängerung")
            extended.add(key)
        last[key]=(sl,tp)
    if len(extended)!=expected:
        raise ValueError("Anzahl der Zielverlängerungen stimmt nicht")
    return sum((1 if by_id[k]["side"]=="Long" else -1)*(by_id[k]["close"]-by_id[k]["tp"])>0 for k in extended)


def publish(root,results):
    rows=[]
    for r in results:
        path=Path(r["archive"])
        stats,trades,*_=desk.load(path)
        extended=int(stats["extended_targets"])
        beyond=inspect_exits(trades,desk.audit(path,"events"),extended)
        cost=native_review.analyse_costs(r,trades,desk.audit(path,"deals"),stats)
        rows.append(dict(period=r["end"][:7],profile=r["profile"],net=r["net_eur"],
                         pct=r["return_pct"],dd=r["equity_dd_pct"],pf=r["profit_factor"],
                         trades=len(trades),extended=extended,beyond=beyond,adjusted=cost["adjusted_pct"]))
    fmt=native_review.fmt
    page="""<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ultima · Trendfortsetzung</title><style>body{background:#0b1521;color:#e3edf8;font:16px/1.6 system-ui;max-width:1180px;margin:4vw auto;padding:0 20px}
h1,h2{color:#65dfbd}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;background:#102239}
td,th{text-align:right;padding:10px;white-space:nowrap;border-bottom:1px solid #26415b}td:first-child,th:first-child{text-align:left}</style>
<h1>Trendfortsetzung und Ausstiege</h1><p>MT5 mit echten Ticks · 1.500 € je Zeitraum · Hebel 1:20 · getrennte Testkonten</p>
<p>Bei bestätigtem Goldtrend auf M15 und H1 und mindestens 80 % des Zielwegs wird der Stop auf rund 60 % des ursprünglichen Wegs nachgezogen. Trend125 verlängert das Ziel auf 125 %, Trend150 auf 150 %. Trend150 zieht danach den Stop mit einem Abstand von 30 % des ursprünglichen Zielwegs zum letzten Minutenschluss nach. TrendLate lässt Sniper unverändert und verlängert bei den übrigen Goldmodulen erst ab 95 % des Wegs auf 125 %, mit Stop bei rund 90 %. Die Änderung setzt einen gültigen, engeren Stop voraus.</p>"""
    for period,title in [("2025-12","2025"),("2026-11","Januar bis November 2026")]:
        page+="<h2>"+title+"</h2>"+native_review.table(
            ["Profil","Netto €","Rendite %","Equity-DD %","Profitfaktor","Trades","Verlängert","Über Ziel","Mit Kosten %"],
            [(x["profile"],fmt(x["net"]),fmt(x["pct"]),fmt(x["dd"]),fmt(x["pf"]),x["trades"],x["extended"],x["beyond"],fmt(x["adjusted"])) for x in rows if x["period"]==period])
    page+="<p>Über Ziel zählt verlängerte Positionen mit Ausstieg jenseits des ursprünglichen Ziels. Längere Haltedauern beeinflussen Folgeorders. Mit Kosten ergänzt pro Position die Differenz zu 8 € je Gold-Lot bzw. 2 € je US100-Lot. Historische Entwicklungsdaten, keine Prognose.</p></html>"
    dest=root/"Continuation"
    atomic_write(dest/"results.json",json.dumps(rows,indent=2,allow_nan=False))
    atomic_write(dest/"report.html",page)
    return rows


if __name__=="__main__":
    root=mt5.ROOT/"Backtests"/"V205"/"MT5"
    publish(root,run(root))
