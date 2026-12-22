"""Standalone, offline M5 explorer for independently audited tester fills."""
from bisect import bisect_right
from pathlib import Path
import json
from SnowLab import desk, lab
from . import entries
from .campaign import atomic_write


def candles(t):
    times, bars=desk.candles(t["symbol"])
    end=bisect_right(times,t["t"]-300)
    # Reserve the following bars for explicit retrospective review only.
    prior=bars[max(0,end-30):end]
    after=bars[end:end+15]
    def pack(row):
        return [lab.stamp(row[0])[:16], *row[1:]]
    return [pack(b) for b in prior],[pack(b) for b in after]


def make_page(records):
    items=[]
    for r in records:
        path=Path(r["archive"])
        _,trades,*_=desk.load(path)
        events=[e for e in desk.audit(path,"events") if e["stage"] in ("TW_DECISION","FILL")]
        verified={}
        latest=None
        for e in events:
            if e["stage"]=="TW_DECISION":
                latest=e["details"].split()
            elif latest is not None:
                verified[e["details"]]=latest
                latest=None
        for t in trades:
            before,after=candles(t)
            ctx=entries.snapshot(*entries.frames(t["symbol"]),t["t"],t["side"].lower())
            values=verified.get(t["id"])
            items.append(dict(profile=r["profile"],year=r["start"][:4],module=desk.strategy(t["module"]),
                              enter=t["entry"],exit=t["exit"],symbol=t["symbol"],side=t["side"],price=t["price"],
                              sl=t["sl"],tp=t["tp"],close=t["close"],net=t["net"],before=before,after=after,
                              trend=entries.TREND[ctx.trend],shape=entries.CANDLE[ctx.candle],body=ctx.body,
                              lower=ctx.lower,upper=ctx.upper,m15=ctx.m15,h1=ctx.h1,
                              n=int(values[3]) if values else None,score=float(values[5]) if values else None))
    if not items:
        raise ValueError("Keine archivierten Trades")
    payload=json.dumps(items,ensure_ascii=False,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    html=Path(__file__).with_name("candles.html").read_text(encoding="utf-8")
    return html.replace("/*DATA*/[]",payload)


def publish(output,records):
    atomic_write(output/"TrendWick"/"candles.html",make_page(records))
