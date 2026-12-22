"""Walk-forward entry diagnostics. Broker-clock timestamps, closed BID bars only."""
from bisect import bisect_right
from collections import Counter, defaultdict
from dataclasses import dataclass, asdict
from heapq import heappop, heappush
from pathlib import Path
from functools import lru_cache
import json
import math
import sqlite3
import tempfile

from . import archive, market
from .campaign import atomic_write
from .native_review import table, fmt, amount
from SnowLab import desk, lab

MIN = 30
TREND = {"with":"Mit Trend", "against":"Gegen Trend", "mixed":"Uneinheitlich", "?":"Trend offen"}
CANDLE = {"sweep":"Ausbruch zurückgewiesen", "support":"Stützender Docht",
          "opposing":"Gegendocht", "drive":"Impulskörper", "other":"Übrige Kerzen", "?":"Kerze offen"}


@dataclass(frozen=True)
class Snapshot:
    trend: str = "?"
    candle: str = "?"
    m15: float | None = None
    h1: float | None = None
    body: float | None = None
    lower: float | None = None
    upper: float | None = None
    close_location: float | None = None
    bar_end: int | None = None


def impulse(data, t, width):
    bars = market.window(data, t, 5, width, max_span=width*(6 if width == 3600 else 4))
    if bars is None:
        return None
    closes = [r[4] for r in bars]
    travel = sum(abs(a-b) for a,b in zip(closes, closes[1:]))
    return (closes[-1]-closes[0])/travel if travel else 0.


def snapshot(m5, higher, t, side):
    direction = {"long":1,"short":-1}[side]
    m15 = impulse(higher[15], t, 900)
    h1 = impulse(higher[60], t, 3600)
    trend = "?"
    if m15 is not None and h1 is not None:
        aligned = (direction*m15, direction*h1)
        trend = "with" if min(aligned)>=.35 else "against" if max(aligned)<=-.35 else "mixed"
    times, bars = m5
    i = bisect_right(times,t-300)-1
    if i<6 or t-times[i]>=600 or times[i]-times[i-6]!=1800:
        return Snapshot(trend,"?",m15,h1)
    start,o,h,l,c = bars[i]
    if h <= l or min(o,c)<l or max(o,c)>h:
        return Snapshot(trend,"?",m15,h1)
    width = h-l
    lower, upper = (min(o,c)-l)/width, (h-max(o,c))/width
    body = (c-o)/width
    support, against = (lower,upper) if direction>0 else (upper,lower)
    prior = bars[i-6:i]
    level = min(b[3] for b in prior) if direction>0 else max(b[2] for b in prior)
    reclaimed = (l<level<c if direction>0 else h>level>c)
    location = (c-l)/width if direction>0 else (h-c)/width
    if reclaimed and support>=.35:
        candle="sweep"
    elif support>=.4 and location>=.6:
        candle="support"
    elif against>=.4 and location<=.4:
        candle="opposing"
    elif direction*body>=.6:
        candle="drive"
    else:
        candle="other"
    return Snapshot(trend,candle,m15,h1,body,lower,upper,location,start+300)


@lru_cache(maxsize=2)
def frames(symbol):
    times, bars = desk.candles(symbol)
    if not times or any(a>=b for a,b in zip(times,times[1:])):
        raise ValueError("Kerzen fehlen oder sind unsortiert")
    return (times,bars),market.series(archive.ROOT/"Kurse"/(symbol+".csv.gz"))


def context(x):
    return snapshot(*frames(x.symbol), x.entry, x.side)


def keys(x,s):
    # Pool candle shapes relative to long/short. Never pool instruments.
    return [(x.symbol,x.module,x.side),
            (x.symbol,"trend",s.trend) if s.trend!="?" else None,
            (x.symbol,"candle",s.candle) if s.candle!="?" else None,
            (x.symbol,"both",s.trend,s.candle) if "?" not in (s.trend,s.candle) else None]


def replay(rows, features=context):
    """Update after exit. Even a hypothetically skipped trade remains an observation."""
    history = defaultdict(lambda:[0,0.,0])
    pending, journal, seen = [], [], set()

    def commit(before):
        while pending and pending[0][0]<before:
            _,_,x,groups = heappop(pending)
            for key in groups:
                if key is not None:
                    rec=history[key]
                    rec[0]+=1
                    rec[1]+=x.r
                    rec[2]+=int(x.r<0)

    for x in sorted(rows,key=lambda x:(x.entry,x.uid)):
        if x.uid in seen or x.entry>x.exit or x.risk<=0 or not math.isfinite(x.r):
            raise ValueError("Doppelter oder ungültiger Trade")
        seen.add(x.uid)
        commit(x.entry)
        s=features(x)
        groups=keys(x,s)
        a,b,c,d=[history[g] if g is not None else (0,0.,0) for g in groups]
        # Fixed 30 zero-R prior observations on the module. Pooling regularises rare shapes.
        module=a[1]/(a[0]+MIN)
        trend=(b[1]+MIN*module)/(b[0]+MIN)
        shape=(c[1]+MIN*module)/(c[0]+MIN)
        estimate=(d[1]+MIN*(trend+shape)/2)/(d[0]+MIN)
        ready=a[0]>=MIN and d[0]>=MIN
        decision="observe" if not ready else "pause" if estimate<=0 and module<=0 else "keep"
        journal.append(dict(uid=x.uid,entry=x.entry,exit=x.exit,symbol=x.symbol,module=x.module,
                            side=x.side,net=x.net,risk=x.risk,r=x.r,reason=x.reason,**asdict(s),
                            n_module=a[0],n_context=d[0],losses=d[2],estimate=estimate,
                            module_mean=module,decision=decision))
        heappush(pending,(x.exit,x.uid,x,groups))
    commit(math.inf)
    return journal,{json.dumps(k):v for k,v in history.items() if v[0]}


