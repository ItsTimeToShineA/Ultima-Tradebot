"""Generate and run separate V205 Strategy Tester candidates, never live."""
from datetime import date,timedelta
import hashlib
import html
import json
import os
from pathlib import Path
import runpy
import shutil
import tempfile

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"SnowLab"/"V203"
HERE=Path(__file__).resolve().parent
PROFILES={"Dynamik":0,"Beobachten":1,"Pause":2,"Richtung":3,"MarktPause":4,"MarktRichtung":5,"AktuellPause":6,"AktuellRichtung":7,"120Pause":8,"120Richtung":9,"NetPause":10,"Beobachten1Gold":11,"NetPause1Gold":12,"HierarchieNetPause":13,"HierarchieNetPause1Gold":14,"Selektiv3Gold":15,"Hierarchie2Gold":16}
WINDOWS={f"{m:02}":(date(2025,m,1).isoformat(),(date(2026,m,1)-timedelta(days=1)).isoformat()) for m in range(1,13)}
WINDOWS["N"]=("2026-01-01","2026-11-30")
WINDOWS["L"]=("2025-01-01","2026-11-30")
DEFAULT=("Dynamik","Beobachten","Pause","NetPause1Gold","Beobachten1Gold","HierarchieNetPause1Gold","Hierarchie2Gold","Selektiv3Gold")
EA="SNOW5_V203_WickPattern.mq5"
HEADER="SNOW5_Validation.mqh"

def replace_once(code,old,new):
    if code.count(old)!=1:
        raise ValueError("EA-Vorlage geändert: "+old)
    return code.replace(old,new,1)

