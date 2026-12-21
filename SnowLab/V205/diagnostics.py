"""Chronological module/month diagnostics and shadow-only warm-up experiments."""
from collections import defaultdict
from dataclasses import replace
from datetime import datetime, timezone
from math import isclose
import heapq
import html
import json
from .meta import load_window, WINDOWS, ROOT
from .pair_benchmark import score

COST=.05
PROFILES={"Original":(0,False), "NetPause":(30,False),
          "ShadowStart30":(30,True), "ShadowStart60":(60,True),
          "ModulNetPause":(30,False),"HierarchieNetPause":(30,False)}
CAPS=(0,1,3)
CUTOFF=int(datetime(2026,1,1,tzinfo=timezone.utc).timestamp())
MODULES=("Sniper","Impulse","ORB","Predator","S2","Long reversal","Shock retest","Daily wick","Impulse reclaim","ML","H1 failed sweep","Double fake")

def month(t):
    return datetime.fromtimestamp(t,timezone.utc).strftime("%Y-%m")

def classify(n,total,profile):
    minimum,shadow=PROFILES[profile]
    if n<minimum:
        return "warmup" if shadow else "accept"
    return "accept" if profile=="Original" or total>=COST*n else "pause"

def replay(rows,cap):
    """No slot released or result learned until strictly after its exit.
    Each candidate is either accepted, paused, warming up, or capacity-blocked.
    All candidates (including rejected candidates) remain shadow observations.
    """
    hist=defaultdict(lambda:[0,0.])
    modules=defaultdict(lambda:[0,0.])
    pending=[]
    active={name:[] for name in PROFILES}
    seen=set()
    for x in sorted(rows,key=lambda y:(y.entry,y.uid)):
        if x.uid in seen:
            raise ValueError("Duplicate candidate ID")
        seen.add(x.uid)
        while pending and pending[0][0]<x.entry:
            _,_,old=heapq.heappop(pending)
            h=hist[old.key];h[0]+=1;h[1]+=old.a
            m=modules[old.key[0]];m[0]+=1;m[1]+=old.a
        n,total=hist[x.key]
        mn,mt=modules[x.key[0]]
        actions={}
        for name in PROFILES:
            slots=active[name]
            while slots and slots[0]<x.entry:
                heapq.heappop(slots)
            use_module=name=="ModulNetPause" or (name=="HierarchieNetPause" and n<30)
            act=classify(mn if use_module else n,mt if use_module else total,name)
            if act=="accept" and cap and len(slots)>=cap:
                act="blocked"
            if act=="accept" and cap:
                heapq.heappush(slots,x.exit_a)
            actions[name]=act
        yield x,n,actions
        heapq.heappush(pending,(x.end,x.uid,x))

def bucket():
    return dict(candidates=0,accepted=0,warmup=0,pause=0,blocked=0,
                accepted_r=0.,baseline_r=0.,avoided_loss=0.,missed_win=0.,
                warmup_r=0.,pause_r=0.,blocked_r=0.)

def add(b,act,r):
    b["candidates"]+=1;b["baseline_r"]+=r
    if act=="accept":
        b["accepted"]+=1;b["accepted_r"]+=r
    else:
        b[act]+=1
        b[act+"_r"]+=r
        b["avoided_loss"]+=max(-r,0)
        b["missed_win"]+=max(r,0)

def finish(b):
    if b["candidates"]!=sum(b[k] for k in ("accepted","warmup","pause","blocked")):
        raise ValueError("Inconsistent action accounting")
    if not isclose(b["accepted_r"],b["baseline_r"]+b["avoided_loss"]-b["missed_win"],abs_tol=1e-8):
        raise ValueError("Inconsistent outcome accounting")
    if not isclose(b["baseline_r"],sum(b[k+"_r"] for k in ("accepted","warmup","pause","blocked")),abs_tol=1e-8):
        raise ValueError("Inconsistent reason accounting")
    return {k:round(v,4) if isinstance(v,float) else v for k,v in b.items()}

