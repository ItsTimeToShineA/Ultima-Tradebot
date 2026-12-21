"""Independently verify every MT5 online learning decision against prior audit events."""
from collections import Counter, defaultdict, deque
from math import isclose, isfinite
from .archive import read
from .market import context_bucket

def choice(n,a,b):
    if n<30:
        return 0
    return max((0,1,2),key=lambda k:(a,b,0)[k])

def contextual_choice(n,a,b,cn,ca,cb):
    if n>=30 and cn>=15:
        return choice(n,ca+30*a/n,cb+30*b/n),True
    return choice(n,a,b),False

def action(mode,suggestion,retry):
    if mode in (1,11) or retry:
        return 0
    if mode in (2,4,6,8) and suggestion==1:
        return 2
    return suggestion

def fail(message):
    raise ValueError("V205-Audit: "+message)

def verify_events(events,pairs,mode,summary=None):
    if mode not in (0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16):
        fail("unbekannter Modus")
    pending=defaultdict(lambda:[0,0.,0.])
    history=defaultdict(lambda:[0,0.,0.])
    pending_recent=defaultdict(lambda:deque(maxlen=120 if mode in (8,9) else 60))
    recent=defaultdict(lambda:deque(maxlen=120 if mode in (8,9) else 60))
    last_time=None
    learned=Counter()
    pair_values=defaultdict(list)
    counts=Counter()
    decisions_context=Counter()
    learned_context=Counter()
    def flush():
        for key,(n,a,b) in pending.items():
            h=history[key]
            h[0]+=n;h[1]+=a;h[2]+=b
        pending.clear()
        for key,vals in pending_recent.items():
            recent[key].extend(vals)
        pending_recent.clear()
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
        ctx=int(data.get("ctx",-1))
        if not -1<=ctx<8 or (ctx>=0 and mode not in (4,5)):
            fail("ungültige Marktposition")
        a,b=float(data["a"]),float(data["b"])
        if not all(map(isfinite,(a,b))):
            fail("ungültiger R-Wert")
        if stage=="V205_LEARN":
            h=pending[key]
            h[0]+=1;h[1]+=a;h[2]+=b
            if 6<=mode<=9 or mode==15:
                pending_recent[key].append((a,b))
            if ctx>=0:
                c=pending[(*key,ctx)]
                c[0]+=1;c[1]+=a;c[2]+=b
            if mode in (4,5):
                ident=(e["minute"],k,d,ctx)
                learned_context[ident]+=1
                if learned_context[ident]>decisions_context[ident]:
                    fail("Lernkontext ohne passende ursprüngliche Entscheidung")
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
            if mode in (4,5):
                vals=tuple(float(data[k]) for k in ("m15","h1","eff"))
                if not all(map(isfinite,vals)):
                    fail("ungültige Marktmerkmale")
                if ctx>=0:
                    if not all(0<=v<=1 for v in vals) or context_bucket(vals)!=ctx:
                        fail("Marktmerkmale stimmen nicht mit Kontext überein")
                    cn,ca,cb=history[(*key,ctx)]
                    counts["context_known"]+=1
                else:
                    if vals!=(-1.,-1.,-1.):
                        fail("fehlende Marktmerkmale nicht gekennzeichnet")
                    cn,ca,cb=0,0.,0.
                decisions_context[(e["minute"],k,d,ctx)]+=1
                if (int(data["cn"])!=cn or not isclose(float(data["ca"]),ca,abs_tol=1e-8,rel_tol=1e-10)
                    or not isclose(float(data["cb"]),cb,abs_tol=1e-8,rel_tol=1e-10)):
                    fail("Markt-Lernstand stimmt nicht")
                suggest,used=contextual_choice(n,a,b,cn,float(data["ca"]),float(data["cb"]))
                if int(data["used"])!=int(used):
                    fail("abweichende Kontextfreigabe")
                counts["context_used"]+=int(used)
            if 6<=mode<=9 or mode==15:
                xs=recent[key]
                rn,ra,rb=len(xs),sum(x[0] for x in xs),sum(x[1] for x in xs)
                if (int(data["rn"])!=rn or not isclose(float(data["ra"]),ra,abs_tol=1e-8,rel_tol=1e-10)
                    or not isclose(float(data["rb"]),rb,abs_tol=1e-8,rel_tol=1e-10)):
                    fail("abweichender jüngster Lernstand")
                if mode!=15:
                    suggest=choice(rn,float(data["ra"]),float(data["rb"]))
                counts["recent_used"]+=rn>=30
            if mode in (10,12):
                suggest=0 if n<30 or a>=.05*n else 2
            if mode in (13,14,15,16):
                on,oa,_=history[(k,"-1" if d=="1" else "1")]
                mn,ma=n+on,ha+oa
                logged_ma=float(data["ma"])
                pooled=n<30
                if (int(data["mn"])!=mn or not isclose(logged_ma,ma,abs_tol=1e-8,rel_tol=1e-10)
                    or int(data["pooled"])!=int(pooled)):
                    fail("abweichender hierarchischer Lernstand")
                hn,hs=(mn,logged_ma) if pooled else (n,a)
                suggest=0 if hn<30 or hs>=.05*hn else 2
                counts["pooled"]+=int(pooled)
            if int(data["suggest"])!=suggest:
                fail("falscher Vorschlag bei "+e["minute"])
            act=action(mode,suggest,retry)
            if mode==15:
                gold=int(data["gold"])
                if not -1<=gold<=3:
                    fail("ungültige Goldbelegung")
                threshold=.15 if gold==1 else .25
                slot_ok=(gold==0 or (gold in (1,2) and n>=30 and rn>=30
                         and a>=threshold*n and float(data["ra"])>=threshold*rn))
                if int(data["slot_ok"])!=int(slot_ok):
                    fail("abweichende Zusatzpositionsfreigabe")
                if not slot_ok:
                    act=2
                    counts["slot_denied"]+=1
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
            if summary.get("v205_gold_cap",0)!=(2 if mode==16 else int(mode in (11,12,14))):
                fail("abweichende Gold-Positionsgrenze")
            if summary.get("v205_selective",0)!=int(mode==15):
                fail("abweichende selektive Kapazitätsregel")
            if summary.get("v205_mode")!=mode or summary.get("v205_errors")!=0:
                fail("Modus oder Fehlerzähler")
            for key in ("learned","original","pause","flip","retry"):
                if summary.get("v205_"+key)!=counts[key]:
                    fail("Zählerabweichung: "+key)
            # MQL flushes only when a new learner event occurs; any final
            # incomplete observation second is deliberately left pending.
            if mode in (4,5):
                for key in ("context_known","context_used"):
                    if summary.get("v205_"+key)!=counts[key]:
                        fail("Zählerabweichung: "+key)
            if (6<=mode<=9 or mode==15) and summary.get("v205_recent_used")!=counts["recent_used"]:
                fail("Zählerabweichung: recent_used")
            committed=sum(x[0] for k,x in history.items() if len(k)==2)
            if summary.get("v205_committed")!=committed:
                fail("abweichender veröffentlichter Lernstand")
    elif summary is not None and summary.get("v205_mode",0)!=0:
        fail("Dynamik-Modus falsch")
    return dict(counts)