def save_db(target, journal, state):
    # Replace one complete dataset atomically, never add duplicate historical passes.
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        p=Path(temp)/"entries.sqlite"
        db=sqlite3.connect(p)
        try:
            with db:
                db.execute("""CREATE TABLE entries(
                    uid TEXT PRIMARY KEY, entry INTEGER, exit INTEGER, symbol TEXT, module TEXT, side TEXT,
                    net REAL, risk REAL, r REAL, reason TEXT, trend TEXT, candle TEXT, m15 REAL, h1 REAL,
                    body REAL, lower REAL, upper REAL, close_location REAL, bar_end INTEGER,
                    n_module INTEGER, n_context INTEGER, losses INTEGER, estimate REAL,
                    module_mean REAL, decision TEXT)""")
                db.executemany("INSERT INTO entries VALUES ("+",".join(":"+k for k in journal[0])+")",journal)
                db.execute("CREATE TABLE model(context TEXT PRIMARY KEY,n INTEGER,sum_r REAL,losses INTEGER)")
                db.executemany("INSERT INTO model VALUES (?,?,?,?)",[(k,*v) for k,v in state.items()])
        finally:
            db.close()
        p.replace(target)


def native_trades(path, prefix):
    """Read each individual verified native pass using its own fills and risk journal."""
    stats,trades,_,_,_=desk.load(path)
    fills={e["details"]:e for e in desk.audit(path,"events") if e["stage"]=="FILL"}
    exits={d["position_id"]:d["reason"] for d in desk.audit(path,"deals") if d["entry_type"]=="1"}
    result=[]
    for t in trades:
        e=fills.pop(t["id"])
        risk=float(e["planned_risk_cash"])
        result.append(archive.Trade(prefix+":"+t["id"],t["t"],t["u"],"K"+t["module"],t["symbol"],
                                    t["side"].lower(),t["net"],risk,0.,float(e["friction"]),exits.pop(t["id"])))
    if fills or exits or len(result)!=stats["total_trades"]:
        raise ValueError("Einstiegsjournal unvollständig")
    return result

def performance(xs):
    n=len(xs)
    total=math.fsum(x["r"] for x in xs)
    return (n,sum(x["r"]>0 for x in xs),sum(x["r"]<0 for x in xs),
            amount(total),amount(total/n) if n else "–")


