"""Tester-only TrendWick comparison with independent replay of every filled position."""
from collections import defaultdict, Counter
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import runpy
import tempfile

from SnowLab import desk, lab, robust, ticks
from . import mt5, entries, native_review
from .campaign import atomic_write

NAME="TrendWick"
HERE=Path(__file__).resolve().parent


def build(dest):
    source=mt5.build(dest,"Dynamik")
    path=source/"WickPattern"/mt5.EA
    code=path.read_text("utf-8-sig")
    if "if(!tester)return INIT_FAILED;" not in code:
        raise ValueError("Tester-Sperre fehlt")
    def before(anchor,addition):
        nonlocal code
        code=mt5.replace_once(code,anchor,addition+"\n"+anchor)
    before("void Enter(SnowSignal &s,datetime t)",(HERE/"TrendWick.mqh").read_text("utf8"))
    before("   if(!OrderSend(req,res)||!Success(res.retcode))",
           '   TWContext twContext;\n   if(!TWAllow(k,d,secondLimit>0,twContext)){Skip(t,k,d,"TW_PAUSE");return;}')
    before('   AuditEvent(t,k,d,"FILL",',
           '   TWRemember(twContext,ticket,(ulong)PositionGetInteger(POSITION_IDENTIFIER),unit*v);')
    before("      AuditDeals(MagicBase);",'''      TWCollect(true);
      Metric("tw_learned",-1,twLearned);
      Metric("tw_paused",-1,twPaused);
      Metric("tw_errors",-1,twErrors+ArraySize(twOpen));''')
    path.write_text(code,"utf-8-sig")
    return source


def audit(events, trades, stats, snapshot=entries.context):
    """Match deals to decisions and independently reconstruct all prior estimates."""
    from types import SimpleNamespace
    history=defaultdict(lambda:[0,0.])
    streak=Counter()
    learned=set()
    by_id={x.uid:x for x in trades}
    if len(by_id)!=len(trades) or not trades:
        raise ValueError("Fehlende oder doppelte Trades")
    # Inspect each closing time once. Same-second exits are unavailable.
    ordered=iter(sorted(trades,key=lambda x:x.exit))
    upcoming=next(ordered,None)
    expected=0
    latest_learned=-1
    filled=set()
    previous=None
    last=0
    pauses=decisions=0
    for e in events:
        if e["stage"] not in ("TW_DECISION","TW_LEARN","FILL"):
            continue
        now=int(e["now"])
        if now<last:
            raise ValueError("Zeitreihenfolge verletzt")
        last=now
        k=int(e["module"])
        d={"1":"long","-1":"short"}[e["signal_side"]]
        sym="US100.pro" if k==12 else "GOLD.pro"
        item=SimpleNamespace(module="K"+str(k),side=d,symbol=sym,entry=now)
        if e["stage"]=="TW_LEARN":
            uid,value=e["details"].split()
            uid="TW:"+uid
            x=by_id[uid]
            if (uid not in filled or uid in learned or x.exit>now or x.exit!=int(e["minute"])
                or (item.module,d)!=(x.module,x.side) or not math.isclose(x.r,float(value),abs_tol=1e-8)):
                raise ValueError("Abweichendes Trade-Ergebnis")
            learned.add(uid)
            latest_learned=max(latest_learned,x.exit)
            for key in entries.keys(x,snapshot(x)):
                if key is not None:
                    history[key][0]+=1
                    history[key][1]+=x.r
        elif e["stage"]=="FILL":
            uid="TW:"+e["details"]
            x=by_id[uid]
            if (previous!=(now,k,d,False) or uid in filled or
                (x.entry,x.module,x.side,x.symbol)!=(now,item.module,d,sym)):
                raise ValueError("Fill ohne Freigabe")
            filled.add(uid)
            previous=None
        else:
            while upcoming is not None and upcoming.exit<now:
                expected+=1
                upcoming=next(ordered,None)
            # Unique, validated IDs plus the strict cutoff imply exact set equality.
            if latest_learned>=now or len(learned)!=expected:
                raise ValueError("Lernstand enthält falsche Abschlüsse")
            decisions+=1
            tr,shape,n,nj,logged_base,logged_est,retry,paused=e["details"].split()
            f=snapshot(item)
            if int(tr)!=("?","with","against","mixed").index(f.trend) or int(shape)!=(
                    "?","sweep","support","opposing","drive","other").index(f.candle):
                raise ValueError(f"Kerzenbild abweichend bei {now} {sym} {d}: {tr} {shape} / {f}")
            a,b,c,z=[history[g] if g is not None else (0,0.) for g in entries.keys(item,f)]
            base=a[1]/(a[0]+30)
            trend=(b[1]+30*base)/(b[0]+30)
            candle=(c[1]+30*base)/(c[0]+30)
            est=(z[1]+15*(trend+candle))/(z[0]+30)
            if (int(n)!=a[0] or int(nj)!=z[0] or retry not in ("0","1") or
                not math.isclose(base,float(logged_base),abs_tol=1e-8) or
                not math.isclose(est,float(logged_est),abs_tol=1e-8)):
                raise ValueError("Lernschätzung abweichend")
            weak=a[0]>=30 and z[0]>=30 and float(logged_est)<=0 and float(logged_base)<=0
            pause=weak and retry=="0" and streak[k,d]<4
            if int(paused)!=int(pause):
                raise ValueError("Unzulässige Entscheidung")
            streak[k,d]=streak[k,d]+1 if pause else 0
            previous=(now,k,d,pause)
            pauses+=pause
    if (learned!=set(by_id) or stats["tw_errors"] or stats["tw_learned"]!=len(learned)
        or stats["tw_paused"]!=pauses or decisions!=len(trades)+pauses):
        raise ValueError("Unvollständiges TrendWick-Journal")
    return dict(learned=len(learned),pause=pauses,decisions=decisions)


