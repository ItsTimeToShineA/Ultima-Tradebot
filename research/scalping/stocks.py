"""Confirmed opening range breakout and fade, first signal per stock/day."""
from pathlib import Path
import pandas as pd
import numpy as np
from scalp import OUT, HOLDS

def run():
    c=pd.read_csv("outputs/Intraday/candidates.csv.gz")
    c=c[c.start==0].set_index(["symbol","date"])
    rows=[]
    for path in sorted(Path("work/sample1").glob("*.parquet")):
        symbol=path.stem
        if symbol not in c.index.get_level_values(0): continue
        cand=c.loc[symbol]
        b=pd.read_parquet(path).sort_index()
        b["date"]=b.index.strftime("%Y-%m-%d")
        b["minute"]=b.index.hour*60+b.index.minute-570
        b=b[(b.minute>=0)&(b.minute<390)&b.date.isin(cand.index)]
        for date,g in b.groupby("date",sort=True):
            if date not in cand.index: continue
            r=cand.loc[date]
            if not isinstance(r,pd.Series): continue
            if list(g.minute.iloc[:5])!=list(range(5)): continue
            hits=g[(g.minute>=5)&(g.minute<60)&((g.close>r.high)|(g.close<r.low))]
            if hits.empty: continue
            bar=hits.iloc[0]; minute=int(bar.minute)
            side=1 if bar.close>r.high else -1
            bymin=g.set_index("minute")
            if minute+2 not in bymin.index: continue
            entry=float(bymin.loc[minute+2,"open"])
            dollars=float(r.open*r.volume)
            spread=max(100/float(r.open),2 if dollars>=30e6 else 5 if dollars>=7.5e6 else 10)
            slip=4 if dollars>=30e6 else 7 if dollars>=7.5e6 else 12
            if not 0 < entry <= 5000: continue
            shares=int(5000//entry); value=shares*entry
            fee=(2*max(1,shares*.005)+.000195*shares)/value*10000+.25
            for hold in HOLDS:
                if minute+2+hold not in bymin.index: continue
                exit_=float(bymin.loc[minute+2+hold,"open"])
                for model,d in [("breakout",side),("fade",-side)]:
                    gross=d*(exit_/entry-1)*10000
                    cost=spread+slip+fee+(1 if d<0 else 0)
                    rows.append((date,symbol,model,hold,d,entry,exit_,gross,cost,gross-cost))
    t=pd.DataFrame(rows,columns="date symbol model hold side entry exit gross cost net".split())
    t.to_csv(OUT/"stocks_trades.csv.gz",index=False,compression="gzip")
    t["year"]=t.date.str[:4]
    t.groupby(["model","hold"]).agg(n=("net","size"),gross_bp=("gross","mean"),cost_bp=("cost","mean"),net_bp=("net","mean")).to_csv(OUT/"stocks_summary.csv")
    t[t.year>="2021"].groupby(["model","hold","year"]).agg(n=("net","size"),gross_bp=("gross","mean"),net_bp=("net","mean")).to_csv(OUT/"stocks_yearly.csv")
if __name__=="__main__": run()