def analyze(rows,cap,detail=True):
    groups={p:defaultdict(bucket) for p in PROFILES}
    paths={p:defaultdict(list) for p in PROFILES}
    for x,n,actions in replay(rows,cap):
        m=month(x.entry);year=m[:4];key="/".join(x.key)
        r=x.a-COST
        for p,act in actions.items():
            group=groups[p]
            for k in ("all",year,*((m,"key:"+key,"yearkey:"+year+":"+key) if detail else ())):
                add(group[k],act,r)
            if act=="accept":
                paths[p]["all"].append((x.exit_a,r))
                paths[p][year].append((x.exit_a,r))
    out={}
    for p,g in groups.items():
        data={k:finish(v) for k,v in sorted(g.items())}
        for k in ("all","2025","2026"):
            if k in data:
                m=score(paths[p][k])
                data[k].update(closed_dd_r=m["closed_dd_r"],pf=m["pf"])
        out[p]=data
    return out

def timeline(root):
    # Source archives are different account histories. Exclude boundary-open
    # paths, not just duplicate calendar dates; this is a stitched cohort replay.
    old=load_window(root,"01")
    before=[x for x in old if x.entry<CUTOFF and x.end<CUTOFF]
    after=[replace(x,uid=x.uid+1000000) for x in load_window(root,"12") if x.entry>=CUTOFF]
    return before+after,len(before),len(after),sum(x.entry<CUTOFF<=x.end for x in old)

def run(root=ROOT):
    rows,n0,n1,boundary=timeline(root)
    continuous={str(c):analyze(rows,c,c==1) for c in CAPS}
    windows={}
    for k in WINDOWS:
        pairs=load_window(root,k)
        windows[k]={str(c):{p:r["all"] for p,r in analyze(pairs,c,False).items()} for c in CAPS}
    summary={}
    for c in CAPS:
        key=str(c)
        summary[key]={p:dict(positive=sum(w[key][p]["accepted_r"]>0 for w in windows.values()),
                             minimum=min(w[key][p]["accepted_r"] for w in windows.values()),
                             max_dd=max(w[key][p]["closed_dd_r"] for w in windows.values()))
                      for p in PROFILES}
    return dict(note="Bekannte Entwicklungsdaten, keine unabhängigen Testperioden oder Kontorenditen.",
                cost=COST,training_2025=n0,evaluation_2026=n1,boundary_excluded=boundary,
                continuous=continuous,windows=windows,summary=summary)