def patch(ea,validation,mode):
    if mode not in (1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16):
        raise ValueError("Invalid experiment")
    if 'if(!tester)return INIT_FAILED;' not in ea:
        raise ValueError("Tester-only guard missing")
    # Define mode before the original validation header is included.
    marker='#include "SNOW5_Validation.mqh"'
    ea=replace_once(ea,marker,f'const int V205_MODE={mode};\n'+marker)
    # First shadow pair remains the original signal even when the real order is
    # filtered. The reverse order re-enters all existing checks (including
    # directional cost, risk, stop, exposure and margin checks).
    anchor='void Enter(SnowSignal &s,datetime t)'
    ea=replace_once(ea,anchor,'void Enter(SnowSignal &s,datetime t,bool v205Flipped=false)')
    ea=replace_once(ea,'   StartPair(t,k,d,distance,rr,holdMins[k],q);','''   if(!v205Flipped)
   {
      double v205M15=-1,v205H1=-1,v205Eff=-1;
      int v205Ctx=(k==12?-1:V205Market(t,v205M15,v205H1,v205Eff));
      StartPair(t,k,d,distance,rr,holdMins[k],q,v205Ctx);
      if(k!=12)
      {
         int action=V205Route(t,k,d,secondLimit>0,v205Ctx,v205M15,v205H1,v205Eff);
         if(action==2){Skip(t,k,d,"V205_PAUSE");return;}
         if(action==1)
         {
            SnowSignal flip;flip=s;
            flip.d=-d;
            flip.dist=distance;
            flip.rr=rr;
            flip.stop=(flip.d>0?q.ask:q.bid)-flip.d*distance;
            Enter(flip,t,true);
            return;
         }
      }
   }''')
    if mode in (11,12,14,15,16):
        # A matched cap-only observation control and cap + NetPause variant.
        # Keep all original limits, including NASDAQ and the global cap of 3.
        marker="void Enter(SnowSignal &s,datetime t,bool v205Flipped=false)"
        ea=replace_once(ea,marker,'''int V205GoldCount()
{
   int count=0;
   for(int z=PositionsTotal()-1;z>=0;z--)
   {
      if(PositionGetTicket(z)==0||!IsOurs())return -1;
      if(PositionGetString(POSITION_SYMBOL)==GoldSymbol)count++;
   }
   return count;
}
'''+marker)
        gate='   if(count>=3){Skip(t,k,d,"POSITION_CAP");return;}'
        if mode==15:
            # Snapshot actual Gold position count before the learner decision.
            ea=replace_once(ea,"   if(!v205Flipped)\n   {","   int v205GoldAtRoute=-1;\n   if(!v205Flipped)\n   {")
            ea=replace_once(ea,"int action=V205Route(t,k,d,secondLimit>0,v205Ctx,v205M15,v205H1,v205Eff);",
                "v205GoldAtRoute=V205GoldCount();\n         int action=V205Route(t,k,d,secondLimit>0,v205Ctx,v205M15,v205H1,v205Eff,v205GoldAtRoute);")
            ea=replace_once(ea,gate,gate+'''
   if(k!=12)
   {
      int v205GoldNow=V205GoldCount();
      if(v205GoldNow<0||v205GoldNow>v205GoldAtRoute)
      {Skip(t,k,d,"V205_GOLD_CAP");return;}
   }''')
        else:
            limit=2 if mode==16 else 1
            ea=replace_once(ea,gate,gate+'''
   int v205GoldCount=V205GoldCount();
   if(v205GoldCount<0){Skip(t,k,d,"EXPOSURE","V205 gold cap");return;}
   if(k!=12&&v205GoldCount>=LIMIT){Skip(t,k,d,"V205_GOLD_CAP");return;}'''.replace("LIMIT",str(limit)))
            ea=replace_once(ea,"   bool verified=Exposure(pr,pn,pc);",
                f"   bool verified=Exposure(pr,pn,pc);\n   int v205PostGold=V205GoldCount();\n   if(v205PostGold<0||v205PostGold>{limit})verified=false;")
    # Preserve the pair's original distance and target multiple for the flip.
    # The EA still recalculates broker-rounded stops from the actual quote.
    ea=replace_once(ea,'if(secondLimit<=0&&(k==7||k==8||k==9))',
                    'if(!v205Flipped&&secondLimit<=0&&(k==7||k==8||k==9))')
    ea=replace_once(ea,'   AuditEvent(t,k,d,"SIGNAL","native",0,s.stop,0,0,0,0);',
                    '   AuditEvent(t,k,d,"SIGNAL",v205Flipped?"V205_reverse":"native",0,s.stop,0,0,0,0);')
    ea=replace_once(ea,'   if(!tester)return INIT_FAILED;',
                    '   if(!tester)return INIT_FAILED;\n   if(!CompareCoinFlip)return INIT_PARAMETERS_INCORRECT;')
    marker='      Metric("depth_only"'
    ea=replace_once(ea,marker,'''      Metric("v205_mode",-1,V205_MODE);
      Metric("v205_gold_cap",-1,(V205_MODE==16?2:((V205_MODE==11||V205_MODE==12||V205_MODE==14)?1:0)));
      Metric("v205_selective",-1,(V205_MODE==15?1:0));
      Metric("v205_learned",-1,v205Learned);Metric("v205_committed",-1,v205Committed);
      Metric("v205_original",-1,v205Original);Metric("v205_pause",-1,v205Pause);
      Metric("v205_flip",-1,v205Flip);Metric("v205_retry",-1,v205Retry);
      Metric("v205_errors",-1,v205Errors);
      Metric("v205_context_known",-1,v205ContextKnown);Metric("v205_context_used",-1,v205ContextUsed);
      Metric("v205_recent_used",-1,v205RecentUsed);
'''+marker)
    validation=replace_once(validation,"   int k,d,hold;","   int k,d,hold,v205Context;")
    validation=replace_once(validation,"int hold,MqlTick &q)","int hold,MqlTick &q,int v205Ctx)")
    validation=replace_once(validation,"   pairTrials[i].active=true;","   pairTrials[i].v205Context=v205Ctx;\n   pairTrials[i].active=true;")
    hook='void WritePair(int i,bool censored)'
    validation=replace_once(validation,hook,(HERE/"PairLearning.mqh").read_text(encoding="utf-8")+'\n'+hook)
    validation=replace_once(validation,'   if(valid)pairsFinished[k]++;else pairsCensored[k]++;',
                            '''   if(valid)
   {
      pairsFinished[k]++;
      V205Stage(pairTrials[i].signal,k,pairTrials[i].d,pairTrials[i].a,pairTrials[i].b,pairTrials[i].v205Context);
   }
   else pairsCensored[k]++;''')
    return ea,validation

