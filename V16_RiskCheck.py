"""Sensitivity to additional loss cushion and combining previously inspected filters. Exploratory, not OOS."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from Monster_V16 import prepare,run,NAMES

def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 grid,t,arr,sig,atr,qual,spec=prepare(a.data);args=tuple(np.ascontiguousarray(arr[:,k,:]) for k in range(6))+(t,sig,atr,qual,spec.point.to_numpy(),(spec.contract_size*spec.lot_step).to_numpy(),(spec.contract_size*spec.min_lot).to_numpy(),(spec.contract_size*spec.max_lot).to_numpy());rows=[]
 for name,en in [('all',[1]*5),('no_nasdaq',[1,1,1,1,0])]:
  for filt in (0,1):
   for buf in (1.,1.10,1.25,1.5):
    for cost in (1.5,2.5):
     lo,hi=0,len(grid);lastbar=np.array([np.flatnonzero(np.isfinite(arr[k,0,lo:hi]))[-1]+lo for k in range(4)]);cash,v,dd,bdd,skips,halt,z,daily=run(*args,lo,hi,lastbar,np.array(en,np.int8),.01,.005,cost,1.,1.,filt,1500.,buf);pnl=z[:,8];ratio=-pnl/z[:,7];rows.append(dict(model=name,filter=filt,buffer=buf,cost=cost,end=cash+v,ret=100*((cash+v)/1500-1),dd=dd,n=len(z),pf=pnl[pnl>0].sum()/max(1e-12,-pnl[pnl<0].sum()),risk_overruns=int((ratio>1).sum()),overrun_10pct=int((ratio>1.10).sum()),worst_loss_R=ratio.max(),halt=halt))
 z=pd.DataFrame(rows);z.to_csv(a.out/'V16_RiskCheck.csv',index=False);print(z.to_string(index=False),flush=True)
if __name__=='__main__':main()