def report(data):
    def row(vals,tag="td"):
        return "<tr>"+"".join(f"<{tag}>{html.escape(str(v))}</{tag}>" for v in vals)+"</tr>"
    parts=['<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima · Lernfehler</title>',
           '<style>body{background:#09121f;color:#eff4fc;font:16px system-ui;margin:32px auto;max-width:1280px;padding:0 20px}h1,h2{color:#48dfba}table{border-collapse:collapse;width:100%;margin:16px 0 30px;background:#101f31}th,td{text-align:right;padding:8px;border-bottom:1px solid #223750}th:first-child,td:first-child{text-align:left}th{color:#a2b3c9}p{line-height:1.55}.note{color:#f6c56a}</style>',
           '<h1>ULTIMA · Lernfehler und Startphase</h1>',
           '<p class="note">'+html.escape(data["note"])+'</p>',
           f'<p>Fortgeführte Beobachtung: {data["training_2025"]} Paare aus 2025 und {data["evaluation_2026"]} aus Januar–November 2026, ohne doppelte Kalenderzeiträume. {data["boundary_excluded"]} jahresübergreifende offene Paare des ersten Archivs wurden ausgeschlossen. Es handelt sich nicht um dasselbe durchgehende Portfolio. Zusatzkosten: 0,05 R je ausgeführtem Originalpfad.</p>',
           '<p>NetPause führt in der Startphase grundsätzlich den Originalpfad aus. ShadowStart30 und ShadowStart60 sammeln pro Modul und Originalrichtung zunächst 30 bzw. 60 vollständig bekannte Paarergebnisse ausschließlich im Schattenmodus. Danach gilt derselbe Kostenfilter. Auch ausgelassene und blockierte Pfade bleiben Beobachtungen. ModulNetPause lernt je Modul richtungsübergreifend. HierarchieNetPause nutzt den gemeinsamen Modulstand, solange für die konkrete Richtung weniger als 30 Ergebnisse bekannt sind, und wechselt anschließend auf den Richtungsstand. Beide nutzen eine feste Mindestanzahl von 30 und den identischen Kostenpuffer. Die Modelle werden nicht anhand von 2026-Ergebnissen neu konfiguriert.</p>']
    for cap,ps in data["continuous"].items():
        parts.extend([f'<h2>{("Keine Slotgrenze" if cap=="0" else "Maximal "+cap+" offene Pfade")} · getrennter Jahresvergleich</h2>','<table>',
                      row(["Profil","2025 R","2026 R","2026 Pfad-DD R","2026 Trades","2026 Warm-up","2026 Pausen","2026 blockiert","12 Fenster positiv"],"th")])
        for p,g in ps.items():
            r=g["2026"]
            parts.append(row([p,g["2025"]["accepted_r"],r["accepted_r"],r["closed_dd_r"],r["accepted"],r["warmup"],r["pause"],r["blocked"],data["summary"][cap][p]["positive"]]))
        parts.append("</table>")
    ps=data["continuous"]["1"]
    parts.extend(['<h2>Monatliche Entry-Kohorten · 1 Pfad</h2>',
        '<p>Der gesamte spätere Pfadertrag wird dem Einstiegsmonat zugeordnet. Dies ist keine monatliche Kontorendite, und DD wird separat nach Ausstiegszeit berechnet.</p>',
        '<table>',row(["Einstiegsmonat",*PROFILES],"th")])
    for m in sorted(k for k in ps["Original"] if len(k)==7 and k[4]=="-"):
        parts.append(row([m,*[ps[p][m]["accepted_r"] for p in PROFILES]]))
    parts.extend(['</table>','<h2>Modul-/Richtungsauswertung 2026 · NetPause, 1 Pfad</h2>',
                  '<p>„Pause R“ und „Blockiert R“ zeigen die hypothetischen Netto-R der in dieser Kategorie ausgelassenen Originalpfade. Negative Werte bedeuten ausgelassene Verluste. „Vermieden“ summiert sämtliche negative ausgelassene Pfade, „Verpasst“ positive. Die Kapazitätsbelegung unterscheidet sich nach Strategie; diese Zahlen sind keine isolierte Kausalwirkung des Lernfilters.</p>',
                  '<table>',row(["Modul/Seite","Kandidaten","Ausgeführt","Lernpause","Blockiert","R ausgeführt","Pause R","Blockiert R","Verluste vermieden R","Gewinne verpasst R"],"th")])
    for k,r in ps["NetPause"].items():
        if k.startswith("yearkey:2026:"):
            module,side=k.split(":")[-1].split("/")
            label=f"K{module} {MODULES[int(module)]} "+("Long" if side=="1" else "Short")
            parts.append(row([label,r["candidates"],r["accepted"],r["pause"],r["blocked"],r["accepted_r"],r["pause_r"],r["blocked_r"],r["avoided_loss"],r["missed_win"]]))
    parts.extend(['</table>','<p>Positiver Pfadertrag ist kein Nachweis profitablen Echtgeldhandels. Die ursprünglichen MT5-Risiko-, Konflikt-, Wiederentry- und Lotregeln fehlen. HierarchieNetPause ist für den nativen Tester vorbereitet, aber noch nicht kompiliert oder nativ getestet. Die übrigen neuen Varianten bleiben Offline-Forschung.</p></html>'])
    return "\n".join(parts)

def main():
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report",type=Path,default=Path(__file__).parent)
    args=p.parse_args()
    data=run()
    args.report.mkdir(parents=True,exist_ok=True)
    (args.report/"diagnostics_results.json").write_text(json.dumps(data,separators=(",",":"),ensure_ascii=False,allow_nan=False),encoding="utf-8")
    (args.report/"diagnostics_report.html").write_text(report(data),encoding="utf-8")
    print(args.report/"diagnostics_report.html")

if __name__=="__main__":
    main()