def build(dest,profile,source=SOURCE):
    mode=PROFILES[profile]
    dest=Path(dest)
    dest.mkdir(parents=True,exist_ok=False)
    for sub in ("R1","WickPattern"):
        (dest/sub).mkdir()
        for f in (source/sub).iterdir():
            if f.is_file() and f.suffix in (".mq5",".mqh",".set"):
                shutil.copyfile(f,dest/sub/f.name)
    shutil.copyfile(source/"tester.py",dest/"tester.py")
    if mode:
        ep,hp=dest/"WickPattern"/EA,dest/"R1"/HEADER
        ea,header=patch(ep.read_text(encoding="utf-8-sig"),hp.read_text(encoding="utf-8-sig"),mode)
        ep.write_text(ea,encoding="utf-8-sig")
        hp.write_text(header,encoding="utf-8-sig")
    return dest

def fingerprint(src,profile,window,cfg):
    h=hashlib.sha256()
    h.update(json.dumps([profile,window,WINDOWS[window],1500,cfg],sort_keys=True).encode())
    for p in sorted([src/"tester.py",*list((src/"R1").glob("*")),*list((src/"WickPattern").glob("*"))]):
        if p.is_file():
            h.update(p.relative_to(src).as_posix().encode())
            h.update(p.read_bytes())
    # Changed runner/verification/report logic invalidates any cached manifest.
    h.update(Path(__file__).read_bytes())
    h.update((HERE/"verify_mt5.py").read_bytes())
    for name in ("analyse.py",):
        h.update((SOURCE/name).read_bytes())
    for name in ("desk.py","robust.py","ticks.py","lab.py"):
        h.update((SOURCE.parent/name).read_bytes())
    return h.hexdigest()

