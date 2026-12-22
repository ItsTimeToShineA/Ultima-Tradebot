"""Test an extra recent-history check before suppressing a TrendWick entry."""
from collections import defaultdict, deque
from heapq import heappush, heappop
import json
from . import archive, entries, research
from .campaign import atomic_write
from .native_review import table, amount


def evaluate(rows, features=entries.context):
    rows=sorted(rows,key=lambda x:(x.entry,x.uid))
    journal,_=entries.replay(rows,features)
    pending=[]
    recent=defaultdict(lambda:deque(maxlen=30))
    filtered=[]
    confirmed=[]
    mixed=[]
    for trade,pred in zip(rows,journal,strict=True):
        while pending and pending[0][0]<trade.entry:
            _,_,closed=heappop(pending)
            recent[closed.group].append(closed.r)
        window=recent[trade.group]
        if pred["decision"]!="pause" or pred["trend"]!="mixed":
            mixed.append(trade)
        if pred["decision"]!="pause":
            filtered.append(trade)
            confirmed.append(trade)
        elif len(window)<30 or sum(window)>0:
            confirmed.append(trade)
        heappush(pending,(trade.exit,trade.uid,trade))
    return {name:research.stats(xs) for name,xs in
            (("Alle",rows),("TrendWick",filtered),("Bestätigung",confirmed),("Uneinheitlich",mixed))}


def run(folder):
    results={}
    for n in range(1,13):
        tag=f"{n:02}"
        trades=entries.native_trades(archive.ROOT/"Marktphasen"/"Dynamik"/tag,tag)
        results["2025-"+tag]=evaluate(trades)
    parts=['''<!doctype html><html lang="de"><meta charset="utf-8"><title>Ultima · Lernfilter</title>
<style>body{background:#0b1521;color:#e3edf8;font:16px/1.5 system-ui;max-width:1120px;margin:4vw auto;padding:0 20px}
h1,.gain{color:#65dfbd}.loss{color:#ffa8a8}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;background:#102239}
td,th{text-align:right;padding:10px;border-bottom:1px solid #26415b;white-space:nowrap}td:first-child,th:first-child{text-align:left}</style>
<h1>Wann lohnt sich eine Handelspause?</h1>
<p>Der zusätzliche Filter bestätigt eine Pause nur, wenn auch die letzten 30 abgeschlossenen Trades desselben Instruments, Moduls und derselben Richtung zusammen höchstens 0 R erreicht haben. Bei fehlender Historie bleibt das Signal erhalten.</p>
<p>Die Variante „Uneinheitlich“ pausiert nur, wenn der bisherige Filter eine Pause vorschlägt und M15 und H1 keinen gemeinsamen klaren Trend zeigen. Bei fehlenden Kursdaten wird kein zusätzlicher Filter angewandt.</p>
<p>Jede Zeile umfasst zwölf Monate ab dem angegebenen Start mit neuem Lernstand. Die Fenster überlappen sich. Alle Varianten lernen auch aus hypothetisch ausgelassenen Trades. Die Rechnung verwendet bereits ausgeführte Dynamik-Trades, ohne Positionsgrößen und Folgeorders neu zu simulieren. Der native TrendWick-Test lernt nur aus ausgeführten Trades und begrenzt aufeinanderfolgende Pausen.</p>''']
    parts.append(table(["Start","Alle R","TrendWick R","Bestätigung R","Uneinheitlich R","Trades¹","Rückgang R¹"],
        [(k,amount(a["net_r"]),amount(b["net_r"]),amount(c["net_r"]),amount(d["net_r"]),d["trades"],round(d["dd_r"],2))
         for k,v in results.items() for a,b,c,d in [v.values()]]))
    parts.append("<p>¹ Werte der Variante „Uneinheitlich“. R ist das geplante Anfangsrisiko pro Trade. Rückgang auf Basis geschlossener Positionen. Keine Kontorenditen oder Live-Ergebnisse.</p></html>")
    atomic_write(folder/"confirmation.json",json.dumps(results,indent=2,allow_nan=False))
    atomic_write(folder/"confirmation.html","".join(parts))
    return results


if __name__=="__main__":
    run(archive.ROOT.parent/"Backtests"/"V205")