def run_one(output,w):
    cfg=dict(robust.settings("Dynamik"),leverage=20)
    start,end=mt5.WINDOWS[w]
    with tempfile.TemporaryDirectory() as work:
        source=build(Path(work)/"source")
        h=hashlib.sha256(mt5.fingerprint(source,NAME,w,cfg).encode())
        for file in (Path(__file__),HERE/"entries.py",HERE/"market.py"):
            h.update(file.read_bytes())
        digest=h.hexdigest()
        dst=output/w/NAME/digest[:16]
        dst.parent.mkdir(exist_ok=True,parents=True)
        cached=dst.exists()
        if not cached:
            p=Path(tempfile.mkdtemp(prefix=NAME+"-",dir=dst.parent))
            runpy.run_path(str(source/"tester.py"))["run"]("WickPattern",1500,p,
                date.fromisoformat(start),date.fromisoformat(end),**cfg)
        else:
            p=dst
        stats=ticks.analyse.analyse(p,dict(start=start,end=end,capital="1500"),**cfg)
        desk.load.cache_clear()
        _,trades,months,paid,cash=desk.load(p)
        records=entries.native_trades(p,"TW")
        learning=audit(desk.audit(p,"events"),records,stats)
        r=mt5.result_from_archive(NAME,w,digest,dst,stats,trades,months,paid,cash,learning,lab.return_pct)
        if cached:
            mt5.verify_saved(json.loads((p/"verified.json").read_text("utf8")),r)
        else:
            atomic_write(p/"verified.json",json.dumps(r,allow_nan=False,indent=2))
            p.rename(dst)
        print("VERIFIED",w,r["return_pct"],learning,flush=True)
        return r


def run(output):
    data=json.loads((output/"campaign"/"comparison.json").read_text("utf8"))
    native_review.checked_series(data)
    if not {"01","N"}<=set(data["windows"]):
        raise ValueError("Beide Kontrollen erforderlich")
    rows=[]
    comparison=[]
    target=output/"TrendWick"
    for w in ("01","N"):
        pair=[x for x in data["results"] if x["window"]==w][:2]
        comparison.extend(native_review.details(output,x) for x in pair)
        r=run_one(output,w)
        rows.extend([pair[0],r])
        path=Path(r["archive"])
        stats,trades,*_=desk.load(path)
        view={k:v for k,v in r.items() if k not in ("archive","fingerprint","trade_signature","monthly")}
        view.update(native_review.analyse_costs(r,trades,desk.audit(path,"deals"),stats))
        view["missing_cross"]=int(stats["intermarket_missing_minutes"])
        view["no_model"]=sum(e["stage"]=="ML_NO_MODEL" for e in desk.audit(path,"events"))
        comparison.append(view)
        entries.train_pass(output,r)
        atomic_write(target/"comparison.json",json.dumps(comparison,indent=2,allow_nan=False))
        page=native_review.render(comparison).replace("Ertrag, Risiko und Kosten","TrendWick im Vergleich")
        page=page.replace("</h1>","</h1><p>TrendWick lernt im MT5-Tester nach jedem abgeschlossenen Trade aus Modul, Richtung, Trend und Kerzenform. Die Spalte Lernpaare zählt bei TrendWick gebuchte Trades. Das Profil pausiert höchstens vier Gelegenheiten je Modul und Richtung in Folge. Die Kontrollprofile sind die geprüften Referenzläufe der Testserie.</p>",1)
        atomic_write(target/"comparison.html",page)
    from .charts import publish
    publish(output,rows)
    return rows


if __name__=="__main__":
    run(mt5.ROOT/"Backtests"/"V205"/"MT5")