def trade_signature(trades):
    # Compare actual transaction content, not account-assigned position IDs.
    fields=("t","u","module","symbol","side","price","close","sl","tp","lots","net")
    rows=[[t[k] for k in fields] for t in trades]
    return hashlib.sha256(json.dumps(rows,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def controls_match(x,y):
    return (all(abs(x[k]-y[k])<=1e-8 for k in ("net_eur","equity_dd_pct","trades","profit_factor"))
            and x["monthly"]==y["monthly"] and x["trade_signature"]==y["trade_signature"])

def result_from_archive(profile,window,digest,dst,stats,trades,months,paid,cash,learning,return_pct):
    """Derive report metrics from verified raw evidence, never from old JSON."""
    if (paid!=1500 or not trades or stats["leverage"]!=20 or stats["quote_gaps"] or
        stats["postfill_unknown_or_breach"] or stats["monthly_payments"]):
        raise ValueError("Daten-, Risiko- oder Einzahlungsprüfung fehlgeschlagen: "+str(dst))
    start,end=WINDOWS[window]
    result=dict(profile=profile,window=window,fingerprint=digest,start=start,end=end,
                capital=1500,leverage=20,net_eur=round(float(cash-paid),2),
                return_pct=float(return_pct(cash-paid,paid)),equity_dd_pct=stats["equity_dd_pct"],
                trades=len(trades),win_rate=100*sum(t["net"]>0 for t in trades)/len(trades),
                profit_factor=stats["profit_factor"],learning=learning,trade_signature=trade_signature(trades),
                monthly={m:float(v[2]) for m,v in months.items()},archive=str(dst))
    if window=="L":
        # Balance-based 2026 segment for the continuous tester run.
        initial_2026=float(paid)+sum(v for m,v in result["monthly"].items() if m<"2026-01")
        net_2026=sum(v for m,v in result["monthly"].items() if m>="2026-01")
        result["segment_2026"]=dict(balance_at_start=round(initial_2026,2),net_eur=round(net_2026,2),
                                    booked_return_pct=round(100*net_2026/initial_2026,4) if initial_2026>0 else None)
    return result

def verify_saved(saved,actual):
    # Archive may have moved to another root; all financial metrics, identity,
    # learning counters and monthly flows must agree exactly with raw evidence.
    a={k:v for k,v in actual.items() if k!="archive"}
    b={k:v for k,v in saved.items() if k!="archive"}
    if a!=b:
        raise ValueError("Gespeicherte Auswertung stimmt nicht mit dem Audit überein")
    return actual

def verified_run(profile,window,output):
    from SnowLab import lab, ticks, desk, robust
    from .verify_mt5 import verify_archive
    start,end=WINDOWS[window]
    cfg=dict(robust.settings("Dynamik"),leverage=20)
    with tempfile.TemporaryDirectory() as work:
        source=build(Path(work)/"source",profile)
        digest=fingerprint(source,profile,window,cfg)
        dst=output/window/profile/digest[:16]
        manifest=dst/"verified.json"
        def derive(p):
            # Recheck original MT5 report, period, settings, tick quality,
            # cash flows and learning audit, even for an already cached run.
            stats=ticks.analyse.analyse(p,dict(start=start,end=end,capital="1500"),**cfg)
            desk.load.cache_clear()
            _,trades,months,paid,cash=desk.load(p)
            learning=verify_archive(p,PROFILES[profile])
            return result_from_archive(profile,window,digest,dst,stats,trades,months,paid,cash,learning,lab.return_pct)
        if manifest.exists():
            saved=json.loads(manifest.read_text(encoding="utf-8"))
            if saved["fingerprint"]!=digest:
                raise ValueError("Abweichender Quellstand")
            actual=verify_saved(saved,derive(dst))
            print("REVERIFIED",window,profile,actual["return_pct"],actual["equity_dd_pct"],flush=True)
            return actual
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists():
            raise ValueError("Unvollständiges Archiv: "+str(dst))
        # Never overwrite failed tests. They remain in the temporary result folder.
        p=Path(tempfile.mkdtemp(prefix=profile+"-",dir=dst.parent))
        tester=runpy.run_path(str(source/"tester.py"))["run"]
        print("START",window,profile,p,flush=True)
        tester("WickPattern",1500,p,date.fromisoformat(start),date.fromisoformat(end),**cfg)
        result=derive(p)
        (p/"verified.json").write_text(json.dumps(result,indent=2,allow_nan=False),encoding="utf-8")
        p.rename(dst)
        print("VERIFIED",window,profile,result["return_pct"],result["equity_dd_pct"],flush=True)
        return result


def write_report(output,results):
    output.mkdir(parents=True,exist_ok=True)
    (output/"comparison.json").write_text(json.dumps(results,indent=2,allow_nan=False),encoding="utf-8")
    headers=["Fenster","Profil","Netto EUR","Rendite %","Equity-DD %","Trades","Treffer %","PF","Lernpaare","Pausen","Umkehrungen","Kontext bekannt","Kontext genutzt","Aktuell genutzt"]
    lines=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima V205 · MT5</title>',
           '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1180px;padding:0 20px}h1{color:#48dfba}table{border-collapse:collapse;width:100%;background:#101f31}th,td{text-align:right;padding:10px;border-bottom:1px solid #223750}th{color:#a2b3c9}</style>',
           '<h1>V205 · Portfoliovergleich im MT5-Tester</h1>',
           '<p>Geprüfte historische Testergebnisse mit 1.500 EUR und 1:20. Die rollierenden Jahresfenster überlappen. Keine Live-Freigabe. Umkehrungen sind Entscheidungen und keine Anzahl ausgeführter Gegentrades.</p>',
           '<table><tr>'+''.join('<th>'+html.escape(x)+'</th>' for x in headers)+'</tr>']
    for r in results:
        l=r["learning"]
        cells=[r["window"],r["profile"],r["net_eur"],r["return_pct"],round(r["equity_dd_pct"],2),r["trades"],round(r["win_rate"],2),round(r["profit_factor"],3),l.get("learned",0),l.get("pause",0),l.get("flip",0),l.get("context_known",0),l.get("context_used",0),l.get("recent_used",0)]
        lines.append('<tr>'+''.join('<td>'+html.escape(str(x))+'</td>' for x in cells)+'</tr>')
    lines.append("</table>")
    long=[r for r in results if "segment_2026" in r]
    if long:
        lines.extend(["<h2>2026 mit weitergeführtem Lernstand und Konto</h2>",
                      "<p>Saldo zum Jahreswechsel und gebuchte Gewinne ab Januar 2026. Über den Jahreswechsel offene Positionen verbleiben im Konto. Dieser Teilwert verwendet den Saldo, keine marktbewertete Equity.</p>",
                      "<table><tr><th>Profil</th><th>Saldo Jahreswechsel EUR</th><th>Netto 2026 EUR</th><th>Saldo-Rendite 2026 %</th></tr>"])
        for r in long:
            x=r["segment_2026"]
            lines.append("<tr>"+"".join("<td>"+html.escape(str(v))+"</td>" for v in (r["profile"],x["balance_at_start"],x["net_eur"],x["booked_return_pct"]))+"</tr>")
        lines.append("</table>")
    by_profile={r["profile"]:r for r in results}
    if {"Dynamik","Beobachten"}<=set(by_profile):
        a,b=by_profile["Dynamik"],by_profile["Beobachten"]
        equal=controls_match(a,b)
        lines.append("<p>Kontrolllauf: "+("Dynamik reproduziert." if equal else "WARNUNG: Beobachten weicht von Dynamik ab. Ursachen prüfen, bevor die Variante beurteilt wird.")+"</p>")
    else:
        lines.append("<p>Kontrolllauf noch nicht vollständig.</p>")
    lines.append("</html>")
    (output/"comparison.html").write_text("\n".join(lines),encoding="utf-8")

def main():
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--window",choices=WINDOWS,default="01")
    p.add_argument("--profiles",nargs="+",choices=PROFILES,default=list(DEFAULT))
    p.add_argument("--output",type=Path,default=ROOT/"Backtests"/"V205"/"MT5")
    p.add_argument("--prepare",action="store_true",help="Generate isolated source copies only")
    a=p.parse_args()
    if len(set(a.profiles))!=len(a.profiles):
        p.error("Profile dürfen nicht doppelt angegeben werden.")
    if a.prepare:
        a.output.mkdir(parents=True,exist_ok=True)
        for profile in a.profiles:
            path=build(a.output/("Source-"+profile),profile)
            print(path,flush=True)
        return
    if os.name!="nt":
        p.error("MT5/MetaEditor für Windows erforderlich. --prepare ist auch ohne MT5 möglich.")
    results=[]
    report_folder=a.output/a.window
    for profile in a.profiles:
        results.append(verified_run(profile,a.window,a.output))
        write_report(report_folder,results)
        if {"Dynamik","Beobachten"}<={r["profile"] for r in results}:
            x,y=[next(r for r in results if r["profile"]==name) for name in ("Dynamik","Beobachten")]
            if not controls_match(x,y):
                print("WARNUNG: Beobachten weicht von Dynamik ab; Vergleiche müssen geprüft werden.",flush=True)
                # Continue the separately authorized tests. The control failure
                # is displayed in the report and limits interpretation.


if __name__=="__main__":
    main()
