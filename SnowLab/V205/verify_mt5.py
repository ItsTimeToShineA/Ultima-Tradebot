"""Independently verify every MT5 online learning decision against prior audit events."""
from collections import Counter, defaultdict
from math import isclose, isfinite
from .archive import read

def choice(n,a,b):
    if n<30:
        return 0
    return max((0,1,2),key=lambda k:(a,b,0)[k])

def action(mode,suggestion,retry):
    if mode==1 or retry:
        return 0
    if mode==2 and suggestion==1:
        return 2
    return suggestion

def fail(message):
    raise ValueError("V205-Audit: "+message)

def verify_events(events,pairs,mode,summary=None):
    if mode not in (0,1,2,3):
        fail("unbekannter Modus")
    pending=defaultdict(lambda:[0,0.,0.])
    history=defaultdict(lambda:[0,0.,0.])
    last_time=None
    learned=Counter()
    pair_values=defaultdict(list)
    counts=Counter()
    def flush():
        for key,(n,a,b) in pending.items():
            h=history[key]
            h[0]+=n;h[1]+=a;h[2]+=b
        pending.clear()
    for e in events:
        stage=e["stage"]
        if not stage.startswith("V205_"):
            continue
        if mode==0:
            fail("Dynamik enthält V205-Ereignisse")
        now=int(e["now"])
        if last_time is not None and now<last_time:
            fail("Auditzeit läuft rückwärts")
        if last_time is not None and now>last_time:
            flush()
        last_time=now
        k,d=e["module"],e["signal_side"]
        if not 0<=int(k)<12 or d not in ("1","-1"):
            fail("unbekannter Lernkontext")
        key=(k,d)
        data=dict(z.split("=",1) for z in e["details"].split())
        a,b=float(data["a"]),float(data["b"])
        if not all(map(isfinite,(a,b))):
            fail("ungültiger R-Wert")
        if stage=="V205_LEARN":
            h=pending[key]
            h[0]+=1;h[1]+=a;h[2]+=b
            learned[(e["minute"],k,d)]+=1
            pair_values[(e["minute"],k,d)].append((a,b,now))
            counts["learned"]+=1
        elif stage=="V205_DECISION":
            n,ha,hb=history[key]
            if n!=int(data["n"]) or not isclose(a,ha,abs_tol=1e-8,rel_tol=1e-10) or not isclose(b,hb,abs_tol=1e-8,rel_tol=1e-10):
                fail("Lernstand stimmt nicht bei "+e["minute"])
            retry=int(data["retry"])
            if retry not in (0,1):
                fail("ungültige Wiedereinstiegskennung")
            # Use logged full-precision aggregate for tie resolution; also check
            # that it agrees with the causal replay above within rounding error.
            suggest=choice(n,a,b)
            if int(data["suggest"])!=suggest:
                fail("falscher Vorschlag bei "+e["minute"])
            act=action(mode,suggest,retry)
            if int(data["action"])!=act:
                fail("falsche Aktion bei "+e["minute"])
            counts[("original","flip","pause")[act]]+=1
            counts["retry"]+=retry
        else:
            fail("unbekanntes Lernereignis "+stage)
    if mode:
        complete=defaultdict(list)
        for p in pairs:
            if p["status"]=="complete":
                ident=(p["signal_epoch"],p["module"],p["signal_side"])
                complete[ident].append((float(p["R_actual"]),float(p["R_opposite"]),
                                        max(int(p["exit_actual_epoch"]),int(p["exit_opposite_epoch"]))))
        if learned!=Counter({k:len(v) for k,v in complete.items()}):
            fail("Lernpaare stimmen nicht mit dem Paarjournal überein")
        for key,vs in complete.items():
            # Multiple identical signal IDs are handled as a multiset.
            observed=sorted(pair_values[key])
            expected=sorted(vs)
            for (a,b,now),(pa,pb,end) in zip(observed,expected):
                if not isclose(a,pa,abs_tol=1e-8,rel_tol=1e-10) or not isclose(b,pb,abs_tol=1e-8,rel_tol=1e-10) or now<end:
                    fail("Paarwert oder Verfügbarkeitszeit stimmt nicht: "+str(key))
        if not counts["learned"] or not sum(counts[k] for k in ("original","pause","flip")):
            fail("keine Lernentscheidungen")
        if summary is not None:
            if summary.get("v205_mode")!=mode or summary.get("v205_errors")!=0:
                fail("Modus oder Fehlerzähler")
            for key in ("learned","original","pause","flip","retry"):
                if summary.get("v205_"+key)!=counts[key]:
                    fail("Zählerabweichung: "+key)
            # MQL flushes only when a new learner event occurs; any final
            # incomplete observation second is deliberately left pending.
            committed=sum(x[0] for x in history.values())
            if summary.get("v205_committed")!=committed:
                fail("abweichender veröffentlichter Lernstand")
    elif summary is not None and summary.get("v205_mode",0)!=0:
        fail("Dynamik-Modus falsch")
    return dict(counts)

def verify_archive(path,mode):
    tag=(path/"tag.txt").read_text().strip()
    if not tag.isalnum():
        fail("ungültige Kennung")
    def data(kind):
        return read(path/f"SNOW5_R1_{tag}_{kind}.csv")
    summary={r["metric"]:float(r["value"]) for r in data("summary") if r["module"]=="-1"}
    return verify_events(data("events"),data("pairs"),mode,summary)