def verify_gold_cap(deals,maximum=1,admissions=None):
    """Independently reconstruct open Gold positions from booked deals."""
    active={}
    peak=0
    for d in sorted(deals,key=lambda r:(int(r["time"]),int(r["deal"]))):
        uid=d["position_id"]
        if uid=="0" or not 0<=int(d["module"])<12:
            continue
        volume=float(d["volume"])
        if not isfinite(volume) or volume<=0:
            fail("ungültiges Gold-Volumen")
        if d["entry_type"]=="0":
            if uid in active:
                fail("mehrere Gold-Einstiegslegs")
            if admissions is not None:
                if uid not in admissions or not len(active)<=admissions.pop(uid)<=2:
                    fail("Gold-Deal widerspricht voriger selektiver Freigabe")
            active[uid]=volume
            peak=max(peak,len(active))
            if peak>maximum:
                fail("Gold-Positionsgrenze im Dealjournal überschritten")
        elif d["entry_type"]=="1":
            if uid not in active or not isclose(active.pop(uid),volume,abs_tol=1e-8):
                fail("Gold-Ausstieg stimmt nicht mit Einstieg überein")
        else:
            fail("unbekannter Gold-Dealtyp")
    if active:
        fail("nicht geschlossene Goldposition")
    if admissions:
        fail("selektive Freigabe ohne passenden Gold-Deal")
    return peak

def selective_admissions(events):
    """Match successful Gold fills to the latest corresponding learner decision.
    The actual deal replay independently checks that the logged count was not
    lower than the booked open count (a position may have closed meanwhile).
    """
    latest={}
    fills={}
    for e in events:
        if not 0<=int(e["module"])<12:
            continue
        key=(e["minute"],e["module"],e["signal_side"])
        if e["stage"]=="V205_DECISION":
            latest[key]=dict(z.split("=",1) for z in e["details"].split())
        elif e["stage"]=="FILL":
            d=latest.pop(key,None)
            uid=e["details"]
            if d is None or d["action"]!="0" or d["slot_ok"]!="1" or uid in fills:
                fail("Gold-Fill ohne selektive Freigabe")
            fills[uid]=int(d["gold"])
    return fills

def verify_archive(path,mode):
    tag=(path/"tag.txt").read_text().strip()
    if not tag.isalnum():
        fail("ungültige Kennung")
    def data(kind):
        return read(path/f"SNOW5_R1_{tag}_{kind}.csv")
    summary={r["metric"]:float(r["value"]) for r in data("summary") if r["module"]=="-1"}
    events=list(data("events"))
    result=verify_events(events,data("pairs"),mode,summary)
    if mode in (11,12,14,16):
        result["gold_peak"]=verify_gold_cap(data("deals"),2 if mode==16 else 1)
    if mode==15:
        result["gold_peak"]=verify_gold_cap(data("deals"),3,selective_admissions(events))
    return result