def report(journal,title):
    from html import escape
    years=sorted({lab.stamp(x["entry"])[:4] for x in journal})
    losses=sum(x["r"]<0 for x in journal)
    full=sum("?" not in (x["trend"],x["candle"]) for x in journal)
    parts=['''<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ultima · Trend und Einstieg</title><style>
body{background:#0b1521;color:#e3edf8;font:16px/1.5 "Segoe UI",sans-serif;max-width:1160px;margin:auto;padding:3vw}
h1,h2,h3{line-height:1.18;color:white}h2{border-top:1px solid #36465a;padding-top:24px;margin-top:32px}
h1{font-size:clamp(28px,4vw,48px);margin:8px 0 16px}p{color:#c1d0df;max-width:108ch}
.gain,small,b{color:#63e2c0}.loss{color:#ff9797}.scroll{overflow:auto}table{width:100%;border-collapse:collapse;
background:#112236;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:8px 12px;white-space:nowrap;
border-bottom:1px solid #2a4055}th{background:#1b3249;color:#cad9e8;font-size:14px}
th:first-child,td:first-child{text-align:left}details{margin:18px 0}summary{cursor:pointer;color:#a6d7fb}
small{font-weight:bold;letter-spacing:2px}.metric{font-size:19px;display:inline-block;margin:0 24px 6px 0}
</style></head><body><small>ULTIMA &nbsp; / &nbsp; EINSTIEGSANALYSE</small><h1>Trend, Kerzen und Dochte</h1>''',
           f'<p>{escape(title)}</p>',
           f'<div class="metric"><b>{len(journal)}</b> Trades</div><div class="metric"><b>{losses}</b> Verluste</div>'
           f'<div class="metric"><b>{full}</b> vollständige Kerzen- und Trendbilder</div>',
           '<p>Jeder abgeschlossene Trade aktualisiert das Wissen zu Modul und Richtung. Wenn die Daten reichen, lernt das Modell außerdem aus dem Trend, der letzten abgeschlossenen M5-Kerze und ihrer Kombination. '
           'Für einen Einstieg zählen ausschließlich früher geschlossene Trades. Offene und in derselben Sekunde geschlossene Positionen bleiben außen vor.</p>',
           '<p>R entspricht dem geplanten Anfangsrisiko je Trade. Die Tabellen summieren die gebuchten Einzelergebnisse in R, ohne einen neuen Kontoverlauf zu simulieren. '
           'Ein positiver historischer Mittelwert garantiert keinen künftigen Gewinn. Kleine Gruppen können von einzelnen Trades abhängen.</p>']
    head=["Gruppe","Trades","Gewinne","Verluste","Summe R","Ø R"]
    for year in years:
        xs=[x for x in journal if lab.stamp(x["entry"])[:4]==year]
        start,end=[lab.stamp(t)[:10] for t in (min(x["entry"] for x in xs),max(x["exit"] for x in xs))]
        parts.append(f'<h2>{start} bis {end}</h2>')
        keep=[x for x in xs if x["decision"]!="pause"]
        skipped=[x for x in xs if x["decision"]=="pause"]
        parts.append(table(head,[(name,*performance(rs)) for name,rs in (
            ("Alle Einstiege",xs),("Nach Lernfilter",keep),("Davon noch in Beobachtung",[x for x in xs if x["decision"]=="observe"]),
            ("Hypothetisch ausgelassen",skipped))]))
        parts.append('<p>Der Lernfilter testet eine Pause, wenn jeweils mindestens 30 abgeschlossene Beispiele für Modul und Richtung sowie das gemeinsame Trend- und Kerzenbild vorliegen und beide geglätteten Schätzungen höchstens null sind. '
                     'Die ausgelassenen Gewinner sind verpasste Chancen. Auch diese historischen Trades bleiben Lernbeispiele.</p>')
        for field,labels,heading in (("trend",TREND,"Trend beim Einstieg"),("candle",CANDLE,"Letzte abgeschlossene M5-Kerze")):
            parts.append('<h3>'+heading+'</h3>')
            parts.append(table(head,[(label,*performance([x for x in xs if x[field]==key])) for key,label in labels.items()]))
        parts.append('<details><summary>Trend und Kerzenform zusammen</summary>')
        groups=defaultdict(list)
        for x in xs:
            groups[x["trend"],x["candle"]].append(x)
        parts.append(table(head,[(TREND[t]+" · "+CANDLE[c],*performance(g)) for (t,c),g in sorted(groups.items())]))
        parts.append('</details><details><summary>Die zehn größten Verluste nach Risikoeinheiten</summary>')
        parts.append(table(["Einstieg","Modul","Seite","Trend","Kerze","Frühere Fälle","Ergebnis R"],
                           [(lab.stamp(x["entry"]),escape(x["module"]),x["side"],TREND[x["trend"]],CANDLE[x["candle"]],
                             x["n_context"],amount(x["r"])) for x in sorted((x for x in xs if x["r"]<0),key=lambda x:x["r"])[:10]]))
        parts.append('</details>')
    parts.append('<h2>So wird das Signal eingeordnet</h2><p>Für M15 und H1 wird die Veränderung über vier abgeschlossene Intervalle durch die Summe der absoluten Kursänderungen geteilt. '
                 'Für einen klaren Trend müssen beide Werte mindestens 0,35 in dieselbe Richtung zeigen. Größere Datenlücken bleiben offen. '
                 'Die Kerzenanalyse spiegelt Long und Short. Ein zurückgewiesener Ausbruch erfordert einen Docht von mindestens 35 % der Kerzenspanne über das Extrem der sechs vorigen Kerzen hinaus und einen Schluss zurück über bzw. unter der Marke. '
                 'Ein stützender Docht oder Gegendocht benötigt 40 % und einen Schluss im entsprechenden äußeren Bereich. Ein Impulskörper nimmt mindestens 60 % der Spanne in Handelsrichtung ein. '
                 'Die Kategorien werden in dieser Reihenfolge geprüft. Es handelt sich um Forschung auf bereits bekannten Daten.</p></body></html>')
    return "\n".join(parts)


def train(rows, folder, title):
    journal, state=replay(rows)
    if not journal:
        raise ValueError("Keine abgeschlossenen Trades")
    save_db(folder/"entries.sqlite",journal,state)
    atomic_write(folder/"entries.html",report(journal,title))
    return journal


def train_archive(folder):
    return train(archive.load(),folder,"Historisches Dynamik-Archiv • 2025 und Januar bis November 2026. "
                 "Fortlaufende Lerngeschichte, getrennte ursprüngliche Testkonten. Keine neuen Orders.")


def train_pass(output, r):
    # Store separate models. Control trades and overlapping windows must never be learnt twice.
    path=output/r["window"]/r["profile"]/r["fingerprint"][:16]
    return train(native_trades(path,r["window"]),path/"Lernjournal",
                 "MT5 · "+r["profile"]+" · "+r["start"]+" bis "+r["end"]+" · Eigenes Lernjournal für diesen Lauf.")


if __name__=="__main__":
    train_archive(archive.ROOT.parent/"Backtests"/"V205")
