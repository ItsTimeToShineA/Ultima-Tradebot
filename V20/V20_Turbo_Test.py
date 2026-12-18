"""Isolated historical stress sleeve, not comparable cost-for-cost to V18. No orders."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import Monster_Gold_FINAL as core
from V20_Turbo_Engine import simulate_turbo

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 core.ROOT=a.data;g,sig0,stops,atr=core.prepare();h1=core.higher_tf(g,'1h',12);h4=core.higher_tf(g,'4h',48);gap=((h4.ema50-h4.ema200).abs()/h4.atr).shift(1).reindex(h1.index.floor('4h')).to_numpy(float);timestamps=h1.index+pd.Timedelta(minutes=55);exists=timestamps.isin(g.index);pos=g.index.get_indexer(timestamps[exists]);sig=np.zeros_like(sig0);sig[pos]=np.where(gap[exists]>=.5,sig0[pos],0)
 t=g.index;day=(t.as_unit('ns').asi8//86400000000000);mon=np.asarray(t.year*12+t.month,np.int32);tod=np.asarray(t.hour*60+t.minute,np.int32);secs=t.as_unit('ns').asi8//1000000000;o,h,l,c,fx=(g[k].to_numpy(float) for k in ('o','h','l','c','fx'));sp=g.spread.to_numpy(float)*.01
 rows=[]
 for period,start,end in [('overlap','2025-09-01','2026-11-21')]+[(str(y),str(y)+'-01-01',str(y+1)+'-01-01') for y in range(2023,2027)]:
  lo,hi=t.searchsorted([start,end]);arrays=[x[lo:hi] for x in (o,h,l,c,fx,sp,day,mon,tod,secs,atr,sig,stops)]
  for capital in (150.,300.,1500.):
   for broker in (20.,100.):
    for mode,label,target,halt in [(0,'unprotected',1e12,1.01),(6,'double_then_reserve_1pct',2*capital,.5)]:
     r=simulate_turbo(*arrays,1.5,.12,.5,0.,.1,100.,False,mode,target,capital,broker,halt);m,entries,exits,pnl,codes,lev,bals,_,ep,sl,tp,dr,vaults=r
     rows.append(dict(period=period,start=capital,broker_lev_assumed=broker,mode=label,end=m[6],balance=m[0],reserve=m[5],dd_closed_total=m[7],dd_m5_account=m[4],dd_m5_total=m[8],trades=len(entries),calls=int((codes==4).sum()),max_lev=float(max(lev,default=0)),doubled=bool(np.any(bals+vaults>=2*capital)),reached_10k=bool(np.any(bals+vaults>=10000))))
 pd.DataFrame(rows).to_csv(a.out/'V20_TurboStress.csv',index=False);print(pd.DataFrame(rows).query('period=="overlap"').to_string(index=False),flush=True)
if __name__=='__main__':main()
