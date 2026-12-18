from pathlib import Path
import numpy as np
import pandas as pd
from scalp import cost_bp, OUT

t=pd.read_csv(OUT/'trades.csv.gz')
t['year']=t.date.str[:4].astype(int)
keys=['signal','filter','hold']
o=t[t.year>=2021].copy()
rows=[]
for key,g in o.groupby(keys):
    m=g.groupby(g.date.str[:7]).net.agg(['sum','size'])
    rng=np.random.default_rng(42)
    ix=rng.integers(0,len(m),size=(2000,len(m)))
    boot=m['sum'].to_numpy()[ix].sum(axis=1)/m['size'].to_numpy()[ix].sum(axis=1)
    lo,hi=np.quantile(boot,[.025,.975])
    large=g.gross-cost_bp(g.entry,25000)-(g.side<0).astype(float)
    rows.append(dict(zip(keys,key),n=len(g),gross_bp=g.gross.mean(),cost_bp=g.cost.mean(),
                     net_bp=g.net.mean(),double_cost_bp=g.stress.mean(),ticket25000_net_bp=large.mean(),
                     ci_low=lo,ci_high=hi))
pd.DataFrame(rows).to_csv(OUT/'fixed_2021_2026.csv',index=False)
o.groupby(keys+['year']).agg(n=('net','size'),gross_bp=('gross','mean'),net_bp=('net','mean')).to_csv(OUT/'yearly.csv')
